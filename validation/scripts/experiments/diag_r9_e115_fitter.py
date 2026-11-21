#!/usr/bin/env python
"""Diagnostic after E115 (DS-044, not registered): is the weather bound's gain the weather or the fitter?

Found while checking E115 against E106: dropping 10 of 4905 training forecasts moves the night-before amount
forecast by a median 0.004 per test fire (the mean of the two by 0.002) and the own-weather one by 0.0002. The two
are fitted differently (E100 on, noted in E106's write-up and never controlled): the night-before fit is gradient
boosted trees averaged with base rates; the own-weather fit and E115's three forecast-fed forms are logistic.

Here the night-before inputs are put through the same logistic fit ("night, logistic"), so every weather arm has a
reference that differs from it in the weather alone. Two samples of each record (rule 10): FEDS, the training fires
five-fold by fire and the fires of 2020-2021; the second record, its fires of 2020-2021 and those of 2017-2019
five-fold by fire.

Arms, all as the mean with yesterday's share:
  mean            E105's: night-before weather, trees and base rates
  night, logistic night-before weather, the logistic fit
  raw / anomaly / bound-fit   E115's forms
  own weather     E106's bound

Usage: python diag_r9_e115_fitter.py
Writes: results/experiments/diag115_fitter.json
"""
import json

import numpy as np

import exp_r9_e115 as e115

e104, c, r9 = e115.e104, e115.c, e115.r9
ARMS = ("mean_logit", "mean_raw", "mean_anomaly", "mean_boundfit", "mean_perfect")
NAME = {"mean_logit": "night, logistic", "mean_raw": "raw", "mean_anomaly": "anomaly", "mean_boundfit": "bound-fit",
        "mean_perfect": "own weather"}


def fit_score(train, test):
    out = e115.fit_score(train, test)
    got = e104.fit_score(e115.swap(train, "night"), e115.swap(test, "night"))
    for fire, leads in got.items():
        for lead, by in leads.items():
            out[fire][lead]["all"]["mean_logit"] = by["all"]["mean_perfect"]
            out[fire][lead]["all"]["amount_logit"] = by["all"]["amount_perfect"]
    return out


def show(scores, title):
    print(f"\n{title}\n")
    print("| Days ahead | Fires | " + " | ".join(f"{NAME[a]}, over the mean" for a in ARMS) + " | "
          + " | ".join(f"{NAME[a]}, over night logistic" for a in ARMS[1:]) + " |")
    print("|---|---|" + "---|" * (2 * len(ARMS) - 1))
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        cells = []
        for ref, arms in (("mean", ARMS), ("mean_logit", ARMS[1:])):
            for a in arms:
                g = np.array([r[a] - r[ref] for r in rows])
                cells.append(f"{np.median(g):+.4f}, {(g > 0).sum()}")
        print(f"| {lead} | {len(rows)} | " + " | ".join(cells) + " |")


def main():
    data, train, test, _, _ = e115.load()
    rows = lambda keys: e115.usable([x for k in keys for x in data[k]])  # noqa: E731
    res = {"scan": {}}
    for fold in range(5):
        held = [k for i, k in enumerate(train) if i % 5 == fold]
        res["scan"].update(fit_score(rows([k for k in train if k not in held]), rows(held)))
    res["feds"] = fit_score(rows(train), rows(test))
    second, train2, test2 = e115.load_second()
    rows2 = lambda keys: e115.usable([x for k in keys for x in second[k]])  # noqa: E731
    res["second"] = fit_score(rows2(train2), rows2(test2))
    res["second_scan"] = {}
    for fold in range(5):
        held = [k for i, k in enumerate(train2) if i % 5 == fold]
        res["second_scan"].update(fit_score(rows2([k for k in train2 if k not in held]), rows2(held)))
    (c.EXP / "diag115_fitter.json").write_text(json.dumps(res, indent=1))
    print("Median over fires of the gain (fires above zero); every arm is the mean with yesterday's share.")
    show(res["scan"], f"The training fires, five-fold by fire ({len(train)} fires)")
    show(res["feds"], "The FEDS fires of 2020-2021")
    show(res["second"], "The second record, fires of 2020-2021 (flights)")
    show(res["second_scan"], f"The second record, its fires of 2017-2019 five-fold by fire ({len(train2)} fires, filed "
         "perimeters)")


if __name__ == "__main__":
    main()
