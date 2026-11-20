#!/usr/bin/env python
"""E91 (Round 9, DS-046): weighting members on the day's growth. TEST_PLAN v3.29.

E90: the model's raw probability map over-burns because its prior could
not go slow; a lower floor fixes the map and makes the mask under-burn.
The filter itself never sees over-burn: it weights members by the IoU of
their whole burned map with the observed one, which a little too much
fire barely moves. With `Ensemble::assimilate_with` (a library hook the
operator approved) the example can weight on what burned since the last
observation instead (`SMC_WEIGHT=growth`).

Scan on the 47 pre-fire FEDS fires of 2017-2019 (`feds125_t12`), seed 0,
default forecast mode named, 32 members, `SMC_LEAD=3`:

  growth            SMC_WEIGHT=growth
  growth_floor      SMC_WEIGHT=growth with the prior floor on p0 at 0.02 (E90's promoted prior)
  growth_floor_b30  the same with SMC_BETA=30 (the growth score spans a narrower range than the whole map's IoU)

beside E88's default and E90's floor arm (seed 0). The arm with the highest median raw-map skill is confirmed on
all 96 scenarios with seeds 0-4 (`--confirm ARM`) and compared on the 44 fires of 2020-2021 with E88 (default)
and E90 (floor 0.02): raw-map Brier skill, the table-read gain, and the consensus mask's scores
(`diag_r9_e90_confirm.py ARM` reads any arm's directory).

Usage: python exp_r9_e91.py [--dry-run] [--table] [--workers N] | --confirm ARM [--table]
Writes: results/experiments/exp91_scan/ , exp91_scan.json , exp90_confirm_<arm>/
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e90 as e90  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp91_scan.json"
ARMS = {"growth": {"SMC_WEIGHT": "growth"},
        "growth_floor": {"SMC_WEIGHT": "growth", "SMC_PRIOR": str(e90.PRIOR)},
        "growth_floor_b30": {"SMC_WEIGHT": "growth", "SMC_PRIOR": str(e90.PRIOR), "SMC_BETA": "30"}}


def jobs():
    return [(k, f"{arm}_seed0", {**e88.ENV, **env, "SMC_SEED": "0"}, 32, "assim", e88.VARIANT)
            for arm, env in ARMS.items() for k in e90.keys(e88.TRAIN_YEARS)]


def mask(path):
    rep = json.loads(Path(path).read_text())
    w = [x for a in rep["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == 1 for x in a["windows"]]
    obs, fc = sum(x["obs_growth"] for x in w), sum(x["fc_growth"] for x in w)
    return fc / obs if obs else None


def summarise():
    res = {}
    for arm in ("default", "floor002", *ARMS):
        rows = {}
        for k in e90.keys(e88.TRAIN_YEARS):
            path = {"default": c.EXP / "exp88_model_hundred" / f"{k}_lead3_seed0.json",
                    "floor002": c.EXP / "exp90_scan" / f"{k}_floor002_seed0.json"}.get(
                        arm, c.EXP / "exp91_scan" / f"{k}_{arm}_seed0.json")
            v = e90.raw(path)
            if v:
                rows[k] = [*v, mask(path)]
        res[arm] = rows
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    base = res["default"]
    print(f"\n{len(base)} training fires (2017-2019), seed 0, one observation ahead\n")
    print("| Setting | Median Brier skill of the raw map (quartiles) | Fires above zero | Above the default on "
          "| Above the floor arm on | Median growth the map expects / observed | Median growth of the consensus "
          "mask / observed |")
    print("|---|---|---|---|---|---|---|")
    med = {}
    for arm, rows in res.items():
        ks = [k for k in base if k in rows]
        x = np.array([rows[k][0] for k in ks])
        q = np.percentile(x, [25, 50, 75])
        med[arm] = q[1]
        vs = lambda other: sum(rows[k][0] > res[other][k][0] for k in ks if k in res[other])  # noqa: E731
        print(f"| {arm} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {(x > 0).sum()} | {vs('default')} of {len(ks)} "
              f"| {vs('floor002')} of {len(ks)} | {np.median([rows[k][1] for k in ks]):.2f} "
              f"| {np.median([rows[k][2] for k in ks if rows[k][2] is not None]):.2f} |")
    best = max(ARMS, key=med.get)
    print(f"\nThe best growth-weighted arm on the training fires is {best} ({med[best]:+.3f}); the floor arm has "
          f"{med['floor002']:+.3f}, the default {med['default']:+.3f}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    p.add_argument("--confirm", metavar="ARM", choices=list(ARMS), help="run the chosen arm on all scenarios, 5 seeds")
    args = p.parse_args()
    if args.confirm:
        if not args.table:
            c.run_all([(f["key"], f"lead3_seed{s}", {**e88.ENV, **ARMS[args.confirm], "SMC_SEED": str(s)}, 32, "assim",
                        e88.VARIANT) for f in e88.fires(e88.VARIANT) for s in e88.SEEDS],
                      f"exp90_confirm_{args.confirm}.json", workers=args.workers)
    elif args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            c.run_all(jobs(), OUT, workers=args.workers)
        tables(summarise())
