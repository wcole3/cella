#!/usr/bin/env python
"""E117: is the model's place on the flown record the fuel map? (TEST_PLAN v3.57, DS-060)

E114: with the infrared flights as state and truth the rank of the model's probability within a distance row adds
+0.0045 to the no-model mean on 21 fires of 21; on FEDS, same fires and nights, +0.0012. A gain that small and
that uniform looks like one simple thing known everywhere. The candidate: the fuel map. The model never burns what
its fuel map calls unburnable and spreads faster in grass than in timber litter; FEDS's hull runs across water and
rock, a flown perimeter goes round them.

No model. E112's forecasts (three consecutive flown nights; FEDS at the night step of the same night), each record
made and scored in itself: the cells outside the record's mask at night N, by distance row, burned if inside it at
N+1. Tables:

  distance                 the reference
  distance x burnable      split by whether the scenario's fuel map lets the cell burn
  distance x fuel class    split by the scenario's seven classes (six fuel groups and unburnable)

The fuel map is the scenario's own (`convert_feds_fires.py`: the group of the cell's most common LANDFIRE 2016
FBFM40 code). Tables counted on the fires of 2017-2019 with a pre-fire fuel map (filed perimeters), scored on
those of 2020-2021 (infrared flights), per fire with at least 5 forecasts: Brier skill over "no growth".

Usage: python exp_r9_e117.py --check (in sample, the 2017-2019 fires only) | (no flag)
Writes: results/experiments/exp117_fuel_map.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import convert_feds_fires as feds  # noqa: E402
import exp_r9_e108 as e108  # noqa: E402
import exp_r9_e112 as e112  # noqa: E402

OUT = e108.OUT.with_name("exp117_fuel_map.json")
ROWS = e112.ROWS
CLASSES = len(feds.GROUPS) + 1                   # 0 unburnable, 1.. the fuel groups in the converter's order
RECORDS = ("feds", "other")
KINDS = ("distance", "burnable", "fuel")
BAR = 0.003                                      # E114's bar for what the model's rank added


def fuel(key):
    """The scenario's fuel class per cell (0 unburnable), or None if the fire has no pre-fire fuel map."""
    g = np.load(feds.FIRES / "ground" / f"{key}.npz", allow_pickle=False)
    if not bool(g["prefire"]):
        return None
    mode, out = g["fbfm40_mode"], np.zeros(g["fbfm40_mode"].shape, int)
    for i, (_, lo, hi, _) in enumerate(feds.GROUPS):
        out[(mode >= lo) & (mode <= hi)] = i + 1
    out[np.isnan(g["unburnable"])] = 0
    return out


def count(mask, later, cls):
    row = np.clip(np.rint(distance_transform_edt(~mask)), 1, ROWS - 1).astype(int)
    idx = (row * CLASSES + cls)[~mask]
    n = np.bincount(idx, minlength=ROWS * CLASSES).astype(float).reshape(ROWS, CLASSES)
    b = np.bincount(idx, weights=later[~mask], minlength=ROWS * CLASSES).astype(float).reshape(ROWS, CLASSES)
    return n, b


def forecasts(fire, cls):
    s = e108.series(fire, e108.EXPECTED)
    other = lambda n: (fire["filed"] >= 0) & (fire["filed"] <= s["last"][n])  # noqa: E731
    fed = lambda n: (fire["feds"] >= 0) & (fire["feds"] <= e108.feds_step(fire, n, e108.EXPECTED))  # noqa: E731
    out = {r: [] for r in RECORDS}
    for (a, b), (b2, c) in zip(s["pairs"], s["pairs"][1:]):
        if b == b2:
            out["feds"].append(count(fed(b), fed(c), cls))
            out["other"].append(count(other(b), other(c), cls))
    return out


def build(windows):
    n, b = sum(w[0] for w in windows), sum(w[1] for w in windows)
    dist = e112.share(b.sum(1), n.sum(1))
    two_n = np.stack([n[:, 0], n[:, 1:].sum(1)], 1)
    two_b = np.stack([b[:, 0], b[:, 1:].sum(1)], 1)
    two = np.where(two_n >= e112.MIN_CELLS, e112.share(two_b, two_n), dist[:, None])
    burnable = np.concatenate([two[:, :1], np.repeat(two[:, 1:], CLASSES - 1, 1)], 1)
    return {"distance": np.repeat(dist[:, None], CLASSES, 1), "burnable": burnable,
            "fuel": np.where(n >= e112.MIN_CELLS, e112.share(b, n), burnable)}


def skills(windows, t):
    burned = sum(w[1].sum() for w in windows)
    if burned <= 0:
        return None
    e = np.zeros(len(KINDS))
    for n, b in windows:
        e += [float((b * (1 - t[k]) ** 2 + (n - b) * t[k] ** 2).sum()) for k in KINDS]
    return (1 - e / burned).tolist()


def load(source, years):
    e108.SOURCE = source
    index = {f["key"]: f for f in json.loads((e108.FIRES / "index.json").read_text())["fires"]}
    out = {}
    for f in e108.usable():
        cls = fuel(f["key"]) if index[f["key"]]["year"] in years else None
        if cls is not None:
            w = forecasts(f, cls)
            dom = sum(x[0] for x in w["other"]) if w["other"] else np.zeros((ROWS, CLASSES))
            out[f["key"]] = {**w, "unburnable": float(dom[:, 0].sum() / max(dom.sum(), 1))}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="in sample on the 2017-2019 fires only: the instrument")
    args = ap.parse_args()
    train = load("perimeters", (2017, 2018, 2019))
    tables = {r: build([w for d in train.values() for w in d[r]]) for r in RECORDS}
    test = train if args.check else load("perimeters_flights", (2020, 2021))
    what = "in sample, the 2017-2019 fires (the instrument only)" if args.check else "the 2020-2021 fires"
    print(f"tables from {len(train)} fires of 2017-2019. Share burned the next night, rows 1, 2, 4 cells out: "
          "unburnable | burnable")
    for r in RECORDS:
        print(f"  {r:<6}" + "; ".join(f"{tables[r]['burnable'][k, 0]:.3f} | {tables[r]['burnable'][k, 1]:.3f}"
                                      for k in (1, 2, 4)))
    res = {}
    for k, d in test.items():
        if len(d["feds"]) >= e112.MIN_FORECASTS:
            s = {r: skills(d[r], tables[r]) for r in RECORDS}
            if all(v is not None for v in s.values()):
                res[k] = {"forecasts": len(d["feds"]), "unburnable": d["unburnable"], **s}
    print(f"\n{what}: {len(res)} fires with at least {e112.MIN_FORECASTS} forecasts and growth; unburnable share of "
          f"the domain, median {np.median([r['unburnable'] for r in res.values()]):.3f}")
    gain = {}
    for r in RECORDS:
        print(f"\n{'FEDS' if r == 'feds' else 'the other record'}, made and scored in itself:")
        print(e112.line("distance table, skill", [v[r][0] for v in res.values()]))
        for j, kind in ((1, "burnable"), (2, "fuel")):
            g = np.array([v[r][j] - v[r][0] for v in res.values()])
            gain[r, kind] = g
            print(e112.line(f"gain of distance x {kind}", g, "+.4f") + f"; above zero on {(g > 0).sum()} of {len(g)}")
    for kind in ("burnable", "fuel"):
        d = gain["other", kind] - gain["feds", kind]
        print(e112.line(f"\n{kind}: other minus FEDS", d, "+.4f") + f"; other above on {(d > 0).sum()} of {len(d)}")
    share = np.array([v["unburnable"] for v in res.values()])
    for r in RECORDS:
        rho = spearmanr(share, gain[r, "burnable"])[0]
        print(f"rank correlation over fires of the unburnable share with the gain of burnable, {r}: {rho:+.2f}")
    g = gain["other", "fuel"]
    print(f"\nthe bar E114's rank cleared (+{BAR} at the median, 60% of fires): distance x fuel class in the other "
          f"record {np.median(g):+.4f}, {(g > 0).mean():.0%} -> "
          f"{'clears it' if np.median(g) >= BAR and (g > 0).mean() >= 0.6 else 'does not'}")
    if not args.check:
        OUT.write_text(json.dumps({"fires_train": sorted(train), "scores": res}, indent=1) + "\n")


if __name__ == "__main__":
    main()
