#!/usr/bin/env python
"""After E84 (not pre-registered): is "ahead of yesterday's long run burns more" true within one fire on one day?

E84's training table says cells ahead of a stretch that ran far yesterday burn about twice as often as cells
ahead of a stretch that ran a little. Out of sample that knowledge added nothing. Two ways the table could come
about: (a) within a fire on a day, the side that ran far yesterday runs again; (b) fires and days that run far
burn more everywhere, which "grew yesterday" already says. Here (a) alone: for every fire-day with enough cells
of both kinds between 250 m and 1 km from the moving edge, the share burned by the next night ahead of medium or
long runs (over 375 m) minus the share ahead of short runs (125 to 375 m). On the training fires and the test
fires separately (two samples).

Usage: python diag_r9_e84_within_day.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e84 as e84  # noqa: E402

MIN = 50

if __name__ == "__main__":
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    print("\n| Fires | Fire-days with both kinds | Far side burns more | Median difference in share burned "
          "| Share burned: far side / near side, pooled | Mantel-Haenszel odds ratio within day |")
    print("|---|---|---|---|---|---|")
    for name, years in (("2016-2019 (training)", e73.TRAIN_YEARS), ("2020-2021 (test)", e73.TEST_YEARS)):
        diffs, tot = [], np.zeros(4)
        num = den = 0.0
        for f in fires:
            if f["year"] not in years:
                continue
            for b, cls, grew, burned in e84.fire_days(f):
                if 1 not in burned:
                    continue
                band = (b >= 2) & (b <= 8)
                hi, lo = band & (cls >= 2), band & (cls == 1)
                if hi.sum() < MIN or lo.sum() < MIN:
                    continue
                y = burned[1]
                a, bb, cc, d = y[hi].sum(), hi.sum() - y[hi].sum(), y[lo].sum(), lo.sum() - y[lo].sum()
                n = a + bb + cc + d
                num += a * d / n
                den += bb * cc / n
                tot += [a, hi.sum(), cc, lo.sum()]
                diffs.append(a / hi.sum() - cc / lo.sum())
        diffs = np.array(diffs)
        print(f"| {name} | {len(diffs)} | {(diffs > 0).sum()} ({(diffs > 0).mean():.0%}), less on {(diffs < 0).sum()} "
              f"| {np.median(diffs):+.3f} | {tot[0] / tot[1]:.3f} / {tot[2] / tot[3]:.3f} | {num / den:.2f} |")
