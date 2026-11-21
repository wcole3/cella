#!/usr/bin/env python
"""E130 (Round 9, DS-063): the floor of the spread probability's prior at 0.0005. TEST_PLAN v3.67.

E128: the map as issued gains +0.05 with the floor at 0.005 and +0.06 at 0.002 on the training fires, and a
quarter of a fire's final members are still within a quarter of the floor at 0.002. One more value, four times
lower, on the 47 training fires only: a scan, no gate, nothing promoted. Its reports are linked into E128's runs
folder so one table reads all three arms.

Usage: python exp_r9_e130.py --scan | --score | --table | --floor
Writes: results/experiments/exp130_p0_floor_scan/, exp130_p0_floor_scan_scores.json
"""
import json
import shutil
import sys

import exp_r9_e128 as e128

e123, c = e128.e123, e128.e123.c
ARM = "f0005"
e123.CFG["arms"][ARM] = {"SMC_PRIOR": str(e128.PRIORS / "p0_floor_00005.json")}
e128.FLOOR[ARM] = 0.0005
SCORES = c.EXP / "exp130_p0_floor_scan_scores.json"


def link():
    for p in (c.EXP / "exp130_p0_floor_scan").glob(f"*_{ARM}_seed*.json"):
        if not (e123.runs("scan") / p.name).exists():
            (e123.runs("scan") / p.name).symlink_to(p)


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--scan", action="store_true", help="run the arm on the training fires")
    p.add_argument("--score", action="store_true", help="score the scan with E128's two arms beside")
    p.add_argument("--table", action="store_true", help="rebuild the tables")
    p.add_argument("--floor", action="store_true", help="where the final members sit against their floor")
    args = p.parse_args()
    if args.scan:
        js = e123.jobs("scan", ARM)
        out = "exp130_p0_floor_scan.json"
        c.dry_run(js, out) if args.dry_run else c.run_all(js, out, workers=args.workers)
    elif args.score:
        link()
        keep = c.EXP / e123.batch("scan").replace(".json", "_scores.json")
        saved = keep.read_text() if keep.exists() else None      # E128's own scores file is left as it was
        res = e123.score("scan", ["f005", "f002", ARM])
        shutil.copy(keep, SCORES)
        if saved is not None:
            keep.write_text(saved)
        e123.tables(res)
    elif args.table:
        e123.tables(json.loads(SCORES.read_text()))
    elif args.floor:
        link()
        e128.floor("scan")
    else:
        sys.exit(__doc__)
