#!/usr/bin/env python
"""E99 (Round 9, DS-050): the weather upper bound on the test fires; the fire's last half-days as predictors.
TEST_PLAN v3.38.

E98, inside the training fires: a hedged forecast of the class of a
fire's advance, mixed over the true-amount tables, gains +0.015 to +0.02
over the grew-or-not table when given the window's own weather, and
nothing issuable reaches +0.01. Two things follow, both with E98's
forecasts, classes, tables and fits unchanged (`exp_r9_e98.py`).

(a) `--confirm`: the two window's-own-weather arms that met the bar
    (logistic; trees averaged with the base frequencies) fitted on the 56
    training fires and scored on the 44 fires of 2020-2021. An upper
    bound: gridMET is an analysis. No issuable arm is scored there.

(b) `--scan`: two more predictor sets that are on file the night before,
    five-fold by fire inside the training fires, under E98's promotion
    rule:
      half-days   history + ln(1 + cells gained) in each of the last four 12-hour steps, ln(1 + new fire
                  pixels) FEDS records in each, and the share of yesterday's gain that came in its second half
      half-days + the night before's weather

Usage: python exp_r9_e99.py --scan | --confirm | --promote ARM
Writes: results/experiments/exp99_scan.json, exp99_upper_bound.json, exp99_promoted.json
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e98 as e98  # noqa: E402
import r8_common as c  # noqa: E402

BOUND = ("logit_perfect", "half_perfect")
SCAN_FEATS = ("history", "night", "activity", "activity_night")


def keep(res, arms):
    """Drop every arm but the reference, the named ones and the ceiling from a result."""
    want = {"forecasts", "state", "true", *arms}
    res["fires"] = {k: {lead: {a: v for a, v in by.items() if a in want} for lead, by in leads.items()}
                    for k, leads in res["fires"].items()}
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", action="store_true", help="(b): five-fold by fire inside the training fires")
    ap.add_argument("--confirm", action="store_true", help="(a): the upper-bound arms on the test fires")
    ap.add_argument("--promote", metavar="ARM", help="(b): a promoted issuable arm on the test fires")
    args = ap.parse_args()
    if args.scan:
        e98.set_feats(SCAN_FEATS)
        e98.SCAN = "exp99_scan.json"
        e98.tables(e98.run(check=True), check=True)
    elif args.confirm:
        e98.OUT = "exp99_upper_bound.json"
        res = keep(e98.run(confirm=BOUND[0]), BOUND)
        (c.EXP / e98.OUT).write_text(json.dumps(res, indent=1))
        e98.tables(res, confirm=BOUND[0], only=("true", *BOUND))
    elif args.promote:
        e98.set_feats(SCAN_FEATS)
        assert args.promote in e98.FITS and "perfect" not in args.promote
        e98.OUT = "exp99_promoted.json"
        res = keep(e98.run(confirm=args.promote), (args.promote,))
        (c.EXP / e98.OUT).write_text(json.dumps(res, indent=1))
        e98.tables(res, confirm=args.promote, only=("true", args.promote))
    else:
        ap.error("--scan, --confirm or --promote ARM")
