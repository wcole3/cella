//! `open` mode — plain Monte Carlo: `M` members with genes drawn from the
//! ranges below, run independently; the per-cell burn probability is scored
//! as a probabilistic forecast (Brier, consensus IoU, best-threshold IoU)
//! beside the deterministic nulls (persistence, area-matched radial).
//!
//! `assim` mode — after each observation the ensemble is scored, then
//! [`Ensemble::assimilate`] resamples, mutates and admits immigrants, and
//! the members keep simulating (see [`super::assim::maybe_assimilate`]).
//! Every score at t_k is a forecast from the state assimilated at t_{k-1}:
//! the mask at t_k is never seen before it is scored.
//!
//! `evolve` mode (validation E36) runs this same loop for its forecast
//! half, after [`super::evolve::fit_first_days`] has pinned the genes to
//! the fit's winner — `open`, `assim` and `evolve` all end up here with
//! only `mode`/`genes`/`fit` differing between them.

use std::collections::BTreeMap;
use std::path::Path;

use cella_lib::config::CellaConfig;
use cella_lib::explore::driver::Forcing;
use cella_lib::explore::metrics::{brier, iou, mean_sd};
use cella_lib::wildfire::driver::{
    FORCING_HOURS, FORCING_RATE_INDEX, FORCING_WIND_FROM, FORCING_WIND_SPEED, GENE_TAU_DAYS,
    GENE_WIND_ROT_DEG, GENE_WIND_SCALE, STATE_CONTAINED, WildfireDriver,
};
use cella_lib::wildfire::wind_toward_grid_deg;
use cella_lib::{CellType, Ensemble, EnsembleConfig, GeneSpec, ParamValue};
use serde::Serialize;

use crate::diag;
use crate::growth::{Arm, GrowthReport, GrowthTracker};
use crate::knobs::{Knobs, WindSource};
use crate::ladder::{Terrain, area_matched, newly_burned};
use crate::lead::{self, Issue, LeadReport, LeadTracker};
use crate::knobs::Weight;
use crate::modes::assim::{maybe_assimilate, member_score};
use crate::modes::evolve::FitReport;
use crate::nulls::{
    anderson_lb, chamfer_from, grow_ellipse, load_station, radial_mask_from, station_vector_mean,
    wind_schedule_for,
};
use crate::report::{provenance, write_json};
use crate::score::ObsScore;
use crate::{Scenario, Truth, growth_tolerance_m, mask_at};

#[derive(Serialize)]
struct Report {
    scenario: String,
    mode: String,
    /// Which build produced this file, so two runs can be told apart:
    /// the short git commit hash `wildfire_smc` was compiled from
    /// (`"unknown"` if `git` wasn't available at build time).
    binary_git: String,
    /// Which build produced this file, so two runs can be told apart:
    /// the UTC timestamp `wildfire_smc` was compiled at.
    binary_built_utc: String,
    members: usize,
    beta: f64,
    sigma: f64,
    immigrants: f64,
    assim_every: usize,
    genes: Vec<GeneSpec>,
    scores: Vec<ObsScore>,
    final_consensus_iou: f64,
    final_best_threshold_iou: f64,
    final_radial_iou: f64,
    mean_consensus_iou: f64,
    mean_best_threshold_iou: f64,
    /// E54: mean of `ObsScore.area_matched_iou` — the consensus handed the
    /// observed area, as the Circle is.
    mean_area_matched_iou: f64,
    mean_member_iou: f64,
    mean_radial_iou: f64,
    mean_brier_ensemble: f64,
    mean_brier_radial: f64,
    /// Means over every window with a lagged null (k >= 1, see `ObsScore`);
    /// `0.0` if the series never had one (a scenario with a single
    /// observation).
    mean_lagged_persistence_iou: f64,
    mean_brier_lagged_persistence: f64,
    mean_lagged_circle_iou: f64,
    mean_brier_lagged_circle: f64,
    final_genomes: Vec<BTreeMap<String, ParamValue>>,
    /// Present in `evolve` mode: what the fit found before the forecast ran.
    #[serde(skip_serializing_if = "Option::is_none")]
    fit: Option<FitReport>,
    /// Round 7 Task 6 (E46): `"era5"` (default) or `"station"` -- which
    /// wind fed the driver's per-window forcing. New field; every
    /// existing field above is unaffected by this knob.
    wind_source: String,
    /// Round 7 Task 6 (E46): how many scored windows had no station
    /// sample in range and fell back to that window's own ERA5 entry.
    /// Always `0` under `wind_source == "era5"` (the station log is never
    /// consulted at all in that case).
    station_fallback_windows: usize,
    /// Round 7 Task 7 (E49): the containment growth floor the members'
    /// driver actually holds (`WildfireDriver::contain_growth_floor`, set
    /// from `SMC_CONTAIN_GROWTH_FLOOR`; `1e-4` when unset). New field only,
    /// so a report says which floor was in force instead of the reader
    /// having to trust the runner's file name.
    contain_growth_floor: f64,
    /// TEST_PLAN v2.13: the forecast mode this run used, as the values of
    /// `SMC_STATE_CORRECTION` and `SMC_SEED_RIM` that select it — whether
    /// they were set or came from the default. New fields only; they exist
    /// because the default changed, so a report must say which mode it ran.
    state_correction: String,
    seed_rim: String,
    /// `SMC_RATE_INDEX` (speculative, validation E122): the rate-index file
    /// the run was forced with. Omitted when unset.
    #[serde(skip_serializing_if = "Option::is_none")]
    rate_index: Option<String>,
    /// `SMC_OLD_RIM_LIGHT`, `SMC_OLD_RIM_BLOCK`, `SMC_RATE_NOISE` (speculative,
    /// validation E123, E124), as the driver ran with them.
    old_rim_light: f64,
    old_rim_block: usize,
    rate_noise_sd: f64,
    /// E67 (`SMC_WIND_SHIFT_DAYS`): the scenario's daily wind was read this
    /// many days later than its hours say. Zero unless set.
    wind_shift_days: usize,
    /// E91, E92 (`SMC_WEIGHT`): what the filter scored members on:
    /// `overlap` (the whole burned map's IoU), `growth` or `amount`.
    weight_on: String,
    /// E77: the scenario's format. 3 = its times are on the satellite's
    /// clock; 2 = the pack's date stamps, about 34 hours early.
    scenario_format: u32,
    /// E61 (`SMC_LEAD` above 1 only): every forecast scored at each of the
    /// next observations, beside the lagged nulls. See `crate::lead`.
    #[serde(skip_serializing_if = "Option::is_none")]
    lead: Option<LeadReport>,
    /// E53: scores on the cells that burned during each window only, for
    /// the ensemble consensus, the Circle and the lagged Circle. New block;
    /// no earlier field changes value. See `crate::growth`.
    growth: GrowthReport,
}

/// Mean of a numeric gene over the members, or `fallback` when the gene is
/// not part of this run (e.g. `tau_days` with SMC_TAU_OFF).
fn gene_mean_sd(ens: &Ensemble, key: &str, fallback: f64) -> (f64, f64) {
    match ens.genome_stats(key) {
        Some((mean, sd, _, _)) => (mean, sd),
        None => (fallback, 0.0),
    }
}

fn forcing(hours: f64, speed_ms: f64, from_deg: f64, rate_index: Option<f64>) -> Forcing {
    let mut f = Forcing::new();
    f.insert(FORCING_HOURS.into(), hours);
    f.insert(FORCING_WIND_SPEED.into(), speed_ms);
    f.insert(FORCING_WIND_FROM.into(), from_deg);
    if let Some(z) = rate_index {
        f.insert(FORCING_RATE_INDEX.into(), z);
    }
    f
}

/// `SMC_RATE_INDEX=<file beside the scenario>` (speculative, validation
/// E122): per wind window, the rate index as forecast one, two and three
/// windows ahead (`lead1`, `lead2`, `lead3`; equal when the window's own
/// weather is used). The run itself steps a window under `lead1`; the lead
/// forks step their m-th window under `lead{m+1}`.
#[derive(serde::Deserialize)]
struct RateIndex {
    lead1: Vec<f64>,
    lead2: Vec<f64>,
    lead3: Vec<f64>,
}

impl RateIndex {
    fn at(&self, ahead: usize, window: usize) -> f64 {
        [&self.lead1, &self.lead2, &self.lead3][ahead.min(2)][window]
    }
}

/// The shared `open`/`assim`/`evolve`-forecast loop: build the ensemble,
/// step it window by window, score every observation against the ensemble
/// and the deterministic nulls, optionally assimilate
/// ([`maybe_assimilate`]), and write the final [`Report`].
/// The forecasters every `open`/`assim` report scores on growth (E53), in
/// the order their masks are handed to the tracker each window.
///
/// The consensus counts as re-seeded only when every resampled member is
/// rebuilt from the observation (`All`, `Fresh`); otherwise it runs free
/// and its growth is measured from its own previous mask. The area-matched
/// consensus is the same forecast trimmed or padded to the observed area,
/// so it starts where the consensus starts and must carry the same flag.
/// (Until E59 it was always scored as free-running, which measured a
/// re-seeded run's growth from the wrong mask.)
fn growth_arms(state_correction: cella_lib::StateCorrection) -> [Arm; 4] {
    let seeded = matches!(
        state_correction,
        cella_lib::StateCorrection::All | cella_lib::StateCorrection::Fresh
    );
    [
        Arm {
            name: "consensus",
            seeded,
        },
        Arm {
            name: "circle",
            seeded: false,
        },
        Arm {
            name: "lagged_circle",
            seeded: true,
        },
        Arm {
            name: "consensus_area_matched",
            seeded,
        },
    ]
}

#[cfg(test)]
mod growth_arm_tests {
    use super::growth_arms;
    use cella_lib::StateCorrection;

    /// E59 part 2: a rebuilt run's area-matched forecast starts from the
    /// observation, like the consensus it is cut from. Scored as
    /// free-running, its growth was measured from the wrong mask.
    #[test]
    fn the_area_matched_consensus_is_seeded_exactly_when_the_consensus_is() {
        for (sc, seeded) in [
            (StateCorrection::None, false),
            (StateCorrection::Immigrants, false),
            (StateCorrection::All, true),
            (StateCorrection::Fresh, true),
        ] {
            let arms = growth_arms(sc);
            let flag = |name: &str| arms.iter().find(|a| a.name == name).expect("arm exists").seeded;
            assert_eq!(flag("consensus"), seeded, "{sc:?}");
            assert_eq!(flag("consensus_area_matched"), seeded, "{sc:?}");
        }
    }

    /// The nulls do not depend on the forecast mode: the Circle grows from
    /// ignition, the lagged Circle always starts from yesterday's fire.
    #[test]
    fn the_nulls_keep_their_own_starting_line() {
        for sc in [StateCorrection::None, StateCorrection::Fresh] {
            let arms = growth_arms(sc);
            assert_eq!(arms.map(|a| a.name), ["consensus", "circle", "lagged_circle", "consensus_area_matched"]);
            assert!(!arms[1].seeded);
            assert!(arms[2].seeded);
        }
    }
}

#[allow(clippy::too_many_arguments)]
pub(crate) fn run(
    sc: &Scenario,
    truth: &Truth,
    cfg: &CellaConfig,
    out: &Path,
    mode: &str,
    members: usize,
    genes: Vec<GeneSpec>,
    steps_per_day: u64,
    burnt: &[CellType; 2],
    knobs: &Knobs,
    fit: Option<FitReport>,
    dir: &Path,
    terrain: Option<&Terrain>,
    wind_shift_days: usize,
) {
    let assim = mode == "assim";
    // What a resampled member's grid is rebuilt from, and which part of the
    // observed rim is lit. Only `assim` ever assimilates, so only it gets
    // the rebuilt default; see `knobs::resolve_forecast_mode`.
    let forecast_mode = knobs.forecast_mode(assim);
    let rot = knobs.wind_rot_deg;
    let total = sc.grid.width * sc.grid.height;
    let rate_index_file: Option<String> = std::env::var("SMC_RATE_INDEX").ok().filter(|s| !s.is_empty());

    let driver = WildfireDriver {
        // One containment draw per simulated day.
        steps_per_day,
        weather: Vec::new(),
        contain_growth_floor: knobs.contain_growth_floor,
        seed_recent_rim: forecast_mode.seed_recent_rim,
        // Speculative (validation E123, E124); all three default to off.
        old_rim_light: crate::knobs::env_f64("SMC_OLD_RIM_LIGHT", 0.0),
        old_rim_block: crate::knobs::env_usize("SMC_OLD_RIM_BLOCK", 0),
        rate_noise_sd: crate::knobs::env_f64("SMC_RATE_NOISE", 0.0),
    };
    let spec_knobs = (driver.old_rim_light, driver.old_rim_block, driver.rate_noise_sd);
    // Echoed into the report (E49) from the driver itself, not the knob.
    let contain_growth_floor = driver.contain_growth_floor;
    let ens_cfg = EnsembleConfig {
        members,
        seed: knobs.seed,
        genes: genes.clone(),
        track: vec!["Burning".into(), "BurnedOut".into()],
        beta: knobs.beta,
        sigma: knobs.sigma,
        immigrants: knobs.immigrants,
        crossover: knobs.crossover,
        immigrant_reset: knobs.immigrant_reset,
        immigrant_reset_gate: knobs.immigrant_reset_gate,
        state_correction: forecast_mode.state_correction,
        driver: Some(Box::new(driver)),
    };
    let template = cfg
        .build_sim()
        .expect("config builds a grid with its model");
    let mut ens = Ensemble::new(template, &ens_cfg).expect("ensemble builds");

    // Nulls from the ignition set.
    let ignition: Vec<bool> = ens.member_mask(0, burnt);
    let dist = chamfer_from(&ignition, sc.grid.width, sc.grid.height);
    let mut order: Vec<usize> = (0..total).collect();
    order.sort_by_key(|&i| (dist[i], i));
    // The Ellipse null (E41, ERA5 variant), grown window by window from its
    // own previous mask the same way the Circle above grows from the
    // ignition set — except its growth is anisotropic and wind direction
    // changes window to window, so (unlike the Circle's fixed `order`) the
    // mask genuinely has to be carried forward rather than recomputed.
    let mut ellipse_mask = ignition.clone();
    // The observed mask one window back, for the lagged nulls below;
    // starts at the ignition mask, same as `ellipse_mask`, and is only
    // ever read as "yesterday's true perimeter", never grown from itself.
    let mut prev_obs = ignition.clone();
    let mut growth = GrowthTracker::new(
        &growth_arms(forecast_mode.state_correction),
        &ignition,
        sc.grid.width,
        sc.grid.height,
        growth_tolerance_m(truth),
        sc.grid.cell_size_m,
    );

    // E48 (Round 7 Task 3) per-window diagnostics, opt-in via SMC_DIAG=1,
    // and Round 7 Task 6 (E46)'s SMC_WIND_SOURCE=station both need the
    // station log (if any); it's loaded once here, same lookup as `nulls`
    // mode's own. The ignition centroid is fixed for the whole run (the
    // pre-registered E48 entry's own wording: "downwind of the ignition
    // centroid"). Both stay unused (and cost nothing) when neither knob
    // needs them.
    let need_station = knobs.diag || knobs.wind_source == WindSource::Station;
    let station = if need_station { load_station(dir) } else { None };
    crate::knobs::same_t0(sc, "station_hourly.json", station.as_ref().and_then(|s| s.t0_utc.as_deref()));
    let ignition_centroid = diag::centroid(&ignition, sc.grid.width);

    // E46: the wind schedule the loop below actually forces the driver
    // with -- `sc.wind`'s own values unchanged under the default `era5`
    // source (identical to what the driver was forced with before this
    // knob existed -- but see the `Report` struct above: the report
    // itself unconditionally gained `wind_source`/`station_fallback_
    // windows`/`contain_growth_floor` this round, so it is not
    // byte-identical to a pre-Round-7 report even under `era5`), or the
    // station vector mean per window under `station` (falling back to
    // that window's own ERA5 entry, counted, where the station log has a
    // gap). The deterministic nulls and SMC_DIAG's `era5_*` fields below
    // keep reading `sc.wind` directly, regardless of this knob -- only
    // the ensemble's own forcing changes.
    let (wind_schedule, station_fallback_windows) =
        wind_schedule_for(sc, knobs.wind_source, station.as_ref());
    if knobs.wind_source == WindSource::Station {
        eprintln!(
            "  wind_source=station: {station_fallback_windows} of {} scored window(s) fell back to ERA5 (no station sample)",
            wind_schedule.len().saturating_sub(1)
        );
    }

    eprintln!(
        "{}: {}x{}, {} members, mode {mode}, beta {}, sigma {}, immigrants {}, genes {:?}",
        sc.id,
        sc.grid.width,
        sc.grid.height,
        members,
        ens_cfg.beta,
        ens_cfg.sigma,
        ens_cfg.immigrants,
        genes.iter().map(|g| g.key.as_str()).collect::<Vec<_>>()
    );

    // E61: forecasts scored more than one observation ahead. A forecast is
    // "issued" where every member has just been rebuilt from the observed
    // perimeter, so this needs a run that does that at every observation.
    let reseeded_mode = matches!(
        forecast_mode.state_correction,
        cella_lib::StateCorrection::All | cella_lib::StateCorrection::Fresh
    );
    let mut lead_tracker = (knobs.lead > 1).then(|| {
        assert!(
            assim && reseeded_mode && knobs.assim_every == 1 && knobs.assim_until == usize::MAX,
            "SMC_LEAD needs `assim` mode with SMC_STATE_CORRECTION=fresh or all, and every observation \
             assimilated (no SMC_ASSIM_EVERY, no SMC_ASSIM_UNTIL)"
        );
        LeadTracker::new(&lead::ARMS, knobs.lead, growth_tolerance_m(truth), sc.grid.cell_size_m)
    });
    let lead_terrain = terrain.filter(|_| lead_tracker.is_some());
    // What the next forecast is issued from, and what burned in the window
    // before it (the ignition itself, at the start).
    let mut issue = lead_terrain.map(|t| Issue::new(0.0, &ignition, &ignition, t));
    let mut obs_new = ignition.clone();
    // Every observed area so far, for the area forecasts of `lead.rs`.
    let mut area_history = vec![(0.0, ignition.iter().filter(|&&b| b).count() as u64)];
    // Whether the ensemble started the window being stepped from the
    // observed mask: true at the ignition, then only after an observation
    // it assimilated with its members rebuilt.
    let mut reseeded = true;

    let mut scores: Vec<ObsScore> = Vec::new();
    let mut steps_done = 0u64;
    let mut obs_idx = 1usize;
    // E49 (SMC_DIAG=1 only): containment draws since the last scored window.
    let mut pending_draws: Vec<diag::ContainDraw> = Vec::new();
    let windows: Vec<_> = sc.wind.windows(2).zip(wind_schedule.windows(2)).collect();
    let rate_index: Option<RateIndex> = rate_index_file.as_ref().map(|name| {
        let r: RateIndex = crate::load(&dir.join(name));
        assert!(
            [&r.lead1, &r.lead2, &r.lead3].iter().all(|v| v.len() >= windows.len()),
            "{name}: fewer rate-index entries than wind windows"
        );
        r
    });
    for (wi, &(win, driver_win)) in windows.iter().enumerate() {
        let (cur, next) = (&win[0], &win[1]);
        // `driver_cur` is `cur` under the default era5 source, or the
        // station-substituted entry for this window under E46's
        // SMC_WIND_SOURCE=station (same `.hours` either way). Everything
        // below except this one `set_forcing` call -- the deterministic
        // nulls, the scored windows' timing, SMC_DIAG's `era5_*` fields --
        // keeps reading `cur`/`next` from the scenario's own ERA5 `sc.wind`.
        let driver_cur = &driver_win[0];
        ens.set_forcing(forcing(
            driver_cur.hours,
            driver_cur.speed_ms,
            driver_cur.from_deg + rot,
            rate_index.as_ref().map(|r| r.at(0, wi)),
        ))
        .expect("driver applies the weather");
        let target = (next.hours * sc.steps_per_hour).round() as u64;
        if knobs.diag {
            // E49: same steps, but every containment draw is recorded.
            diag::step_recording_contain_draws(
                &mut ens,
                target - steps_done,
                steps_per_day,
                burnt,
                &mut pending_draws,
            );
        } else {
            ens.step_n(target - steps_done).expect("members step");
        }
        steps_done = target;

        if obs_idx < truth.observed_at.len()
            && (truth.observed_at[obs_idx] - next.hours).abs() < 1e-6
        {
            let t = next.hours;
            let obs = mask_at(&truth.arrival_hours, t);
            let obs_n = obs.iter().filter(|&&b| b).count() as u64;
            let prob = ens.state_probability(burnt);
            let mut ious = Vec::with_capacity(members);
            let mut areas = Vec::with_capacity(members);
            // What the filter weights on: the whole map's IoU, or (E91) the
            // match to what burned since the last observation.
            let mut weight_scores = Vec::with_capacity(members);
            for i in 0..members {
                let mask = ens.member_mask(i, burnt);
                ious.push(iou(&mask, &obs));
                weight_scores.push(match knobs.weight {
                    Weight::Overlap => ious[i],
                    other => member_score(other, &mask, &obs, &prev_obs),
                });
                areas.push(mask.iter().filter(|&&b| b).count() as f64);
            }
            let thr_mask = |q: f32| -> Vec<bool> { prob.iter().map(|&p| p >= q).collect() };
            let consensus_mask = thr_mask(0.5);
            let consensus_iou = iou(&consensus_mask, &obs);
            let union_iou = iou(&thr_mask(1e-9), &obs);
            let (mut best_thr_iou, mut best_thr) = (0.0, 0.0);
            for k in 1..=9 {
                let q = k as f32 / 10.0;
                let v = iou(&thr_mask(q), &obs);
                if v > best_thr_iou {
                    best_thr_iou = v;
                    best_thr = f64::from(q);
                }
            }
            let mut radial = vec![false; total];
            for &i in order.iter().take(obs_n as usize) {
                radial[i] = true;
            }
            let radial_prob: Vec<f32> = radial.iter().map(|&b| b as u8 as f32).collect();
            let pers_prob: Vec<f32> = ignition.iter().map(|&b| b as u8 as f32).collect();
            let toward = wind_toward_grid_deg(cur.from_deg + rot).to_radians();
            let lb = anderson_lb(cur.speed_ms);
            ellipse_mask = grow_ellipse(
                &ellipse_mask,
                sc.grid.width,
                sc.grid.height,
                toward,
                lb,
                obs_n as usize,
            );
            let ellipse_prob: Vec<f32> = ellipse_mask.iter().map(|&b| b as u8 as f32).collect();
            // Lagged nulls (controller finding on E40): the fair dummy
            // competitors for a mode that also only ever sees the mask at
            // t_{k-1}. `None` at the very first scored window, where the
            // only "previous" mask is the ignition one already reported as
            // persistence/radial.
            let is_first_obs = obs_idx == 1;
            // At the first window "yesterday's observed mask" is the
            // ignition, so the lagged Circle is the Circle itself.
            let lagged_circle = if is_first_obs {
                radial.clone()
            } else {
                radial_mask_from(&prev_obs, sc.grid.width, sc.grid.height, obs_n as usize)
            };
            let matched = area_matched(&prob, sc.grid.width, sc.grid.height, obs_n as usize);
            let area_matched_iou = iou(&matched, &obs);
            if reseeded_mode {
                growth.set_seeded("consensus", reseeded);
                growth.set_seeded("consensus_area_matched", reseeded);
            }
            growth.push(t, &obs, &[&consensus_mask, &radial, &lagged_circle, &matched]);
            if let (Some(tracker), Some(is), Some(terrain)) = (lead_tracker.as_mut(), issue.as_ref(), lead_terrain) {
                // Lead 1 is the run itself. For the rest, a copy of the
                // ensemble as it stands now, before it learns from this
                // observation, is stepped on through the next windows.
                tracker.push_forecast(is, 1, t, &obs, &prob, terrain);
                let issued_at = obs_idx - 1;
                let mut fork = ens.clone();
                let (mut fork_steps, mut fork_obs) = (steps_done, obs_idx + 1);
                for (ahead, &(fwin, fdriver)) in windows[wi + 1..].iter().enumerate() {
                    if fork_obs >= truth.observed_at.len() || fork_obs - issued_at > knobs.lead {
                        break;
                    }
                    fork.set_forcing(forcing(
                        fdriver[0].hours,
                        fdriver[0].speed_ms,
                        fdriver[0].from_deg + rot,
                        rate_index.as_ref().map(|r| r.at(ahead + 1, wi + 1 + ahead)),
                    ))
                    .expect("driver applies the weather");
                    let fork_target = (fwin[1].hours * sc.steps_per_hour).round() as u64;
                    fork.step_n(fork_target - fork_steps).expect("members step");
                    fork_steps = fork_target;
                    if (truth.observed_at[fork_obs] - fwin[1].hours).abs() < 1e-6 {
                        let fork_obs_mask = mask_at(&truth.arrival_hours, fwin[1].hours);
                        tracker.push_forecast(
                            is,
                            fork_obs - issued_at,
                            fwin[1].hours,
                            &fork_obs_mask,
                            &fork.state_probability(burnt),
                            terrain,
                        );
                        fork_obs += 1;
                    }
                }
            }
            let (lagged_persistence_iou, brier_lagged_persistence, lagged_circle_iou, brier_lagged_circle) =
                if is_first_obs {
                    (None, None, None, None)
                } else {
                    let lagged_persistence_prob: Vec<f32> =
                        prev_obs.iter().map(|&b| b as u8 as f32).collect();
                    let lagged_circle_prob: Vec<f32> =
                        lagged_circle.iter().map(|&b| b as u8 as f32).collect();
                    (
                        Some(iou(&prev_obs, &obs)),
                        Some(brier(&lagged_persistence_prob, &obs)),
                        Some(iou(&lagged_circle, &obs)),
                        Some(brier(&lagged_circle_prob, &obs)),
                    )
                };
            let max_iou = ious.iter().cloned().fold(0.0, f64::max);
            let max_weight_score = weight_scores.iter().cloned().fold(f64::MIN, f64::max);
            let w: Vec<f64> = weight_scores
                .iter()
                .map(|&v| (ens_cfg.beta * (v - max_weight_score)).exp())
                .collect();
            let wsum: f64 = w.iter().sum();
            let ess = wsum * wsum / w.iter().map(|x| x * x).sum::<f64>();
            let (p0m, p0s) = gene_mean_sd(&ens, "model.p0", f64::NAN);
            // 150 is the old "decay off" sentinel the summaries expect when
            // the tau gene is absent.
            let (taum, taus) = gene_mean_sd(&ens, GENE_TAU_DAYS, 150.0);
            let (durm, _) = gene_mean_sd(&ens, "model.burn_duration", f64::NAN);
            let (wsm, _) = gene_mean_sd(&ens, GENE_WIND_SCALE, 1.0);
            let contained_fraction = ens.state_fraction(STATE_CONTAINED);
            let window_diag = if knobs.diag {
                let genomes = ens.genomes();
                let (station_speed_ms, station_toward_deg) = match &station {
                    Some(log) => {
                        let (speed, toward_st) = station_vector_mean(log, cur.hours, next.hours);
                        (Some(speed), Some(toward_st.to_degrees()))
                    }
                    None => (None, None),
                };
                let counts = diag::head_flank_decompose(
                    &consensus_mask,
                    &obs,
                    sc.grid.width,
                    ignition_centroid,
                    toward,
                );
                Some(diag::WindowDiag {
                    era5_speed_ms: cur.speed_ms,
                    era5_from_deg: cur.from_deg + rot,
                    era5_toward_deg: toward.to_degrees(),
                    station_speed_ms,
                    station_toward_deg,
                    p0_median: diag::median_gene(&genomes, "model.p0").unwrap_or(f64::NAN),
                    wind_scale_median: diag::median_gene(&genomes, GENE_WIND_SCALE)
                        .unwrap_or(1.0),
                    wind_rot_deg_median: diag::median_gene(&genomes, GENE_WIND_ROT_DEG),
                    wind_rot_deg_iqr: diag::iqr_gene(&genomes, GENE_WIND_ROT_DEG),
                    downwind_miss: counts.downwind_miss,
                    crosswind_miss: counts.crosswind_miss,
                    downwind_false_positive: counts.downwind_false_positive,
                    crosswind_false_positive: counts.crosswind_false_positive,
                    min_growth_uncontained: pending_draws
                        .iter()
                        .map(|d| d.growth_raw)
                        .reduce(f64::min),
                    contain_draws: std::mem::take(&mut pending_draws),
                })
            } else {
                None
            };
            let score = ObsScore {
                hours: t,
                obs_burned: obs_n,
                mean_member_iou: mean_sd(&ious).0,
                best_member_iou: max_iou,
                consensus_iou,
                union_iou,
                best_threshold_iou: best_thr_iou,
                best_threshold: best_thr,
                area_matched_iou,
                area_ratio_mean: areas.iter().sum::<f64>() / members as f64 / obs_n.max(1) as f64,
                brier_ensemble: brier(&prob, &obs),
                brier_radial: brier(&radial_prob, &obs),
                brier_persistence: brier(&pers_prob, &obs),
                radial_iou: iou(&radial, &obs),
                persistence_iou: iou(&ignition, &obs),
                ellipse_iou: iou(&ellipse_mask, &obs),
                brier_ellipse: brier(&ellipse_prob, &obs),
                lagged_persistence_iou,
                brier_lagged_persistence,
                lagged_circle_iou,
                brier_lagged_circle,
                ess,
                p0_mean: p0m,
                p0_std: p0s,
                tau_mean: taum,
                tau_std: taus,
                dur_mean: durm,
                wind_scale_mean: wsm,
                contained_fraction,
                diag: window_diag,
            };
            eprintln!(
                "  t={t:5.0}h obs {obs_n:7} | member IoU mean {:.3} best {:.3} | consensus {:.3} bestthr {:.3}@{:.1} | radial {:.3} | Brier ens {:.4} radial {:.4} | ESS {:.1} | p0 {:.2}±{:.2} tau {:.1} | contained {:.0}%",
                score.mean_member_iou,
                max_iou,
                consensus_iou,
                best_thr_iou,
                best_thr,
                score.radial_iou,
                score.brier_ensemble,
                score.brier_radial,
                ess,
                p0m,
                p0s,
                taum,
                100.0 * contained_fraction
            );
            scores.push(score);

            // The containment draw for the day just scored ran inside step_n
            // at the day boundary (the driver's period); only learning is left.
            reseeded = maybe_assimilate(
                &mut ens,
                assim,
                &obs,
                (knobs.weight != Weight::Overlap).then_some((&prev_obs[..], knobs.weight)),
                burnt,
                obs_idx,
                truth.observed_at.len(),
                knobs.assim_every,
                knobs.assim_until,
            ) && reseeded_mode;
            if let Some(terrain) = lead_terrain {
                obs_new = newly_burned(&obs, &prev_obs, &obs_new);
                area_history.push((t, obs_n));
                issue = Some(Issue::new(t, &obs, &obs_new, terrain).with_history(&area_history));
            }
            prev_obs = obs;
            obs_idx += 1;
            if scores.len() >= knobs.max_days {
                break;
            }
        }
    }

    let n = scores.len() as f64;
    let mean = |f: &dyn Fn(&ObsScore) -> f64| scores.iter().map(f).sum::<f64>() / n;
    // Lagged-null means, over the windows that have one (k >= 1); 0.0 if
    // the series never had a second observation.
    let mean_lagged = |f: &dyn Fn(&ObsScore) -> Option<f64>| -> f64 {
        let vals: Vec<f64> = scores.iter().filter_map(f).collect();
        if vals.is_empty() {
            0.0
        } else {
            vals.iter().sum::<f64>() / vals.len() as f64
        }
    };
    let (binary_git, binary_built_utc) = provenance();
    let report = Report {
        scenario: sc.id.clone(),
        mode: mode.to_string(),
        binary_git,
        binary_built_utc,
        members,
        beta: ens_cfg.beta,
        sigma: ens_cfg.sigma,
        immigrants: ens_cfg.immigrants,
        assim_every: knobs.assim_every,
        genes,
        final_consensus_iou: scores.last().map_or(0.0, |s| s.consensus_iou),
        final_best_threshold_iou: scores.last().map_or(0.0, |s| s.best_threshold_iou),
        final_radial_iou: scores.last().map_or(0.0, |s| s.radial_iou),
        mean_consensus_iou: mean(&|s| s.consensus_iou),
        mean_best_threshold_iou: mean(&|s| s.best_threshold_iou),
        mean_area_matched_iou: mean(&|s| s.area_matched_iou),
        mean_member_iou: mean(&|s| s.mean_member_iou),
        mean_radial_iou: mean(&|s| s.radial_iou),
        mean_brier_ensemble: mean(&|s| s.brier_ensemble),
        mean_brier_radial: mean(&|s| s.brier_radial),
        mean_lagged_persistence_iou: mean_lagged(&|s| s.lagged_persistence_iou),
        mean_brier_lagged_persistence: mean_lagged(&|s| s.brier_lagged_persistence),
        mean_lagged_circle_iou: mean_lagged(&|s| s.lagged_circle_iou),
        mean_brier_lagged_circle: mean_lagged(&|s| s.brier_lagged_circle),
        final_genomes: ens.genomes(),
        scores,
        fit,
        wind_source: knobs.wind_source.as_str().to_string(),
        station_fallback_windows,
        contain_growth_floor,
        state_correction: forecast_mode.state_correction_name().to_string(),
        seed_rim: forecast_mode.seed_rim_name().to_string(),
        rate_index: rate_index_file,
        old_rim_light: spec_knobs.0,
        old_rim_block: spec_knobs.1,
        rate_noise_sd: spec_knobs.2,
        wind_shift_days,
        weight_on: knobs.weight.name().to_string(),
        scenario_format: sc.format_version,
        lead: lead_tracker.map(LeadTracker::finish),
        growth: growth.finish(),
    };
    write_json(out, &report);
    eprintln!(
        "mean consensus IoU {:.3} | best-threshold {:.3} | radial {:.3} | lagged persistence {:.3} lagged circle {:.3} | Brier ens {:.4} vs radial {:.4} -> {}",
        report.mean_consensus_iou,
        report.mean_best_threshold_iou,
        report.mean_radial_iou,
        report.mean_lagged_persistence_iou,
        report.mean_lagged_circle_iou,
        report.mean_brier_ensemble,
        report.mean_brier_radial,
        out.display()
    );
}
