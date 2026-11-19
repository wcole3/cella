#!/usr/bin/env python
"""E84 (Round 9, DS-018): yesterday's run in the probability table.
TEST_PLAN v3.22.

The table that beats "no growth" (E75, E83) knows one thing about a cell:
how far it is from the edge that moved. E71 found that the best single
clue to how deep a stretch of the rim runs is how far that stretch ran
the day before (weak: 0.13 to 0.24). E64 tried to use it in a ring and
made the ring worse, because a ring has to commit. A table does not.

Here every cell outside the perimeter gets two numbers: its distance
from the edge that moved, and how far the nearest stretch of that edge
ran in the last day (the stretch's distance from the perimeter of the
day before), in four classes:

  none      under 125 m (the fire did not move there, or did not move at all)
  short     125 to 375 m
  medium    375 m to 1 km
  long      over 1 km

The table is the share burned by distance, one per class and lead
(a class with under 200 training cells at a distance uses the pooled
table's value). Counted on the 56 FEDS fires of 2016-2019, scored on the
44 of 2020-2021, a forecast at every night pass, read one, two and three
night passes on, exactly as E83. Beside it, E83's two tables on the same
forecasts: pooled, and split by whether the fire grew the day before.

Usage: python exp_r9_e84.py [--check] [--table]
Writes: results/experiments/exp84_table_run.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp84_table_run.json"
CUTS_M = (125.0, 375.0, 1000.0)
CLASSES = ("none", "short", "medium", "long")
MIN_CELLS = 200
MIN_FORECASTS = 5
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2


def fire_days(f):
    """As `exp_r9_e76.fire_days`, plus for every cell outside the perimeter the class of yesterday's run of the
    nearest stretch of the edge that moved."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am])
    for i, a in enumerate(am):
        if a > last_seen:
            break
        base = (arrival >= 0) & (arrival <= a)
        if not base.any():
            continue
        edge, last = e76.rim_of(base, arrival)
        day = base & (arrival >= last - 1)
        rim = edge & day if (edge & day).any() else edge
        out = ~base
        dist, (iy, ix) = ndimage.distance_transform_edt(~rim, return_indices=True)
        b = e76.bins(dist * e76.BIN_M, out)
        # How far each cell is from what had burned by the night pass before: on the rim, yesterday's run there.
        before = (arrival >= 0) & (arrival <= am[i - 1]) if i > 0 else np.zeros_like(base)
        run = ndimage.distance_transform_edt(~before) * e76.BIN_M if before.any() else np.zeros(base.shape)
        cls = np.digitize(run[iy, ix][out], CUTS_M)
        grew = None if i == 0 else int(area[i] - area[i - 1] >= e73.GROWS)
        burned = {lead: ((arrival >= 0) & (arrival <= am[i + lead]))[out] for lead in r9.LEADS if i + lead < len(am)}
        yield b, cls, grew, burned


def count(fires):
    """[lead] -> cells and burned by (class of run, distance bin); and E83's pooled and split counts."""
    run = {lead: np.zeros((len(CLASSES), 2, D)) for lead in r9.LEADS}
    split = {lead: np.zeros((3, 2, D)) for lead in r9.LEADS}
    for f in fires:
        for b, cls, grew, burned in fire_days(f):
            for lead, y in burned.items():
                for k in range(len(CLASSES)):
                    m = cls == k
                    run[lead][k] += [np.bincount(b[m], minlength=D), np.bincount(b[m], weights=y[m], minlength=D)]
                h = np.array([np.bincount(b, minlength=D), np.bincount(b, weights=y, minlength=D)], float)
                split[lead][0] += h
                if grew is not None:
                    split[lead][1 + grew] += h
        print(f"{f['key']:12s}", flush=True)
    return run, split


def probabilities(run, split):
    share = lambda v: np.where(v[:, 0] > 0, v[:, 1] / np.maximum(v[:, 0], 1), 0.0)  # noqa: E731
    p_split = {lead: share(v) for lead, v in split.items()}
    p_run = {lead: np.where(v[:, 0] >= MIN_CELLS, share(v), p_split[lead][0][None, :]) for lead, v in run.items()}
    for p in (*p_split.values(), *p_run.values()):
        p[:, D - 1] = 0.0
    return p_run, p_split


def run_all(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    run, split = count(train)
    if check:
        for k, name in enumerate(CLASSES):
            print(f"training cells within 1 km, class {name:6s}: {int(run[1][k, 0, 1:9].sum())}")
        print(f"bins of a class table that fall back to the pooled value (under {MIN_CELLS} cells), one day: "
              f"{int((run[1][:, 0, 1:D - 1] < MIN_CELLS).sum())} of {len(CLASSES) * (D - 2)}")
        return None
    p_run, p_split = probabilities(run, split)
    res = {"tables": {str(k): v.tolist() for k, v in p_run.items()},
           "train_cells": {str(k): v[:, 0].tolist() for k, v in run.items()}, "fires": {}}
    for f in test:
        s = {lead: {"n": 0, "burned": 0.0, "pooled": 0.0, "split": 0.0, "run": 0.0} for lead in r9.LEADS}
        for b, cls, grew, burned in fire_days(f):
            for lead, y in burned.items():
                y = y.astype(float)
                x = s[lead]
                x["n"] += 1
                x["burned"] += y.sum()
                x["pooled"] += ((p_split[lead][0][b] - y) ** 2).sum()
                x["split"] += ((p_split[lead][0 if grew is None else 1 + grew][b] - y) ** 2).sum()
                x["run"] += ((p_run[lead][cls, b] - y) ** 2).sum()
        res["fires"][f["key"]] = {
            str(lead): {"forecasts": x["n"], **{k: 1 - x[k] / x["burned"] for k in ("pooled", "split", "run")}}
            for lead, x in s.items() if x["n"] >= MIN_FORECASTS and x["burned"] > 0}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    print("\nBrier skill against \"no growth\" on the 44 fires of 2020-2021 (above zero beats doing nothing)\n")
    print("| Days ahead | Pooled table: median | Split by yesterday: median | By yesterday's run: median (quartiles) "
          "| Run above split | Median gain over split | Fires above zero | Gate |")
    print("|---|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        run, split = np.array([r["run"] for r in rows]), np.array([r["split"] for r in rows])
        q = np.percentile(run, [25, 50, 75])
        gain = run - split
        ok = (gain > 0).mean() >= GATE_SHARE and np.median(gain) >= GATE_GAIN
        print(f"| {lead} | {np.median([r['pooled'] for r in rows]):+.3f} | {np.median(split):+.3f} "
              f"| {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {(gain > 0).sum()} of {len(rows)} "
              f"| {np.median(gain):+.4f} | {(run > 0).sum()} | {'passes' if ok else 'fails'} |")
    t = res["tables"]["1"]
    print("\nThe one-day table: share of cells that burn by the next night, by distance from the edge that moved and "
          "by how far the nearest stretch of it ran the day before\n")
    print("| Distance | " + " | ".join(f"Ran: {name}" for name in CLASSES) + " |")
    print("|---|" + "---|" * len(CLASSES))
    for k in (1, 2, 4, 8, 16, 24):
        print(f"| {k * 125} m | " + " | ".join(f"{t[j][k]:.3f}" for j in range(len(CLASSES))) + " |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="count the training cells per class and stop (no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run_all(args.check)
        if r:
            tables(r)
