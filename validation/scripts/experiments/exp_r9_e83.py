#!/usr/bin/env python
"""E83 (Round 9, DS-018): the probability table two and three days ahead.
TEST_PLAN v3.21.

E75: one day ahead, a burn probability per cell read off a table of
"share burned by distance from the edge that moved" beats "no growth" on
the Brier score on most unseen fires. E72 and E74 say persistence is at
its strongest at one day. Here the same table, counted for two and three
days ahead as well, on the same split: counted on the 56 FEDS fires of
2016-2019, scored on the fires of 2020-2021.

A forecast is issued at every night pass of a fire up to its last
detection and read one, two and three night passes on. Tables (125 m
steps to 10 km, nothing beyond): pooled; and split by whether the fire
grew (0.8 km2 or more) the day before the forecast was issued (primary;
the pooled table on a fire's first day). Score per fire and lead: one
minus the forecasts' summed squared error over "no growth"'s, over the
cells outside the issuing perimeter. Fires with at least five forecasts
at a lead are scored at that lead.

(E75 used the days E73 keeps: from a fire's fourth day, with weather on
file. This uses every night pass, so its one-day row is E75's on a few
more days, and is reported beside E75's.)

Usage: python exp_r9_e83.py [--check] [--table]
Writes: results/experiments/exp83_table_leads.json
"""
import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp83_table_leads.json"
MIN_FORECASTS = 5
GATE_SHARE, GATE_MEDIAN = 0.8, 0.05


def run(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    with contextlib.redirect_stdout(io.StringIO()):
        prob, acc, days = e76.count_tables(train)
    if check:
        print(f"{len(train)} training fires, fire-days per lead {days}; {len(test)} test fires; training cells in "
              f"the first six bins at three days: {acc[3][0, 0, 1:7].astype(int).tolist()}")
        return None
    res = {"train_fires": len(train), "train_days": days, "tables": {str(k): v.tolist() for k, v in prob.items()},
           "fires": {}}
    for f in test:
        s = {lead: {"n": 0, "burned": 0.0, "pooled": 0.0, "split": 0.0} for lead in r9.LEADS}
        for b, grew, burned in e76.fire_days(f):
            for lead, y in burned.items():
                y = y.astype(float)
                x = s[lead]
                x["n"] += 1
                x["burned"] += y.sum()
                x["pooled"] += ((prob[lead][0][b] - y) ** 2).sum()
                x["split"] += ((prob[lead][0 if grew is None else 1 + grew][b] - y) ** 2).sum()
        res["fires"][f["key"]] = {
            str(lead): {"forecasts": x["n"], "burned_cells": x["burned"],
                        "pooled": 1 - x["pooled"] / x["burned"], "split": 1 - x["split"] / x["burned"]}
            for lead, x in s.items() if x["n"] >= MIN_FORECASTS and x["burned"] > 0}
        print(f"{f['key']:12s}", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    print("\nBrier skill against \"no growth\" on the fires of 2020-2021, by how many days ahead the forecast is "
          "read (above zero beats doing nothing)\n")
    print("| Days ahead | Fires | Table split by yesterday: median (quartiles) | Fires above zero | Pooled table: "
          "median | Fires above zero | Split above pooled | Gate |")
    print("|---|---|---|---|---|---|---|---|")
    med = {}
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        split, pooled = np.array([r["split"] for r in rows]), np.array([r["pooled"] for r in rows])
        q = np.percentile(split, [25, 50, 75])
        med[lead] = q[1]
        ok = (split > 0).mean() >= GATE_SHARE and q[1] >= GATE_MEDIAN
        print(f"| {lead} | {len(rows)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {(split > 0).sum()} "
              f"| {np.median(pooled):+.3f} | {(pooled > 0).sum()} | {(split > pooled).sum()} "
              f"| {'passes' if ok else 'fails'} |")
    both = [v for v in res["fires"].values() if all(str(lead) in v for lead in r9.LEADS)]
    d = np.array([v["3"]["split"] - v["1"]["split"] for v in both])
    print(f"\nFire by fire ({len(both)} fires scored at all three leads): skill at three days minus skill at one: "
          f"median {np.median(d):+.3f}; higher at three days on {(d > 0).sum()}")
    e75 = json.loads((c.EXP / "exp75_probability_rings.json").read_text())["fires"]
    same = [(v["skill"]["rim_yesterday"], res["fires"][k]["1"]["split"]) for k, v in e75.items()
            if "1" in res["fires"].get(k, {})]
    print(f"\nAgainst E75 at one day, the {len(same)} fires in both: median skill of the table split by yesterday "
          f"{np.median([a for a, _ in same]):+.3f} there (from a fire's fourth day), "
          f"{np.median([b for _, b in same]):+.3f} here (every night pass)")
    t = res["tables"]
    print("\nThe tables: share of cells that burn, by distance from the edge that moved and days ahead (pooled)\n")
    print("| Distance | 1 day | 2 days | 3 days |")
    print("|---|---|---|---|")
    for k in (1, 2, 4, 8, 16, 24, 40, 80):
        print(f"| {k * 125} m | " + " | ".join(f"{t[str(lead)][0][k]:.3f}" for lead in r9.LEADS) + " |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="count the training tables and stop (no probability, no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run(args.check)
        if r:
            tables(r)
