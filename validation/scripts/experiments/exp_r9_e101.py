#!/usr/bin/env python
"""E101 (Round 9, DS-052): the model's expected count and the fire's half-days as predictors of the amount.
TEST_PLAN v3.40.

E100: on the model runs' own forecasts, a fitted forecast of the class of
a fire's advance (history and the night before's weather) beats the
spread model's map on unseen FEDS fires and loses to it on three pack
fires; the model's rank under that forecast is the best issuable
forecast. Two things were left apart. The model's own expected count of
burned cells was never a predictor in the class fit, so it is not known
whether its amount and the fitted amount are the same information. And
E99's half-days were never in this pipeline.

E100's pipeline unchanged (`exp_r9_e100.py`: forecasts, distance rows,
classes, true-class tables, boosted trees averaged with the base
frequencies; tables and fits from the 47 pre-fire FEDS fires of
2017-2019). Predictor sets of the class fit:

  night                E100's: history and the night before's weather (the reference)
  model                ln(1 + the model's expected count of burned cells over the window, mean of five seeds)
                       and that count over the cells on the edge: the model's amount alone
  night + model        both
  half-days + night    night + E99's half-days (ln(1 + cells gained) in each of the last four 12-hour steps,
                       ln(1 + new fire pixels) in each, the share of yesterday's gain in its second half).
                       FEDS fires only: the pack's daily masks have no half-days
  half-days + night + model

Each is read two ways: mixed over the true-class distance tables ("amount")
and over the true-class tables by distance and the rank of the model's
probability ("rank").

(a) no scan: night, model and night + model as amount forecasts, on the
    pack at 120 m (primary) and the FEDS fires of 2020-2021. With them,
    per fire, the rank correlation of the true gain with the model's
    expected count and with yesterday's gain.
(b) `--scan`: the three sets that add to night, read under rank,
    five-fold by fire inside the 47 training fires; one goes to the test
    fires by the plan's promotion rule (`--promote SET`, or `--promote
    none`).

Usage: python exp_r9_e101.py --check | --scan | --promote SET|none | --table
Writes: results/experiments/exp101_scan.json, exp101_amount_predictors.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e96 as e96  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT, SCAN = "exp101_amount_predictors.json", "exp101_scan.json"
PACK_SETS = ("night", "model", "night_model")
SETS = (*PACK_SETS, "act_night", "act_night_model")
CANDIDATES = ("night_model", "act_night", "act_night_model")
K = e100.K
MARGIN = 0.005                                  # (a): the pack gate
BAR_GAIN, BAR_SHARE = 0.003, 0.6                # (b): the increment over the night set, read under rank


def halfdays(key):
    """For a FEDS fire's scenario: issuing hour -> E99's half-day predictors' inputs (cells gained in each of the
    last four 12-hour steps, new fire pixels in each) and the cells burned at that step."""
    f = next(f for f in json.loads((e72.DATA / "index.json").read_text())["fires"] if f["key"] == key)
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    cells = np.cumsum(np.bincount(arrival[arrival >= 0], minlength=n)[:n]).astype(float)
    first = next(s for s in range(n) if str(z["step_ampm"][s]) == "AM" and cells[s] > 0)

    def at(hours):
        s = first + int(round(hours / 12.0))
        steps = ([0.0] * 4 + list(np.diff(cells[max(s - 4, 0):s + 1])))[-4:]
        pix = ([0.0] * 4 + [float(x) for x in z["step_newpixels"][max(s - 3, 0):s + 1]])[-4:]
        return steps, pix, cells[s]
    return at


def forecasts(variant, name, wx_key, report, half=True):
    """E100's forecasts of one fire with the predictor sets added."""
    rows = e100.forecasts(variant, name, wx_key, report)
    at = halfdays(name) if half else None
    for x in rows:
        model = [math.log1p(x["expected"]), x["expected"] / x["rim"]]
        x["model"], x["night_model"] = model, x["night"] + model
        if at:
            steps, pix, cells = at(x["issued"])
            act = [*[math.log1p(max(v, 0.0)) for v in steps], *[math.log1p(v) for v in pix],
                   steps[-1] / max(x["gain1"], 1.0)]
            x["act_night"], x["act_night_model"], x["cells_npz"] = x["night"] + act, x["night"] + act + model, cells
    return rows


def rho(a, b):
    if len(a) < 5 or len(set(a)) < 2 or len(set(b)) < 2:
        return None
    return float(stats.spearmanr(a, b)[0])


def fit_score(train, test, sets):
    """Tables and class fits from `train`. Per fire and lead on `test` (and on its even- and odd-numbered
    forecasts): the skill of the distance table, the model's table, the true class, and of each predictor set
    read as amount and under rank; each set's mean log loss on the true class; the rank correlations."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    arms = ("distance", "model", "true", *[f"{form}_{s}" for s in sets for form in ("amt", "rank", "ll")])
    acc, series = {}, {}
    for lead in r9.LEADS:
        tr = [x for x in train if x["lead"] == lead]
        te = sorted((x for x in test if x["lead"] == lead), key=lambda x: (x["fire"], x["issued"]))
        edges = np.percentile([x["adv"] for x in tr if x["gain"] >= e73.GROWS], [25, 50, 75])
        k_tr = np.array([e100.klass(x["gain"], x["adv"], edges) for x in tr])
        grew = np.array([x["gain1"] >= e73.GROWS for x in tr])
        rows = lambda x: (x["nb"][0][0].sum(1), x["nb"][0][1].sum(1))  # noqa: E731
        dist, both = [], []
        for s in range(3):
            part = tr if s == 0 else [x for x in tr if x["state"] == s]
            n = sum(nb[0] for x in part for nb in x["nb"])
            b = sum(nb[1] for x in part for nb in x["nb"])
            dist.append(e100.share(b.sum(1), n.sum(1)))
            both.append(np.where(n >= e100.MIN_CELLS, e100.share(b, n), dist[s][:, None]))
        by_true, by_rank = [], []
        for k in range(K):
            part = [x for x, kk in zip(tr, k_tr) if kk == k]
            n, b = sum(rows(x)[0] for x in part), sum(rows(x)[1] for x in part)
            by_true.append(np.where(n >= e100.MIN_CELLS, e100.share(b, n), dist[0]))
            rn, rb = (sum(v) for v in zip(*(e96.by_rank(*nb) for x in part for nb in x["nb"])))
            by_rank.append(np.where(rn >= e100.MIN_CELLS, e100.share(rb, rn), by_true[k][:, None]))
        by_true = np.array(by_true)
        base = np.array([[np.mean(k_tr[grew == s] == k) for k in range(K)] for s in (False, True)])
        base_te = np.array([base[int(x["gain1"] >= e73.GROWS)] for x in te])
        x_of = lambda part, feat: np.array([x[feat] for x in part], float)  # noqa: E731
        probs = {}
        for s in sets:
            trees = HistGradientBoostingClassifier(random_state=0).fit(x_of(tr, s), k_tr)
            p = np.zeros((len(te), K))
            p[:, trees.classes_] = trees.predict_proba(x_of(te, s))
            probs[s] = (p + base_te) / 2
        count = {}
        for j, x in enumerate(te):
            nr, br = rows(x)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            kt = e100.klass(x["gain"], x["adv"], edges)
            ranked = [e96.by_rank(n, b) for n, b in x["nb"]]
            e = {"distance": err(dist[x["state"]]), "true": err(by_true[kt]),
                 "model": float(np.mean([e88.sse(n, b, both[x["state"]]) for n, b in x["nb"]]))}
            for s, p in probs.items():
                rank_p = sum(p[j, k] * by_rank[k] for k in range(K))
                e[f"amt_{s}"] = err(p[j] @ by_true)
                e[f"rank_{s}"] = float(np.mean([e88.sse(rn, rb, rank_p) for rn, rb in ranked]))
                e[f"ll_{s}"] = -math.log(max(p[j, kt], 1e-6))
            i = count.get(x["fire"], 0)
            count[x["fire"]] = i + 1
            for half in ("all", "even" if i % 2 == 0 else "odd"):
                a = acc.setdefault((x["fire"], lead, half), {"n": 0, "burned": 0.0, **{arm: 0.0 for arm in arms}})
                a["n"] += 1
                a["burned"] += br.sum()
                for arm in arms:
                    a[arm] += e[arm]
            series.setdefault((x["fire"], lead), []).append((x["gain"], x["expected"], x["gain1"]))
    res = {}
    for (fire, lead, half), a in acc.items():
        if a["burned"] > 0 and (half != "all" or a["n"] >= e100.MIN_FORECASTS):
            v = {"forecasts": a["n"], **{arm: a[arm] / a["n"] if arm.startswith("ll_") else 1 - a[arm] / a["burned"]
                                         for arm in arms}}
            if half == "all":
                g, m, y = zip(*series[(fire, lead)])
                v["rho_model"], v["rho_yesterday"] = rho(g, m), rho(g, y)
            res.setdefault(fire, {}).setdefault(str(lead), {})[half] = v
    return {f: {lead: v for lead, v in by.items() if "all" in v} for f, by in res.items()}


def load_feds():
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    data = {k: forecasts(e88.VARIANT, k, k, lambda s, k=k: e100.FEDS_RUNS / f"{k}_lead3_seed{s}.json") for k in index}
    train = sorted(k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"])
    test = sorted(k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"])
    camp = {f["campaign_name"]: k for k, f in index.items() if f["campaign_name"]}
    return data, train, test, camp


def check():
    """Before the plan: the predictors on the training fires only. No fit, no score."""
    data, train, _, _ = load_feds()
    rows = [x for k in train for x in data[k]]
    off = [abs(x["cells_npz"] - math.exp(x["night"][5])) for x in rows]
    print(f"{len(train)} training fires, {len(rows)} forecasts. Cells burned at the issuing step, FEDS file against "
          f"the scenario: largest difference {max(off):.0f} cells")
    for lead in r9.LEADS:
        part = [x for x in rows if x["lead"] == lead]
        ratio = np.array([x["expected"] / max(x["gain"], 1.0) for x in part if x["gain"] >= e73.GROWS])
        per = {}
        for x in part:
            per.setdefault(x["fire"], []).append((x["gain"], x["expected"], x["gain1"]))
        rm = [r for r in (rho(*list(zip(*v))[:2]) for v in per.values()) if r is not None]
        ry = [r for r in (rho(list(zip(*v))[0], list(zip(*v))[2]) for v in per.values()) if r is not None]
        print(f"lead {lead}: {len(part)} forecasts; the model's expected count over the true gain on growth windows, "
              f"quartiles {np.percentile(ratio, [25, 50, 75]).round(2).tolist()}; rank correlation with the true "
              f"gain within a fire, median over {len(rm)} fires: the model's count {np.median(rm):+.2f}, yesterday's "
              f"gain {np.median(ry):+.2f}")


def run(scan=False, promote=None):
    data, train, test, camp = load_feds()
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if scan:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(fit_score(rows([k for k in train if k not in held]), rows(held), SETS))
        res = {"scan": scores, "train_fires": len(train), "train_forecasts": len(rows(train))}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    pack = [x for f in e95.FIRES for x in forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s),
                                                    half=False)]
    sets = (*PACK_SETS, *([promote] if promote and promote not in PACK_SETS else []))
    feds = fit_score(rows(train), rows(test), sets)
    # on the test fires a set is read under rank only if it is the reference or the promoted one
    drop = {f"rank_{s}" for s in sets if s not in ("night", promote)}
    feds = {f: {lead: {h: {a: x for a, x in v.items() if a not in drop} for h, v in by.items()}
                for lead, by in leads.items()} for f, leads in feds.items()}
    res = {"pack": fit_score(rows(train), pack, PACK_SETS), "feds": feds, "promoted": promote,
           "train_fires": len(train), "train_forecasts": len(rows(train))}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


NAME = {"night": "night before", "model": "the model's count", "night_model": "night before + the model's count",
        "act_night": "half-days + night before", "act_night_model": "half-days + night before + the model's count"}


def gains(scores, lead, arm, ref="distance"):
    rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
    return np.array([r[arm] - r[ref] for r in rows])


def cell(g):
    q = np.percentile(g, [25, 50, 75])
    return f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()} of {len(g)}"


def many(scores, title, arms):
    print(f"\n{title}: median gain over the distance table (quartiles), fires ahead\n")
    print("| Days ahead | Fires | Distance table: median skill | " + " | ".join(label for _, label in arms) + " |")
    print("|---|---|---|" + "---|" * len(arms))
    for lead in r9.LEADS:
        ref = [v[str(lead)]["all"]["distance"] for v in scores.values() if str(lead) in v]
        print(f"| {lead} | {len(ref)} | {np.median(ref):+.3f} | "
              + " | ".join(cell(gains(scores, lead, arm)) for arm, _ in arms) + " |")


def increments(scores, sets, form, title, bar=False):
    print(f"\n{title}\n")
    print("| Days ahead | " + " | ".join(NAME[s] for s in sets) + " |")
    print("|---|" + "---|" * len(sets))
    for lead in r9.LEADS:
        cells = []
        for s in sets:
            g = gains(scores, lead, f"{form}_{s}", f"{form}_night")
            if form == "ll":
                g = -g
            ok = bar and np.median(g) >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
            cells.append(cell(g) + (" **meets the bar**" if ok else ""))
        print(f"| {lead} | " + " | ".join(cells) + " |")


def correlations(scores, title):
    print(f"\n{title}: rank correlation of the true gain with the model's expected count / with yesterday's gain, "
          f"within a fire\n")
    print("| Days ahead | Fires | The model's count: median (quartiles) | Yesterday's gain: median (quartiles) "
          "| Fires where the model's is the higher |")
    print("|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        rows = [(r["rho_model"], r["rho_yesterday"]) for r in rows
                if r["rho_model"] is not None and r["rho_yesterday"] is not None]
        m, y = np.array(rows).T
        q = lambda v: "{1:+.2f} ({0:+.2f} to {2:+.2f})".format(*np.percentile(v, [25, 50, 75]))  # noqa: E731
        print(f"| {lead} | {len(rows)} | {q(m)} | {q(y)} | {(m > y).sum()} |")


def tables(res):
    amt = lambda sets: [(f"amt_{s}", f"Amount: {NAME[s]}") for s in sets]  # noqa: E731
    rank = lambda sets: [(f"rank_{s}", f"Rank: {NAME[s]}") for s in sets]  # noqa: E731
    if "scan" in res:
        sc = res["scan"]
        print(f"\nFive-fold by fire inside the {res['train_fires']} training fires ({res['train_forecasts']} forecasts)")
        many(sc, "Read as amount", [("model", "The model's table"), *amt(SETS), ("true", "True class")])
        many(sc, "Read under rank", rank(SETS))
        increments(sc, CANDIDATES, "rank", "Under rank: gain over the night-before set (quartiles), fires above "
                   f"(the bar at three ahead: median at least {BAR_GAIN:+.3f} on at least {BAR_SHARE:.0%} of fires)",
                   bar=True)
        increments(sc, SETS[1:], "amt", "As amount: gain over the night-before set (quartiles), fires above")
        increments(sc, SETS[1:], "ll", "Fall in the mean log loss on the true class against the night-before set "
                   "(quartiles), fires where it fell")
        correlations(sc, "Training fires")
        return
    print(f"\nTables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts). Promoted by "
          f"the scan: {res['promoted'] or 'none'}")
    cols = [("model", "The model's table"), *amt(PACK_SETS), ("true", "True class")]
    print("\nThe pack at 120 m: gain over the distance table; in brackets the even- and odd-numbered forecasts\n")
    print("| Fire | Lead | Forecasts | Distance table | " + " | ".join(label for _, label in cols)
          + " | Rank correlation with the true gain: the model's count / yesterday's gain |")
    print("|---|---|---|---|" + "---|" * (len(cols) + 1))
    for f in e95.FIRES:
        for lead in r9.LEADS:
            v = res["pack"].get(f, {}).get(str(lead))
            if not v:
                continue
            g = lambda arm, h="all": v[h][arm] - v[h]["distance"] if h in v else float("nan")  # noqa: E731
            r = lambda x: "n/a" if x is None else f"{x:+.2f}"  # noqa: E731
            print(f"| {r9.name(f)} | {lead} | {v['all']['forecasts']} | {v['all']['distance']:+.3f} | " + " | ".join(
                f"{g(arm):+.3f} ({g(arm, 'even'):+.3f}, {g(arm, 'odd'):+.3f})" for arm, _ in cols)
                + f" | {r(v['all']['rho_model'])} / {r(v['all']['rho_yesterday'])} |")
    for lead in r9.LEADS:
        rows = [res["pack"][f][str(lead)]["all"] for f in e95.FIRES if str(lead) in res["pack"].get(f, {})]
        print(f"| median of {len(rows)} | {lead} | | {np.median([r['distance'] for r in rows]):+.3f} | " + " | ".join(
            f"{np.median([r[arm] - r['distance'] for r in rows]):+.3f}" for arm, _ in cols) + " | |")
    lead = "3"
    ok = []
    for f in e95.FIRES:
        v = res["pack"].get(f, {}).get(lead, {}).get("all")
        if v and v["amt_night_model"] >= max(v["model"], v["amt_night"]) - MARGIN:
            ok.append(f)
    print(f"\nGate (a), the pack at 120 m, three observations ahead: the amount forecast with the model's count is "
          f"within {MARGIN} of the better of the model's table and the night-before amount forecast, or above it, on "
          f"at least four of five fires ({len(ok)}: {', '.join(r9.name(f) for f in ok) or 'none'}) -> "
          f"{'passes' if len(ok) >= 4 else 'fails'}")
    fd = res["feds"]
    promoted = res["promoted"]
    many(fd, "The FEDS fires of 2020-2021", [("model", "The model's table"), *amt(PACK_SETS),
                                             *rank(["night", *([promoted] if promoted else [])]), ("true", "True class")])
    increments(fd, PACK_SETS[1:], "amt", "FEDS fires of 2020-2021, as amount: gain over the night-before set "
               "(quartiles), fires above")
    increments(fd, PACK_SETS[1:], "ll", "FEDS fires of 2020-2021: fall in the mean log loss on the true class against "
               "the night-before set (quartiles), fires where it fell")
    if promoted:
        increments(fd, [promoted], "rank", "Gate (b), FEDS fires of 2020-2021, under rank: the promoted set's gain "
                   f"over the night-before set (the bar at three ahead: median at least {BAR_GAIN:+.3f} on at least "
                   f"{BAR_SHARE:.0%} of fires)", bar=True)
    correlations(fd, "FEDS fires of 2020-2021")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="the predictors on the training fires; no fit, no score")
    ap.add_argument("--scan", action="store_true", help="(b): five-fold by fire inside the training fires")
    ap.add_argument("--promote", metavar="SET", choices=[*CANDIDATES, "none"],
                    help="(a) on the pack and the test fires, and (b)'s promoted set on the test fires")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.scan:
        tables(run(scan=True))
    elif args.promote:
        tables(run(promote=None if args.promote == "none" else args.promote))
    elif args.table:
        for name in (SCAN, OUT):
            if (c.EXP / name).exists():
                tables(json.loads((c.EXP / name).read_text()))
    else:
        ap.error("--check, --scan, --promote SET|none or --table")
