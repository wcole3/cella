#!/usr/bin/env python
"""E52 (Round 8, DS-028): the recommended configuration on pre-fire fuels.
TEST_PLAN v2.1.

One batch, 30 runs at 2 workers: six fires x seeds 0-4 on the
`prefire_lf2016` scenario variant (`fetch_landfire.py`, then
`make_fuel_variants.py prefire_lf2016`): each cell's fuel class from
LANDFIRE 2016 Remap instead of the pack's LANDFIRE 2022 layer, same six
classes and factors. Pre-fire for five fires; NOT for Chimney 2016, whose
scar LANDFIRE 2016 already contains (reported, never counted).

Judged against E51's two arms, read from `exp51_uniform_fuel_summary.json`
(E51 must have run): `lf2022` (the committed scenarios) with its
five-seed sd as the tie bar, and `uniform` (no fuel pattern at all).

Prediction and consequences: TEST_PLAN v2.1, quoted in the experiment
file. `--dry-run` prints the jobs and launches nothing.

Usage: python exp_r8_e52.py [--dry-run] [--workers N]
Writes: results/experiments/exp52_prefire_fuel.json (+ _summary.json)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp52_prefire_fuel.json"
VARIANT = "prefire_lf2016"
E51_SUMMARY = c.EXP / "exp51_uniform_fuel_summary.json"


def jobs():
    return [
        (fire, f"prefire_seed{seed}", {"SMC_SEED": str(seed)}, 32, "assim", VARIANT)
        for fire in c.FIRES
        for seed in range(5)
    ]


def e51_arm(name):
    arms = json.loads(E51_SUMMARY.read_text())["arms"]
    return {fire: (v["mean"], v["sd"]) for fire, v in arms[name].items()}


def summarise(rows):
    stats = c.fire_stats(rows)
    print("\nE52: pre-fire fuels against E51's lf2022 arm (Chimney is not pre-fire: reported, not counted)\n")
    print(c.summary_table({"prefire": stats}, e51_arm("lf2022"), show_se=True))
    print("\nE52: pre-fire fuels against E51's uniform arm\n")
    print(c.summary_table({"prefire": stats}, e51_arm("uniform"), show_se=True))
    return {"arms": {"prefire": {fire: {"mean": m, "sd": s, "n": n} for fire, (m, s, n) in stats.items()}}}


if __name__ == "__main__":
    args = c.arg_parser(__doc__).parse_args()
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        missing = [f for f in c.FIRES if not (c.VARIANTS / VARIANT / f / "config.json").exists()]
        if missing:
            sys.exit(f"{VARIANT} variant missing for {missing}: run fetch_landfire.py, then make_fuel_variants.py {VARIANT}")
        if not E51_SUMMARY.exists():
            sys.exit("E51 has not run: exp51_uniform_fuel_summary.json is the baseline this experiment is judged against")
        rows, summary = c.run_all(jobs(), OUT, workers=args.workers)
        summary.update(summarise(rows))
        (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
