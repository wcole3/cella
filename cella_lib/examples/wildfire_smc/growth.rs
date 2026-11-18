//! Growth-only scores (validation E53, ticket DS-009): how well a forecast
//! places the cells that burned *during* a window, instead of everything
//! burned so far.
//!
//! Cumulative IoU is mostly land that burned days ago, which is why
//! "yesterday's map, unchanged" scores so well on it (E40). These scores
//! look only at the new ring. For one window `k` and one forecaster:
//!
//! - **target** = cells observed to burn in the window, `obs_k \ obs_{k-1}`;
//! - **forecast growth** = cells the forecaster adds in the window,
//!   `forecast_k \ base_k`, where `base_k` is what it already held burned
//!   when the window began: the observed mask `obs_{k-1}` for a forecaster
//!   that is re-seeded from the observation each window (the lagged
//!   Circle), or its own previous forecast for one that runs free (the
//!   ensemble consensus, the Circle grown from the ignition).
//!
//! Three families of score, all on those two sets:
//!
//! - **strict**: IoU, precision, recall, cell for cell.
//! - **space-tolerant**: a forecast cell counts if it lies within the
//!   truth's stated accuracy (375 m on the six-fire pack) of any target
//!   cell, and a target cell counts as found if a forecast cell lies
//!   within that distance of it. The observed masks come from 375 m
//!   satellite pixels, so a miss smaller than that is not evidence.
//! - **time-tolerant** (one observation step): a forecast cell counts if
//!   it was observed to burn one step either side of the window; a target
//!   cell counts as found if the forecaster added it one step early, on
//!   time, or (free-running forecasters only) one step late. A re-seeded
//!   forecaster is handed the target itself one step later, so "one step
//!   late" is not credited to it.
//!
//! A "don't-care band" around the observed perimeter was considered and
//! not used: the band is 750 m wide and most daily growth rings are
//! thinner, so it erases the thing being scored.
//!
//! Per-run summaries are **pooled over windows** (sum the hits, then
//! divide), which weights each window by how much burned in it: the few
//! big days decide the number, as they decide the fire.

use std::collections::VecDeque;

use serde::Serialize;

use crate::nulls::chamfer_from;

/// One forecaster scored on growth. `seeded` is true when it is re-seeded
/// from the observed mask at the start of every window (see module docs).
#[derive(Clone, Copy)]
pub(crate) struct Arm {
    pub(crate) name: &'static str,
    pub(crate) seeded: bool,
}

/// One forecaster's growth scores for one window. A ratio is `None` when
/// its denominator is empty (nothing forecast, or nothing burned).
#[derive(Serialize, Clone, Debug, PartialEq)]
pub(crate) struct GrowthScore {
    pub(crate) hours: f64,
    /// Cells observed to burn in the window.
    pub(crate) obs_growth: u64,
    /// Cells the forecaster added in the window.
    pub(crate) fc_growth: u64,
    /// Cells in both.
    pub(crate) hit: u64,
    pub(crate) iou: Option<f64>,
    pub(crate) precision: Option<f64>,
    pub(crate) recall: Option<f64>,
    /// Forecast-growth cells within the tolerance of a target cell.
    pub(crate) fc_near_target: u64,
    /// Target cells within the tolerance of a forecast-growth cell.
    pub(crate) target_near_fc: u64,
    pub(crate) precision_tol: Option<f64>,
    pub(crate) recall_tol: Option<f64>,
    /// Forecast-growth cells observed to burn within one step of the window.
    pub(crate) fc_within_a_step: u64,
    /// Target cells the forecaster added within one step of the window.
    pub(crate) target_within_a_step: u64,
    pub(crate) precision_step: Option<f64>,
    pub(crate) recall_step: Option<f64>,
    /// ln(forecast burned area / observed burned area), cumulative. Zero by
    /// construction for a null that is handed the observed area.
    pub(crate) log_area_ratio: Option<f64>,
    /// ln(forecast growth / observed growth), this window only.
    pub(crate) log_growth_ratio: Option<f64>,
}

/// One forecaster's growth scores for a whole run.
#[derive(Serialize)]
pub(crate) struct ArmGrowth {
    pub(crate) arm: String,
    pub(crate) seeded: bool,
    /// Pooled over windows (growth-weighted): total hits over total cells.
    pub(crate) pooled_iou: Option<f64>,
    pub(crate) pooled_precision: Option<f64>,
    pub(crate) pooled_recall: Option<f64>,
    pub(crate) pooled_precision_tol: Option<f64>,
    pub(crate) pooled_recall_tol: Option<f64>,
    pub(crate) pooled_f1_tol: Option<f64>,
    pub(crate) pooled_precision_step: Option<f64>,
    pub(crate) pooled_recall_step: Option<f64>,
    /// Plain mean of the per-window strict IoU over windows that have one.
    pub(crate) mean_iou: Option<f64>,
    /// Mean absolute ln(area ratio): how far off the burned area is, in
    /// either direction, on a typical day.
    pub(crate) mean_abs_log_area_ratio: Option<f64>,
    pub(crate) windows: Vec<GrowthScore>,
}

/// The `growth` block of a report.
#[derive(Serialize)]
pub(crate) struct GrowthReport {
    /// The space tolerance, metres (the truth's stated accuracy unless
    /// `SMC_GROWTH_TOL_M` overrides it).
    pub(crate) tolerance_m: f64,
    pub(crate) arms: Vec<ArmGrowth>,
}

fn ratio(num: u64, den: u64) -> Option<f64> {
    (den > 0).then(|| num as f64 / den as f64)
}

fn count(mask: &[bool]) -> u64 {
    mask.iter().filter(|&&b| b).count() as u64
}

fn count_both(a: &[bool], b: &[bool]) -> u64 {
    a.iter().zip(b).filter(|&(&x, &y)| x && y).count() as u64
}

fn minus(a: &[bool], b: &[bool]) -> Vec<bool> {
    a.iter().zip(b).map(|(&x, &y)| x && !y).collect()
}

/// Cells within `tol_cells` (straight-line cells, measured with the same
/// 3-4 chamfer weights the Circle null uses) of any true cell of `mask`,
/// including the mask's own cells.
pub(crate) fn within(mask: &[bool], w: usize, h: usize, tol_cells: f64) -> Vec<bool> {
    let limit = (3.0 * tol_cells).floor() as u32;
    chamfer_from(mask, w, h).iter().map(|&d| d <= limit).collect()
}

/// Everything kept about one window until its neighbours have arrived.
struct Frame {
    hours: f64,
    /// Observed mask at the window's end, and one and two windows earlier.
    obs: Vec<bool>,
    prev_obs: Vec<bool>,
    prev2_obs: Vec<bool>,
    /// Per arm: cells added in this window, and the cumulative area.
    fc_growth: Vec<Vec<bool>>,
    fc_area: Vec<u64>,
    /// Per arm: whether it started this window from the observed mask.
    seeded: Vec<bool>,
}

/// Feed one window at a time with [`GrowthTracker::push`]; read the scores
/// with [`GrowthTracker::finish`]. A window is scored once the next one has
/// arrived, because the time-tolerant scores look one step ahead.
pub(crate) struct GrowthTracker {
    w: usize,
    h: usize,
    tol_cells: f64,
    tol_m: f64,
    arms: Vec<Arm>,
    /// Per arm: whether the next window pushed starts from the observed
    /// mask. Starts as the arm's own `seeded`; see [`Self::set_seeded`].
    seeded_now: Vec<bool>,
    /// Per arm: its own previous cumulative forecast (free-running base).
    last_fc: Vec<Vec<bool>>,
    last_obs: Vec<bool>,
    last2_obs: Vec<bool>,
    frames: VecDeque<Frame>,
    scores: Vec<Vec<GrowthScore>>,
}

impl GrowthTracker {
    /// `ignition` is the mask every forecaster and the truth start from.
    pub(crate) fn new(arms: &[Arm], ignition: &[bool], w: usize, h: usize, tol_m: f64, cell_m: f64) -> Self {
        GrowthTracker {
            w,
            h,
            tol_cells: tol_m / cell_m,
            tol_m,
            arms: arms.to_vec(),
            seeded_now: arms.iter().map(|a| a.seeded).collect(),
            last_fc: vec![ignition.to_vec(); arms.len()],
            last_obs: ignition.to_vec(),
            last2_obs: ignition.to_vec(),
            frames: VecDeque::new(),
            scores: vec![Vec::new(); arms.len()],
        }
    }

    /// Say whether the arm called `name` starts the next window pushed
    /// from the observed mask. An ensemble is re-seeded only at the
    /// observations it assimilates (`SMC_ASSIM_EVERY`, `SMC_ASSIM_UNTIL`),
    /// so in a window after one it skipped it runs on from its own
    /// forecast, and its growth must be measured from that. The flag stays
    /// until it is set again; an arm never told otherwise keeps its own
    /// `seeded`.
    pub(crate) fn set_seeded(&mut self, name: &str, seeded: bool) {
        let i = self.arms.iter().position(|a| a.name == name).expect("a registered arm");
        self.seeded_now[i] = seeded;
    }

    /// One window: the observed mask at its end and each arm's cumulative
    /// forecast for that time, in the order the arms were given.
    pub(crate) fn push(&mut self, hours: f64, obs: &[bool], forecasts: &[&[bool]]) {
        assert_eq!(forecasts.len(), self.arms.len(), "one forecast per arm");
        let mut fc_growth = Vec::with_capacity(self.arms.len());
        let mut fc_area = Vec::with_capacity(self.arms.len());
        for i in 0..self.arms.len() {
            let base = if self.seeded_now[i] { &self.last_obs } else { &self.last_fc[i] };
            fc_growth.push(minus(forecasts[i], base));
            fc_area.push(count(forecasts[i]));
            self.last_fc[i] = forecasts[i].to_vec();
        }
        self.frames.push_back(Frame {
            hours,
            obs: obs.to_vec(),
            prev_obs: self.last_obs.clone(),
            prev2_obs: self.last2_obs.clone(),
            fc_growth,
            fc_area,
            seeded: self.seeded_now.clone(),
        });
        self.last2_obs = std::mem::replace(&mut self.last_obs, obs.to_vec());
        // frames = [.., k-1, k, k+1]: window k now has both neighbours.
        if self.frames.len() == 3 {
            self.score(1);
            self.frames.pop_front();
        } else if self.frames.len() == 2 && self.scores[0].is_empty() {
            // The very first window has no earlier neighbour.
            self.score(0);
        }
    }

    /// Score the frame at `at` in the deque, using whichever neighbours exist.
    fn score(&mut self, at: usize) {
        let cur = &self.frames[at];
        let prev = at.checked_sub(1).map(|i| &self.frames[i]);
        let next = self.frames.get(at + 1);
        let target = minus(&cur.obs, &cur.prev_obs);
        let obs_growth = count(&target);
        let near_target = within(&target, self.w, self.h, self.tol_cells);
        // Observed to burn within one step of this window: after the mask
        // two steps back, by the mask one step ahead (or this one, at the
        // end of the series).
        let later_obs = next.map_or(&cur.obs, |n| &n.obs);
        let burned_near_in_time = minus(later_obs, &cur.prev2_obs);
        let obs_area = count(&cur.obs);
        for i in 0..self.arms.len() {
            let fg = &cur.fc_growth[i];
            let fc_growth = count(fg);
            let hit = count_both(fg, &target);
            let union = fc_growth + obs_growth - hit;
            let near_fc = within(fg, self.w, self.h, self.tol_cells);
            let fc_near_target = count_both(fg, &near_target);
            let target_near_fc = count_both(&target, &near_fc);
            let fc_within_a_step = count_both(fg, &burned_near_in_time);
            // Added by the forecaster one step early, on time, or (only if
            // it runs free) one step late.
            let mut added: Vec<bool> = fg.clone();
            if let Some(p) = prev {
                added.iter_mut().zip(&p.fc_growth[i]).for_each(|(a, &b)| *a |= b);
            }
            if let (Some(n), false) = (next, cur.seeded[i]) {
                added.iter_mut().zip(&n.fc_growth[i]).for_each(|(a, &b)| *a |= b);
            }
            let target_within_a_step = count_both(&target, &added);
            self.scores[i].push(GrowthScore {
                hours: cur.hours,
                obs_growth,
                fc_growth,
                hit,
                iou: ratio(hit, union),
                precision: ratio(hit, fc_growth),
                recall: ratio(hit, obs_growth),
                fc_near_target,
                target_near_fc,
                precision_tol: ratio(fc_near_target, fc_growth),
                recall_tol: ratio(target_near_fc, obs_growth),
                fc_within_a_step,
                target_within_a_step,
                precision_step: ratio(fc_within_a_step, fc_growth),
                recall_step: ratio(target_within_a_step, obs_growth),
                log_area_ratio: (cur.fc_area[i] > 0 && obs_area > 0)
                    .then(|| (cur.fc_area[i] as f64 / obs_area as f64).ln()),
                log_growth_ratio: (fc_growth > 0 && obs_growth > 0)
                    .then(|| (fc_growth as f64 / obs_growth as f64).ln()),
            });
        }
    }

    /// Score the last window (it has no later neighbour) and summarise.
    pub(crate) fn finish(mut self) -> GrowthReport {
        match self.frames.len() {
            // Two frames left: the first is scored already, the last is not.
            2 => self.score(1),
            // A one-window series: its only frame was never scored.
            1 if self.scores[0].is_empty() => self.score(0),
            _ => {}
        }
        let arms = self
            .arms
            .iter()
            .zip(self.scores)
            .map(|(arm, windows)| summarise(arm, windows))
            .collect();
        GrowthReport {
            tolerance_m: self.tol_m,
            arms,
        }
    }
}

fn summarise(arm: &Arm, windows: Vec<GrowthScore>) -> ArmGrowth {
    let sum = |f: &dyn Fn(&GrowthScore) -> u64| windows.iter().map(f).sum::<u64>();
    let (obs, fc, hit) = (sum(&|s| s.obs_growth), sum(&|s| s.fc_growth), sum(&|s| s.hit));
    let p_tol = ratio(sum(&|s| s.fc_near_target), fc);
    let r_tol = ratio(sum(&|s| s.target_near_fc), obs);
    let mean_of = |vals: Vec<f64>| (!vals.is_empty()).then(|| vals.iter().sum::<f64>() / vals.len() as f64);
    ArmGrowth {
        arm: arm.name.to_string(),
        seeded: arm.seeded,
        pooled_iou: ratio(hit, obs + fc - hit),
        pooled_precision: ratio(hit, fc),
        pooled_recall: ratio(hit, obs),
        pooled_precision_tol: p_tol,
        pooled_recall_tol: r_tol,
        pooled_f1_tol: match (p_tol, r_tol) {
            (Some(p), Some(r)) if p + r > 0.0 => Some(2.0 * p * r / (p + r)),
            (Some(_), Some(_)) => Some(0.0),
            _ => None,
        },
        pooled_precision_step: ratio(sum(&|s| s.fc_within_a_step), fc),
        pooled_recall_step: ratio(sum(&|s| s.target_within_a_step), obs),
        mean_iou: mean_of(windows.iter().filter_map(|s| s.iou).collect()),
        mean_abs_log_area_ratio: mean_of(windows.iter().filter_map(|s| s.log_area_ratio).map(f64::abs).collect()),
        windows,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const W: usize = 40;
    const H: usize = 9;

    /// Columns `0..x` burned, every row: a front marching east.
    fn front(x: usize) -> Vec<bool> {
        (0..W * H).map(|i| i % W < x).collect()
    }

    const FREE: Arm = Arm {
        name: "free",
        seeded: false,
    };
    const SEEDED: Arm = Arm {
        name: "seeded",
        seeded: true,
    };

    /// Track one arm over a series of (observed front, forecast front)
    /// columns, tolerance in cells, and return its report.
    fn run(arm: Arm, steps: &[(usize, usize)], tol_cells: f64) -> ArmGrowth {
        let mut t = GrowthTracker::new(&[arm], &front(2), W, H, tol_cells * 30.0, 30.0);
        for (k, &(obs, fc)) in steps.iter().enumerate() {
            t.push(24.0 * (k + 1) as f64, &front(obs), &[&front(fc)]);
        }
        t.finish().arms.remove(0)
    }

    #[test]
    fn a_perfect_forecast_scores_one_everywhere() {
        let r = run(FREE, &[(5, 5), (9, 9), (12, 12)], 1.0);
        assert_eq!(r.windows.len(), 3);
        for s in &r.windows {
            assert_eq!(s.iou, Some(1.0));
            assert_eq!(s.precision, Some(1.0));
            assert_eq!(s.recall, Some(1.0));
            assert_eq!(s.precision_tol, Some(1.0));
            assert_eq!(s.recall_tol, Some(1.0));
            assert_eq!(s.log_area_ratio, Some(0.0));
            assert_eq!(s.log_growth_ratio, Some(0.0));
        }
        assert_eq!(r.pooled_iou, Some(1.0));
        assert_eq!(r.pooled_f1_tol, Some(1.0));
    }

    /// "Yesterday's map, unchanged" forecasts no growth: recall and IoU
    /// are zero, precision has nothing to divide by. This is the case
    /// cumulative IoU rewards (E40).
    #[test]
    fn persistence_scores_zero_on_growth() {
        let r = run(SEEDED, &[(5, 2), (9, 5), (12, 9)], 1.0);
        for s in &r.windows {
            assert_eq!(s.fc_growth, 0);
            assert_eq!(s.iou, Some(0.0));
            assert_eq!(s.recall, Some(0.0));
            assert_eq!(s.precision, None);
            assert_eq!(s.recall_tol, Some(0.0));
        }
        assert_eq!(r.pooled_iou, Some(0.0));
        assert_eq!(r.pooled_precision, None);
    }

    /// Strict counts on a hand-built window: truth advances 2 -> 6 (4
    /// columns), the forecast 2 -> 8 (6 columns). Hits 4 columns, union 6.
    #[test]
    fn strict_scores_count_cells() {
        let r = run(FREE, &[(6, 8)], 0.0);
        let s = &r.windows[0];
        assert_eq!((s.obs_growth, s.fc_growth, s.hit), (4 * H as u64, 6 * H as u64, 4 * H as u64));
        assert_eq!(s.iou, Some(4.0 / 6.0));
        assert_eq!(s.precision, Some(4.0 / 6.0));
        assert_eq!(s.recall, Some(1.0));
        assert!((s.log_area_ratio.unwrap() - (8.0f64 / 6.0).ln()).abs() < 1e-12);
        assert!((s.log_growth_ratio.unwrap() - 1.5f64.ln()).abs() < 1e-12);
    }

    /// The space tolerance forgives a miss smaller than itself and not a
    /// larger one. Truth burns columns 10..14 in window 2; the seeded
    /// forecast (re-based on the observed column 10) burns 10..12, two
    /// columns short. Every forecast cell is a hit; the two missed columns
    /// are 1 and 2 cells from the nearest forecast cell.
    #[test]
    fn the_space_tolerance_forgives_only_small_misses() {
        let steps = [(10, 10), (14, 12)];
        let strict = run(SEEDED, &steps, 0.0).windows[1].clone();
        assert_eq!(strict.recall, Some(0.5));
        assert_eq!(strict.recall_tol, Some(0.5));
        let one = run(SEEDED, &steps, 1.0).windows[1].clone();
        assert_eq!(one.recall_tol, Some(0.75));
        let two = run(SEEDED, &steps, 2.0).windows[1].clone();
        assert_eq!(two.recall_tol, Some(1.0));
        assert_eq!(two.precision_tol, Some(1.0));
        // Tolerance never changes the strict scores.
        assert_eq!(two.recall, Some(0.5));
    }

    /// A free-running forecast that burns the right cells one window early
    /// is wrong cell-for-cell in both windows and right within a step.
    #[test]
    fn one_step_early_is_credited_within_a_step() {
        // Truth: 2 -> 6 -> 10 -> 10. Forecast: 2 -> 10 -> 10 -> 10.
        let r = run(FREE, &[(6, 10), (10, 10), (10, 10)], 0.0);
        let (first, second) = (&r.windows[0], &r.windows[1]);
        // Window 1: forecast adds 2..10, truth 2..6.
        assert_eq!(first.recall, Some(1.0));
        assert_eq!(first.precision, Some(0.5));
        assert_eq!(first.precision_step, Some(1.0), "columns 6..10 burn one step later");
        // Window 2: truth 6..10, forecast adds nothing.
        assert_eq!(second.recall, Some(0.0));
        assert_eq!(second.recall_step, Some(1.0), "added one step early");
    }

    /// One step late is credited to a forecaster that runs free, and not to
    /// one that is re-seeded from the observation (which is handed those
    /// cells as its starting mask, so it cannot "add" them late anyway).
    #[test]
    fn one_step_late_is_credited_only_to_a_free_runner() {
        // Truth: 2 -> 8 -> 8. Forecast: 2 -> 2 -> 8 (a day late).
        let steps = [(8, 2), (8, 8)];
        let free = run(FREE, &steps, 0.0);
        assert_eq!(free.windows[0].recall, Some(0.0));
        assert_eq!(free.windows[0].recall_step, Some(1.0));
        let seeded = run(SEEDED, &steps, 0.0);
        assert_eq!(seeded.windows[0].recall_step, Some(0.0));
        // The late cells, forecast in window 2, were observed one step
        // earlier: within a step for precision too.
        assert_eq!(free.windows[1].precision, Some(0.0));
        assert_eq!(free.windows[1].precision_step, Some(1.0));
    }

    /// Pooled scores weight a window by how much burned in it: one big
    /// window forecast perfectly and one small window missed entirely pool
    /// to nearly one, while the plain mean of the two IoUs is one half.
    #[test]
    fn pooled_scores_are_growth_weighted() {
        // Window 1: truth 2 -> 30, forecast the same. Window 2: truth
        // 30 -> 32, forecast adds nothing.
        let r = run(FREE, &[(30, 30), (32, 30)], 0.0);
        assert_eq!(r.mean_iou, Some(0.5));
        assert_eq!(r.pooled_iou, Some(28.0 / 30.0));
        assert_eq!(r.pooled_recall, Some(28.0 / 30.0));
        assert_eq!(r.pooled_precision, Some(1.0));
    }

    /// An ensemble that skipped an assimilation was not re-seeded: in the
    /// next window its growth is what it added to its own forecast, not
    /// what it holds beyond the observation.
    #[test]
    fn an_arm_can_be_told_it_was_not_reseeded_this_window() {
        let mut tracker = GrowthTracker::new(&[SEEDED], &front(4), W, H, 0.0, 1.0);
        // Window 1 (re-seeded at the ignition): forecast 4 -> 8, truth 4 -> 6.
        tracker.push(1.0, &front(6), &[&front(8)]);
        // Window 2, no re-seed: the forecast runs on from 8 to 10.
        tracker.set_seeded("seeded", false);
        tracker.push(2.0, &front(9), &[&front(10)]);
        // Window 3, re-seeded from the observed front at 9: forecast to 12.
        tracker.set_seeded("seeded", true);
        tracker.push(3.0, &front(11), &[&front(12)]);
        let report = tracker.finish();
        let w = &report.arms[0].windows;
        assert_eq!(w[0].fc_growth, 4 * H as u64, "from the ignition at 4");
        assert_eq!(w[1].fc_growth, 2 * H as u64, "from its own front at 8, not the observed 6");
        assert_eq!(w[1].hit, H as u64, "column 8 of the observed 6..9");
        assert_eq!(w[2].fc_growth, 3 * H as u64, "from the observed front at 9");
    }

    /// Two arms tracked together keep separate bases: the seeded arm's
    /// growth is measured from the observation, the free arm's from its own
    /// previous forecast.
    #[test]
    fn seeded_and_free_arms_use_different_bases() {
        let mut t = GrowthTracker::new(&[FREE, SEEDED], &front(2), W, H, 30.0, 30.0);
        // Window 1: truth 2 -> 6; both forecast 2 -> 4.
        t.push(24.0, &front(6), &[&front(4), &front(4)]);
        // Window 2: truth 6 -> 8; both forecast a cumulative front at 8.
        t.push(48.0, &front(8), &[&front(8), &front(8)]);
        let report = t.finish();
        let (free, seeded) = (&report.arms[0].windows[1], &report.arms[1].windows[1]);
        assert_eq!(free.fc_growth, 4 * H as u64, "from its own front at 4");
        assert_eq!(seeded.fc_growth, 2 * H as u64, "from the observed front at 6");
        assert_eq!(seeded.iou, Some(1.0));
        assert_eq!(free.precision, Some(0.5));
    }

    /// A window in which nothing burned and nothing was forecast has no
    /// ratios at all, and adds nothing to the pooled scores.
    #[test]
    fn an_empty_window_scores_nothing() {
        let r = run(FREE, &[(6, 6), (6, 6)], 1.0);
        let s = &r.windows[1];
        assert_eq!((s.obs_growth, s.fc_growth), (0, 0));
        assert_eq!((s.iou, s.precision, s.recall), (None, None, None));
        assert_eq!(s.log_growth_ratio, None);
        assert_eq!(r.pooled_iou, Some(1.0));
    }

    #[test]
    fn a_single_window_series_is_scored() {
        let r = run(FREE, &[(6, 6)], 1.0);
        assert_eq!(r.windows.len(), 1);
        assert_eq!(r.windows[0].iou, Some(1.0));
    }
}
