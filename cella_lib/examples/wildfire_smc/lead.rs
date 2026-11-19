//! Forecasts scored more than one observation ahead (validation E61,
//! ticket DS-031).
//!
//! A forecast is **issued** at an observation: every member has just been
//! rebuilt from that observed perimeter. It is scored at each of the next
//! `lead` observations without seeing any of them. For a forecast issued
//! from the observed mask `base` and scored `lead` observations later
//! against the observed mask `obs`:
//!
//! - **target** = everything observed to burn since the forecast was
//!   issued, `obs \ base`;
//! - **forecast growth** = everything the forecaster added since then,
//!   `forecast \ base`.
//!
//! At lead 1 these are the E53 growth sets of a re-seeded forecaster
//! (`growth.rs`), and the strict and space-tolerant counts are the same
//! counts. The time-tolerant scores of `growth.rs` are not carried over: a
//! multi-day target already spans several steps.
//!
//! Beside the scores, each window records how much of the growth lies
//! nearer to the **live rim** (the part of the issuing perimeter's edge
//! that burned in the window before it) than to the rest of that edge. For
//! the truth, that is how long the dead flanks stayed dead.
//!
//! Scores are **pooled over windows** per lead (sum the counts, then
//! divide), as in `growth.rs`.
//!
//! [`run_forecast_rings`] (validation E63, ticket DS-032) scores the two
//! rings as forecasters in their own right, with no model: instead of the
//! observed area they are given an area forecast from the fire's own recent
//! growth ([`AreaSource`]).

use rayon::prelude::*;
use serde::Serialize;

use crate::feds::{Feds, Layer};
use crate::ladder::{
    CALM, RUNGS, Terrain, area_matched, grow, grow_from_rim, grow_from_rim_speeds, newly_burned, recent_rim,
};
use crate::nulls::chamfer_from;
use crate::{Truth, mask_at};

/// What a forecast is issued from: the observed perimeter, and which part
/// of its edge is live.
pub(crate) struct Issue {
    pub(crate) hours: f64,
    /// The observed burned mask the forecast starts from.
    pub(crate) base: Vec<bool>,
    /// The cells of `base` that burned in the window before it and touch
    /// passable ground outside it (what `SMC_SEED_RIM=recent` lights).
    pub(crate) live: Vec<bool>,
    /// Per cell: the live rim is at least as near as the rest of the edge.
    near_live: Vec<bool>,
    /// Per cell: chamfer distance to the live rim, in thirds of a cell
    /// (`chamfer_from`'s 3-4 mask).
    live_dist: Vec<u32>,
    /// Observation time (hours) and burned cells of every observation up
    /// to and including this one, oldest first: what an area forecast made
    /// when the forecast is issued may use.
    history: Vec<(f64, u64)>,
}

impl Issue {
    /// `recent` is what burned in the window that ended at `base` (or, if
    /// nothing did, the last cells that did; the whole of `base` at the
    /// ignition).
    pub(crate) fn new(hours: f64, base: &[bool], recent: &[bool], t: &Terrain) -> Issue {
        let live = recent_rim(base, recent, t);
        let edge = recent_rim(base, base, t);
        let dead: Vec<bool> = edge.iter().zip(&live).map(|(&e, &l)| e && !l).collect();
        let (d_live, d_dead) = (chamfer_from(&live, t.w, t.h), chamfer_from(&dead, t.w, t.h));
        let near_live = d_live.iter().zip(&d_dead).map(|(&l, &d)| l <= d).collect();
        Issue {
            hours,
            base: base.to_vec(),
            live,
            near_live,
            live_dist: d_live,
            history: vec![(hours, count(base.iter().copied()))],
        }
    }

    /// The same issue, knowing the fire's area at the earlier observations
    /// too (`history` ends with this one).
    pub(crate) fn with_history(mut self, history: &[(f64, u64)]) -> Issue {
        assert_eq!(history.last(), self.history.last(), "the history ends at the issuing observation");
        self.history = history.to_vec();
        self
    }

    /// The area this fire is forecast to have at `hours` if it keeps
    /// growing at the rate of the window before the forecast ("the same
    /// growth as yesterday", E63). At the ignition, with no window before,
    /// no growth.
    pub(crate) fn area_from_yesterday(&self, hours: f64) -> usize {
        let base = self.history.last().map_or(0, |&(_, a)| a);
        (base + forecast_growth(&self.history, hours, 1, 1.0).unwrap_or(0)) as usize
    }

    /// The plain ring: `base` grown evenly over passable ground to `target`
    /// cells (the ladder's lagged `barrier` rung).
    pub(crate) fn ring(&self, target: usize, t: &Terrain) -> Vec<bool> {
        let barrier = *RUNGS.iter().find(|r| r.name == "barrier").expect("the barrier rung exists");
        grow(&self.base, target, t, barrier, CALM)
    }

    /// The rim ring: the same, fire starting only from the live rim (the
    /// ladder's lagged `rim` rung).
    pub(crate) fn rim_ring(&self, target: usize, t: &Terrain) -> Vec<bool> {
        grow_from_rim(&self.base, &self.live, target, t, &|_, _, _, _| 1.0)
    }
}

/// One forecaster, one forecast, one lead: the counts every pooled score
/// is built from.
#[derive(Serialize, Clone, Debug, PartialEq)]
pub(crate) struct LeadWindow {
    pub(crate) lead: usize,
    pub(crate) issued_hours: f64,
    pub(crate) hours: f64,
    /// Cells observed to burn since the forecast was issued.
    pub(crate) obs_growth: u64,
    /// Cells the forecaster added since then.
    pub(crate) fc_growth: u64,
    pub(crate) hit: u64,
    /// Forecast growth cells within the tolerance of a target cell.
    pub(crate) fc_near_target: u64,
    /// Target cells within the tolerance of a forecast growth cell.
    pub(crate) target_near_fc: u64,
    /// Target cells nearer the live rim than the rest of the edge.
    pub(crate) obs_from_live: u64,
    /// Forecast growth cells nearer the live rim than the rest of the edge.
    pub(crate) fc_from_live: u64,
    pub(crate) fc_area: u64,
    pub(crate) obs_area: u64,
    /// IoU of the whole forecast mask against the whole observed mask.
    pub(crate) cumulative_iou: f64,
}

fn count(mask: impl Iterator<Item = bool>) -> u64 {
    mask.filter(|&b| b).count() as u64
}

/// Cells of the grid within `tol_cells` (Euclidean, cell centres) of `mask`.
fn within(mask: &[bool], w: usize, h: usize, tol_cells: f64) -> Vec<bool> {
    crate::growth::within(mask, w, h, tol_cells)
}

/// Score one forecast mask at one lead. `w`/`h` are the grid's.
pub(crate) fn score(
    issue: &Issue,
    lead: usize,
    hours: f64,
    obs: &[bool],
    forecast: &[bool],
    (w, h): (usize, usize),
    tol_cells: f64,
) -> LeadWindow {
    let target: Vec<bool> = obs.iter().zip(&issue.base).map(|(&o, &b)| o && !b).collect();
    let fg: Vec<bool> = forecast.iter().zip(&issue.base).map(|(&f, &b)| f && !b).collect();
    let near_target = within(&target, w, h, tol_cells);
    let near_fc = within(&fg, w, h, tol_cells);
    let both = |a: &[bool], b: &[bool]| count(a.iter().zip(b).map(|(&x, &y)| x && y));
    let (inter, union) = forecast.iter().zip(obs).fold((0u64, 0u64), |(i, u), (&f, &o)| {
        (i + u64::from(f && o), u + u64::from(f || o))
    });
    LeadWindow {
        lead,
        issued_hours: issue.hours,
        hours,
        obs_growth: count(target.iter().copied()),
        fc_growth: count(fg.iter().copied()),
        hit: both(&fg, &target),
        fc_near_target: both(&fg, &near_target),
        target_near_fc: both(&target, &near_fc),
        obs_from_live: both(&target, &issue.near_live),
        fc_from_live: both(&fg, &issue.near_live),
        fc_area: count(forecast.iter().copied()),
        obs_area: count(obs.iter().copied()),
        cumulative_iou: if union == 0 { 1.0 } else { inter as f64 / union as f64 },
    }
}

/// The ensemble's burn probability at one lead, scored as a probability
/// (validation E76) over the cells outside the issuing perimeter. "No
/// growth" gives every such cell zero, so its sum of squared errors is
/// `burned`, and a forecast's Brier skill against it is `1 - sse / burned`
/// (pooled over windows: one minus the ratio of the sums).
#[derive(Serialize, Clone, Debug, PartialEq)]
pub(crate) struct ProbWindow {
    pub(crate) lead: usize,
    pub(crate) issued_hours: f64,
    pub(crate) hours: f64,
    /// Cells outside the issuing perimeter, burnable or not.
    pub(crate) cells: u64,
    /// Of those, observed burned by `hours`.
    pub(crate) burned: u64,
    /// Sum over those cells of (probability - outcome) squared.
    pub(crate) sse: f64,
    /// Sum over those cells of the probability: the growth the forecast
    /// expects, in cells.
    pub(crate) expected: f64,
    /// The same cells counted by distance from the live rim (rows:
    /// [`DIST_BIN_M`]-metre steps, the distance divided by it and rounded,
    /// at least 1, so row 0 is empty; the last row is everything farther)
    /// and by forecast probability (columns: exactly zero, then tenths,
    /// column k holding probabilities above (k-1)/10 up to k/10).
    pub(crate) hist_cells: Vec<Vec<u32>>,
    /// Of the cells in each bin, those observed burned.
    pub(crate) hist_burned: Vec<Vec<u32>>,
}

/// Width of a distance row of [`ProbWindow`]'s histograms, metres: the
/// cell of the hundred-fire set the distance tables are counted on (E75).
pub(crate) const DIST_BIN_M: f64 = 125.0;
/// Distance rows: 0 (unused), 1..=80 (to 10 km), 81 (farther).
pub(crate) const DIST_ROWS: usize = 82;
/// Probability columns: zero, then ten tenths.
pub(crate) const PROB_COLS: usize = 11;

/// Score a burn-probability map at one lead. See [`ProbWindow`].
pub(crate) fn score_probability(
    issue: &Issue,
    lead: usize,
    hours: f64,
    obs: &[bool],
    prob: &[f32],
    cell_m: f64,
) -> ProbWindow {
    let mut out = ProbWindow {
        lead,
        issued_hours: issue.hours,
        hours,
        cells: 0,
        burned: 0,
        sse: 0.0,
        expected: 0.0,
        hist_cells: vec![vec![0; PROB_COLS]; DIST_ROWS],
        hist_burned: vec![vec![0; PROB_COLS]; DIST_ROWS],
    };
    let outside = prob.iter().zip(obs).zip(&issue.live_dist).zip(&issue.base).filter(|&(_, &b)| !b);
    for (((&p, &o), &d), _) in outside {
        let (p, y) = (f64::from(p), f64::from(u8::from(o)));
        out.cells += 1;
        out.burned += u64::from(o);
        out.sse += (p - y) * (p - y);
        out.expected += p;
        let metres = f64::from(d) / 3.0 * cell_m;
        let row = ((metres / DIST_BIN_M).round() as usize).clamp(1, DIST_ROWS - 1);
        let col = if p <= 0.0 { 0 } else { ((p * 10.0).ceil() as usize).clamp(1, PROB_COLS - 1) };
        out.hist_cells[row][col] += 1;
        out.hist_burned[row][col] += u32::from(o);
    }
    out
}

/// One forecaster at one lead, pooled over its windows.
#[derive(Serialize)]
pub(crate) struct LeadArm {
    pub(crate) arm: String,
    pub(crate) lead: usize,
    pub(crate) pooled_iou: Option<f64>,
    pub(crate) pooled_precision_tol: Option<f64>,
    pub(crate) pooled_recall_tol: Option<f64>,
    pub(crate) pooled_f1_tol: Option<f64>,
    /// Share of the forecast growth nearer the live rim than the rest of
    /// the issuing perimeter's edge.
    pub(crate) fc_share_from_live: Option<f64>,
    /// The same share for what was observed to burn (the same for every
    /// arm at a lead; repeated so a row stands on its own).
    pub(crate) obs_share_from_live: Option<f64>,
    pub(crate) mean_cumulative_iou: Option<f64>,
    /// Mean of |ln(forecast area / observed area)| over windows.
    pub(crate) mean_abs_log_area_ratio: Option<f64>,
    /// Mean of |ln(forecast growth / observed growth)| over the windows
    /// where both grew.
    pub(crate) mean_abs_log_growth_ratio: Option<f64>,
    pub(crate) windows: Vec<LeadWindow>,
}

/// The `lead` block of a report.
#[derive(Serialize)]
pub(crate) struct LeadReport {
    pub(crate) max_lead: usize,
    pub(crate) tolerance_m: f64,
    pub(crate) arms: Vec<LeadArm>,
    /// E76: the ensemble's burn probability scored as a probability, one
    /// entry per forecast and lead. Empty (and left out) where there is
    /// no ensemble, as in `nulls` mode.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub(crate) probability: Vec<ProbWindow>,
}

fn ratio(num: u64, den: u64) -> Option<f64> {
    (den > 0).then(|| num as f64 / den as f64)
}

fn summarise(arm: &str, lead: usize, windows: Vec<LeadWindow>) -> LeadArm {
    let sum = |f: &dyn Fn(&LeadWindow) -> u64| windows.iter().map(f).sum::<u64>();
    let (obs, fc, hit) = (sum(&|s| s.obs_growth), sum(&|s| s.fc_growth), sum(&|s| s.hit));
    let p_tol = ratio(sum(&|s| s.fc_near_target), fc);
    let r_tol = ratio(sum(&|s| s.target_near_fc), obs);
    let mean_of = |vals: Vec<f64>| (!vals.is_empty()).then(|| vals.iter().sum::<f64>() / vals.len() as f64);
    let log_ratio = |a: u64, b: u64| (a > 0 && b > 0).then(|| (a as f64 / b as f64).ln().abs());
    LeadArm {
        arm: arm.to_string(),
        lead,
        pooled_iou: ratio(hit, obs + fc - hit),
        pooled_precision_tol: p_tol,
        pooled_recall_tol: r_tol,
        pooled_f1_tol: match (p_tol, r_tol) {
            (Some(p), Some(r)) if p + r > 0.0 => Some(2.0 * p * r / (p + r)),
            (Some(_), Some(_)) => Some(0.0),
            _ => None,
        },
        fc_share_from_live: ratio(sum(&|s| s.fc_from_live), fc),
        obs_share_from_live: ratio(sum(&|s| s.obs_from_live), obs),
        mean_cumulative_iou: mean_of(windows.iter().map(|s| s.cumulative_iou).collect()),
        mean_abs_log_area_ratio: mean_of(windows.iter().filter_map(|s| log_ratio(s.fc_area, s.obs_area)).collect()),
        mean_abs_log_growth_ratio: mean_of(
            windows.iter().filter_map(|s| log_ratio(s.fc_growth, s.obs_growth)).collect(),
        ),
        windows,
    }
}

/// The forecasters scored at every lead, in report order: the ensemble's
/// consensus; the same handed the observed area; the plain ring and the rim
/// ring, both handed the observed area; "no growth since the forecast was
/// issued", which only its cumulative IoU says anything about; and two
/// that take their area from "the same growth as yesterday" (E63, E66):
/// the ensemble's burn probability cut at that area, and the rim ring
/// grown to it.
pub(crate) const ARMS: [&str; 7] = [
    "consensus",
    "consensus_area_matched",
    "ring",
    "rim",
    "persistence",
    "consensus_area_yesterday",
    "rim_yesterday",
];

/// Collects the windows of every forecaster and pools them per lead.
pub(crate) struct LeadTracker {
    max_lead: usize,
    tol_m: f64,
    tol_cells: f64,
    cell_m: f64,
    arms: Vec<&'static str>,
    /// `[arm][lead - 1]`.
    windows: Vec<Vec<Vec<LeadWindow>>>,
    probability: Vec<ProbWindow>,
}

impl LeadTracker {
    pub(crate) fn new(arms: &[&'static str], max_lead: usize, tol_m: f64, cell_m: f64) -> Self {
        LeadTracker {
            max_lead,
            tol_m,
            tol_cells: tol_m / cell_m,
            cell_m,
            arms: arms.to_vec(),
            windows: vec![vec![Vec::new(); max_lead]; arms.len()],
            probability: Vec::new(),
        }
    }

    pub(crate) fn push(&mut self, arm: &str, window: LeadWindow) {
        let i = self.arms.iter().position(|&a| a == arm).expect("a registered arm");
        assert!((1..=self.max_lead).contains(&window.lead), "lead within 1..=max_lead");
        self.windows[i][window.lead - 1].push(window);
    }

    /// Score every arm of [`ARMS`] for the forecast issued at `issue` and
    /// read `lead` observations later: `prob` is the ensemble's burn
    /// probability at that time, `obs` the observed mask.
    pub(crate) fn push_forecast(
        &mut self,
        issue: &Issue,
        lead: usize,
        hours: f64,
        obs: &[bool],
        prob: &[f32],
        t: &Terrain,
    ) {
        let n = obs.iter().filter(|&&b| b).count();
        let consensus: Vec<bool> = prob.iter().map(|&p| p >= 0.5).collect();
        let forecast_n = issue.area_from_yesterday(hours);
        let masks = [
            consensus,
            area_matched(prob, t.w, t.h, n),
            issue.ring(n, t),
            issue.rim_ring(n, t),
            issue.base.clone(),
            area_matched(prob, t.w, t.h, forecast_n),
            issue.rim_ring(forecast_n, t),
        ];
        for (arm, mask) in ARMS.iter().zip(&masks) {
            let window = score(issue, lead, hours, obs, mask, (t.w, t.h), self.tol_cells);
            self.push(arm, window);
        }
        self.probability.push(score_probability(issue, lead, hours, obs, prob, self.cell_m));
    }

    pub(crate) fn finish(self) -> LeadReport {
        let arms = self
            .arms
            .iter()
            .zip(self.windows)
            .flat_map(|(&arm, by_lead)| {
                by_lead
                    .into_iter()
                    .enumerate()
                    .map(move |(k, windows)| summarise(arm, k + 1, windows))
            })
            .collect();
        LeadReport {
            max_lead: self.max_lead,
            tolerance_m: self.tol_m,
            arms,
            probability: self.probability,
        }
    }
}

/// Where a ring gets the area it grows to (ticket DS-032).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum AreaSource {
    /// The observed area at the scored time. A ceiling, not a forecast.
    Observed,
    /// The fire's own growth before the forecast was issued, carried
    /// forward: its mean daily growth over the last `windows` observation
    /// windows, each day ahead growing `damping` times as much as the day
    /// before it (`1.0`: the same every day).
    Rate { windows: usize, damping: f64 },
}

/// Cells a forecaster expects the fire to add between the last entry of
/// `history` (observation time in hours, burned cells; oldest first) and
/// `hours`, from the mean growth rate of the last `windows` windows. Day
/// `d` ahead (from 1) grows `damping^d` times that rate's daily growth; a
/// part day counts in proportion. `None` with no earlier observation to
/// take a rate from (a forecast issued at the ignition).
pub(crate) fn forecast_growth(history: &[(f64, u64)], hours: f64, windows: usize, damping: f64) -> Option<u64> {
    let k = history.len().checked_sub(1).filter(|&k| k > 0 && windows > 0)?;
    let ((t0, a0), (t1, a1)) = (history[k - windows.min(k)], history[k]);
    let per_day = a1.saturating_sub(a0) as f64 / (t1 - t0) * 24.0;
    let days = ((hours - t1) / 24.0).max(0.0);
    let whole = days.floor();
    let full_days: f64 = (1..=whole as i32).map(|d| damping.powi(d)).sum();
    let part_day = (days - whole) * damping.powi(whole as i32 + 1);
    Some((per_day * (full_days + part_day)).round() as u64)
}

/// The `damped` area source's damping when `SMC_AREA_DAMPING` is not set:
/// each day ahead grows this many times the day before. Fitted on the four
/// calibration fires' area series alone (TEST_PLAN, E63).
pub(crate) const DEFAULT_AREA_DAMPING: f64 = 0.85;

/// The shape a no-model forecaster grows (validation E63, E64).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Shape {
    /// The whole edge, evenly.
    Ring,
    /// The live rim only, evenly.
    Rim,
    /// As `Rim`, the live rim being the edge that burned in the last two
    /// windows, not one.
    Rim2,
    /// The live rim, each cell at its own speed: how far it ran in the
    /// window before the forecast (its distance from the fire as it stood
    /// before that window), to this power. `0` would be `Rim`.
    Speed(f64),
}

/// The forecasters of [`run_forecast_rings`]: name, shape, and which area
/// (an index into its `sources`: observed, yesterday, mean2, damped). The
/// rings on the observed area keep the names they have in [`ARMS`].
pub(crate) const RING_ARMS: [(&str, Shape, usize); 14] = [
    ("ring", Shape::Ring, 0),
    ("rim", Shape::Rim, 0),
    ("ring_yesterday", Shape::Ring, 1),
    ("rim_yesterday", Shape::Rim, 1),
    ("ring_mean2", Shape::Ring, 2),
    ("rim_mean2", Shape::Rim, 2),
    ("ring_damped", Shape::Ring, 3),
    ("rim_damped", Shape::Rim, 3),
    ("rim2", Shape::Rim2, 0),
    ("rim2_yesterday", Shape::Rim2, 1),
    ("rim_speed_half", Shape::Speed(0.5), 0),
    ("rim_speed_half_yesterday", Shape::Speed(0.5), 1),
    ("rim_speed", Shape::Speed(1.0), 0),
    ("rim_speed_yesterday", Shape::Speed(1.0), 1),
];

/// A format 2 scenario's time labels run this many hours behind the real
/// time of the satellite pass they hold (validation E67), when
/// `SMC_TRUTH_LAG_H` is not set. A format 3 scenario's run none behind
/// (`knobs::truth_lag_h`).
pub(crate) const DEFAULT_TRUTH_LAG_H: f64 = 34.0;

/// An edge cell counts as hot within this distance of active fire, metres,
/// when `SMC_HOT_REACH_M` is not set: two of the satellite's 375 m pixels.
pub(crate) const DEFAULT_HOT_REACH_M: f64 = 750.0;

/// Where the satellite saw active fire, for the hot-rim forecasters (E70).
pub(crate) struct Hot<'a> {
    pub(crate) feds: &'a Feds,
    /// Real time of a truth mask minus its label, hours.
    pub(crate) lag_h: f64,
    pub(crate) reach_m: f64,
}

/// The hot-rim forecasters: name, the layer read, how many hours of
/// passes before the issuing mask's real time count, which edge is
/// eligible (`false`: the whole edge; `true`: only the live rim, so this
/// prunes the rim that moved to the part still hot), and the area (as in
/// [`RING_ARMS`]). Each grows evenly from the eligible cells of the
/// issuing perimeter's edge that lie within reach of active fire in those
/// passes.
pub(crate) const HOT_ARMS: [(&str, Layer, f64, bool, usize); 10] = [
    ("rim_hot", Layer::NewPixels, 24.0, false, 0),
    ("rim_hot_yesterday", Layer::NewPixels, 24.0, false, 1),
    ("rim_hot_last", Layer::NewPixels, 6.0, false, 0),
    ("rim_hot_last_yesterday", Layer::NewPixels, 6.0, false, 1),
    ("rim_hotline", Layer::FireLine, 24.0, false, 0),
    ("rim_hotline_yesterday", Layer::FireLine, 24.0, false, 1),
    ("rim_live_hot", Layer::NewPixels, 24.0, true, 0),
    ("rim_live_hot_yesterday", Layer::NewPixels, 24.0, true, 1),
    ("rim_live_hot_last", Layer::NewPixels, 6.0, true, 0),
    ("rim_live_hot_last_yesterday", Layer::NewPixels, 6.0, true, 1),
];

/// A pass this long after the issuing mask's real time still belongs to
/// it: the passes of one overpass can be 100 minutes apart.
const PASS_SLACK_H: f64 = 3.0;

impl Hot<'_> {
    /// The cells of `issue`'s edge (of its live rim only, with `live_only`)
    /// within reach of what `layer` shows in the passes of the last
    /// `back_h` hours before the issuing mask's real time. If there are
    /// none (no active fire seen), the live rim.
    fn rim(&self, issue: &Issue, layer: Layer, back_h: f64, live_only: bool, t: &Terrain) -> Vec<bool> {
        let at = issue.hours + self.lag_h;
        let seen = self.feds.cells(layer, at - back_h, at + PASS_SLACK_H, issue.base.len());
        let near = within(&seen, t.w, t.h, self.reach_m / t.cell_m);
        let edge = if live_only { issue.live.clone() } else { recent_rim(&issue.base, &issue.base, t) };
        let hot: Vec<bool> = edge.iter().zip(&near).map(|(&e, &n)| e && n).collect();
        if hot.iter().any(|&b| b) { hot } else { issue.live.clone() }
    }
}

/// How far each cell of `base` is, in cells, from the fire as it stood
/// before `recent` burned: for a cell on the live rim, how far the fire ran
/// to reach it in the window before. `1.0` everywhere when `recent` is the
/// whole of `base` (the ignition), so every rim cell runs alike.
pub(crate) fn rim_advance(base: &[bool], recent: &[bool], t: &Terrain) -> Vec<f64> {
    let before: Vec<bool> = base.iter().zip(recent).map(|(&b, &r)| b && !r).collect();
    if !before.iter().any(|&b| b) {
        return vec![1.0; base.len()];
    }
    chamfer_from(&before, t.w, t.h).iter().map(|&d| f64::from(d) / 3.0).collect()
}

/// The `forecast_rings` block of a `nulls` report.
#[derive(Serialize)]
pub(crate) struct RingForecasts {
    /// The `damping` of the `damped` area source (`SMC_AREA_DAMPING`).
    pub(crate) area_damping: f64,
    /// E70: the truth's lag and the reach used for the hot-rim forecasters;
    /// absent when the scenario has no `feds.json` (and so no such arms).
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(crate) truth_lag_h: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub(crate) hot_reach_m: Option<f64>,
    #[serde(flatten)]
    pub(crate) lead: LeadReport,
}

/// Score the plain ring and the rim ring as forecasters, with no model
/// (validation E63). A forecast is issued at every observation but the
/// last, from the observed perimeter, and scored at each of the next
/// `max_lead` observations, exactly as `assim` mode scores the ensemble
/// under `SMC_LEAD`. The forecasters are [`RING_ARMS`]: a [`Shape`] grown to
/// one of four areas: the observed area (the ceiling E61 printed),
/// yesterday's growth rate carried forward, the mean rate of the last two
/// windows, and yesterday's rate damped by `damping` a day. A forecast issued at the
/// ignition has no rate to carry and forecasts no growth. `persistence` is
/// the issuing perimeter unchanged.
pub(crate) fn run_forecast_rings(
    truth: &Truth,
    t: &Terrain,
    max_lead: usize,
    (tol_m, cell_m): (f64, f64),
    damping: f64,
    hot: Option<Hot>,
) -> RingForecasts {
    let sources = [
        AreaSource::Observed,
        AreaSource::Rate { windows: 1, damping: 1.0 },
        AreaSource::Rate { windows: 2, damping: 1.0 },
        AreaSource::Rate { windows: 1, damping },
    ];
    let mut arms: Vec<&'static str> = RING_ARMS.iter().map(|&(name, _, _)| name).collect();
    arms.push("persistence");
    if hot.is_some() {
        arms.extend(HOT_ARMS.iter().map(|&(name, ..)| name));
    }
    let mut tracker = LeadTracker::new(&arms, max_lead, tol_m, cell_m);
    let tol_cells = tracker.tol_cells;
    let times = &truth.observed_at;
    let masks: Vec<Vec<bool>> = times.iter().map(|&h| mask_at(&truth.arrival_hours, h)).collect();
    let history: Vec<(f64, u64)> = times.iter().zip(&masks).map(|(&h, m)| (h, count(m.iter().copied()))).collect();
    let mut recent = masks.first().cloned().unwrap_or_default();
    for k in 0..masks.len().saturating_sub(1) {
        if k > 0 {
            recent = newly_burned(&masks[k], &masks[k - 1], &recent);
        }
        let issue = Issue::new(times[k], &masks[k], &recent, t);
        // The edge that burned in the last two windows (one, at the first
        // observed perimeter; the whole edge at the ignition).
        let live2 = if k >= 2 {
            recent_rim(&masks[k], &newly_burned(&masks[k], &masks[k - 2], &recent), t)
        } else {
            issue.live.clone()
        };
        let advance = rim_advance(&masks[k], &recent, t);
        let hot_rims: Vec<Vec<bool>> = hot.as_ref().map_or_else(Vec::new, |h| {
            HOT_ARMS
                .iter()
                .map(|&(_, layer, back_h, live_only, _)| h.rim(&issue, layer, back_h, live_only, t))
                .collect()
        });
        for lead in 1..=max_lead.min(masks.len() - 1 - k) {
            let (hours, obs) = (times[k + lead], &masks[k + lead]);
            let targets = sources.map(|source| match source {
                AreaSource::Observed => history[k + lead].1 as usize,
                AreaSource::Rate { windows, damping } => {
                    (history[k].1 + forecast_growth(&history[..=k], hours, windows, damping).unwrap_or(0)) as usize
                }
            });
            // The forecasters are independent: grown and scored side by side
            // (as many at once as `RAYON_NUM_THREADS` allows), pushed in order.
            let windows: Vec<LeadWindow> = RING_ARMS
                .par_iter()
                .map(|&(_, shape, source)| {
                    let target = targets[source];
                    let mask = match shape {
                        Shape::Ring => issue.ring(target, t),
                        Shape::Rim => issue.rim_ring(target, t),
                        Shape::Rim2 => grow_from_rim(&issue.base, &live2, target, t, &|_, _, _, _| 1.0),
                        Shape::Speed(power) => {
                            let speed: Vec<f64> = advance.iter().map(|&d| d.powf(power)).collect();
                            grow_from_rim_speeds(&issue.base, &issue.live, &speed, target, t)
                        }
                    };
                    score(&issue, lead, hours, obs, &mask, (t.w, t.h), tol_cells)
                })
                .collect();
            for (&(arm, _, _), window) in RING_ARMS.iter().zip(windows) {
                tracker.push(arm, window);
            }
            tracker.push("persistence", score(&issue, lead, hours, obs, &issue.base, (t.w, t.h), tol_cells));
            for (&(arm, _, _, _, source), rim) in HOT_ARMS.iter().zip(&hot_rims) {
                let mask = grow_from_rim(&issue.base, rim, targets[source], t, &|_, _, _, _| 1.0);
                tracker.push(arm, score(&issue, lead, hours, obs, &mask, (t.w, t.h), tol_cells));
            }
        }
    }
    RingForecasts {
        area_damping: damping,
        truth_lag_h: hot.as_ref().map(|h| h.lag_h),
        hot_reach_m: hot.as_ref().map(|h| h.reach_m),
        lead: tracker.finish(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::ladder::flat_terrain;

    const W: usize = 40;
    const H: usize = 9;

    /// Columns `0..x` burned.
    fn front(x: usize) -> Vec<bool> {
        (0..W * H).map(|i| i % W < x).collect()
    }

    /// Columns `a..b` burned.
    fn band(a: usize, b: usize) -> Vec<bool> {
        (0..W * H).map(|i| (a..b).contains(&(i % W))).collect()
    }

    fn issue(base: &[bool], recent: &[bool]) -> Issue {
        Issue::new(24.0, base, recent, &flat_terrain(W, H))
    }

    /// A forecast three steps ahead is scored on everything burned since
    /// it was issued, not on the last step's ring.
    #[test]
    fn growth_is_measured_from_the_issuing_perimeter() {
        let base = front(10);
        let s = score(&issue(&base, &base), 3, 96.0, &front(16), &front(14), (W, H), 0.0);
        assert_eq!(s.obs_growth, 6 * H as u64);
        assert_eq!(s.fc_growth, 4 * H as u64);
        assert_eq!(s.hit, 4 * H as u64);
        assert_eq!((s.lead, s.issued_hours, s.hours), (3, 24.0, 96.0));
        assert_eq!(s.cumulative_iou, 14.0 / 16.0);
    }

    /// A probability map is scored on the cells outside the issuing
    /// perimeter only. Saying zero everywhere ("no growth") costs one per
    /// cell that burned; saying a half everywhere costs a quarter per
    /// cell; the truth costs nothing.
    #[test]
    fn a_probability_map_is_scored_against_no_growth() {
        let base = front(10);
        let obs = front(16);
        let is = issue(&base, &base);
        let outside = ((W - 10) * H) as u64;
        let burned = (6 * H) as u64;
        let total = |h: &[Vec<u32>]| h.iter().flatten().map(|&n| u64::from(n)).sum::<u64>();
        let column = |h: &[Vec<u32>], k: usize| h.iter().map(|row| u64::from(row[k])).sum::<u64>();
        let nothing = score_probability(&is, 2, 72.0, &obs, &vec![0.0; W * H], 125.0);
        assert_eq!((nothing.cells, nothing.burned), (outside, burned));
        assert_eq!((nothing.sse, nothing.expected), (burned as f64, 0.0));
        assert_eq!((nothing.lead, nothing.issued_hours, nothing.hours), (2, 24.0, 72.0));
        // Every outside cell is counted once, in the zero column; the six
        // columns that burned are the six nearest rows (one cell a row
        // at 125 m a cell, the rim being column 9).
        assert_eq!((total(&nothing.hist_cells), column(&nothing.hist_cells, 0)), (outside, outside));
        assert_eq!(total(&nothing.hist_burned), burned);
        assert_eq!(nothing.hist_cells[0].iter().sum::<u32>(), 0);
        for row in 1..=7 {
            assert_eq!(nothing.hist_cells[row][0], H as u32);
            assert_eq!(nothing.hist_burned[row][0], if row <= 6 { H as u32 } else { 0 });
        }
        let half = score_probability(&is, 2, 72.0, &obs, &vec![0.5; W * H], 125.0);
        assert_eq!((half.sse, half.expected), (outside as f64 / 4.0, outside as f64 / 2.0));
        assert_eq!(column(&half.hist_cells, 5), outside);
        let truth: Vec<f32> = obs.iter().map(|&o| f32::from(u8::from(o))).collect();
        let exact = score_probability(&is, 2, 72.0, &obs, &truth, 125.0);
        assert_eq!((exact.sse, exact.expected), (0.0, burned as f64));
        assert_eq!((column(&exact.hist_cells, 10), column(&exact.hist_burned, 10)), (burned, burned));
        // At 30 m a cell, the nearest rows hold several columns each and
        // none falls in row 0.
        let fine = score_probability(&is, 2, 72.0, &obs, &vec![0.0; W * H], 30.0);
        assert_eq!(fine.hist_cells[0].iter().sum::<u32>(), 0);
        assert_eq!(fine.hist_cells[1][0], 6 * H as u32, "30 to 180 m: six columns round to 125 m");
    }

    /// The tolerance forgives a miss of its own size and no more: forecast
    /// columns 10..12 against observed columns 13..15.
    #[test]
    fn the_space_tolerance_forgives_only_small_misses() {
        let base = front(10);
        let obs: Vec<bool> = base.iter().zip(band(13, 15)).map(|(&b, o)| b || o).collect();
        let near = score(&issue(&base, &base), 2, 72.0, &obs, &front(12), (W, H), 2.0);
        assert_eq!(near.hit, 0);
        assert_eq!(near.fc_near_target, H as u64, "only column 11 is within 2 of column 13");
        assert_eq!(near.target_near_fc, H as u64, "only column 13 is within 2 of column 11");
        let far = score(&issue(&base, &base), 2, 72.0, &obs, &front(12), (W, H), 0.5);
        assert_eq!((far.fc_near_target, far.target_near_fc), (0, 0));
    }

    /// A band burning in mid-grid has two edges. Only the right one burned
    /// last, so growth to the right is "from the live rim" and growth to
    /// the left is not.
    #[test]
    fn growth_is_attributed_to_the_live_rim_or_the_dead_edge() {
        let base = band(15, 25);
        let recent = band(22, 25);
        let is = issue(&base, &recent);
        assert_eq!(count(is.live.iter().copied()), H as u64, "the live rim is column 24");
        let right: Vec<bool> = band(15, 28);
        let left: Vec<bool> = band(12, 25);
        let s = score(&is, 2, 72.0, &right, &left, (W, H), 0.0);
        assert_eq!((s.obs_growth, s.obs_from_live), (3 * H as u64, 3 * H as u64));
        assert_eq!((s.fc_growth, s.fc_from_live), (3 * H as u64, 0));
    }

    /// With no earlier growth to tell the flanks apart (the ignition), the
    /// whole edge is live.
    #[test]
    fn at_the_ignition_the_whole_edge_is_live() {
        let base = band(15, 25);
        let is = issue(&base, &base);
        let s = score(&is, 1, 48.0, &band(12, 28), &band(12, 28), (W, H), 0.0);
        assert_eq!(s.obs_from_live, s.obs_growth);
    }

    /// The rim ring starts from the live rim only; the plain ring from the
    /// whole edge. Same area, different place.
    #[test]
    fn the_nulls_start_from_their_own_edge() {
        let t = flat_terrain(W, H);
        let base = band(15, 25);
        let is = Issue::new(24.0, &base, &band(22, 25), &t);
        let target = 14 * H;
        let (ring, rim) = (is.ring(target, &t), is.rim_ring(target, &t));
        assert_eq!(count(ring.iter().copied()), target as u64);
        assert_eq!(count(rim.iter().copied()), target as u64);
        assert_eq!(rim, band(15, 29), "all four new columns to the right");
        assert_eq!(ring, band(13, 27), "two new columns on each side");
    }

    #[test]
    fn scores_are_pooled_per_lead_and_growth_weighted() {
        let base = front(10);
        let is = issue(&base, &base);
        let mut tracker = LeadTracker::new(&["a", "b"], 2, 375.0, 30.0);
        // Lead 1: a small perfect window and a big empty-handed one.
        tracker.push("a", score(&is, 1, 48.0, &front(11), &front(11), (W, H), 0.0));
        tracker.push("a", score(&is, 1, 72.0, &front(19), &front(10), (W, H), 0.0));
        tracker.push("a", score(&is, 2, 72.0, &front(12), &front(12), (W, H), 0.0));
        let report = tracker.finish();
        assert_eq!(report.arms.len(), 4, "two arms by two leads");
        let a1 = &report.arms[0];
        assert_eq!((a1.arm.as_str(), a1.lead, a1.windows.len()), ("a", 1, 2));
        assert_eq!(a1.pooled_iou, Some(1.0 / 10.0), "one column found of ten burned");
        assert_eq!(report.arms[1].pooled_iou, Some(1.0));
        assert_eq!(report.arms[1].pooled_f1_tol, Some(1.0));
        assert!(report.arms[2].windows.is_empty() && report.arms[2].pooled_iou.is_none());
    }

    #[test]
    fn the_area_forecast_carries_the_recent_growth_rate_forward() {
        // Observed at 0, 24 and 72 h: 100 cells in the first day, 400 in the next two.
        let history = [(0.0, 1000), (24.0, 1100), (72.0, 1500)];
        assert_eq!(forecast_growth(&history[..1], 24.0, 1, 1.0), None, "no rate at the ignition");
        assert_eq!(forecast_growth(&history[..2], 48.0, 1, 1.0), Some(100));
        assert_eq!(forecast_growth(&history[..2], 48.0, 2, 1.0), Some(100), "only one window to average");
        // The last window ran two days at 200 cells a day.
        assert_eq!(forecast_growth(&history, 96.0, 1, 1.0), Some(200));
        assert_eq!(forecast_growth(&history, 144.0, 1, 1.0), Some(600));
        assert_eq!(forecast_growth(&history, 84.0, 1, 1.0), Some(100), "half a day");
        // Two windows: 500 cells in three days.
        assert_eq!(forecast_growth(&history, 144.0, 2, 1.0), Some(500));
        // Damped by half a day: 100 + 50 + 25.
        assert_eq!(forecast_growth(&history, 144.0, 1, 0.5), Some(175));
        assert_eq!(forecast_growth(&history, 84.0, 1, 0.5), Some(50), "half of a day damped once");
    }

    /// A front advancing two columns a day over open ground, observed four
    /// times. Handed the observed area both rings are perfect; with
    /// yesterday's growth they are perfect from the second forecast on and
    /// forecast nothing at the ignition.
    #[test]
    fn a_steady_front_is_forecast_exactly_from_its_own_growth() {
        let t = flat_terrain(W, H);
        let arrival: Vec<f64> = (0..W * H)
            .map(|i| match i % W {
                x if x < 10 => 0.0,
                x if x < 16 => (((x - 10) / 2 + 1) * 24) as f64,
                _ => -1.0,
            })
            .collect();
        let truth = Truth {
            format_version: 2,
            observed_at: vec![0.0, 24.0, 48.0, 72.0],
            arrival_hours: arrival,
            spatial_accuracy_m: 0.0,
        };
        let report = run_forecast_rings(&truth, &t, 2, (0.0, 30.0), 0.5, None);
        assert_eq!(report.area_damping, 0.5);
        let arm = |name: &str, lead: usize| {
            report.lead.arms.iter().find(|a| a.arm == name && a.lead == lead).unwrap_or_else(|| panic!("{name}@{lead}"))
        };
        assert_eq!(report.lead.arms.len(), (RING_ARMS.len() + 1) * 2, "every forecaster and persistence, by two leads");
        for name in ["ring", "rim"] {
            assert_eq!(arm(name, 1).windows.len(), 3);
            assert_eq!(arm(name, 2).windows.len(), 2);
            assert_eq!(arm(name, 1).pooled_iou, Some(1.0), "{name}");
            assert_eq!(arm(name, 2).pooled_iou, Some(1.0), "{name}");
        }
        for name in ["ring_yesterday", "rim_yesterday", "ring_mean2", "rim_mean2"] {
            let w = &arm(name, 1).windows;
            assert_eq!((w[0].fc_growth, w[0].obs_growth), (0, 2 * H as u64), "{name}: nothing at the ignition");
            assert!(w[1..].iter().all(|s| s.fc_growth == 2 * H as u64 && s.hit == 2 * H as u64), "{name}");
            let w2 = &arm(name, 2).windows;
            assert_eq!((w2[1].fc_growth, w2[1].hit), (4 * H as u64, 4 * H as u64), "{name}: two days ahead");
        }
        // A front that advances evenly: every shape handed the area is exact.
        for &(name, _, source) in RING_ARMS.iter().filter(|a| a.2 == 0) {
            assert_eq!((source, arm(name, 1).pooled_iou, arm(name, 2).pooled_iou), (0, Some(1.0), Some(1.0)), "{name}");
        }
        // Damped by half: one column where two burned.
        assert_eq!(arm("rim_damped", 1).windows[1].fc_growth, H as u64);
        assert_eq!(arm("persistence", 1).windows[1].fc_growth, 0);
    }

    /// How far the rim ran: columns 14..20 burned last, so the rim (column
    /// 19) is six cells from the fire as it stood before.
    #[test]
    fn the_rims_advance_is_its_distance_from_the_perimeter_before() {
        let t = flat_terrain(W, H);
        let advance = rim_advance(&front(20), &band(14, 20), &t);
        assert!((0..H).all(|y| advance[y * W + 19] == 6.0 && advance[y * W + 14] == 1.0));
        assert!(rim_advance(&front(20), &front(20), &t).iter().all(|&d| d == 1.0), "the ignition: all alike");
    }

    /// An issue carries the areas observed before it, and forecasts
    /// "the same growth as yesterday" from them.
    #[test]
    fn an_issue_forecasts_its_area_from_the_window_before() {
        let (first, second) = (front(10), front(12));
        let at_ignition = issue(&first, &first);
        assert_eq!(at_ignition.area_from_yesterday(48.0), 10 * H, "no window before: no growth");
        let later = Issue::new(24.0, &second, &band(10, 12), &flat_terrain(W, H))
            .with_history(&[(0.0, 10 * H as u64), (24.0, 12 * H as u64)]);
        assert_eq!(later.area_from_yesterday(48.0), 14 * H);
        assert_eq!(later.area_from_yesterday(72.0), 16 * H);
    }

    /// A band with two edges. The satellite saw fire just beyond the left
    /// one a day before the mask's real time, so the hot rim is the left
    /// edge although the right edge burned last; with nothing seen, the
    /// hot rim falls back to the live rim.
    #[test]
    fn the_hot_rim_is_the_edge_near_active_fire() {
        let t = flat_terrain(W, H);
        let base = band(15, 25);
        let is = Issue::new(48.0, &base, &band(22, 25), &t);
        let pixel = 4 * W + 13;
        let passes = [(0, 60.0), (1, 82.0), (2, 120.0)];
        let feds = crate::feds::test_feds(&passes, &[(1, &[pixel]), (2, &[4 * W + 30])], &[]);
        let hot = Hot {
            feds: &feds,
            lag_h: 34.0,
            reach_m: 60.0,
        };
        let rim = hot.rim(&is, Layer::NewPixels, 24.0, false, &t);
        let on: Vec<usize> = (0..W * H).filter(|&i| rim[i]).collect();
        assert_eq!(on, [4 * W + 15], "column 15 of row 4 is two cells from the pixel; the pass at 120 h is too late");
        assert_eq!(hot.rim(&is, Layer::FireLine, 24.0, false, &t), is.live, "no line seen: the live rim");
        // The pass at 82 h is the last before 48 + 34 h.
        assert_eq!(hot.rim(&is, Layer::NewPixels, 6.0, false, &t), rim);
        // Restricted to the live rim (column 24), nothing is near the pixel: the live rim itself.
        assert_eq!(hot.rim(&is, Layer::NewPixels, 24.0, true, &t), is.live);
        // A pixel beside the live rim keeps only the part of it within reach.
        let beside = crate::feds::test_feds(&passes, &[(1, &[4 * W + 26])], &[]);
        let pruned = Hot { feds: &beside, ..hot }.rim(&is, Layer::NewPixels, 24.0, true, &t);
        assert_eq!((0..W * H).filter(|&i| pruned[i]).collect::<Vec<_>>(), [4 * W + 24]);
    }
}
