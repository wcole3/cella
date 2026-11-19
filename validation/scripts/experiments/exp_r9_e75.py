#!/usr/bin/env python
"""E75 (Round 9, DS-018): forecasts as probability maps. TEST_PLAN v3.12.

One day ahead no ring beats "no growth" on the overlap of burned masks,
because a mask has to commit to cells and an even ring gets four in ten
right where the score needs five (E74). A forecaster that does not know
where the fire will go should say so. Here the forecast is a
probability per cell, scored by the Brier score, and "no growth" is the
forecast that gives every unburned cell zero.

Day by day, night pass to night pass, on the fires of 2020-2021 with at
least five scored days; everything is learned from the fires of
2016-2019. A probability map is a table: the share of cells at each
distance (125 m steps, out to 5 km) from a starting line that burned by
the next night pass, counted over the training fires. Tables:

  edge          distance from the whole perimeter
  rim           distance from the edge that last moved (one day of it)
  rim, as yesterday    two rim tables: days after a day the fire grew, and days after a day it did not
  rim, weather  two rim tables: days E73's weather-aware classifier calls growth, and days it does not

Beside them, as 0/1 maps: "no growth", and the rim ring on yesterday's
growth (E72's forecaster).

Score: the sum over cells outside the issuing perimeter of (probability
- outcome) squared, summed over a fire's days. Skill = 1 - that sum over
"no growth"'s (whose sum is the number of cells that burned). Skill above
zero beats doing nothing.

Usage: python exp_r9_e75.py [--check] [--table]
Writes: results/experiments/exp75_probability_rings.json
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
import exp_r9_e74 as e74  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp75_probability_rings.json"
DMAX = 40                      # cells: 5 km
ARMS = (("edge", "Distance from the whole perimeter"), ("rim", "Distance from the edge that moved"),
        ("rim_yesterday", "Edge that moved, by whether the fire grew yesterday"),
        ("rim_weather", "Edge that moved, by the weather fit's call"))
PRIMARY = "rim_weather"


def day_fields(arrival, a, b):
    """For one day: the cells outside the issuing perimeter within reach, their distance bin from the whole edge
    and from the edge that moved, and whether each burned by the closing pass."""
    base, obs = (arrival >= 0) & (arrival <= a), (arrival >= 0) & (arrival <= b)
    edge = base & ndimage.binary_dilation(~base, np.ones((3, 3), bool))
    last = int(arrival[base].max())
    day = base & (arrival >= last - 1)
    rim = edge & day if (edge & day).any() else edge
    d_edge = ndimage.distance_transform_edt(~edge)
    d_rim = ndimage.distance_transform_edt(~rim)
    out = ~base
    burned = obs[out]
    bins = lambda d: np.minimum(np.rint(d[out]).astype(int), DMAX + 1)  # noqa: E731  (DMAX + 1 = beyond reach)
    return bins(d_edge), bins(d_rim), burned, base, rim


def hist(bins, burned):
    n = np.bincount(bins, minlength=DMAX + 2).astype(float)
    t = np.bincount(bins, weights=burned, minlength=DMAX + 2).astype(float)
    return n, t


def run(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    data = {f["key"]: e73.fire_days(f, with_steps=True) for f in fires}
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS and len(data[f["key"]][0]) >= 5]
    reg, clf = e74.fit([data[f["key"]][0] for f in train])

    def calls(table):
        return (np.expm1(table[:, 2]) >= e73.GROWS, clf.predict_proba(table[:, 2:])[:, 1] >= 0.5)

    # Tables from the training fires: n and burned per distance bin, per arm and per call.
    acc = {"edge": np.zeros((1, 2, DMAX + 2)), "rim": np.zeros((1, 2, DMAX + 2)),
           "rim_yesterday": np.zeros((2, 2, DMAX + 2)), "rim_weather": np.zeros((2, 2, DMAX + 2))}
    for f in train:
        table, steps = data[f["key"]]
        if not len(steps):
            continue
        arrival = np.load(e72.DATA / f["file"], allow_pickle=False)["arrival_step"]
        yes, wx = calls(table)
        for i, (a, b) in enumerate(steps):
            be, br, burned, _, _ = day_fields(arrival, a, b)
            acc["edge"][0] += hist(be, burned)
            h = np.array(hist(br, burned))
            acc["rim"][0] += h
            acc["rim_yesterday"][int(yes[i])] += h
            acc["rim_weather"][int(wx[i])] += h
    prob = {k: np.where(v[:, 0] > 0, v[:, 1] / np.maximum(v[:, 0], 1), 0.0) for k, v in acc.items()}
    for p in prob.values():
        p[:, DMAX + 1] = 0.0          # beyond 5 km: nothing
    if check:
        print("training cells per distance bin (rim), first 8:", acc["rim"][0, 0, :8].astype(int))
        print("days called growth by yesterday / by the weather fit, of all training days:",
              int(sum(calls(data[f["key"]][0])[0].sum() for f in train if len(data[f["key"]][0]))),
              int(sum(calls(data[f["key"]][0])[1].sum() for f in train if len(data[f["key"]][0]))),
              sum(len(data[f["key"]][0]) for f in train))
        return None
    res = {"tables": {k: v.tolist() for k, v in prob.items()}, "fires": {}}
    for f in test:
        table, steps = data[f["key"]]
        arrival = np.load(e72.DATA / f["file"], allow_pickle=False)["arrival_step"]
        yes, wx = calls(table)
        amt = np.rint(np.expm1(table[:, 2])).astype(int)
        s = {k: 0.0 for k, _ in ARMS}
        s.update({"none": 0.0, "ring_yesterday": 0.0})
        for i, (a, b) in enumerate(steps):
            be, br, burned, base, rim = day_fields(arrival, a, b)
            y = burned.astype(float)
            s["none"] += y.sum()
            s["edge"] += ((prob["edge"][0][be] - y) ** 2).sum()
            s["rim"] += ((prob["rim"][0][br] - y) ** 2).sum()
            s["rim_yesterday"] += ((prob["rim_yesterday"][int(yes[i])][br] - y) ** 2).sum()
            s["rim_weather"] += ((prob["rim_weather"][int(wx[i])][br] - y) ** 2).sum()
            ring = e72.grow(base, rim, int(amt[i]))[~base]
            s["ring_yesterday"] += ((ring.astype(float) - y) ** 2).sum()
        res["fires"][f["key"]] = {"days": len(steps), "burned_cells": s["none"],
                                  "skill": {k: 1 - v / s["none"] for k, v in s.items() if k != "none"}}
        print(f"{f['key']:12s} {len(steps):3d} days", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    fires = res["fires"]
    n = len(fires)
    print(f"\nBrier skill against \"no growth\" (above zero beats doing nothing), {n} fires of 2020-2021\n")
    print("| Forecast | Median skill (quartiles) | Fires with skill above zero | Worst fire | Best fire |")
    print("|---|---|---|---|---|")
    rows = [("ring_yesterday", "Rim ring on yesterday's growth, as a 0/1 map"), *ARMS]
    for k, label in rows:
        v = np.array([f["skill"][k] for f in fires.values()])
        q = np.percentile(v, [25, 50, 75])
        print(f"| {label} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {(v > 0).sum()} of {n} | {v.min():+.3f} "
              f"| {v.max():+.3f} |")
    print("\nFire by fire: on how many the first has the higher skill, and the median difference\n")
    print("| Comparison | First ahead | Second ahead | Median difference |")
    print("|---|---|---|---|")
    label = dict(rows)
    for a, b in (("rim", "edge"), ("rim_yesterday", "rim"), ("rim_weather", "rim_yesterday"), ("rim_weather", "rim")):
        d = np.array([f["skill"][a] - f["skill"][b] for f in fires.values()])
        print(f"| {label[a]} against {label[b].lower()} | {(d > 0).sum()} | {(d < 0).sum()} | {np.median(d):+.4f} |")
    v = np.array([f["skill"][PRIMARY] for f in fires.values()])
    ok = (v > 0).mean() >= 0.8 and np.median(v) >= 0.05
    print(f"\nThe gate: the weather-called rim table has skill above zero on at least 80 % of fires "
          f"({(v > 0).sum()} of {n}) and a median of at least 0.05 ({np.median(v):+.3f}) -> "
          f"{'passes' if ok else 'fails'}")
    t = res["tables"]
    print("\nThe learned tables: share of cells that burn by the next night pass, by distance from the edge that "
          "moved\n")
    print("| Distance | All days | After a day with growth | After a day without | Weather fit calls growth "
          "| calls none |")
    print("|---|---|---|---|---|---|")
    for d in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 40):
        print(f"| {d * 125} m | {t['rim'][0][d]:.3f} | {t['rim_yesterday'][1][d]:.3f} | {t['rim_yesterday'][0][d]:.3f} "
              f"| {t['rim_weather'][1][d]:.3f} | {t['rim_weather'][0][d]:.3f} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="build the training tables' counts and stop (no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run(args.check)
        if r:
            tables(r)
