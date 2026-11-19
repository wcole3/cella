#!/usr/bin/env python
"""After E77 part A (not pre-registered): why did the hundred-fire weather fit not help on the pack at any offset?

1. The same fits on FEDS's own record of the same six fires (real clock, FEDS's masks). If the weather does not
   help there either, the failure is the fit on these fires, not the pack's clock.
2. Without any fit: on the pack's windows, the rank correlation of each gridMET term's day-to-day change with the
   change in ln(1 + growth), by the day paired with the window. E67's test, on a different weather product and a
   daily one.

Usage: python diag_r9_e77_transfer.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e77 as e77  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402


def feds_versions():
    from sklearn.ensemble import HistGradientBoostingClassifier
    train = np.vstack([t for _, t in e73.load().values() if len(t)])
    h, hw = slice(2, 2 + len(e73.HISTORY)), slice(2, None)
    grows = train[:, 1] >= e73.GROWS
    clf_h = HistGradientBoostingClassifier(random_state=0).fit(train[:, h], grows)
    clf_w = HistGradientBoostingClassifier(random_state=0).fit(train[:, hw], grows)
    index = json.loads((e73.DATA / "index.json").read_text())
    rows = {f["campaign_name"]: e73.fire_days(f) for f in index["fires"] if f.get("campaign_fire")}
    print("\n1. The fits on FEDS's own record of the six fires\n")
    print("| Fire | Days | Grows | AUC, history | AUC, history + weather | Weather adds |")
    print("|---|---|---|---|---|---|")
    pooled = np.vstack([rows[f] for f in c.FIRES])
    for name, t in [*[(r9.name(f), rows[f]) for f in c.FIRES], ("All six, pooled", pooled)]:
        y = t[:, 1] >= e73.GROWS
        if y.all() or not y.any():
            print(f"| {name} | {len(t)} | {y.sum()} | | | |")
            continue
        a, b = e73.auc(clf_h.predict_proba(t[:, h])[:, 1], y), e73.auc(clf_w.predict_proba(t[:, hw])[:, 1], y)
        print(f"| {name} | {len(t)} | {y.sum()} | {a:.3f} | {b:.3f} | {b - a:+.3f} |")


def no_fit():
    keys = e77.campaign()
    rows = {f: e77.pack_rows(f, keys[f]) for f in c.FIRES}
    terms = [f"change in {k}" for k in e73.WX]
    sign = {"erc": "+", "vpd": "+", "vs": "+", "rmin": "−", "tmmx": "+", "fm100": "−", "pr": "−"}
    print("\n2. No fit: rank correlation of each term's change with the change in ln(1 + growth), pooled over the "
          f"pack's {sum(len(r) for r in rows.values())} windows, by the gridMET day paired with a window\n")
    print("| Term (expected sign) | " + " | ".join(f"{o:+d}" if o else "0 (re-stamped)" for o in e77.OFFSETS) + " |")
    print("|---|" + "---|" * len(e77.OFFSETS))
    dy = np.concatenate([[np.log1p(x["growth"]) - x["history"][0] for x in rows[f]] for f in c.FIRES])
    right = {o: 0 for o in e77.OFFSETS}
    for j, k in enumerate(e73.WX):
        cells = []
        for o in e77.OFFSETS:
            x = np.concatenate([[x["wx"][o][len(e73.WX) + j] for x in rows[f]] for f in c.FIRES])
            rho = spearmanr(x, dy)[0]
            right[o] += (rho > 0) == (sign[k] == "+")
            cells.append(f"{rho:+.2f}")
        print(f"| {terms[j]} ({sign[k]}) | " + " | ".join(cells) + " |")
    print("| Terms with the expected sign | " + " | ".join(f"{right[o]} of {len(e73.WX)}" for o in e77.OFFSETS) + " |")


if __name__ == "__main__":
    feds_versions()
    no_fit()
