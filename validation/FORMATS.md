# Validation Data Formats (current version: v2)

A *scenario* is one fire, packaged as a folder of JSON files. Data sources
differ a lot (daily satellite masks, 3-hourly isochrone shapefiles, hourly
GOES perimeters, timestamped point observations), so each one is converted
into **one canonical scenario layout**. The harness, the metrics, and the
calibration loop then never need source-specific code: converters absorb
the mess, and everything downstream reads exactly this.

```
validation/data/scenarios/<scenario-id>/
├── scenario.json        # identity, provenance, grid, time base, wind
├── config.json          # cella input: a normal CellaConfig (2d + wildfire model)
├── truth.json           # observed fire arrival, on the same grid
├── station_hourly.json  # optional: hourly station weather (wind_station.py)
└── containment.json     # optional: ICS-209 percent contained (experiments)
```

The first three files are required; the harness reads only those.
`<scenario-id>` is `<fire>_<year>` (e.g. `Bear_2020`, `Dogrib_2001`).
The two optional files are described at the end of this page.

## Design decisions, and why

**Arrival time is the one canonical truth representation.** Sources publish
different things (cumulative daily masks, isochrone polygons, point
observations), but all of them are views of the same underlying field: *when
did each cell start burning*. We store that directly — one number per cell —
because every other view derives from it:

- burned mask at observation time `t`  =  `arrival <= t`
- burned area curve  =  count of `arrival <= t` per `t`
- arrival-time error  =  compare the field itself

Converting masks → arrival loses nothing (arrival = first time a mask shows
the cell burned); converting arrival → masks is one comparison. The reverse
choice (masks as canonical) would forever lock metrics to the coarsest
source's cadence.

**Truth carries its own accuracy statement.** GOES perimeters have ±1 km
edges; VIIRS-based masks ~375 m; NIST point interpolation varies locally. A
score is meaningless without knowing the truth's own error, so
`truth.json` must say what its `spatial_accuracy_m` is and where it came
from, and the harness prints it next to every score table.

**Provenance is mandatory.** `scenario.json` records the source dataset,
URL, license, retrieval date, converter script + git hash, and every
simplification the conversion made (e.g. "wind = domain-mean of ERA5 u/v").
The goal of validation is the *best answer*, not a good-looking one — a
result nobody can trace to its inputs is not an answer.

**Weather provenance is mandatory too.** Every weather-driven comparison
depends on how the wind was measured, averaged and oriented, and a wrong
convention looks exactly like a bad model in a score table
([TEST_PLAN.md §2.1](TEST_PLAN.md)). So `provenance.weather` records, for
each source: the variables and their height (10 m, 20 ft, mid-flame),
units, native time and space resolution, how the converter averaged them,
the direction convention of the source and the conversion applied, and
how the grid's north-up orientation was verified. A scenario without it
is not ready to be scored against anything.

**Time is hours since `t0`, as f64.** Daily sources use multiples of 24;
sub-daily sources need no schema change. `t0` is an ISO-8601 UTC timestamp in
`scenario.json`, and it is a real time: what the first observation shows
is the fire at `t0`, to within what the source can resolve (format 3; see
"The six-fire pack's clock" below).

**Everything is flat row-major arrays in JSON.** Matches cella's own config
format, needs no geospatial libraries to read, diffs cleanly, and the files
are gitignored so size is a non-issue. Compression can come later without a
schema change.

## `scenario.json`

```jsonc
{
  "format_version": 3,
  "id": "Bear_2020",
  "grid": { "width": 748, "height": 619, "cell_size_m": 30.0,
            "crs": "EPSG:3310",          // projected coordinate system of the source
            "origin": [-99441.97, 196407.05] },  // x, y of the source's bounding-box corner in that CRS
  "t0_utc": "2020-08-20T10:00:00Z",       // real UTC of the first observation (format 3)
  // Format 3 only, and required there: how the times were put on the real clock.
  "clock": {
    "shift_h": 34.0,                       // hours t0 stands after the source's own stamp
    "pack_t0_utc": "2020-08-19T00:00:00Z", // the source's stamp for the first observation
    "what": "...",                         // what an observation's time means, in words
    "wind_day_shift": 1,                   // wind entry k carries the source's daily value for day k + this
    "wind": "...",
    "pack_wind": [ { "hours": 0.0, "speed_ms": 0.967, "from_deg": 197.63 }, ... ],  // the daily wind as format 2 had it
    "evidence": "...",                     // the experiment write-ups the shift rests on
    "restamped_by": "validation/scripts/restamp_pack.py"   // or "stamped_by": the converter
  },
  "provenance": {
    "source": "PyTorchFire six-fire pack (dataset.hdf5)",
    "source_url": "https://github.com/mzhen77/neural-ca-wildfire",
    "license": "CC-BY-4.0",
    "retrieved": "2026-08-14",
    "converter": "validation/scripts/convert_pytorchfire.py",
    "converter_git": "<hash>",
    "simplifications": [
      "wind = domain-mean ERA5 u/v per day (per-cell field discarded)",
      "FBFM40 codes grouped into 6 named classes with first-guess veg_factors",
      "canopy cover / LAI layers unused (density left uniform)",
      "arrival quantized to daily observation times"
    ],
    // Required (TEST_PLAN §2.1): what the weather feed is and how it was
    // bent into the schedule below. Free text per key, but every key present.
    "weather": {
      "source": "ERA5 reanalysis as packaged in the six-fire HDF5",
      "variables": "u/v 10 m wind (m/s), 2 m temperature (K), total precipitation (m)",
      "wind_height_m": 10.0,
      "native_resolution": "~31 km grid, one value per day",
      "averaging": "domain mean of u and v per day, then hypot -> speed (vector mean; a swinging wind averages toward calm)",
      "source_direction_convention": "u eastward / v northward components",
      "conversion": "from_deg = degrees(atan2(-u, -v)) mod 360, clockwise from north",
      "grid_orientation_check": "LANDFIRE aspect vs elevation gradient, cos +0.96 for row 0 = north on all six fires (2026-09-01)"
    }
  },
  // Wind schedule the harness applies between observation windows:
  // from_deg = compass bearing the wind blows FROM, 0 = north, clockwise
  // (the weather-report convention; v1 files used "dir_deg" = grid angle
  // the wind blew toward, 0 = +x, and are rejected by v2 readers).
  "wind": [ { "hours": 0.0, "speed_ms": 0.967, "from_deg": 197.63 }, ... ],
  "steps_per_hour": 2.0833   // simulation ticks per hour of real time (50 per day)
}
```

`steps_per_hour` makes the tick-to-wall-clock mapping explicit and
per-scenario (the six-fire pack follows the papers' 50 ticks/day). A *tick*
is one simulation step. It is a *declared conversion constant*, not a
tuning knob: changing it is a calibration decision and goes through the
test plan.

## `config.json`

A normal cella `CellaConfig` (`"dim": "2d"`, empty `rule.subrules`, a
`model.wildfire` block, and an `initial` cell list with the ignition cells
pre-set from the observations at `t0`). The wildfire block holds `params`
(`p0`, `fuels`, `c1`, `c2`, `slope_a`, `burn_duration`, `spotting`, the
starting wind, ...) and `env` (`elevation` and an empty `density` layer).
The harness overrides `seed` per ensemble member and wind per schedule
entry; everything else in here is part of the parameter set under
evaluation. See [`WildfireParams`](../cella_lib/src/wildfire/mod.rs) for
every field.

## `truth.json`

```jsonc
{
  "format_version": 3,
  "t0_utc": "2020-08-20T10:00:00Z",      // the scenario's t0 (format 3)
  "time_unit": "hours_since_t0",
  // One observation per time the source actually observed (not interpolated):
  "observed_at": [0.0, 24.0, 48.0, ...],
  // Flat row-major, one f64 per cell:
  //   >= 0  : hours since t0 when the cell was FIRST observed burning/burned
  //   -1    : never observed burned during the record
  "arrival_hours": [ ... ],
  "spatial_accuracy_m": 375.0,
  "accuracy_note": "VIIRS-derived daily cumulative masks; arrival quantized to observation days"
}
```

Arrival values are quantized to entries of `observed_at` for mask-derived
sources (a cell first seen burned on day 3 gets 72.0, though it ignited
sometime in (48, 72]). Metrics that care (arrival-time error) must treat
this quantization as part of `spatial`/temporal accuracy — the harness's
arrival metric reports it alongside.

**The six-fire pack's clock (format 3, 2026-11-19).** The pack gives one
mask per date. Format 2 put each at 00:00 UTC of its date. Checked
against FEDS (`feds.json` below), the mask for date D is the fire as the
satellite saw it at about 10:00 UTC on D+1, the night pass that closes
local day D (experiment E67: over the detections that move the FEDS
edge, the median is 33.5 to 35.1 hours after the old stamp on all six
fires). So every format 2 time was 34 hours early, and three knobs
carried the correction for a while (`SMC_WEATHER_SHIFT_H=34`,
`SMC_WIND_SHIFT_DAYS=1`, `SMC_TRUTH_LAG_H=34`).

Since E77 the files themselves are right. `scripts/restamp_pack.py`
moved `t0` 34 hours on in every scenario and variant, gave each window
the daily wind of the pack day that covers it (the next one), and
re-keyed `weather.json`, `feds.json` and `station_hourly.json` to the
new `t0`; `convert_pytorchfire.py` now writes the same thing from the
pack. A format 3 `scenario.json` says so in its `clock` block. On a
format 3 scenario `wildfire_smc` refuses the three knobs, and refuses a
`weather.json`, `feds.json` or `station_hourly.json` that states a
different `t0`.

What did not change: the masks, the hours between them, and which
observation is hour 0. What changed in any number: nothing that the
knobs already covered (E77 checks this against the stored reports, digit
for digit). The station log is the exception: no knob ever moved it, so
station-wind rows in reports before E77 paired each window with the
station's readings of a day and a half earlier.

The pack as it was is kept, read-only, under `data/clock_v2/`
(`scenarios/` and `scenario_variants/`), and `CELLA_PACK_CLOCK=v2` in
the environment points the experiment runners there. That is how a
number from before E77 is re-made. Round 9's own scripts that apply the
34 hours themselves stop on the re-stamped pack and say so.

A converter for any new truth source must state what real time each
observation is, and check it against an independent record (TEST_PLAN
rule 6).

**A scenario ended early (`trimmed`, 2026-11-19).** `scenario.json` may
carry a `trimmed` block (`observations_kept`, `observations_dropped`,
`why`, `by`): the truth's last observations were dropped because the
record cannot be trusted there. `truth.json`'s `observed_at` and the
scenario's `wind` then hold only the kept observations, and cells that
first burn later are −1. One scenario has it: Bear 2020 ends at the
pack's mask of 2 September (15 observations of 23), after which the
pack's masks stop growing while the fire, the North Complex, did not
(E67; TEST_PLAN v3.30). `scripts/trim_pack.py` applied it and
`convert_pytorchfire.py` writes the same; the whole record is under
`data/clock_v2/`.

## What converters must and must not do

- MUST populate every field above; no optional provenance.
- MUST derive ignition (`Burning` cells in `config.json`) only from
  observations at `t0` — never from later truth.
- MUST NOT bake calibrated parameters into `config.json` silently: the
  parameters written there are the *declared defaults* under test; calibrated
  variants are produced by the calibration loop into separate,
  clearly-labelled scenario copies.
- MUST record every simplification that discards source information
  (per-cell wind → mean, severity → binary, etc.) in `simplifications`.

## Current converters

| Source | Script | Status |
|---|---|---|
| PyTorchFire six-fire HDF5 | `scripts/convert_pytorchfire.py` | working; emits v2 |
| Isochrone polygons (PT-FireSprd, GOFER, NIROPS, FIRIS) | `scripts/rasterize_isochrones.py` | planned — one shared tool; needs input-layer assembly per region before full scenarios exist |
| Dogrib `.asc` (Cell2Fire instance) | planned | inputs are drop-in; observed-perimeter truth still to be sourced (Prometheus sample data) |
| Camp Fire NIST points | planned | needs point → arrival-surface interpolation; scenario will carry large `spatial_accuracy_m` variation |

## Optional extra files

Neither file is read by the harness (`wildfire_validate`); experiment
runners use them.

**`station_hourly.json`** (written by `scripts/wind_station.py`): hourly
observed weather from the nearest NOAA ISD station.

```jsonc
{
  "format_version": 1,
  "fire": "Bear_2020",
  "t0_utc": "2020-08-20T10:00:00Z",      // the scenario's t0 when the log was written; checked by wildfire_smc
  "station": { "isd_id": "...", "name": "...", "lat": 39.494, "lon": -121.622,
               "elev_m": "...", "distance_km": 57.9, "raw_wind_coverage": 0.76 },
  "provenance": { /* same shape as scenario.json, with a weather block that
                     also carries a free-text "caveat" */ },
  // One row per hour since t0; gaps interpolated:
  "rows": [ { "hours": 0.0, "from_deg": 200.0, "speed_ms": 2.1,
              "temp_c": 39.4, "rh_pct": 28.0 }, ... ]
}
```

**`containment.json`**: the daily "percent contained" from the
ICS-209-PLUS incident reports, used by experiments E21, E42 and E49. No
committed script creates it.

```jsonc
{
  "format_version": 1,
  "fire": "Bear_2020",
  "incident_id": "...", "incident_name": "North Complex",
  "provenance": { "source": "ICS-209-PLUS ...", "license": "CC BY 4.0", ... },
  "rows": [ { "hours": -26.0, "pct_contained": 2.0, "acres": 50.65,
              "personnel": 29.0 }, ... ]   // hours are since scenario t0
}
```

## `layers.json` (optional)

Per-cell static layers at full detail, for forecasters that need more
than the six fuel classes in `config.json`. Written by
`make_fuel_variants.py prefire_lf2016`; absent from the committed
scenarios. Every array is row-major, `width * height` long, row 0 north,
like `initial`.

```jsonc
{
  "format_version": 1,
  "source": "LF 2016 Remap (2.0.0); ...",   // layer version, as in scenario.json provenance
  "width": 748, "height": 619,
  "fbfm40": [ 165, 91, ... ],               // Scott & Burgan fuel model code (91-99: cannot burn)
  "canopy_cover_pct": [ 45, 0, ... ],       // percent, 0-100
  "canopy_height_dm": [ 190, 0, ... ],      // canopy top, decimetres (LANDFIRE stores metres x 10)
  "canopy_base_height_dm": [ 6, 0, ... ]    // canopy base, decimetres
}
```

`wildfire_smc ... nulls` reads it when present and adds the spread-rate
rungs to the physics ladder (E55); without it those rungs are skipped.

## `weather.json` (optional)

Hourly weather for one fire, written beside every scenario and scenario
variant by `scripts/fetch_weather.py`: 3 km HRRR analyses and gridMET's
daily 100-hour fuel moisture. Not committed (it is under `data/`), and
not read by the fire model. Rows start 72 hours before `t0` (the
fuel-moisture spin-up) and run past the last observation: 48 hours past
it as fetched on the old clock, which is 14 hours past it on the
re-stamped files (their hours are 34 less; see "The six-fire pack's
clock" above). `t0_utc` must be the scenario's.

```jsonc
{
  "format_version": 1,
  "fire": "Bear_2020",
  "t0_utc": "2020-08-20T10:00:00Z",
  "hours": [ -106, -105, ... ],          // hours since t0, consecutive; every array below has one entry per hour
  "mean": {                            // over the scenario grid
    "from_deg": [ ... ],               // direction of the vector-mean 10 m wind, compass bearing it blows FROM
    "speed_ms": [ ... ],               // mean of the cell speeds (scalar mean), 10 m, m/s
    "speed_vector_ms": [ ... ],        // speed of the vector mean; never larger than speed_ms
    "gust_ms": [ ... ],                // HRRR surface gust, m/s
    "temp_c": [ ... ], "rh_pct": [ ... ],   // 2 m; humidity from temperature and dew point
    "fm1_pct": [ ... ], "fm10_pct": [ ... ],   // dead fuel moisture: equilibrium moisture with a 1 h / 10 h lag
    "fm100_pct": [ ... ]               // gridMET's value for the day containing the hour
  },
  "grid": {                            // the coarse grid `cells` is stored on, row 0 north
    "crs": "EPSG:3310", "cell_size_m": 3000.0, "width": 10, "height": 9,
    "upper_left": [ -102456.9, 199422.0 ],
    "scenario_upper_left_cells": [ 1.0, 1.0 ],   // the 30 m grid's upper-left corner, in coarse cells
    "scenario_cell_size_m": 30.0
  },
  "cells": {                           // per hour, a row-major list of width * height values
    "u_ms": [ [ ... ], ... ],          // wind toward grid east
    "v_ms": [ [ ... ], ... ],          // wind toward grid north
    "gust_ms": [ [ ... ], ... ]
  },
  "daily": { "day": [ "2020-08-15", ... ], "fm100": [ ... ], "fm1000": [ ... ],
             "erc": [ ... ], "vpd": [ ... ] },   // gridMET, mean over the fire's box; its day D ends at 07:00 UTC on D+1
  "hour_source": [ 0, 0, 1, ... ],     // 0 = HRRR analysis; k = k-hour forecast valid at that hour; -1 = interpolated
  "provenance": { /* retrieved, converter, and a full `weather` block (TEST_PLAN section 2.1) */ }
}
```

The wind components in `cells` are along the grid's own axes: HRRR
stores them along its Lambert grid, about 14 degrees off true north in
California, and the script turns them. The fuel moistures use one
temperature and humidity for the whole grid and no correction for sun
on the fuel; they are a first input, not a fuel-moisture model.

`wildfire_smc ... nulls` reads the file when it is present together
with `layers.json` and adds the hourly weather rungs to the physics
ladder (E56; `hourly.rs`).

## `feds.json` (optional)

A second, independent record of each fire, written beside every scenario
and scenario variant by `scripts/fetch_feds.py` (ticket DS-011): the FEDS
fire-tracking product (Chen et al. 2022; S-NPP VIIRS 375 m; Zenodo record
22921773, v1.4.1) on the scenario's own grid. Not committed. Read only by
`wildfire_smc ... nulls` with `SMC_LEAD` set, for the hot-rim forecasters
(E70). Its times are the real UTC of the satellite passes, which since
the re-stamp is the scenario's own clock too; `t0_utc` must be the
scenario's.

```jsonc
{
  "format_version": 1,
  "fire": "Ferguson_2018", "t0_utc": "2018-07-14T10:00:00Z",
  "time_unit": "hours_since_t0",       // real UTC
  "grid": { "width": 1155, "height": 1316, "cell_size_m": 30.0, "crs": "EPSG:3310", "upper_left": [ ... ] },
  "feds_fire_ids": [ 58351 ],          // the FEDS objects matched to this fire
  "steps": [                           // one per 12-hourly FEDS step, from 60 h before t0 to 60 h after the last observation
    { "index": 0, "label": "2018-07-14T00:00:00", "ampm": "AM",   // FEDS's own local-solar half-day label
      "utc": "2018-07-14T10:02:00Z", "hours": 0.03,               // median real time of the step's detections
      "utc_source": "pixels",          // or "nominal": no detection in the grid, the fire's usual offset used
      "area_km2_in_grid": 0.6, "fireline_cells": 41, "newpix_in_grid": 7, ... }
  ],
  "arrival_step": [ ... ],             // per cell, row-major: first step whose perimeter holds the cell centre, -1 if none
  "arrival_hours": [ ... ],            // that step's hours; steps before t0 clamped to 0.0; same mask rule as truth.json
  "fireline_steps": [ { "step": 3, "cells": [ ... ] } ],          // cells the active fire line passes through, per step
  "newfirepix": [ { "step": 3, "cells": [ ... ], "frp_mw": [ ... ], "hours": [ ... ] } ],   // new detections, per step
  "provenance": { /* source, version, retrieved, method, known error, the datum shift used and its measured error */ }
}
```

Known error, from the product's own paper: perimeters are a 1 km alpha
hull with a 187.5 m buffer, so unburned islands count as burned and the
active line lies on that hull, not on `truth.json`'s edge. `--compare`
prints the comparison with `truth.json` that E67 reports.

## `data/feds_fires/` (the out-of-sample fire set)

About a hundred large western-US fires from the same FEDS archive,
written by `scripts/fetch_feds_fires.py` (ticket DS-018) for forecasters
that need only burned masks. Not committed. No fuel, terrain or weather:
one file per fire, on a 125 m grid in the archive's own equal-area
projection (EPSG:9311), row 0 north.

- `index.json`: the selection rule (2016-2021, lon -125..-102, lat 31..49,
  final area 50-3,000 km2, at least 12 half-day steps and 8 with new
  detections; 100 drawn from the 346 that qualify, stratified by year,
  seed 0), one row for every qualifying fire (`key`, `fire_id`, `year`,
  `final_km2`, `sampled`, `campaign_fire`, `file`, `anomalies`, ...), and
  the caveats found while building it.
- `<year>_<fireID>.npz`: `arrival_step` (int16, height x width: the first
  12-hourly step whose perimeter holds the cell centre, -1 if never);
  `step_hours` (real UTC hours since `t0_utc`, 00:00 UTC of the first
  step's date), `step_nominal` (true where a step had no detection and
  its time is the fire's usual offset), `step_label`, `step_ampm`,
  `step_area_km2`, `step_newpixels`; the new fire pixels (`pix_step`,
  `pix_cell`, `pix_frp`, `pix_hours`); the active fire line
  (`fireline_step`, `fireline_cell`); and the grid (`upper_left`,
  `cell_m`, `crs`, `shape`).

The six campaign fires are in the set too, flagged `campaign_fire` and
outside the hundred. Things that bear on a forecasting test, from
`report.md` beside the data: perimeters are 1 km alpha hulls; a pass
with no detection repeats the perimeter, so a fire grows on about half
its steps and the next clear pass shows several half-days at once; three
fires in four absorbed another FEDS object, carried as separate polygons
from the start; every record ends with 7-9 unchanged half-days.

## `external_benchmarks.json`

`validation/external_benchmarks.json` (committed) is the registry of
published results from other wildfire spread models, cellular automaton
or not, that results tables print beside ours. One row per result:

```jsonc
{
  "id": "zhenirovskyy2026-event-mean",    // stable key
  "model": "...", "family": "...",        // family: cellular automaton, level set,
                                          // vector, coupled fire-atmosphere, neural, statistical
  "paper": "...", "url": "...",
  "same_fires_as_ours": true,             // false: different fires, context only
  "table_label": "...",                   // optional; same-fire rows only: the column header
                                          // `r8_common.published_block` prints, protocol label included
  "context": "...",                       // optional; other-fire rows only: the one-line sentence
                                          // printed under the table
  "metric": "IoU, cumulative burned mask, ...",
  "values": { "Bear_2020": 0.74, ... },   // per fire, or {"mean": ...} for a multi-fire mean
  "horizon": "...",
  "protocol": {                           // what makes the number like or unlike ours
    "fit": "in-sample | held out | untuned, and how",
    "area": "free-running | area given",
    "assimilation": "...", "wind": "...", "truth": "...",
    "nulls_reported": "which dumb forecasters the paper itself scores, if any"
  },
  "caveats": [ "..." ],
  "verified": "full text read <date> | abstract only | second-hand via <source>"
}
```

The file's top-level `not_found` list names papers that were looked for
and gave no usable number (paywalled, or scores shown only as curves),
with what was tried, so the search is not repeated.

Rules for using it (TEST_PLAN section 4): a published number goes in the
same table as ours only when the fire and the metric match, and always
with its `fit` label, so an in-sample fit is never read as a forecast.
Anything else goes in a separate context block. A number we produced by
running someone else's model ourselves is a measurement, not a registry
row.

## Changelog

- **v2 (2026-09-01):** wind entries carry `from_deg` — the compass bearing
  the wind blows *from*, 0° = north, clockwise (weather-report convention),
  matching `WildfireParams::wind_from_deg`. v1 used `dir_deg`, the grid
  angle the wind blew *toward* (0° = +x, 90° = +y). Convert with
  `from = (dir − 90) mod 360`. Readers reject v1 files rather than guess.
- **v1 (2026-08-14):** initial layout.
