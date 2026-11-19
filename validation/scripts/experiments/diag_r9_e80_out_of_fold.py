#!/usr/bin/env python
"""After E80 (not pre-registered): the ten weather-term fits scored on the TRAINING fires, out of fold.

E80 compared ten fits on one test set and found the five fast terms alone ahead of all fourteen. The best of ten
on one sample is flattered by the choosing. Here the same ten fits are scored on the 56 fires of 2016-2019 they
were fitted on, each fire's days forecast by fits that did not see that fire (five folds by fire): a second
sample, with no test fire in it.

Usage: python diag_r9_e80_out_of_fold.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e80 as e80  # noqa: E402

if __name__ == "__main__":
    from sklearn.ensemble import HistGradientBoostingClassifier
    fires = e80.load()
    train = {k: t for k, (y, t) in fires.items() if y in e73.TRAIN_YEARS and len(t)}
    keys = sorted(train)
    folds = [keys[i::5] for i in range(5)]
    y = np.concatenate([train[k][:, 1] >= e73.GROWS for held in folds for k in held])
    prob = {}
    for name, _, cols in e80.SETS:
        cols = cols or list(range(2, 2 + e80.NH))
        parts = []
        for held in folds:
            tr = np.vstack([train[k] for k in keys if k not in held])
            m = HistGradientBoostingClassifier(random_state=0).fit(tr[:, cols], tr[:, 1] >= e73.GROWS)
            parts += [m.predict_proba(train[k][:, cols])[:, 1] for k in held]
        prob[name] = np.concatenate(parts)
    base = ((prob["history"] - y) ** 2).mean()
    full = base - ((prob["all"] - y) ** 2).mean()
    print(f"\n{len(keys)} training fires, {len(y)} days, each forecast out of fold\n")
    print("| Fit: history plus | Brier score | AUC | Gain | Share of the full gain |")
    print("|---|---|---|---|---|")
    for name, label, _ in e80.SETS:
        b = ((prob[name] - y) ** 2).mean()
        tail = "| | |" if name == "history" else f"| {base - b:+.4f} | {(base - b) / full:.0%} |"
        print(f"| {'nothing (history only)' if name == 'history' else label} | {b:.4f} | {e73.auc(prob[name], y):.3f} {tail}")
