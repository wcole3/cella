#!/usr/bin/env python
"""Pilot (Round 9, DS-063; not registered): the weather rate with room to run.

`diag_r9_reach.py`: under twelve ticks a day a quarter of a day's new cells lie past what a member can reach, and
they fall on the days E122's index calls fast. This runs the five pre-fire campaign fires under their FEDS keys
(in neither the training nor the test sample) at 12 and at 50 ticks a day, without and with the weather rate
(E122's `gene` arm), five seeds, and reads the model's map as issued. A pilot: five fires, no gate, no table.

Usage: python pilot_r9_reach.py [--dry-run] [--workers N] | --table
Writes: results/experiments/pilot_reach/, pilot_reach.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e123 as e123  # noqa: E402

e88, e94, c, r9 = e123.e122.e88, e123.e94, e123.c, e123.r9
OUT = "pilot_reach.json"
VARIANTS = {"t12": "feds125_t12", "t50": "feds125_t50"}
ARMS = {"base": {}, "rate": {"SMC_RATE_INDEX": "rate_own.json", "SMC_RATE_GAIN_MAX": "3"}}
FILE = "rate_own.json"


def fires():
    return sorted(p.name for p in (c.VARIANTS / VARIANTS["t50"]).iterdir() if p.is_dir())


def jobs():
    js = []
    for tag, variant in VARIANTS.items():
        for k in fires():
            link, src = c.VARIANTS / variant / k / FILE, c.VARIANTS / VARIANTS["t12"] / k / FILE
            if not link.exists():
                link.symlink_to(src)             # the wind windows are the same list at both tick counts
            for arm, extra in ARMS.items():
                env = {**e94.ENV, **extra}
                if variant in e88.PRIORS:
                    env["SMC_PRIOR"] = str(e88.PRIORS[variant])
                js += [(k, f"{tag}_{arm}_seed{s}", {**env, "SMC_SEED": str(s)}, 32, "assim", variant) for s in range(5)]
    return js


def table():
    root = c.EXP / OUT.replace(".json", "")
    print("The model's map as issued, five campaign fires under their FEDS keys, five seeds pooled per fire: median "
          "over fires (fire by fire)\n")
    print("| Ticks a day | Arm | Skill over 'no growth' | Burned cells given exactly zero | Burn share where the map "
          "says over 0.9 |")
    print("|---|---|---|---|---|")
    got = {}
    for tag in VARIANTS:
        for arm in ARMS:
            per = {}
            for k in fires():
                acc = {lead: np.zeros(5) for lead in r9.LEADS}
                for s in range(5):
                    rep = json.loads((root / f"{k}_{tag}_{arm}_seed{s}.json").read_text())
                    for p in rep["lead"]["probability"]:
                        n, b = np.array(p["hist_cells"], float).sum(0), np.array(p["hist_burned"], float).sum(0)
                        acc[p["lead"]] += [p["sse"], p["burned"], b[0], n[-1], b[-1]]
                per[k] = {lead: (1 - a[0] / a[1], a[2] / a[1], a[4] / max(a[3], 1)) for lead, a in acc.items()}
            got[(tag, arm)] = per
            cell = lambda j: ", ".join(f"{np.median([v[lead][j] for v in per.values()]):+.3f}"  # noqa: E731
                                       for lead in r9.LEADS)
            each = "; ".join(f"{k[-5:]} " + "/".join(f"{per[k][lead][0]:+.2f}" for lead in r9.LEADS) for k in per)
            print(f"| {tag[1:]} | {arm} | {cell(0)} ({each}) | {cell(1)} | {cell(2)} |")
    print("\nFires above, of five, at one, two, three days:")
    for a, b, what in ((("t12", "rate"), ("t12", "base"), "the weather rate at 12 ticks"),
                       (("t50", "base"), ("t12", "base"), "50 ticks over 12, no weather rate"),
                       (("t50", "rate"), ("t50", "base"), "the weather rate at 50 ticks"),
                       (("t50", "rate"), ("t12", "rate"), "50 ticks over 12, with the weather rate")):
        d = [[got[a][k][lead][0] - got[b][k][lead][0] for k in fires()] for lead in r9.LEADS]
        print(f"  {what}: skill change median "
              + ", ".join(f"{np.median(x):+.3f} ({sum(v > 0 for v in x)})" for x in d))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true")
    args = p.parse_args()
    if args.table:
        table()
    else:
        c.dry_run(jobs(), OUT) if args.dry_run else c.run_all(jobs(), OUT, workers=args.workers)
