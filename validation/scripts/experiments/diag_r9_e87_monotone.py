#!/usr/bin/env python
"""After E87 (not pre-registered; asked for by DS-045): the ground used in the simplest way only.

E87's trees were free to use fourteen ground features any way they liked and did worse than without them. Here
the three barrier features alone, and the learner is only allowed to *lower* a cell's odds as more of the ground
(under it, around it, between it and the edge) cannot burn. Same cells, same split, same scoring as E87.

Usage: python diag_r9_e87_monotone.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e86 as e86  # noqa: E402
import exp_r9_e87 as e87  # noqa: E402
import r8_common as c  # noqa: E402

if __name__ == "__main__":
    from sklearn.ensemble import HistGradientBoostingClassifier
    tr = np.load(c.EXP / "exp87_cells_train.npz")
    te = np.load(c.EXP / "exp87_cells_test.npz")
    tr, te, te_days = tr["rows"], te["rows"], te["days"]
    out = {}
    for name, feats, mono in (("geometry", e87.GEOMETRY, None),
                              ("barriers, any use", (*e87.GEOMETRY, *e87.BARRIERS), None),
                              ("barriers, may only lower the odds", (*e87.GEOMETRY, *e87.BARRIERS),
                               [0] * len(e87.GEOMETRY) + [-1] * len(e87.BARRIERS))):
        cols = [e87.F0 + e87.FEATURES.index(k) for k in feats]
        m = HistGradientBoostingClassifier(random_state=0, monotonic_cst=mono).fit(
            tr[:, cols], tr[:, e87.Y] > 0, sample_weight=tr[:, e87.W])
        out[name] = e86.skills(te, te_days, m.predict_proba(te[:, cols])[:, 1])
    base = np.array(list(out["geometry"].values()))
    print("| Trees | Median skill | Above the geometry-only trees on | Median gain (quartiles) |")
    print("|---|---|---|---|")
    for name, s in out.items():
        x = np.array(list(s.values()))
        g = np.percentile(x - base, [25, 50, 75])
        tail = "| |" if name == "geometry" else f"{((x - base) > 0).sum()} of {len(x)} | {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) |"
        print(f"| {name} | {np.median(x):+.3f} | {tail}")
