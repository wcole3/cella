#!/usr/bin/env python
"""Diagnostic after E120 (DS-062, not registered): does a record's history hold the window's weather?

E120's first question. On the paired nights (E119), for each record: how much of the window's weather beyond the
night before's (window mean minus the night before's level) do the fit's seven history terms explain, on top of
the night-before weather terms the fit already reads? Out of fold by fire (five folds), ridge regression on
standardised inputs; R2 over the pooled held forecasts. Two samples: the fires of 2017-2019 and of 2020-2021.

Usage: python diag_r9_e120_history.py
"""
import numpy as np
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import exp_r9_e119 as e119

e73, r9, HIST = e119.e73, e119.r9, e119.e115.HIST
TERMS = ("vpd", "vs", "rmin", "tmmx")


def r2(x, y, fires):
    keys = sorted(set(fires))
    pred = np.zeros_like(y)
    for fold in range(5):
        held = np.isin(fires, [k for i, k in enumerate(keys) if i % 5 == fold])
        model = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 11))).fit(x[~held], y[~held])
        pred[held] = model.predict(x[held])
    return 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()


def main():
    pairs, _, train, test = e119.load()
    n = len(e73.WX)
    print("R2 out of fold by fire of the window's weather beyond the night before's: from the night-before weather "
          "terms / with the record's history terms added (second record | FEDS)")
    for label, keys in (("fires of 2017-2019 (filed)", train), ("fires of 2020-2021 (flights)", test)):
        print(label)
        for lead in r9.LEADS:
            ps = [(k, p) for k in keys for p in pairs[k] if p[0]["lead"] == lead]
            fires = np.array([k for k, _ in ps])
            cells = []
            for t in TERMS:
                i = e73.WX.index(t)
                y = np.array([p[0]["perfect"][HIST + i] - p[0]["night"][HIST + i] for _, p in ps], float)
                wx = np.array([p[0]["night"][HIST:] for _, p in ps], float)
                assert wx.shape[1] == 2 * n
                base = r2(wx, y, fires)
                with_h = [r2(np.hstack([wx, np.array([p[j]["night"][:HIST] for _, p in ps], float)]), y, fires)
                          for j in (0, 1)]
                cells.append(f"{t} {base:+.2f} / {with_h[0]:+.2f} | {with_h[1]:+.2f}")
            print(f"  {lead} day(s), {len(ps)} pairs: " + "; ".join(cells))


if __name__ == "__main__":
    main()
