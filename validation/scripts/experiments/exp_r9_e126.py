#!/usr/bin/env python
"""E126 (Round 9, DS-063): the three speculative switches together. TEST_PLAN v3.64.

E122 (weather rate, gain a gene), E123 (stalled edge relit, 8-cell blocks, q = 0.10) and E124 (daily rate shock,
s = 1.0) were each promoted from a scan of the 47 training fires. Here one arm, `all`, turns the three on in the
same run. It is read against the standing runs and against each switch alone, whose reports are linked beside
this arm's as `rate`, `rim` and `noise` (missing sets are left out of the table).

Usage: python exp_r9_e126.py --scan | --promote | --pack | --score SET | --table SET        (SET: scan, test, pack)
Writes: results/experiments/exp126_together_*.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e123 as e123  # noqa: E402

c, r9 = e123.c, e123.r9
e123.CFG = {"stem": "exp126_together",
            "arms": {"all": {"SMC_RATE_INDEX": "rate_own.json", "SMC_RATE_GAIN_MAX": "3", "SMC_OLD_RIM_LIGHT": "0.10",
                             "SMC_OLD_RIM_BLOCK": "8", "SMC_RATE_NOISE": "1.0"}}}
ALONE = {"rate": ("gene", {"scan": "exp122_weather_rate_scan", "test": "exp122_weather_rate",
                           "pack": "exp122_weather_rate_pack"}),
         "rim": ("b8_q10", {w: f"exp123_old_rim_{w}" for w in e123.SETS}),
         "noise": ("s10", {w: f"exp124_rate_noise_{w}" for w in e123.SETS})}


def link(which):
    """Each switch's own reports beside this arm's; returns the arms that are complete for the set."""
    have = []
    for arm, (old, dirs) in ALONE.items():
        ok = True
        for w in {"scan", which}:                      # a set's tables are made from the scan's runs
            src, dst = sorted((c.EXP / dirs[w]).glob(f"*_{old}_seed*.json")), e123.runs(w)
            dst.mkdir(exist_ok=True)
            ok = ok and bool(src)
            for p in src:
                at = dst / p.name.replace(f"_{old}_seed", f"_{arm}_seed")
                if not at.exists():
                    at.symlink_to(p)
        if ok:
            have.append(arm)
    return have


def against(res):
    """`all` minus each switch alone, fire by fire."""
    print("\n`all` minus each switch alone, fire by fire: median, fires above zero of those read\n")
    print("| Alone | Read as | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " |")
    print("|---|---|" + "---|" * len(r9.LEADS))
    for arm in [a for a in res["arms"] if a not in ("base", "all")]:
        for what, src, field in (("the map as issued", res["raw"], "skill"), ("the model table", res["arms"], "model")):
            cells = []
            for lead in r9.LEADS:
                g = e123.paired(src["all"], src[arm], lead, field)
                cells.append(f"{np.median(g):+.4f}, {(g > 0).sum()} of {len(g)}")
            print(f"| {arm} | {what} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--scan", action="store_true", help="the arm on the training fires")
    p.add_argument("--promote", action="store_true", help="the arm on the fires of 2020-2021")
    p.add_argument("--pack", action="store_true", help="the arm on the pack at 120 m")
    p.add_argument("--score", choices=e123.SETS)
    p.add_argument("--table", choices=e123.SETS)
    args = p.parse_args()
    which = "scan" if args.scan else "test" if args.promote else "pack" if args.pack else None
    if which:
        js = e123.jobs(which, "all")
        c.dry_run(js, e123.batch(which)) if args.dry_run else c.run_all(js, e123.batch(which), workers=args.workers)
    elif args.score:
        res = e123.score(args.score, [*link(args.score), "all"])
        e123.tables(res)
        against(res)
    elif args.table:
        res = json.loads((c.EXP / e123.batch(args.table).replace(".json", "_scores.json")).read_text())
        e123.tables(res)
        against(res)
