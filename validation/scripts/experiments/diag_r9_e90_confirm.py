#!/usr/bin/env python
"""E90's confirmation, in full: the promoted prior floor against the default on the 44 test fires.

Beside the raw-map skill that `exp_r9_e90.py --confirm` prints: E88's four forecasters (tables counted on the 47
training fires of the same arm), and the mask scores of the model's consensus (tolerant F1, strict and cumulative
IoU, forecast growth over observed), default against the promoted arm, seeds 0-4.

Usage: python diag_r9_e90_confirm.py [ARM]
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

if __name__ == "__main__":
    arm = sys.argv[1] if len(sys.argv) > 1 else "floor002"
    dirs = {"default": c.EXP / "exp88_model_hundred", arm: c.EXP / f"exp90_confirm_{arm}"}
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
    scored = {}
    for name, d in dirs.items():
        data = {k: [e88.load(d / f"{k}_lead3_seed{s}.json", e88.VARIANT, k) for s in e88.SEEDS] for k in index}
        scored[name] = e88.score(data, train, test)
    for lead in r9.LEADS:
        print(f"\n{lead} observation(s) ahead, 44 test fires: median Brier skill over \"no growth\" (fires above zero)\n")
        print(f"| Forecaster | Default prior | {arm} | Fires where {arm} is higher | Median change |")
        print("|---|---|---|---|---|")
        for key, label in e88.LABEL:
            a = np.array([scored["default"][k][lead][key] for k in test if lead in scored["default"][k]])
            b = np.array([scored[arm][k][lead][key] for k in test if lead in scored[arm][k]])
            print(f"| {label} | {np.median(a):+.3f} ({(a > 0).sum()}) | {np.median(b):+.3f} ({(b > 0).sum()}) "
                  f"| {(b > a).sum()} of {len(a)} | {np.median(b - a):+.4f} |")
        a = np.array([scored["default"][k][lead]["both"] - scored["default"][k][lead]["distance"] for k in test
                      if lead in scored["default"][k]])
        b = np.array([scored[arm][k][lead]["both"] - scored[arm][k][lead]["distance"] for k in test
                      if lead in scored[arm][k]])
        print(f"| Gain of distance x probability over distance | {np.median(a):+.4f} ({(a > 0).sum()}) "
              f"| {np.median(b):+.4f} ({(b > 0).sum()}) | {(b > a).sum()} of {len(a)} | {np.median(b - a):+.4f} |")
    print("\nThe model's consensus as a mask, one observation ahead, 44 test fires: median over fires of the mean "
          "over seeds\n")
    print(f"| Score | Default prior | {arm} | Fires where {arm} is higher | Rim ring on yesterday's growth |")
    print("|---|---|---|---|---|")
    rows = {name: {} for name in dirs}
    ring = {}
    for name, d in dirs.items():
        for k in test:
            per_seed = []
            for s in e88.SEEDS:
                rep = json.loads((d / f"{k}_lead3_seed{s}.json").read_text())
                w = {(a["arm"], a["lead"]): a["windows"] for a in rep["lead"]["arms"]}
                per_seed.append(r9.pool(w[("consensus", 1)]))
                if name == "default" and s == 0:
                    ring[k] = r9.pool(w[("rim_yesterday", 1)])
            rows[name][k] = {m: statistics.mean(p[m] for p in per_seed if p[m] is not None)
                             for m in ("f1", "iou", "cum_iou", "growth_ratio")
                             if any(p[m] is not None for p in per_seed)}
    for m, label in (("f1", "Tolerant F1 (375 m) on new fire"), ("iou", "Strict IoU on new fire"),
                     ("cum_iou", "Cumulative IoU"), ("growth_ratio", "Forecast growth / observed")):
        ks = [k for k in test if m in rows["default"][k] and m in rows[arm][k]]
        a, b = (np.array([rows[n][k][m] for k in ks]) for n in ("default", arm))
        rr = np.array([ring[k][m] for k in ks if ring[k][m] is not None])
        print(f"| {label} | {np.median(a):.3f} | {np.median(b):.3f} | {(b > a).sum()} of {len(ks)} | {np.median(rr):.3f} |")
