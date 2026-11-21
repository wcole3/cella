#!/usr/bin/env python
"""E127 (Round 9, DS-063): a larger daily rate shock. TEST_PLAN v3.64.

E124's scan: the map as issued gains +0.06 with a shock of log standard deviation 0.5 and +0.14 with 1.0, the top
of the range tried. Two more values, 1.5 and 2.0, on the 47 training fires only: a scan, no gate. E124's two arms
are linked beside these so one table reads all four.

Usage: python exp_r9_e127.py --scan [--arm A] | --score | --table
Writes: results/experiments/exp127_rate_noise_wide_scan*.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e123 as e123  # noqa: E402

c = e123.c
e123.CFG = {"stem": "exp127_rate_noise_wide",
            "arms": {"s20": {"SMC_RATE_NOISE": "2.0"}, "s15": {"SMC_RATE_NOISE": "1.5"}}}
OLD = ("s05", "s10")


def link():
    dst = e123.runs("scan")
    dst.mkdir(exist_ok=True)
    for p in (c.EXP / "exp124_rate_noise_scan").glob("*_seed*.json"):
        if not (dst / p.name).exists():
            (dst / p.name).symlink_to(p)


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--scan", action="store_true", help="run the arms on the training fires")
    p.add_argument("--arm", choices=list(e123.CFG["arms"]), help="with --scan: one arm only")
    p.add_argument("--score", action="store_true", help="score the scan with E124's two arms beside")
    p.add_argument("--table", action="store_true", help="rebuild the tables")
    args = p.parse_args()
    if args.scan:
        js = [j for arm in ([args.arm] if args.arm else e123.CFG["arms"]) for j in e123.jobs("scan", arm)]
        c.dry_run(js, e123.batch("scan")) if args.dry_run else c.run_all(js, e123.batch("scan"), workers=args.workers)
    elif args.score:
        link()
        have = [a for a in e123.CFG["arms"] if list(e123.runs("scan").glob(f"*_{a}_seed*.json"))]
        e123.tables(e123.score("scan", [*OLD, *have]))
    elif args.table:
        e123.tables(json.loads((c.EXP / e123.batch("scan").replace(".json", "_scores.json")).read_text()))
