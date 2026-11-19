#!/usr/bin/env python
"""E90 (Round 9, DS-046): the model's over-confidence, with the knobs it has.
TEST_PLAN v3.28.

As issued, the model's probability map is below "the fire does nothing"
on 37 of 44 unseen fires (E88): it forecasts too much growth and is too
sure of it. Every sweep of the filter so far was judged on IoU. Here the
filter's existing settings are swept and judged on the Brier skill of the
raw map, on fires the model was never tuned on.

Scan: the 47 pre-fire FEDS fires of 2017-2019 (`feds125_t12`), seed 0, the
default forecast mode named, 32 members, `SMC_LEAD=3`. One setting changed
at a time from the default (`SMC_BETA=10`, `SMC_SIGMA=0.2`,
`SMC_IMMIGRANTS=0.2`, the default prior):

  beta3 / beta30      SMC_BETA 3 / 30: flatter / sharper weights
  sigma05             SMC_SIGMA 0.5: larger mutations
  imm05               SMC_IMMIGRANTS 0.5: half the members drawn afresh from the prior each day
  floor002            the prior on p0 reaching down to 0.02 (default floor 0.08): slower fires allowed

The default arm is E88's seed 0. Score per fire: Brier skill of the map as issued over "no growth", one
observation ahead; and the growth the map expects over the growth observed.

Promotion: the arm with the highest median skill on the 47 fires, if it is at least 0.05 above the default's.
A promoted arm is then run on all 96 scenarios with seeds 0-4 and compared with E88 on the 44 fires of
2020-2021 (`--confirm ARM`).

Usage: python exp_r9_e90.py [--dry-run] [--table] [--workers N] | --confirm ARM [--table]
Writes: results/experiments/exp90_scan/ , exp90_scan.json , exp90_confirm_<arm>/
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp90_scan.json"
VARIANT = e88.VARIANT
PRIOR = Path(__file__).resolve().parent / "priors" / "p0_floor_002.json"
ARMS = {"beta3": {"SMC_BETA": "3"}, "beta30": {"SMC_BETA": "30"}, "sigma05": {"SMC_SIGMA": "0.5"},
        "imm05": {"SMC_IMMIGRANTS": "0.5"}, "floor002": {"SMC_PRIOR": str(PRIOR)}}
PROMOTE = 0.05


def keys(years):
    return [f["key"] for f in e88.fires(VARIANT) if f["year"] in years and not f["campaign_name"]]


def jobs():
    return [(k, f"{arm}_seed0", {**e88.ENV, **env, "SMC_SEED": "0"}, 32, "assim", VARIANT)
            for arm, env in ARMS.items() for k in keys(e88.TRAIN_YEARS)]


def raw(path, lead=1):
    rep = json.loads(Path(path).read_text())
    ps = [p for p in rep["lead"]["probability"] if p["lead"] == lead]
    burned = sum(p["burned"] for p in ps)
    if len(ps) < e88.MIN_FORECASTS or burned <= 0:
        return None
    return 1 - sum(p["sse"] for p in ps) / burned, sum(p["expected"] for p in ps) / burned


def summarise():
    res = {}
    for arm in ("default", *ARMS):
        rows = {}
        for k in keys(e88.TRAIN_YEARS):
            path = (c.EXP / "exp88_model_hundred" / f"{k}_lead3_seed0.json" if arm == "default"
                    else c.EXP / "exp90_scan" / f"{k}_{arm}_seed0.json")
            v = raw(path)
            if v:
                rows[k] = v
        res[arm] = rows
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    base = res["default"]
    print(f"\n{len(base)} training fires (2017-2019), seed 0, one observation ahead: the model's map as issued\n")
    print("| Setting | Median Brier skill over \"no growth\" (quartiles) | Fires above zero | Above the default on "
          "| Median change | Median growth expected / observed |")
    print("|---|---|---|---|---|---|")
    med = {}
    for arm, rows in res.items():
        x = np.array([rows[k][0] for k in base if k in rows])
        d = np.array([rows[k][0] - base[k][0] for k in base if k in rows])
        q = np.percentile(x, [25, 50, 75])
        med[arm] = q[1]
        tail = "| |" if arm == "default" else f"{(d > 0).sum()} of {len(d)} | {np.median(d):+.3f} |"
        print(f"| {arm} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {(x > 0).sum()} | {tail} "
              f"{np.median([rows[k][1] for k in rows]):.2f} |")
    best = max((a for a in med if a != "default"), key=med.get)
    ok = med[best] >= med["default"] + PROMOTE
    print(f"\nPromotion: the best arm is {best} ({med[best]:+.3f} against the default's {med['default']:+.3f}) -> "
          f"{'promoted' if ok else 'nothing is promoted'}")


def confirm_jobs(arm):
    return [(f["key"], f"lead3_seed{s}", {**e88.ENV, **ARMS[arm], "SMC_SEED": str(s)}, 32, "assim", VARIANT)
            for f in e88.fires(VARIANT) for s in e88.SEEDS]


def confirm_table(arm):
    test = keys(e73.TEST_YEARS)
    rows = []
    for k in test:
        a = [raw(c.EXP / "exp88_model_hundred" / f"{k}_lead3_seed{s}.json") for s in e88.SEEDS]
        b = [raw(c.EXP / f"exp90_confirm_{arm}" / f"{k}_lead3_seed{s}.json") for s in e88.SEEDS]
        if all(a) and all(b):
            rows.append((statistics.mean(x[0] for x in a), statistics.mean(x[0] for x in b)))
    rows = np.array(rows)
    d = rows[:, 1] - rows[:, 0]
    print(f"\n{len(rows)} test fires (2020-2021), seeds 0-4, one observation ahead: median skill of the map as issued "
          f"{np.median(rows[:, 0]):+.3f} (default) against {np.median(rows[:, 1]):+.3f} ({arm}); above the default "
          f"on {(d > 0).sum()}; median change {np.median(d):+.3f}; fires above zero {(rows[:, 0] > 0).sum()} and "
          f"{(rows[:, 1] > 0).sum()}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    p.add_argument("--confirm", metavar="ARM", choices=list(ARMS), help="run (or tabulate) the promoted arm")
    args = p.parse_args()
    if args.confirm:
        if not args.table:
            c.run_all(confirm_jobs(args.confirm), f"exp90_confirm_{args.confirm}.json", workers=args.workers)
        confirm_table(args.confirm)
    elif args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            c.run_all(jobs(), OUT, workers=args.workers)
        tables(summarise())
