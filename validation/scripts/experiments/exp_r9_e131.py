#!/usr/bin/env python
"""E131 (Round 9, DS-063): the prior's floor at 0.0005 on the fires of 2020-2021. TEST_PLAN v3.68.

E130's scan: on the training fires the map as issued gains +0.083, +0.097, +0.090 with the floor at 0.0005, a
larger step over 0.002 (+0.027) than 0.002 was over 0.005 (+0.015), with the total forecast at 0.92 to 1.04 of
the truth. Here the arm goes to the unseen fires against E128's gate, read beside E128's 0.002 (its runs, same
folder). Tables from E130's scan runs.

Usage: python exp_r9_e131.py --promote | --score | --table | --floor
Writes: results/experiments/exp131_p0_floor_test/, exp131_p0_floor_test_scores.json
"""
import json
import shutil
import sys

import exp_r9_e130 as e130

e128, e123, c, ARM = e130.e128, e130.e123, e130.c, e130.ARM
SCORES = c.EXP / "exp131_p0_floor_test_scores.json"


def link():
    e130.link()
    for p in (c.EXP / "exp131_p0_floor_test").glob(f"*_{ARM}_seed*.json"):
        if not (e123.runs("test") / p.name).exists():
            (e123.runs("test") / p.name).symlink_to(p)


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--promote", action="store_true", help="run the arm on the fires of 2020-2021")
    p.add_argument("--score", action="store_true", help="score the test fires with E128's 0.002 beside")
    p.add_argument("--table", action="store_true", help="rebuild the tables")
    p.add_argument("--floor", action="store_true", help="where the final members sit against their floor")
    args = p.parse_args()
    if args.promote:
        js = e123.jobs("test", ARM)
        out = "exp131_p0_floor_test.json"
        c.dry_run(js, out) if args.dry_run else c.run_all(js, out, workers=args.workers)
    elif args.score:
        link()
        keep = c.EXP / e123.batch("test").replace(".json", "_scores.json")
        saved = keep.read_text() if keep.exists() else None      # E128's own scores file is left as it was
        res = e123.score("test", ["f002", ARM])
        shutil.copy(keep, SCORES)
        if saved is not None:
            keep.write_text(saved)
        e123.tables(res)
    elif args.table:
        e123.tables(json.loads(SCORES.read_text()))
    elif args.floor:
        link()
        e128.floor("test")
    else:
        sys.exit(__doc__)
