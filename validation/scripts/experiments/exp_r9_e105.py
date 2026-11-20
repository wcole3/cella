#!/usr/bin/env python
"""E105 (Round 9, DS-056): the plain mean of the two no-model forecasts. TEST_PLAN v3.44.

E104: the fitted forecast of the class of a fire's advance (E100) and the
table keyed on yesterday's share by distance row (E102) are each best on a
different kind of fire, and neither a joint table nor a product joins
them. A mean of two probability forecasts never scores below the mean of
their scores and has nothing to fit.

E104's pipeline and arms unchanged, with two more:

  mean              (the amount forecast + yesterday's share) / 2, cell by cell
  rank under mean   (the rank under the amount forecast + yesterday's share) / 2: the model's place on it

Tables and fits from the 47 pre-fire FEDS fires of 2017-2019; scored on
the pack's five pre-fire fires at 120 m and the FEDS fires of 2020-2021.
No scan: there is nothing to choose.

Usage: python exp_r9_e105.py --check | (no flag) | --table
Writes: results/experiments/exp105_mean.json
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

OUT = "exp105_mean.json"
e104.MEAN = True
e104.ARMS = (*e104.ARMS, "mean", "rank_mean")
e104.NAME.update(mean="Mean of the two", rank_mean="Rank under the mean")
SHOW = ("model", "amount", "yesterday", "mean", "rank_amount", "rank_mean")
MARGIN, SLACK, SHARE = 0.005, 0.003, 0.6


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


def tables(res):
    if "check" in res:
        e104.many(res["check"], "Five-fold by fire inside the 47 training fires: gain over the distance table, median "
                  "(quartiles), fires above", SHOW)
        e104.many(res["check"], "The same: gain over the amount forecast", ("mean",), ref="amount")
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
        near = [r9.name(f) for f in e95.FIRES if str(lead) in res["pack"].get(f, {})
                and (lambda r: r["mean"] >= r["model"] - MARGIN)(res["pack"][f][str(lead)]["all"])]
        print(f"| median of {len(rows)} | {lead} | | {np.median([r['distance'] for r in rows]):+.3f} | " + " | ".join(
            f"{np.median([r[a] - r['distance'] for r in rows]):+.3f}" for a in SHOW) + " |")
        print(f"| the mean within {MARGIN} of the model's table or above | {lead} | {len(near)}: {', '.join(near) or 'none'} |"
              + " |" * (len(SHOW) + 1))
    e104.many(res["feds"], "The FEDS fires of 2020-2021: gain over the distance table, median (quartiles), fires above",
              SHOW)
    e104.many(res["feds"], "The FEDS fires of 2020-2021: gain over the amount forecast", ("mean", "yesterday"),
              ref="amount")
    e104.many(res["feds"], "The FEDS fires of 2020-2021: gain over the rank under the amount forecast", ("rank_mean",),
              ref="rank_amount")
    lead = "3"
    pk = [f for f in e95.FIRES if lead in res["pack"].get(f, {})
          and res["pack"][f][lead]["all"]["mean"] >= res["pack"][f][lead]["all"]["model"] - MARGIN]
    rows = [v[lead]["all"] for v in res["feds"].values() if lead in v]
    d = np.array([r["mean"] - r["distance"] for r in rows])
    a = np.median([r["amount"] - r["distance"] for r in rows])
    ok_a = np.median(d) >= a - SLACK and (d > 0).mean() >= SHARE
    print(f"\nGate (a), the test fires, three ahead: the mean's median gain over the distance table is {np.median(d):+.4f} "
          f"(asked at least the amount forecast's {a:+.4f} less {SLACK}) and it is above the table on "
          f"{(d > 0).mean():.0%} of {len(d)} fires (asked {SHARE:.0%}) -> {'passes' if ok_a else 'fails'}")
    print(f"Gate (b), the pack at 120 m, three ahead: the mean is within {MARGIN} of the model's table or above it on at "
          f"least four of five fires ({len(pk)}: {', '.join(r9.name(f) for f in pk) or 'none'}) -> "
          f"{'passes' if len(pk) >= 4 else 'fails'}")
    print(f"Both: {'one no-model forecast holds on both kinds of fire' if ok_a and len(pk) >= 4 else 'not both'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="five-fold by fire inside the training fires; no pack, no test")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    tables(json.loads((c.EXP / OUT).read_text()) if args.table else run(args.check))
