#!/usr/bin/env python
"""Why the rebuilt model burns too much (Round 9, DS-033, task 1): a read
of E61's reports, no new runs.

Per fire, over every one-day forecast issued after the first observed
perimeter (five seeds): how the model's growth ranks against the real
growth of the same day and against the real growth of the day before;
how spread out each is; whether the over-burn moves with the learned
ignition probability, burn time or the contained fraction; and the
over-burn in the first and second half of the fire.

Usage: python diag_r9_overburn.py
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402


def rows(fire):
    out = []
    for seed in range(5):
        rep = json.loads((r9.E61_DIR / f"{fire}_lead3_seed{seed}.json").read_text())
        w = next(a for a in rep["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == 1)["windows"]
        sc = rep["scores"]
        assert len(w) == len(sc), fire
        out += [(k, w[k]["fc_growth"], w[k]["obs_growth"], w[k - 1]["obs_growth"], sc[k]["p0_mean"],
                 sc[k]["dur_mean"], sc[k]["contained_fraction"]) for k in range(1, len(w))]
    a = np.array(out, float)
    return a[(a[:, 1] > 0) & (a[:, 2] > 0) & (a[:, 3] > 0)]


def rho(x, y):
    return "n/a" if np.ptp(x) == 0 or np.ptp(y) == 0 else f"{spearmanr(x, y)[0]:+.2f}"


if __name__ == "__main__":
    print("| Fire | Forecasts | Model growth against the day's real growth (rank corr.) "
          "| Yesterday's real growth against the day's | Model growth against yesterday's real growth "
          "| Spread of ln real growth (sd) | Spread of ln model growth | Over-burn against ignition probability "
          "| against burn time | against contained fraction | Median over-burn, first half of the fire "
          "| second half | Ignition probability, range of the daily means |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        a = rows(fire)
        k, model, obs, yday, p0, dur, contained = a.T
        over = np.log(model / obs)
        half = statistics.median(k)
        print(f"| {r9.name(fire)} | {len(a)} | {rho(model, obs)} | {rho(yday, obs)} | {rho(model, yday)} "
              f"| {np.log(obs).std():.2f} | {np.log(model).std():.2f} | {rho(over, p0)} | {rho(over, dur)} "
              f"| {rho(over, contained)} | {np.exp(np.median(over[k <= half])):.1f}x "
              f"| {np.exp(np.median(over[k > half])):.1f}x | {p0.min():.2f}–{p0.max():.2f} |")
