#!/usr/bin/env python
"""E85 (Round 9, DS-018): how surrounded a cell is, in the probability
table. TEST_PLAN v3.23.

The table that beats "no growth" knows a cell's distance from the edge
that moved (E75, E83). Facts about the stretch of edge nearest a cell
have added nothing (E84). A different kind of fact is about the cell's
surroundings: a cell in a bay of the perimeter, or between two lobes, has
fire on several sides; a cell off the nose of a front has it on one. The
one published model we hold that beats a distance rule says its gain came
from cells informing their neighbours, not from per-cell features.

Two such facts, each from the perimeter alone, each in four classes with
cuts fixed here:

  surround   share of the 1.1 km square around the cell (9 x 9 cells of 125 m) that has already burned:
             under 10 %, 10 to 25 %, 25 to 50 %, over 50 %   (primary)
  rim near   share of that square that is edge that moved in the last day:
             none, under 3 %, 3 to 8 %, over 8 %

Each gives a table of burn share by distance, class, lead and whether the fire grew the day before (a bin with
under 200 training cells takes the value of the table without the class). Counted on the 56 FEDS fires of
2016-2019, scored on the 44 of 2020-2021, E83's forecasts. The reference is E83's table: distance, split by
whether the fire grew the day before.

Usage: python exp_r9_e85.py [--check] [--table]
Writes: results/experiments/exp85_table_surround.json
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

OUT = "exp85_table_surround.json"
WINDOW = 9
FEATURES = {"surround": (0.10, 0.25, 0.50), "rim_near": (1e-9, 0.03, 0.08)}
PRIMARY = "surround"
NCLS = 4
MIN_CELLS = 200
MIN_FORECASTS = 5
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2


def fire_days(f):
    """E83's forecasts for one fire, with each outside cell's class of both features. `state` is 0 on a fire's
    first day, 1 after a day without growth, 2 after a day with."""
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
        b = e76.bins(ndimage.distance_transform_edt(~rim) * e76.BIN_M, out)
        share = lambda mask: ndimage.uniform_filter(mask.astype(np.float32), WINDOW, mode="constant")[out]  # noqa: E731
        cls = {"surround": np.digitize(share(base), FEATURES["surround"]),
               "rim_near": np.digitize(share(rim), FEATURES["rim_near"])}
        state = 0 if i == 0 else 1 + int(area[i] - area[i - 1] >= e73.GROWS)
        burned = {lead: ((arrival >= 0) & (arrival <= am[i + lead]))[out] for lead in r9.LEADS if i + lead < len(am)}
        yield b, cls, state, burned


def flat(state, cls, b):
    return (state * NCLS + cls) * D + b


def count(fires):
    """[feature][lead] -> (cells, burned) by state, class and distance bin."""
    acc = {k: {lead: np.zeros((2, 3 * NCLS * D)) for lead in r9.LEADS} for k in FEATURES}
    for f in fires:
        for b, cls, state, burned in fire_days(f):
            for k in FEATURES:
                idx = flat(state, cls[k], b)
                n = np.bincount(idx, minlength=3 * NCLS * D)
                for lead, y in burned.items():
                    acc[k][lead] += [n, np.bincount(idx, weights=y, minlength=3 * NCLS * D)]
        print(f"{f['key']:12s}", flush=True)
    return {k: {lead: v.reshape(2, 3, NCLS, D) for lead, v in by.items()} for k, by in acc.items()}


def probabilities(acc):
    """Per feature and lead: the reference table [state, distance] (state 0 pooled over all days, as E83) and the
    class table [state, class, distance]."""
    out = {}
    for k, by in acc.items():
        out[k] = {}
        for lead, v in by.items():
            n, y = v[0].sum(1), v[1].sum(1)                       # state, distance
            n[0], y[0] = n.sum(0), y.sum(0)                       # first day of a fire: every day's cells
            ref = np.where(n > 0, y / np.maximum(n, 1), 0.0)
            nc, yc = v[0].copy(), v[1].copy()
            nc[0], yc[0] = nc.sum(0), yc.sum(0)
            both = np.where(nc >= MIN_CELLS, yc / np.maximum(nc, 1), ref[:, None, :])
            ref[:, D - 1] = 0.0
            both[:, :, D - 1] = 0.0
            out[k][lead] = (ref, both)
    return out


def run(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    acc = count(train)
    if check:
        for k in FEATURES:
            n = acc[k][1][0][:, :, 1:9].sum((0, 2)).astype(int)
            print(f"{k}: training cells within 1 km per class {n.tolist()}; bins under {MIN_CELLS} cells within 5 km "
                  f"(after a day with growth): {int((acc[k][1][0][2, :, 1:41] < MIN_CELLS).sum())} of {NCLS * 40}")
        return None
    prob = probabilities(acc)
    res = {"tables": {k: {str(lead): prob[k][lead][1].tolist() for lead in r9.LEADS} for k in FEATURES}, "fires": {}}
    for f in test:
        s = {lead: {"n": 0, "burned": 0.0, "split": 0.0, **{k: 0.0 for k in FEATURES}} for lead in r9.LEADS}
        for b, cls, state, burned in fire_days(f):
            for lead, y in burned.items():
                y = y.astype(float)
                x = s[lead]
                x["n"] += 1
                x["burned"] += y.sum()
                x["split"] += ((prob[PRIMARY][lead][0][state, b] - y) ** 2).sum()
                for k in FEATURES:
                    x[k] += ((prob[k][lead][1][state, cls[k], b] - y) ** 2).sum()
        res["fires"][f["key"]] = {
            str(lead): {"forecasts": x["n"], **{k: 1 - x[k] / x["burned"] for k in ("split", *FEATURES)}}
            for lead, x in s.items() if x["n"] >= MIN_FORECASTS and x["burned"] > 0}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = {"surround": "With the share of the surroundings burned", "rim_near": "With the share that is moving edge"}


def tables(res):
    print("\nBrier skill against \"no growth\" on the 44 fires of 2020-2021 (above zero beats doing nothing)\n")
    print("| Days ahead | Table | Median skill (quartiles) | Above the reference on | Median gain (quartiles) "
          "| Fires above zero | Gate |")
    print("|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        ref = np.array([r["split"] for r in rows])
        q = np.percentile(ref, [25, 50, 75])
        print(f"| {lead} | Distance, split by yesterday (E83) | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | "
              f"| {(ref > 0).sum()} | |")
        for k in FEATURES:
            x = np.array([r[k] for r in rows])
            q, g = np.percentile(x, [25, 50, 75]), np.percentile(x - ref, [25, 50, 75])
            ok = ((x - ref) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
            gate = ("passes" if ok else "fails") if (k == PRIMARY and lead == 1) else ""
            print(f"| {lead} | {LABEL[k]} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {((x - ref) > 0).sum()} of "
                  f"{len(rows)} | {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {(x > 0).sum()} | {gate} |")
    for k, cuts in (("surround", ("under 10 %", "10 to 25 %", "25 to 50 %", "over 50 %")),
                    ("rim_near", ("none", "under 3 %", "3 to 8 %", "over 8 %"))):
        t = np.array(res["tables"][k]["1"])[2]
        print(f"\nThe one-day table after a day with growth: share of cells that burn by the next night, by distance "
              f"and by {LABEL[k].lower()[5:]}\n")
        print("| Distance | " + " | ".join(cuts) + " |")
        print("|---|" + "---|" * NCLS)
        for d in (1, 2, 4, 8, 16):
            print(f"| {d * 125} m | " + " | ".join(f"{t[j][d]:.3f}" for j in range(NCLS)) + " |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="count the training cells per class and stop (no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run(args.check)
        if r:
            tables(r)
