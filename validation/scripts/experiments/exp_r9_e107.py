#!/usr/bin/env python
"""E107 (Round 9, DS-058): a switch for the weight on yesterday's share. TEST_PLAN v3.46.

E105, E106: the mean of the fitted amount forecast and yesterday's share
by row is the no-model forecast to carry, and on Bear only yesterday's
share at full weight works (+0.046 against the mean's +0.008 at three
observations ahead). Nothing yet says, the night before, that a forecast
is of Bear's kind. Candidates, each known when the forecast is issued:

  size_50, size_75, size_90   the fire's area is at or above the median / upper quartile / upper tenth of the
                              training forecasts' (4,800 / 11,000 / 19,600 cells of 125 m)
  run3                        the fire gained at least 50 cells on each of the last three days
  size_75_run3                both

Where a rule is true the forecast reads yesterday's share alone;
elsewhere the mean of the two (E105). E105's pipeline unchanged.

`--scan`: five-fold by fire inside the 47 training fires; the plan's rule
promotes one rule or none. Then the FEDS fires of 2020-2021 and the pack
at 120 m (`--promote RULE|none`); with none, only how often each rule
fires on the pack is reported, not a score.

Usage: python exp_r9_e107.py --scan | --promote RULE|none | --table
Writes: results/experiments/exp107_scan.json, exp107_switch.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e104 as e104  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT, SCAN = "exp107_switch.json", "exp107_scan.json"
LN_AREA = {"size_50": 8.48, "size_75": 9.31, "size_90": 9.88}        # ln cells; x["night"][5] is ln area at issue
run3 = lambda x: all(g >= math.log1p(e73.GROWS) for g in x["night"][:3])  # noqa: E731
RULES = {**{k: (lambda x, t=t: x["night"][5] >= t) for k, t in LN_AREA.items()}, "run3": run3,
         "size_75_run3": lambda x: x["night"][5] >= LN_AREA["size_75"] and run3(x)}
e104.MEAN = True
e104.SWITCH = RULES
e104.ARMS = (*e104.ARMS, "mean", "rank_mean", *RULES, *[f"on_{k}" for k in RULES])
MIN_CHANGED, BAR_GAIN, BAR_SHARE, MARGIN = 10, 0.003, 0.6, 0.005


def changed(scores, lead, rule):
    """Per fire with any forecast switched: the rule's skill minus the mean's."""
    rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
    return np.array([r[rule] - r["mean"] for r in rows if r[f"on_{rule}"] > 0]), len(rows)


def run(scan=False, promote=None):
    data, train, test, camp = e100.load_feds()
    rows = lambda keys: [x for k in keys for x in data[k]]  # noqa: E731
    if scan:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(e104.fit_score(rows([k for k in train if k not in held]), rows(held)))
        res = {"scan": scores}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    pack = [x for f in e95.FIRES
            for x in e100.forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s))]
    drop = {k for k in RULES if k != promote}   # an unpromoted rule's score is not kept; how often it fires is
    cut = lambda scores: {f: {lead: {h: {a: v for a, v in x.items() if a not in drop} for h, x in by.items()}  # noqa: E731
                              for lead, by in leads.items()} for f, leads in scores.items()}
    res = {"pack": cut(e104.fit_score(rows(train), pack)), "feds": cut(e104.fit_score(rows(train), rows(test))),
           "promoted": promote}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    if "scan" in res:
        sc = res["scan"]
        print("\nFive-fold by fire inside the 47 training fires. Among the fires a rule changes: its gain over the mean "
              f"of the two, median (quartiles), fires above. The bar at three ahead: at least {MIN_CHANGED} fires "
              f"changed, median at least {BAR_GAIN:+.3f}, above on at least {BAR_SHARE:.0%}\n")
        print("| Days ahead | Fires | " + " | ".join(RULES) + " |")
        print("|---|---|" + "---|" * len(RULES))
        for lead in r9.LEADS:
            cells = []
            for k in RULES:
                d, n = changed(sc, lead, k)
                q = np.percentile(d, [25, 50, 75]) if len(d) else [float("nan")] * 3
                ok = (lead == 3 and len(d) >= MIN_CHANGED and q[1] >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE)
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(d > 0).sum()} of {len(d)} changed"
                             + (" **meets the bar**" if ok else ""))
            print(f"| {lead} | {n} | " + " | ".join(cells) + " |")
        return
    rule = res["promoted"]
    print(f"\nPromoted by the scan: {rule or 'none'}")
    print("\nThe pack at 120 m: the share of each fire's burned cells that falls in forecasts a rule switches to "
          "yesterday's share alone, at one / two / three ahead\n")
    print("| Fire | " + " | ".join(RULES) + " |")
    print("|---|" + "---|" * len(RULES))
    for f in e95.FIRES:
        print(f"| {r9.name(f)} | " + " | ".join(
            " / ".join(f"{res['pack'][f][str(lead)]['all'][f'on_{k}']:.0%}" for lead in r9.LEADS) for k in RULES) + " |")
    if not rule:
        return
    print("\nThe pack at 120 m, gain over the distance table: the model's table / the mean (E105) / the promoted rule\n")
    for f in e95.FIRES:
        print(f"| {r9.name(f)} | " + " | ".join(
            " / ".join(f"{res['pack'][f][str(lead)]['all'][a] - res['pack'][f][str(lead)]['all']['distance']:+.3f}"
                       for a in ("model", "mean", rule)) for lead in r9.LEADS) + " |")
    for lead in r9.LEADS:
        d, n = changed(res["feds"], lead, rule)
        q = np.percentile(d, [25, 50, 75])
        print(f"FEDS fires of 2020-2021, lead {lead}: {len(d)} of {n} fires changed; over the mean {q[1]:+.4f} "
              f"({q[0]:+.4f} to {q[2]:+.4f}), above on {(d > 0).sum()}")
    d, _ = changed(res["feds"], 3, rule)
    ok = len(d) and np.median(d) >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE
    pk = [f for f in e95.FIRES if res["pack"][f]["3"]["all"][rule] >= res["pack"][f]["3"]["all"]["model"] - MARGIN]
    print(f"Gate (a), the test fires, three ahead: {'passes' if ok else 'fails'}")
    print(f"Gate (b), the pack, three ahead: within {MARGIN} of the model's table or above it on {len(pk)} of five "
          f"({', '.join(r9.name(f) for f in pk) or 'none'}); asked four -> {'passes' if len(pk) >= 4 else 'fails'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the training fires")
    ap.add_argument("--promote", metavar="RULE", choices=[*RULES, "none"], help="the test fires and the pack")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.scan:
        tables(run(scan=True))
    elif args.promote:
        tables(run(promote=None if args.promote == "none" else args.promote))
    elif args.table:
        for name in (SCAN, OUT):
            if (c.EXP / name).exists():
                tables(json.loads((c.EXP / name).read_text()))
    else:
        ap.error("--scan, --promote RULE|none or --table")
