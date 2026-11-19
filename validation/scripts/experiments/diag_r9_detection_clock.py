#!/usr/bin/env python
"""Which of our masks does each satellite pass belong to? (Round 9, after
E70; a count from `feds.json` and the truth, no forecaster.)

E67 put the truth's lag at 34 h from the time FEDS's *perimeter* first
holds each cell. E70's hot-rim shapes need something finer: when a pass
detects new fire, is that fire already inside our mask of that label,
inside our mask's last day of growth, or still outside it?

For each fire and each candidate lag L: take every new fire pixel whose
real time falls in the 12 h up to (label of mask k) + L, for every k
after the first, and sort its cell by our masks:

  old      inside mask k-1 (burned before our last window)
  current  inside mask k but not k-1 (our last window's growth)
  ahead    outside mask k, inside our final mask (fire our mask k does not yet have)
  never    outside our final mask

At the right lag "current" is as large as it gets and "ahead" is small.
A lag that is too long shows as "ahead": the pass saw tomorrow's fire.

Usage: python diag_r9_detection_clock.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

LAGS = (10, 22, 34, 46, 58)


def shares(fire):
    r9.old_clock_only()
    root = c.scenario_root(r9.VARIANT) / fire
    truth = json.loads((root / "truth.json").read_text())
    feds = json.loads((root / "feds.json").read_text())
    arrival = np.array(truth["arrival_hours"])
    obs = truth["observed_at"]
    pix = [(h, cell) for row in feds["newfirepix"] for h, cell in zip(row["hours"], row["cells"])]
    hours, cells = np.array([p[0] for p in pix]), np.array([p[1] for p in pix])
    final = arrival >= 0
    out = {}
    for lag in LAGS:
        n = {"old": 0, "current": 0, "ahead": 0, "never": 0}
        for k in range(1, len(obs)):
            sel = cells[(hours > obs[k] + lag - 12) & (hours <= obs[k] + lag)]
            a = arrival[sel]
            n["old"] += int(((a >= 0) & (a <= obs[k - 1])).sum())
            n["current"] += int(((a > obs[k - 1]) & (a <= obs[k])).sum())
            n["ahead"] += int((a > obs[k]).sum())
            n["never"] += int((~final[sel]).sum())
        total = sum(n.values())
        out[lag] = {key: v / total for key, v in n.items()} | {"pixels": total}
    return out


if __name__ == "__main__":
    print("| Fire | " + " | ".join(f"+{lag} h: old / current / ahead / never (pixels)" for lag in LAGS) + " |")
    print("|---|" + "---|" * len(LAGS))
    for fire in c.FIRES:
        s = shares(fire)
        print(f"| {r9.name(fire)} | " + " | ".join(
            f"{s[lag]['old']:.0%} / {s[lag]['current']:.0%} / {s[lag]['ahead']:.0%} / {s[lag]['never']:.0%} "
            f"({s[lag]['pixels']})" for lag in LAGS) + " |")
