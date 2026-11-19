#!/usr/bin/env python
"""E74 (Round 9, DS-018): a ring that knows when not to grow. TEST_PLAN v3.11.

On the hundred-fire set "no growth" beats every ring on the whole-mask
score, because a fire adds nothing on half its days and a ring that
always adds yesterday's growth pays for it (E72). E73 found a fit that
ranks "does the fire grow tomorrow" at AUC 0.894 from the fire's recent
growth and the day's weather. Here that fit sets the ring's amount, and
the result is scored on the map.

Forecast day by day on the 44 fires of 2020-2021, with everything fitted
on the 56 fires of 2016-2019: issued at the night pass that opens a
local day, scored at the night pass that closes it. Every day up to the
fire's last detection counts, the days it does not grow included. The
shape is always the rim ring (even, from the edge that last moved, one
day of it). Amounts:

  no growth          nothing
  yesterday          yesterday's growth (E72's forecaster; nothing if the fire did not grow yesterday)
  trees, history     boosted trees' median forecast of the day's growth from the last three days' growth, age, area
  trees, + weather   the same with the day's weather and its change (the day's own weather: a perfect forecast)
  gated, + weather   yesterday's growth (the mean of the last three days' if yesterday was nothing) when the
                     E73 classifier with weather gives the fire at least an even chance of growing; else nothing
  the truth          the observed growth: a ceiling

Scores per fire: cumulative IoU (mean over days); strict IoU and
tolerant F1 at 375 m on new fire (pooled over days, a forecast on a day
the fire did not grow counting against it).

Usage: python exp_r9_e74.py [--table]
Writes: results/experiments/exp74_gated_ring.json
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
import r8_common as c  # noqa: E402

OUT = "exp74_gated_ring.json"
ARMS = (("none", "No growth"), ("yesterday", "Yesterday's growth"), ("trees_history", "Trees, history"),
        ("trees_weather", "Trees, history + weather"), ("gated_weather", "Gated by the weather fit"),
        ("truth", "Handed the observed growth"))
PRIMARY = "gated_weather"


def fit(train):
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    tr = np.vstack([t for t in train if len(t)])
    h, hw = slice(2, 2 + len(e73.HISTORY)), slice(2, None)
    y = np.log1p(tr[:, 1])
    reg = {"trees_history": (h, HistGradientBoostingRegressor(random_state=0, loss="absolute_error").fit(tr[:, h], y)),
           "trees_weather": (hw, HistGradientBoostingRegressor(random_state=0, loss="absolute_error").fit(tr[:, hw], y))}
    clf = HistGradientBoostingClassifier(random_state=0).fit(tr[:, hw], tr[:, 1] >= e73.GROWS)
    return reg, clf


def amounts(table, reg, clf):
    """Forecast growth, cells, per row and arm."""
    yesterday = np.expm1(table[:, 2])
    last3 = np.expm1(table[:, 2:5]).mean(1)
    grows = clf.predict_proba(table[:, 2:])[:, 1] >= 0.5
    out = {"none": np.zeros(len(table)), "yesterday": yesterday, "truth": table[:, 1],
           "gated_weather": np.where(grows, np.where(yesterday > 0, yesterday, last3), 0.0)}
    for name, (cols, model) in reg.items():
        out[name] = np.maximum(np.expm1(model.predict(table[:, cols])), 0.0)
    return {k: np.rint(v).astype(int) for k, v in out.items()}


def run_fire(f, table, steps, reg, clf):
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    eight = np.ones((3, 3), bool)
    amt = amounts(table, reg, clf)
    rows = {name: [] for name, _ in ARMS}
    for i, (a, b) in enumerate(steps):
        base, obs = (arrival >= 0) & (arrival <= a), (arrival >= 0) & (arrival <= b)
        edge = base & ndimage.binary_dilation(~base, eight)
        last = int(arrival[base].max())
        day = base & (arrival >= last - 1)
        seed = edge & day if (edge & day).any() else edge
        for name, _ in ARMS:
            rows[name].append(e72.counts(base, obs, e72.grow(base, seed, int(amt[name][i]))))
    return {name: e72.pool(r) for name, r in rows.items()}


def run():
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    data = {f["key"]: e73.fire_days(f, with_steps=True) for f in fires}
    reg, clf = fit([data[f["key"]][0] for f in fires if f["year"] in e73.TRAIN_YEARS])
    res = {}
    for f in fires:
        if f["year"] in e73.TEST_YEARS and len(data[f["key"]][0]) >= 5:
            table, steps = data[f["key"]]
            res[f["key"]] = {"area_km2": f["final_km2"], "days": len(steps),
                             "grew": int((table[:, 1] >= e73.GROWS).sum()), "scores": run_fire(f, table, steps, reg, clf)}
            print(f"{f['key']:12s} {len(steps):3d} days", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    n = len(res)
    days, grew = sum(v["days"] for v in res.values()), sum(v["grew"] for v in res.values())
    print(f"\n{n} fires of 2020-2021, {days} forecast days, the fire grew (0.8 km2 or more) on {grew} of them\n")
    print("Median over fires (lower and upper quartile); each fire's score pooled over all its days\n")
    print("| Amount | Cumulative IoU | Strict IoU on new fire | Tolerant F1 on new fire | Forecast growth / observed |")
    print("|---|---|---|---|---|")
    for name, label in ARMS:
        cells = []
        for key in ("cum_iou", "iou", "f1", "growth_ratio"):
            vals = [v["scores"][name][key] for v in res.values() if v["scores"][name][key] is not None]
            if name == "none" and key != "cum_iou":
                cells.append("—")
                continue
            q = np.percentile(vals, [25, 50, 75])
            cells.append(f"{q[1]:.3f} ({q[0]:.3f}–{q[2]:.3f})")
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("\nFire by fire: on how many fires the first is above the second (cumulative IoU: at all; tolerant F1: by "
          "more than 0.02), and the median difference\n")
    print("| Comparison | Score | First ahead | Second ahead | Median difference |")
    print("|---|---|---|---|---|")
    pairs = [("gated_weather", "none"), ("yesterday", "none"), ("trees_weather", "none"), ("truth", "none"),
             ("gated_weather", "yesterday"), ("trees_weather", "trees_history"), ("trees_weather", "yesterday")]
    label = dict(ARMS)
    for a, b in pairs:
        d = np.array([v["scores"][a]["cum_iou"] - v["scores"][b]["cum_iou"] for v in res.values()])
        print(f"| {label[a]} against {label[b].lower()} | cumulative IoU | {(d > 0).sum()} | {(d < 0).sum()} "
              f"| {np.median(d):+.4f} |")
        if b != "none":
            d = np.array([v["scores"][a]["f1"] - v["scores"][b]["f1"] for v in res.values()
                          if v["scores"][a]["f1"] is not None and v["scores"][b]["f1"] is not None])
            print(f"| | tolerant F1 | {(d > 0.02).sum()} | {(d < -0.02).sum()} | {np.median(d):+.3f} |")
    d = np.array([v["scores"][PRIMARY]["cum_iou"] - v["scores"]["none"]["cum_iou"] for v in res.values()])
    f1 = np.array([v["scores"][PRIMARY]["f1"] - v["scores"]["yesterday"]["f1"] for v in res.values()
                   if v["scores"][PRIMARY]["f1"] is not None and v["scores"]["yesterday"]["f1"] is not None])
    ok = (d >= 0).mean() >= 0.6 and np.median(f1) >= -0.02
    print(f"\nThe gate: the gated ring is at or above \"no growth\" on cumulative IoU on at least 60 % of fires "
          f"({(d >= 0).sum()} of {n}) and its median tolerant F1 is not more than 0.02 below \"yesterday's growth\" "
          f"({np.median(f1):+.3f}) -> {'passes' if ok else 'fails'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    tables(json.loads((c.EXP / OUT).read_text()) if args.table else run())
