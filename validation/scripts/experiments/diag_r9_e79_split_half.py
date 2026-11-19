#!/usr/bin/env python
"""After E79 (not pre-registered): is "fires whose history is a poor guide gain from weather" a property of the
fire, or of the arithmetic?

E78 reported a rank correlation of -0.68, fire by fire, between the history-only AUC and the weather's AUC gain.
The gain is (weather-aware AUC - history-only AUC), so noise in a fire's history-only AUC pushes the two apart by
construction: a fire whose history AUC came out low by chance shows a gain by chance. Two checks that do not
share noise between the two sides:

1. Odd and even days. The history-only score from a fire's odd days against the weather's gain on its even days,
   and the other way round.
2. First and second half. The weather's Brier gain in a fire's first half against its second half: if "which fit
   is ahead" is a property of the fire, it should carry over. This is also what follow the leader needs.

Usage: python diag_r9_e79_split_half.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e79 as e79  # noqa: E402


def both(y):
    return y.any() and not y.all()


if __name__ == "__main__":
    fires = e73.load()
    train = [t for y, t in fires.values() if y in e73.TRAIN_YEARS and len(t)]
    fits = e79.fit(train)
    rows = []
    for year, t in fires.values():
        if year in e73.TEST_YEARS and len(t) >= 20:
            ph, pw = e79.forecasts(fits, t)
            rows.append((ph, pw, t[:, 1] >= e73.GROWS))
    brier = lambda p, y: ((p - y) ** 2).mean()  # noqa: E731

    def halves(split):
        auc, gain_auc, b, gain_b = [], [], [], []
        for ph, pw, y in rows:
            a, z = split(len(y))
            if both(y[a]) and both(y[z]):
                auc.append((e73.auc(ph[a], y[a]), e73.auc(ph[z], y[z])))
                gain_auc.append((e73.auc(pw[a], y[a]) - e73.auc(ph[a], y[a]), e73.auc(pw[z], y[z]) - e73.auc(ph[z], y[z])))
            b.append((brier(ph[a], y[a]), brier(ph[z], y[z])))
            gain_b.append((brier(ph[a], y[a]) - brier(pw[a], y[a]), brier(ph[z], y[z]) - brier(pw[z], y[z])))
        return np.array(auc), np.array(gain_auc), np.array(b), np.array(gain_b)

    odd_even = lambda n: (np.arange(n) % 2 == 1, np.arange(n) % 2 == 0)  # noqa: E731
    first_second = lambda n: (np.arange(n) < n // 2, np.arange(n) >= n // 2)  # noqa: E731
    rho = lambda x, y: spearmanr(x, y)[0]  # noqa: E731

    auc, gain_auc, b, gain_b = halves(odd_even)
    print(f"\n{len(rows)} test fires with twenty days or more\n")
    print("| Fire by fire, rank correlation of | Same days (as E78) | One side from odd days, the other from even "
          "| Fires |")
    print("|---|---|---|---|")
    same = np.mean([rho(auc[:, i], gain_auc[:, i]) for i in (0, 1)])
    cross = np.mean([rho(auc[:, 0], gain_auc[:, 1]), rho(auc[:, 1], gain_auc[:, 0])])
    print(f"| history-only AUC with the weather's AUC gain | {same:+.2f} | {cross:+.2f} | {len(auc)} |")
    same = np.mean([rho(b[:, i], gain_b[:, i]) for i in (0, 1)])
    cross = np.mean([rho(b[:, 0], gain_b[:, 1]), rho(b[:, 1], gain_b[:, 0])])
    print(f"| history-only Brier score with the weather's Brier gain | {same:+.2f} | {cross:+.2f} | {len(b)} |")
    print(f"| the weather's AUC gain on odd days with the same on even days | | {rho(gain_auc[:, 0], gain_auc[:, 1]):+.2f} "
          f"| {len(auc)} |")
    print(f"| the weather's Brier gain on odd days with the same on even days | | {rho(gain_b[:, 0], gain_b[:, 1]):+.2f} "
          f"| {len(b)} |")
    auc, gain_auc, b, gain_b = halves(first_second)
    print("\n| Fire by fire, first half of the fire's days against the second | Rank correlation | Fires |")
    print("|---|---|---|")
    print(f"| the weather's Brier gain | {rho(gain_b[:, 0], gain_b[:, 1]):+.2f} | {len(b)} |")
    print(f"| the history-only Brier score | {rho(b[:, 0], b[:, 1]):+.2f} | {len(b)} |")
    print(f"| history-only Brier score in the first half with the weather's Brier gain in the second "
          f"| {rho(b[:, 0], gain_b[:, 1]):+.2f} | {len(b)} |")
    ahead = np.sign(gain_b)
    print(f"\nFires where the fit that is ahead (Brier) in the first half is ahead in the second: "
          f"{int((ahead[:, 0] == ahead[:, 1]).sum())} of {len(b)}")
