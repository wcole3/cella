#!/usr/bin/env python
"""E106 (Round 9, DS-057): the weather bound for the mean of the two no-model forecasts. TEST_PLAN v3.45.

E105: the plain mean of the fitted amount forecast and yesterday's share
by row is level with the best issuable forecast on unseen fires and
matches the model's table on the pack at one and two observations ahead,
not at three. The model is given the window's wind; the mean is not.
E99 and E100: the amount forecast given the window's own weather (gridMET,
an analysis: an upper bound on any weather forecast) gains about twice
what the night-before one does on unseen fires.

E105's pipeline and arms, with two more:

  amount, own weather   E100's bound arm: the logistic class fit on history and the window's own weather,
                        mixed over the true-class tables
  mean, own weather     (that + yesterday's share) / 2

Tables and fits from the 47 pre-fire FEDS fires of 2017-2019; scored on
the pack's five pre-fire fires at 120 m and the FEDS fires of 2020-2021.
No scan.

Usage: python exp_r9_e106.py --check | (no flag) | --table
Writes: results/experiments/exp106_mean_weather.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e104 as e104  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp106_mean_weather.json"
e104.MEAN = e104.PERFECT = True
e104.ARMS = (*e104.ARMS, "mean", "rank_mean", "amount_perfect", "mean_perfect")
e104.NAME.update(mean="Mean of the two (E105)", amount_perfect="Amount forecast, own weather (a bound)",
                 mean_perfect="Mean, own weather (a bound)")
SHOW = ("model", "amount", "yesterday", "mean", "amount_perfect", "mean_perfect")
MARGIN, BAR_GAIN, BAR_SHARE = 0.005, 0.003, 0.6


def keep(scores):
    want = {"forecasts", "distance", "true", *SHOW}
    return {f: {lead: {h: {a: v for a, v in x.items() if a in want} for h, x in by.items()}
                for lead, by in leads.items()} for f, leads in scores.items()}


def run(check=False):
    data, train, test, camp = e100.load_feds()
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if check:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(e104.fit_score(rows([k for k in train if k not in held]), rows(held)))
        return {"check": keep(scores)}
    pack = [x for f in e95.FIRES
            for x in e100.forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s))]
    res = {"pack": keep(e104.fit_score(rows(train), pack)), "feds": keep(e104.fit_score(rows(train), rows(test))),
           "train_fires": len(train), "train_forecasts": len(rows(train))}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def near(res, lead, arm):
    return [f for f in e95.FIRES if str(lead) in res["pack"].get(f, {})
            and res["pack"][f][str(lead)]["all"][arm] >= res["pack"][f][str(lead)]["all"]["model"] - MARGIN]


def tables(res):
    if "check" in res:
        e104.many(res["check"], "Five-fold by fire inside the 47 training fires: gain over the distance table, median "
                  "(quartiles), fires above", SHOW)
        e104.many(res["check"], "The same: gain over the mean of the two (E105)", ("mean_perfect", "amount_perfect"),
                  ref="mean")
        return
    print(f"\nTables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts).")
    print("\nThe pack at 120 m: gain over the distance table; in brackets the even- and odd-numbered forecasts\n")
    print("| Fire | Lead | Forecasts | Distance table | " + " | ".join(e104.NAME[a] for a in SHOW) + " |")
    print("|---|---|---|---|" + "---|" * len(SHOW))
    for f in e95.FIRES:
        for lead in r9.LEADS:
            v = res["pack"].get(f, {}).get(str(lead))
            if not v:
                continue
            g = lambda arm, h="all": v[h][arm] - v[h]["distance"] if h in v else float("nan")  # noqa: E731
            print(f"| {r9.name(f)} | {lead} | {v['all']['forecasts']} | {v['all']['distance']:+.3f} | " + " | ".join(
                f"{g(a):+.3f} ({g(a, 'even'):+.3f}, {g(a, 'odd'):+.3f})" for a in SHOW) + " |")
    for lead in r9.LEADS:
        rows = [res["pack"][f][str(lead)]["all"] for f in e95.FIRES if str(lead) in res["pack"].get(f, {})]
        print(f"| median of {len(rows)} | {lead} | | {np.median([r['distance'] for r in rows]):+.3f} | " + " | ".join(
            f"{np.median([r[a] - r['distance'] for r in rows]):+.3f}" for a in SHOW) + " |")
        print(f"| within {MARGIN} of the model's table or above | {lead} | | | | " + " | ".join(
            f"{len(near(res, lead, a))}: {', '.join(r9.name(f) for f in near(res, lead, a)) or 'none'}"
            for a in SHOW[1:]) + " |")
    e104.many(res["feds"], "The FEDS fires of 2020-2021: gain over the distance table, median (quartiles), fires above",
              SHOW)
    e104.many(res["feds"], f"Gate (a), the FEDS fires of 2020-2021: gain over the mean of the two (the bar at three "
              f"ahead: median at least {BAR_GAIN:+.3f} on at least {BAR_SHARE:.0%} of fires)",
              ("mean_perfect", "amount_perfect"), ref="mean")
    e104.many(res["feds"], "The FEDS fires of 2020-2021: the mean with own weather over the amount forecast with own "
              "weather", ("mean_perfect",), ref="amount_perfect")
    rows = [v["3"]["all"] for v in res["feds"].values() if "3" in v]
    d = np.array([r["mean_perfect"] - r["mean"] for r in rows])
    ok_a = np.median(d) >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE
    pk = near(res, 3, "mean_perfect")
    print(f"\nGate (a), the test fires, three ahead: the mean with the window's own weather is above the mean on "
          f"{(d > 0).mean():.0%} of {len(d)} fires (asked {BAR_SHARE:.0%}), median {np.median(d):+.4f} (asked "
          f"{BAR_GAIN:+.3f}) -> {'passes' if ok_a else 'fails'}")
    print(f"Gate (b), the pack at 120 m, three ahead: the mean with the window's own weather is within {MARGIN} of the "
          f"model's table or above it on at least four of five fires ({len(pk)}: "
          f"{', '.join(r9.name(f) for f in pk) or 'none'}) -> {'passes' if len(pk) >= 4 else 'fails'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="five-fold by fire inside the training fires; no pack, no test")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    tables(json.loads((c.EXP / OUT).read_text()) if args.table else run(args.check))
