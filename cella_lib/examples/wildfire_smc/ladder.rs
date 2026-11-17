//! The area-matched physics ladder (validation E54, ticket DS-008).
//!
//! The Circle null is handed the observed burned area every day; the fire
//! model has to predict area and place together. So seven rounds of scores
//! never said whether the model's inputs — unburnable cells, slope, fuel,
//! wind — know anything about *where* fire goes. The ladder asks that
//! alone. Each rung is a deterministic forecaster that is handed the
//! observed area exactly like the Circle, and differs from the Circle only
//! in how fast it lets fire cross each cell:
//!
//! | rung | spread rate from a cell to its neighbour |
//! |---|---|
//! | `barrier` | 1, but never onto a cell the model cannot burn |
//! | `slope` | × `exp(slope_a · slope angle)`, the model's own slope term |
//! | `fuel` | × the neighbour's `veg_factor`, the model's own fuel term |
//! | `slope_fuel` | both |
//! | `wind` | × the E41 rear-focus ellipse for the window's wind |
//! | `all` | slope, fuel and wind together |
//!
//! Every rung obeys the barriers. With rate 1 everywhere the `barrier` rung
//! grown in one search is exactly the barrier-obeying Circle (E50), so the
//! ladder starts where the existing nulls stop. A rung that scores below the rung it was built
//! from carries *negative* information as the model encodes it.
//!
//! Each rung is grown three ways, and all are area-matched:
//!
//! - **from the ignition** (`ignition`): from its own previous mask, window
//!   by window (the Ellipse's construction). The travel-time clock restarts
//!   at every window: every cell already taken starts the next window at
//!   time zero.
//! - **lagged**: re-seeded every window from the observed mask one window
//!   back (the lagged Circle's construction). This is the form that asks
//!   "given yesterday's true perimeter, does this input say where today's
//!   fire goes?", and its floor is the lagged Circle.
//! - **from the ignition, one clock** (`continuous`): a single search from
//!   the ignition that pauses at each window's area and resumes, so travel
//!   already under way across a slow step is kept. Added after E54's first
//!   ladder run showed what the restart costs: progress across any step
//!   slower than one window's advance is thrown away every window, which
//!   exaggerates slow directions (downhill, upwind, poor fuel), and even
//!   the `barrier` rung drifts from the barrier-obeying Circle (Buck 0.639
//!   against 0.653). In this form the `barrier` rung *is* the
//!   barrier-obeying Circle, cell for cell, on every window. A step keeps
//!   the wind of the window it was started in.
//!
//! Growth is a shortest-travel-time search: a step of chamfer length 3
//! (straight) or 4 (diagonal), the weights the Circle uses, costs
//! `length / rate`, and cells are taken in order of arrival until the
//! observed area is reached.
//!
//! Also here: [`area_matched`], which trims or pads an ensemble's burn
//! probability map to the observed area, so the *model* can be scored the
//! way the Circle is.

use std::cmp::Reverse;
use std::collections::BinaryHeap;

use cella_lib::config::CellaConfig;
use cella_lib::explore::metrics::iou;
use cella_lib::wildfire::{WildfireModel, wind_toward_grid_deg};
use serde::Serialize;

use crate::growth::{Arm, GrowthReport, GrowthTracker};
use crate::nulls::{anderson_lb, chamfer_from, ellipse_step_cost};
use crate::{Scenario, Truth, growth_tolerance_m, mask_at};

/// What the ladder reads from the scenario's `config.json`, per cell.
pub(crate) struct Terrain {
    pub(crate) w: usize,
    pub(crate) h: usize,
    /// False for a cell the fire model can never burn.
    pub(crate) passable: Vec<bool>,
    /// Metres.
    pub(crate) elevation: Vec<f32>,
    pub(crate) cell_m: f64,
    /// The model's slope coefficient, per degree.
    pub(crate) slope_a: f64,
    /// The model's fuel factor per cell; 0 on unburnable cells. Ignition
    /// cells have no fuel class in the scenario and carry the mean factor.
    pub(crate) fuel: Vec<f32>,
}

impl Terrain {
    /// Read the per-cell inputs out of a loaded scenario config. (`&mut`
    /// only because the model is reached through `as_any_mut`; nothing is
    /// changed.)
    pub(crate) fn from_config(cfg: &mut CellaConfig) -> Terrain {
        let CellaConfig::D2(c) = cfg else {
            panic!("nulls mode needs a 2D scenario config");
        };
        let (w, h) = (c.width, c.height);
        let passable: Vec<bool> = c.initial.iter().map(|name| name != "Inactive").collect();
        let model = c
            .model
            .as_deref_mut()
            .expect("nulls mode needs a config with a model attached")
            .as_any_mut()
            .downcast_mut::<WildfireModel>()
            .expect("nulls mode needs the wildfire model");
        let factor_of = |name: &str| {
            model
                .params
                .fuels
                .iter()
                .find(|f| f.name == name)
                .map(|f| f.veg_factor as f32)
        };
        let known: Vec<Option<f32>> = c.initial.iter().map(|name| factor_of(name)).collect();
        let classed: Vec<f32> = known.iter().flatten().copied().collect();
        let mean = classed.iter().sum::<f32>() / classed.len().max(1) as f32;
        let fuel = known
            .iter()
            .zip(&passable)
            .map(|(k, &p)| match (k, p) {
                (Some(v), _) => *v,
                // Passable with no fuel class: an ignition cell.
                (None, true) => mean,
                (None, false) => 0.0,
            })
            .collect();
        let elevation = if model.env.elevation.len() == w * h {
            model.env.elevation.clone()
        } else {
            vec![0.0; w * h]
        };
        Terrain {
            w,
            h,
            passable,
            elevation,
            cell_m: model.params.cell_size,
            slope_a: model.params.slope_a,
            fuel,
        }
    }
}

/// One rung: which of the model's terms shape its spread rate.
#[derive(Clone, Copy)]
pub(crate) struct Rung {
    pub(crate) name: &'static str,
    slope: bool,
    fuel: bool,
    wind: bool,
}

pub(crate) const RUNGS: [Rung; 6] = [
    Rung {
        name: "barrier",
        slope: false,
        fuel: false,
        wind: false,
    },
    Rung {
        name: "slope",
        slope: true,
        fuel: false,
        wind: false,
    },
    Rung {
        name: "fuel",
        slope: false,
        fuel: true,
        wind: false,
    },
    Rung {
        name: "slope_fuel",
        slope: true,
        fuel: true,
        wind: false,
    },
    Rung {
        name: "wind",
        slope: false,
        fuel: false,
        wind: true,
    },
    Rung {
        name: "all",
        slope: true,
        fuel: true,
        wind: true,
    },
];

/// A window's wind as the Ellipse null uses it: the grid direction it
/// blows toward (radians) and the length-to-breadth ratio for its speed.
#[derive(Clone, Copy)]
pub(crate) struct Wind {
    pub(crate) toward_rad: f64,
    pub(crate) lb: f64,
}

const STEPS: [(i32, i32, f64); 8] = [
    (1, 0, 3.0),
    (-1, 0, 3.0),
    (0, 1, 3.0),
    (0, -1, 3.0),
    (1, 1, 4.0),
    (1, -1, 4.0),
    (-1, 1, 4.0),
    (-1, -1, 4.0),
];

/// Spread rate for one step, relative to the plain Circle's 1.
fn rate(t: &Terrain, rung: Rung, wind: Wind, from: usize, to: usize, dx: i32, dy: i32) -> f64 {
    let mut r = 1.0;
    if rung.slope {
        // The model's slope table: the angle from the burning neighbour up
        // (or down) to the cell it spreads into, in degrees.
        let rise = f64::from(t.elevation[to]) - f64::from(t.elevation[from]);
        let run = f64::hypot(f64::from(dx), f64::from(dy)) * t.cell_m;
        r *= (t.slope_a * (rise / run).atan().to_degrees()).exp();
    }
    if rung.fuel {
        r *= f64::from(t.fuel[to]);
    }
    if rung.wind {
        // `ellipse_step_cost` is distance over rate for this direction.
        let (fx, fy) = (f64::from(dx), f64::from(dy));
        r *= f64::hypot(fx, fy) / ellipse_step_cost(fx, fy, wind.toward_rad, wind.lb);
    }
    r
}

/// A shortest-travel-time front that keeps its clock between calls: cells
/// are taken in order of arrival (ties on cell index), never stepping onto
/// an impassable cell, and the search can be paused at one area and
/// resumed toward a larger one.
pub(crate) struct Front {
    taken: Vec<bool>,
    best: Vec<f64>,
    heap: BinaryHeap<Reverse<(u64, usize)>>,
    count: usize,
}

impl Front {
    /// Start from `mask`: every cell of it arrives at time zero.
    pub(crate) fn new(mask: &[bool]) -> Front {
        let mut best = vec![f64::INFINITY; mask.len()];
        let mut heap = BinaryHeap::new();
        for (i, &m) in mask.iter().enumerate() {
            if m {
                best[i] = 0.0;
                // `f64::to_bits` keeps numeric order for non-negative costs.
                heap.push(Reverse((0.0f64.to_bits(), i)));
            }
        }
        Front {
            taken: vec![false; mask.len()],
            best,
            heap,
            count: 0,
        }
    }

    /// Take cells until `target` are taken, or no more can be reached.
    /// Steps out of the cells taken in this call use `wind`.
    pub(crate) fn advance(&mut self, target: usize, t: &Terrain, rung: Rung, wind: Wind) {
        while self.count < target {
            let Some(Reverse((cost_bits, i))) = self.heap.pop() else {
                break;
            };
            if self.taken[i] {
                continue;
            }
            self.taken[i] = true;
            self.count += 1;
            let cost = f64::from_bits(cost_bits);
            let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
            for &(dx, dy, len) in &STEPS {
                let (nx, ny) = (x + dx, y + dy);
                if nx < 0 || ny < 0 || nx as usize >= t.w || ny as usize >= t.h {
                    continue;
                }
                let ni = ny as usize * t.w + nx as usize;
                if self.taken[ni] || !t.passable[ni] {
                    continue;
                }
                let r = rate(t, rung, wind, i, ni, dx, dy);
                if r <= 0.0 {
                    continue;
                }
                let next = cost + len / r;
                if next < self.best[ni] {
                    self.best[ni] = next;
                    self.heap.push(Reverse((next.to_bits(), ni)));
                }
            }
        }
    }

    /// The cells taken so far.
    pub(crate) fn mask(&self) -> &[bool] {
        &self.taken
    }
}

/// Grow `mask` to `target` cells by shortest travel time under `rung`'s
/// spread rate, never stepping onto an impassable cell. Cells are taken in
/// order of arrival, ties on cell index. Returns fewer than `target` cells
/// only if no more can be reached.
pub(crate) fn grow(mask: &[bool], target: usize, t: &Terrain, rung: Rung, wind: Wind) -> Vec<bool> {
    let mut front = Front::new(mask);
    front.advance(target, t, rung, wind);
    front.taken
}

/// Trim or pad a burn-probability map to exactly `target` cells: the most
/// probable cells first; if the ensemble burned fewer cells than that, the
/// rest are taken nearest-first from the cells any member burned. This is
/// the ensemble scored the way the Circle is — handed the area, judged on
/// the shape.
pub(crate) fn area_matched(prob: &[f32], w: usize, h: usize, target: usize) -> Vec<bool> {
    let touched: Vec<bool> = prob.iter().map(|&p| p > 0.0).collect();
    let dist = chamfer_from(&touched, w, h);
    let mut order: Vec<usize> = (0..prob.len()).collect();
    order.sort_by(|&a, &b| {
        prob[b]
            .partial_cmp(&prob[a])
            .expect("burn probabilities are never NaN")
            .then(dist[a].cmp(&dist[b]))
            .then(a.cmp(&b))
    });
    let mut out = vec![false; prob.len()];
    for &i in order.iter().take(target) {
        out[i] = true;
    }
    out
}

/// One rung's cumulative-IoU record, in one of its two forms.
#[derive(Serialize)]
pub(crate) struct LadderArm {
    pub(crate) rung: String,
    /// "ignition", "lagged" or "continuous" (see the module docs).
    pub(crate) form: String,
    pub(crate) mean_iou: f64,
    pub(crate) final_iou: f64,
    pub(crate) iou: Vec<f64>,
}

/// The `ladder` block of a `nulls` report.
#[derive(Serialize)]
pub(crate) struct LadderReport {
    pub(crate) arms: Vec<LadderArm>,
    /// Growth scores for the same arms, named `<rung>` (from the ignition),
    /// `<rung>_lagged` and `<rung>_continuous`.
    pub(crate) growth: GrowthReport,
}

const LAGGED_NAMES: [&str; 6] = [
    "barrier_lagged",
    "slope_lagged",
    "fuel_lagged",
    "slope_fuel_lagged",
    "wind_lagged",
    "all_lagged",
];

const CONTINUOUS_NAMES: [&str; 6] = [
    "barrier_continuous",
    "slope_continuous",
    "fuel_continuous",
    "slope_fuel_continuous",
    "wind_continuous",
    "all_continuous",
];

const FORMS: [&str; 3] = ["ignition", "lagged", "continuous"];

/// Run every rung, both forms, over the scenario's observation windows.
pub(crate) fn run_ladder(sc: &Scenario, truth: &Truth, terrain: &Terrain, rot: f64) -> LadderReport {
    let ignition = mask_at(&truth.arrival_hours, 0.0);
    let mut arms: Vec<Arm> = RUNGS
        .iter()
        .map(|r| Arm {
            name: r.name,
            seeded: false,
        })
        .collect();
    arms.extend(LAGGED_NAMES.iter().map(|&name| Arm { name, seeded: true }));
    arms.extend(CONTINUOUS_NAMES.iter().map(|&name| Arm { name, seeded: false }));
    let mut growth = GrowthTracker::new(
        &arms,
        &ignition,
        terrain.w,
        terrain.h,
        growth_tolerance_m(truth),
        sc.grid.cell_size_m,
    );
    let mut own: Vec<Vec<bool>> = vec![ignition.clone(); RUNGS.len()];
    let mut fronts: Vec<Front> = RUNGS.iter().map(|_| Front::new(&ignition)).collect();
    let mut ious: Vec<Vec<f64>> = vec![Vec::new(); FORMS.len() * RUNGS.len()];
    let mut prev_obs = ignition;
    let mut obs_idx = 1usize;
    for win in sc.wind.windows(2) {
        let (cur, next) = (&win[0], &win[1]);
        if obs_idx >= truth.observed_at.len() || (truth.observed_at[obs_idx] - next.hours).abs() >= 1e-6 {
            continue;
        }
        let obs = mask_at(&truth.arrival_hours, next.hours);
        let obs_n = obs.iter().filter(|&&b| b).count();
        let wind = Wind {
            toward_rad: wind_toward_grid_deg(cur.from_deg + rot).to_radians(),
            lb: anderson_lb(cur.speed_ms),
        };
        let mut lagged = Vec::with_capacity(RUNGS.len());
        for (k, &rung) in RUNGS.iter().enumerate() {
            own[k] = grow(&own[k], obs_n, terrain, rung, wind);
            lagged.push(grow(&prev_obs, obs_n, terrain, rung, wind));
            fronts[k].advance(obs_n, terrain, rung, wind);
            ious[k].push(iou(&own[k], &obs));
            ious[RUNGS.len() + k].push(iou(&lagged[k], &obs));
            ious[2 * RUNGS.len() + k].push(iou(fronts[k].mask(), &obs));
        }
        let forecasts: Vec<&[bool]> = own
            .iter()
            .chain(&lagged)
            .map(Vec::as_slice)
            .chain(fronts.iter().map(Front::mask))
            .collect();
        growth.push(next.hours, &obs, &forecasts);
        prev_obs = obs;
        obs_idx += 1;
    }
    let arms = ious
        .into_iter()
        .enumerate()
        .map(|(k, v)| LadderArm {
            rung: RUNGS[k % RUNGS.len()].name.to_string(),
            form: FORMS[k / RUNGS.len()].to_string(),
            mean_iou: v.iter().sum::<f64>() / v.len().max(1) as f64,
            final_iou: v.last().copied().unwrap_or(0.0),
            iou: v,
        })
        .collect();
    LadderReport {
        arms,
        growth: growth.finish(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::nulls::{geodesic_order, radial_mask_from};

    const CALM: Wind = Wind {
        toward_rad: 0.0,
        lb: 1.0,
    };

    fn flat(w: usize, h: usize) -> Terrain {
        Terrain {
            w,
            h,
            passable: vec![true; w * h],
            elevation: vec![0.0; w * h],
            cell_m: 30.0,
            slope_a: 0.078,
            fuel: vec![1.0; w * h],
        }
    }

    fn seed(w: usize, h: usize, x: usize, y: usize) -> Vec<bool> {
        let mut m = vec![false; w * h];
        m[y * w + x] = true;
        m
    }

    fn rung(name: &str) -> Rung {
        *RUNGS.iter().find(|r| r.name == name).expect("known rung")
    }

    fn count(m: &[bool], keep: impl Fn(usize) -> bool) -> usize {
        m.iter().enumerate().filter(|&(i, &b)| b && keep(i)).count()
    }

    /// With rate 1 everywhere the bottom rung is the Circle, cell for cell.
    #[test]
    fn the_barrier_rung_on_open_ground_is_the_circle() {
        let (w, h) = (61, 61);
        let s = seed(w, h, 30, 30);
        for &target in &[1usize, 40, 700, 2500] {
            assert_eq!(grow(&s, target, &flat(w, h), rung("barrier"), CALM), radial_mask_from(&s, w, h, target));
        }
    }

    /// With barriers it is the barrier-obeying Circle (E50), cell for cell.
    #[test]
    fn the_barrier_rung_is_the_barrier_obeying_circle() {
        let (w, h) = (50, 40);
        let s = seed(w, h, 10, 20);
        let mut t = flat(w, h);
        for y in 5..h {
            t.passable[y * w + 22] = false;
        }
        let order = geodesic_order(&s, &t.passable, w, h);
        for &target in &[30usize, 400, 1200] {
            let mut expected = vec![false; w * h];
            for &i in order.iter().take(target) {
                expected[i] = true;
            }
            assert_eq!(grow(&s, target, &t, rung("barrier"), CALM), expected);
        }
    }

    /// Paused and resumed, the one-clock front gives what a single search
    /// to the larger area gives. Restarting the clock does not: on a ramp,
    /// growth in small steps never gets down the slow side.
    #[test]
    fn a_resumed_front_is_one_search_and_a_restarted_one_is_not() {
        let (w, h) = (81, 41);
        let mut t = flat(w, h);
        for y in 0..h {
            for x in 0..w {
                t.elevation[y * w + x] = x as f32 * 10.0;
            }
        }
        let s = seed(w, h, 40, 20);
        let steps = [5usize, 9, 20, 21, 60, 200, 201, 600];
        for name in ["barrier", "slope"] {
            let mut front = Front::new(&s);
            let mut restarted = s.clone();
            for &target in &steps {
                front.advance(target, &t, rung(name), CALM);
                restarted = grow(&restarted, target, &t, rung(name), CALM);
                assert_eq!(front.mask(), grow(&s, target, &t, rung(name), CALM).as_slice(), "{name} {target}");
            }
            let downhill = |m: &[bool]| count(m, |i| i % w < 40);
            if name == "slope" {
                assert!(
                    downhill(&restarted) < downhill(front.mask()),
                    "restarting the clock should starve the downhill side"
                );
            }
        }
    }

    /// Fire runs uphill: on a ramp rising to the east, the slope rung takes
    /// more cells east of the seed than west of it.
    #[test]
    fn the_slope_rung_runs_uphill() {
        let (w, h) = (81, 41);
        let mut t = flat(w, h);
        for i in 0..w * h {
            t.elevation[i] = (i % w) as f32 * 6.0; // 6 m per 30 m cell, ~11 degrees
        }
        let grown = grow(&seed(w, h, 40, 20), 600, &t, rung("slope"), CALM);
        let (east, west) = (count(&grown, |i| i % w > 40), count(&grown, |i| i % w < 40));
        assert!(east > 3 * west, "east {east} west {west}");
        // The barrier rung ignores the ramp.
        let plain = grow(&seed(w, h, 40, 20), 600, &t, rung("barrier"), CALM);
        assert_eq!(count(&plain, |i| i % w > 40), count(&plain, |i| i % w < 40));
    }

    /// Fire is slower through fuel with a lower factor: the fuel rung takes
    /// more cells on the faster half.
    #[test]
    fn the_fuel_rung_prefers_the_faster_fuel() {
        let (w, h) = (81, 41);
        let mut t = flat(w, h);
        for i in 0..w * h {
            t.fuel[i] = if i % w > 40 { 1.2 } else { 0.5 };
        }
        let grown = grow(&seed(w, h, 40, 20), 600, &t, rung("fuel"), CALM);
        let (fast, slow) = (count(&grown, |i| i % w > 40), count(&grown, |i| i % w < 40));
        assert!(fast > 2 * slow, "fast {fast} slow {slow}");
    }

    /// A zero fuel factor is a barrier to the fuel rung even where the cell
    /// is marked passable.
    #[test]
    fn zero_fuel_is_never_entered() {
        let (w, h) = (20, 20);
        let mut t = flat(w, h);
        for y in 0..h {
            t.fuel[y * w + 12] = 0.0;
        }
        let grown = grow(&seed(w, h, 5, 10), w * h, &t, rung("fuel"), CALM);
        assert_eq!(count(&grown, |_| true), 12 * h);
    }

    /// The wind rung stretches downwind, like the Ellipse it is built from.
    #[test]
    fn the_wind_rung_runs_downwind() {
        let (w, h) = (101, 61);
        let wind = Wind {
            toward_rad: 0.0, // toward +x
            lb: 3.0,
        };
        let grown = grow(&seed(w, h, 50, 30), 500, &flat(w, h), rung("wind"), wind);
        let (down, up) = (count(&grown, |i| i % w > 50), count(&grown, |i| i % w < 50));
        assert!(down > 5 * up, "downwind {down} upwind {up}");
    }

    #[test]
    fn growth_reaches_the_target_area_exactly() {
        let (w, h) = (40, 40);
        let mut t = flat(w, h);
        for i in 0..w * h {
            t.elevation[i] = ((i % w) as f32 * 0.7).sin() * 40.0;
            t.fuel[i] = 0.5 + ((i / w) % 3) as f32 * 0.3;
        }
        for r in RUNGS {
            for &target in &[1usize, 77, 900] {
                let grown = grow(&seed(w, h, 20, 20), target, &t, r, CALM);
                assert_eq!(count(&grown, |_| true), target, "{}", r.name);
            }
        }
    }

    /// Area-matching keeps the most probable cells when the ensemble burned
    /// too much...
    #[test]
    fn area_matching_trims_to_the_most_probable_cells() {
        let (w, h) = (10, 1);
        let prob: Vec<f32> = (0..10).map(|x| 1.0 - x as f32 / 10.0).collect();
        let m = area_matched(&prob, w, h, 4);
        assert_eq!(m, (0..10).map(|x| x < 4).collect::<Vec<_>>());
    }

    /// ...and pads outward from what it burned when it burned too little.
    #[test]
    fn area_matching_pads_nearest_first() {
        let (w, h) = (11, 1);
        let mut prob = vec![0.0f32; 11];
        prob[5] = 0.9;
        prob[6] = 0.4;
        let m = area_matched(&prob, w, h, 5);
        // The two burned cells, then the nearest unburned: 4 and 7 (one
        // away), then 3 (two away; 3 before 8 on cell index).
        assert_eq!(m, (0..11).map(|x| (3..=7).contains(&x)).collect::<Vec<_>>());
    }
}
