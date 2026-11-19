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
//! **Spread-rate rungs (E55, ticket DS-012).** When the scenario directory
//! holds a `layers.json` (the full fuel model code and canopy per cell),
//! five more rungs are grown the same three ways. Their rate is physical:
//! Rothermel's surface spread model (`cella_lib::wildfire::rothermel`) for
//! the cell's own fuel model, with slope and wind combined as vectors and
//! the fire ellipse giving the rate off the heading.
//!
//! | rung | spread rate into a cell |
//! |---|---|
//! | `ros_fuel` | its fuel model's no-wind, no-slope rate |
//! | `ros_slope` | fuel and slope |
//! | `ros_wind` | fuel and the window's wind |
//! | `ros` | fuel, slope and wind |
//! | `ros_onefuel` | slope and wind, every burnable cell given the fire's commonest fuel model |
//!
//! Slope and the upslope direction come from the elevation layer by
//! central differences. Wind is the window's 10 m wind divided by 1.15 (to
//! the 20 ft height the model expects) times BehavePlus's wind adjustment
//! factor for the cell's fuel depth and canopy. Fuel moisture is one fixed
//! scenario for every cell and window (`SMC_LADDER_MOISTURE`, default
//! `d2l2`). The ladder is area-matched, so only the *ratios* between
//! cells and directions matter, never the absolute speed.
//!
//! **Hourly weather rungs (E56, ticket DS-010).** When the directory also
//! holds a `weather.json`, seven more rungs read the weather hour by hour;
//! see [`crate::hourly`].
//!
//! **Active-perimeter rungs (E57, ticket DS-029).** Every rung above
//! lets the whole of the previous mask's edge spread. These three read
//! what the fire did in the window before: each edge cell starts late by
//! `alpha` times its distance, through the burn, to the cells that burned
//! in the previous window, and then spreads as the `barrier` rung does.
//!
//! | rung | `alpha` |
//! |---|---|
//! | `active_half` | 0.5 |
//! | `active` | 1: new fire is taken nearest-first from yesterday's new fire |
//! | `active_3` | 3 |
//!
//! With `alpha` 0 this is the `barrier` rung. Two forms: lagged (the
//! previous window's *observed* growth) and from the ignition (the rung's
//! own growth, clock restarted each window). They use no map and no
//! weather, only past perimeters.
//!
//! **Rim rungs (E60, ticket DS-031).** The earlier rungs' rates, asked
//! again from the right starting line: fire starts only from the *recent
//! rim* (cells of the previous observed mask that burned in the window
//! before and touch unburned ground), which is how the fire model is
//! re-lit under `SMC_SEED_RIM=recent`. Lagged form only.
//!
//! | rung | spread rate | needs |
//! |---|---|---|
//! | `rim` | 1 (the base the others are compared with) | |
//! | `rim_slope` | the model's slope term | |
//! | `rim_wind` | the E41 ellipse for the window's wind | |
//! | `rim_ros_fuel`, `rim_ros_slope`, `rim_ros` | as `ros_fuel`, `ros_slope`, `ros` | `layers.json` |
//! | `rim_hwind`, `rim_ros_hm` | as `hwind`, `ros_hm` | and `weather.json` |
//!
//! If the recent rim is walled in before the area is reached, the rest
//! is grown from the whole edge of what was reached.
//!
//! Also here: [`area_matched`], which trims or pads an ensemble's burn
//! probability map to the observed area, so the *model* can be scored the
//! way the Circle is.

use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::path::Path;

use cella_lib::config::CellaConfig;
use cella_lib::explore::metrics::iou;
use cella_lib::wildfire::rothermel::{self, FuelBed, Moisture};
use cella_lib::wildfire::{WildfireModel, wind_toward_grid_deg};
use serde::{Deserialize, Serialize};

use crate::growth::{Arm, GrowthReport, GrowthTracker};
use crate::hourly::{HOURLY_RUNGS, Weather, Window, grow_hourly, grow_hourly_from};
use crate::nulls::{anderson_lb, chamfer_from, ellipse_step_cost};
use crate::{Scenario, Truth, growth_tolerance_m, load, mask_at};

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
    /// The scenario's `layers.json`, if it has one: what the spread-rate
    /// rungs read.
    pub(crate) layers: Option<Layers>,
    /// The scenario's `weather.json`, if it has one: what the hourly rungs
    /// read (they need `layers` as well).
    pub(crate) weather: Option<Weather>,
}

/// `layers.json` (FORMATS.md): per-cell layers at full detail, row-major.
#[derive(Deserialize)]
pub(crate) struct Layers {
    width: usize,
    height: usize,
    /// Scott & Burgan fuel model code.
    pub(crate) fbfm40: Vec<u16>,
    /// Percent, 0-100.
    pub(crate) canopy_cover_pct: Vec<f32>,
    /// Canopy top, decimetres.
    pub(crate) canopy_height_dm: Vec<f32>,
    /// Canopy base, decimetres.
    pub(crate) canopy_base_height_dm: Vec<f32>,
}

impl Layers {
    /// Read `dir/layers.json`; `None` if the scenario has none.
    pub(crate) fn load(dir: &Path, w: usize, h: usize) -> Option<Layers> {
        let path = dir.join("layers.json");
        if !path.exists() {
            return None;
        }
        let layers: Layers = load(&path);
        assert!(
            layers.width == w
                && layers.height == h
                && [
                    layers.fbfm40.len(),
                    layers.canopy_cover_pct.len(),
                    layers.canopy_height_dm.len(),
                    layers.canopy_base_height_dm.len()
                ]
                .iter()
                .all(|&n| n == w * h),
            "{}: layers do not match the {w}x{h} grid",
            path.display()
        );
        Some(layers)
    }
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
            layers: None,
            weather: None,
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
    /// The window's 10 m wind speed, m/s (the spread-rate rungs' input).
    pub(crate) speed_ms: f64,
}

/// No wind.
pub(crate) const CALM: Wind = Wind {
    toward_rad: 0.0,
    lb: 1.0,
    speed_ms: 0.0,
};

pub(crate) const STEPS: [(i32, i32, f64); 8] = [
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
        self.advance_by(target, t, |from, to, dx, dy| rate(t, rung, wind, from, to, dx, dy));
    }

    /// As [`Front::advance`], with the spread rate for a step from one cell
    /// to a neighbour (`from`, `to`, and the step's `dx`, `dy`) given by
    /// `rate`. A rate of zero or less means the step cannot be taken.
    pub(crate) fn advance_by(&mut self, target: usize, t: &Terrain, rate: impl Fn(usize, usize, i32, i32) -> f64) {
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
                let r = rate(i, ni, dx, dy);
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

/// The active-perimeter rungs: name from the ignition, name lagged, `alpha`.
pub(crate) const ACTIVE_RUNGS: [([&str; 2], f64); 3] = [
    (["active_half", "active_half_lagged"], 0.5),
    (["active", "active_lagged"], 1.0),
    (["active_3", "active_3_lagged"], 3.0),
];

/// Grow `mask` to `target` cells as the `barrier` rung does, except that
/// each cell of `mask` starts late by `alpha` times its chamfer distance,
/// through `mask`, to the nearest cell of `active` (the cells that burned
/// most recently; a subset of `mask`). A part of `mask` not joined to any
/// active cell starts as late as the furthest part that is.
pub(crate) fn grow_active(mask: &[bool], active: &[bool], alpha: f64, target: usize, t: &Terrain) -> Vec<bool> {
    let have = mask.iter().filter(|&&b| b).count();
    let mut out = mask.to_vec();
    if target <= have {
        return out;
    }
    let neighbours = |i: usize| {
        let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
        STEPS.iter().filter_map(move |&(dx, dy, len)| {
            let (nx, ny) = (x + dx, y + dy);
            (nx >= 0 && ny >= 0 && (nx as usize) < t.w && (ny as usize) < t.h)
                .then(|| (ny as usize * t.w + nx as usize, len))
        })
    };
    // Distance to the active cells, travelling only through the burn.
    let mut dist = vec![f64::INFINITY; mask.len()];
    let mut heap: BinaryHeap<Reverse<(u64, usize)>> = BinaryHeap::new();
    for i in (0..mask.len()).filter(|&i| active[i] && mask[i]) {
        dist[i] = 0.0;
        heap.push(Reverse((0.0f64.to_bits(), i)));
    }
    while let Some(Reverse((bits, i))) = heap.pop() {
        let d = f64::from_bits(bits);
        if d > dist[i] {
            continue;
        }
        for (ni, len) in neighbours(i) {
            if mask[ni] && d + len < dist[ni] {
                dist[ni] = d + len;
                heap.push(Reverse(((d + len).to_bits(), ni)));
            }
        }
    }
    let far = dist.iter().copied().filter(|d| d.is_finite()).fold(0.0, f64::max);
    // The ring, each cell of the mask starting at `alpha` times that distance.
    let mut best = vec![f64::INFINITY; mask.len()];
    for i in (0..mask.len()).filter(|&i| mask[i]) {
        best[i] = alpha * dist[i].min(far);
        heap.push(Reverse((best[i].to_bits(), i)));
    }
    let mut done = vec![false; mask.len()];
    let mut count = have;
    while let Some(Reverse((bits, i))) = heap.pop() {
        if done[i] {
            continue;
        }
        done[i] = true;
        if !mask[i] {
            out[i] = true;
            count += 1;
            if count == target {
                break;
            }
        }
        let cost = f64::from_bits(bits);
        for (ni, len) in neighbours(i) {
            if mask[ni] || done[ni] || !t.passable[ni] {
                continue;
            }
            if cost + len < best[ni] {
                best[ni] = cost + len;
                heap.push(Reverse(((cost + len).to_bits(), ni)));
            }
        }
    }
    out
}

/// The rim rungs: (rung name, growth-score arm name, the rung whose rate it uses).
const RIM_PLAIN: [(&str, &str, &str); 3] = [
    ("rim", "rim_lagged", "barrier"),
    ("rim_slope", "rim_slope_lagged", "slope"),
    ("rim_wind", "rim_wind_lagged", "wind"),
];
const RIM_ROS: [(&str, &str, &str); 3] = [
    ("rim_ros_fuel", "rim_ros_fuel_lagged", "ros_fuel"),
    ("rim_ros_slope", "rim_ros_slope_lagged", "ros_slope"),
    ("rim_ros", "rim_ros_lagged", "ros"),
];
const RIM_HOURLY: [(&str, &str, &str); 2] = [
    ("rim_hwind", "rim_hwind_lagged", "hwind"),
    ("rim_ros_hm", "rim_ros_hm_lagged", "ros_hm"),
];

/// The cells of `mask` that are in `recent` and touch a passable cell
/// outside `mask`: the part of the fire's edge that just burned.
pub(crate) fn recent_rim(mask: &[bool], recent: &[bool], t: &Terrain) -> Vec<bool> {
    (0..mask.len())
        .map(|i| {
            mask[i] && recent[i] && {
                let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
                STEPS.iter().any(|&(dx, dy, _)| {
                    let (nx, ny) = (x + dx, y + dy);
                    nx >= 0 && ny >= 0 && (nx as usize) < t.w && (ny as usize) < t.h && {
                        let ni = ny as usize * t.w + nx as usize;
                        !mask[ni] && t.passable[ni]
                    }
                })
            }
        })
        .collect()
}

/// Grow `mask` to `target` cells by shortest travel time, fire starting
/// only from the cells in `rim`, the rate for a step given by `rate` (as
/// [`Front::advance_by`]). If `target` cannot be reached from `rim`, the
/// rest is grown from the whole edge of what was reached.
pub(crate) fn grow_from_rim(
    mask: &[bool],
    rim: &[bool],
    target: usize,
    t: &Terrain,
    rate: &impl Fn(usize, usize, i32, i32) -> f64,
) -> Vec<bool> {
    let mut count = mask.iter().filter(|&&b| b).count();
    let mut out = mask.to_vec();
    if target <= count {
        return out;
    }
    let mut best = vec![f64::INFINITY; mask.len()];
    let mut done = vec![false; mask.len()];
    let mut heap: BinaryHeap<Reverse<(u64, usize)>> = BinaryHeap::new();
    for i in (0..mask.len()).filter(|&i| rim[i] && mask[i]) {
        best[i] = 0.0;
        heap.push(Reverse((0.0f64.to_bits(), i)));
    }
    while let Some(Reverse((bits, i))) = heap.pop() {
        if done[i] {
            continue;
        }
        done[i] = true;
        if !mask[i] {
            out[i] = true;
            count += 1;
            if count == target {
                return out;
            }
        }
        let cost = f64::from_bits(bits);
        let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
        for &(dx, dy, len) in &STEPS {
            let (nx, ny) = (x + dx, y + dy);
            if nx < 0 || ny < 0 || nx as usize >= t.w || ny as usize >= t.h {
                continue;
            }
            let ni = ny as usize * t.w + nx as usize;
            if mask[ni] || done[ni] || !t.passable[ni] {
                continue;
            }
            let r = rate(i, ni, dx, dy);
            if r > 0.0 && cost + len / r < best[ni] {
                best[ni] = cost + len / r;
                heap.push(Reverse((best[ni].to_bits(), ni)));
            }
        }
    }
    // The rim is walled in: the rest from the whole edge.
    let mut front = Front::new(&out);
    front.advance_by(target, t, rate);
    front.taken
}

/// As [`grow_from_rim`], each rim cell spreading at its own rate: fire that
/// started from rim cell `i` moves at `speed[i]` all the way, so a cell
/// burns from whichever rim cell reaches it first. Rim cells with a speed
/// of zero or less do not spread.
pub(crate) fn grow_from_rim_speeds(
    mask: &[bool],
    rim: &[bool],
    speed: &[f64],
    target: usize,
    t: &Terrain,
) -> Vec<bool> {
    let mut count = mask.iter().filter(|&&b| b).count();
    let mut out = mask.to_vec();
    if target <= count {
        return out;
    }
    let mut best = vec![f64::INFINITY; mask.len()];
    // The speed of the rim cell each cell's fire came from.
    let mut carried = vec![0.0f64; mask.len()];
    let mut done = vec![false; mask.len()];
    let mut heap: BinaryHeap<Reverse<(u64, usize)>> = BinaryHeap::new();
    for i in (0..mask.len()).filter(|&i| rim[i] && mask[i] && speed[i] > 0.0) {
        best[i] = 0.0;
        carried[i] = speed[i];
        heap.push(Reverse((0.0f64.to_bits(), i)));
    }
    while let Some(Reverse((bits, i))) = heap.pop() {
        if done[i] {
            continue;
        }
        done[i] = true;
        if !mask[i] {
            out[i] = true;
            count += 1;
            if count == target {
                return out;
            }
        }
        let cost = f64::from_bits(bits);
        let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
        for &(dx, dy, len) in &STEPS {
            let (nx, ny) = (x + dx, y + dy);
            if nx < 0 || ny < 0 || nx as usize >= t.w || ny as usize >= t.h {
                continue;
            }
            let ni = ny as usize * t.w + nx as usize;
            if mask[ni] || done[ni] || !t.passable[ni] {
                continue;
            }
            let next = cost + len / carried[i];
            if next < best[ni] {
                best[ni] = next;
                carried[ni] = carried[i];
                heap.push(Reverse((next.to_bits(), ni)));
            }
        }
    }
    // The rim is walled in: the rest from the whole edge, evenly.
    let mut front = Front::new(&out);
    front.advance_by(target, t, |_, _, _, _| 1.0);
    front.taken
}

/// The cells of `now` that are not in `before`; if there are none (no
/// growth), `fallback` (the last cells that did grow).
pub(crate) fn newly_burned(now: &[bool], before: &[bool], fallback: &[bool]) -> Vec<bool> {
    let new: Vec<bool> = now.iter().zip(before).map(|(&n, &b)| n && !b).collect();
    if new.iter().any(|&b| b) { new } else { fallback.to_vec() }
}

/// One spread-rate rung: which terms go into the Rothermel rate.
#[derive(Clone, Copy)]
pub(crate) struct RosRung {
    /// The rung's name in its three forms: from the ignition, lagged, one clock.
    pub(crate) names: [&'static str; 3],
    slope: bool,
    wind: bool,
    /// Give every burnable cell the fire's commonest fuel model.
    one_fuel: bool,
}

pub(crate) const ROS_RUNGS: [RosRung; 5] = [
    RosRung {
        names: ["ros_fuel", "ros_fuel_lagged", "ros_fuel_continuous"],
        slope: false,
        wind: false,
        one_fuel: false,
    },
    RosRung {
        names: ["ros_slope", "ros_slope_lagged", "ros_slope_continuous"],
        slope: true,
        wind: false,
        one_fuel: false,
    },
    RosRung {
        names: ["ros_wind", "ros_wind_lagged", "ros_wind_continuous"],
        slope: false,
        wind: true,
        one_fuel: false,
    },
    RosRung {
        names: ["ros", "ros_lagged", "ros_continuous"],
        slope: true,
        wind: true,
        one_fuel: false,
    },
    RosRung {
        names: ["ros_onefuel", "ros_onefuel_lagged", "ros_onefuel_continuous"],
        slope: true,
        wind: true,
        one_fuel: true,
    },
];

/// The fire ellipse at one cell: the rate along its heading, the heading
/// (a unit vector in grid steps; zero when there is neither wind nor
/// slope) and the eccentricity that sets the rate in other directions.
#[derive(Clone, Copy)]
pub(crate) struct CellSpread {
    pub(crate) head: f32,
    pub(crate) hx: f32,
    pub(crate) hy: f32,
    pub(crate) ecc: f32,
}

impl CellSpread {
    pub(crate) const NONE: CellSpread = CellSpread {
        head: 0.0,
        hx: 0.0,
        hy: 0.0,
        ecc: 0.0,
    };

    /// Spread rate for a step of (`dx`, `dy`) grid cells.
    pub(crate) fn toward(self, dx: i32, dy: i32) -> f64 {
        let (fx, fy) = (f64::from(dx), f64::from(dy));
        let cos = (fx * f64::from(self.hx) + fy * f64::from(self.hy)) / f64::hypot(fx, fy);
        let e = f64::from(self.ecc);
        f64::from(self.head) * (1.0 - e) / (1.0 - e * cos)
    }
}

/// 10 m wind to the 20 ft wind fire models are written for (Andrews 2012,
/// RMRS-GTR-266).
const WIND_10M_TO_20FT: f64 = 1.0 / 1.15;
const FT_PER_DM: f64 = 0.328_084;

/// Everything the spread-rate rungs need that does not change by window.
pub(crate) struct Ros {
    /// The moisture scenario's name, for the report.
    pub(crate) moisture: &'static str,
    /// That scenario's moistures.
    pub(crate) base: Moisture,
    /// One fuel bed per fuel model code present; `None`: cannot burn.
    pub(crate) beds: Vec<Option<FuelBed>>,
    /// The fire's commonest burnable fuel model.
    pub(crate) one_code: u16,
    /// Per cell: slope as rise over run, and the unit vector pointing upslope.
    tan_slope: Vec<f32>,
    up: Vec<(f32, f32)>,
}

impl Ros {
    /// `moisture` is one of Scott & Burgan's scenarios, by name.
    pub(crate) fn new(t: &Terrain, layers: &Layers, moisture: &str) -> Ros {
        let (name, m): (&'static str, Moisture) = match moisture {
            "d1l1" => ("d1l1", Moisture::D1L1),
            "d2l2" => ("d2l2", Moisture::D2L2),
            "d3l3" => ("d3l3", Moisture::D3L3),
            "d4l4" => ("d4l4", Moisture::D4L4),
            other => panic!("SMC_LADDER_MOISTURE must be d1l1, d2l2, d3l3 or d4l4, not {other:?}"),
        };
        let top = layers.fbfm40.iter().copied().max().unwrap_or(0) as usize;
        let mut beds: Vec<Option<FuelBed>> = (0..=top).map(|_| None).collect();
        let mut counts = vec![0usize; top + 1];
        for (i, &code) in layers.fbfm40.iter().enumerate() {
            let c = code as usize;
            if beds[c].is_none() {
                beds[c] = rothermel::fuel_model(code).map(|model| FuelBed::new(model, &m));
            }
            if t.passable[i] && beds[c].is_some() {
                counts[c] += 1;
            }
        }
        let one_code = (0..=top).max_by_key(|&c| (counts[c], Reverse(c))).unwrap_or(0) as u16;
        let (w, h) = (t.w, t.h);
        let z = |x: usize, y: usize| f64::from(t.elevation[y * w + x]);
        let mut tan_slope = vec![0.0f32; w * h];
        let mut up = vec![(0.0f32, 0.0f32); w * h];
        for y in 0..h {
            for x in 0..w {
                let (x0, x1) = (x.saturating_sub(1), (x + 1).min(w - 1));
                let (y0, y1) = (y.saturating_sub(1), (y + 1).min(h - 1));
                let gx = (z(x1, y) - z(x0, y)) / ((x1 - x0).max(1) as f64 * t.cell_m);
                let gy = (z(x, y1) - z(x, y0)) / ((y1 - y0).max(1) as f64 * t.cell_m);
                let g = f64::hypot(gx, gy);
                if g > 0.0 {
                    tan_slope[y * w + x] = g as f32;
                    up[y * w + x] = ((gx / g) as f32, (gy / g) as f32);
                }
            }
        }
        Ros {
            moisture: name,
            base: m,
            beds,
            one_code,
            tan_slope,
            up,
        }
    }

    /// The fire ellipse at every cell for one rung and one window's wind.
    pub(crate) fn field(&self, layers: &Layers, rung: RosRung, wind: Wind) -> Vec<CellSpread> {
        let toward = (wind.toward_rad.cos(), wind.toward_rad.sin());
        (0..layers.fbfm40.len())
            .map(|i| {
                let own = layers.fbfm40[i] as usize;
                // A cell that cannot burn stays that way under `ros_onefuel`.
                let code = if rung.one_fuel && self.beds[own].is_some() { self.one_code as usize } else { own };
                match &self.beds[code] {
                    Some(bed) => {
                        self.cell(layers, i, bed, rung.slope, if rung.wind { wind.speed_ms } else { 0.0 }, toward)
                    }
                    None => CellSpread::NONE,
                }
            })
            .collect()
    }

    /// The fire ellipse at cell `i` burning `bed`, under a 10 m wind of
    /// `speed_ms` m/s blowing toward the unit grid vector `toward`.
    pub(crate) fn cell(
        &self,
        layers: &Layers,
        i: usize,
        bed: &FuelBed,
        slope: bool,
        speed_ms: f64,
        toward: (f64, f64),
    ) -> CellSpread {
        let midflame = if speed_ms > 0.0 {
            let height_ft = f64::from(layers.canopy_height_dm[i]) * FT_PER_DM;
            let base_ft = f64::from(layers.canopy_base_height_dm[i]) * FT_PER_DM;
            let crown_ratio = if height_ft > 0.0 { ((height_ft - base_ft) / height_ft).clamp(0.0, 1.0) } else { 0.0 };
            let cover = f64::from(layers.canopy_cover_pct[i]) / 100.0;
            let waf = rothermel::wind_adjustment_factor(bed.depth_ft(), cover, height_ft, crown_ratio);
            speed_ms * WIND_10M_TO_20FT * waf
        } else {
            0.0
        };
        let tan = if slope { f64::from(self.tan_slope[i]) } else { 0.0 };
        let (ux, uy) = self.up[i];
        let s = rothermel::spread(bed, midflame, toward, tan, (f64::from(ux), f64::from(uy)));
        CellSpread {
            head: s.head_rate as f32,
            hx: s.heading.0 as f32,
            hy: s.heading.1 as f32,
            ecc: s.eccentricity as f32,
        }
    }
}

/// Grow `mask` to `target` cells with the spread rate into each cell given
/// by its fire ellipse in `field`.
fn grow_field(mask: &[bool], target: usize, t: &Terrain, field: &[CellSpread]) -> Vec<bool> {
    let mut front = Front::new(mask);
    front.advance_by(target, t, |_, to, dx, dy| field[to].toward(dx, dy));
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
    /// The spread-rate rungs' fixed fuel moisture scenario; `None` when
    /// the scenario has no `layers.json` and those rungs were not run.
    pub(crate) ros_moisture: Option<&'static str>,
    /// The fuel model `ros_onefuel` gives every burnable cell.
    pub(crate) ros_one_code: Option<u16>,
    /// Whether the hourly weather rungs were run (the scenario has both a
    /// `weather.json` and a `layers.json`). They have no "continuous" form.
    pub(crate) hourly: bool,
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
    // The spread-rate rungs, if the scenario carries the layers they read.
    let ros = terrain
        .layers
        .as_ref()
        .map(|layers| {
            let moisture = std::env::var("SMC_LADDER_MOISTURE").unwrap_or_else(|_| "d2l2".to_string());
            (layers, Ros::new(terrain, layers, &moisture))
        });
    let ros_n = if ros.is_some() { ROS_RUNGS.len() } else { 0 };
    for form in 0..FORMS.len() {
        arms.extend(ROS_RUNGS.iter().take(ros_n).map(|r| Arm {
            name: r.names[form],
            seeded: form == 1,
        }));
    }
    // Rungs without wind have the same field every window.
    let fixed: Vec<Option<Vec<CellSpread>>> = ROS_RUNGS
        .iter()
        .take(ros_n)
        .map(|&r| match &ros {
            Some((layers, ros)) if !r.wind => Some(ros.field(layers, r, CALM)),
            _ => None,
        })
        .collect();
    // The hourly weather rungs, if the scenario carries the weather too.
    // `SMC_LADDER_HOURLY=0` skips them (they take most of the run's time).
    let hourly = match (&ros, &terrain.weather) {
        (Some((layers, ros)), Some(wx)) if std::env::var("SMC_LADDER_HOURLY").as_deref() != Ok("0") => {
            Some((wx, *layers, ros))
        }
        _ => None,
    };
    let hourly_n = if hourly.is_some() { HOURLY_RUNGS.len() } else { 0 };
    for form in 0..2 {
        arms.extend(HOURLY_RUNGS.iter().take(hourly_n).map(|r| Arm {
            name: r.names[form],
            seeded: form == 1,
        }));
    }
    for form in 0..2 {
        arms.extend(ACTIVE_RUNGS.iter().map(|r| Arm {
            name: r.0[form],
            seeded: form == 1,
        }));
    }
    let active_n = ACTIVE_RUNGS.len();
    // Per rung: its own mask and the cells it added in its last growing window.
    let mut active_own: Vec<Vec<bool>> = vec![ignition.clone(); active_n];
    let mut active_own_new: Vec<Vec<bool>> = vec![ignition.clone(); active_n];
    // The cells the observed fire added in its last growing window.
    let mut obs_new = ignition.clone();
    let mut active_ious: Vec<Vec<f64>> = vec![Vec::new(); 2 * active_n];
    // The rim rungs this scenario can run, in report order.
    let rim_rungs: Vec<(&str, &str, &str)> = RIM_PLAIN
        .iter()
        .chain(RIM_ROS.iter().take(if ros.is_some() { RIM_ROS.len() } else { 0 }))
        .chain(RIM_HOURLY.iter().take(if hourly.is_some() { RIM_HOURLY.len() } else { 0 }))
        .copied()
        .collect();
    arms.extend(rim_rungs.iter().map(|r| Arm {
        name: r.1,
        seeded: true,
    }));
    let mut rim_ious: Vec<Vec<f64>> = vec![Vec::new(); rim_rungs.len()];
    let mut hourly_own: Vec<Vec<bool>> = vec![ignition.clone(); hourly_n];
    let mut hourly_ious: Vec<Vec<f64>> = vec![Vec::new(); 2 * hourly_n];
    let mut ros_own: Vec<Vec<bool>> = vec![ignition.clone(); ros_n];
    let mut ros_fronts: Vec<Front> = (0..ros_n).map(|_| Front::new(&ignition)).collect();
    let mut ros_ious: Vec<Vec<f64>> = vec![Vec::new(); FORMS.len() * ros_n];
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
            speed_ms: cur.speed_ms,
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
        let mut ros_lagged = Vec::with_capacity(ros_n);
        if let Some((layers, ros)) = &ros {
            for (k, &rung) in ROS_RUNGS.iter().enumerate() {
                let windy;
                let field: &[CellSpread] = match &fixed[k] {
                    Some(f) => f,
                    None => {
                        windy = ros.field(layers, rung, wind);
                        &windy
                    }
                };
                ros_own[k] = grow_field(&ros_own[k], obs_n, terrain, field);
                ros_lagged.push(grow_field(&prev_obs, obs_n, terrain, field));
                ros_fronts[k].advance_by(obs_n, terrain, |_, to, dx, dy| field[to].toward(dx, dy));
                ros_ious[k].push(iou(&ros_own[k], &obs));
                ros_ious[ros_n + k].push(iou(&ros_lagged[k], &obs));
                ros_ious[2 * ros_n + k].push(iou(ros_fronts[k].mask(), &obs));
            }
        }
        let mut hourly_lagged = Vec::with_capacity(hourly_n);
        if let Some((wx, layers, ros)) = hourly {
            for (k, &rung) in HOURLY_RUNGS.iter().enumerate() {
                let window = Window::new(rung, wx, terrain, layers, ros, cur.hours, next.hours);
                let spread = |i: usize, hour: usize| window.spread(i, hour);
                hourly_own[k] = grow_hourly(&hourly_own[k], obs_n, terrain, window.hours(), spread);
                hourly_lagged.push(grow_hourly(&prev_obs, obs_n, terrain, window.hours(), spread));
                hourly_ious[k].push(iou(&hourly_own[k], &obs));
                hourly_ious[hourly_n + k].push(iou(&hourly_lagged[k], &obs));
            }
        }
        let mut active_lagged = Vec::with_capacity(active_n);
        for (k, &(_, alpha)) in ACTIVE_RUNGS.iter().enumerate() {
            let grown = grow_active(&active_own[k], &active_own_new[k], alpha, obs_n, terrain);
            active_own_new[k] = newly_burned(&grown, &active_own[k], &active_own_new[k]);
            active_own[k] = grown;
            active_lagged.push(grow_active(&prev_obs, &obs_new, alpha, obs_n, terrain));
            active_ious[k].push(iou(&active_own[k], &obs));
            active_ious[active_n + k].push(iou(&active_lagged[k], &obs));
        }
        // Rim rungs: the same rates, fire starting from the recent rim only.
        let rim = recent_rim(&prev_obs, &obs_new, terrain);
        let mut rim_lagged: Vec<Vec<bool>> = Vec::with_capacity(rim_rungs.len());
        for &(_, _, source) in &rim_rungs {
            let grown = if let Some(&rung) = RUNGS.iter().find(|r| r.name == source) {
                grow_from_rim(&prev_obs, &rim, obs_n, terrain, &|from, to, dx, dy| {
                    rate(terrain, rung, wind, from, to, dx, dy)
                })
            } else if let Some(k) = ROS_RUNGS.iter().position(|r| r.names[0] == source) {
                let (layers, ros) = ros.as_ref().expect("spread-rate rim rungs are listed only with layers");
                let windy;
                let field: &[CellSpread] = match &fixed[k] {
                    Some(f) => f,
                    None => {
                        windy = ros.field(layers, ROS_RUNGS[k], wind);
                        &windy
                    }
                };
                grow_from_rim(&prev_obs, &rim, obs_n, terrain, &|_, to, dx, dy| field[to].toward(dx, dy))
            } else {
                let (wx, layers, ros) = hourly.expect("hourly rim rungs are listed only with weather");
                let rung = *HOURLY_RUNGS
                    .iter()
                    .find(|r| r.names[0] == source)
                    .expect("a rim rung names a known rung");
                let window = Window::new(rung, wx, terrain, layers, ros, cur.hours, next.hours);
                let spread = |i: usize, hour: usize| window.spread(i, hour);
                grow_hourly_from(&prev_obs, Some(&rim), obs_n, terrain, window.hours(), &spread)
            };
            rim_ious[rim_lagged.len()].push(iou(&grown, &obs));
            rim_lagged.push(grown);
        }
        let forecasts: Vec<&[bool]> = own
            .iter()
            .chain(&lagged)
            .map(Vec::as_slice)
            .chain(fronts.iter().map(Front::mask))
            .chain(ros_own.iter().chain(&ros_lagged).map(Vec::as_slice))
            .chain(ros_fronts.iter().map(Front::mask))
            // In the order the arms were registered above: hourly, active, rim.
            .chain(hourly_own.iter().chain(&hourly_lagged).map(Vec::as_slice))
            .chain(active_own.iter().chain(&active_lagged).map(Vec::as_slice))
            .chain(rim_lagged.iter().map(Vec::as_slice))
            .collect();
        assert_eq!(forecasts.len(), arms.len(), "one forecast per growth arm");
        growth.push(next.hours, &obs, &forecasts);
        obs_new = newly_burned(&obs, &prev_obs, &obs_new);
        prev_obs = obs;
        obs_idx += 1;
    }
    let arm = |rung: &str, form: &str, v: Vec<f64>| LadderArm {
        rung: rung.to_string(),
        form: form.to_string(),
        mean_iou: v.iter().sum::<f64>() / v.len().max(1) as f64,
        final_iou: v.last().copied().unwrap_or(0.0),
        iou: v,
    };
    let mut arms: Vec<LadderArm> = ious
        .into_iter()
        .enumerate()
        .map(|(k, v)| arm(RUNGS[k % RUNGS.len()].name, FORMS[k / RUNGS.len()], v))
        .collect();
    arms.extend(
        ros_ious
            .into_iter()
            .enumerate()
            .map(|(k, v)| arm(ROS_RUNGS[k % ros_n].names[0], FORMS[k / ros_n], v)),
    );
    arms.extend(
        active_ious
            .into_iter()
            .enumerate()
            .map(|(k, v)| arm(ACTIVE_RUNGS[k % active_n].0[0], FORMS[k / active_n], v)),
    );
    arms.extend(rim_ious.into_iter().zip(&rim_rungs).map(|(v, r)| arm(r.0, FORMS[1], v)));
    arms.extend(
        hourly_ious
            .into_iter()
            .enumerate()
            .map(|(k, v)| arm(HOURLY_RUNGS[k % hourly_n].names[0], FORMS[k / hourly_n], v)),
    );
    LadderReport {
        arms,
        growth: growth.finish(),
        ros_moisture: ros.as_ref().map(|(_, r)| r.moisture),
        ros_one_code: ros.as_ref().map(|(_, r)| r.one_code),
        hourly: hourly.is_some(),
    }
}

/// Flat, open ground with nothing on it, for tests.
#[cfg(test)]
pub(crate) fn flat_terrain(w: usize, h: usize) -> Terrain {
    Terrain {
        w,
        h,
        passable: vec![true; w * h],
        elevation: vec![0.0; w * h],
        cell_m: 30.0,
        slope_a: 0.078,
        fuel: vec![1.0; w * h],
        layers: None,
        weather: None,
    }
}

/// A grid's worth of one fuel model under open sky, for tests.
#[cfg(test)]
pub(crate) fn flat_layers(w: usize, h: usize, code: u16) -> Layers {
    Layers {
        width: w,
        height: h,
        fbfm40: vec![code; w * h],
        canopy_cover_pct: vec![0.0; w * h],
        canopy_height_dm: vec![0.0; w * h],
        canopy_base_height_dm: vec![0.0; w * h],
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::nulls::{geodesic_order, radial_mask_from};

    fn flat(w: usize, h: usize) -> Terrain {
        flat_terrain(w, h)
    }

    fn layers(w: usize, h: usize, code: u16) -> Layers {
        flat_layers(w, h, code)
    }

    fn ros_rung(name: &str) -> RosRung {
        *ROS_RUNGS.iter().find(|r| r.names[0] == name).expect("known spread-rate rung")
    }

    /// Fuel alone: fire takes the fast fuel (grass, GR2) before the slow
    /// one (timber litter, TL3), and never enters a cell that cannot burn.
    #[test]
    fn the_fuel_rate_rung_prefers_the_faster_fuel_model() {
        let (w, h) = (61, 41);
        let t = flat(w, h);
        let mut l = layers(w, h, 183);
        for y in 0..h {
            for x in 31..w {
                l.fbfm40[y * w + x] = 102;
            }
            l.fbfm40[y * w + 5] = 99;
        }
        let ros = Ros::new(&t, &l, "d2l2");
        let field = ros.field(&l, ros_rung("ros_fuel"), CALM);
        let m = grow_field(&seed(w, h, 30, 20), 500, &t, &field);
        assert_eq!(count(&m, |_| true), 500);
        assert!(count(&m, |i| i % w > 30) > 3 * count(&m, |i| i % w < 30));
        assert_eq!(count(&m, |i| i % w == 5), 0);
    }

    /// Slope: on a ramp rising to the east the heading is east, and fire
    /// takes more cells uphill than downhill, but still backs downhill.
    #[test]
    fn the_slope_rate_rung_heads_upslope_and_still_backs_down() {
        let (w, h) = (81, 41);
        let mut t = flat(w, h);
        for y in 0..h {
            for x in 0..w {
                t.elevation[y * w + x] = x as f32 * 10.0;
            }
        }
        let l = layers(w, h, 122);
        let ros = Ros::new(&t, &l, "d2l2");
        let field = ros.field(&l, ros_rung("ros_slope"), CALM);
        let mid = field[20 * w + 40];
        assert!(mid.hx > 0.99 && mid.hy.abs() < 1e-3 && mid.ecc > 0.0);
        assert!(mid.toward(1, 0) > mid.toward(0, 1) && mid.toward(0, 1) > mid.toward(-1, 0));
        assert!(mid.toward(-1, 0) > 0.0);
        let m = grow_field(&seed(w, h, 40, 20), 600, &t, &field);
        assert!(count(&m, |i| i % w > 40) > 2 * count(&m, |i| i % w < 40));
        assert!(count(&m, |i| i % w < 40) > 0);
        // Without the slope term the same ramp gives a round fire.
        let flat_field = ros.field(&l, ros_rung("ros_fuel"), CALM);
        let round = grow(&seed(w, h, 40, 20), 600, &t, rung("barrier"), CALM);
        assert_eq!(grow_field(&seed(w, h, 40, 20), 600, &t, &flat_field), round);
    }

    /// Wind: fire runs toward where the wind blows; canopy shelters it.
    #[test]
    fn the_wind_rate_rung_runs_downwind_and_canopy_slows_it() {
        let (w, h) = (81, 41);
        let t = flat(w, h);
        let mut l = layers(w, h, 122);
        let ros = Ros::new(&t, &l, "d2l2");
        let east = Wind {
            toward_rad: 0.0,
            lb: 1.0,
            speed_ms: 6.0,
        };
        let open = ros.field(&l, ros_rung("ros_wind"), east)[0];
        assert!(open.hx > 0.99 && open.toward(1, 0) > 3.0 * open.toward(-1, 0));
        let m = grow_field(&seed(w, h, 40, 20), 400, &t, &ros.field(&l, ros_rung("ros_wind"), east));
        assert!(count(&m, |i| i % w > 40) > 2 * count(&m, |i| i % w < 40));
        l.canopy_cover_pct = vec![70.0; w * h];
        l.canopy_height_dm = vec![200.0; w * h];
        l.canopy_base_height_dm = vec![50.0; w * h];
        let sheltered = ros.field(&l, ros_rung("ros_wind"), east)[0];
        assert!(sheltered.head < open.head);
        // No wind in the rung: the wind is ignored.
        assert_eq!(ros.field(&l, ros_rung("ros_fuel"), east)[0].ecc, 0.0);
    }

    /// `ros_onefuel` gives every burnable cell the commonest fuel model
    /// and leaves unburnable cells unburnable.
    #[test]
    fn the_one_fuel_rung_uses_the_commonest_fuel_model() {
        let (w, h) = (20, 10);
        let t = flat(w, h);
        let mut l = layers(w, h, 183);
        for i in 0..60 {
            l.fbfm40[i] = 102;
        }
        l.fbfm40[199] = 91;
        let ros = Ros::new(&t, &l, "d1l1");
        assert_eq!((ros.one_code, ros.moisture), (183, "d1l1"));
        let own = ros.field(&l, ros_rung("ros_fuel"), CALM);
        let one = ros.field(&l, ros_rung("ros_onefuel"), CALM);
        assert!(own[0].head > own[100].head);
        assert_eq!(one[0].head, own[100].head);
        assert_eq!((one[199].head, own[199].head), (0.0, 0.0));
    }

    #[test]
    #[should_panic(expected = "SMC_LADDER_MOISTURE")]
    fn an_unknown_moisture_scenario_is_refused() {
        let t = flat(4, 4);
        Ros::new(&t, &layers(4, 4, 102), "damp");
    }

    #[test]
    fn a_scenario_without_layers_has_none() {
        assert!(Layers::load(Path::new("/nonexistent-scenario-dir"), 4, 4).is_none());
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
            speed_ms: 0.0,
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
    /// With `alpha` 0 the active rung is the barrier rung; with `alpha`
    /// above 0 new fire goes to the side that burned last, and the target
    /// is still met exactly.
    #[test]
    fn the_active_rung_grows_from_where_the_fire_last_grew() {
        let (w, h) = (61, 41);
        let mut t = flat(w, h);
        for y in 0..15 {
            t.passable[y * w + 45] = false;
        }
        // A burned block; its east column is what burned last.
        let mut mask = vec![false; w * h];
        let mut active = vec![false; w * h];
        for y in 15..26 {
            for x in 20..31 {
                mask[y * w + x] = true;
                active[y * w + x] = x == 30;
            }
        }
        let target = 121 + 400;
        let plain = grow(&mask, target, &t, rung("barrier"), CALM);
        assert_eq!(grow_active(&mask, &active, 0.0, target, &t), plain);
        let east = |m: &[bool]| count(m, |i| i % w > 30);
        let west = |m: &[bool]| count(m, |i| i % w < 20);
        let mut last = east(&plain);
        for alpha in [0.5, 1.0, 3.0] {
            let m = grow_active(&mask, &active, alpha, target, &t);
            assert_eq!(count(&m, |_| true), target);
            assert!((0..w * h).all(|i| !mask[i] || m[i]), "the burn is kept");
            assert_eq!(count(&m, |i| i % w == 45 && i / w < 15), 0, "barriers hold");
            let (e, wst) = (east(&m), west(&m));
            assert!(e >= last && e > east(&plain) && e > 2 * wst, "alpha {alpha}: east {e}, west {wst}");
            last = e;
        }
        // No active cell at all (nothing to measure from): the barrier rung again.
        assert_eq!(grow_active(&mask, &vec![false; w * h], 1.0, target, &t), plain);
        // No growth this window: the last growth is kept as the active set.
        assert_eq!(newly_burned(&mask, &mask, &active), active);
        assert_eq!(count(&newly_burned(&plain, &mask, &active), |_| true), 400);
    }

    /// From the whole edge the rim rung is the barrier rung; from part of
    /// it, fire grows from that part; walled in, the area is still met.
    #[test]
    fn the_rim_rung_starts_from_the_recent_edge_only() {
        let (w, h) = (61, 41);
        let mut t = flat(w, h);
        let mut mask = vec![false; w * h];
        let mut east = vec![false; w * h];
        for y in 15..26 {
            for x in 20..31 {
                mask[y * w + x] = true;
                east[y * w + x] = x >= 29;
            }
        }
        let one = |_: usize, _: usize, _: i32, _: i32| 1.0;
        let target = 121 + 300;
        let all_rim = recent_rim(&mask, &mask, &t);
        assert_eq!(count(&all_rim, |_| true), 40, "the block's outer ring of cells");
        assert_eq!(grow_from_rim(&mask, &all_rim, target, &t, &one), grow(&mask, target, &t, rung("barrier"), CALM));
        let rim = recent_rim(&mask, &east, &t);
        assert_eq!(count(&rim, |i| i % w < 29), 0, "only recent cells are rim");
        assert!(count(&rim, |i| i % w == 29) > 0, "a recent cell on the north or south edge is rim too");
        let m = grow_from_rim(&mask, &rim, target, &t, &one);
        assert_eq!(count(&m, |_| true), target);
        assert_eq!(count(&m, |i| i % w < 20), 0, "nothing grows from the west edge");
        // Wall the recent edge into a 17-cell pocket: the pocket is taken,
        // the wall is not, and the rest comes from the whole edge.
        for y in 13..28 {
            t.passable[y * w + 32] = false;
        }
        for x in 28..33 {
            t.passable[13 * w + x] = false;
            t.passable[27 * w + x] = false;
        }
        t.passable[14 * w + 28] = false;
        t.passable[26 * w + 28] = false;
        let m = grow_from_rim(&mask, &recent_rim(&mask, &east, &t), target, &t, &one);
        assert_eq!(count(&m, |_| true), target);
        assert!(m[20 * w + 31] && m[14 * w + 29], "the pocket is taken");
        assert!(count(&m, |i| i % w < 20) > 0, "the rest comes from the other sides");
        assert_eq!(count(&m, |i| !t.passable[i]), 0, "the wall holds");
    }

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

    /// A band with both edges alight, the right one three times as fast:
    /// of eight new columns, six go right and two left.
    #[test]
    fn each_rim_cell_spreads_at_its_own_speed() {
        let (w, h) = (40, 9);
        let t = flat_terrain(w, h);
        let band = |a: usize, b: usize| -> Vec<bool> { (0..w * h).map(|i| (a..b).contains(&(i % w))).collect() };
        let base = band(15, 25);
        let rim: Vec<bool> = (0..w * h).map(|i| i % w == 15 || i % w == 24).collect();
        let speed: Vec<f64> = (0..w * h).map(|i| if i % w == 24 { 3.0 } else { 1.0 }).collect();
        assert_eq!(grow_from_rim_speeds(&base, &rim, &speed, 18 * h, &t), band(13, 31));
        // A rim cell with no speed does not spread: everything goes right.
        let still: Vec<f64> = (0..w * h).map(|i| if i % w == 24 { 3.0 } else { 0.0 }).collect();
        assert_eq!(grow_from_rim_speeds(&base, &rim, &still, 18 * h, &t), band(15, 33));
        // Equal speeds are the plain rim ring.
        let even = vec![2.0; w * h];
        assert_eq!(
            grow_from_rim_speeds(&base, &rim, &even, 18 * h, &t),
            grow_from_rim(&base, &rim, 18 * h, &t, &|_, _, _, _| 1.0)
        );
    }
}
