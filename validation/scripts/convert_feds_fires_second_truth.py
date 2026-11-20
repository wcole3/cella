#!/usr/bin/env python
"""`wildfire_smc` scenarios for the FEDS fires with the second record as the truth (ticket DS-060).

E113: a spread model started at FEDS's edge cannot be scored on the flown edge, because two thirds of what the
flights add on a night already lies inside FEDS's outline. To score the model against the second record it has to
start from that record and be corrected by it. This writes, for every scenario of `feds125_t12` whose fire has a
second record, the same scenario with only the truth changed:

    data/scenario_variants/second125_t12/<key>/{scenario,config,truth}.json

The second record: filed perimeters for the fires of 2017-2019 (`data/feds_fires/perimeters/`, NIFC archive) and
infrared flights for those of 2020-2021 (`data/feds_fires/perimeters_flights/`, Magstadt and co-authors 2026), on
the fire's own grid, for the fires E108's rule keeps (records that stay on the grid).

What changes and what does not:

truth.json     One observation per night that has a record (E108's nights: noon to noon local). Night N is put at
               the hour of the FEDS night pass that E108 reads beside it (the step labelled N+1 00:00, about 10 UTC
               on N+1), so both variants share one clock and an observation here is on a FEDS observation's hour.
               Nights without a record are gaps: observations are 24 h apart or a multiple. Hour 0 is the first
               night with a record inside the FEDS scenario's span; nights after its last observation are dropped.
               A cell's arrival is the first observation whose perimeter holds it (the union of records to then).
config.json    The FEDS variant's, with the cells burned at this truth's first observation `Burning` and the FEDS
               variant's ignition cells back to their fuel.
scenario.json  The FEDS variant's, `t0_utc` moved to the first observation here, the wind entries from that hour
               on (one a day, as there), and a `second_truth` block in the provenance.

Fuel, elevation, wind, grid, ticks per day: unchanged. A fire needs at least 5 observations.

Usage:
    validation/.venv/bin/python validation/scripts/convert_feds_fires_second_truth.py [--only KEY ...] [--force]
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

import convert_feds_fires as feds

sys.path.insert(0, str(Path(__file__).resolve().parent / "experiments"))
import exp_r9_e108 as e108  # noqa: E402

BASE, VARIANT = "feds125_t12", "second125_t12"
SOURCE = {2017: "perimeters", 2018: "perimeters", 2019: "perimeters", 2020: "perimeters_flights",
          2021: "perimeters_flights"}
KIND = {"perimeters": "perimeters filed by fire teams (NIFC Historic Perimeters)",
        "perimeters_flights": "infrared-flight perimeters (Magstadt and co-authors 2026, NIROPS 2020-2024)"}
MIN_OBS = 5


def convert(row, fire, out_root):
    key = row["key"]
    base = feds.VARIANTS / BASE / key
    scenario, config, truth = (json.loads((base / f"{n}.json").read_text()) for n in ("scenario", "config", "truth"))
    z = np.load(feds.FIRES / f"{key}.npz", allow_pickle=False)
    g = np.load(feds.FIRES / "ground" / f"{key}.npz", allow_pickle=False)
    # the FEDS variant's clock, rebuilt as convert_feds_fires does and checked against what it wrote
    arrival = z["arrival_step"]
    am = [s for s in range(len(z["step_hours"])) if str(z["step_ampm"][s]) == "AM"
          and ((arrival >= 0) & (arrival <= s)).any()]
    first = fire["labels"][am[0]]
    t0 = dt.datetime.strptime(str(z["t0_utc"]), feds.ISO) + dt.timedelta(hours=float(z["step_hours"][am[0]]))
    assert t0.strftime(feds.ISO) == scenario["t0_utc"], (key, "the FEDS variant's first observation is not rebuilt")
    s = e108.series(fire, e108.EXPECTED)
    obs = []
    for n in s["nights"]:
        hours = (dt.datetime.combine(n + dt.timedelta(days=1), dt.time(0)) - first).total_seconds() / 3600.0
        mask = (fire["filed"] >= 0) & (fire["filed"] <= s["last"][n])
        if 0.0 <= hours <= truth["observed_at"][-1] + 1e-6 and mask.any():
            assert hours % 24.0 == 0.0 and any(abs(hours - t) < 1e-6 for t in truth["observed_at"]), (key, n, hours)
            obs.append((hours, mask))
    if len(obs) < MIN_OBS:
        return None
    h0 = obs[0][0]
    hours = [h - h0 for h, _ in obs]
    arr = np.full(arrival.shape, -1.0)
    for h, (_, mask) in zip(reversed(hours), reversed(obs)):
        arr[mask] = h
    mode = g["fbfm40_mode"]
    names = np.full(arrival.shape, "Inactive", dtype=object)
    for name, lo, hi, _ in feds.GROUPS:
        names[(mode >= lo) & (mode <= hi)] = name
    names[np.isnan(g["unburnable"])] = "Inactive"
    was = np.array(config["initial"], dtype=object).reshape(arrival.shape)
    assert ((was == names) | (was == "Burning")).all(), (key, "the FEDS variant's fuel map is not rebuilt")
    ignition = arr == 0.0
    names[ignition] = "Burning"
    wind = [{**w, "hours": w["hours"] - h0} for w in scenario["wind"] if w["hours"] >= h0 - 1e-6]
    scenario["t0_utc"] = (t0 + dt.timedelta(hours=h0)).strftime(feds.ISO)
    scenario["wind"] = wind
    scenario["clock"]["what"] = (
        "the FEDS variant's clock (the satellite's own times, 12 h per FEDS step), moved to the first night with a "
        f"record of the second truth ({h0:.0f} h after the FEDS variant's hour 0); an observation is at the hour of "
        "the FEDS night pass read beside its night")
    scenario["clock"]["stamped_by"] = "validation/scripts/convert_feds_fires_second_truth.py"
    gaps = sum(b - a > 24.0 + 1e-6 for a, b in zip(hours, hours[1:]))
    scenario["provenance"]["second_truth"] = {
        "what": KIND[SOURCE[row["year"]]], "directory": f"data/feds_fires/{SOURCE[row['year']]}/",
        "incident": str(np.load(feds.FIRES / SOURCE[row["year"]] / f"{key}.npz")["incident"]),
        "base_variant": BASE, "hours_after_base_t0": h0, "observations": len(hours), "gaps": int(gaps),
        "converter": "validation/scripts/convert_feds_fires_second_truth.py", "converter_git": feds.git_hash(),
        "note": "only the truth, the ignition cells and the first hour differ from the base variant",
    }
    config["initial"] = names.ravel().tolist()
    config["model"]["wildfire"]["params"].update(wind_speed=wind[0]["speed_ms"], wind_from_deg=wind[0]["from_deg"])
    truth = {"format_version": 3, "t0_utc": scenario["t0_utc"], "time_unit": "hours_since_t0", "observed_at": hours,
             "arrival_hours": arr.ravel().tolist(), "spatial_accuracy_m": float(z["cell_m"]),
             "accuracy_note": f"{KIND[SOURCE[row['year']]]}, rasterised on the 125 m grid (cell centre inside); "
                              "arrival quantized to the nights that have a record"}
    out = out_root / key
    out.mkdir(parents=True, exist_ok=True)
    (out / "scenario.json").write_text(json.dumps(scenario, indent=1))
    (out / "config.json").write_text(json.dumps(config))
    (out / "truth.json").write_text(json.dumps(truth))
    feds_cells = int(((arrival >= 0) & (arrival <= e108.feds_step(fire, s["nights"][-1], e108.EXPECTED))).sum())
    return {"key": key, "campaign_name": row.get("campaign_name"), "year": row["year"], "cells": row["cells"],
            "source": SOURCE[row["year"]], "observations": len(hours), "gaps": int(gaps),
            "pairs_24h": int(sum(abs(b - a - 24.0) < 1e-6 for a, b in zip(hours, hours[1:]))),
            "hours_after_base_t0": h0, "ignition_cells": int(ignition.sum()), "final_cells": int((arr >= 0).sum()),
            "feds_final_cells": feds_cells}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="+", metavar="KEY")
    ap.add_argument("--force", action="store_true", help="write over scenarios that are already there")
    args = ap.parse_args()
    out_root = feds.VARIANTS / VARIANT
    rows = json.loads((feds.VARIANTS / BASE / "index.json").read_text())
    loaded = {}
    for source in sorted(set(SOURCE.values())):
        e108.SOURCE = source
        loaded.update({f["key"]: f for f in e108.usable()})
    todo = [r for r in rows["fires"] if r["key"] in loaded and SOURCE.get(r["year"]) is not None
            and (not args.only or r["key"] in args.only)]
    there = [r["key"] for r in todo if (out_root / r["key"] / "scenario.json").exists()]
    if there and not args.force:
        sys.exit(f"{out_root} already holds {len(there)} of these scenarios; --force to write over")
    done = []
    for r in todo:
        e108.SOURCE = SOURCE[r["year"]]
        row = convert(r, loaded[r["key"]], out_root)
        if row is None:
            print(f"{r['key']:12s} fewer than {MIN_OBS} observations: not written")
            continue
        done.append(row)
        print(f"{row['key']:12s} {row['source']:<19} {row['observations']:3d} observations ({row['gaps']} gaps, "
              f"{row['pairs_24h']} pairs a day apart), from hour {row['hours_after_base_t0']:.0f}; ignition "
              f"{row['ignition_cells']:6d} -> {row['final_cells']:7d} cells (FEDS {row['feds_final_cells']})",
              flush=True)
    if not args.only:
        out_root.mkdir(parents=True, exist_ok=True)
        (out_root / "index.json").write_text(json.dumps({"ticks_per_day": rows["ticks_per_day"], "fires": done},
                                                        indent=1))
    print(f"{len(done)} scenarios in {out_root.relative_to(feds.ROOT)}")
    for years in ((2017, 2018, 2019), (2020, 2021)):
        part = [r for r in done if r["year"] in years]
        print(f"  {years[0]}-{years[-1]}: {len(part)} fires, {sum(r['observations'] for r in part)} observations, "
              f"{sum(r['pairs_24h'] for r in part)} pairs a day apart; campaign fires: "
              f"{', '.join(r['campaign_name'] for r in part if r['campaign_name']) or 'none'}")


if __name__ == "__main__":
    main()
