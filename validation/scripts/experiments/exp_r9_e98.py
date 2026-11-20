#!/usr/bin/env python
"""E98 (Round 9, DS-050): a forecast of the amount, mixed into the table. TEST_PLAN v3.37.

E97: a distance table told which of four classes a fire's advance really
fell in gains +0.08 over the grew-or-not table on unseen fires; told
yesterday's class, +0.009 at one day and +0.0025 at three. A table that
commits to one class cannot hedge. Here a forecaster gives a probability
to each class of the advance over the forecast's window, and the cell's
probability is the mixture of the true-amount tables under it:

    p(cell) = sum over classes k of P(class k) x share burned at the cell's distance in class k

Forecasts: every night pass of a fire from its fourth day, with gridMET
weather on file for the day before and every day of the window (E73's
days), read one, two and three night passes on. Everything is counted
and fitted on the FEDS fires of 2016-2019 and scored on those of
2020-2021. Classes of the advance (cells gained over cells on the edge):
under 50 cells gained; then four, cut at the training quartiles for that
lead. Predictors:

  history          ln(1 + cells gained) on each of the last three days, yesterday's advance, the fire's age in
                   days, ln area, ln edge
  night before     history + the weather of the day before the window (seven gridMET terms and their change
                   from the day before that): what is known when the forecast is issued
  perfect weather  history + the window's own weather (the seven terms' mean over its days, and the first
                   day's change): an upper bound on what weather can add

Class forecasters:

  by yesterday     the training frequency of each class after a day that grew and after one that did not
                   (the grew-or-not table in mixture form)
  trees            scikit-learn HistGradientBoostingClassifier, defaults, seed 0, as E73 (the pre-check: seen
                   to be worse than the reference inside the training fires)
  trees, half      the trees' probabilities averaged with "by yesterday"'s
  logistic         multinomial logistic regression on standardised predictors (C = 1), the plainest fit

Beside them: the grew-or-not table (the reference, counted on these
forecasts), E97's table on yesterday's class, and the true class (the
ceiling).

The scan is five-fold by fire inside the training fires (`--scan`); an
arm goes to the test fires only by the plan's promotion rule
(`--confirm ARM`).

Usage: python exp_r9_e98.py --scan | --confirm ARM | --table
Writes: results/experiments/exp98_scan.json, exp98_amount_forecast.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e97 as e97  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp98_amount_forecast.json"
SCAN = "exp98_scan.json"
D = e97.D
K = 5                                           # no growth + four classes of advance
FEATS = ("history", "night", "perfect")         # E99 adds predictor sets by calling set_feats()


def set_feats(feats):
    global FEATS, FITS, ARMS
    FEATS = tuple(feats)
    FITS = {f"{kind}_{feat}": (kind, feat) for kind in ("trees", "half", "logit") for feat in FEATS}
    ARMS = ("state", "yesterday", "base", *FITS, "true")


set_feats(FEATS)
GATE_SHARE, GATE_GAIN = 0.6, 0.01
FIRST_DAY = 3                                   # a fire's fourth night pass, as E73


def forecasts(f):
    """One fire's forecasts: per night pass from the fourth, per lead with weather on file: the cells and burned
    cells by distance bin, the predictors, yesterday's gain and advance and the true gain and advance."""
    wx = json.loads((e73.DATA / "weather" / f"{f['key']}.json").read_text())
    day_of = {d: i for i, d in enumerate(wx["day"])}
    level = lambda i: [wx[k][i] for k in e73.WX]  # noqa: E731
    out = []
    for row in e97.passes(f):
        w = day_of.get(row["date"])
        if row["day"] < FIRST_DAY or w is None or w < 2:
            continue
        g = [math.log1p(x) for x in row["gains"][::-1]]
        hist = [*g, row["adv1"], row["day"], math.log(max(row["area"], 1)), math.log(row["rim_n"])]
        before, before2 = level(w - 1), level(w - 2)
        if any(x is None for x in before + before2):
            continue
        night = [*before, *[a - b for a, b in zip(before, before2)]]
        act = [*[math.log1p(max(x, 0.0)) for x in row["steps12"]], *[math.log1p(x) for x in row["pix12"]],
               row["steps12"][-1] / max(row["gain1"], 1.0)]
        for lead, y in row["burned"].items():
            days = [level(w + j) if w + j < len(wx["day"]) else [None] for j in range(lead)]
            if any(x is None for d in days for x in d):
                continue
            perfect = [*np.mean(np.array(days, float), 0), *[a - b for a, b in zip(days[0], before)]]
            out.append({"fire": f["key"], "lead": lead,
                        "n": np.bincount(row["bins"], minlength=D).astype(float),
                        "b": np.bincount(row["bins"], weights=y, minlength=D),
                        "history": hist, "night": hist + night, "perfect": hist + perfect,
                        "activity": hist + act, "activity_night": hist + act + night,
                        "gain1": row["gain1"], "adv1": row["adv1"],
                        "gain": row["true_gain"][lead], "adv": row["true"][lead]})
    return out


def klass(gain, adv, edges):
    return 0 if gain < e73.GROWS else 1 + int(np.searchsorted(edges, adv, side="right"))


def fit_score(train, test):
    """Tables and class forecasters from `train`; squared errors of every arm on each forecast of `test`.
    Returns {fire: {lead: {arm: skill}}}."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    res = {}
    for lead in r9.LEADS:
        tr = [x for x in train if x["lead"] == lead]
        te = [x for x in test if x["lead"] == lead]
        grew = [x for x in tr if x["gain"] >= e73.GROWS]
        edges = np.percentile([x["adv"] for x in grew], [25, 50, 75])
        edges_y = np.percentile([x["adv1"] for x in tr if x["gain1"] >= e73.GROWS], [25, 50, 75])
        k_tr = np.array([klass(x["gain"], x["adv"], edges) for x in tr])
        y_tr = np.array([klass(x["gain1"], x["adv1"], edges_y) for x in tr])

        def table(classes, n_classes):
            a = np.zeros((2, n_classes, D))
            for x, k in zip(tr, classes):
                a[0, k] += x["n"]
                a[1, k] += x["b"]
            pooled = np.where(a[0].sum(0) > 0, a[1].sum(0) / np.maximum(a[0].sum(0), 1), 0.0)
            p = np.where(a[0] >= e97.MIN_CELLS, a[1] / np.maximum(a[0], 1), pooled[None, :])
            p[:, D - 1] = 0.0
            return p

        by_true, by_y, by_state = table(k_tr, K), table(y_tr, K), table((y_tr > 0).astype(int), 2)
        base = np.array([[np.mean(k_tr[(y_tr > 0) == s] == k) for k in range(K)] for s in (False, True)])
        probs = {}
        base_te = np.array([base[int(x["gain1"] >= e73.GROWS)] for x in te])
        for feat in FEATS:
            x_tr, x_te = (np.array([x[feat] for x in part], float) for part in (tr, te))
            for kind, m in (("trees", HistGradientBoostingClassifier(random_state=0)),
                            ("logit", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)))):
                m.fit(x_tr, k_tr)
                p = np.zeros((len(te), K))
                p[:, m.classes_] = m.predict_proba(x_te)
                probs[f"{kind}_{feat}"] = p
            probs[f"half_{feat}"] = (probs[f"trees_{feat}"] + base_te) / 2
        for j, x in enumerate(te):
            ky, kt = klass(x["gain1"], x["adv1"], edges_y), klass(x["gain"], x["adv"], edges)
            p = {"state": by_state[int(ky > 0)], "yesterday": by_y[ky], "base": base[int(ky > 0)] @ by_true,
                 "true": by_true[kt], **{arm: probs[arm][j] @ by_true for arm in probs}}
            s = res.setdefault(x["fire"], {}).setdefault(lead, {"n": 0, "burned": 0.0, **{a: 0.0 for a in ARMS}})
            s["n"] += 1
            s["burned"] += x["b"].sum()
            for arm in ARMS:
                s[arm] += float((x["b"] * (1 - p[arm]) ** 2 + (x["n"] - x["b"]) * p[arm] ** 2).sum())
    return {k: {str(lead): {"forecasts": s["n"], **{a: 1 - s[a] / s["burned"] for a in ARMS}}
                for lead, s in by.items() if s["n"] >= e97.MIN_FORECASTS and s["burned"] > 0}
            for k, by in res.items()}


def run(check=False, confirm=None):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    data = {f["key"]: forecasts(f) for f in fires}
    train = sorted(f["key"] for f in fires if f["year"] in e73.TRAIN_YEARS)
    test = sorted(f["key"] for f in fires if f["year"] in e73.TEST_YEARS)
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if check:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(fit_score(rows([k for k in train if k not in held]), rows(held)))
        res = {"fires": scores, "train_fires": len(train), "forecasts": len(rows(train))}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    res = {"fires": fit_score(rows(train), rows(test)), "train_fires": len(train), "forecasts": len(rows(train)),
           "confirm": confirm}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


KIND = {"trees": "trees", "half": "trees, half", "logit": "logistic"}
FEAT = {"history": "history", "night": "history + the night before's weather",
        "perfect": "history + the window's own weather (upper bound)",
        "activity": "history + the last four half-days' growth and fire pixels",
        "activity_night": "history + the half-days + the night before's weather"}


def labels(only=None):
    rows = (("yesterday", "Table on yesterday's class (E97)"), ("base", "Mixture, class frequencies by grew or not"),
            *[(arm, f"Mixture, {KIND[kind]}: {FEAT[feat]}") for arm, (kind, feat) in FITS.items()],
            ("true", "The true class (a ceiling)"))
    return [r for r in rows if only is None or r[0] in only]


def tables(res, check=False, confirm=None, only=None):
    where = ("five-fold by fire inside the training fires (2016-2019)" if check else "on the fires of 2020-2021")
    print(f"\n{res['train_fires']} training fires, {res['forecasts']} training forecasts. Brier skill against "
          f"\"no growth\", {where}\n")
    print("| Days ahead | Forecast | Fires | Median skill (quartiles) | Above the grew-or-not table on | Median gain "
          "(quartiles) | Gate |")
    print("|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        ref = np.array([r["state"] for r in rows])
        q = np.percentile(ref, [25, 50, 75])
        print(f"| {lead} | Grew-or-not table (reference) | {len(rows)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | | |")
        for arm, label in labels(only):
            x = np.array([r[arm] for r in rows])
            q, g = np.percentile(x, [25, 50, 75]), np.percentile(x - ref, [25, 50, 75])
            ok = ((x - ref) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
            gate = ("passes" if ok else "fails") if (arm == confirm and not check) else ("meets the bar" if ok and check else "")
            print(f"| {lead} | {label} | {len(rows)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) "
                  f"| {((x - ref) > 0).sum()} of {len(rows)} | {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {gate} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the training fires only")
    ap.add_argument("--confirm", metavar="ARM", choices=list(FITS) + ["base"], help="score on the test fires")
    ap.add_argument("--table", action="store_true", help="rebuild the scan's table from the results on disk")
    args = ap.parse_args()
    if args.table:
        tables(json.loads((c.EXP / SCAN).read_text()), check=True)
    elif args.scan:
        tables(run(check=True), check=True)
    elif args.confirm:
        tables(run(confirm=args.confirm), confirm=args.confirm)
    else:
        ap.error("--scan, --confirm ARM or --table")
