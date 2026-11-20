#!/usr/bin/env python
"""E104 (Round 9, DS-055): the depth profile inside the fitted amount forecast. TEST_PLAN v3.43.

E100: a fitted forecast of the class of a fire's advance, mixed over
true-class distance tables, is the best forecast that can be issued on
unseen fires, and fails on Bear (-0.047), where the model's table gains
+0.033. E102: what the model has there is a depth profile, and a table
with no model keyed on the share of each distance row that burned the day
before gains +0.034 on Bear. The class says how big a day; yesterday's
share says where along the distance axis. Here they are put together.

E100's pipeline unchanged (forecasts from a fire's fourth observation
with weather on file; classes; true-class tables; boosted trees on history
and the night before's weather averaged with the base frequencies; tables
and fits from the 47 pre-fire FEDS fires of 2017-2019). Yesterday's share
in E102's five classes. Forecasts of each cell:

  distance              the distance table split by grew or not (the reference)
  model                 distance x the model's probability
  amount                E100's: sum over classes of P(class) x the class's distance table
  yesterday's share     E102's table, no class forecast
  joint                 P(class) x the class's table by distance and yesterday's share (a bin with under 200
                        training cells takes the class's distance value)
  product               the amount forecast times, row by row, the ratio of the yesterday's-share table to the
                        distance table (clipped to 0..1): the two keys taken as independent
  rank under ...        the same three under the rank of the model's probability (E100's best issuable arm,
                        and each combined form)
  true class            a ceiling for the amount arm

`--scan`: five-fold by fire inside the training fires; the plan's rule
promotes the joint or the product form, or neither. Then the pack at
120 m and the FEDS fires of 2020-2021 (`--promote FORM|none`).

Usage: python exp_r9_e104.py --check | --scan | --promote joint|product|none | --table
Writes: results/experiments/exp104_scan.json, exp104_profile_amount.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e96 as e96  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e102 as e102  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT, SCAN = "exp104_profile_amount.json", "exp104_scan.json"
FORMS = ("joint", "product")
ARMS = ("distance", "model", "amount", "yesterday", *FORMS, "rank_amount", *[f"rank_{f}" for f in FORMS], "true")
K, YC = e100.K, e102.YC
BAR_GAIN, BAR_SHARE = 0.003, 0.6               # over the amount forecast, three ahead (scan and test fires)
MARGIN = 0.005                                 # the pack: against the model's table
MEAN = False                                   # E105 sets this and adds its two arms to ARMS; E104 has neither
PERFECT = False                                # E106: the amount forecast given the window's own weather, and its mean
SWITCH = {}                                    # E107: name -> rule(forecast) -> bool; where true, yesterday's share
#                                                alone is read, elsewhere the mean of the two


def fit_score(train, test):
    """Tables and the class fit from `train`; per fire and lead, each arm's skill on `test` and on its even- and
    odd-numbered forecasts."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    acc = {}
    for lead in r9.LEADS:
        tr = [x for x in train if x["lead"] == lead]
        te = sorted((x for x in test if x["lead"] == lead), key=lambda x: (x["fire"], x["issued"]))
        edges = np.percentile([x["adv"] for x in tr if x["gain"] >= e73.GROWS], [25, 50, 75])
        k_tr = np.array([e100.klass(x["gain"], x["adv"], edges) for x in tr])
        grew = np.array([x["gain1"] >= e73.GROWS for x in tr])
        rows = lambda x: (x["nb"][0][0].sum(1), x["nb"][0][1].sum(1))  # noqa: E731
        idx = np.arange(len(rows(tr[0])[0]))

        def by_share(part):
            """(cells, burned) by distance row and class of yesterday's share, summed over `part`."""
            n, b = np.zeros((len(idx), YC)), np.zeros((len(idx), YC))
            for x in part:
                y = e102.y_class(x["prev"])
                n[idx, y] += rows(x)[0]
                b[idx, y] += rows(x)[1]
            return n, b

        fill = lambda n, b, under: np.where(n >= e100.MIN_CELLS, e100.share(b, n), under)  # noqa: E731
        dist, both, ratio = [], [], []
        for s in range(3):
            part = tr if s == 0 else [x for x in tr if x["state"] == s]
            n = sum(nb[0] for x in part for nb in x["nb"])
            b = sum(nb[1] for x in part for nb in x["nb"])
            dist.append(e100.share(b.sum(1), n.sum(1)))
            both.append(fill(n, b, dist[s][:, None]))
            yest = fill(*by_share(part), dist[s][:, None])
            ratio.append((yest, np.where(dist[s][:, None] > 0, yest / np.maximum(dist[s][:, None], 1e-12), 1.0)))
        by_true, by_rank, joint = [], [], []
        for k in range(K):
            part = [x for x, kk in zip(tr, k_tr) if kk == k]
            n, b = sum(rows(x)[0] for x in part), sum(rows(x)[1] for x in part)
            by_true.append(fill(n, b, dist[0]))
            rn, rb = (sum(v) for v in zip(*(e96.by_rank(*nb) for x in part for nb in x["nb"])))
            by_rank.append(fill(rn, rb, by_true[k][:, None]))
            joint.append(fill(*by_share(part), by_true[k][:, None]))
        by_true = np.array(by_true)
        base = np.array([[np.mean(k_tr[grew == s] == k) for k in range(K)] for s in (False, True)])
        x_of = lambda part: np.array([x["night"] for x in part], float)  # noqa: E731
        trees = HistGradientBoostingClassifier(random_state=0).fit(x_of(tr), k_tr)
        p = np.zeros((len(te), K))
        p[:, trees.classes_] = trees.predict_proba(x_of(te))
        p = (p + np.array([base[int(x["gain1"] >= e73.GROWS)] for x in te])) / 2
        if PERFECT:                             # E100's bound arm: logistic fit on history and the window's weather
            from sklearn.linear_model import LogisticRegression
            from sklearn.pipeline import make_pipeline
            from sklearn.preprocessing import StandardScaler
            x_w = lambda part: np.array([x["perfect"] for x in part], float)  # noqa: E731
            logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(x_w(tr), k_tr)
            pw = np.zeros((len(te), K))
            pw[:, logit.classes_] = logit.predict_proba(x_w(te))
        count = {}
        for j, x in enumerate(te):
            nr, br = rows(x)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            s, y = x["state"], e102.y_class(x["prev"])
            yest, r = ratio[s][0][idx, y], ratio[s][1][idx, y]
            ranked = [e96.by_rank(n, b) for n, b in x["nb"]]
            amount = p[j] @ by_true
            rank_p = sum(p[j, k] * by_rank[k] for k in range(K))
            rank_j = sum(p[j, k] * np.where(np.isfinite(by_rank[k]), by_rank[k], 0.0)
                         * np.where(by_true[k][:, None] > 0, (joint[k][idx, y] / np.maximum(by_true[k], 1e-12))[:, None],
                                    1.0) for k in range(K))
            sse = lambda q: float(np.mean([e88.sse(rn, rb, np.clip(q, 0.0, 1.0)) for rn, rb in ranked]))  # noqa: E731
            e = {"distance": err(dist[s]), "model": float(np.mean([e88.sse(n, b, both[s]) for n, b in x["nb"]])),
                 "amount": err(amount), "yesterday": err(yest),
                 "joint": err(sum(p[j, k] * joint[k][idx, y] for k in range(K))),
                 "product": err(np.clip(amount * r, 0.0, 1.0)),
                 "rank_amount": sse(rank_p), "rank_joint": sse(rank_j), "rank_product": sse(rank_p * r[:, None]),
                 "true": err(by_true[e100.klass(x["gain"], x["adv"], edges)])}
            if MEAN:                            # E105: the plain mean of the amount forecast and yesterday's share
                e["mean"], e["rank_mean"] = err((amount + yest) / 2), sse((rank_p + yest[:, None]) / 2)
            for name, rule in SWITCH.items():
                e[name] = err(yest) if rule(x) else err((amount + yest) / 2)
                e[f"on_{name}"] = float(rule(x)) * br.sum()      # read back as the share of forecasts switched
            if PERFECT:
                e["amount_perfect"] = err(pw[j] @ by_true)
                e["mean_perfect"] = err((pw[j] @ by_true + yest) / 2)
            i = count.get(x["fire"], 0)
            count[x["fire"]] = i + 1
            for half in ("all", "even" if i % 2 == 0 else "odd"):
                a = acc.setdefault((x["fire"], lead, half), {"n": 0, "burned": 0.0, **{arm: 0.0 for arm in ARMS}})
                a["n"] += 1
                a["burned"] += br.sum()
                for arm in ARMS:
                    a[arm] += e[arm]
    res = {}
    for (fire, lead, half), a in acc.items():
        if a["burned"] > 0 and (half != "all" or a["n"] >= e100.MIN_FORECASTS):
            res.setdefault(fire, {}).setdefault(str(lead), {})[half] = {
                "forecasts": a["n"], **{arm: a[arm] / a["burned"] if arm.startswith("on_") else 1 - a[arm] / a["burned"]
                                        for arm in ARMS}}
    return {f: {lead: v for lead, v in by.items() if "all" in v} for f, by in res.items()}


def run(scan=False, check=False, promote=None):
    data, train, test, camp = e100.load_feds()
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if check:                                   # in sample, the instrument only
        return {"check": fit_score(rows(train), rows(train))}
    if scan:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(fit_score(rows([k for k in train if k not in held]), rows(held)))
        res = {"scan": scores, "train_fires": len(train), "train_forecasts": len(rows(train))}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    pack = [x for f in e95.FIRES
            for x in e100.forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s))]
    res = {"pack": fit_score(rows(train), pack), "feds": fit_score(rows(train), rows(test)), "promoted": promote,
           "train_fires": len(train), "train_forecasts": len(rows(train))}
    # on the pack and the test fires a combined form is read only if the scan promoted it
    drop = {a for f in FORMS if f != promote for a in (f, f"rank_{f}")}
    for part in ("pack", "feds"):
        res[part] = {f: {lead: {h: {a: v for a, v in x.items() if a not in drop} for h, x in by.items()}
                         for lead, by in leads.items()} for f, leads in res[part].items()}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


NAME = {"model": "The model's table", "amount": "Amount forecast (E100)", "yesterday": "Yesterday's share",
        "joint": "Amount with yesterday's share: joint", "product": "Amount with yesterday's share: product",
        "rank_amount": "Rank under the amount forecast (E100)", "rank_joint": "Rank under the joint form",
        "rank_product": "Rank under the product form", "true": "True class"}


def cell(g):
    q = np.percentile(g, [25, 50, 75])
    return f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()} of {len(g)}"


def many(scores, title, arms, ref="distance", bar=()):
    print(f"\n{title}\n")
    print("| Days ahead | Fires | " + " | ".join(NAME[a] for a in arms) + " |")
    print("|---|---|" + "---|" * len(arms))
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        cells = []
        for a in arms:
            g = np.array([r[a] - r[ref] for r in rows])
            ok = a in bar and lead == 3 and np.median(g) >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
            cells.append(cell(g) + (" **meets the bar**" if ok else ""))
        print(f"| {lead} | {len(rows)} | " + " | ".join(cells) + " |")


def tables(res):
    if "check" in res or "scan" in res:
        sc = res.get("scan") or res["check"]
        where = ("Five-fold by fire inside the training fires" if "scan" in res
                 else "IN SAMPLE on the training fires (the instrument only)")
        many(sc, f"{where}: gain over the distance table, median (quartiles), fires above", ARMS[1:])
        many(sc, f"{where}: gain over the amount forecast (the bar at three ahead: median at least {BAR_GAIN:+.3f} on "
             f"at least {BAR_SHARE:.0%} of fires)", FORMS, ref="amount", bar=FORMS)
        many(sc, f"{where}: gain over the rank under the amount forecast", [f"rank_{f}" for f in FORMS],
             ref="rank_amount")
        return
    form = res["promoted"]
    arms = [a for a in ARMS[1:] if not any(a in (f, f"rank_{f}") for f in FORMS if f != form)]
    print(f"\nTables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts). Promoted by "
          f"the scan: {form or 'none'}")
    print("\nThe pack at 120 m: gain over the distance table; in brackets the even- and odd-numbered forecasts\n")
    print("| Fire | Lead | Forecasts | Distance table | " + " | ".join(NAME[a] for a in arms) + " |")
    print("|---|---|---|---|" + "---|" * len(arms))
    for f in e95.FIRES:
        for lead in r9.LEADS:
            v = res["pack"].get(f, {}).get(str(lead))
            if not v:
                continue
            g = lambda arm, h="all": v[h][arm] - v[h]["distance"] if h in v else float("nan")  # noqa: E731
            print(f"| {r9.name(f)} | {lead} | {v['all']['forecasts']} | {v['all']['distance']:+.3f} | " + " | ".join(
                f"{g(a):+.3f} ({g(a, 'even'):+.3f}, {g(a, 'odd'):+.3f})" for a in arms) + " |")
    for lead in r9.LEADS:
        rows = [res["pack"][f][str(lead)]["all"] for f in e95.FIRES if str(lead) in res["pack"].get(f, {})]
        print(f"| median of {len(rows)} | {lead} | | {np.median([r['distance'] for r in rows]):+.3f} | " + " | ".join(
            f"{np.median([r[a] - r['distance'] for r in rows]):+.3f}" for a in arms) + " |")
    many(res["feds"], "The FEDS fires of 2020-2021: gain over the distance table, median (quartiles), fires above", arms)
    for arm in (form, "yesterday"):
        if not arm:
            continue
        ok = [f for f in e95.FIRES if "3" in res["pack"].get(f, {})
              and res["pack"][f]["3"]["all"][arm] >= res["pack"][f]["3"]["all"]["model"] - MARGIN]
        print(f"\nThe pack at 120 m, three observations ahead: {NAME[arm]} is within {MARGIN} of the model's table or "
              f"above it on {len(ok)} of five fires ({', '.join(r9.name(f) for f in ok) or 'none'}); asked: four"
              + (f" -> gate (b) {'passes' if len(ok) >= 4 else 'fails'}" if arm == form else " (not a gate)"))
    if form:
        many(res["feds"], f"Gate (a), the FEDS fires of 2020-2021: the promoted form's gain over the amount forecast "
             f"(the bar at three ahead: median at least {BAR_GAIN:+.3f} on at least {BAR_SHARE:.0%} of fires)",
             [form], ref="amount", bar=[form])
        many(res["feds"], "The FEDS fires of 2020-2021: rank under the promoted form over rank under the amount forecast",
             [f"rank_{form}"], ref="rank_amount")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="in sample on the training fires: the instrument only")
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the training fires")
    ap.add_argument("--promote", metavar="FORM", choices=[*FORMS, "none"], help="score on the pack and the test fires")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.check:
        tables(run(check=True))
    elif args.scan:
        tables(run(scan=True))
    elif args.promote:
        tables(run(promote=None if args.promote == "none" else args.promote))
    elif args.table:
        for name in (SCAN, OUT):
            if (c.EXP / name).exists():
                tables(json.loads((c.EXP / name).read_text()))
    else:
        ap.error("--check, --scan, --promote FORM|none or --table")
