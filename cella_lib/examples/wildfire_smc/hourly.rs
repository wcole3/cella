//! Hourly weather on the physics ladder (validation E56, ticket DS-010).
//!
//! The ladder's wind rungs (`wind`, `ros_wind`, `ros`) are handed one wind
//! per observation window: a day's vector mean, in which the afternoon
//! upslope wind and the night drainage wind cancel. When the scenario
//! directory holds a `weather.json` (FORMATS.md; written by
//! `validation/scripts/fetch_weather.py`) and a `layers.json`, the rungs
//! here are grown as well. They read the weather hour by hour.
//!
//! | rung | spread rate into a cell |
//! |---|---|
//! | `hday` | the E41 ellipse for the window's vector-mean hourly wind (the `wind` rung on the new source) |
//! | `hwind` | the E41 ellipse for each hour's wind |
//! | `ros_hday` | Rothermel fuel, slope and the window's vector-mean hourly wind (`ros` on the new source) |
//! | `ros_h` | Rothermel fuel, slope and each hour's wind |
//! | `ros_hm` | as `ros_h`, with each hour's dead fuel moisture |
//! | `ros_hm_gust` | as `ros_hm`, with the hour's gust as the wind speed |
//! | `ros_hm_cell` | as `ros_hm`, with the wind interpolated to the cell from the 3 km grid |
//!
//! `hday` and `ros_hday` are controls: the same construction as the
//! existing daily rungs, so a difference from those is the *source* of
//! the wind and a difference from the hourly rungs is its *resolution in
//! time*.
//!
//! **How a window is grown.** The rate into a cell now changes on the
//! hour, so a step's travel time depends on when it starts: a step that
//! begins at 14:40 covers a third of an hour at the 14:00 rate and
//! carries on at the 15:00 rate. The search is the same shortest-arrival
//! search as the rest of the ladder with that one change (rates are never
//! negative, so a later start never arrives earlier, and the search stays
//! exact). The ladder is area-matched, so the rates' absolute size is not
//! used: every rate in the window is multiplied by one number, found by
//! bisection, at which the fire takes the observed area by the window's
//! last hour. What the weather decides is how the window's growth is
//! shared between hours and directions.
//!
//! Each window starts its clock afresh, from the rung's own previous mask
//! (`ignition`) or from the observed mask one window back (`lagged`); the
//! one-number scaling is per window, so there is no one-clock form. The
//! comparison is with the `barrier` rung in the same form.

use std::cell::RefCell;
use std::cmp::Reverse;
use std::collections::{BinaryHeap, HashMap};
use std::path::Path;

use cella_lib::wildfire::rothermel::{self, FuelBed, Moisture};
use cella_lib::wildfire::{anderson_lb, wind_toward_grid_deg};
use serde::Deserialize;

use crate::ladder::{CellSpread, Layers, Ros, STEPS, Terrain};
use crate::load;

/// `weather.json`: hourly weather for one fire. Only what the rungs read.
#[derive(Deserialize)]
pub(crate) struct Weather {
    /// The t0 its hours count from, as the file states it.
    #[serde(default)]
    t0_utc: Option<String>,
    /// Hours since the scenario's t0, consecutive, one row each.
    hours: Vec<f64>,
    mean: Mean,
    grid: CoarseGrid,
    cells: Cells,
}

/// One value per hour for the fire's whole grid.
#[derive(Deserialize)]
struct Mean {
    /// Compass bearing the wind blows from.
    from_deg: Vec<f64>,
    /// 10 m wind, m/s.
    speed_ms: Vec<f64>,
    gust_ms: Vec<f64>,
    /// Dead fuel moistures, percent.
    fm1_pct: Vec<f64>,
    fm10_pct: Vec<f64>,
    fm100_pct: Vec<f64>,
}

/// The coarse grid the per-cell wind is stored on, row 0 north.
#[derive(Deserialize)]
struct CoarseGrid {
    width: usize,
    height: usize,
    cell_size_m: f64,
    /// Where the scenario grid's upper-left corner sits, in coarse cells.
    scenario_upper_left_cells: [f64; 2],
    scenario_cell_size_m: f64,
}

/// Per hour, per coarse cell: wind toward the east and toward the north, m/s.
#[derive(Deserialize)]
struct Cells {
    u_ms: Vec<Vec<f32>>,
    v_ms: Vec<Vec<f32>>,
}

impl Weather {
    /// Read `dir/weather.json`; `None` if the scenario has none.
    pub(crate) fn load(dir: &Path) -> Option<Weather> {
        let path = dir.join("weather.json");
        if !path.exists() {
            return None;
        }
        let wx: Weather = load(&path);
        let n = wx.hours.len();
        let cells = wx.grid.width * wx.grid.height;
        assert!(
            wx.hours.windows(2).all(|p| (p[1] - p[0] - 1.0).abs() < 1e-9)
                && [
                    wx.mean.from_deg.len(),
                    wx.mean.speed_ms.len(),
                    wx.mean.gust_ms.len(),
                    wx.mean.fm1_pct.len(),
                    wx.mean.fm10_pct.len(),
                    wx.mean.fm100_pct.len(),
                    wx.cells.u_ms.len(),
                    wx.cells.v_ms.len()
                ]
                .iter()
                .all(|&len| len == n)
                && wx.cells.u_ms.iter().chain(&wx.cells.v_ms).all(|row| row.len() == cells),
            "{}: rows are not hourly or do not match",
            path.display()
        );
        Some(wx)
    }

    /// The t0 the file says its hours count from, if it says.
    pub(crate) fn t0_utc(&self) -> Option<&str> {
        self.t0_utc.as_deref()
    }

    /// The same weather read `shift_h` hours later: after this, the rows
    /// for hours `[from, to)` are those recorded for `[from + shift_h, to +
    /// shift_h)`. For a truth whose time labels run early (validation E67:
    /// about 34 h on the six-fire pack).
    pub(crate) fn read_later_by(mut self, shift_h: f64) -> Weather {
        for h in &mut self.hours {
            *h -= shift_h;
        }
        self
    }

    /// The rows covering `[from, to)` hours since t0, one per hour.
    fn rows(&self, from: f64, to: f64) -> std::ops::Range<usize> {
        let first = (from - self.hours[0]).round();
        let n = (to - from).round();
        assert!(
            first >= 0.0 && (first + n) as usize <= self.hours.len(),
            "weather.json does not cover hours {from} to {to}"
        );
        first as usize..(first + n) as usize
    }

    /// The hour's wind as a grid vector (+x east, +y south), m/s.
    fn mean_wind(&self, row: usize, gust: bool) -> (f64, f64) {
        let toward = wind_toward_grid_deg(self.mean.from_deg[row]).to_radians();
        let speed = if gust { self.mean.gust_ms[row] } else { self.mean.speed_ms[row] };
        (speed * toward.cos(), speed * toward.sin())
    }

    /// The hour's wind at scenario cell (`x`, `y`), interpolated between
    /// the coarse cells' centres, as a grid vector (+x east, +y south).
    fn cell_wind(&self, row: usize, x: usize, y: usize) -> (f64, f64) {
        let g = &self.grid;
        let per = g.scenario_cell_size_m / g.cell_size_m;
        let fx = (g.scenario_upper_left_cells[0] + (x as f64 + 0.5) * per - 0.5).clamp(0.0, (g.width - 1) as f64);
        let fy = (g.scenario_upper_left_cells[1] + (y as f64 + 0.5) * per - 0.5).clamp(0.0, (g.height - 1) as f64);
        let (x0, y0) = ((fx as usize).min(g.width - 2), (fy as usize).min(g.height - 2));
        let (ax, ay) = (fx - x0 as f64, fy - y0 as f64);
        let at = |v: &[f32]| {
            let p = |cx: usize, cy: usize| f64::from(v[cy * g.width + cx]);
            (1.0 - ay) * ((1.0 - ax) * p(x0, y0) + ax * p(x0 + 1, y0))
                + ay * ((1.0 - ax) * p(x0, y0 + 1) + ax * p(x0 + 1, y0 + 1))
        };
        (at(&self.cells.u_ms[row]), -at(&self.cells.v_ms[row]))
    }
}

/// One hourly rung: where its wind and moisture come from.
#[derive(Clone, Copy)]
pub(crate) struct HourlyRung {
    /// The rung's name from the ignition and lagged.
    pub(crate) names: [&'static str; 2],
    /// Rothermel rates; otherwise the E41 ellipse on open ground.
    ros: bool,
    /// One wind for the whole window: the vector mean of its hours.
    daily: bool,
    /// Each hour's dead fuel moisture; otherwise the fixed scenario.
    moisture: bool,
    /// The hour's gust as the wind speed.
    gust: bool,
    /// Wind interpolated to the cell; otherwise one wind for the grid.
    per_cell: bool,
}

const fn rung(
    names: [&'static str; 2],
    ros: bool,
    daily: bool,
    moisture: bool,
    gust: bool,
    per_cell: bool,
) -> HourlyRung {
    HourlyRung {
        names,
        ros,
        daily,
        moisture,
        gust,
        per_cell,
    }
}

pub(crate) const HOURLY_RUNGS: [HourlyRung; 7] = [
    rung(["hday", "hday_lagged"], false, true, false, false, false),
    rung(["hwind", "hwind_lagged"], false, false, false, false, false),
    rung(["ros_hday", "ros_hday_lagged"], true, true, false, false, false),
    rung(["ros_h", "ros_h_lagged"], true, false, false, false, false),
    rung(["ros_hm", "ros_hm_lagged"], true, false, true, false, false),
    rung(["ros_hm_gust", "ros_hm_gust_lagged"], true, false, true, true, false),
    rung(["ros_hm_cell", "ros_hm_cell_lagged"], true, false, true, false, true),
];

/// One observation window of one rung: the fire ellipse at any cell in
/// any of the window's hours.
pub(crate) struct Window<'a> {
    rung: HourlyRung,
    wx: &'a Weather,
    layers: &'a Layers,
    ros: &'a Ros,
    w: usize,
    rows: std::ops::Range<usize>,
    /// Per hour of the window: the grid-wide wind vector (+x east, +y south), m/s.
    wind: Vec<(f64, f64)>,
    /// Per hour of the window, per fuel model code: the fuel bed at that
    /// hour's moisture. Empty when the rung uses the fixed scenario.
    beds: Vec<Vec<Option<FuelBed>>>,
}

impl<'a> Window<'a> {
    /// The window from `from` to `to` hours since t0.
    pub(crate) fn new(
        rung: HourlyRung,
        wx: &'a Weather,
        t: &Terrain,
        layers: &'a Layers,
        ros: &'a Ros,
        from: f64,
        to: f64,
    ) -> Window<'a> {
        let rows = wx.rows(from, to);
        let mut wind: Vec<(f64, f64)> = rows.clone().map(|row| wx.mean_wind(row, rung.gust)).collect();
        if rung.daily {
            let n = wind.len().max(1) as f64;
            let mean = (wind.iter().map(|v| v.0).sum::<f64>() / n, wind.iter().map(|v| v.1).sum::<f64>() / n);
            wind.fill(mean);
        }
        let beds = if rung.moisture {
            rows.clone()
                .map(|row| {
                    let m = Moisture {
                        dead_1h: wx.mean.fm1_pct[row] / 100.0,
                        dead_10h: wx.mean.fm10_pct[row] / 100.0,
                        dead_100h: wx.mean.fm100_pct[row] / 100.0,
                        ..ros.base
                    };
                    (0..ros.beds.len())
                        .map(|code| {
                            ros.beds[code]
                                .as_ref()
                                .and_then(|_| rothermel::fuel_model(code as u16))
                                .map(|model| FuelBed::new(model, &m))
                        })
                        .collect()
                })
                .collect()
        } else {
            Vec::new()
        };
        Window {
            rung,
            wx,
            layers,
            ros,
            w: t.w,
            rows,
            wind,
            beds,
        }
    }

    /// Hours in the window.
    pub(crate) fn hours(&self) -> usize {
        self.rows.len()
    }

    /// The fire ellipse at cell `i` in the window's hour `k`.
    pub(crate) fn spread(&self, i: usize, k: usize) -> CellSpread {
        let (wx, wy) = if self.rung.per_cell {
            self.wx.cell_wind(self.rows.start + k, i % self.w, i / self.w)
        } else {
            self.wind[k]
        };
        let speed = f64::hypot(wx, wy);
        let toward = if speed > 0.0 { (wx / speed, wy / speed) } else { (1.0, 0.0) };
        if !self.rung.ros {
            // The E41 ellipse (`nulls::ellipse_step_cost`): semi-axes LB and
            // 1, the fire at the rear focus.
            let a = anderson_lb(speed);
            let c = (a * a - 1.0).sqrt();
            return CellSpread {
                head: (a + c) as f32,
                hx: toward.0 as f32,
                hy: toward.1 as f32,
                ecc: (c / a) as f32,
            };
        }
        let code = self.layers.fbfm40[i] as usize;
        let bed = if self.rung.moisture { &self.beds[k][code] } else { &self.ros.beds[code] };
        match bed {
            Some(bed) => self.ros.cell(self.layers, i, bed, true, speed, toward),
            None => CellSpread::NONE,
        }
    }
}

/// When a step of chamfer length `len` that starts at `start` (hours into
/// the window) arrives, the rate in hour `k` being `scale * rate(k)`.
/// Infinite if it does not arrive within `hours`.
fn arrival(start: f64, len: f64, scale: f64, hours: usize, rate: impl Fn(usize) -> f64) -> f64 {
    let (mut at, mut left) = (start, len);
    let mut k = at as usize;
    while k < hours {
        let r = scale * rate(k);
        let room = (k + 1) as f64 - at;
        if r > 0.0 && r * room >= left {
            return at + left / r;
        }
        left -= r.max(0.0) * room;
        at = (k + 1) as f64;
        k += 1;
    }
    f64::INFINITY
}

/// Grow `mask` to `target` cells over a window of `hours` hours, the fire
/// ellipse at cell `i` in hour `k` given by `spread(i, k)`. All rates are
/// scaled by the one number at which `target` is reached by the window's
/// end; cells are taken in order of arrival. Returns fewer than `target`
/// cells only if no more can be reached at any speed.
pub(crate) fn grow_hourly(
    mask: &[bool],
    target: usize,
    t: &Terrain,
    hours: usize,
    spread: impl Fn(usize, usize) -> CellSpread,
) -> Vec<bool> {
    grow_hourly_from(mask, None, target, t, hours, &spread)
}

/// [`grow_hourly`] with the fire starting only from the cells of `mask`
/// that are in `starts` (E60's rim rungs); `None`: from all of its edge.
/// If `target` cannot be reached from those cells at any speed, the rest
/// is grown from the whole edge of what was reached.
pub(crate) fn grow_hourly_from(
    mask: &[bool],
    starts: Option<&[bool]>,
    target: usize,
    t: &Terrain,
    hours: usize,
    spread: &impl Fn(usize, usize) -> CellSpread,
) -> Vec<bool> {
    let have = mask.iter().filter(|&&b| b).count();
    let mut out = mask.to_vec();
    if target <= have || hours == 0 {
        return out;
    }
    let need = target - have;
    let neighbours = |i: usize| {
        let (x, y) = ((i % t.w) as i32, (i / t.w) as i32);
        STEPS.iter().filter_map(move |&(dx, dy, len)| {
            let (nx, ny) = (x + dx, y + dy);
            (nx >= 0 && ny >= 0 && (nx as usize) < t.w && (ny as usize) < t.h)
                .then(|| (ny as usize * t.w + nx as usize, dx, dy, len))
        })
    };
    // Only the mask's edge can start a step.
    let edge: Vec<usize> = (0..mask.len())
        .filter(|&i| mask[i] && starts.is_none_or(|s| s[i]))
        .filter(|&i| neighbours(i).any(|(ni, ..)| !mask[ni] && t.passable[ni]))
        .collect();
    let cache: RefCell<HashMap<u64, CellSpread>> = RefCell::new(HashMap::new());
    let rate = |to: usize, k: usize, dx: i32, dy: i32| {
        let key = (to * hours + k) as u64;
        let s = *cache.borrow_mut().entry(key).or_insert_with(|| spread(to, k));
        s.toward(dx, dy)
    };
    let mut best = vec![f64::INFINITY; mask.len()];
    let mut done = vec![false; mask.len()];
    let mut touched: Vec<usize> = Vec::new();
    // The cells newly taken at one scale, in order of arrival, at most `need`.
    let mut run = |scale: f64| -> Vec<usize> {
        for &i in &touched {
            best[i] = f64::INFINITY;
            done[i] = false;
        }
        touched.clear();
        let mut heap: BinaryHeap<Reverse<(u64, usize)>> = BinaryHeap::new();
        for &i in &edge {
            best[i] = 0.0;
            touched.push(i);
            heap.push(Reverse((0.0f64.to_bits(), i)));
        }
        let mut order = Vec::new();
        while let Some(Reverse((bits, i))) = heap.pop() {
            if done[i] {
                continue;
            }
            done[i] = true;
            if !mask[i] {
                order.push(i);
                if order.len() == need {
                    break;
                }
            }
            let at = f64::from_bits(bits);
            for (ni, dx, dy, len) in neighbours(i) {
                if mask[ni] || done[ni] || !t.passable[ni] {
                    continue;
                }
                let next = arrival(at, len, scale, hours, |k| rate(ni, k, dx, dy));
                if next < best[ni] {
                    if best[ni].is_infinite() {
                        touched.push(ni);
                    }
                    best[ni] = next;
                    heap.push(Reverse((next.to_bits(), ni)));
                }
            }
        }
        order
    };
    // Bracket the scale, then bisect.
    const STEP: f64 = 8.0;
    let (mut lo, mut hi) = (1.0f64, 1.0f64);
    let mut reached = run(hi).len() >= need;
    if reached {
        for _ in 0..80 {
            lo = hi / STEP;
            if run(lo).len() < need {
                break;
            }
            hi = lo;
        }
    } else {
        for _ in 0..80 {
            lo = hi;
            hi *= STEP;
            if run(hi).len() >= need {
                reached = true;
                break;
            }
        }
    }
    if reached {
        for _ in 0..20 {
            let mid = (lo * hi).sqrt();
            if run(mid).len() >= need {
                hi = mid;
            } else {
                lo = mid;
            }
        }
    }
    let taken = run(hi);
    let short = taken.len() < need;
    for i in taken {
        out[i] = true;
    }
    if short && starts.is_some() {
        return grow_hourly_from(&out, None, target, t, hours, spread);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ladder::{Front, flat_terrain};

    fn seed(w: usize, h: usize, x: usize, y: usize) -> Vec<bool> {
        let mut m = vec![false; w * h];
        m[y * w + x] = true;
        m
    }

    fn count(m: &[bool], keep: impl Fn(usize) -> bool) -> usize {
        m.iter().enumerate().filter(|&(i, &b)| b && keep(i)).count()
    }

    fn ellipse(head: f32, hx: f32, hy: f32, ecc: f32) -> CellSpread {
        CellSpread { head, hx, hy, ecc }
    }

    /// A step that starts late in an hour finishes at the next hour's rate.
    #[test]
    fn a_step_carries_over_the_hour() {
        // 0.25 h left at rate 4 covers 1 of 3; the other 2 at rate 1 take 2 h.
        let at = arrival(0.75, 3.0, 1.0, 5, |k| if k == 0 { 4.0 } else { 1.0 });
        assert!((at - 3.0).abs() < 1e-12);
        // An hour of no spread is waited out.
        let at = arrival(0.5, 3.0, 1.0, 5, |k| if k == 1 { 0.0 } else { 3.0 });
        assert!((at - 2.5).abs() < 1e-12);
        // Not within the window.
        assert!(arrival(0.0, 3.0, 1.0, 2, |_| 1.0).is_infinite());
        // The scale multiplies every hour's rate.
        assert!((arrival(0.0, 3.0, 3.0, 2, |_| 1.0) - 1.0).abs() < 1e-12);
    }

    /// With the same rates every hour the hourly search is the ordinary
    /// one: same cells, whatever the number of hours.
    #[test]
    fn constant_weather_grows_the_ordinary_front() {
        let (w, h) = (61, 41);
        let mut t = flat_terrain(w, h);
        for y in 5..30 {
            t.passable[y * w + 40] = false;
        }
        // Rates with no simple ratios, so no two arrivals tie.
        let field = |i: usize| ellipse(1.0 + 0.37 * (i % 7) as f32 + 0.011 * (i % 13) as f32, 0.6, 0.8, 0.5);
        let start = seed(w, h, 30, 20);
        let mut front = Front::new(&start);
        front.advance_by(700, &t, |_, to, dx, dy| field(to).toward(dx, dy));
        for hours in [1, 24] {
            let got = grow_hourly(&start, 700, &t, hours, |i, _| field(i));
            assert_eq!(count(&got, |_| true), 700);
            let differ = (0..w * h).filter(|&i| got[i] != front.mask()[i]).count();
            assert!(differ <= 2, "{hours} h: {differ} cells differ");
        }
    }

    /// Wind east for the first half of the window and south for the
    /// second: fire runs east, then south from where it had got to, so
    /// the south-east holds far more of it than the north-west.
    #[test]
    fn a_wind_shift_turns_the_fire() {
        let (w, h) = (81, 81);
        let t = flat_terrain(w, h);
        let start = seed(w, h, 40, 40);
        let shift = |_: usize, k: usize| if k < 12 { ellipse(1.0, 1.0, 0.0, 0.9) } else { ellipse(1.0, 0.0, 1.0, 0.9) };
        let got = grow_hourly(&start, 600, &t, 24, shift);
        assert_eq!(count(&got, |_| true), 600);
        let se = count(&got, |i| i % w > 40 && i / w > 40);
        let nw = count(&got, |i| i % w < 40 && i / w < 40);
        assert!(se > 20 * nw.max(1), "south-east {se}, north-west {nw}");
        // An hour with ten times the rate does ten times the work: with a
        // fast east wind for one hour in 24 and a slow south wind for the
        // rest, the fire still gets further east than a twenty-fourth.
        let burst =
            |_: usize, k: usize| if k == 3 { ellipse(23.0, 1.0, 0.0, 0.9) } else { ellipse(1.0, 0.0, 1.0, 0.9) };
        let got = grow_hourly(&start, 600, &t, 24, burst);
        let east = (0..w * h).filter(|&i| got[i]).map(|i| i % w).max().unwrap() - 40;
        let south = (0..w * h).filter(|&i| got[i]).map(|i| i / w).max().unwrap() - 40;
        assert!(east * 2 > south && south * 2 > east, "east {east}, south {south}");
    }

    /// Started from part of the edge, fire grows from that part; if that
    /// part is walled in, the rest of the area comes from the whole edge.
    #[test]
    fn hourly_growth_can_start_from_part_of_the_edge() {
        let (w, h) = (41, 41);
        let mut t = flat_terrain(w, h);
        let mut mask = vec![false; w * h];
        let mut east = vec![false; w * h];
        for y in 15..26 {
            for x in 15..26 {
                mask[y * w + x] = true;
                east[y * w + x] = x == 25;
            }
        }
        let calm = |_: usize, _: usize| ellipse(1.0, 1.0, 0.0, 0.0);
        let got = grow_hourly_from(&mask, Some(&east), 121 + 150, &t, 6, &calm);
        assert_eq!(count(&got, |_| true), 271);
        assert_eq!(count(&got, |i| i % w < 15), 0, "nothing grows from the west edge");
        assert!((0..w * h).all(|i| !mask[i] || got[i]));
        // Wall the east edge into a 15-cell pocket: the area is still met,
        // from the other sides.
        for y in 13..28 {
            t.passable[y * w + 27] = false;
        }
        for x in 24..28 {
            t.passable[13 * w + x] = false;
            t.passable[27 * w + x] = false;
        }
        t.passable[14 * w + 24] = false;
        t.passable[26 * w + 24] = false;
        let got = grow_hourly_from(&mask, Some(&east), 271, &t, 6, &calm);
        assert_eq!(count(&got, |_| true), 271);
        assert!(got[20 * w + 26], "the pocket is taken");
        assert!(count(&got, |i| i % w < 15) > 0);
        assert_eq!(count(&got, |i| !t.passable[i]), 0);
    }

    /// The target is met exactly, barriers are never entered, and a
    /// pocket that cannot be reached leaves the mask short, not wrong.
    #[test]
    fn hourly_growth_is_area_matched_and_obeys_barriers() {
        let (w, h) = (41, 41);
        let mut t = flat_terrain(w, h);
        for y in 0..h {
            t.passable[y * w + 25] = false;
        }
        let start = seed(w, h, 10, 20);
        let field = |_: usize, k: usize| ellipse(1.0 + k as f32, 1.0, 0.0, 0.5);
        let got = grow_hourly(&start, 333, &t, 6, field);
        assert_eq!(count(&got, |_| true), 333);
        assert_eq!(count(&got, |i| i % w >= 25), 0);
        let all = grow_hourly(&start, w * h, &t, 6, field);
        assert_eq!(count(&all, |_| true), 25 * h);
        // Growing from a grown mask keeps it.
        let more = grow_hourly(&got, 500, &t, 6, field);
        assert_eq!(count(&more, |_| true), 500);
        assert!((0..w * h).all(|i| !got[i] || more[i]));
    }

    fn weather(hours: usize, from_deg: f64, speed: f64) -> Weather {
        Weather {
            t0_utc: None,
            hours: (0..hours).map(|k| k as f64).collect(),
            mean: Mean {
                from_deg: vec![from_deg; hours],
                speed_ms: vec![speed; hours],
                gust_ms: vec![2.0 * speed; hours],
                fm1_pct: vec![6.0; hours],
                fm10_pct: vec![7.0; hours],
                fm100_pct: vec![8.0; hours],
            },
            grid: CoarseGrid {
                width: 3,
                height: 3,
                cell_size_m: 3000.0,
                scenario_upper_left_cells: [1.0, 1.0],
                scenario_cell_size_m: 30.0,
            },
            // Toward the east at 2 m/s in the west column, 6 m/s in the east.
            cells: Cells {
                u_ms: vec![vec![2.0, 4.0, 6.0, 2.0, 4.0, 6.0, 2.0, 4.0, 6.0]; hours],
                v_ms: vec![vec![0.0; 9]; hours],
            },
        }
    }

    /// A wind from the west blows toward +x; the per-cell wind is
    /// interpolated between coarse cell centres; a day of opposite winds
    /// averages to calm for the daily control but not for the hourly rung.
    #[test]
    fn weather_is_read_in_grid_axes() {
        let wx = weather(24, 270.0, 5.0);
        let (x, y) = wx.mean_wind(0, false);
        assert!((x - 5.0).abs() < 1e-9 && y.abs() < 1e-9);
        assert!((wx.mean_wind(0, true).0 - 10.0).abs() < 1e-9);
        // The scenario grid (100 cells of 30 m) is the middle coarse cell:
        // its west edge is halfway between the 2 and 4 m/s centres.
        let (u, v) = wx.cell_wind(0, 0, 50);
        assert!((u - 3.0).abs() < 0.02 && v.abs() < 1e-9, "{u}");
        let (u, _) = wx.cell_wind(0, 99, 50);
        assert!((u - 5.0).abs() < 0.02, "{u}");
        assert_eq!(wx.rows(3.0, 9.0), 3..9);
    }

    /// The hourly Rothermel rung with every hour's wind and moisture the
    /// same as the daily rung's is the daily rung.
    #[test]
    fn steady_weather_matches_the_daily_spread_rate_rung() {
        use crate::ladder::{ROS_RUNGS, Wind, flat_layers};
        let (w, h) = (100, 100);
        let mut t = flat_terrain(w, h);
        for y in 0..h {
            for x in 0..w {
                t.elevation[y * w + x] = (x as f32) * 6.0 + (y as f32) * 3.0;
            }
        }
        let l = flat_layers(w, h, 122);
        let ros = Ros::new(&t, &l, "d2l2");
        let wx = weather(24, 300.0, 4.0);
        let by_name = |name: &str| *HOURLY_RUNGS.iter().find(|r| r.names[0] == name).unwrap();
        let wind = Wind {
            toward_rad: wind_toward_grid_deg(300.0).to_radians(),
            lb: anderson_lb(4.0),
            speed_ms: 4.0,
        };
        let daily = ros.field(&l, *ROS_RUNGS.iter().find(|r| r.names[0] == "ros").unwrap(), wind);
        for name in ["ros_hday", "ros_h", "ros_hm"] {
            let win = Window::new(by_name(name), &wx, &t, &l, &ros, 0.0, 24.0);
            assert_eq!(win.hours(), 24);
            for i in [0, 4_950, 9_999] {
                let (a, b) = (win.spread(i, 7), daily[i]);
                assert!((a.head - b.head).abs() < 1e-4 * b.head, "{name}: {} vs {}", a.head, b.head);
                assert!((a.hx - b.hx).abs() < 1e-4 && (a.hy - b.hy).abs() < 1e-4 && (a.ecc - b.ecc).abs() < 1e-4);
            }
        }
        // The gust rung feels twice the wind, so it heads faster.
        let gust = Window::new(by_name("ros_hm_gust"), &wx, &t, &l, &ros, 0.0, 24.0);
        assert!(gust.spread(4_950, 0).head > 1.5 * daily[4_950].head);
        // The E41 ellipse rung matches `ellipse_step_cost`.
        let e41 = Window::new(by_name("hwind"), &wx, &t, &l, &ros, 0.0, 24.0).spread(0, 0);
        for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (1, 1), (-1, 1)] {
            let (fx, fy) = (f64::from(dx), f64::from(dy));
            let want = f64::hypot(fx, fy) / crate::nulls::ellipse_step_cost(fx, fy, wind.toward_rad, wind.lb);
            assert!((e41.toward(dx, dy) - want).abs() < 1e-5 * want, "({dx}, {dy})");
        }
    }

    /// Read 34 h later, the window's wind is the one recorded 34 h on.
    #[test]
    fn weather_can_be_read_later() {
        let mut wx = weather(72, 270.0, 3.0);
        for k in 34..72 {
            wx.mean.from_deg[k] = 180.0;
        }
        assert_eq!(wx.rows(0.0, 24.0), 0..24);
        let later = wx.read_later_by(34.0);
        assert_eq!(later.rows(0.0, 24.0), 34..58);
        assert!(later.rows(0.0, 24.0).all(|row| later.mean.from_deg[row] == 180.0));
    }
}
