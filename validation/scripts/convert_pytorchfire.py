#!/usr/bin/env python3
"""Convert the PyTorchFire six-fire HDF5 pack into canonical scenarios.

See validation/FORMATS.md for the layout this emits. For each fire in
`validation/data/dataset.hdf5` this writes
`validation/data/scenarios/<fire>/{scenario,config,truth}.json`.

Times (format 3, E77). The pack gives one mask per date. Checked against
FEDS, the mask for date D is the fire at about 10:00 UTC on D+1: all the
night satellite pass that closes local day D had seen (E67). So `t0` is
the first date plus `CLOCK_SHIFT_H`, and the window that opens at mask k
gets the pack's daily wind for pack day k+1, the UTC day that holds most
of it. Format 2 put `t0` at 00:00 UTC of the first date and gave window k
pack day k's wind; `restamp_pack.py` moved the files already on disk and
writes the same scenario and truth this does.

A scenario directory that already has a `scenario.json` is not written
over without `--force`: the weather, station and FEDS files beside it are
keyed to its `t0`, and its variants are built from it.

Run with the venv python:

    validation/.venv/bin/python validation/scripts/convert_pytorchfire.py [--out DIR] [--force]
"""

import datetime as dt
import json
import math
import subprocess
import sys
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = DATA / "scenarios"

STEPS_PER_DAY = 50  # follows the papers published on this dataset
FORMAT_VERSION = 3  # v3: times on the satellite's clock (v2: wind "from_deg" replaced v1 "dir_deg")
CLOCK_SHIFT_H = 34  # the pack's mask for date D is the fire at about 10:00 UTC on D+1 (E67)
WIND_DAY_SHIFT = 1  # so window k, opening 10:00 UTC on pack day k+1, takes that day's wind
ISO = "%Y-%m-%dT%H:%M:%SZ"
# Observations kept where the pack's record cannot be trusted to its end (TEST_PLAN v3.30; trim_pack.py).
KEEP = {"Bear_2020": 15}
KEEP_WHY = {"Bear_2020": "the pack's masks stop growing after 2 September 2020 while the fire (the North Complex) "
                         "did not (validation E67); TEST_PLAN v3.30"}

# FBFM40 fuel model code -> (cella fuel class name, veg_factor).
# Grouped by the standard Scott & Burgan families; factors are a first-guess
# relative flammability ordering (grass fastest, timber litter slowest).
# These are DECLARED DEFAULTS under test, not calibrated values — see
# validation/TEST_PLAN.md for how calibration is allowed to change them.
FBFM40_GROUPS = [
    (range(101, 110), "Grass", 1.2),       # GR1-GR9
    (range(121, 125), "GrassShrub", 1.0),  # GS1-GS4
    (range(141, 150), "Shrub", 0.9),       # SH1-SH9
    (range(161, 166), "TimberUnder", 0.8), # TU1-TU5
    (range(181, 190), "TimberLitter", 0.5),# TL1-TL9
    (range(201, 205), "Slash", 0.7),       # SB1-SB4
]
# 91-99: urban, snow/ice, agriculture, water, barren -> unburnable.


def git_hash() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


def wind_to_speed_from(u: float, v: float) -> tuple[float, float]:
    """ERA5 u (eastward) / v (northward) -> (speed m/s, from-bearing degrees).

    cella uses the weather-report convention: the compass bearing the wind
    blows FROM, 0 deg = north, clockwise (raster row 0 is the northern edge,
    which the model assumes). The wind blows toward (u, v), so it comes from
    (-u, -v): bearing = atan2(-u, -v) measured from north.
    """
    speed = math.hypot(u, v)
    from_deg = math.degrees(math.atan2(-u, -v)) % 360.0
    return speed, from_deg


def convert_fire(f: h5py.File, name: str, out_root: Path) -> None:
    g = f[name]
    h, w = int(g.attrs["height"]), int(g.attrs["width"])
    fuel_codes = g["230FBFM40"][()]
    elevation = g["ELEV2020"][()].astype(np.float32)
    all_dates = sorted(g["fire"].keys())  # chronological
    dates = all_dates[:KEEP.get(name, len(all_dates))]
    t0 = dt.datetime.fromisoformat(dates[0])
    hours = [ (dt.datetime.fromisoformat(d) - t0).total_seconds() / 3600.0 for d in dates ]

    # Arrival field: first observation time each cell shows burned; -1 never.
    arrival = np.full((h, w), -1.0)
    for d, hrs in zip(reversed(dates), reversed(hours)):
        burned = g["fire"][d][()] > 0
        arrival[burned] = hrs  # earlier dates overwrite later ones

    # Initial cell types: fuel class name, Inactive for unburnable, and the
    # t0 observation as the Burning ignition set (never later truth).
    names = np.full((h, w), "Inactive", dtype=object)
    for rng, cls, _ in FBFM40_GROUPS:
        names[np.isin(fuel_codes, list(rng))] = cls
    day0 = g["fire"][dates[0]][()] > 0
    names[day0] = "Burning"

    # The pack's daily wind, one entry per date, as format 2 wrote it.
    # (Over every date of the pack, kept or not: the last kept window still takes the next day's wind.)
    pack_wind = []
    for d in all_dates:
        hrs = (dt.datetime.fromisoformat(d) - t0).total_seconds() / 3600.0
        u = float(np.nanmean(g["u_component_of_wind_10m"][d][()]))
        v = float(np.nanmean(g["v_component_of_wind_10m"][d][()]))
        speed, from_deg = wind_to_speed_from(u, v)
        pack_wind.append({"hours": hrs, "speed_ms": round(speed, 3), "from_deg": round(from_deg, 2)})
    # The schedule: window k has the wind of pack day k+1 (the last keeps the last day's).
    last = len(pack_wind) - 1
    wind = [{**w, "speed_ms": pack_wind[min(i + WIND_DAY_SHIFT, last)]["speed_ms"],
             "from_deg": pack_wind[min(i + WIND_DAY_SHIFT, last)]["from_deg"]}
            for i, w in enumerate(pack_wind)][:len(dates)]
    t0_real = (t0 + dt.timedelta(hours=CLOCK_SHIFT_H)).strftime(ISO)

    scenario = {
        "format_version": FORMAT_VERSION,
        "id": name,
        "grid": {
            "width": w, "height": h,
            "cell_size_m": float(g.attrs["resolution"]),
            "crs": str(g.attrs["crs"]),
            "origin": [float(x) for x in g.attrs["bounds_in_3310"][:2]],
        },
        "t0_utc": t0_real,
        "clock": {
            "shift_h": float(CLOCK_SHIFT_H),
            "pack_t0_utc": t0.strftime(ISO),
            "what": "the pack's mask for date D is the fire at about 10:00 UTC on D+1 (the night satellite pass "
                    "that closes local day D); every time in this scenario is real UTC to within the 12 h "
                    "between passes",
            "wind_day_shift": WIND_DAY_SHIFT,
            "wind": "entry k carries the pack's daily value for pack day k+1 (00-24 UTC of the date of the mask "
                    "that closes window k); the last entry keeps the last pack day's",
            "pack_wind": pack_wind,
            "evidence": "validation/experiments/70-e67-clock-and-weather.md (FEDS audit: detections a median "
                        "33.5-35.1 h after the pack's stamps on all six fires) and 80-e77-restamp.md",
            "stamped_by": "validation/scripts/convert_pytorchfire.py",
        },
        **({"trimmed": {"observations_kept": len(dates), "observations_dropped": len(all_dates) - len(dates),
                        "why": KEEP_WHY[name], "by": "validation/scripts/convert_pytorchfire.py"}}
           if len(dates) < len(all_dates) else {}),
        "provenance": {
            "source": "PyTorchFire six-fire pack (dataset.hdf5)",
            "source_url": "https://github.com/mzhen77/neural-ca-wildfire",
            "license": "CC-BY-4.0",
            "retrieved": "2026-08-14",
            "converter": "validation/scripts/convert_pytorchfire.py",
            "converter_git": git_hash(),
            "simplifications": [
                "wind = domain-mean ERA5 u/v per day (per-cell field discarded)",
                "FBFM40 codes grouped into 6 named classes with first-guess veg_factors",
                "canopy cover / LAI layers unused (density left uniform)",
                "arrival quantized to daily observation times",
            ],
            # TEST_PLAN.md §2.1: a weather feed is only comparable once its
            # convention, units, height and averaging are written down.
            "weather": {
                "source": "ERA5 reanalysis as packaged in the six-fire HDF5",
                "variables": "u/v 10 m wind (m/s), 2 m temperature (K), total precipitation (m)",
                "wind_height_m": 10.0,
                "native_resolution": "~31 km grid, one value per day",
                "averaging": "domain mean of u and v per day, then hypot -> speed "
                             "(vector mean; a swinging wind averages toward calm)",
                "source_direction_convention": "u eastward / v northward components",
                "conversion": "from_deg = degrees(atan2(-u, -v)) mod 360, clockwise from north",
                "grid_orientation_check": "LANDFIRE aspect vs elevation gradient, cos +0.96 "
                                          "for row 0 = north on all six fires (2026-09-01)",
            },
        },
        "wind": wind,
        "steps_per_hour": STEPS_PER_DAY / 24.0,
    }

    config = {
        "dim": "2d",
        "width": w,
        "height": h,
        "history_limit": 0,
        "initial": names.ravel().tolist(),
        "rule": {"subrules": []},
        "model": {"wildfire": {
            "params": {
                "seed": 0,  # harness overrides per ensemble member
                "p0": 0.58,
                "fuels": [{"name": cls, "veg_factor": vf} for _, cls, vf in FBFM40_GROUPS],
                # The pack's first day, as format 2 had it. The harness replaces it with the schedule's
                # first entry before the first step, so it is never read; kept so config.json did not change.
                "wind_speed": pack_wind[0]["speed_ms"],
                "wind_from_deg": pack_wind[0]["from_deg"],
                "c1": 0.045,
                "c2": 0.131,
                "slope_a": 0.078,
                "cell_size": float(g.attrs["resolution"]),
                "burn_duration": 5,
                "spotting": None,
            },
            "env": {"density": [], "elevation": elevation.ravel().tolist()},
        }},
    }

    truth = {
        "format_version": FORMAT_VERSION,
        "t0_utc": t0_real,
        "time_unit": "hours_since_t0",
        "observed_at": hours,
        "arrival_hours": arrival.ravel().tolist(),
        "spatial_accuracy_m": 375.0,
        "accuracy_note": "VIIRS-derived daily cumulative masks; arrival quantized to observation days",
    }

    out = out_root / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "scenario.json").write_text(json.dumps(scenario, indent=1))
    (out / "config.json").write_text(json.dumps(config))
    (out / "truth.json").write_text(json.dumps(truth))
    burned_final = int((arrival >= 0).sum())
    print(f"{name}: {w}x{h}, {len(dates)} observations over {hours[-1]:.0f}h, "
          f"ignition {int(day0.sum())} -> final {burned_final} burned cells")


def main() -> None:
    out_root = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else OUT
    with h5py.File(DATA / "dataset.hdf5", "r") as f:
        there = [name for name in f.keys() if (out_root / name / "scenario.json").exists()]
        if there and "--force" not in sys.argv:
            sys.exit(f"{out_root} already holds {', '.join(there)}: the weather, station and FEDS files beside "
                     "a scenario are keyed to its t0. Give --out DIR for a fresh copy, or --force to write over.")
        for name in f.keys():
            convert_fire(f, name, out_root)


if __name__ == "__main__":
    main()
