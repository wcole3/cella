#!/usr/bin/env python
"""Round 9 diagnostic (DS-063), no model run: how often the weather rate reaches the driver's cap.

The driver sets a member's spread probability to clamp(p0 * decay * exp(rate_gain * z), 0, 1): above one the rate
is discarded. From the reports of E122's promoted arm and E125's forecast arm: every final member's p0 and gain
against every window's index of its fire (the decay, at most one, is left out, so the shares are upper bounds).

Usage: python diag_r9_clamp.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e122 as e122  # noqa: E402

c = e122.c
RUNS = {("own", "scan"): ("exp122_weather_rate_scan", "gene", "rate_own.json"),
        ("own", "test"): ("exp122_weather_rate", "gene", "rate_own.json"),
        ("gfs", "scan"): ("exp125_rate_forecast_scan", "gfs", "rate_gfs.json"),
        ("gfs", "test"): ("exp125_rate_forecast", "gfs", "rate_gfs.json")}


def main():
    _, train, test, _ = e122.fires()
    print("| Index | Fires | Members' p0, median (5th to 95th) | Factor exp(g z), median (5th to 95th, largest) | "
          "Rate p0 x factor, 95th and 99th | Share at or over 0.5 | Share at or over 1 | Fires with any at 1 |")
    print("|---|---|---|---|---|---|---|---|")
    for (arm, which), (folder, tag, name) in RUNS.items():
        p0s, facs, rates, fires_hit = [], [], [], 0
        keys = train if which == "scan" else test
        for k in keys:
            z = np.array(json.loads((c.VARIANTS / e122.VARIANT / k / name).read_text())["lead1"], float)
            hit = False
            for s in range(5):
                rep = json.loads((c.EXP / folder / f"{k}_{tag}_seed{s}.json").read_text())
                p0 = np.array([m["model.p0"]["Float"] for m in rep["final_genomes"]])
                g = np.array([m["rate_gain"]["Float"] for m in rep["final_genomes"]])
                fac = np.exp(np.outer(g, z))
                rate = p0[:, None] * fac
                p0s.append(p0), facs.append(fac.ravel()), rates.append(rate.ravel())
                hit |= bool((rate >= 1).any())
            fires_hit += hit
        p0s, facs, rates = np.concatenate(p0s), np.concatenate(facs), np.concatenate(rates)
        q = lambda v, ps: [float(np.percentile(v, p)) for p in ps]  # noqa: E731
        a, b, d = q(p0s, (50, 5, 95)), q(facs, (50, 5, 95)), q(rates, (95, 99))
        print(f"| {arm} | {which}, {len(keys)} | {a[0]:.2f} ({a[1]:.2f} to {a[2]:.2f}) | {b[0]:.2f} ({b[1]:.2f} to "
              f"{b[2]:.2f}, {facs.max():.1f}) | {d[0]:.2f}, {d[1]:.2f} | {(rates >= 0.5).mean():.3f} | "
              f"{(rates >= 1).mean():.4f} | {fires_hit} of {len(keys)} |")


if __name__ == "__main__":
    main()
