#!/usr/bin/env python
"""E100 (Round 9, DS-051): the no-model amount forecaster against the spread model, in one pipeline.
TEST_PLAN v3.39.

E96: what the spread model adds to a distance table is mostly a forecast
of the amount: +0.02 on the pack, +0.003 on unseen FEDS fires, with
+0.003 of place on both. E99: a forecast of the amount with no model in
it adds +0.010 from the night before and +0.023 with the day's own
weather on unseen FEDS fires. Those were scored on different forecasts
and distances. Here everything is read on the model runs' own forecasts
and the binary's distance rows:

  tables and fits   the 47 pre-fire FEDS fires of 2017-2019 at 125 m (E92's amount-weighted runs, seeds 0-4)
  scored on         the pack's five pre-fire fires at 120 m (E95's amount-weighted runs; primary), and the 44
                    FEDS fires of 2020-2021 (E92's runs)

Forecasts: issued at an observation from a fire's fourth on, with gridMET
weather on file for the two days before and every day of the window, read
one to three observations on. The advance over a window is the cells
gained over the cells on the issuing edge, in 125 m cells; classes as
E98 (no growth; four at the training quartiles). Forecasts of each cell:

  distance                the distance table split by grew or not (the reference)
  model                   distance x the model's probability (E88's table)
  amount, night before    the true-class distance tables mixed under a class forecast from history and the
                          night before's weather (boosted trees averaged with the base frequencies: E98's
                          best issuable fit without the half-days, which daily masks do not have)
  amount, own weather     the same under the logistic fit given the window's own weather (E99's upper bound)
  rank under amount       the true-class tables by distance and the rank of the model's probability, mixed
                          under the night-before class forecast: the model for where, the forecaster for how much
  true class              a ceiling

Usage: python exp_r9_e100.py --check | (no flag) | --table
Writes: results/experiments/exp100_amount_vs_model.json
"""
import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e96 as e96  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp100_amount_vs_model.json"
FEDS_RUNS = c.EXP / "exp90_confirm_amount_floor_b3"
ARMS = ("distance", "model", "night", "perfect", "rank_night", "true")
K = 5
FIRST = 3
MIN_CELLS, MIN_FORECASTS = 200, 5
MARGIN = 0.005


def scenario(variant, name):
    root = c.VARIANTS / variant / name
    sc = json.loads((root / "scenario.json").read_text())
    truth = json.loads((root / "truth.json").read_text())
    g = sc["grid"]
    return {"arrival": np.array(truth["arrival_hours"]).reshape(g["height"], g["width"]), "obs": truth["observed_at"],
            "unit": g["cell_size_m"] / 125.0, "t0": dt.datetime.fromisoformat(sc["t0_utc"].replace("Z", "+00:00")),
            "states": e88.states(variant, name)}


def forecasts(variant, name, wx_key, report):
    """One fire's forecasts: predictors, classes' inputs, and per seed the cells and burned cells by distance row
    and probability column. `report(seed)` is the path of a seed's report."""
    sc = scenario(variant, name)
    wx = json.loads((e73.DATA / "weather" / f"{wx_key}.json").read_text())
    day_of = {d: i for i, d in enumerate(wx["day"])}
    level = lambda i: [wx[k][i] if 0 <= i < len(wx["day"]) else None for k in e73.WX]  # noqa: E731
    area = [float(((sc["arrival"] >= 0) & (sc["arrival"] <= t + 1e-6)).sum()) * sc["unit"] ** 2 for t in sc["obs"]]
    reps = [json.loads(Path(report(s)).read_text()) for s in range(5)]
    hists = [{(p["issued_hours"], p["lead"]): (np.array(p["hist_cells"], float), np.array(p["hist_burned"], float),
                                               p["hours"], p["expected"]) for p in rep["lead"]["probability"]}
             for rep in reps]
    out = []
    for k, t in enumerate(sc["obs"]):
        if k < FIRST:
            continue
        w = day_of.get((sc["t0"] + dt.timedelta(hours=t)).strftime("%Y-%m-%d"))
        if w is None or w < 2:
            continue
        before, before2 = level(w - 1), level(w - 2)
        if any(x is None for x in before + before2):
            continue
        base = (sc["arrival"] >= 0) & (sc["arrival"] <= t + 1e-6)
        rim = max(float((base & ndimage.binary_dilation(~base, e76.EIGHT)).sum()), 1.0) * sc["unit"]
        gains = [area[j] - area[j - 1] for j in range(k - 2, k + 1)]
        hist = [*[math.log1p(x) for x in gains[::-1]], gains[-1] / rim, k, math.log(max(area[k], 1)), math.log(rim)]
        night = [*before, *[a - b for a, b in zip(before, before2)]]
        for lead in r9.LEADS:
            if (t, lead) not in hists[0] or hists[0][(t, lead)][2] > sc["obs"][-1] + 1e-6:
                continue
            n_days = max(int(round((hists[0][(t, lead)][2] - t) / 24.0)), 1)
            days = [level(w + j) for j in range(n_days)]
            if any(x is None for d in days for x in d):
                continue
            perfect = [*np.mean(np.array(days, float), 0), *[a - b for a, b in zip(days[0], before)]]
            nb = [(h[(t, lead)][0], h[(t, lead)][1]) for h in hists]
            gain = float(nb[0][1].sum()) * sc["unit"] ** 2
            out.append({"fire": name, "lead": lead, "issued": t, "nb": nb, "state": sc["states"][t],
                        "night": hist + night, "perfect": hist + perfect, "gain1": gains[-1], "gain": gain,
                        "adv": gain / rim,
                        # for E101 (added after E100 was scored; E100 reads neither): the model's expected count
                        # of burned cells, mean of the seeds, in 125 m cells; and the edge
                        "expected": float(np.mean([h[(t, lead)][3] for h in hists])) * sc["unit"] ** 2, "rim": rim,
                        # for E104 (as above): cells and burned cells by distance row over the day before the
                        # forecast, from the forecast issued one observation earlier
                        "prev": tuple(x.sum(1) for x in hists[0][(sc["obs"][k - 1], 1)][:2]),
                        # for E110 (as above): the weather file's index of the day of issue and the window's days
                        "w": w, "days": n_days})
    return out


def klass(gain, adv, edges):
    return 0 if gain < e73.GROWS else 1 + int(np.searchsorted(edges, adv, side="right"))


def share(b, n):
    return np.where(n > 0, b / np.maximum(n, 1), 0.0)


def fit_score(train, test):
    """Tables and class fits from `train`; per fire and lead, each arm's skill on `test`, and on its even- and
    odd-numbered forecasts."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    acc = {}
    for lead in r9.LEADS:
        tr = [x for x in train if x["lead"] == lead]
        te = sorted((x for x in test if x["lead"] == lead), key=lambda x: (x["fire"], x["issued"]))
        edges = np.percentile([x["adv"] for x in tr if x["gain"] >= e73.GROWS], [25, 50, 75])
        k_tr = np.array([klass(x["gain"], x["adv"], edges) for x in tr])
        grew = np.array([x["gain1"] >= e73.GROWS for x in tr])
        rows = lambda x: (x["nb"][0][0].sum(1), x["nb"][0][1].sum(1))  # noqa: E731
        # distance by state (state 0 pools every forecast, as E88); distance x probability by state
        dist, both = [], []
        for s in range(3):
            part = tr if s == 0 else [x for x in tr if x["state"] == s]
            n = sum(nb[0] for x in part for nb in x["nb"])
            b = sum(nb[1] for x in part for nb in x["nb"])
            dist.append(share(b.sum(1), n.sum(1)))
            both.append(np.where(n >= MIN_CELLS, share(b, n), dist[s][:, None]))
        pooled = dist[0]
        by_true, by_rank = [], []
        for k in range(K):
            part = [x for x, kk in zip(tr, k_tr) if kk == k]
            n, b = sum(rows(x)[0] for x in part), sum(rows(x)[1] for x in part)
            by_true.append(np.where(n >= MIN_CELLS, share(b, n), pooled))
            rn, rb = (sum(v) for v in zip(*(e96.by_rank(*nb) for x in part for nb in x["nb"])))
            by_rank.append(np.where(rn >= MIN_CELLS, share(rb, rn), by_true[k][:, None]))
        by_true = np.array(by_true)
        base = np.array([[np.mean(k_tr[grew == s] == k) for k in range(K)] for s in (False, True)])
        x_of = lambda part, feat: np.array([x[feat] for x in part], float)  # noqa: E731
        trees = HistGradientBoostingClassifier(random_state=0).fit(x_of(tr, "night"), k_tr)
        logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(x_of(tr, "perfect"), k_tr)
        p_night, p_perfect = np.zeros((len(te), K)), np.zeros((len(te), K))
        p_night[:, trees.classes_] = trees.predict_proba(x_of(te, "night"))
        p_night = (p_night + np.array([base[int(x["gain1"] >= e73.GROWS)] for x in te])) / 2
        p_perfect[:, logit.classes_] = logit.predict_proba(x_of(te, "perfect"))
        count = {}
        for j, x in enumerate(te):
            nr, br = rows(x)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            s = x["state"]
            rank_p = sum(p_night[j, k] * by_rank[k] for k in range(K))
            e = {"distance": err(dist[s]), "night": err(p_night[j] @ by_true), "perfect": err(p_perfect[j] @ by_true),
                 "true": err(by_true[klass(x["gain"], x["adv"], edges)]),
                 "model": float(np.mean([e88.sse(n, b, both[s]) for n, b in x["nb"]])),
                 "rank_night": float(np.mean([e88.sse(*e96.by_rank(n, b), rank_p) for n, b in x["nb"]]))}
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
        if a["burned"] > 0 and (half != "all" or a["n"] >= MIN_FORECASTS):
            res.setdefault(fire, {}).setdefault(str(lead), {})[half] = {
                "forecasts": a["n"], **{arm: 1 - a[arm] / a["burned"] for arm in ARMS}}
    return {f: {lead: v for lead, v in by.items() if "all" in v} for f, by in res.items()}


def load_feds():
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    data = {k: forecasts(e88.VARIANT, k, k, lambda s, k=k: FEDS_RUNS / f"{k}_lead3_seed{s}.json") for k in index}
    train = sorted(k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"])
    test = sorted(k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"])
    camp = {f["campaign_name"]: k for k, f in index.items() if f["campaign_name"]}
    return data, train, test, camp


def run(check=False):
    data, train, test, camp = load_feds()
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if check:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(fit_score(rows([k for k in train if k not in held]), rows(held)))
        return {"check": scores}
    pack = [x for f in e95.FIRES for x in forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s))]
    res = {"pack": fit_score(rows(train), pack), "feds": fit_score(rows(train), rows(test)),
           "train_fires": len(train), "train_forecasts": len(rows(train))}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = (("model", "Distance x the model's probability"), ("night", "Amount forecast, night before (no model)"),
         ("perfect", "Amount forecast, the window's own weather (no model; a bound)"),
         ("rank_night", "The model's rank under the night-before amount forecast"), ("true", "True class (a ceiling)"))


def many(scores, title):
    print(f"\n{title}: median gain over the distance table (quartiles), fires ahead\n")
    print("| Days ahead | Fires | Distance table: median skill | " + " | ".join(label for _, label in LABEL) + " |")
    print("|---|---|---|" + "---|" * len(LABEL))
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        ref = np.array([r["distance"] for r in rows])
        cells = []
        for arm, _ in LABEL:
            g = np.array([r[arm] for r in rows]) - ref
            q = np.percentile(g, [25, 50, 75])
            cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()}")
        print(f"| {lead} | {len(rows)} | {np.median(ref):+.3f} | " + " | ".join(cells) + " |")


def tables(res):
    if "check" in res:
        many(res["check"], "Five-fold by fire inside the 47 training fires")
        return
    print(f"\nTables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts).")
    print("\nThe pack at 120 m: gain over the distance table; in brackets the even- and odd-numbered forecasts\n")
    print("| Fire | Lead | Forecasts | Distance table | " + " | ".join(label for _, label in LABEL) + " |")
    print("|---|---|---|---|" + "---|" * len(LABEL))
    for f in e95.FIRES:
        for lead in r9.LEADS:
            v = res["pack"].get(f, {}).get(str(lead))
            if not v:
                continue
            g = lambda arm, h="all": v[h][arm] - v[h]["distance"] if h in v else float("nan")  # noqa: E731
            print(f"| {r9.name(f)} | {lead} | {v['all']['forecasts']} | {v['all']['distance']:+.3f} | " + " | ".join(
                f"{g(arm):+.3f} ({g(arm, 'even'):+.3f}, {g(arm, 'odd'):+.3f})" for arm, _ in LABEL) + " |")
    for lead in r9.LEADS:
        rows = [res["pack"][f][str(lead)]["all"] for f in e95.FIRES if str(lead) in res["pack"].get(f, {})]
        print(f"| median of {len(rows)} | {lead} | | {np.median([r['distance'] for r in rows]):+.3f} | " + " | ".join(
            f"{np.median([r[arm] - r['distance'] for r in rows]):+.3f}" for arm, _ in LABEL) + " |")
    many(res["feds"], "The FEDS fires of 2020-2021, the same tables and fits")
    lead = "3"
    ok = [f for f in e95.FIRES if lead in res["pack"].get(f, {})
          and res["pack"][f][lead]["all"]["night"] >= res["pack"][f][lead]["all"]["model"] - MARGIN]
    print(f"\nThe gate, the pack at 120 m, three observations ahead: the night-before amount forecast is within "
          f"{MARGIN} of the model's table or above it on at least four of five fires ({len(ok)}: "
          f"{', '.join(r9.name(f) for f in ok) or 'none'}) -> "
          f"{'passes: the amount forecast matches the model' if len(ok) >= 4 else 'fails: the model is ahead'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="five-fold by fire inside the training fires; no pack, no test")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    tables(json.loads((c.EXP / OUT).read_text()) if args.table else run(args.check))
