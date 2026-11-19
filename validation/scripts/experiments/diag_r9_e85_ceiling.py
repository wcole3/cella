#!/usr/bin/env python
"""After E85 (not pre-registered): how much Brier skill is there to win, and where?

Three tables have now failed to improve on "distance from the edge that moved, split by yesterday" (E75's weather
split, E84, E85). Before another is tried: what is the most a forecast could score if it knew things no forecast
knows? Each line below hands the table more of the truth of the day being forecast, and none of them knows
*which side* of the fire burns:

  the table                 E83's reference (a real forecast)
  + the day's true amount   the table's odds scaled, for that fire-day, so that they add up to the cells that
                            really burned (capped at 1): a perfect forecast of how much, the table's idea of where
  + the day's true depth    for that fire-day, the true share burned at each distance from the moving edge: a
                            perfect forecast of how much and how deep, the same all round the edge

What is left between the last line and 1 is direction: which stretches of the edge run. On the training fires and
the test fires separately (the reference table is counted on the training fires, so its training row is in
sample; the two oracle rows use no table fit beyond that).

Usage: python diag_r9_e85_ceiling.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e85 as e85  # noqa: E402
import r9_common as r9  # noqa: E402

D = e85.D


def scaled(p, n, total):
    """`p` per distance bin scaled by one factor so that sum(n * p) = total, capped at 1 (bisection)."""
    if total <= 0 or (n * p).sum() <= 0:
        return np.zeros_like(p)
    lo, hi = 0.0, 1e6
    for _ in range(60):
        mid = (lo + hi) / 2
        if (n * np.minimum(mid * p, 1.0)).sum() < total:
            lo = mid
        else:
            hi = mid
    return np.minimum(hi * p, 1.0)


if __name__ == "__main__":
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        prob = e85.probabilities(e85.count(train))[e85.PRIMARY]
    print("\nMedian over fires of the Brier skill against \"no growth\" (quartiles)\n")
    print("| Fires | Days ahead | The table | + the day's true amount | + the day's true depth | Left for direction |")
    print("|---|---|---|---|---|---|")
    for name, years in (("2016-2019 (the table's own)", e73.TRAIN_YEARS), ("2020-2021 (unseen)", e73.TEST_YEARS)):
        rows = {lead: [] for lead in r9.LEADS}
        for f in fires:
            if f["year"] not in years:
                continue
            s = {lead: np.zeros(5) for lead in r9.LEADS}          # forecasts, burned, table, amount, depth
            for b, cls, state, burned in e85.fire_days(f):
                n = np.bincount(b, minlength=D).astype(float)
                for lead, y in burned.items():
                    t = np.bincount(b, weights=y, minlength=D)
                    sse = lambda p: (t * (1 - p) ** 2 + (n - t) * p ** 2).sum()  # noqa: E731
                    ref = prob[lead][0][state]
                    depth = np.where(n > 0, t / np.maximum(n, 1), 0.0)
                    s[lead] += [1, t.sum(), sse(ref), sse(scaled(ref, n, t.sum())), sse(depth)]
            for lead, x in s.items():
                if x[0] >= e85.MIN_FORECASTS and x[1] > 0:
                    rows[lead].append(1 - x[2:] / x[1])
        for lead in r9.LEADS:
            v = np.array(rows[lead])
            q = np.percentile(v, [25, 50, 75], axis=0)
            cell = lambda j: f"{q[1, j]:+.3f} ({q[0, j]:+.3f} to {q[2, j]:+.3f})"  # noqa: E731
            print(f"| {name} | {lead} | {cell(0)} | {cell(1)} | {cell(2)} | {1 - q[1, 2]:.3f} |")
