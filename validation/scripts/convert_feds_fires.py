#!/usr/bin/env python
"""Build `wildfire_smc` scenarios for the FEDS fires (ticket DS-045).

The model has only ever been run on the six fires of the pack. The
out-of-sample set (`fetch_feds_fires.py`: 106 fires on 125 m grids, with
the real time of every satellite pass), its ground layers
(`fetch_feds_fires_ground.py`) and its daily weather
(`fetch_feds_fires_weather.py`) are enough to build the same three files
for each of them. This writes
`validation/data/scenario_variants/<variant>/<key>/{scenario,config,truth}.json`
(FORMATS.md, format 3) for every fire whose fuel map is pre-fire (2017 on;
rule 7), the six campaign fires included under their FEDS keys.

What each file is made from, and every choice in it:

truth.json     One observation per night pass (FEDS "AM" steps, about 10:00 UTC), from the first night pass with
               any fire in the grid to three passes after the last pass with a new detection. Hours are 12 h per
               FEDS step from the first (the passes' real times wander by an hour or so; `scenario.json` gives the
               first one's). A cell's arrival is the first observation whose perimeter holds it; -1 if none.
               `spatial_accuracy_m` 375 (VIIRS).
config.json    A cella wildfire config on the fire's own grid (125 m cells, row 0 north-ish, see below). Each
               cell's type is the fuel group of its most common LANDFIRE 2016 FBFM40 code, by the grouping and
               first-guess factors of `convert_pytorchfire.py`; `Inactive` where that code is not a fuel (or there
               is no fuel data). Cells burned at the first observation are `Burning`. Elevation is the ground
               layer's (the grid mean where it has none: sea). `cell_size` 125. Other parameters as the pack's.
scenario.json  Format 3; `t0_utc` is the real time of the first observation; the `clock` block says the times are
               the satellite's own. Wind: one entry per observation, the gridMET daily wind of the local day that
               opens at that night pass (`vs`, the box mean of the daily mean speed at 10 m; `th`, the direction
               the box's vector-mean wind blows from). The grid is equal-area (EPSG:9311) and its "up" is 3 to 16
               degrees west of north on these fires, so the bearing is turned by the grid's mean `grid_north_deg`
               to be right on the grid, which the model takes as north-up.
               `steps_per_hour`: the pack's 50 ticks a day is one 30 m cell per tick, a ceiling of 1.5 km a day on
               the front. `--ticks-per-day` sets it here (default 12: one 125 m cell per tick, the same 1.5 km a
               day, so the default prior on `p0` means the same speed; burning then lasts 10 to 40 hours instead
               of 2.4 to 9.6). The variant name carries the choice.

Not written: `layers.json`, `weather.json`, `feds.json` (the ladder's and the hot rim's inputs; not needed for the
model's forecast and its probability block).

Usage:
    python convert_feds_fires.py [--variant NAME] [--ticks-per-day N] [--only KEY ...] [--force]
"""
import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIRES = ROOT / "data" / "feds_fires"
VARIANTS = ROOT / "data" / "scenario_variants"
ISO = "%Y-%m-%dT%H:%M:%SZ"
# As convert_pytorchfire.FBFM40_GROUPS.
GROUPS = [("Grass", 101, 109, 1.2), ("GrassShrub", 121, 124, 1.0), ("Shrub", 141, 149, 0.9),
          ("TimberUnder", 161, 165, 0.8), ("TimberLitter", 181, 189, 0.5), ("Slash", 201, 204, 0.7)]
TAIL_PASSES = 3


def git_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def convert(f: dict, out_root: Path, ticks_per_day: int) -> dict | None:
    key = f["key"]
    z = np.load(FIRES / f["file"], allow_pickle=False)
    g = np.load(FIRES / "ground" / f"{key}.npz", allow_pickle=False)
    wx = json.loads((FIRES / "weather" / f"{key}.json").read_text())
    if not bool(g["prefire"]):
        return None
    arrival = z["arrival_step"]
    h, w = arrival.shape
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    burned_at = lambda s: (arrival >= 0) & (arrival <= s)  # noqa: E731
    am = [s for s in am if burned_at(s).any()]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    obs = [s for s in am if s <= last_seen] + [s for s in am if s > last_seen][:TAIL_PASSES]
    if len(obs) < 5:
        return None
    hours = [12.0 * (s - obs[0]) for s in obs]
    arr = np.full((h, w), -1.0)
    for s, hrs in zip(reversed(obs), reversed(hours)):
        arr[burned_at(s)] = hrs
    fire_t0 = dt.datetime.strptime(str(z["t0_utc"]), ISO)
    t0 = fire_t0 + dt.timedelta(hours=float(z["step_hours"][obs[0]]))
    # fuel classes
    mode = g["fbfm40_mode"]
    names = np.full((h, w), "Inactive", dtype=object)
    for name, lo, hi, _ in GROUPS:
        names[(mode >= lo) & (mode <= hi)] = name
    no_data = np.isnan(g["unburnable"])
    names[no_data] = "Inactive"
    ignition = arr == 0.0
    names[ignition] = "Burning"
    elev = np.where(np.isnan(g["elev_m"]), np.nanmean(g["elev_m"]), g["elev_m"]).astype(np.float32)
    # wind: the gridMET day that opens at each night pass
    day_of = {d: i for i, d in enumerate(wx["day"])}
    turn = float(np.nanmean(g["grid_north_deg"]))
    wind, missing = [], 0
    for s, hrs in zip(obs, hours):
        i = day_of.get(str(z["step_label"][s])[:10])
        if i is None or wx["vs"][i] is None or wx["th"][i] is None:
            missing += 1
            speed, bearing = (wind[-1]["speed_ms"], wind[-1]["from_deg"] + turn) if wind else (0.0, 0.0)
        else:
            speed, bearing = float(wx["vs"][i]), float(wx["th"][i])
        wind.append({"hours": hrs, "speed_ms": round(speed, 3), "from_deg": round((bearing - turn) % 360.0, 2)})
    scenario = {
        "format_version": 3,
        "id": key,
        "grid": {"width": w, "height": h, "cell_size_m": float(z["cell_m"]), "crs": str(z["crs"]),
                 "origin": [float(z["upper_left"][0]), float(z["upper_left"][1]) - h * float(z["cell_m"])]},
        "t0_utc": t0.strftime(ISO),
        "clock": {"shift_h": 0.0,
                  "what": "FEDS steps carry the satellite's own times; hour 0 is the first night pass with fire in "
                          "the grid, later observations are 12 h per FEDS step after it",
                  "stamped_by": "validation/scripts/convert_feds_fires.py"},
        "provenance": {
            "source": "Fire Events Data Suite (FEDS) CONUS archive, as rasterised by fetch_feds_fires.py",
            "source_url": "https://zenodo.org/records/22921773",
            "license": "CC-BY-4.0",
            "retrieved": json.loads(str(z["meta_json"])).get("retrieved", "see data/feds_fires/index.json"),
            "converter": "validation/scripts/convert_feds_fires.py",
            "converter_git": git_hash(),
            "feds_fire_id": int(z["fire_id"]),
            "campaign_name": f.get("campaign_name"),
            "simplifications": [
                "one observation per night pass (FEDS AM steps); PM steps unused",
                "arrival quantized to observation times; observation hours nominal (12 h per FEDS step)",
                "fuel class = group of the most common LANDFIRE 2016 FBFM40 code in the 125 m cell",
                "wind = gridMET daily box-mean speed and vector-mean direction for the local day opening at the "
                "pass; one vector per day",
                f"wind bearing turned by the grid's mean convergence ({turn:+.2f} deg) to the grid's own up",
                f"{ticks_per_day} ticks per day",
            ],
            "fuel": {"version": str(g["landfire_version"]), "prefire": True,
                     "script": "validation/scripts/fetch_feds_fires_ground.py"},
            "weather": {
                "source": "gridMET (Abatzoglou 2013), via fetch_feds_fires_weather.py",
                "variables": "vs (daily mean wind speed, m/s), th (daily wind direction, degrees from north)",
                "wind_height_m": 10.0,
                "native_resolution": "1/24 degree (about 4 km), daily (about 07:00 UTC to 07:00 UTC)",
                "averaging": "speed: mean of the cells' daily speeds over the fire's box; direction: of the box's "
                             "vector-mean wind",
                "source_direction_convention": "compass bearing the wind blows FROM, true north",
                "conversion": f"from_deg = th - ({turn:+.2f}) mod 360: true north to the grid's up",
                "grid_orientation_check": "grid_north_deg from fetch_feds_fires_ground.py (self-check on synthetic "
                                          "planes); not checked against aspect here",
                "days_without_wind": missing,
            },
        },
        "wind": wind,
        "steps_per_hour": ticks_per_day / 24.0,
    }
    config = {
        "dim": "2d", "width": w, "height": h, "history_limit": 0,
        "initial": names.ravel().tolist(),
        "rule": {"subrules": []},
        "model": {"wildfire": {
            "params": {"seed": 0, "p0": 0.58, "fuels": [{"name": nm, "veg_factor": vf} for nm, _, _, vf in GROUPS],
                       "wind_speed": wind[0]["speed_ms"], "wind_from_deg": wind[0]["from_deg"],
                       "c1": 0.045, "c2": 0.131, "slope_a": 0.078, "cell_size": float(z["cell_m"]),
                       "burn_duration": 5, "spotting": None},
            "env": {"density": [], "elevation": elev.ravel().tolist()},
        }},
    }
    truth = {"format_version": 3, "t0_utc": scenario["t0_utc"], "time_unit": "hours_since_t0", "observed_at": hours,
             "arrival_hours": arr.ravel().tolist(), "spatial_accuracy_m": 375.0,
             "accuracy_note": "FEDS perimeters from VIIRS 375 m detections (1 km alpha hull); arrival quantized to "
                              "night passes"}
    out = out_root / key
    out.mkdir(parents=True, exist_ok=True)
    (out / "scenario.json").write_text(json.dumps(scenario, indent=1))
    (out / "config.json").write_text(json.dumps(config))
    (out / "truth.json").write_text(json.dumps(truth))
    return {"key": key, "campaign_name": f.get("campaign_name"), "year": int(f["year"]), "cells": h * w,
            "observations": len(obs), "ignition_cells": int(ignition.sum()), "final_cells": int((arr >= 0).sum()),
            "inactive_share": float((names == "Inactive").mean()), "days_without_wind": missing,
            "mean_wind_ms": float(np.mean([x["speed_ms"] for x in wind]))}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--variant", help="directory under data/scenario_variants (default feds125_t<ticks>)")
    ap.add_argument("--ticks-per-day", type=int, default=12)
    ap.add_argument("--only", nargs="+", metavar="KEY")
    ap.add_argument("--force", action="store_true", help="write over scenarios that are already there")
    args = ap.parse_args()
    out_root = VARIANTS / (args.variant or f"feds125_t{args.ticks_per_day}")
    index = json.loads((FIRES / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("file") and (f.get("sampled") or f.get("campaign_fire"))]
    if args.only:
        fires = [f for f in fires if f["key"] in args.only]
    there = [f["key"] for f in fires if (out_root / f["key"] / "scenario.json").exists()]
    if there and not args.force:
        sys.exit(f"{out_root} already holds {len(there)} of these scenarios; --force to write over")
    rows = []
    for f in fires:
        row = convert(f, out_root, args.ticks_per_day)
        if row:
            rows.append(row)
            print(f"{row['key']:12s} {row['cells']:8d} cells, {row['observations']:3d} observations, ignition "
                  f"{row['ignition_cells']:6d} -> {row['final_cells']:7d}, inactive {row['inactive_share']:.0%}, "
                  f"wind {row['mean_wind_ms']:.1f} m/s", flush=True)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "index.json").write_text(json.dumps({"ticks_per_day": args.ticks_per_day, "fires": rows}, indent=1))
    print(f"{len(rows)} scenarios in {out_root.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
