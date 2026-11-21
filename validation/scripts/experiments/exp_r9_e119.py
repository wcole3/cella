#!/usr/bin/env python
"""E119 (Round 9, DS-062): is the weather's worth on FEDS the record, the sample, or the nights? TEST_PLAN v3.59.

E115's control: with one fitting method (logistic), the window's own weather is worth +0.008 to +0.013 over the
night before's on FEDS and nothing on the second record (filed perimeters, infrared flights), in two samples of
each. The two differ in three ways at once: the record, the size of the training sample (about 1600 forecasts a
lead against 340), and the fires and nights scored (the second record has only nights with consecutive records).

Here the fires and nights are held equal. A forecast is a pair: the second record's regular forecast (E114) and
the standing FEDS forecast of the same fire, issue night and window. Only pairs with GFS inputs in both are kept.

The weather's worth: the mean of the amount forecast and yesterday's share with the window's own weather, minus
the same with the night before's weather; both amount fits logistic (E115's control). Also E115's anomaly form.

Configurations (truth and tables / the class fit trained on):
  F_full    FEDS, pairs of the test fires / tables and fit from the 47 FEDS training fires, all forecasts
  F_pair    FEDS, pairs of the test fires / tables and fit from the FEDS side of the training pairs
  S_own     second record, the same pairs / tables and fit from the second record's side of the training pairs
  S_cross   second record / tables as S_own, fit from the 47 FEDS training fires, all forecasts
  S_crossp  second record / tables as S_own, fit from the FEDS side of the training pairs
  F_cross   FEDS / tables as F_pair, fit from the second record's side of the training pairs

A fit trained on one record forecasts classes of the other with its own class edges; the tables it is mixed over
are counted on the scored record's training pairs classed with those edges.

Usage: python exp_r9_e119.py --check | --scan | (no flag) | --table [--scan]
  --check   before the plan: the pairs, and how the two records' classes agree; no weather arm is scored; and the
            scorer against E115's control on the second record's own forecasts (it must reproduce it)
  --scan    five-fold by fire inside the fires of 2017-2019 (the second sample)
Writes: results/experiments/exp119_weather_record_scan.json, exp119_weather_record.json
"""
import argparse
import json

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import exp_r9_e115 as e115

e73, e88, e100, e102, e114, c, r9 = e115.e73, e115.e88, e115.e100, e115.e104.e102, e115.e114, e115.c, e115.r9
OUT, SCAN = "exp119_weather_record.json", "exp119_weather_record_scan.json"
FEATS = {"night": "night", "own": "perfect", "anomaly": "anomaly"}
CONFIGS = ("F_full", "F_pair", "S_own", "S_cross", "S_crossp", "F_cross")
NAME = {"F_full": "FEDS truth, FEDS fit (47 fires, all forecasts)", "F_pair": "FEDS truth, FEDS fit (training pairs)",
        "S_own": "second truth, second fit", "S_cross": "second truth, FEDS fit (47 fires)",
        "S_crossp": "second truth, FEDS fit (training pairs)", "F_cross": "FEDS truth, second fit"}
BAR_GAIN, BAR_SHARE = 0.003, 0.6                 # E104's bar, here per lead


def score(fit, table, test):
    """Per fire and lead: skill over "no growth" of the distance table, yesterday's share, and for each weather input
    the amount forecast and its mean with yesterday's share. Class edges and logistic fits from `fit`; tables from
    `table` classed with those edges; scored on `test`."""
    acc = {}
    for lead in r9.LEADS:
        ft, tb = ([x for x in part if x["lead"] == lead] for part in (fit, table))
        te = sorted((x for x in test if x["lead"] == lead), key=lambda x: (x["fire"], x["issued"]))
        edges = np.percentile([x["adv"] for x in ft if x["gain"] >= e73.GROWS], [25, 50, 75])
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
        by_true = []
        for k in range(e100.K):
            part = [x for x, kk in zip(tb, klass(tb)) if kk == k]
            n, b = (sum(rows(x)[j] for x in part) for j in (0, 1)) if part else (np.zeros(len(idx)), np.zeros(len(idx)))
            by_true.append(fill(n, b, dist[0]))
        by_true = np.array(by_true)
        p = {}
        for name, feat in FEATS.items():
            logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(
                np.array([x[feat] for x in ft], float), klass(ft))
            p[name] = np.zeros((len(te), e100.K))
            p[name][:, logit.classes_] = logit.predict_proba(np.array([x[feat] for x in te], float))
        for j, x in enumerate(te):
            nr, br = rows(x)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            s, y = x["state"], e102.y_class(x["prev"])
            e = {"distance": err(dist[s]), "yesterday": err(yest[s][idx, y])}
            for name in FEATS:
                amount = p[name][j] @ by_true
                e[f"amount_{name}"], e[f"mean_{name}"] = err(amount), err((amount + yest[s][idx, y]) / 2)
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


def load():
    """Per fire of the second variant: (second-record forecast, FEDS forecast) pairs with inputs in both; the FEDS
    training fires' own forecasts; the second variant's training and test fires."""
    fires = {f["key"]: f for f in e114.index()}
    second, feds, _ = e114.load()
    pairs = {}
    for k, f in fires.items():
        assert e115.attach(second[k], k) and e115.attach(feds[k], k), k
        at = {(x["issued"], x["lead"]): x for x in e115.usable(feds[k])}
        pairs[k] = [(x, at[(x["issued"] + f["hours_after_base_t0"], x["lead"])]) for x in e115.usable(second[k])
                    if (x["issued"] + f["hours_after_base_t0"], x["lead"]) in at]
    data, train47, _, _ = e100.load_feds()
    for k in train47:
        assert e115.attach(data[k], k), k
    full = {k: e115.usable(data[k]) for k in train47}

    def keys(years):
        return sorted(k for k, f in fires.items() if f["year"] in years and not f["campaign_name"])

    return pairs, full, keys(e88.TRAIN_YEARS), keys(e73.TEST_YEARS)


def configs(pairs, full, train, test):
    """The six configurations: tables and fits from the fires `train` (and the FEDS forecasts `full`), scored on the
    pairs of the fires `test`."""
    side = lambda keys, j: [p[j] for k in keys for p in pairs[k]]  # noqa: E731
    s_tr, f_tr, s_te, f_te = side(train, 0), side(train, 1), side(test, 0), side(test, 1)
    big = [x for rows in full.values() for x in rows]
    return {"F_full": score(big, big, f_te), "F_pair": score(f_tr, f_tr, f_te), "S_own": score(s_tr, s_tr, s_te),
            "S_cross": score(big, s_tr, s_te), "S_crossp": score(f_tr, s_tr, s_te), "F_cross": score(s_tr, f_tr, f_te)}


def run(scan=False):
    pairs, full, train, test = load()
    if scan:
        res = {cfg: {} for cfg in CONFIGS}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            got = configs(pairs, {k: v for k, v in full.items() if k not in held}, [k for k in train if k not in held],
                          held)
            for cfg in CONFIGS:
                res[cfg].update(got[cfg])
        res = {"scan": res, "fires": len(train), "pairs": sum(len(pairs[k]) for k in train)}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    res = {"scores": configs(pairs, full, train, test), "train_fires": len(train), "test_fires": len(test),
           "train_pairs": sum(len(pairs[k]) for k in train), "test_pairs": sum(len(pairs[k]) for k in test),
           "full_forecasts": sum(len(v) for v in full.values())}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    scan = "scan" in res
    scores = res["scan"] if scan else res["scores"]
    if scan:
        print(f"Five-fold by fire inside the {res['fires']} fires of 2017-2019 with a second record ({res['pairs']} "
              "pairs; the FEDS fit of 47 fires leaves the held fires out).")
    else:
        print(f"Tables and fits from {res['train_fires']} fires of 2017-2019 ({res['train_pairs']} pairs; the 47 FEDS "
              f"training fires: {res['full_forecasts']} forecasts); scored on {res['test_fires']} fires of 2020-2021 "
              f"({res['test_pairs']} pairs).")
    for what, arm in (("the window's own weather", "mean_own"), ("the GFS anomaly form", "mean_anomaly")):
        print(f"\nThe weather's worth, {what}: gain of the mean over the same with the night before's weather; "
              "median (quartiles), fires above; * clears the bar\n")
        print("| Configuration | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " | Leads clearing |")
        print("|---|" + "---|" * (len(r9.LEADS) + 1))
        for cfg in CONFIGS:
            cells, clear = [], 0
            for lead in r9.LEADS:
                g = np.array([v[str(lead)][arm] - v[str(lead)]["mean_night"] for v in scores[cfg].values()
                              if str(lead) in v])
                q = np.percentile(g, [25, 50, 75])
                ok = q[1] >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
                clear += ok
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()} of {len(g)}"
                             f"{' *' if ok else ''}")
            print(f"| {NAME[cfg]} | " + " | ".join(cells) + f" | {clear} |")
    print("\nThe references: median skill of the distance table, and median gain over it of yesterday's share and of "
          "the mean with the night before's weather\n")
    print("| Configuration | Days | Fires | Distance table | Yesterday's share | Mean, night before |")
    print("|---|---|---|---|---|---|")
    for cfg in CONFIGS:
        for lead in r9.LEADS:
            rows = [v[str(lead)] for v in scores[cfg].values() if str(lead) in v]
            med = lambda a: np.median([r[a] - r["distance"] for r in rows])  # noqa: E731
            print(f"| {NAME[cfg]} | {lead} | {len(rows)} | {np.median([r['distance'] for r in rows]):+.3f} | "
                  f"{med('yesterday'):+.4f} | {med('mean_night'):+.4f} |")
    # paired, fire by fire: the same pairs in both records
    print("\nFire by fire, the worth of own weather on FEDS minus on the second record (F_pair minus S_own):")
    for lead in r9.LEADS:
        w = lambda cfg, k: scores[cfg][k][str(lead)]["mean_own"] - scores[cfg][k][str(lead)]["mean_night"]  # noqa: E731
        ks = [k for k in scores["F_pair"] if str(lead) in scores["F_pair"][k]
              and str(lead) in scores["S_own"].get(k, {})]
        d = np.array([w("F_pair", k) - w("S_own", k) for k in ks])
        print(f"  {lead} day(s): median {np.median(d):+.4f}, FEDS above on {(d > 0).sum()} of {len(d)}")


def check():
    """Before the plan. The pairs and how the two records agree on the class of a window's growth; the scorer against
    E115's control. No weather arm of a paired configuration is scored."""
    pairs, full, train, test = load()
    for label, keys in (("fires of 2017-2019", train), ("fires of 2020-2021", test)):
        print(f"{label}: {len(keys)} fires")
        for lead in r9.LEADS:
            ps = [p for k in keys for p in pairs[k] if p[0]["lead"] == lead]
            fires = sum(sum(p[0]["lead"] == lead for p in pairs[k]) >= e100.MIN_FORECASTS for k in keys)
            grew = np.array([[x["gain"] >= e73.GROWS for x in p] for p in ps])
            gain = np.array([[x["gain"] for x in p] for p in ps])
            both = grew.all(1)
            r = np.corrcoef(np.log(gain[both, 0]), np.log(gain[both, 1]))[0, 1]
            print(f"  {lead} day(s): {len(ps)} pairs, {fires} fires with at least {e100.MIN_FORECASTS}; grows in the "
                  f"second record {grew[:, 0].mean():.0%}, in FEDS {grew[:, 1].mean():.0%}, same answer "
                  f"{(grew[:, 0] == grew[:, 1]).mean():.0%}; where both grow, correlation of log growth {r:+.2f}, "
                  f"FEDS's growth over the second record's, median {np.median(gain[both, 1] / gain[both, 0]):.2f}")
    # the scorer: on the second record's own usable forecasts it must reproduce E115's control
    second, train2, test2 = e115.load_second()
    rows2 = lambda keys: e115.usable([x for k in keys for x in second[k]])  # noqa: E731
    mine = score(rows2(train2), rows2(train2), rows2(test2))
    ctrl = json.loads((c.EXP / "diag115_fitter.json").read_text())["second"]
    same = {"distance": "distance", "yesterday": "yesterday", "mean_night": "mean_logit", "mean_own": "mean_perfect",
            "mean_anomaly": "mean_anomaly"}
    cells = {(k, lead) for k in ctrl for lead in ctrl[k]}
    assert cells == {(k, lead) for k in mine for lead in mine[k]}
    worst = max(abs(mine[k][lead][a] - ctrl[k][lead]["all"][b]) for k, lead in cells for a, b in same.items())
    assert worst < 1e-9, worst
    print(f"\nthe scorer reproduces E115's control on the second record's forecasts ({len(cells)} fire-leads, largest "
          f"difference {worst:.1e})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="the pairs and the scorer; no weather arm of a pair scored")
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the fires of 2017-2019")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.table:
        tables(json.loads((c.EXP / (SCAN if args.scan else OUT)).read_text()))
    else:
        tables(run(scan=args.scan))
