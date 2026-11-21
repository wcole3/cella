#!/usr/bin/env python
"""E120 (Round 9, DS-062): FEDS's weather lesson applied to the second record's own fit. TEST_PLAN v3.60.

E119: a fit taught by FEDS finds weather worth +0.002 to +0.005 on flown and filed truth, a fit taught by the
second record finds none, and the second record's own fit without weather is still its best forecaster (the
carried fit with weather is 0.003 to 0.007 behind). Here the two are joined with no parameter fitted on the second
record's weather:

    p(class) ~ p_S(class | history, night-before weather) x p_F(class | window weather) / p_F(class | night-before)

p_S is the second record's own logistic fit (E119's S_own reference); p_F are two logistic fits taught by the 47
FEDS training fires (all forecasts), with FEDS's history beside the weather, their classes cut at the second
record's class edges so a class means the same advance in both. The ratio is FEDS's update for the weather; it is
evaluated on the second record's forecast (its history, the same weather). Tables: the second record's.

Arms, each as the mean with yesterday's share, over the second record's own mean with night-before weather:
  update, own weather      the ratio from the window's own gridMET weather (a bound)
  update, GFS              the ratio from E115's anomaly form (a forecast)

Usage: python exp_r9_e120.py --check | --scan | (no flag) | --table [--scan]
Writes: results/experiments/exp120_weather_update_scan.json, exp120_weather_update.json
"""
import argparse
import json

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import exp_r9_e119 as e119

e73, e100, e102, c, r9 = e119.e73, e119.e100, e119.e102, e119.c, e119.r9
OUT, SCAN = "exp120_weather_update.json", "exp120_weather_update_scan.json"
ARMS = {"own": "perfect", "gfs": "anomaly"}
NAME = {"own": "update, own weather", "gfs": "update, GFS"}
BAR_GAIN, BAR_SHARE, LEADS_ASKED = 0.003, 0.6, 2
FLOOR = 1e-6                                     # on a class probability before the ratio is taken


def fit(rows, feat, k):
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(
        np.array([x[feat] for x in rows], float), k)


def proba(model, rows, feat):
    p = np.zeros((len(rows), e100.K))
    p[:, model.classes_] = model.predict_proba(np.array([x[feat] for x in rows], float))
    return p


def score(table, big, test, sizes=None):
    """Per fire and lead on `test` (second-record forecasts): skill of the distance table, yesterday's share, the
    second record's own mean with night-before weather, and the two updated means. Tables, edges and the own fit
    from `table` (second record); the update's two fits from `big` (FEDS)."""
    acc = {}
    for lead in r9.LEADS:
        tb, bg = ([x for x in part if x["lead"] == lead] for part in (table, big))
        te = sorted((x for x in test if x["lead"] == lead), key=lambda x: (x["fire"], x["issued"]))
        edges = np.percentile([x["adv"] for x in tb if x["gain"] >= e73.GROWS], [25, 50, 75])
        klass = lambda part: np.array([e100.klass(x["gain"], x["adv"], edges) for x in part])  # noqa: E731
        rows = lambda x: (x["nb"][0][0].sum(1), x["nb"][0][1].sum(1))  # noqa: E731
        idx = np.arange(len(rows(tb[0])[0]))
        fill = lambda n, b, under: np.where(n >= e100.MIN_CELLS, e100.share(b, n), under)  # noqa: E731
        dist, yest = [], []
        for s in range(3):
            part = tb if s == 0 else [x for x in tb if x["state"] == s]
            n = sum(nb[0] for x in part for nb in x["nb"])
            b = sum(nb[1] for x in part for nb in x["nb"])
            dist.append(e100.share(b.sum(1), n.sum(1)))
            yn, yb = np.zeros((len(idx), e102.YC)), np.zeros((len(idx), e102.YC))
            for x in part:
                y = e102.y_class(x["prev"])
                yn[idx, y] += rows(x)[0]
                yb[idx, y] += rows(x)[1]
            yest.append(fill(yn, yb, dist[s][:, None]))
        k_tb = klass(tb)
        by_true = []
        for k in range(e100.K):
            part = [x for x, kk in zip(tb, k_tb) if kk == k]
            n, b = (sum(rows(x)[j] for x in part) for j in (0, 1)) if part else (np.zeros(len(idx)), np.zeros(len(idx)))
            by_true.append(fill(n, b, dist[0]))
        by_true = np.array(by_true)
        p_own = proba(fit(tb, "night", k_tb), te, "night")
        k_bg = klass(bg)
        base = np.maximum(proba(fit(bg, "night", k_bg), te, "night"), FLOOR)
        p = {}
        for arm, feat in ARMS.items():
            q = p_own * np.maximum(proba(fit(bg, feat, k_bg), te, feat), FLOOR) / base
            p[arm] = q / q.sum(1, keepdims=True)
            if sizes is not None:                # for the check: how far the update moves the class probabilities
                sizes.setdefault((arm, lead), []).extend(np.abs(p[arm] - p_own).sum(1) / 2)
        if sizes is not None:
            sizes.setdefault(("classes", lead), []).append((np.bincount(k_tb, minlength=e100.K).tolist(),
                                                           np.bincount(k_bg, minlength=e100.K).tolist()))
        for j, x in enumerate(te):
            nr, br = rows(x)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            s, y = x["state"], e102.y_class(x["prev"])
            e = {"distance": err(dist[s]), "yesterday": err(yest[s][idx, y]),
                 "mean_night": err((p_own[j] @ by_true + yest[s][idx, y]) / 2)}
            for arm in ARMS:
                e[f"mean_{arm}"] = err((p[arm][j] @ by_true + yest[s][idx, y]) / 2)
            a = acc.setdefault((x["fire"], lead), {"n": 0, "burned": 0.0, **{arm: 0.0 for arm in e}})
            a["n"] += 1
            a["burned"] += br.sum()
            for arm, v in e.items():
                a[arm] += v
    res = {}
    for (fire, lead), a in acc.items():
        if a["burned"] > 0 and a["n"] >= e100.MIN_FORECASTS:
            res.setdefault(fire, {})[str(lead)] = {"forecasts": a["n"], **{
                arm: 1 - v / a["burned"] for arm, v in a.items() if arm not in ("n", "burned")}}
    return res


def run(scan=False):
    pairs, full, train, test = e119.load()
    side = lambda keys: [p[0] for k in keys for p in pairs[k]]  # noqa: E731
    if scan:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(score(side([k for k in train if k not in held]),
                                [x for k, v in full.items() if k not in held for x in v], side(held)))
        res = {"scan": scores, "fires": len(train)}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    res = {"scores": score(side(train), [x for v in full.values() for x in v], side(test)),
           "train_fires": len(train), "test_fires": len(test)}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    scan = "scan" in res
    scores = res["scan"] if scan else res["scores"]
    print(f"Five-fold by fire inside the {res['fires']} fires of 2017-2019 (filed perimeters); the FEDS fits leave the "
          "held fires out." if scan else
          f"The second record: tables and own fit from {res['train_fires']} fires of 2017-2019; scored on "
          f"{res['test_fires']} fires of 2020-2021 (flights).")
    print("\nGain over the second record's own mean with night-before weather: median (quartiles), fires above; * "
          "clears the bar\n")
    print("| Arm | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " | Leads clearing |")
    print("|---|" + "---|" * (len(r9.LEADS) + 1))
    clears = {}
    for arm in ARMS:
        cells, clears[arm] = [], 0
        for lead in r9.LEADS:
            g = np.array([v[str(lead)][f"mean_{arm}"] - v[str(lead)]["mean_night"] for v in scores.values()
                          if str(lead) in v])
            q = np.percentile(g, [25, 50, 75])
            ok = q[1] >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
            clears[arm] += ok
            cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()} of {len(g)}{' *' if ok else ''}")
        print(f"| {NAME[arm]} | " + " | ".join(cells) + f" | {clears[arm]} |")
    ref = [np.median([v[str(lead)]["mean_night"] - v[str(lead)]["distance"] for v in scores.values() if str(lead) in v])
           for lead in r9.LEADS]
    print("\nThe reference: median gain over the distance table of the own mean with night-before weather: "
          + ", ".join(f"{x:+.4f}" for x in ref))
    if not scan:
        for arm in ARMS:
            print(f"The gate ({NAME[arm]}): clears the bar at {clears[arm]} of {len(r9.LEADS)} leads (asked "
                  f"{LEADS_ASKED}) -> {'passes' if clears[arm] >= LEADS_ASKED else 'fails'}")


def check():
    """Before the plan: the reference arm against E119's, the classes under the second record's edges, and how far
    the update moves a forecast. No updated arm is scored (the scores are computed and not printed or written)."""
    pairs, full, train, test = e119.load()
    side = lambda keys: [p[0] for k in keys for p in pairs[k]]  # noqa: E731
    sizes = {}
    mine = score(side(train), [x for v in full.values() for x in v], side(train), sizes)   # in sample: sizes only
    ref = e119.score(side(train), side(train), side(train))
    worst = max(abs(mine[k][lead][a] - ref[k][lead][a]) for k in ref for lead in ref[k]
                for a in ("distance", "yesterday", "mean_night"))
    assert worst < 1e-9, worst
    print(f"the reference arms equal E119's scorer (largest difference {worst:.1e})")
    for lead in r9.LEADS:
        second, feds = sizes[("classes", lead)][0]
        print(f"{lead} day(s): forecasts by class under the second record's edges: second record {second}, the 47 "
              f"FEDS fires {feds}")
        for arm in ARMS:
            v = np.array(sizes[(arm, lead)])
            print(f"   {NAME[arm]}: probability moved between classes, median {np.median(v):.3f}, 90th percentile "
                  f"{np.percentile(v, 90):.3f}, largest {v.max():.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="the reference, the classes, the update's size; no score")
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the fires of 2017-2019")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.table:
        tables(json.loads((c.EXP / (SCAN if args.scan else OUT)).read_text()))
    else:
        tables(run(scan=args.scan))
