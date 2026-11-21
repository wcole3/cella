#!/usr/bin/env python
"""E128 (Round 9, DS-063): a lower floor again on the spread probability's prior. TEST_PLAN v3.65.

Not a library change: a prior file. E90 lowered the floor of `model.p0` from 0.08 to 0.02 and the model's map as
issued rose on 44 unseen fires of 44. In the standing runs (E94's settings: floor 0.02, members weighed on the
amount) a third of a fire's final members are within a tenth of the floor and half within a quarter of it, on the
training fires and on the fires of 2020-2021 alike (`--floor`). The model's median forecast of a window's growth
is two to three times the truth's, and half of all windows are quiet.

Arms: `f005` (floor 0.005), `f002` (floor 0.002); the ceiling stays 0.6 and every other gene is E90's.

The runner is E123's (`exp_r9_e123.py`): the map as issued, the model table, the scan's promotion rule, the gate.

Usage: python exp_r9_e128.py --scan [--arm A] | --promote ARM | --pack ARM | --score SET | --table SET | --floor SET
Writes: results/experiments/exp128_*.json
"""
import json
import sys
from pathlib import Path

import numpy as np

import exp_r9_e123 as e123

PRIORS = Path(__file__).resolve().parent / "priors"
FLOOR = {"base": 0.02, "f005": 0.005, "f002": 0.002}
e123.CFG = {"stem": "exp128_p0_floor",
            "arms": {"f005": {"SMC_PRIOR": str(PRIORS / "p0_floor_0005.json")},
                     "f002": {"SMC_PRIOR": str(PRIORS / "p0_floor_0002.json")}}}


def floor(which):
    """Per arm with reports on disk: where a fire's final members sit against the floor of their prior."""
    _, train, test, _ = e123.e122.fires()
    keys = {"scan": train, "test": test, "pack": e123.e95.FIRES}[which]
    print("| Runs | Floor | Final members' p0, median | Within a tenth of the floor | Within a quarter | "
          "Fires with over half within a quarter |")
    print("|---|---|---|---|---|---|")
    for arm, lo in FLOOR.items():
        p0, per = [], []
        for k in keys:
            paths = [Path(e123.report(which, arm, k, s)) for s in range(5)]
            if not all(p.exists() for p in paths):
                break
            q = np.array([m["model.p0"]["Float"] for p in paths for m in json.loads(p.read_text())["final_genomes"]])
            p0.append(q), per.append((q <= 1.25 * lo).mean())
        else:
            p0 = np.concatenate(p0)
            print(f"| {'standing' if arm == 'base' else arm} | {lo} | {np.median(p0):.4f} | "
                  f"{(p0 <= 1.1 * lo).mean():.2f} | {(p0 <= 1.25 * lo).mean():.2f} | "
                  f"{int((np.array(per) > 0.5).sum())} of {len(keys)} |")


if __name__ == "__main__":
    if "--floor" in sys.argv:
        floor(sys.argv[sys.argv.index("--floor") + 1])
    else:
        e123.main(__doc__)
