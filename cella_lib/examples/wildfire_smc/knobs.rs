//! `SMC_*` environment-variable parsing: the knobs that are read once at
//! the top of `main` and used across every mode (as opposed to a knob like
//! `SMC_FIT_DAYS` or `SMC_MAP_DAYS` that only means something to one mode
//! and so is read where that mode itself lives). See the top-level module
//! doc comment in `main.rs` for what every knob does.

use crate::Scenario;
use serde::Deserialize;
use cella_lib::{GeneSpec, ParamValue, StateCorrection};

/// Parse an env var as `f64`, or `default` if it is unset or unparsable.
pub(crate) fn env_f64(key: &str, default: f64) -> f64 {
    std::env::var(key)
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}

/// Parse an env var as `usize`, or `default` if it is unset or unparsable.
pub(crate) fn env_usize(key: &str, default: usize) -> usize {
    std::env::var(key)
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(default)
}

/// Parse an env var as `f64`, or `None` if it is unset or unparsable —
/// for the knobs whose absence means "leave this alone" rather than "use a
/// default value" (see e.g. [`crate::priors::configure_spread`]).
pub(crate) fn env_f64_opt(key: &str) -> Option<f64> {
    std::env::var(key).ok().and_then(|v| v.parse::<f64>().ok())
}

/// `SMC_WIND_SOURCE=era5|station` (Round 7 Task 6/E46): which wind feeds
/// the driver's per-window forcing. `Era5` (default, unset) is the
/// existing behaviour: every field that existed in the report before
/// this knob does not change value. The report is not byte-identical to
/// a pre-Round-7 one even so — `modes::open::run`'s `Report` struct
/// unconditionally gained three new fields this round (`wind_source`,
/// `station_fallback_windows`, and `contain_growth_floor`, a sibling
/// knob's field), regardless of whether any of the three knobs behind
/// them are set. `Station` replaces each window's ERA5 (speed, from-bearing)
/// with the station log's vector mean over that same window, falling
/// back to that window's own ERA5 entry (counted) where the station log
/// has no samples in range. See `crate::nulls::wind_schedule_for`.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub(crate) enum WindSource {
    Era5,
    Station,
}

impl WindSource {
    fn from_env() -> Self {
        Self::from_opt(std::env::var("SMC_WIND_SOURCE").ok().as_deref())
    }

    /// The env-free half of `from_env`, so the parsing rule (unset/"era5"/
    /// anything unrecognised -> `Era5`, only exactly "station" ->
    /// `Station`) is unit-testable without mutating the process's real
    /// environment (tests run in parallel in the same process — see
    /// `wind_source_tests` below).
    fn from_opt(v: Option<&str>) -> Self {
        match v {
            Some("station") => WindSource::Station,
            // Unset, "era5", or anything unrecognised: the pre-existing
            // behaviour, so a typo in the env var is a silent no-op rather
            // than a panic — consistent with every other `SMC_*` knob here.
            _ => WindSource::Era5,
        }
    }

    /// The string the report's `wind_source` field carries.
    pub(crate) fn as_str(self) -> &'static str {
        match self {
            WindSource::Era5 => "era5",
            WindSource::Station => "station",
        }
    }
}

#[cfg(test)]
mod wind_source_tests {
    use super::WindSource;

    /// TEST_PLAN.md v1.9 E46: "era5 (default) is unchanged behaviour" —
    /// unset must parse the same as before this knob existed.
    #[test]
    fn unset_defaults_to_era5() {
        assert_eq!(WindSource::from_opt(None), WindSource::Era5);
    }

    #[test]
    fn station_parses_to_station() {
        assert_eq!(WindSource::from_opt(Some("station")), WindSource::Station);
    }

    /// A typo or an explicit "era5" is a no-op, not a panic — same rule
    /// every other `SMC_*` knob in this file follows.
    #[test]
    fn unrecognised_value_falls_back_to_era5() {
        assert_eq!(WindSource::from_opt(Some("era5")), WindSource::Era5);
        assert_eq!(WindSource::from_opt(Some("bogus")), WindSource::Era5);
    }
}

/// Every `SMC_*` knob read once at the top of `main`, before any
/// mode-specific dispatch — the mode-specific knobs (`SMC_FIT_DAYS`,
/// `SMC_POP`, `SMC_MAP_DAYS`, `SMC_MAP_REPLAY`, ...) are read where the mode
/// that uses them lives instead, since several of them (`SMC_POP`,
/// `SMC_GENERATIONS`) have different defaults in different modes and
/// folding them in here would risk mixing those defaults up.
pub(crate) struct Knobs {
    pub(crate) wind_rot_deg: f64,
    pub(crate) assim_every: usize,
    /// `open`/`assim` only: stop after this many *scored* observation days
    /// instead of running the whole scenario. `usize::MAX` (unset) runs
    /// every day, same as before this knob existed.
    pub(crate) max_days: usize,
    /// `SMC_ASSIM_UNTIL=<n>` (E62): the last observation that is
    /// assimilated, counted like `SMC_MAX_DAYS` (1 = the first scored
    /// day). After it the ensemble runs on with the parameters and state it
    /// has. Unset: every observation is assimilated.
    pub(crate) assim_until: usize,
    /// `SMC_LEAD=<n>` (E61): also score every forecast at each of the next
    /// `n` observations, not only the next one. See `crate::lead`. Unset
    /// or 1: off.
    pub(crate) lead: usize,
    pub(crate) spot: bool,
    pub(crate) contain: bool,
    pub(crate) tau_off: bool,
    pub(crate) wind_rot_gene: Option<f64>,
    /// Round 7 Task 5 (E45): per-gene mutation-size override on
    /// `wind_rot_deg` only (`SMC_WIND_ROT_SIGMA`), no effect unless
    /// `wind_rot_gene` is also set. `None` (unset) leaves the gene's sigma
    /// at the engine's own default. See `priors::build_genes`.
    pub(crate) wind_rot_sigma: Option<f64>,
    pub(crate) spread: Option<String>,
    pub(crate) wind_law: Option<String>,
    pub(crate) c2: Option<f64>,
    pub(crate) arrival_jitter: Option<f64>,
    pub(crate) steps_scale: f64,
    pub(crate) seed: u64,
    pub(crate) beta: f64,
    /// `SMC_WEIGHT` (E91, E92): what the filter scores a member on.
    pub(crate) weight: Weight,
    pub(crate) sigma: f64,
    pub(crate) immigrants: f64,
    pub(crate) crossover: f64,
    pub(crate) immigrant_reset: bool,
    pub(crate) immigrant_reset_gate: Option<f64>,
    /// What `SMC_STATE_CORRECTION` (or its older alias `SMC_IMM_SOURCE`)
    /// asked for; `None` when neither is set. Read it through
    /// [`Knobs::forecast_mode`], which fills in the default for the mode.
    pub(crate) state_correction: Option<StateCorrection>,
    /// What `SMC_SEED_RIM` asked for (`recent` = true, `whole` = false);
    /// `None` when unset. Read it through [`Knobs::forecast_mode`].
    pub(crate) seed_recent_rim: Option<bool>,
    /// E48 (Round 7 Task 3): opt-in per-window diagnostics (consensus vs
    /// truth head/flank decomposition, learned-gene medians, ERA5/station
    /// wind vectors) added to `ObsScore.diag` — `None`/omitted from the
    /// JSON when this is unset, so every existing field is unaffected. See
    /// `crate::diag`.
    pub(crate) diag: bool,
    /// Round 7 Task 6 (E46): `SMC_WIND_SOURCE`. See [`WindSource`].
    pub(crate) wind_source: WindSource,
    /// Round 7 Task 7 (E49): `SMC_CONTAIN_GROWTH_FLOOR`, an opt-in override
    /// of the containment operator's growth floor
    /// (`WildfireDriver::contain_growth_floor` — see that field's doc
    /// comment for what it does). Unset parses to the operator's
    /// pre-existing value (`1e-4`, from
    /// `cella_lib::wildfire::driver::default_contain_growth_floor`), so the
    /// operator's own containment behaviour is reproduced exactly. The *report*, though, is not byte-identical
    /// to a pre-Round-7 one even when this knob is left unset:
    /// `modes::open::run`'s `Report` struct unconditionally gained this
    /// field, plus `wind_source` and `station_fallback_windows` (two
    /// sibling knobs' fields), this round. Must be a finite number > 0:
    /// see [`contain_growth_floor_from`].
    pub(crate) contain_growth_floor: f64,
}

/// Parse `SMC_CONTAIN_GROWTH_FLOOR` (E49). Unset, or not a number at all,
/// gives the default `1e-4` -- the same "unparsable means unset" rule as
/// every `env_f64` knob here, so the unset path is unchanged. A number
/// that is not finite and > 0 stops the run with a message instead:
/// the floor exists to keep `ln(growth)` finite, so a floor of 0 (or a
/// negative one, on a member whose growth is exactly 0) would make the
/// containment logit `a + b * ln(0)` = +infinity (`contain_b` is always
/// negative) and silently contain every stalled member, the opposite of
/// "no clamp". NaN and infinity are rejected for the same reason: NaN
/// makes `growth.max(floor)` ignore the floor, infinity makes `ln` infinite.
pub(crate) fn contain_growth_floor_from(v: Option<&str>) -> f64 {
    let default = cella_lib::wildfire::driver::default_contain_growth_floor();
    match v.and_then(|s| s.parse::<f64>().ok()) {
        None => default,
        Some(f) if f.is_finite() && f > 0.0 => f,
        Some(f) => panic!(
            "SMC_CONTAIN_GROWTH_FLOOR={f} is invalid: the containment growth floor must be \
             a finite number > 0, because it is what keeps ln(growth) finite for a member \
             that did not grow (0 or less would make every stalled member certainly contained)"
        ),
    }
}

#[cfg(test)]
mod contain_growth_floor_tests {
    use super::contain_growth_floor_from;

    /// Unset (and, like every `env_f64` knob, unparsable) keeps the
    /// operator's original floor, so existing runs are unchanged.
    #[test]
    fn unset_or_unparsable_gives_the_default() {
        assert_eq!(contain_growth_floor_from(None), 1e-4);
        assert_eq!(contain_growth_floor_from(Some("bogus")), 1e-4);
    }

    #[test]
    fn a_positive_floor_is_used_as_given() {
        assert_eq!(contain_growth_floor_from(Some("1e-05")), 1e-5);
        assert_eq!(contain_growth_floor_from(Some("0.001")), 1e-3);
    }

    #[test]
    #[should_panic(expected = "SMC_CONTAIN_GROWTH_FLOOR=0 is invalid")]
    fn a_zero_floor_is_rejected() {
        contain_growth_floor_from(Some("0"));
    }

    #[test]
    #[should_panic(expected = "SMC_CONTAIN_GROWTH_FLOOR=-0.001 is invalid")]
    fn a_negative_floor_is_rejected() {
        contain_growth_floor_from(Some("-0.001"));
    }

    #[test]
    #[should_panic(expected = "must be a finite number > 0")]
    fn a_non_finite_floor_is_rejected() {
        contain_growth_floor_from(Some("inf"));
    }

    #[test]
    #[should_panic(expected = "must be a finite number > 0")]
    fn a_nan_floor_is_rejected() {
        contain_growth_floor_from(Some("NaN"));
    }
}

/// How an assimilating ensemble starts each forecast window: what happens
/// to a resampled member's grid, and which part of the observed rim is
/// left burning. Resolved by [`Knobs::forecast_mode`].
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct ForecastMode {
    pub(crate) state_correction: StateCorrection,
    pub(crate) seed_recent_rim: bool,
}

impl ForecastMode {
    /// The value of `SMC_STATE_CORRECTION` that selects this mode; echoed
    /// into the report so a file says which mode produced it.
    pub(crate) fn state_correction_name(&self) -> &'static str {
        match self.state_correction {
            StateCorrection::None => "none",
            StateCorrection::Immigrants => "immigrants",
            StateCorrection::All => "all",
            StateCorrection::Fresh => "fresh",
        }
    }

    /// The value of `SMC_SEED_RIM` that selects this mode.
    pub(crate) fn seed_rim_name(&self) -> &'static str {
        if self.seed_recent_rim {
            "recent"
        } else {
            "whole"
        }
    }
}

/// Parse `SMC_STATE_CORRECTION`, falling back to the older
/// `SMC_IMM_SOURCE=observed` alias (E40's original runner sets it) when it
/// is unset. `None` means neither knob chose, so the mode's default
/// applies. An unrecognised value stops the run: since E59 the default is
/// not "no correction", so a typo must not silently pick a forecast mode.
pub(crate) fn state_correction_from(v: Option<&str>, imm_source: Option<&str>) -> Option<StateCorrection> {
    match v {
        Some("none") => Some(StateCorrection::None),
        Some("immigrants") => Some(StateCorrection::Immigrants),
        Some("all") => Some(StateCorrection::All),
        Some("fresh") => Some(StateCorrection::Fresh),
        Some(other) => panic!("SMC_STATE_CORRECTION must be `none`, `immigrants`, `all` or `fresh`, not {other:?}"),
        None if imm_source == Some("observed") => Some(StateCorrection::Immigrants),
        None => None,
    }
}

/// Parse `SMC_SEED_RIM`: `recent` = true, `whole` = false, unset = `None`.
pub(crate) fn seed_rim_from(v: Option<&str>) -> Option<bool> {
    match v {
        Some("recent") => Some(true),
        Some("whole") => Some(false),
        Some(other) => panic!("SMC_SEED_RIM must be `recent` or `whole`, not {other:?}"),
        None => None,
    }
}

/// The one place the default forecast mode is decided.
///
/// - Nothing set, assimilating: rebuild every resampled member from the
///   starting grid and light only the part of the rim that moved
///   (`fresh` + `recent`). This is E59's `fresh_recent` arm, the default
///   since TEST_PLAN v2.13.
/// - Nothing set, not assimilating (`open`, `evolve`): no correction; such
///   a run never sees an observation, so there is nothing to rebuild from.
/// - `SMC_STATE_CORRECTION` set: exactly that, and the whole rim unless
///   `SMC_SEED_RIM=recent` is also set. So every run that named its state
///   correction before the default changed still gets what it got then,
///   and `SMC_STATE_CORRECTION=none` is the pre-v2.13 default.
/// - Only `SMC_SEED_RIM` set, assimilating: `fresh` with that rim.
///
/// The default is a baseline, not a commitment: the library's own defaults
/// (`StateCorrection::None`, `WildfireDriver::seed_recent_rim = false`)
/// are unchanged, and changing the baseline again means changing this
/// function and nothing else.
pub(crate) fn resolve_forecast_mode(
    state_correction: Option<StateCorrection>,
    seed_recent_rim: Option<bool>,
    assimilating: bool,
) -> ForecastMode {
    match state_correction {
        Some(state_correction) => ForecastMode {
            state_correction,
            seed_recent_rim: seed_recent_rim.unwrap_or(false),
        },
        None if assimilating => ForecastMode {
            state_correction: StateCorrection::Fresh,
            seed_recent_rim: seed_recent_rim.unwrap_or(true),
        },
        None => ForecastMode {
            state_correction: StateCorrection::None,
            seed_recent_rim: seed_recent_rim.unwrap_or(false),
        },
    }
}

#[cfg(test)]
mod forecast_mode_tests {
    use super::{resolve_forecast_mode, seed_rim_from, state_correction_from, ForecastMode};
    use cella_lib::StateCorrection;

    fn mode(state_correction: StateCorrection, seed_recent_rim: bool) -> ForecastMode {
        ForecastMode {
            state_correction,
            seed_recent_rim,
        }
    }

    /// TEST_PLAN v2.13: an assimilating run with neither knob set is E59's
    /// `fresh_recent` arm.
    #[test]
    fn an_assimilating_run_defaults_to_a_rebuild_with_the_moving_rim_lit() {
        assert_eq!(resolve_forecast_mode(None, None, true), mode(StateCorrection::Fresh, true));
    }

    /// A free run never sees an observation; its growth must keep being
    /// scored from its own previous mask.
    #[test]
    fn a_free_run_defaults_to_no_correction() {
        assert_eq!(resolve_forecast_mode(None, None, false), mode(StateCorrection::None, false));
    }

    /// Every runner that named its state correction before the default
    /// changed (E40, E40b, E53, E58, E59) left `SMC_SEED_RIM` unset and got
    /// the whole rim. It still does.
    #[test]
    fn a_named_state_correction_keeps_the_whole_rim_unless_told_otherwise() {
        for sc in [
            StateCorrection::None,
            StateCorrection::Immigrants,
            StateCorrection::All,
            StateCorrection::Fresh,
        ] {
            assert_eq!(resolve_forecast_mode(Some(sc), None, true), mode(sc, false));
            assert_eq!(resolve_forecast_mode(Some(sc), Some(true), true), mode(sc, true));
        }
    }

    #[test]
    fn the_rim_knob_alone_keeps_the_rebuild() {
        assert_eq!(resolve_forecast_mode(None, Some(false), true), mode(StateCorrection::Fresh, false));
    }

    #[test]
    fn state_correction_values_parse_and_the_old_alias_still_works() {
        assert_eq!(state_correction_from(None, None), None);
        assert_eq!(state_correction_from(Some("none"), None), Some(StateCorrection::None));
        assert_eq!(state_correction_from(Some("immigrants"), None), Some(StateCorrection::Immigrants));
        assert_eq!(state_correction_from(Some("all"), None), Some(StateCorrection::All));
        assert_eq!(state_correction_from(Some("fresh"), None), Some(StateCorrection::Fresh));
        assert_eq!(state_correction_from(None, Some("observed")), Some(StateCorrection::Immigrants));
        // The newer knob wins when both are set.
        assert_eq!(state_correction_from(Some("all"), Some("observed")), Some(StateCorrection::All));
    }

    #[test]
    #[should_panic(expected = "SMC_STATE_CORRECTION must be")]
    fn a_mistyped_state_correction_stops_the_run() {
        state_correction_from(Some("frsh"), None);
    }

    #[test]
    fn rim_values_parse() {
        assert_eq!(seed_rim_from(None), None);
        assert_eq!(seed_rim_from(Some("recent")), Some(true));
        assert_eq!(seed_rim_from(Some("whole")), Some(false));
    }

    #[test]
    fn a_mode_names_the_knob_values_that_select_it() {
        let m = mode(StateCorrection::Fresh, true);
        assert_eq!((m.state_correction_name(), m.seed_rim_name()), ("fresh", "recent"));
        let m = mode(StateCorrection::None, false);
        assert_eq!((m.state_correction_name(), m.seed_rim_name()), ("none", "whole"));
    }
}

impl Knobs {
    pub(crate) fn from_env() -> Self {
        Knobs {
            wind_rot_deg: env_f64("SMC_WIND_ROT_DEG", 0.0),
            assim_every: env_f64("SMC_ASSIM_EVERY", 1.0).max(1.0) as usize,
            max_days: env_usize("SMC_MAX_DAYS", usize::MAX),
            assim_until: env_usize("SMC_ASSIM_UNTIL", usize::MAX),
            lead: env_usize("SMC_LEAD", 1).max(1),
            spot: env_f64("SMC_SPOT", 0.0) > 0.0,
            contain: env_f64("SMC_CONTAIN", 0.0) > 0.0,
            tau_off: env_f64("SMC_TAU_OFF", 0.0) > 0.0,
            wind_rot_gene: env_f64_opt("SMC_WIND_ROT_GENE"),
            wind_rot_sigma: env_f64_opt("SMC_WIND_ROT_SIGMA"),
            spread: std::env::var("SMC_SPREAD").ok(),
            wind_law: std::env::var("SMC_WIND_LAW").ok(),
            c2: env_f64_opt("SMC_C2"),
            arrival_jitter: env_f64_opt("SMC_ARRIVAL_JITTER"),
            steps_scale: env_f64("SMC_STEPS_SCALE", 1.0),
            seed: env_f64("SMC_SEED", 0.0) as u64,
            beta: env_f64("SMC_BETA", 3.0),
            weight: weight_from(std::env::var("SMC_WEIGHT").ok().as_deref()),
            sigma: env_f64("SMC_SIGMA", 0.2),
            immigrants: env_f64("SMC_IMMIGRANTS", 0.0),
            crossover: env_f64("SMC_CROSSOVER", 0.0),
            immigrant_reset: env_f64("SMC_IMM_RESET", 0.0) > 0.0,
            immigrant_reset_gate: std::env::var("SMC_IMM_RESET_GATE")
                .ok()
                .and_then(|v| v.parse::<f64>().ok()),
            state_correction: state_correction_from(
                std::env::var("SMC_STATE_CORRECTION").ok().as_deref(),
                std::env::var("SMC_IMM_SOURCE").ok().as_deref(),
            ),
            seed_recent_rim: seed_rim_from(std::env::var("SMC_SEED_RIM").ok().as_deref()),
            diag: env_f64("SMC_DIAG", 0.0) > 0.0,
            wind_source: WindSource::from_env(),
            contain_growth_floor: contain_growth_floor_from(
                std::env::var("SMC_CONTAIN_GROWTH_FLOOR").ok().as_deref(),
            ),
        }
    }

    /// The forecast mode this run uses: what the knobs asked for, or the
    /// default for the mode. See [`resolve_forecast_mode`].
    pub(crate) fn forecast_mode(&self, assimilating: bool) -> ForecastMode {
        resolve_forecast_mode(self.state_correction, self.seed_recent_rim, assimilating)
    }

    /// Warn, once, when `SMC_WIND_SOURCE=station` or a non-default
    /// `SMC_CONTAIN_GROWTH_FLOOR` is set but `context` (`"map mode"` or
    /// `"evolve mode's fit half"`) never reads either knob: `map` mode
    /// builds its own `WildfireDriver` straight off the scenario's ERA5
    /// schedule (`modes::map::run_map`), and `evolve`'s fit half
    /// (`modes::evolve::fit_first_days`) does the same for its own
    /// GA-driven driver -- both knobs only ever reach the ensemble in
    /// `modes::open::run` (`open`/`assim`, and `evolve`'s own forecast
    /// half once the fit is pinned). Warning only, no behaviour change:
    /// silently ignoring an unused knob is the pre-existing behaviour.
    pub(crate) fn warn_if_wind_or_floor_ignored(&self, context: &str) {
        if self.wind_source == WindSource::Station {
            eprintln!(
                "warning: SMC_WIND_SOURCE=station has no effect in {context} -- it always \
                 uses the scenario's own ERA5 wind"
            );
        }
        if self.contain_growth_floor != cella_lib::wildfire::driver::default_contain_growth_floor()
        {
            eprintln!(
                "warning: SMC_CONTAIN_GROWTH_FLOOR is set to a non-default value but has no \
                 effect in {context} -- its driver always uses the operator's default floor"
            );
        }
    }
}

/// A gene pinned to one value, so an `open` ensemble runs one genome with
/// many seeds.
pub(crate) fn pinned(key: &str, value: &ParamValue) -> GeneSpec {
    let v = match value {
        ParamValue::Float(x) => *x,
        ParamValue::Int(i) => *i as f64,
        other => panic!("cannot pin a {other:?} gene"),
    };
    GeneSpec::range(key, v, v)
}

/// `SMC_STEPS_SCALE` (E30b): multiply the scenario's own `steps_per_hour`
/// in place, before anything else in `main` reads it. Every later use of
/// `sc.steps_per_hour` — the run loop's window step-counts, `observation_steps`,
/// and (via [`steps_per_day_from`], computed from this same field right
/// after) the wildfire driver's `steps_per_day` — is one field read, so
/// scaling it here once keeps the forcing schedule and the driver's
/// containment period in sync automatically: a 4x clock still spans one
/// day of weather in one observation window, just in four times the
/// steps. `scale <= 0` is a caller error (nothing here defends against a
/// zero or negative clock); the default of 1.0 is a no-op.
pub(crate) fn apply_steps_scale(sc: &mut Scenario, scale: f64) {
    sc.steps_per_hour *= scale;
}

/// `SMC_WIND_SHIFT_DAYS`: give each of the scenario's wind entries the
/// speed and direction of the entry `days` later (the last ones keep the
/// final entry's). The entries' own hours do not move. For a truth whose
/// day labels run early (validation E67): the wind paired with a window is
/// then the wind of `days` days on. `0` changes nothing.
pub(crate) fn apply_wind_shift_days(sc: &mut Scenario, days: usize) {
    let later = sc.wind.clone();
    for (i, entry) in sc.wind.iter_mut().enumerate() {
        let from = later[(i + days).min(later.len() - 1)];
        entry.speed_ms = from.speed_ms;
        entry.from_deg = from.from_deg;
    }
}

/// What the filter scores a member on (`SMC_WEIGHT`).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Weight {
    /// IoU of the member's whole burned map with the observed one (the
    /// library's own score; the default until validation E107).
    Overlap,
    /// E91: IoU of what the member burned since the last observation with
    /// what was observed to burn since then.
    Growth,
    /// E92: how close the *number* of cells the member burned since the last
    /// observation is to the number observed, wherever they are. The default
    /// (operator's decision after validation E94 to E106).
    Amount,
}

impl Weight {
    pub(crate) fn name(self) -> &'static str {
        match self {
            Weight::Overlap => "overlap",
            Weight::Growth => "growth",
            Weight::Amount => "amount",
        }
    }
}

/// `SMC_WEIGHT=overlap|growth|amount` (unset = `amount`). Anything else is
/// a typo and stops the run.
pub(crate) fn weight_from(value: Option<&str>) -> Weight {
    match value {
        Some("overlap") => Weight::Overlap,
        Some("growth") => Weight::Growth,
        None | Some("amount") => Weight::Amount,
        Some(other) => panic!("SMC_WEIGHT must be overlap, growth or amount, not {other:?}"),
    }
}

/// `scenario.json`'s `clock` block, format 3 only: the scenario's times
/// have been moved from the pack's date stamps onto the satellite's clock
/// (`validation/scripts/restamp_pack.py`, validation E77), and its daily
/// wind already belongs to its windows.
#[derive(Deserialize)]
pub(crate) struct Clock {
    /// Hours `t0` was moved on from the pack's stamp.
    pub(crate) shift_h: f64,
}

/// How many hours the truth's labels run behind the satellite's passes:
/// `SMC_TRUTH_LAG_H` if set (`lag_env`), else 34 for a format 2 scenario
/// (E67) and 0 for a format 3 one, whose times are already real.
///
/// An error, not a number, when the pieces disagree: an unknown format; a
/// `clock` block on format 2 or none on format 3; or any shift (`shifts` =
/// `SMC_WIND_SHIFT_DAYS`, `SMC_WEATHER_SHIFT_H`; or a non-zero lag) asked
/// of a format 3 scenario, which would move its weather a second time.
pub(crate) fn truth_lag_h(
    format_version: u32,
    clock: Option<&Clock>,
    shifts: (usize, f64),
    lag_env: Option<f64>,
) -> Result<f64, String> {
    match (format_version, clock) {
        (2, None) => Ok(lag_env.unwrap_or(crate::lead::DEFAULT_TRUTH_LAG_H)),
        (3, Some(clock)) => {
            let lag = lag_env.unwrap_or(0.0);
            if shifts.0 != 0 || shifts.1 != 0.0 || lag != 0.0 {
                return Err(format!(
                    "the scenario is on the real clock (format 3, t0 moved {} h on), so SMC_WIND_SHIFT_DAYS, \
                     SMC_WEATHER_SHIFT_H and SMC_TRUTH_LAG_H must be unset or zero; to re-run an experiment on the \
                     pack's old stamps use the files kept under validation/data/clock_v2 (CELLA_PACK_CLOCK=v2)",
                    clock.shift_h
                ));
            }
            Ok(lag)
        }
        (2, Some(_)) => Err("scenario.json is format 2 and has a clock block".into()),
        (3, None) => Err("scenario.json is format 3 and has no clock block".into()),
        (other, _) => Err(format!("unknown scenario format {other}")),
    }
}

/// Panic if `file`, which lies beside the scenario and counts its hours
/// from a `t0` of its own, states a different one (`theirs`). A file that
/// states none is taken on trust, as before E77. This is what catches a
/// re-stamped scenario left beside weather that was not re-stamped.
pub(crate) fn same_t0(sc: &Scenario, file: &str, theirs: Option<&str>) {
    if let (Some(ours), Some(theirs)) = (sc.t0_utc.as_deref(), theirs) {
        assert_eq!(ours, theirs, "{file} counts its hours from a different t0 than scenario.json ({})", sc.id);
    }
}

/// Steps per simulated day from the scenario's (possibly scaled)
/// `steps_per_hour`, rounded to the nearest whole step and floored at 1 so
/// a driver never gets a zero-length period.
pub(crate) fn steps_per_day_from(sc: &Scenario) -> u64 {
    (24.0 * sc.steps_per_hour).round().max(1.0) as u64
}

/// E30b: `SMC_STEPS_SCALE` must scale the scenario's clock (and, through
/// it, the wildfire driver's `steps_per_day`) together. See
/// `apply_steps_scale` and `steps_per_day_from`. The matching
/// `SMC_WIND_ROT_GENE` tests live in `priors.rs` beside `build_genes`,
/// which is the function that knob actually changes.
#[cfg(test)]
mod e30b_steps_scale_tests {
    use super::*;
    use crate::modes::evolve::observation_steps;
    use crate::{GridMeta, Truth};
    use cella_lib::MemberDriver;
    use cella_lib::wildfire::driver::WildfireDriver;

    fn tiny_scenario(steps_per_hour: f64) -> Scenario {
        Scenario {
            format_version: 2,
            id: "test".into(),
            grid: GridMeta {
                width: 4,
                height: 4,
                cell_size_m: 30.0,
            },
            wind: vec![],
            steps_per_hour,
            t0_utc: None,
            clock: None,
        }
    }

    #[test]
    fn the_weight_knob_takes_three_words() {
        assert_eq!(weight_from(None), Weight::Amount);
        assert_eq!(weight_from(Some("overlap")), Weight::Overlap);
        assert_eq!(weight_from(Some("growth")), Weight::Growth);
        assert_eq!(weight_from(Some("amount")), Weight::Amount);
        assert_eq!(Weight::Amount.name(), "amount");
        assert!(std::panic::catch_unwind(|| weight_from(Some("grwoth"))).is_err());
    }

    /// E77: format 2 keeps E67's 34 h unless told otherwise; format 3 is
    /// on the real clock, so its lag is zero and any shift is refused.
    #[test]
    fn a_restamped_scenario_takes_no_shift() {
        let clock = Clock { shift_h: 34.0 };
        assert_eq!(truth_lag_h(2, None, (0, 0.0), None), Ok(34.0));
        assert_eq!(truth_lag_h(2, None, (1, 34.0), Some(10.0)), Ok(10.0));
        assert_eq!(truth_lag_h(3, Some(&clock), (0, 0.0), None), Ok(0.0));
        assert_eq!(truth_lag_h(3, Some(&clock), (0, 0.0), Some(0.0)), Ok(0.0));
        assert!(truth_lag_h(3, Some(&clock), (1, 0.0), None).is_err());
        assert!(truth_lag_h(3, Some(&clock), (0, 34.0), None).is_err());
        assert!(truth_lag_h(3, Some(&clock), (0, 0.0), Some(34.0)).is_err());
        assert!(truth_lag_h(3, None, (0, 0.0), None).is_err());
        assert!(truth_lag_h(2, Some(&clock), (0, 0.0), None).is_err());
        assert!(truth_lag_h(1, None, (0, 0.0), None).is_err());
    }

    /// E77: a file beside the scenario that states another t0 is refused;
    /// one that states none, or a scenario that states none, passes.
    #[test]
    fn a_file_on_another_clock_is_refused() {
        let mut sc = tiny_scenario(1.0);
        same_t0(&sc, "weather.json", Some("2018-07-13T00:00:00Z"));
        sc.t0_utc = Some("2018-07-14T10:00:00Z".into());
        same_t0(&sc, "weather.json", None);
        same_t0(&sc, "weather.json", Some("2018-07-14T10:00:00Z"));
        let stale = std::panic::catch_unwind(|| {
            let mut sc = tiny_scenario(1.0);
            sc.t0_utc = Some("2018-07-14T10:00:00Z".into());
            same_t0(&sc, "weather.json", Some("2018-07-13T00:00:00Z"));
        });
        assert!(stale.is_err());
    }

    /// E30's own clock: 50 ticks/day, i.e. steps_per_hour = 50 / 24.
    const E30_STEPS_PER_HOUR: f64 = 50.0 / 24.0;

    /// One day's shift: every entry takes the next one's wind and keeps
    /// its own hour; the last has nothing later and keeps its own.
    #[test]
    fn a_wind_shift_reads_the_entries_of_later_days() {
        let mut sc = tiny_scenario(1.0);
        sc.wind = (0..4)
            .map(|d| crate::WindEntry {
                hours: 24.0 * f64::from(d),
                speed_ms: f64::from(d) + 1.0,
                from_deg: 90.0 * f64::from(d),
            })
            .collect();
        apply_wind_shift_days(&mut sc, 0);
        assert_eq!(sc.wind.iter().map(|w| w.speed_ms).collect::<Vec<_>>(), [1.0, 2.0, 3.0, 4.0]);
        apply_wind_shift_days(&mut sc, 1);
        assert_eq!(sc.wind.iter().map(|w| w.speed_ms).collect::<Vec<_>>(), [2.0, 3.0, 4.0, 4.0]);
        assert_eq!(sc.wind.iter().map(|w| w.from_deg).collect::<Vec<_>>(), [90.0, 180.0, 270.0, 270.0]);
        assert_eq!(sc.wind.iter().map(|w| w.hours).collect::<Vec<_>>(), [0.0, 24.0, 48.0, 72.0]);
    }

    #[test]
    fn steps_scale_of_one_is_a_no_op() {
        let mut sc = tiny_scenario(E30_STEPS_PER_HOUR);
        apply_steps_scale(&mut sc, 1.0);
        assert_eq!(steps_per_day_from(&sc), 50);
    }

    /// The brief's own acceptance check: SMC_STEPS_SCALE=4 turns E30's 50
    /// ticks/day into 200, and a 24 h observation window -- computed the
    /// same way `observation_steps` computes a window's step count, from
    /// `sc.steps_per_hour` directly -- is 200 steps at that same scale, so
    /// one window still spans exactly one day of forcing.
    #[test]
    fn smc_steps_scale_of_4_quadruples_the_clock_and_keeps_windows_in_sync() {
        let mut sc = tiny_scenario(E30_STEPS_PER_HOUR);
        apply_steps_scale(&mut sc, 4.0);
        let steps_per_day = steps_per_day_from(&sc);
        assert_eq!(steps_per_day, 200, "4x E30's clock: 50 -> 200 ticks/day");

        let truth = Truth {
            format_version: 2,
            observed_at: vec![0.0, 24.0],
            arrival_hours: vec![],
            spatial_accuracy_m: 375.0,
        };
        let windows = observation_steps(&sc, &truth);
        assert_eq!(
            windows,
            vec![(200, 24.0)],
            "a 24h window is 200 steps at SMC_STEPS_SCALE=4"
        );

        let driver = WildfireDriver {
            steps_per_day,
            weather: vec![],
            ..Default::default()
        };
        assert_eq!(
            driver.period_steps(),
            Some(200),
            "the driver's containment period matches the scaled clock"
        );
    }
}
