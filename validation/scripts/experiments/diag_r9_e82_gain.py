#!/usr/bin/env python
"""After E82 (not pre-registered): does the model's addition to distance (E76's second gate) change with the wind
it is given? The same five-fire tables as E76, counted on each wind arm's own reports.

Usage: python diag_r9_e82_gain.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

ARMS = {"the pack's daily wind (E76)": "exp76_model_vs_table", "airport, whole window": "exp82_wind_station",
        "HRRR, burning hours": "exp82_wind_afternoon"}

if __name__ == "__main__":
    out = {}
    for label, d in ARMS.items():
        hist = {}
        for fire in c.FIRES:
            hist[fire] = {lead: [] for lead in r9.LEADS}
            for seed in range(5):
                rep = json.loads((c.EXP / d / f"{fire}_lead3_seed{seed}.json").read_text())
                for lead in r9.LEADS:
                    ps = [p for p in rep["lead"]["probability"] if p["lead"] == lead]
                    hist[fire][lead].append((sum(np.array(p["hist_cells"], float) for p in ps),
                                             sum(np.array(p["hist_burned"], float) for p in ps)))
        out[label] = e76.five_fire_tables(hist)
    for lead in r9.LEADS:
        print(f"\nGain of distance x the model's probability over distance alone, {lead} observation(s) ahead (tables "
              "from the other five fires, the same wind arm)\n")
        print("| Wind given to the model | " + " | ".join(r9.name(f) for f in c.FIRES) + " | Mean |")
        print("|---|" + "---|" * (len(c.FIRES) + 1))
        for label, t in out.items():
            g = [t[f][lead]["five_both"] - t[f][lead]["five_distance"] for f in c.FIRES]
            print(f"| {label} | " + " | ".join(f"{x:+.3f}" for x in g) + f" | {np.mean(g):+.3f} |")
