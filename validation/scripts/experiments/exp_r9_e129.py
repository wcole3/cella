#!/usr/bin/env python
"""E129 (Round 9, DS-063): the daily rate shock at a log standard deviation of 1.5, on unseen fires. TEST_PLAN v3.66.

E127's scan on the 47 training fires: the map as issued keeps rising with the shock (+0.13 to +0.15 at 1.0, +0.21
to +0.28 at 1.5, +0.27 to +0.35 at 2.0). At 1.5 the ensemble's expected growth still sums to the truth's (0.89 to
1.02 of it); at 2.0 it falls to 0.64 to 0.76, so part of that arm's gain is forecasting less fire. Here 1.5 goes
to the fires of 2020-2021 and to the pack, read against the standing runs and against E124's 1.0 (linked).

The runner is E127's configuration with E123's machinery.

Usage: python exp_r9_e129.py --promote | --pack | --score SET | --table SET | --amount SET     (SET: test, pack)
Writes: results/experiments/exp127_rate_noise_wide_{test,pack}*.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e127 as e127  # noqa: E402  (sets E123's CFG: arms s20, s15)

e123, c = e127.e123, e127.c
e122, e73, r9 = e123.e122, e123.e122.e73, e123.r9
ARM, OLD = "s15", "s10"


def link(which):
    e127.link()
    dst = e123.runs(which)
    dst.mkdir(exist_ok=True)
    for p in (c.EXP / f"exp124_rate_noise_{which}").glob(f"*_{OLD}_seed*.json"):
        if not (dst / p.name).exists():
            (dst / p.name).symlink_to(p)


def amount(which):
    """The ensemble's expected growth against the truth's, per arm and lead."""
    _, train, test, _ = e122.fires()
    keys = {"scan": train, "test": test, "pack": e123.e95.FIRES}[which]
    print("| Runs | Lead | Quiet windows | Sum expected / sum of true growth | Median expected, quiet windows | "
          "Median expected and true, growing windows | Share with expected over true |")
    print("|---|---|---|---|---|---|---|")
    for arm in ("base", OLD, ARM):
        rows = e123.rows_of(which, arm, keys)
        for lead in r9.LEADS:
            x = [r for v in rows.values() for r in v if r["lead"] == lead]
            e, g = np.array([r["expected"] for r in x], float), np.array([r["gain"] for r in x], float)
            quiet = g < e73.GROWS
            print(f"| {'standing' if arm == 'base' else arm} | {lead} | {quiet.mean():.2f} | {e.sum() / g.sum():.2f} | "
                  f"{np.median(e[quiet]):.0f} | {np.median(e[~quiet]):.0f}, {np.median(g[~quiet]):.0f} | "
                  f"{np.mean(e > g):.2f} |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--promote", action="store_true", help="run s15 on the fires of 2020-2021")
    p.add_argument("--pack", action="store_true", help="run s15 on the pack at 120 m")
    p.add_argument("--score", choices=("test", "pack"))
    p.add_argument("--table", choices=("test", "pack"))
    p.add_argument("--amount", choices=("scan", "test", "pack"))
    args = p.parse_args()
    which = "test" if args.promote else "pack" if args.pack else None
    if which:
        js = e123.jobs(which, ARM)
        c.dry_run(js, e123.batch(which)) if args.dry_run else c.run_all(js, e123.batch(which), workers=args.workers)
    elif args.score:
        link(args.score)
        e123.tables(e123.score(args.score, [OLD, ARM]))
    elif args.table:
        e123.tables(json.loads((c.EXP / e123.batch(args.table).replace(".json", "_scores.json")).read_text()))
    elif args.amount:
        link(args.amount) if args.amount != "scan" else e127.link()
        amount(args.amount)
