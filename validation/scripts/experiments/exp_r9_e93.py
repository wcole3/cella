#!/usr/bin/env python
"""E93 (Round 9, DS-049): members that disagree about direction. TEST_PLAN v3.32.

E91 and E92: no way of weighting the members makes the model's raw map
honest. Held to the right amount of new fire it is still below "no
growth". The members differ in how fast they burn and never in which side:
every one lights the same edge and spreads all round it, so their mean is
a confident ring where the fire takes part of the ring.

The model already has a way for members to differ in direction: a
per-member rotation of the wind (`SMC_WIND_ROT_GENE`, half-width in
degrees), which the filter can learn from, and a wind-strength gene. With
the rotation free over the whole circle and the wind allowed to be strong
enough to shape the fire, members push in different directions.

Scan on the 47 pre-fire FEDS fires of 2017-2019 (`feds125_t12`, gridMET
wind 2.4 to 4.3 m/s), seed 0, default forecast mode named, 32 members,
`SMC_LEAD=3`, default weights:

  rot              SMC_WIND_ROT_GENE=180
  rot_floor        the same with the prior floor on p0 at 0.02
  rot_floor_w5     the same with the wind-strength gene allowed up to 5 (default 1.5): at 3 m/s and strength 5
                   the model's wind law gives about 2 downwind and 0.04 upwind

beside E88's default and E90's floor arm (seed 0). The arm with the highest median raw-map skill is confirmed on
all 96 scenarios with seeds 0-4 (`--confirm ARM`).

Usage: python exp_r9_e93.py [--dry-run] [--table] [--workers N] | --confirm ARM [--table]
Writes: results/experiments/exp93_scan/ , exp93_scan.json , exp90_confirm_<arm>/
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e90 as e90  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp93_scan.json"
WIND5 = Path(__file__).resolve().parent / "priors" / "p0_floor_002_wind5.json"
ARMS = {"rot": {"SMC_WIND_ROT_GENE": "180"},
        "rot_floor": {"SMC_WIND_ROT_GENE": "180", "SMC_PRIOR": str(e90.PRIOR)},
        "rot_floor_w5": {"SMC_WIND_ROT_GENE": "180", "SMC_PRIOR": str(WIND5)}}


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
                        arm, c.EXP / "exp93_scan" / f"{k}_{arm}_seed0.json")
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
    print(f"\nThe best rotation arm on the training fires is {best} ({med[best]:+.3f}); the floor arm has "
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
