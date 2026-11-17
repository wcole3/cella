//! Rothermel's surface-fire spread model: how fast a fire front moves through a bed of fuel.
//!
//! A *surface fire* burns what lies on and near the ground (grass, leaf and needle litter, shrubs, fallen
//! branches), not the tree crowns. Rothermel (1972) reduced its forward speed to an energy balance: the heat
//! the flaming zone sends ahead, divided by the heat the unburnt fuel must soak up before it ignites.
//!
//! ```text
//!        heat reaching the fuel ahead       I_R · ξ · (1 + φ_w + φ_s)
//! R  =  ------------------------------  =  ---------------------------
//!        heat needed to ignite it                    heat sink
//! ```
//!
//! * `I_R`, the **reaction intensity**: heat released per unit ground area per minute. It grows with the
//!   amount of fuel and its heat content, depends on how finely divided the fuel is (the surface-area-to-
//!   volume ratio, SAV: grass blades are fine, logs are coarse) and how tightly it is packed, and is damped
//!   by water in the fuel and by its mineral content.
//! * `ξ`, the **propagating flux ratio**: the share of that heat that actually reaches the fuel ahead.
//! * The **heat sink**: the weight of fuel per unit volume, times the share of it that must be heated, times
//!   the heat needed to dry and ignite one pound (it rises with moisture).
//! * `φ_w` and `φ_s`, the **wind and slope factors**: how much wind and an uphill slope tilt the flame
//!   towards the unburnt fuel. With both at zero the formula gives `R0`, the no-wind, no-slope rate.
//!
//! # Fuel models
//!
//! Real vegetation is far too varied to measure everywhere, so fire behaviour work uses *fuel models*:
//! stylised fuel beds, each a short list of numbers. A model gives the fuel load (dry weight per unit area)
//! in five classes, the bed depth, the SAV of the fine classes, the heat content, and the *dead moisture of
//! extinction* (the dead-fuel moisture at which the fire goes out). The dead classes are named for how fast
//! they dry: 1-hour (thinner than a quarter inch), 10-hour (to one inch) and 100-hour (to three inches). The
//! live classes are herbaceous (grasses and forbs) and woody (shrub leaves and twigs).
//!
//! This module carries the 13 original models (Albini 1976, Anderson 1982; codes 1–13) and the 40 of Scott &
//! Burgan (2005; codes 101–204), which are the codes in LANDFIRE's FBFM40 layer: grass (GR), grass-shrub
//! (GS), shrub (SH), timber-understory (TU), timber litter (TL) and slash-blowdown (SB). The non-burnable
//! codes 91–99 (urban, snow, agriculture, water, bare ground) have no entry: [`fuel_model`] returns `None`.
//!
//! Many of the 40 are *dynamic*: their herbaceous load moves from the live class to a dead class as the
//! plants cure. Below 30 % live herbaceous moisture everything has cured, above 120 % nothing has, and in
//! between the cured share falls in a straight line (Scott & Burgan 2005).
//!
//! # Moisture
//!
//! Fuel moisture is water weight over dry weight, here always as a fraction (0.06 is 6 %). Live fuel is
//! often above 1.0. Damp fuel burns less intensely and takes more heat to ignite; at or above the moisture of
//! extinction a class contributes nothing, and when nothing contributes the rate is exactly 0. The live
//! classes have their own extinction moisture, worked out from how much fine dead fuel there is to drive the
//! water off them (Albini 1976, p. 89). [`Moisture`] has Scott & Burgan's standard scenarios as constants.
//!
//! # Wind, slope and the fire ellipse
//!
//! Wind and slope are combined as vectors (Andrews 2018): each one alone would add `R0·φ` in its own
//! direction (downwind, uphill); the two are added head to tail, and the fire's fastest direction and speed
//! are the direction and length of the sum, on top of `R0`. From a point a fire grows roughly as an ellipse
//! with the ignition at one focus: fastest at the head, slowest at the back, in between on the flanks. The
//! ellipse's length-to-width ratio comes from the *effective wind speed*, the wind that on flat ground would
//! give the same head rate as the actual wind and slope together. [`Spread::rate_toward`] is the rate from
//! the ignition point in any direction.
//!
//! The wind in the formula is the wind at *midflame* height, well below the 20 ft (or 10 m) height of
//! weather data. [`wind_adjustment_factor`] is the ratio of the two: a logarithmic wind profile over the
//! fuel bed in the open, a much smaller factor under a forest canopy (Albini & Baughman 1979).
//!
//! # Units
//!
//! The public functions take and return SI: wind in m/s, rates in metres per minute, moisture and canopy
//! cover as fractions, slope as the tangent (rise over run). The two exceptions follow the published tables
//! and equations: fuel bed depth and canopy height in feet, and the effective wind speed in miles per hour.
//! Inside, everything is in the units of the original equations (feet, minutes, pounds, BTU) and is converted
//! at the boundary. Fuel loads in [`FuelModel`] are lb/ft², SAV is ft²/ft³ (written 1/ft), heat content BTU/lb.
//! Directions are 2-D vectors in whatever grid frame the caller uses; nothing here knows where north is.
//!
//! # Where the equations come from
//!
//! * Rothermel, R. C. 1972. *A mathematical model for predicting fire spread in wildland fuels.* USDA Forest
//!   Service Research Paper INT-115. The spread equation, reaction intensity (eq. 27), net fuel load
//!   (eq. 24), optimum packing ratio (eq. 37), moisture and mineral damping, propagating flux ratio, heat
//!   sink, wind and slope factors, and the wind-speed limit.
//! * Albini, F. A. 1976. *Estimating wildfire behavior and effects.* USDA Forest Service General Technical
//!   Report INT-30. The form used in computer programs: revised constants (p. 88), weighting of the size
//!   classes by surface area, live moisture of extinction (p. 89), particle density (p. 91), and the 13
//!   original fuel models.
//! * Scott, J. H.; Burgan, R. E. 2005. *Standard fire behavior fuel models.* USDA Forest Service General
//!   Technical Report RMRS-GTR-153. The 40 fuel models, the dynamic load transfer and the moisture scenarios.
//! * Andrews, P. L. 2018. *The Rothermel surface fire spread model and associated developments: a
//!   comprehensive explanation.* USDA Forest Service General Technical Report RMRS-GTR-371. The whole model
//!   in one place, including the vector combination of wind and slope, the effective wind speed, the fire
//!   ellipse and the wind adjustment factor.
//! * Also: Anderson, H. E. 1982, General Technical Report INT-122 (the 13 fuel models described);
//!   Anderson, H. E. 1983, Research Paper INT-305 (fire shape); Albini, F. A.; Baughman, R. G. 1979,
//!   Research Paper INT-221 (midflame wind); Andrews, P. L.; Cruz, M. G.; Rothermel, R. C. 2013,
//!   International Journal of Wildland Fire 22: 959–969 (the wind-speed limit).
//!
//! The arithmetic follows the US Forest Service's own implementation, BehavePlus (the `firelab/behave` C++
//! code, public domain), step for step, and the tests check this module against the expected values of
//! Behave's test suite. Two small deliberate differences: a rounding guard makes the rate exactly 0, not
//! 1e-16, for fuel exactly at its moisture of extinction; and a heading within half a degree of straight
//! uphill is not snapped to it. Three things in Behave are worth knowing:
//!
//! * The fire ellipse's length-to-width ratio is Anderson's (1983) double-exponential fit, capped at 8.
//! * Rothermel's wind-speed limit (effective wind no faster than `0.9·I_R` ft/min) is an option in Behave
//!   and off by default; Andrews et al. (2013) advise against imposing it. [`spread`] does not apply it;
//!   [`spread_wind_limited`] does.
//! * Behave caps the slope factor `φ_s` at `0.9·I_R`, comparing a pure number with a speed. It is kept here
//!   so the two programs agree; it only bites on steep slopes in fuel that is almost too damp to burn.
//!
//! Not here: crown fire, spotting, flame length and fireline intensity, and Behave's special-case fuels
//! (chaparral, palmetto-gallberry, western aspen).

/// Metres in one foot.
const M_PER_FT: f64 = 0.3048;
/// Feet per minute in one metre per second.
const FT_MIN_PER_M_S: f64 = 60.0 / M_PER_FT;
/// Feet per minute in one mile per hour.
const FT_MIN_PER_MPH: f64 = 88.0;
/// lb/ft² in one short ton per acre, the unit Scott & Burgan (2005) list fuel loads in.
const LB_FT2_PER_TON_ACRE: f64 = 2000.0 / 43560.0;
/// Oven-dry density of the fuel particles, lb/ft³ (Albini 1976, p. 91).
const PARTICLE_DENSITY: f64 = 32.0;
/// Total mineral content of the fuel, fraction of dry weight; it does not burn (Rothermel 1972, eq. 24).
const TOTAL_MINERAL: f64 = 0.0555;
/// Effective (silica-free) mineral content, fraction of dry weight; it slows the combustion chemistry.
const EFFECTIVE_MINERAL: f64 = 0.01;
/// SAV of the 10-hour dead class, 1/ft; the same in every standard fuel model.
const SAV_10H: f64 = 109.0;
/// SAV of the 100-hour dead class, 1/ft; the same in every standard fuel model.
const SAV_100H: f64 = 30.0;
/// Behave's "treat as zero" threshold, used wherever it guards a division.
const TINY: f64 = 1.0e-7;
/// A characteristic moisture within this relative distance below the moisture of extinction counts as
/// at it. The characteristic moisture is an area-weighted mean, and the mean of three equal numbers can
/// round to one unit in the last place below them; without the slack, fuel exactly at extinction creeps
/// at about 1e-16 m/min in 13 of the 53 fuel models. Behave's comparison has no such slack.
const EXTINCTION_SLACK: f64 = 1.0e-12;

/// Fuel moisture, as fractions of dry weight (0.06 = 6 %).
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Moisture {
    /// 1-hour dead fuel (thinner than 1/4 inch). Cured herbaceous fuel takes this value too.
    pub dead_1h: f64,
    /// 10-hour dead fuel (1/4 to 1 inch).
    pub dead_10h: f64,
    /// 100-hour dead fuel (1 to 3 inches).
    pub dead_100h: f64,
    /// Live herbaceous fuel (grasses, forbs). Also sets how much of a dynamic model's herb load has cured.
    pub live_herb: f64,
    /// Live woody fuel (shrub foliage and twigs).
    pub live_woody: f64,
}

impl Moisture {
    /// Scott & Burgan's very low dead, fully cured herb scenario: 3, 4, 5 % dead; 30, 60 % live.
    pub const D1L1: Moisture =
        Moisture { dead_1h: 0.03, dead_10h: 0.04, dead_100h: 0.05, live_herb: 0.30, live_woody: 0.60 };
    /// Scott & Burgan's low dead, two-thirds cured herb scenario: 6, 7, 8 % dead; 60, 90 % live.
    pub const D2L2: Moisture =
        Moisture { dead_1h: 0.06, dead_10h: 0.07, dead_100h: 0.08, live_herb: 0.60, live_woody: 0.90 };
    /// Scott & Burgan's moderate dead, one-third cured herb scenario: 9, 10, 11 % dead; 90, 120 % live.
    pub const D3L3: Moisture =
        Moisture { dead_1h: 0.09, dead_10h: 0.10, dead_100h: 0.11, live_herb: 0.90, live_woody: 1.20 };
    /// Scott & Burgan's high dead, fully green herb scenario: 12, 13, 14 % dead; 120, 150 % live.
    pub const D4L4: Moisture =
        Moisture { dead_1h: 0.12, dead_10h: 0.13, dead_100h: 0.14, live_herb: 1.20, live_woody: 1.50 };
}

/// One standard fuel model: a stylised fuel bed, in the units of the published tables.
#[derive(Clone, Debug, PartialEq)]
pub struct FuelModel {
    /// Fuel model number: 1–13 (Anderson) or 101–204 (Scott & Burgan), as in LANDFIRE's FBFM13 / FBFM40.
    pub code: u16,
    /// Short name: `"GR2"`, `"TL3"`, …; `"FM1"`–`"FM13"` for the original 13.
    pub name: &'static str,
    /// What the model stands for, in the words of its authors.
    pub description: &'static str,
    /// Load of 1-hour dead fuel, lb/ft².
    pub load_1h: f64,
    /// Load of 10-hour dead fuel, lb/ft².
    pub load_10h: f64,
    /// Load of 100-hour dead fuel, lb/ft².
    pub load_100h: f64,
    /// Load of live herbaceous fuel, lb/ft².
    pub load_live_herb: f64,
    /// Load of live woody fuel, lb/ft².
    pub load_live_woody: f64,
    /// Surface-area-to-volume ratio of the 1-hour dead fuel, 1/ft.
    pub sav_1h: f64,
    /// Surface-area-to-volume ratio of the live herbaceous fuel (and of it once cured), 1/ft.
    pub sav_live_herb: f64,
    /// Surface-area-to-volume ratio of the live woody fuel, 1/ft.
    pub sav_live_woody: f64,
    /// Depth of the fuel bed, feet.
    pub depth_ft: f64,
    /// Dead fuel moisture of extinction, fraction of dry weight.
    pub extinction_moisture: f64,
    /// Heat content of the fuel, live and dead, BTU/lb.
    pub heat_content: f64,
    /// Whether the herbaceous load moves from live to dead as it cures.
    pub dynamic: bool,
}

/// Table row for one of the original 13 models: loads in lb/ft², 8000 BTU/lb, never dynamic.
/// `bed` is `[depth ft, dead extinction moisture]`, `loads` is `[1-h, 10-h, 100-h, live herb, live woody]`,
/// `savs` is `[1-h, live herb, live woody]`.
const fn fm(
    code: u16, name: &'static str, description: &'static str, bed: [f64; 2], loads: [f64; 5], savs: [f64; 3],
) -> FuelModel {
    FuelModel {
        code,
        name,
        description,
        load_1h: loads[0],
        load_10h: loads[1],
        load_100h: loads[2],
        load_live_herb: loads[3],
        load_live_woody: loads[4],
        sav_1h: savs[0],
        sav_live_herb: savs[1],
        sav_live_woody: savs[2],
        depth_ft: bed[0],
        extinction_moisture: bed[1],
        heat_content: 8000.0,
        dynamic: false,
    }
}

/// Table row for one of Scott & Burgan's 40 models: as [`fm`], but loads in tons/acre as published and
/// `bed` is `[depth ft, dead extinction moisture, heat content BTU/lb]`.
const fn sb(
    code: u16, name: &'static str, description: &'static str, bed: [f64; 3], loads: [f64; 5], savs: [f64; 3],
    dynamic: bool,
) -> FuelModel {
    FuelModel {
        code,
        name,
        description,
        load_1h: loads[0] * LB_FT2_PER_TON_ACRE,
        load_10h: loads[1] * LB_FT2_PER_TON_ACRE,
        load_100h: loads[2] * LB_FT2_PER_TON_ACRE,
        load_live_herb: loads[3] * LB_FT2_PER_TON_ACRE,
        load_live_woody: loads[4] * LB_FT2_PER_TON_ACRE,
        sav_1h: savs[0],
        sav_live_herb: savs[1],
        sav_live_woody: savs[2],
        depth_ft: bed[0],
        extinction_moisture: bed[1],
        heat_content: bed[2],
        dynamic,
    }
}

/// The 53 burnable standard fuel models, sorted by code. Values are Behave's (`fuelModels.cpp`), which are
/// taken from Albini (1976) and Scott & Burgan (2005); they were cross-checked against ELMFIRE's
/// `fuel_models.csv` and Pyretechnics' table. Differences found: Behave gives model 7 a live woody SAV of
/// 1500 where the other two have 1550, and Behave is followed (about 0.5 % on the no-wind rate); Behave has
/// 160 for TL5's live woody SAV where the other two have 1600, which is used here (TL5 has no live woody
/// load, so it changes nothing). The SAV of any class with zero load is never used.
static FUEL_MODELS: [FuelModel; 53] = [
    // The original 13 (Albini 1976; Anderson 1982).
    fm(1, "FM1", "Short grass",
        [1.0, 0.12], [0.034, 0.0, 0.0, 0.0, 0.0], [3500.0, 1500.0, 1500.0]),
    fm(2, "FM2", "Timber grass and understory",
        [1.0, 0.15], [0.092, 0.046, 0.023, 0.023, 0.0], [3000.0, 1500.0, 1500.0]),
    fm(3, "FM3", "Tall grass",
        [2.5, 0.25], [0.138, 0.0, 0.0, 0.0, 0.0], [1500.0, 1500.0, 1500.0]),
    fm(4, "FM4", "Chaparral",
        [6.0, 0.20], [0.230, 0.184, 0.092, 0.0, 0.230], [2000.0, 1500.0, 1500.0]),
    fm(5, "FM5", "Brush",
        [2.0, 0.20], [0.046, 0.023, 0.0, 0.0, 0.092], [2000.0, 1500.0, 1500.0]),
    fm(6, "FM6", "Dormant brush, hardwood slash",
        [2.5, 0.25], [0.069, 0.115, 0.092, 0.0, 0.0], [1750.0, 1500.0, 1500.0]),
    fm(7, "FM7", "Southern rough",
        [2.5, 0.40], [0.052, 0.086, 0.069, 0.0, 0.017], [1750.0, 1500.0, 1500.0]),
    fm(8, "FM8", "Short needle litter",
        [0.2, 0.30], [0.069, 0.046, 0.115, 0.0, 0.0], [2000.0, 1500.0, 1500.0]),
    fm(9, "FM9", "Long needle or hardwood litter",
        [0.2, 0.25], [0.134, 0.019, 0.007, 0.0, 0.0], [2500.0, 1500.0, 1500.0]),
    fm(10, "FM10", "Timber litter and understory",
        [1.0, 0.25], [0.138, 0.092, 0.230, 0.0, 0.092], [2000.0, 1500.0, 1500.0]),
    fm(11, "FM11", "Light logging slash",
        [1.0, 0.15], [0.069, 0.207, 0.253, 0.0, 0.0], [1500.0, 1500.0, 1500.0]),
    fm(12, "FM12", "Medium logging slash",
        [2.3, 0.20], [0.184, 0.644, 0.759, 0.0, 0.0], [1500.0, 1500.0, 1500.0]),
    fm(13, "FM13", "Heavy logging slash",
        [3.0, 0.25], [0.322, 1.058, 1.288, 0.0, 0.0], [1500.0, 1500.0, 1500.0]),
    // Grass (Scott & Burgan 2005 from here on; loads in tons/acre).
    sb(101, "GR1", "Short, sparse, dry climate grass",
        [0.4, 0.15, 8000.0], [0.10, 0.0, 0.0, 0.30, 0.0], [2200.0, 2000.0, 1500.0], true),
    sb(102, "GR2", "Low load, dry climate grass",
        [1.0, 0.15, 8000.0], [0.10, 0.0, 0.0, 1.0, 0.0], [2000.0, 1800.0, 1500.0], true),
    sb(103, "GR3", "Low load, very coarse, humid climate grass",
        [2.0, 0.30, 8000.0], [0.10, 0.40, 0.0, 1.50, 0.0], [1500.0, 1300.0, 1500.0], true),
    sb(104, "GR4", "Moderate load, dry climate grass",
        [2.0, 0.15, 8000.0], [0.25, 0.0, 0.0, 1.9, 0.0], [2000.0, 1800.0, 1500.0], true),
    sb(105, "GR5", "Low load, humid climate grass",
        [1.5, 0.40, 8000.0], [0.40, 0.0, 0.0, 2.50, 0.0], [1800.0, 1600.0, 1500.0], true),
    sb(106, "GR6", "Moderate load, humid climate grass",
        [1.5, 0.40, 9000.0], [0.10, 0.0, 0.0, 3.4, 0.0], [2200.0, 2000.0, 1500.0], true),
    sb(107, "GR7", "High load, dry climate grass",
        [3.0, 0.15, 8000.0], [1.0, 0.0, 0.0, 5.4, 0.0], [2000.0, 1800.0, 1500.0], true),
    sb(108, "GR8", "High load, very coarse, humid climate grass",
        [4.0, 0.30, 8000.0], [0.5, 1.0, 0.0, 7.3, 0.0], [1500.0, 1300.0, 1500.0], true),
    sb(109, "GR9", "Very high load, humid climate grass",
        [5.0, 0.40, 8000.0], [1.0, 1.0, 0.0, 9.0, 0.0], [1800.0, 1600.0, 1500.0], true),
    // Grass-shrub.
    sb(121, "GS1", "Low load, dry climate grass-shrub",
        [0.9, 0.15, 8000.0], [0.2, 0.0, 0.0, 0.5, 0.65], [2000.0, 1800.0, 1800.0], true),
    sb(122, "GS2", "Moderate load, dry climate grass-shrub",
        [1.5, 0.15, 8000.0], [0.5, 0.5, 0.0, 0.6, 1.0], [2000.0, 1800.0, 1800.0], true),
    sb(123, "GS3", "Moderate load, humid climate grass-shrub",
        [1.8, 0.40, 8000.0], [0.3, 0.25, 0.0, 1.45, 1.25], [1800.0, 1600.0, 1600.0], true),
    sb(124, "GS4", "High load, humid climate grass-shrub",
        [2.1, 0.40, 8000.0], [1.9, 0.3, 0.1, 3.4, 7.1], [1800.0, 1600.0, 1600.0], true),
    // Shrub.
    sb(141, "SH1", "Low load, dry climate shrub",
        [1.0, 0.15, 8000.0], [0.25, 0.25, 0.0, 0.15, 1.3], [2000.0, 1800.0, 1600.0], true),
    sb(142, "SH2", "Moderate load, dry climate shrub",
        [1.0, 0.15, 8000.0], [1.35, 2.4, 0.75, 0.0, 3.85], [2000.0, 1800.0, 1600.0], false),
    sb(143, "SH3", "Moderate load, humid climate shrub",
        [2.4, 0.40, 8000.0], [0.45, 3.0, 0.0, 0.0, 6.2], [1600.0, 1800.0, 1400.0], false),
    sb(144, "SH4", "Low load, humid climate timber-shrub",
        [3.0, 0.30, 8000.0], [0.85, 1.15, 0.2, 0.0, 2.55], [2000.0, 1800.0, 1600.0], false),
    sb(145, "SH5", "High load, dry climate shrub",
        [6.0, 0.15, 8000.0], [3.6, 2.1, 0.0, 0.0, 2.9], [750.0, 1800.0, 1600.0], false),
    sb(146, "SH6", "Low load, humid climate shrub",
        [2.0, 0.30, 8000.0], [2.9, 1.45, 0.0, 0.0, 1.4], [750.0, 1800.0, 1600.0], false),
    sb(147, "SH7", "Very high load, dry climate shrub",
        [6.0, 0.15, 8000.0], [3.5, 5.3, 2.2, 0.0, 3.4], [750.0, 1800.0, 1600.0], false),
    sb(148, "SH8", "High load, humid climate shrub",
        [3.0, 0.40, 8000.0], [2.05, 3.4, 0.85, 0.0, 4.35], [750.0, 1800.0, 1600.0], false),
    sb(149, "SH9", "Very high load, humid climate shrub",
        [4.4, 0.40, 8000.0], [4.5, 2.45, 0.0, 1.55, 7.0], [750.0, 1800.0, 1500.0], true),
    // Timber-understory.
    sb(161, "TU1", "Light load, dry climate timber-grass-shrub",
        [0.6, 0.20, 8000.0], [0.2, 0.9, 1.5, 0.2, 0.9], [2000.0, 1800.0, 1600.0], true),
    sb(162, "TU2", "Moderate load, humid climate timber-shrub",
        [1.0, 0.30, 8000.0], [0.95, 1.8, 1.25, 0.0, 0.2], [2000.0, 1800.0, 1600.0], false),
    sb(163, "TU3", "Moderate load, humid climate timber-grass-shrub",
        [1.3, 0.30, 8000.0], [1.1, 0.15, 0.25, 0.65, 1.1], [1800.0, 1600.0, 1400.0], true),
    sb(164, "TU4", "Dwarf conifer understory",
        [0.5, 0.12, 8000.0], [4.5, 0.0, 0.0, 0.0, 2.0], [2300.0, 1800.0, 2000.0], false),
    sb(165, "TU5", "Very high load, dry climate timber-shrub",
        [1.0, 0.25, 8000.0], [4.0, 4.0, 3.0, 0.0, 3.0], [1500.0, 1800.0, 750.0], false),
    // Timber litter.
    sb(181, "TL1", "Low load, compact conifer litter",
        [0.2, 0.30, 8000.0], [1.0, 2.2, 3.6, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(182, "TL2", "Low load broadleaf litter",
        [0.2, 0.25, 8000.0], [1.4, 2.3, 2.2, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(183, "TL3", "Moderate load conifer litter",
        [0.3, 0.20, 8000.0], [0.5, 2.2, 2.8, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(184, "TL4", "Small downed logs",
        [0.4, 0.25, 8000.0], [0.5, 1.5, 4.2, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(185, "TL5", "High load conifer litter",
        [0.6, 0.25, 8000.0], [1.15, 2.5, 4.4, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(186, "TL6", "High load broadleaf litter",
        [0.3, 0.25, 8000.0], [2.4, 1.2, 1.2, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(187, "TL7", "Large downed logs",
        [0.4, 0.25, 8000.0], [0.3, 1.4, 8.1, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(188, "TL8", "Long-needle litter",
        [0.3, 0.35, 8000.0], [5.8, 1.4, 1.1, 0.0, 0.0], [1800.0, 1800.0, 1600.0], false),
    sb(189, "TL9", "Very high load broadleaf litter",
        [0.6, 0.35, 8000.0], [6.65, 3.30, 4.15, 0.0, 0.0], [1800.0, 1800.0, 1600.0], false),
    // Slash-blowdown.
    sb(201, "SB1", "Low load activity fuel",
        [1.0, 0.25, 8000.0], [1.5, 3.0, 11.0, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(202, "SB2", "Moderate load activity fuel or low load blowdown",
        [1.0, 0.25, 8000.0], [4.5, 4.25, 4.0, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(203, "SB3", "High load activity fuel or moderate load blowdown",
        [1.2, 0.25, 8000.0], [5.5, 2.75, 3.0, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
    sb(204, "SB4", "High load blowdown",
        [2.7, 0.25, 8000.0], [5.25, 3.5, 5.25, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
];

/// The standard fuel model with this number, or `None` if the code is non-burnable (91–99) or unknown.
pub fn fuel_model(code: u16) -> Option<&'static FuelModel> {
    FUEL_MODELS.binary_search_by_key(&code, |m| m.code).ok().map(|i| &FUEL_MODELS[i])
}

/// Every burnable standard fuel model, sorted by code: the original 13, then Scott & Burgan's 40.
pub fn fuel_models() -> &'static [FuelModel] {
    &FUEL_MODELS
}

/// Share of a dynamic model's live herbaceous load that has cured (dried out and become dead fuel), from
/// the live herbaceous moisture: all of it below 30 %, none above 120 %. The line between is Behave's
/// `1.333 − 1.11·M`, a rounding of Scott & Burgan's `(1.20 − M) / 0.90` kept for agreement with BehavePlus.
fn cured_fraction(live_herb_moisture: f64) -> f64 {
    if live_herb_moisture < 0.30 {
        1.0
    } else if live_herb_moisture <= 1.20 {
        1.333 - 1.11 * live_herb_moisture
    } else {
        0.0
    }
}

/// Rothermel's size class of a particle, from its SAV: 0 (finest) to 4, or `None` for anything coarser
/// than 16 1/ft, which takes no part in the fire front.
fn size_class(sav: f64) -> Option<usize> {
    [1200.0, 192.0, 96.0, 48.0, 16.0].iter().position(|&lower| sav >= lower)
}

/// For each particle, the share of its life state's surface area held by its whole size class
/// (Albini 1976): particles of similar fineness are weighted together when the net fuel load is summed.
fn size_class_weights<const N: usize>(fraction: &[f64; N], sav: &[f64; N]) -> [f64; N] {
    let mut by_class = [0.0; 5];
    for (f, s) in fraction.iter().zip(sav) {
        if let Some(class) = size_class(*s) {
            by_class[class] += f;
        }
    }
    std::array::from_fn(|i| size_class(sav[i]).map_or(0.0, |class| by_class[class]))
}

/// Sums over the particles of one life state (the dead classes, or the live ones), each weighted by its
/// share of that life state's surface area.
struct LifeState {
    /// Surface area of all particles per unit ground area (load · SAV / particle density).
    area: f64,
    /// Total load, lb/ft².
    load: f64,
    /// Net (mineral-free) load weighted by size class, lb/ft².
    net_load: f64,
    /// Characteristic moisture, fraction.
    moisture: f64,
    /// Characteristic SAV, 1/ft.
    sav: f64,
    /// Sum of the area shares: 1 when the life state has fuel, 0 when it is empty.
    shares: f64,
    /// Heat needed to ignite a pound of this fuel, BTU/lb: heat of pre-ignition (`250 + 1116·M`) times the
    /// share of each particle that must be heated (`exp(−138 / SAV)`).
    ignition_heat: f64,
}

fn life_state<const N: usize>(load: &[f64; N], sav: &[f64; N], moisture: &[f64; N]) -> LifeState {
    let area: [f64; N] = std::array::from_fn(|i| load[i] * sav[i] / PARTICLE_DENSITY);
    let total: f64 = area.iter().sum();
    let fraction: [f64; N] = std::array::from_fn(|i| if total > TINY { area[i] / total } else { 0.0 });
    let class_weight = size_class_weights(&fraction, sav);
    let mut s =
        LifeState { area: total, load: 0.0, net_load: 0.0, moisture: 0.0, sav: 0.0, shares: 0.0, ignition_heat: 0.0 };
    for i in 0..N {
        if sav[i] > TINY {
            s.load += load[i];
            s.net_load += class_weight[i] * load[i] * (1.0 - TOTAL_MINERAL);
            s.moisture += fraction[i] * moisture[i];
            s.sav += fraction[i] * sav[i];
            s.shares += fraction[i];
            s.ignition_heat += fraction[i] * (250.0 + 1116.0 * moisture[i]) * (-138.0 / sav[i]).exp();
        }
    }
    s
}

/// Live fuel moisture of extinction (Albini 1976, p. 89): the more fine dead fuel there is per unit of fine
/// live fuel, and the drier that dead fuel, the wetter the live fuel can be and still burn. Never below the
/// dead moisture of extinction.
fn live_extinction_moisture(
    dead_load: &[f64; 4], dead_sav: &[f64; 4], dead_moisture: &[f64; 4], live_load: &[f64; 2], live_sav: &[f64; 2],
    dead_extinction: f64,
) -> f64 {
    let (mut fine_dead, mut fine_dead_water, mut fine_live) = (0.0, 0.0, 0.0);
    for i in 0..4 {
        if dead_sav[i] > TINY {
            let fine = dead_load[i] * (-138.0 / dead_sav[i]).exp();
            fine_dead += fine;
            fine_dead_water += fine * dead_moisture[i];
        }
    }
    for i in 0..2 {
        if live_sav[i] > TINY {
            fine_live += live_load[i] * (-500.0 / live_sav[i]).exp();
        }
    }
    let fine_dead_moisture = if fine_dead > TINY { fine_dead_water / fine_dead } else { 0.0 };
    let dead_to_live = if fine_live > TINY { fine_dead / fine_live } else { 0.0 };
    (2.9 * dead_to_live * (1.0 - fine_dead_moisture / dead_extinction) - 0.226).max(dead_extinction)
}

/// Moisture damping coefficient `η_M` (Rothermel 1972; Albini 1976): 1 for bone-dry fuel, falling to
/// exactly 0 at the moisture of extinction and staying there.
fn moisture_damping(moisture: f64, extinction: f64) -> f64 {
    if moisture >= extinction * (1.0 - EXTINCTION_SLACK) {
        return 0.0;
    }
    let r = moisture / extinction;
    (1.0 - 2.59 * r + 5.11 * r * r - 3.52 * r * r * r).max(0.0)
}

/// Mineral damping coefficient `η_s` (Rothermel 1972; Albini 1976), from the effective mineral content.
fn mineral_damping(effective_mineral: f64) -> f64 {
    let denominator = effective_mineral.powf(0.19);
    if denominator < 1.0e-6 { 0.0 } else { (0.174 / denominator).min(1.0) }
}

/// Everything about one fuel model at one moisture that does not depend on wind or slope.
///
/// Building one costs a few dozen `exp`/`pow` calls; [`spread`] on a finished bed costs a handful. Build a
/// bed once per (fuel model, moisture) pair and reuse it for every cell that shares them.
#[derive(Clone, Debug)]
pub struct FuelBed {
    /// No-wind, no-slope spread rate `R0`, ft/min.
    r0: f64,
    /// Reaction intensity `I_R`, BTU/ft²/min.
    reaction_intensity: f64,
    /// Characteristic SAV `σ` of the whole bed, 1/ft.
    sigma: f64,
    /// Exponent `B` of the wind factor.
    wind_b: f64,
    /// `C · (β/β_op)^−E`: the wind factor is `wind_k · U^B`, with `U` in ft/min.
    wind_k: f64,
    /// `5.275 · β^−0.3`: the slope factor is `slope_k · tan²`.
    slope_k: f64,
    /// Fuel bed depth, ft.
    depth_ft: f64,
    /// Characteristic dead and live fuel moisture, fractions.
    dead_moisture: f64,
    live_moisture: f64,
    /// Live fuel moisture of extinction, fraction; 0 for a model with no live fuel.
    live_extinction: f64,
}

impl FuelBed {
    /// Works out the fuel bed for one fuel model at one moisture.
    ///
    /// A model with nothing to burn (no load, no depth, no extinction moisture) gives a bed whose rate
    /// is 0, never a NaN.
    pub fn new(model: &FuelModel, moisture: &Moisture) -> FuelBed {
        // Particles. Dead: 1-h, 10-h, 100-h, cured herbaceous. Live: herbaceous, woody.
        let mut dead_load = [model.load_1h, model.load_10h, model.load_100h, 0.0];
        let mut live_load = [model.load_live_herb, model.load_live_woody];
        // Behave decides whether the model "has live fuel" before any herbaceous load is moved to dead.
        let has_live = live_load[0] != 0.0 || live_load[1] != 0.0;
        if model.dynamic {
            dead_load[3] = live_load[0] * cured_fraction(moisture.live_herb);
            live_load[0] -= dead_load[3];
        }
        let dead_sav = [model.sav_1h, SAV_10H, SAV_100H, model.sav_live_herb];
        let live_sav = [model.sav_live_herb, model.sav_live_woody];
        let dead_moisture = [moisture.dead_1h, moisture.dead_10h, moisture.dead_100h, moisture.dead_1h];
        let live_moisture = [moisture.live_herb, moisture.live_woody];

        let dead = life_state(&dead_load, &dead_sav, &dead_moisture);
        let live = life_state(&live_load, &live_sav, &live_moisture);
        let dead_share = dead.area / (dead.area + live.area);
        let live_share = 1.0 - dead_share;
        let sigma = dead_share * dead.sav + live_share * live.sav;

        let mut bed = FuelBed {
            r0: 0.0,
            reaction_intensity: 0.0,
            sigma: 0.0,
            wind_b: 0.0,
            wind_k: 0.0,
            slope_k: 0.0,
            depth_ft: model.depth_ft,
            dead_moisture: dead.moisture,
            live_moisture: live.moisture,
            live_extinction: 0.0,
        };
        // An empty bed makes `sigma` 0 or NaN (0/0); both fail this test.
        let burnable = sigma > TINY && model.depth_ft > 0.0 && model.extinction_moisture > 0.0;
        if !burnable {
            return bed;
        }
        bed.sigma = sigma;
        if has_live {
            bed.live_extinction = live_extinction_moisture(
                &dead_load, &dead_sav, &dead_moisture, &live_load, &live_sav, model.extinction_moisture,
            );
        }

        // Packing ratio β: the share of the bed's volume that is fuel. β_op is the packing at which the
        // fuel burns fastest; looser beds lose heat to the gaps, tighter ones starve for air.
        let total_load = dead_load.iter().sum::<f64>() + live_load.iter().sum::<f64>();
        let packing = total_load / (model.depth_ft * PARTICLE_DENSITY);
        let relative_packing = packing / (3.348 / sigma.powf(0.8189));
        let bulk_density = (dead.load + live.load) / model.depth_ft;

        // Reaction velocity Γ (1/min), then the reaction intensity of each life state.
        let a = 133.0 / sigma.powf(0.7913);
        let sigma15 = sigma.powf(1.5);
        let velocity_max = sigma15 / (495.0 + 0.0594 * sigma15);
        let velocity = velocity_max * relative_packing.powf(a) * (a * (1.0 - relative_packing)).exp();
        let intensity = |s: &LifeState, extinction: f64| {
            velocity
                * s.net_load
                * (model.heat_content * s.shares)
                * moisture_damping(s.moisture, extinction)
                * mineral_damping(EFFECTIVE_MINERAL * s.shares)
        };
        bed.reaction_intensity =
            intensity(&dead, model.extinction_moisture) + intensity(&live, bed.live_extinction);

        let flux_ratio = ((0.792 + 0.681 * sigma.sqrt()) * (packing + 0.1)).exp() / (192.0 + 0.2595 * sigma);
        let heat_sink = bulk_density * (dead_share * dead.ignition_heat + live_share * live.ignition_heat);
        bed.r0 = if heat_sink >= TINY { bed.reaction_intensity * flux_ratio / heat_sink } else { 0.0 };

        let wind_c = 7.47 * (-0.133 * sigma.powf(0.55)).exp();
        let wind_e = 0.715 * (-0.000359 * sigma).exp();
        bed.wind_b = 0.02526 * sigma.powf(0.54);
        bed.wind_k = wind_c * relative_packing.powf(-wind_e);
        bed.slope_k = 5.275 * packing.powf(-0.3);
        bed
    }

    /// `R0`: spread rate with no wind on flat ground, metres per minute; 0 if the fuel is too damp to burn.
    pub fn no_wind_rate(&self) -> f64 {
        self.r0 * M_PER_FT
    }

    /// Wind factor `φ_w` for a midflame wind speed in m/s: wind alone multiplies `R0` by `1 + φ_w`.
    pub fn wind_factor(&self, midflame_wind_m_s: f64) -> f64 {
        let wind = midflame_wind_m_s * FT_MIN_PER_M_S;
        if wind < TINY { 0.0 } else { wind.powf(self.wind_b) * self.wind_k }
    }

    /// Slope factor `φ_s` for a slope given as its tangent (0.3 = 30 % = 16.7°): slope alone multiplies
    /// `R0` by `1 + φ_s`. Capped at `0.9·I_R` as in Behave (see the module notes).
    pub fn slope_factor(&self, tan_slope: f64) -> f64 {
        (self.slope_k * tan_slope * tan_slope).min(0.9 * self.reaction_intensity)
    }

    /// Fuel bed depth in feet, as [`wind_adjustment_factor`] wants it.
    pub fn depth_ft(&self) -> f64 {
        self.depth_ft
    }

    /// Reaction intensity `I_R`, BTU/ft²/min: heat released per unit ground area in the flaming zone.
    pub fn reaction_intensity(&self) -> f64 {
        self.reaction_intensity
    }

    /// Characteristic surface-area-to-volume ratio of the whole bed, 1/ft.
    pub fn characteristic_sav(&self) -> f64 {
        self.sigma
    }

    /// Characteristic dead and live fuel moisture `(dead, live)`, fractions: the per-class moistures
    /// averaged by surface area, which is what the damping is computed from.
    pub fn characteristic_moisture(&self) -> (f64, f64) {
        (self.dead_moisture, self.live_moisture)
    }

    /// Live fuel moisture of extinction, fraction; 0 for a fuel model with no live fuel.
    pub fn live_extinction_moisture(&self) -> f64 {
        self.live_extinction
    }
}

/// Head rate, heading and ellipse shape for one cell.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Spread {
    /// Spread rate at the head of the fire (its fastest direction), metres per minute.
    pub head_rate: f64,
    /// Unit vector of fastest spread; `(0, 0)` if there is neither wind nor slope (or nothing burns).
    pub heading: (f64, f64),
    /// Eccentricity of the fire ellipse: 0 for a circle, towards 1 as it stretches.
    pub eccentricity: f64,
    /// Length-to-width ratio of the fire ellipse: 1 for a circle, capped at 8.
    pub length_to_width: f64,
    /// Effective wind speed, mi/h at midflame height: the wind that alone, on flat ground, would give
    /// this head rate.
    pub effective_wind_mph: f64,
}

impl Spread {
    /// Spread rate from the ignition point towards `dir`, metres per minute:
    /// `head_rate · (1 − e) / (1 − e·cos θ)`, with `θ` the angle between `dir` and the heading. It is the
    /// head rate in every direction when the heading is `(0, 0)`. `dir` need not be unit length.
    pub fn rate_toward(&self, dir: (f64, f64)) -> f64 {
        let dir = unit(dir);
        let cos = self.heading.0 * dir.0 + self.heading.1 * dir.1;
        self.head_rate * (1.0 - self.eccentricity) / (1.0 - self.eccentricity * cos)
    }

    /// Spread rate at the back of the fire, straight against the heading, metres per minute.
    pub fn backing_rate(&self) -> f64 {
        self.head_rate * (1.0 - self.eccentricity) / (1.0 + self.eccentricity)
    }

    /// Spread rate of the flanks, metres per minute: half the width the ellipse gains per minute. This is
    /// the widest part of the ellipse, which lies ahead of the ignition point, so it is a little more than
    /// [`Spread::rate_toward`] at right angles to the heading.
    pub fn flanking_rate(&self) -> f64 {
        (self.head_rate + self.backing_rate()) / (2.0 * self.length_to_width)
    }
}

/// `v` scaled to unit length; `(0, 0)` if it has no length or is not finite.
fn unit(v: (f64, f64)) -> (f64, f64) {
    let length = v.0.hypot(v.1);
    if length > 0.0 && length < f64::INFINITY { (v.0 / length, v.1 / length) } else { (0.0, 0.0) }
}

/// Spread of a fire in `bed` under a midflame wind (m/s) blowing towards `wind_toward`, on a slope of
/// tangent `tan_slope` whose uphill direction is `upslope`.
///
/// The two directions are vectors in the caller's own grid frame. They are scaled to unit length here; a
/// zero vector switches that push off. Rothermel's wind-speed limit is not applied, as in Behave by
/// default; see [`spread_wind_limited`].
pub fn spread(
    bed: &FuelBed, midflame_wind_m_s: f64, wind_toward: (f64, f64), tan_slope: f64, upslope: (f64, f64),
) -> Spread {
    spread_with(bed, midflame_wind_m_s, wind_toward, tan_slope, upslope, false)
}

/// As [`spread`], with Rothermel's wind-speed limit imposed (Behave's `setIsWindLimitEnabled(true)`): an
/// effective wind speed above `0.9·I_R` ft/min is cut back to that, and the head rate with it.
pub fn spread_wind_limited(
    bed: &FuelBed, midflame_wind_m_s: f64, wind_toward: (f64, f64), tan_slope: f64, upslope: (f64, f64),
) -> Spread {
    spread_with(bed, midflame_wind_m_s, wind_toward, tan_slope, upslope, true)
}

fn spread_with(
    bed: &FuelBed, midflame_wind_m_s: f64, wind_toward: (f64, f64), tan_slope: f64, upslope: (f64, f64),
    limit_wind: bool,
) -> Spread {
    if bed.r0 <= 0.0 {
        return Spread {
            head_rate: 0.0,
            heading: (0.0, 0.0),
            eccentricity: 0.0,
            length_to_width: 1.0,
            effective_wind_mph: 0.0,
        };
    }
    // Wind alone would add `wind_rate` downwind, slope alone `slope_rate` uphill; add the two as vectors.
    let (wind_toward, upslope) = (unit(wind_toward), unit(upslope));
    let wind_rate = bed.r0 * bed.wind_factor(midflame_wind_m_s);
    let slope_rate = bed.r0 * bed.slope_factor(tan_slope);
    let x = wind_rate * wind_toward.0 + slope_rate * upslope.0;
    let y = wind_rate * wind_toward.1 + slope_rate * upslope.1;
    let push = x.hypot(y);
    let mut head = bed.r0 + push;
    let heading = if push > 0.0 { (x / push, y / push) } else { (0.0, 0.0) };

    // Effective wind speed (ft/min): invert the wind factor for the combined push.
    let mut effective_wind = ((head / bed.r0 - 1.0) / bed.wind_k).powf(1.0 / bed.wind_b);
    let wind_limit = 0.9 * bed.reaction_intensity;
    if limit_wind && effective_wind > wind_limit {
        effective_wind = wind_limit;
        head = bed.r0 * (1.0 + bed.wind_k * wind_limit.powf(bed.wind_b));
    }

    // Fire ellipse (Anderson 1983, as coded in Behave).
    let mph = effective_wind / FT_MIN_PER_MPH;
    let length_to_width =
        if mph > TINY { (0.936 * (0.1147 * mph).exp() + 0.461 * (-0.0692 * mph).exp() - 0.397).min(8.0) } else { 1.0 };
    let eccentricity = (length_to_width * length_to_width - 1.0).max(0.0).sqrt() / length_to_width;
    Spread { head_rate: head * M_PER_FT, heading, eccentricity, length_to_width, effective_wind_mph: mph }
}

/// Midflame wind / 20-ft wind (Albini & Baughman 1979, as coded in Behave with its crown-ratio method).
///
/// `canopy_cover` and `crown_ratio` (the share of tree height that carries foliage) are fractions 0..1,
/// the two heights are in feet. The fuel is *sheltered* when the tree crowns fill at least 5 % of the
/// space under the canopy top (`crown_ratio · canopy_cover / 3`) and the canopy is at least 6 ft high; the
/// factor then depends on the canopy alone. Otherwise it is *unsheltered* and the factor comes from the
/// fuel bed depth (0 for a bed of no depth).
pub fn wind_adjustment_factor(fuel_depth_ft: f64, canopy_cover: f64, canopy_height_ft: f64, crown_ratio: f64) -> f64 {
    let crown_fill = crown_ratio * canopy_cover / 3.0;
    if canopy_cover < TINY || crown_fill < 0.05 || canopy_height_ft < 6.0 {
        if fuel_depth_ft > TINY { 1.83 / ((20.0 + 0.36 * fuel_depth_ft) / (0.13 * fuel_depth_ft)).ln() } else { 0.0 }
    } else {
        0.555
            / ((crown_fill * canopy_height_ft).sqrt()
                * ((20.0 + 0.36 * canopy_height_ft) / (0.13 * canopy_height_ft)).ln())
    }
}

#[cfg(test)]
mod tests {
    //! Tests named `behave_…` reproduce cases from Behave's own test suite (`testBehave.cpp` in
    //! `firelab/behave`); the numbers in them are that file's expected values. Its standard scenario is fuel
    //! model GS4 (124) at 6, 7, 8 % dead and 60, 90 % live moisture (D2L2), a 5 mi/h wind at 20 ft, a 30 %
    //! slope, and a 30 ft canopy with 50 % cover and crown ratio 0.5. Behave gives rates in chains per hour.

    use super::*;

    /// Metres per minute in one chain per hour (66 ft in 60 minutes).
    const CH_H: f64 = 1.1 * M_PER_FT;
    /// Metres per second in one mile per hour.
    const MPH: f64 = 0.44704;
    /// Behave's own tolerance on its expected values, which it rounds to six decimals.
    const BEHAVE: f64 = 1.0e-6;

    fn assert_close(actual: f64, expected: f64, tolerance: f64) {
        assert!((actual - expected).abs() <= tolerance, "got {actual}, expected {expected} ± {tolerance}");
    }

    /// Unit vector for a compass bearing in degrees (clockwise from north), with x east and y north.
    fn bearing(degrees: f64) -> (f64, f64) {
        let radians = degrees.to_radians();
        (radians.sin(), radians.cos())
    }

    fn bed(code: u16, moisture: &Moisture) -> FuelBed {
        FuelBed::new(fuel_model(code).unwrap(), moisture)
    }

    /// D2L2 with all three dead classes set to `dead`.
    fn dead_at(dead: f64) -> Moisture {
        Moisture { dead_1h: dead, dead_10h: dead, dead_100h: dead, ..Moisture::D2L2 }
    }

    /// A Behave run in its "upslope oriented" mode: a 20-ft wind in mi/h, brought down to midflame height
    /// under a 30 ft canopy of crown ratio 0.5, blowing towards the bearing `wind_toward`; uphill is the
    /// bearing `upslope`.
    fn behave_run(
        bed: &FuelBed, canopy_cover: f64, wind_mph: f64, wind_toward: f64, tan_slope: f64, upslope: f64,
    ) -> Spread {
        let waf = wind_adjustment_factor(bed.depth_ft(), canopy_cover, 30.0, 0.5);
        spread(bed, wind_mph * MPH * waf, bearing(wind_toward), tan_slope, bearing(upslope))
    }

    /// A Behave run in its "north oriented" mode: the wind direction is where the wind comes from and the
    /// aspect is the way the slope faces, so the wind blows towards, and uphill lies, 180° from them.
    fn behave_north(
        bed: &FuelBed, canopy_cover: f64, wind_mph: f64, wind_from: f64, tan_slope: f64, aspect: f64,
    ) -> Spread {
        behave_run(bed, canopy_cover, wind_mph, wind_from + 180.0, tan_slope, aspect + 180.0)
    }

    /// Tangent of a 30° slope, which several Behave cases use instead of 30 %.
    fn tan_30_degrees() -> f64 {
        30.0_f64.to_radians().tan()
    }

    #[test]
    fn behave_gs4_upslope_wind_head_backing_and_flanking_rates() {
        // testSurfaceSingleFuelModel, "upslope oriented mode, 5 mph 20 foot upslope wind".
        let s = behave_run(&bed(124, &Moisture::D2L2), 0.5, 5.0, 0.0, 0.30, 0.0);
        assert_close(s.head_rate / CH_H, 8.876216, BEHAVE);
        assert_close(s.backing_rate() / CH_H, 2.91614659, BEHAVE);
        assert_close(s.flanking_rate() / CH_H, 5.08766627, BEHAVE);
        assert_close(s.heading.0, 0.0, 1e-12);
        assert_close(s.heading.1, 1.0, 1e-12);
        // "Simple surface": the same with the 5 mi/h taken as the midflame wind (adjustment factor 1).
        let simple = spread(&bed(124, &Moisture::D2L2), 5.0 * MPH, bearing(0.0), 0.30, bearing(0.0));
        assert_close(simple.head_rate / CH_H, 34.011429, BEHAVE);
    }

    #[test]
    fn behave_gs4_moisture_scenarios() {
        // "moisture scenario input mode": D1L1, then D2L3 (6, 7, 8 % dead; 90, 120 % live).
        let d1l1 = behave_run(&bed(124, &Moisture::D1L1), 0.5, 5.0, 0.0, 0.30, 0.0);
        assert_close(d1l1.head_rate / CH_H, 15.023945, BEHAVE);
        let d2l3 = Moisture { live_herb: 0.90, live_woody: 1.20, ..Moisture::D2L2 };
        assert_close(behave_run(&bed(124, &d2l3), 0.5, 5.0, 0.0, 0.30, 0.0).head_rate / CH_H, 1.978840, BEHAVE);
    }

    #[test]
    fn behave_gs4_wind_across_the_slope() {
        // "5 mph 20 foot wind cross-slope left to right (90 degrees)".
        let s = behave_run(&bed(124, &Moisture::D2L2), 0.5, 5.0, 90.0, 0.30, 0.0);
        assert_close(s.head_rate / CH_H, 7.091665, BEHAVE);
        assert!(s.heading.0 > 0.0 && s.heading.1 > 0.0, "the head runs between downwind and uphill: {:?}", s.heading);
    }

    #[test]
    fn behave_gs4_fuel_bed_intermediates() {
        let gs4 = bed(124, &Moisture::D2L2);
        assert_close(gs4.live_extinction_moisture() * 100.0, 137.968551, BEHAVE);
        let (dead, live) = gs4.characteristic_moisture();
        assert_close(dead * 100.0, 6.005463, BEHAVE);
        assert_close(live * 100.0, 85.874007, BEHAVE);
        assert_close(gs4.characteristic_sav(), 1631.128734, BEHAVE);
    }

    #[test]
    fn behave_gs4_north_oriented_wind_and_aspect() {
        let gs4 = bed(124, &Moisture::D2L2);
        // "45 degree wind, 95 degree aspect, 5 mph 20 foot wind, 30 degree slope", and its length-to-width
        // ratio at 5 and 15 mi/h (testLengthToWidthRatio).
        let s = behave_north(&gs4, 0.5, 5.0, 45.0, tan_30_degrees(), 95.0);
        assert_close(s.head_rate / CH_H, 19.677584, BEHAVE);
        assert_close(s.length_to_width, 1.375624, BEHAVE);
        assert_close(behave_north(&gs4, 0.5, 15.0, 45.0, tan_30_degrees(), 95.0).length_to_width, 1.519936, BEHAVE);
        // 30 % slope: north wind with zero aspect, then 45° wind with aspects of 215° and 5°.
        assert_close(behave_north(&gs4, 0.5, 5.0, 0.0, 0.30, 0.0).head_rate / CH_H, 8.876216, BEHAVE);
        assert_close(behave_north(&gs4, 0.5, 5.0, 45.0, 0.30, 215.0).head_rate / CH_H, 4.113265, BEHAVE);
        assert_close(behave_north(&gs4, 0.5, 5.0, 45.0, 0.30, 5.0).head_rate / CH_H, 8.503960, BEHAVE);
    }

    #[test]
    fn behave_gs4_heat_source_fixes_the_wind_and_slope_factors() {
        // Behave's heat source is I_R·ξ·(1 + φ_s + φ_w): 5177.248579 on the 30° slope and 1164.267376 on
        // flat ground under the same wind, so their ratio tests the two factors on their own.
        let gs4 = bed(124, &Moisture::D2L2);
        let wind = 5.0 * MPH * wind_adjustment_factor(gs4.depth_ft(), 0.5, 30.0, 0.5);
        let (phi_w, phi_s) = (gs4.wind_factor(wind), gs4.slope_factor(tan_30_degrees()));
        assert_close((1.0 + phi_s + phi_w) / (1.0 + phi_w), 5177.248579 / 1164.267376, 2e-8);
    }

    #[test]
    fn behave_fuel_model_4_under_a_thinner_canopy() {
        // "Fuel Model 4, north oriented mode, 20 foot 90 degree wind, 0 degree aspect, 40 percent canopy
        // cover", on the 30° slope.
        let s = behave_north(&bed(4, &Moisture::D2L2), 0.4, 5.0, 90.0, tan_30_degrees(), 0.0);
        assert_close(s.head_rate / CH_H, 46.631688, BEHAVE);
    }

    #[test]
    fn behave_gs4_length_to_width_ratio_and_ellipse() {
        let gs4 = bed(124, &Moisture::D2L2);
        // testLengthToWidthRatio: no wind on flat ground, then 5 mi/h given at midflame height.
        assert_eq!(spread(&gs4, 0.0, bearing(0.0), 0.0, bearing(0.0)).length_to_width, 1.0);
        let s = spread(&gs4, 5.0 * MPH, bearing(0.0), 0.0, bearing(0.0));
        assert_close(s.length_to_width, 1.590064, BEHAVE);
        // Wind is the only push here, so the effective wind speed is the wind speed.
        assert_close(s.effective_wind_mph, 5.0, 1e-9);
        // testEllipticalDimensions, same run: heading-to-backing ratio, and the ellipse after 3.5869124
        // minutes in chains (66 ft): semi-major axis 1, semi-minor axis, centre-to-ignition distance.
        assert_close(s.head_rate / s.backing_rate(), 7.988029, BEHAVE);
        let chains = |rate: f64| rate / M_PER_FT * 3.5869124 / 66.0;
        let semi_major = chains((s.head_rate + s.backing_rate()) / 2.0);
        assert_close(semi_major, 1.0, BEHAVE);
        assert_close(chains(s.flanking_rate()), 0.628905, BEHAVE);
        assert_close(semi_major - chains(s.backing_rate()), 0.777482, BEHAVE);
    }

    #[test]
    fn behave_gs4_rate_in_a_direction_of_interest() {
        // testDirectionOfInterest, "from ignition point" mode: wind direction, aspect and the direction of
        // interest are all compass bearings.
        let gs4 = bed(124, &Moisture::D2L2);
        let rate = |wind_from: f64, aspect: f64, toward: f64| {
            behave_north(&gs4, 0.5, 5.0, wind_from, 0.30, aspect).rate_toward(bearing(toward)) / CH_H
        };
        assert_close(rate(280.0, 135.0, 30.0), 4.180938, BEHAVE);
        assert_close(rate(0.0, 45.0, 90.0), 3.438243, BEHAVE);
        assert_close(rate(280.0, 263.0, 285.0), 2.944975, BEHAVE);
    }

    #[test]
    fn behave_wind_speed_limit_is_off_in_spread_and_on_in_spread_wind_limited() {
        // testSurfaceWindLimit: fuel model 1 under a 20 mi/h midflame wind. Expected values are in ft/min
        // and Behave holds them to 0.01. The limit is 0.9·I_R = 743.5194 ft/min.
        let fm1 = bed(1, &Moisture::D2L2);
        let (wind, north) = (20.0 * MPH, bearing(0.0));
        let ft_min = |s: Spread| s.head_rate / M_PER_FT;
        assert_close(0.9 * fm1.reaction_intensity(), 743.5194, 1e-4);

        let free = spread(&fm1, wind, north, 0.0, north);
        assert_close(ft_min(free), 1747.279440, 1e-2);
        assert_close(ft_min(spread(&fm1, wind, north, 0.30, north)), 1764.333376, 1e-2);
        assert_eq!(free.length_to_width, 8.0, "a 20 mi/h wind stretches the ellipse to the cap");

        let limited = spread_wind_limited(&fm1, wind, north, 0.0, north);
        assert_close(ft_min(limited), 297.099053, 1e-2);
        assert_close(ft_min(spread_wind_limited(&fm1, wind, north, 0.30, north)), 297.099053, 1e-2);
        assert_close(limited.effective_wind_mph, 743.5194 / 88.0, 1e-5);
        assert!(limited.length_to_width < 8.0);
        assert_eq!(limited.heading, free.heading);

        // A wind below the limit is left alone.
        let gentle = spread(&fm1, 2.0 * MPH, north, 0.30, north);
        assert_eq!(spread_wind_limited(&fm1, 2.0 * MPH, north, 0.30, north), gentle);
    }

    #[test]
    fn non_burnable_and_unknown_codes_have_no_fuel_model() {
        // Behave's "Non-Burnable Fuel" case (model 91) expects a rate of 0; here such codes have no model.
        for code in 91..=99 {
            assert!(fuel_model(code).is_none(), "{code}");
        }
        // Gaps in the numbering, Behave's extra regional models (110, 150, 166, 190), and nonsense.
        for code in [0, 14, 90, 100, 110, 120, 125, 150, 166, 190, 200, 205, 256, 9999, u16::MAX] {
            assert!(fuel_model(code).is_none(), "{code}");
        }
    }

    #[test]
    fn fuel_table_spot_checks_against_behave() {
        // Typed from Behave's fuelModels.cpp: [depth ft, extinction moisture, heat BTU/lb], the load unit
        // in lb/ft² (tons/acre, or lb/ft² itself for model 4), loads [1-h, 10-h, 100-h, live herb, live
        // woody] in that unit, SAV [1-h, live herb, live woody], dynamic. One grass, shrub,
        // timber-understory, timber litter and slash model; GR6 for its 9000 BTU/lb; model 4 for the
        // original 13.
        let t = LB_FT2_PER_TON_ACRE;
        let expected = [
            (102, "GR2", [1.0, 0.15, 8000.0], t, [0.10, 0.0, 0.0, 1.0, 0.0], [2000.0, 1800.0, 1500.0], true),
            (106, "GR6", [1.5, 0.40, 9000.0], t, [0.10, 0.0, 0.0, 3.4, 0.0], [2200.0, 2000.0, 1500.0], true),
            (145, "SH5", [6.0, 0.15, 8000.0], t, [3.6, 2.1, 0.0, 0.0, 2.9], [750.0, 1800.0, 1600.0], false),
            (161, "TU1", [0.6, 0.20, 8000.0], t, [0.2, 0.9, 1.5, 0.2, 0.9], [2000.0, 1800.0, 1600.0], true),
            (183, "TL3", [0.3, 0.20, 8000.0], t, [0.5, 2.2, 2.8, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
            (202, "SB2", [1.0, 0.25, 8000.0], t, [4.5, 4.25, 4.0, 0.0, 0.0], [2000.0, 1800.0, 1600.0], false),
            (4, "FM4", [6.0, 0.20, 8000.0], 1.0, [0.230, 0.184, 0.092, 0.0, 0.230], [2000.0, 1500.0, 1500.0], false),
        ];
        for (code, name, bed, unit, loads, savs, dynamic) in expected {
            let m = fuel_model(code).unwrap();
            let loads = loads.map(|load| load * unit);
            assert_eq!((m.code, m.name, m.dynamic), (code, name, dynamic));
            assert_eq!([m.depth_ft, m.extinction_moisture, m.heat_content], bed, "{name}");
            assert_eq!([m.load_1h, m.load_10h, m.load_100h, m.load_live_herb, m.load_live_woody], loads, "{name}");
            assert_eq!([m.sav_1h, m.sav_live_herb, m.sav_live_woody], savs, "{name}");
        }
        // The two row constructors, run here rather than when the table is built at compile time.
        let gr2 = sb(102, "GR2", "", [1.0, 0.15, 8000.0], [0.10, 0.0, 0.0, 1.0, 0.0], [2000.0, 1800.0, 1500.0], true);
        assert_eq!(FuelModel { description: fuel_model(102).unwrap().description, ..gr2 }, *fuel_model(102).unwrap());
        let fm4 = fm(4, "FM4", "", [6.0, 0.20], [0.230, 0.184, 0.092, 0.0, 0.230], [2000.0, 1500.0, 1500.0]);
        assert_eq!(FuelModel { description: "Chaparral", ..fm4 }, *fuel_model(4).unwrap());
        // A second source: 1-h and live herbaceous loads as ELMFIRE's fuel_models.csv prints them, lb/ft²
        // rounded to five decimals.
        for (code, load_1h, load_live_herb) in
            [(102, 0.00459, 0.04591), (124, 0.08724, 0.15611), (188, 0.26630, 0.0), (202, 0.20661, 0.0)]
        {
            let m = fuel_model(code).unwrap();
            assert_close(m.load_1h, load_1h, 5.0e-6);
            assert_close(m.load_live_herb, load_live_herb, 5.0e-6);
        }
    }

    #[test]
    fn fuel_table_is_complete_sorted_and_self_consistent() {
        let models = fuel_models();
        assert_eq!(models.len(), 53);
        assert!(models.windows(2).all(|pair| pair[0].code < pair[1].code), "sorted, no code twice");
        assert_eq!(models.iter().filter(|m| m.code <= 13).count(), 13);
        assert_eq!(models.iter().filter(|m| m.code > 100).count(), 40);
        for m in models {
            assert_eq!(fuel_model(m.code), Some(m));
            // GR1 is 101, GS1 121, SH1 141, TU1 161, TL1 181, SB1 201.
            let (prefix, number) = match m.code {
                1..=13 => ("FM", m.code),
                101..=109 => ("GR", m.code % 20),
                121..=124 => ("GS", m.code % 20),
                141..=149 => ("SH", m.code % 20),
                161..=165 => ("TU", m.code % 20),
                181..=189 => ("TL", m.code % 20),
                _ => ("SB", m.code % 20),
            };
            assert_eq!(m.name, format!("{prefix}{number}"));
            assert!(!m.description.is_empty());
            // Behave's testFuelModelDynamicFlags: a Scott & Burgan model is dynamic exactly when it has
            // a live herbaceous load. None of the original 13 is.
            assert_eq!(m.dynamic, m.code > 100 && m.load_live_herb > 0.0, "{}", m.name);
            assert!(m.load_1h > 0.0 && m.sav_1h > 0.0 && m.depth_ft > 0.0 && m.extinction_moisture > 0.0, "{}", m.name);
            // Every one of them burns in the D2L2 scenario.
            let r0 = FuelBed::new(m, &Moisture::D2L2).no_wind_rate();
            assert!(r0 > 0.0 && r0.is_finite(), "{}: {r0}", m.name);
        }
    }

    #[test]
    fn moisture_scenarios_are_scott_and_burgans() {
        let percent =
            |m: Moisture| [m.dead_1h, m.dead_10h, m.dead_100h, m.live_herb, m.live_woody].map(|x| (x * 100.0).round());
        assert_eq!(percent(Moisture::D1L1), [3.0, 4.0, 5.0, 30.0, 60.0]);
        assert_eq!(percent(Moisture::D2L2), [6.0, 7.0, 8.0, 60.0, 90.0]);
        assert_eq!(percent(Moisture::D3L3), [9.0, 10.0, 11.0, 90.0, 120.0]);
        assert_eq!(percent(Moisture::D4L4), [12.0, 13.0, 14.0, 120.0, 150.0]);
    }

    #[test]
    fn rate_is_exactly_zero_at_and_above_the_moisture_of_extinction() {
        let still = Spread {
            head_rate: 0.0,
            heading: (0.0, 0.0),
            eccentricity: 0.0,
            length_to_width: 1.0,
            effective_wind_mph: 0.0,
        };
        for m in fuel_models() {
            let extinction = m.extinction_moisture;
            for dead in [extinction, extinction + 0.01, 2.0 * extinction] {
                let bed = FuelBed::new(m, &dead_at(dead));
                assert_eq!(bed.no_wind_rate(), 0.0, "{} at {dead}", m.name);
                assert_eq!(bed.reaction_intensity(), 0.0, "{} at {dead}", m.name);
                // Wind and slope cannot move a fire that does not burn.
                let s = spread(&bed, 5.0, (1.0, 0.0), 0.5, (0.0, 1.0));
                assert_eq!(s, still, "{} at {dead}", m.name);
                assert_eq!(spread_wind_limited(&bed, 5.0, (1.0, 0.0), 0.5, (0.0, 1.0)), still);
                assert_eq!((s.rate_toward((1.0, 0.0)), s.backing_rate(), s.flanking_rate()), (0.0, 0.0, 0.0));
            }
            let nearly = FuelBed::new(m, &dead_at(0.95 * extinction)).no_wind_rate();
            assert!(nearly > 0.0, "{} just below extinction: {nearly}", m.name);
        }
    }

    #[test]
    fn no_wind_and_no_slope_spreads_as_a_circle() {
        let gr2 = bed(102, &Moisture::D2L2);
        // No wind speed and no slope, with and without directions given for them.
        for s in [spread(&gr2, 0.0, (0.0, 0.0), 0.0, (0.0, 0.0)), spread(&gr2, 0.0, (1.0, 0.0), 0.0, (0.0, 1.0))] {
            assert_eq!(s.head_rate, gr2.no_wind_rate());
            assert_eq!(s.heading, (0.0, 0.0));
            assert_eq!((s.eccentricity, s.length_to_width, s.effective_wind_mph), (0.0, 1.0, 0.0));
            for step in 0..16 {
                let angle = f64::from(step) * std::f64::consts::PI / 8.0;
                assert_eq!(s.rate_toward((angle.cos(), angle.sin())), s.head_rate);
            }
            assert_eq!((s.backing_rate(), s.flanking_rate()), (s.head_rate, s.head_rate));
        }
    }

    #[test]
    fn rate_toward_follows_the_ellipse_from_the_ignition_point() {
        let s = behave_run(&bed(124, &Moisture::D2L2), 0.5, 5.0, 60.0, 0.30, 0.0);
        let (hx, hy) = s.heading;
        assert_close(hx.hypot(hy), 1.0, 1e-12);
        assert_close(s.rate_toward(s.heading), s.head_rate, 1e-12);
        assert_close(s.rate_toward((-hx, -hy)), s.backing_rate(), 1e-12);
        // At right angles to the heading, either side, the rate from the ignition point is head·(1 − e).
        let side = s.rate_toward((hy, -hx));
        assert_close(side, s.head_rate * (1.0 - s.eccentricity), 1e-12);
        assert_close(s.rate_toward((-hy, hx)), side, 1e-12);
        // Behave's flanking rate is the ellipse's semi-minor axis per minute, the geometric mean of head
        // and backing rates. The ellipse is widest ahead of the ignition point, so it exceeds `side`.
        assert_close(s.flanking_rate(), (s.head_rate * s.backing_rate()).sqrt(), 1e-12);
        assert!(s.backing_rate() < side && side < s.flanking_rate() && s.flanking_rate() < s.head_rate);
        // Halfway round, the rate lies between the two ends.
        let quarter = s.rate_toward((hx + hy, hy - hx));
        assert!(side < quarter && quarter < s.head_rate);
    }

    #[test]
    fn wind_and_slope_add_as_vectors() {
        let gs2 = bed(122, &Moisture::D2L2);
        let (r0, wind, tan_slope) = (gs2.no_wind_rate(), 3.0, 0.4);
        let (east, north, south) = ((1.0, 0.0), (0.0, 1.0), (0.0, -1.0));
        let (phi_w, phi_s) = (gs2.wind_factor(wind), gs2.slope_factor(tan_slope));
        assert!(phi_w > phi_s && phi_s > 0.0, "wind is the stronger push here: {phi_w} against {phi_s}");

        let wind_only = spread(&gs2, wind, east, 0.0, north);
        assert_close(wind_only.head_rate, r0 * (1.0 + phi_w), 1e-12);
        assert_eq!(wind_only.heading, east);
        assert_close(wind_only.effective_wind_mph, wind / MPH, 1e-9);

        let slope_only = spread(&gs2, 0.0, east, tan_slope, north);
        assert_close(slope_only.head_rate, r0 * (1.0 + phi_s), 1e-12);
        assert_eq!(slope_only.heading, north);
        assert!(slope_only.effective_wind_mph > 0.0 && slope_only.length_to_width > 1.0, "a slope acts like a wind");

        let together = spread(&gs2, wind, north, tan_slope, north);
        assert_close(together.head_rate, r0 * (1.0 + phi_w + phi_s), 1e-12);
        assert_eq!(together.heading, north);

        let across = spread(&gs2, wind, east, tan_slope, north);
        assert_close(across.head_rate, r0 * (1.0 + phi_w.hypot(phi_s)), 1e-12);
        assert_close(across.heading.1 / across.heading.0, phi_s / phi_w, 1e-12);

        let against = spread(&gs2, wind, south, tan_slope, north);
        assert_close(against.head_rate, r0 * (1.0 + phi_w - phi_s), 1e-12);
        assert_eq!(against.heading, south);
        assert!(against.effective_wind_mph < wind_only.effective_wind_mph);
    }

    #[test]
    fn directions_are_scaled_to_unit_length() {
        let gs4 = bed(124, &Moisture::D2L2);
        let s = spread(&gs4, 2.0, (0.6, 0.8), 0.3, (0.0, 1.0));
        let scaled = spread(&gs4, 2.0, (6.0, 8.0), 0.3, (0.0, 250.0));
        assert_close(scaled.head_rate, s.head_rate, 1e-12);
        assert_close(scaled.heading.0, s.heading.0, 1e-12);
        assert_close(scaled.heading.1, s.heading.1, 1e-12);
        assert_close(s.rate_toward((3.0, -4.0)), s.rate_toward((0.6, -0.8)), 1e-12);
        assert_eq!(unit((0.0, -2.0)), (0.0, -1.0));
        // A zero or non-finite direction switches that push off.
        let no_wind = spread(&gs4, 0.0, (0.6, 0.8), 0.3, (0.0, 1.0));
        for nowhere in [(0.0, 0.0), (f64::NAN, 1.0), (f64::INFINITY, 0.0)] {
            assert_eq!(unit(nowhere), (0.0, 0.0));
            assert_eq!(spread(&gs4, 2.0, nowhere, 0.3, (0.0, 1.0)), no_wind);
        }
        let no_slope = spread(&gs4, 2.0, (0.6, 0.8), 0.0, (0.0, 1.0));
        assert_eq!(spread(&gs4, 2.0, (0.6, 0.8), 0.3, (0.0, 0.0)), no_slope);
    }

    #[test]
    fn wind_factor_grows_faster_than_linearly_with_wind() {
        for m in fuel_models() {
            let bed = FuelBed::new(m, &Moisture::D2L2);
            let (one, two, four) = (bed.wind_factor(1.0), bed.wind_factor(2.0), bed.wind_factor(4.0));
            assert!(one > 0.0 && two > 2.0 * one && four > 2.0 * two, "{}: {one} {two} {four}", m.name);
            // A power law: doubling the wind multiplies the factor by the same amount each time.
            assert_close(four / two, two / one, 1e-9);
            assert_eq!(bed.wind_factor(0.0), 0.0);
            assert_eq!(bed.wind_factor(-1.0), 0.0);
        }
    }

    #[test]
    fn slope_factor_grows_with_the_square_of_the_slope() {
        let tl3 = bed(183, &Moisture::D2L2);
        assert_eq!(tl3.slope_factor(0.0), 0.0);
        assert_close(tl3.slope_factor(0.6) / tl3.slope_factor(0.3), 4.0, 1e-12);
        assert_eq!(tl3.slope_factor(-0.3), tl3.slope_factor(0.3));
        // φ_s = 5.275·β^−0.3·tan², with TL3's packing ratio β: 5.5 tons/acre in a 0.3 ft bed of 32 lb/ft³
        // particles.
        let packing = 5.5 * LB_FT2_PER_TON_ACRE / (0.3 * 32.0);
        assert_close(tl3.slope_factor(0.3), 5.275 * packing.powf(-0.3) * 0.09, 1e-12);
    }

    #[test]
    fn slope_factor_is_capped_as_in_behave_when_the_fuel_barely_burns() {
        // TL1 a hair below its 30 % extinction moisture: I_R is about 7 BTU/ft²/min, so Behave's cap of
        // 0.9·I_R is about 6, below the uncapped factor of 13 on a 45° slope.
        let damp = bed(181, &dead_at(0.299));
        let cap = 0.9 * damp.reaction_intensity();
        assert!(cap > 1.0 && cap < 10.0, "{cap}");
        assert!(damp.slope_factor(0.3) < cap);
        assert_eq!(damp.slope_factor(1.0), cap);
        assert_eq!(damp.slope_factor(2.0), cap);
        // The same fuel dry is nowhere near its cap.
        let dry = bed(181, &Moisture::D2L2);
        assert_close(dry.slope_factor(2.0) / dry.slope_factor(1.0), 4.0, 1e-12);
    }

    #[test]
    fn dynamic_models_move_herbaceous_load_to_dead_as_it_cures() {
        assert_eq!(cured_fraction(0.29), 1.0);
        assert_close(cured_fraction(0.30), 1.0, 1e-12);
        assert_close(cured_fraction(0.75), 0.5005, 1e-12);
        assert_close(cured_fraction(1.20), 0.001, 1e-12);
        assert_eq!(cured_fraction(1.21), 0.0);

        let gr2 = fuel_model(102).unwrap();
        let at = |herb: f64| Moisture { live_herb: herb, ..Moisture::D2L2 };
        let rate = |model: &FuelModel, herb: f64| FuelBed::new(model, &at(herb)).no_wind_rate();
        // Once everything has cured, the live herbaceous moisture has nothing left to act on.
        assert_eq!(rate(gr2, 0.10), rate(gr2, 0.29));
        // The greener the grass, the slower the fire.
        let rates = [0.29, 0.60, 0.90, 1.20, 1.50].map(|herb| rate(gr2, herb));
        assert!(rates.windows(2).all(|pair| pair[0] > pair[1]) && rates[4] > 0.0, "{rates:?}");
        // A static copy of the model never cures: the same while fully green, slower once the dynamic
        // model has moved load to dead.
        let static_gr2 = FuelModel { dynamic: false, ..gr2.clone() };
        assert_eq!(rate(&static_gr2, 1.50), rate(gr2, 1.50));
        assert!(rate(&static_gr2, 0.60) < rate(gr2, 0.60));

        // Live moisture of extinction: none without live fuel (TL3); the dead value when the live fuel
        // has all cured (GR2 at 20 %) or there is too little fine dead fuel to dry it (GR2 fully green).
        assert_eq!(bed(183, &Moisture::D2L2).live_extinction_moisture(), 0.0);
        assert_eq!(FuelBed::new(gr2, &at(0.20)).live_extinction_moisture(), gr2.extinction_moisture);
        assert_eq!(FuelBed::new(gr2, &at(1.50)).live_extinction_moisture(), gr2.extinction_moisture);
        assert!(FuelBed::new(gr2, &at(0.60)).live_extinction_moisture() > 1.0);
    }

    #[test]
    fn a_bed_of_live_fuel_alone_has_nothing_to_dry_it_and_does_not_burn() {
        let sh5 = fuel_model(145).unwrap();
        let live_only = FuelModel { load_1h: 0.0, load_10h: 0.0, load_100h: 0.0, ..sh5.clone() };
        let bed = FuelBed::new(&live_only, &Moisture::D2L2);
        assert_eq!(bed.live_extinction_moisture(), sh5.extinction_moisture);
        assert_eq!(bed.characteristic_moisture(), (0.0, 0.90));
        assert_eq!(bed.characteristic_sav(), 1600.0);
        assert_eq!(bed.no_wind_rate(), 0.0);
    }

    #[test]
    fn the_sav_of_a_class_without_load_changes_nothing() {
        // Sources disagree on the SAV of empty classes (Behave 1500–1800, ELMFIRE 9999, others 0). FM1 and
        // TL3 have no live fuel, SH5 no herbaceous fuel. 10 is coarser than the coarsest size class.
        for code in [1, 183, 145] {
            let model = fuel_model(code).unwrap();
            let reference = FuelBed::new(model, &Moisture::D2L2);
            for sav in [9999.0, 10.0, 0.0] {
                let mut other = model.clone();
                other.sav_live_herb = sav;
                if model.load_live_woody == 0.0 {
                    other.sav_live_woody = sav;
                }
                let bed = FuelBed::new(&other, &Moisture::D2L2);
                assert_eq!(bed.no_wind_rate(), reference.no_wind_rate(), "{} with {sav}", model.name);
                assert_eq!(bed.wind_factor(3.0), reference.wind_factor(3.0), "{} with {sav}", model.name);
                assert_eq!(bed.slope_factor(0.5), reference.slope_factor(0.5), "{} with {sav}", model.name);
            }
        }
    }

    #[test]
    fn degenerate_fuel_models_give_zero_not_nan() {
        let fm1 = fuel_model(1).unwrap();
        let inert = [
            FuelModel { load_1h: 0.0, ..fm1.clone() },
            FuelModel { depth_ft: 0.0, ..fm1.clone() },
            FuelModel { extinction_moisture: 0.0, ..fm1.clone() },
            // Too little fuel to register: its surface area is below Behave's zero threshold.
            FuelModel { load_1h: 1.0e-10, ..fm1.clone() },
        ];
        for model in &inert {
            let bed = FuelBed::new(model, &Moisture::D2L2);
            assert_eq!((bed.no_wind_rate(), bed.reaction_intensity(), bed.characteristic_sav()), (0.0, 0.0, 0.0));
            assert_eq!((bed.wind_factor(3.0), bed.slope_factor(0.5)), (0.0, 0.0));
            assert_eq!(bed.depth_ft(), model.depth_ft);
            assert_eq!(spread(&bed, 3.0, (1.0, 0.0), 0.5, (0.0, 1.0)).head_rate, 0.0);
        }
        // A wisp of fuel in a deep bed burns on paper (I_R > 0) but has no heat sink to speak of.
        let wisp = FuelBed::new(&FuelModel { load_1h: 2.0e-9, depth_ft: 10.0, ..fm1.clone() }, &Moisture::D2L2);
        assert!(wisp.reaction_intensity() > 0.0);
        assert_eq!(wisp.no_wind_rate(), 0.0);
        assert_eq!(spread(&wisp, 3.0, (1.0, 0.0), 0.5, (0.0, 1.0)).head_rate, 0.0);
    }

    #[test]
    fn grass_runs_an_order_of_magnitude_faster_than_timber_litter() {
        let (gr2, tl3) = (bed(102, &Moisture::D2L2), bed(183, &Moisture::D2L2));
        assert!(gr2.no_wind_rate() > 5.0 * tl3.no_wind_rate());
        let head = |bed: &FuelBed| spread(bed, 2.0, (1.0, 0.0), 0.0, (0.0, 0.0)).head_rate;
        assert!(head(&gr2) > 15.0 * head(&tl3), "under a 2 m/s midflame wind");
    }

    #[test]
    fn wind_adjustment_factor_sheltered_and_unsheltered() {
        // Sheltered: Behave's GS4 scenario, where crowns fill 0.5·0.5/3 of the space under a 30 ft canopy.
        // The head rates of the `behave_…` tests depend on this value.
        let sheltered = wind_adjustment_factor(2.1, 0.5, 30.0, 0.5);
        assert_close(sheltered, 0.555 / ((0.25_f64 / 3.0 * 30.0).sqrt() * (30.8_f64 / 3.9).ln()), 1e-12);
        assert_close(sheltered, 0.169855, 1e-6);
        assert_eq!(wind_adjustment_factor(0.2, 0.5, 30.0, 0.5), sheltered, "fuel depth plays no part under a canopy");
        assert!(wind_adjustment_factor(2.1, 0.9, 30.0, 0.5) < sheltered, "a denser canopy shelters more");

        // Unsheltered: a logarithmic wind profile over the fuel bed; deeper fuel reaches further up into it.
        let open = wind_adjustment_factor(1.0, 0.0, 0.0, 0.0);
        assert_close(open, 1.83 / (20.36_f64 / 0.13).ln(), 1e-12);
        assert_close(open, 0.362104, 1e-6);
        assert_close(wind_adjustment_factor(6.0, 0.0, 0.0, 0.0), 0.546799, 1e-6);
        // A thin canopy (crown fill 0.2·0.5/3, below 0.05) or a low one (under 6 ft) does not shelter.
        assert_eq!(wind_adjustment_factor(1.0, 0.2, 30.0, 0.5), open);
        assert_eq!(wind_adjustment_factor(1.0, 0.5, 5.0, 0.5), open);
        assert_eq!(wind_adjustment_factor(0.0, 0.0, 0.0, 0.0), 0.0, "no fuel bed, no midflame wind");
    }

    #[test]
    fn value_types_are_plain_data() {
        let moisture = Moisture::D2L2;
        let copy = moisture;
        assert_eq!(copy, moisture);
        assert!(format!("{moisture:?}").contains("dead_1h"));

        let model = fuel_model(102).unwrap().clone();
        assert_eq!(&model, fuel_model(102).unwrap());
        assert!(format!("{model:?}").contains("GR2"));

        let bed = FuelBed::new(&model, &moisture);
        let twin = bed.clone();
        assert_eq!(twin.no_wind_rate(), bed.no_wind_rate());
        assert!(format!("{bed:?}").contains("reaction_intensity"));

        let s = spread(&bed, 2.0, (1.0, 0.0), 0.0, (0.0, 0.0));
        let copy = s;
        assert_eq!(copy, s);
        assert!(format!("{s:?}").contains("head_rate"));
    }
}
