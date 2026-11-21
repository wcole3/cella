//! Ensemble forecasting for the wildfire model (validation E24 / E25 / E28),
//! built on the library's model-agnostic [`cella_lib::Ensemble`] plus the
//! [`cella_lib::wildfire::WildfireDriver`] — the same two pieces any other
//! model would use.
//!
//! Background for newcomers. An *ensemble* is a set of `M` simulation
//! "members" (also called *particles* in sequential Monte Carlo, SMC), each
//! with its own gene values (model settings such as `model.p0`, the base
//! ignition probability) and random seed. Running many members gives a
//! per-cell burn *probability* instead of one yes/no map. A forecast is
//! scored with IoU (intersection over union of the burned cell sets; 1 is a
//! perfect match) and the Brier score (mean squared error of the predicted
//! probability against the 0/1 outcome; lower is better). "Consensus" means
//! cells that at least half the members burned. *Resampling* means copying
//! well-scoring members over poorly-scoring ones; *immigrants* are fresh
//! random members injected to keep diversity. The scores are always printed
//! next to simple "null" forecasters (persistence, circle, ellipse; see
//! `nulls.rs`), because a model is only interesting where it beats them.
//!
//! # Modes
//!
//! `open` mode — plain Monte Carlo: `M` members with genes drawn from the
//! default gene list below, run independently; the per-cell burn probability
//! is scored as a probabilistic forecast (Brier, consensus IoU,
//! best-threshold IoU) beside the deterministic nulls (persistence,
//! area-matched radial).
//!
//! `assim` mode — "assimilation": after each observation the ensemble is
//! scored, then [`Ensemble::assimilate`] resamples, mutates and admits
//! immigrants, and the members keep simulating. Every score at t_k is a
//! forecast from the state assimilated at t_{k-1}: the mask at t_k is never
//! seen before it is scored.
//!
//! `evolve` mode (validation E36) — fit first: a genetic algorithm
//! ([`cella_lib::Evolution`] with the same driver) searches the genes for the
//! settings whose single run best matches the first `SMC_FIT_DAYS` observed
//! perimeters (mean IoU over those days). The winner is then run forward as
//! an `open` ensemble (every member = the fitted genes, its own seed) and
//! scored on every observation, so the days after the fit window are honest
//! forecasts and directly comparable with `assim` on the same days.
//!
//! `map` mode (validation E37) — MAP-Elites illumination of the spread genes
//! (`model.p0`, `model.burn_duration`, `wind_scale`): no objective, two
//! behaviour axes (growth of the burned area, elongation of its shape) over
//! `SMC_MAP_DAYS` days of the scenario's weather. The report is the archive:
//! which shapes and sizes the model can produce at all, next to the observed
//! perimeter's own growth and elongation on the same days.
//!
//! `replay` mode (validation E43 fix round 1) — a post-hoc diagnostic on a
//! `map`-mode archive (`SMC_MAP_REPLAY=<path>`, required): re-evaluates its
//! top elites (by elongation, among those at/above the observed size) and
//! reports connected-component stats ([`cella_lib::explore::metrics::largest_component_stats`])
//! on the burned set each one produces, so a "stretched" elongation number
//! can be told apart from a round core plus a few cells scattered far away
//! (spot-fire embers). See [`run_replay`]'s own doc comment.
//!
//! Growth scores (validation E53): every `open`/`assim`/`evolve` and
//! `nulls` report carries a `growth` block scoring only the cells that
//! burned during each window, strictly and with a space tolerance and a
//! one-step time tolerance — see `growth.rs`. `SMC_GROWTH_TOL_M` overrides
//! the space tolerance (default: `truth.json`'s `spatial_accuracy_m`).
//!
//! The area-matched physics ladder (validation E54): `nulls` reports carry
//! a `ladder` block — deterministic forecasters handed the observed area
//! like the Circle, each adding one of the model's own terms (barriers,
//! slope, fuel, wind) to the spread rate — and ensemble reports score the
//! consensus trimmed or padded to the observed area
//! (`area_matched_iou`). See `ladder.rs`.
//!
//! `nulls` mode — scores only the deterministic null forecasters (no
//! ensemble); implemented in `nulls.rs` (`run_nulls`). Includes the
//! barrier-obeying Circle (validation E50), which may not cross cells the
//! fire model cannot burn.
//!
//! # Usage (from cella_lib/)
//!
//! ```text
//! cargo run --release --example wildfire_smc -- <scenario_dir> <members> <mode> <out.json>
//! # e.g.
//! SMC_SEED=1 SMC_MAX_DAYS=5 cargo run --release --example wildfire_smc -- \
//!     ../validation/data/scenarios/Bear_2020 32 assim /tmp/bear_assim.json
//! ```
//!
//! `<mode>` is `open|assim|evolve|map|replay|nulls`. Only `<scenario_dir>`
//! (needs `scenario.json`, `truth.json`, `config.json`) is required. Defaults:
//! `<members>` 32 (ignored by `map`/`replay`/`nulls`), `<mode>` `open`,
//! `<out.json>` `smc_report.json`. Any other mode string is rejected: the
//! program prints the valid modes and exits with status 2.
//!
//! # Environment knobs
//!
//! All optional; a value that fails to parse is silently treated as unset
//! (except `SMC_CONTAIN_GROWTH_FLOOR`, which panics on an invalid number).
//! Boolean knobs (`SMC_IMM_RESET`, `SMC_SPOT`, `SMC_CONTAIN`, `SMC_TAU_OFF`,
//! `SMC_DIAG`) are on when set to a number above 0, e.g. `=1`.
//!
//! Ensemble / filter settings:
//! - `SMC_BETA` (3; 10 until the amount-weighted filter became the default):
//!   selection sharpness for resampling; larger = the best members dominate
//!   more.
//! - `SMC_WEIGHT=overlap|growth|amount` (amount; E91, E92): what a member
//!   is scored on when the filter weights it. `overlap` is the IoU of its
//!   whole burned map with the observed one. `growth` is the IoU of what it
//!   burned since the last observation with what was observed to burn since
//!   then (E91: it rewards burning everywhere). `amount` is how close the
//!   number of cells it burned since the last observation is to the number
//!   observed, wherever they are.
//!
//!   The amount-weighted filter (`SMC_WEIGHT=amount`, `SMC_BETA=3`, the
//!   spread probability's prior from 0.02) is the default by the operator's
//!   decision of 2026-11-20 (validation E90, E92, E94 to E106). The filter
//!   before it is `SMC_WEIGHT=overlap SMC_BETA=10
//!   SMC_PRIOR=validation/scripts/experiments/priors/e25_floor_008.json`.
//!   Like the forecast mode below, this default is the current baseline,
//!   not a commitment; the library's own defaults are unchanged.
//! - `SMC_SIGMA` (0.2): size of the mutation applied to resampled children.
//! - `SMC_IMMIGRANTS` (0): fraction of fresh random members per assimilation.
//! - `SMC_CROSSOVER` (0): crossover (gene mixing between two parents) rate.
//! - `SMC_SEED` (0): ensemble / search seed.
//! - `SMC_ASSIM_EVERY` (1): assimilate every N observations (`assim` mode).
//! - `SMC_MAX_DAYS=<n>` (unset = every observation day in the scenario): stop
//!   after the n-th scored day. Applies to `open`, `assim` and `evolve`'s
//!   forecast half (not `map`; `SMC_MAP_DAYS` is its equivalent). Added for
//!   the 2026-09-12 ensemble-parallelism benchmark so a timing run does not
//!   pay for the whole ~23-30 day scenario.
//!
//! - `SMC_ASSIM_UNTIL=<n>` (E62; unset = every observation): the last
//!   observation `assim` mode assimilates, counted like `SMC_MAX_DAYS`.
//!   After it the ensemble runs on with the parameters and state it has:
//!   "learn for n days, then forecast".
//! - `SMC_LEAD=<n>` (E61; unset or 1 = off): also score every forecast at
//!   each of the next n observations. After each observation is scored, a
//!   copy of the ensemble is stepped on through the following windows
//!   without seeing them; the run itself is unchanged. The report gains a
//!   `lead` block: for each lead, growth since the forecast was issued,
//!   for the consensus and for the lagged rings (`lead.rs`). Needs `assim`
//!   mode with every observation assimilated and
//!   `SMC_STATE_CORRECTION=fresh` or `all`. Costs about n times the run.
//!
//! Immigrants and state correction (what a newly resampled member's grid and
//! driver state look like):
//! - `SMC_IMM_RESET=1`: immigrants start uncontained, with p0 from their own
//!   genome.
//! - `SMC_IMM_RESET_GATE=<f64>` (E39): gate that reset on evidence — an
//!   immigrant is reset only while the last assimilation's area ratio (mean
//!   member burned area / observed burned area) is below this value, i.e.
//!   only while the population is under-predicting the observed area. Setting
//!   it takes the decision away from `SMC_IMM_RESET`, which is then ignored.
//! - `SMC_STATE_CORRECTION=fresh|all|immigrants|none` (E40/E40b/E59): what
//!   happens to a resampled child's *grid* at each assimilation.
//!   - `fresh`: the grid is put back to the scenario's starting grid and the
//!     observed perimeter is written onto it — observed cells become the
//!     model's burned type, except fuel cells on the rim (next to unobserved
//!     fuel), which become burning at age 0. A true rebuild: each forecast
//!     window starts from the last observed fire.
//!   - `all` (E40b) and `immigrants` (E40): the observation is written onto
//!     a clone of a parent's stepped grid — every resampled child under
//!     `all`, only the immigrants under `immigrants`. Whatever the parent
//!     burned outside the observation stays, and an observed cell the
//!     parent had already burned is not fuel and is never rim.
//!   - `none`: no correction; a child's grid is a clone of a resampled
//!     parent. This was the default until TEST_PLAN v2.13.
//!
//!   Corrected children are always uncontained, so `SMC_IMM_RESET` and
//!   `SMC_IMM_RESET_GATE` are ignored for them; each keeps its own
//!   learned/mutated genome, so learning continues. An unrecognised value
//!   stops the run. `SMC_IMM_SOURCE=observed` is an older alias for
//!   `SMC_STATE_CORRECTION=immigrants` (E40's original runner uses it);
//!   `SMC_STATE_CORRECTION` wins if both are set.
//! - `SMC_SEED_RIM=recent|whole` (E58/E59): `recent` sets burning only the
//!   part of the observed rim that burned since the last different
//!   observation and burns out the rest; `whole` sets the whole rim burning
//!   (E40's rule). Only changes anything under `fresh` (E58).
//! - **Default** (TEST_PLAN v2.13, decided in one place,
//!   `knobs::resolve_forecast_mode`): `assim` mode with neither knob set
//!   runs `fresh` + `recent`, E59's `fresh_recent` arm. Naming
//!   `SMC_STATE_CORRECTION` gives exactly that value with the whole rim
//!   unless `SMC_SEED_RIM=recent` is also set, so runs that named it before
//!   the default changed are unaffected; `SMC_STATE_CORRECTION=none` is the
//!   old default. `open` and `evolve` never assimilate and are unchanged.
//!   The report's `state_correction` and `seed_rim` fields say which mode a
//!   run used. This default is the current baseline, not a commitment: the
//!   library's own defaults are unchanged.
//!
//! Genes:
//! - `SMC_PRIOR=path.json`: a JSON array of genes replacing the default list.
//! - `SMC_CONTAIN=1`: add the containment genes `contain_a`/`contain_b`, so
//!   the driver draws a containment once a day — the E28 operator.
//! - `SMC_TAU_OFF=1`: drop the `tau_days` gene so containment is the only stop.
//! - `SMC_SPOT=1` (E43): switch spotting (embers landing ahead of the front)
//!   on in the config's wildfire model — see [`enable_spotting`] — and add
//!   `model.spotting.p_spot` and `model.spotting.median_distance` to the gene
//!   list, so `map` mode illuminates the spread genes *and* spotting together.
//! - `SMC_WIND_ROT_GENE=<f64>` (off; E30b): half-width in degrees of a free,
//!   per-member `wind_rot_deg` gene, uniform on [-h, h], added to the gene
//!   list only when set; see
//!   [`cella_lib::wildfire::driver::GENE_WIND_ROT_DEG`]. Each member learns
//!   its own offset to the forcing's wind *from*-bearing, on top of any fixed
//!   `SMC_WIND_ROT_DEG` rotation (the fixed knob rotates the input once for
//!   everyone; this one lets the filter search for a per-member correction).
//! - `SMC_WIND_ROT_SIGMA=<f64>` (unset; Round 7 Task 5/E45): a per-gene
//!   mutation-size override on `wind_rot_deg` only; no effect unless
//!   `SMC_WIND_ROT_GENE` is also set — see [`priors::build_genes`]. Unset
//!   leaves the gene at the engine's own default sigma. `0` freezes the gene
//!   at each member's birth draw (resampling still copies it and selection
//!   still acts on it; only mutation stops), isolating per-member angular
//!   *diversity* from the *learning* half of the gene.
//!
//! Weather and clock:
//! - `SMC_WIND_ROT_DEG` (0): rotate the whole wind schedule by a fixed number
//!   of degrees.
//! - `SMC_STEPS_SCALE=<f64>` (1; E30b): a faster clock — multiplies the
//!   scenario's own `steps_per_hour` before anything else reads it, so the
//!   forcing schedule's window step-counts and the wildfire driver's
//!   containment period (`steps_per_day` is computed from the same field)
//!   stretch together; one observation window still spans one day of weather
//!   at any scale. `SMC_STEPS_SCALE=4` turns E30's 50 ticks/day into 200: the
//!   arrival rule's one-cell-per-tick cap rises from 1.5 km/day to 6 km/day.
//! - `SMC_WIND_SOURCE=era5|station` (era5; Round 7 Task 6/E46): which wind
//!   feeds the driver's per-window forcing in `open`/`assim`/`evolve`-forecast
//!   mode (`modes::open::run`). `station` replaces each window's ERA5 (speed,
//!   from-bearing) with the station log's vector mean over that same window —
//!   same daily cadence — falling back to that window's own ERA5 entry
//!   (counted as `station_fallback_windows` in the report) where the station
//!   log has no samples in range or no station file exists; see
//!   [`nulls::wind_schedule_for`]. `era5` leaves every pre-existing field's
//!   *value* unchanged, but the report is not byte-identical to a
//!   pre-Round-7 one, since it unconditionally gained `wind_source`,
//!   `station_fallback_windows` and `contain_growth_floor`. The deterministic
//!   nulls and `SMC_DIAG`'s `era5_*`/`station_*` fields always read the
//!   scenario's own ERA5 (or the station log directly) regardless of this
//!   knob; only the ensemble's own forcing changes.
//! - `SMC_STATION_WIND=<path>`: path of the station wind log used by
//!   `nulls` mode, `SMC_DIAG` and `SMC_WIND_SOURCE=station` (default: the
//!   scenario's own `station_hourly.json`; see `nulls::load_station`).
//!
//! Spread rule (E30/E30a): `SMC_SPREAD=bernoulli|arrival`,
//! `SMC_WIND_LAW=exponential|rear_focus`, `SMC_C2=<f64>`,
//! `SMC_ARRIVAL_JITTER=<f64>` override the scenario config's wildfire spread
//! rule / wind law / c2 / jitter before the config is turned into a `Sim` —
//! see [`configure_spread`]. Each of the four is independent; any left unset
//! keeps the scenario config's own value, so setting none of them is a no-op.
//! E30's recommended setting is `SMC_SPREAD=arrival SMC_WIND_LAW=rear_focus`
//! with `c2` and jitter left at the config's defaults.
//!
//! Containment: `SMC_CONTAIN_GROWTH_FLOOR=<f>` (1e-4; Round 7 Task 7/E49): the
//! floor the containment draw clamps a day's growth ratio to before taking its
//! log (`WildfireDriver::contain_growth_floor`). Unset is the value the
//! operator always used, so runs are unchanged; the floor in force is echoed
//! as the report's `contain_growth_floor` field. Must be finite and > 0.
//!
//! `evolve` mode: `SMC_FIT_DAYS` (3) observations to fit on, `SMC_GENERATIONS`
//! (20), `SMC_POP` (24) population, `SMC_REPEATS` (2) runs per genome.
//!
//! `map` mode: `SMC_MAP_DAYS` (5) days of weather, `SMC_GENERATIONS` (30),
//! `SMC_POP` (32, MAP-Elites batch size), `SMC_MAP_GROWTH_MAX` (0.1, upper end
//! of the growth behaviour axis).
//!
//! `replay` mode: `SMC_MAP_REPLAY=path.json` (required: the `map`-mode report
//! to re-evaluate), `SMC_REPLAY_TOP` (5 elites), `SMC_REPLAY_SEEDS` (3 seeds
//! per elite).
//!
//! Diagnostics: `SMC_DIAG=1` (off; E48/Round 7 Task 3): opt-in per-window
//! diagnostics on `ObsScore` — a new `diag` field, omitted from the JSON when
//! unset so every existing field is byte-identical to before this knob
//! existed. Emitted by `open`, `assim` and `evolve`'s forecast half alike,
//! since all three step through the same `modes::open::run` loop. See
//! [`diag`] for what it adds: the ERA5 wind vector and (when
//! `station_hourly.json` exists for the scenario) the station vector mean for
//! the window, the ensemble's per-window median `model.p0`/`wind_scale`/
//! `wind_rot_deg` (the last `None` unless `SMC_WIND_ROT_GENE` is set), the
//! per-window interquartile range (spread) of `wind_rot_deg`
//! (`wind_rot_deg_iqr`, `None` under the same rule), and a head-vs-flank
//! decomposition of the consensus-vs-truth miss and false-positive cells
//! (downwind of the ignition centroid, by the window's ERA5 "toward"
//! direction, vs cross/upwind). Round 7 Task 7 (E49) adds `contain_draws`
//! (every daily containment draw since the previous scored window: burned
//! count before/after, raw growth ratio before the floor, the member's
//! `contain_a`/`contain_b`, and whether it was contained) and
//! `min_growth_uncontained` (the smallest of those raw growths).
//!
//! Default genes (the E25 prior, floor lowered in E90): `model.p0` log-uniform 0.02–0.6,
//! `model.burn_duration` 5–20, `tau_days` log-uniform 2–100 days,
//! `wind_scale` 0–1.5.
//!
//! ## Module map
//!
//! `main` itself only parses the CLI/env and loads `scenario.json`/
//! `truth.json`/`config.json`, then dispatches to one of `modes::{open,
//! evolve, map}::run_*` (`assim` mode runs `modes::open::run` too — see
//! that module's own doc comment) or `nulls::run_nulls`. `knobs` centralises
//! the `SMC_*` env parsing; `priors` builds the gene list and the
//! config-time spread/spotting overrides; `nulls` holds every deterministic
//! dummy forecaster (persistence, Circle, Ellipse, their lagged variants);
//! `score` holds the per-observation report-row structs; `report` holds the
//! JSON-writing and build-provenance boilerplate every mode's report ends
//! with; `diag` holds the opt-in (`SMC_DIAG=1`) per-window diagnostics
//! (E48) that `modes::open::run` attaches to `ObsScore.diag`.

use std::path::{Path, PathBuf};

use cella_lib::config::CellaConfig;
use cella_lib::wildfire::driver::WeatherWindow;
use cella_lib::{CellType, GeneSpec};
use serde::Deserialize;

mod diag;
mod feds;
mod knobs;
mod growth;
mod hourly;
mod ladder;
mod lead;
mod modes;
mod nulls;
mod priors;
mod report;
mod score;

#[derive(Deserialize)]
struct Scenario {
    format_version: u32,
    id: String,
    grid: GridMeta,
    wind: Vec<WindEntry>,
    steps_per_hour: f64,
    /// When hour 0 is, ISO-8601 UTC. Read only to check that the files
    /// beside the scenario count from the same hour (`knobs::same_t0`).
    #[serde(default)]
    t0_utc: Option<String>,
    /// Format 3 only: the scenario's times are on the satellite's clock
    /// (validation E77). See [`knobs::Clock`].
    #[serde(default)]
    clock: Option<knobs::Clock>,
}

#[derive(Deserialize)]
struct GridMeta {
    width: usize,
    height: usize,
    /// Cell edge, metres. Read only by the growth scores (to turn the
    /// truth's accuracy into a distance in cells).
    #[serde(default = "default_cell_size_m")]
    cell_size_m: f64,
}

fn default_cell_size_m() -> f64 {
    30.0
}

/// The truth's stated spatial accuracy when `truth.json` does not give
/// one: the 375 m of the satellite pixels the six-fire pack's masks come
/// from.
fn default_spatial_accuracy_m() -> f64 {
    375.0
}

#[derive(Deserialize, Clone, Copy)]
struct WindEntry {
    hours: f64,
    speed_ms: f64,
    from_deg: f64,
}

#[derive(Deserialize)]
struct Truth {
    format_version: u32,
    observed_at: Vec<f64>,
    arrival_hours: Vec<f64>,
    /// How finely the observed masks resolve the fire edge, metres. The
    /// space tolerance of the growth scores (`growth.rs`).
    #[serde(default = "default_spatial_accuracy_m")]
    spatial_accuracy_m: f64,
}

/// The growth scores' space tolerance, metres: `SMC_GROWTH_TOL_M` if set,
/// else the truth's own stated accuracy.
fn growth_tolerance_m(truth: &Truth) -> f64 {
    knobs::env_f64("SMC_GROWTH_TOL_M", truth.spatial_accuracy_m)
}

fn load<T: for<'de> Deserialize<'de>>(path: &Path) -> T {
    let text =
        std::fs::read_to_string(path).unwrap_or_else(|e| panic!("reading {}: {e}", path.display()));
    serde_json::from_str(&text).unwrap_or_else(|e| panic!("parsing {}: {e}", path.display()))
}

fn mask_at(arrival: &[f64], t: f64) -> Vec<bool> {
    arrival.iter().map(|&a| a >= 0.0 && a <= t).collect()
}

/// The scenario's wind as a driver schedule (hours are absolute).
fn weather_schedule(sc: &Scenario, rot: f64) -> Vec<WeatherWindow> {
    sc.wind
        .iter()
        .map(|w| WeatherWindow {
            hours: w.hours,
            speed_ms: w.speed_ms,
            from_deg: w.from_deg + rot,
        })
        .collect()
}

/// Every mode the example understands.
const MODES: [&str; 6] = ["open", "assim", "evolve", "map", "replay", "nulls"];

/// Checks the `<mode>` argument. `None` (not given) means `open`. A name that
/// is not in [`MODES`] is an error that lists the valid ones, so a typo does
/// not silently run the `open` loop.
fn parse_mode(arg: Option<&str>) -> Result<String, String> {
    let mode = arg.unwrap_or("open");
    if MODES.contains(&mode) {
        Ok(mode.to_string())
    } else {
        Err(format!(
            "unknown mode `{mode}`; valid modes are: {}",
            MODES.join(", ")
        ))
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let dir = PathBuf::from(args.get(1).expect("scenario dir"));
    let members: usize = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(32);
    let mode = parse_mode(args.get(3).map(String::as_str)).unwrap_or_else(|e| {
        eprintln!("error: {e}");
        std::process::exit(2);
    });
    let out = PathBuf::from(
        args.get(4)
            .cloned()
            .unwrap_or_else(|| "smc_report.json".into()),
    );
    let knobs = knobs::Knobs::from_env();
    let prior: Vec<GeneSpec> = std::env::var("SMC_PRIOR")
        .ok()
        .map(|p| load(Path::new(&p)))
        .unwrap_or_else(priors::default_genes);
    let mut genes = priors::build_genes(
        prior,
        knobs.contain,
        knobs.tau_off,
        knobs.spot,
        knobs.wind_rot_gene,
        knobs.wind_rot_sigma,
    );
    // Speculative (validation E122): `SMC_RATE_GAIN_MAX=<f64>` makes the driver's
    // gain on the rate index a gene on [0, max]. Unset, the gain is 1.
    if let Some(hi) = knobs::env_f64_opt("SMC_RATE_GAIN_MAX") {
        genes.push(GeneSpec::range(cella_lib::wildfire::driver::GENE_RATE_GAIN, 0.0, hi));
    }

    let mut sc: Scenario = load(&dir.join("scenario.json"));
    knobs::apply_steps_scale(&mut sc, knobs.steps_scale);
    // E67: a format 2 scenario's day labels run early, so the weather that
    // belongs to a window is later than its hours say. Both default to no
    // shift. E77: a format 3 scenario is on the real clock and takes none.
    let wind_shift_days = knobs::env_usize("SMC_WIND_SHIFT_DAYS", 0);
    let weather_shift_h = knobs::env_f64("SMC_WEATHER_SHIFT_H", 0.0);
    let truth_lag_h = knobs::truth_lag_h(
        sc.format_version,
        sc.clock.as_ref(),
        (wind_shift_days, weather_shift_h),
        knobs::env_f64_opt("SMC_TRUTH_LAG_H"),
    )
    .unwrap_or_else(|e| panic!("{}: {e}", dir.display()));
    knobs::apply_wind_shift_days(&mut sc, wind_shift_days);
    let truth: Truth = load(&dir.join("truth.json"));
    let mut cfg: CellaConfig = load(&dir.join("config.json"));
    priors::configure_spread(
        &mut cfg,
        knobs.spread.as_deref(),
        knobs.wind_law.as_deref(),
        knobs.c2,
        knobs.arrival_jitter,
    );
    if knobs.spot {
        priors::enable_spotting(&mut cfg);
    }
    assert_eq!(truth.format_version, sc.format_version, "truth.json and scenario.json are different formats");
    let burnt = [CellType::new("Burning"), CellType::new("BurnedOut")];
    let steps_per_day = knobs::steps_per_day_from(&sc);

    if mode == "map" {
        knobs.warn_if_wind_or_floor_ignored("map mode");
        modes::map::run_map(
            &sc,
            &truth,
            &cfg,
            &out,
            &genes,
            knobs.wind_rot_deg,
            steps_per_day,
            knobs.seed,
            &burnt,
        );
        return;
    }
    if mode == "replay" {
        modes::map::run_replay(&sc, &cfg, &out, knobs.wind_rot_deg, steps_per_day, &burnt);
        return;
    }
    if mode == "nulls" {
        let mut terrain = ladder::Terrain::from_config(&mut cfg);
        terrain.layers = ladder::Layers::load(&dir, terrain.w, terrain.h);
        let weather = hourly::Weather::load(&dir);
        knobs::same_t0(&sc, "weather.json", weather.as_ref().and_then(|wx| wx.t0_utc()));
        terrain.weather = weather.map(|wx| wx.read_later_by(weather_shift_h));
        // E63: the rings on a forecast area, when asked for more than one
        // observation ahead (as `assim` mode's `SMC_LEAD`).
        let forecast_rings = (knobs.lead > 1).then(|| {
            let damping = knobs::env_f64("SMC_AREA_DAMPING", lead::DEFAULT_AREA_DAMPING);
            let tol = (growth_tolerance_m(&truth), sc.grid.cell_size_m);
            // E70: where the satellite saw active fire, if `feds.json` is there.
            let feds = feds::Feds::load(&dir);
            knobs::same_t0(&sc, "feds.json", feds.as_ref().and_then(|f| f.t0_utc()));
            let hot = feds.as_ref().map(|feds| lead::Hot {
                feds,
                lag_h: truth_lag_h,
                reach_m: knobs::env_f64("SMC_HOT_REACH_M", lead::DEFAULT_HOT_REACH_M),
            });
            lead::run_forecast_rings(&truth, &terrain, knobs.lead, tol, damping, hot)
        });
        let extras = nulls::NullsExtras {
            forecast_rings,
            wind_shift_days,
            weather_shift_h,
        };
        nulls::run_nulls(&sc, &truth, &dir, knobs.wind_rot_deg, &terrain, extras, &out);
        return;
    }

    let mut fit = None;
    if mode == "evolve" {
        knobs.warn_if_wind_or_floor_ignored("evolve mode's fit half (it fits on ERA5)");
        let (report, best) = modes::evolve::fit_first_days(
            &sc,
            &truth,
            &cfg,
            &genes,
            knobs.wind_rot_deg,
            steps_per_day,
            knobs.seed,
            &burnt,
        );
        eprintln!(
            "fit over {} days: best mean IoU {:.3}, genome {:?}",
            report.fit_days, report.best_fit_iou, best
        );
        genes = genes
            .iter()
            .map(|g| knobs::pinned(&g.key, &best[&g.key]))
            .collect();
        fit = Some(report);
    }

    // E61: the lagged rings a multi-day forecast is scored beside obey the
    // same barriers as the ladder's, so they need its view of the terrain.
    let lead_terrain = (knobs.lead > 1).then(|| ladder::Terrain::from_config(&mut cfg));
    modes::open::run(
        &sc,
        &truth,
        &cfg,
        &out,
        &mode,
        members,
        genes,
        steps_per_day,
        &burnt,
        &knobs,
        fit,
        &dir,
        lead_terrain.as_ref(),
        wind_shift_days,
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_known_mode_and_the_default_are_accepted() {
        for m in MODES {
            assert_eq!(parse_mode(Some(m)).unwrap(), m);
        }
        assert_eq!(parse_mode(None).unwrap(), "open");
    }

    #[test]
    fn unknown_mode_is_rejected_and_the_error_lists_the_valid_modes() {
        let err = parse_mode(Some("foo")).unwrap_err();
        assert!(err.contains("foo"), "{err}");
        for m in MODES {
            assert!(err.contains(m), "{err}");
        }
    }
}
