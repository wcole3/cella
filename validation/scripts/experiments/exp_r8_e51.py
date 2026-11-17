#!/usr/bin/env python
"""E51 (Round 8, DS-028): the uniform-fuel control. TEST_PLAN v2.0.

E50 found the dataset's fuel map is LANDFIRE 2022, mapped after all six
fires, with the burn scars visible in it. Before replacing it, measure
what it is worth to the recommended configuration: run that
configuration on the committed scenarios and on the `uniform_fuel`
variant (`make_fuel_variants.py`: every fuel class given the fire's mean
factor, so only the map's spatial pattern is removed).

One batch, 60 runs at 2 workers: six fires x seeds 0-4 x two arms.

- `lf2022`: the committed scenarios. Also the process-rule-1 re-run of
  the E33 baseline on the dataset as re-fetched on 2026-11-17.
- `uniform`: the `uniform_fuel` variant.

The `uniform` arm is judged against this batch's own `lf2022` arm (same
binary, same data), with that arm's five-seed sd as the tie bar. The
`lf2022` arm is first checked against the documented E33 means: if any
fire is more than 2 E33-sd away, the batch stops being read until that
is explained.

Prediction and consequences: TEST_PLAN v2.0, quoted in the experiment
file. `--dry-run` prints the jobs and launches nothing.

Usage: python exp_r8_e51.py [--dry-run] [--workers N]
Writes: results/experiments/exp51_uniform_fuel.json (+ _summary.json)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp51_uniform_fuel.json"
ARMS = [("lf2022", None), ("uniform", "uniform_fuel")]


def jobs():
    return [
        (fire, f"{arm}_seed{seed}", {"SMC_SEED": str(seed)}, 32, "assim", variant)
        for fire in c.FIRES
        for arm, variant in ARMS
        for seed in range(5)
    ]


def summarise(rows):
    by_arm = {arm: c.fire_stats([r for r in rows if r["config"].startswith(arm + "_")]) for arm, _ in ARMS}
    e33 = dict(r7._E33_FALLBACK)
    own = {fire: (mean, sd) for fire, (mean, sd, _n) in by_arm["lf2022"].items()}
    circle = {}
    for r in rows:
        circle.setdefault(r["fire"], r["mean_radial_iou"])
    print("\nReproduction check: this batch's lf2022 arm against the documented E33 baseline\n")
    print(c.summary_table({"lf2022": by_arm["lf2022"]}, e33))
    print("\nE51: uniform fuel against this batch's lf2022 arm\n")
    print(c.summary_table({"uniform": by_arm["uniform"]}, own, show_se=True))
    print("\nCircle (mean IoU, from the same reports): "
          + ", ".join(f"{fire.split('_')[0]} {v:.3f}" for fire, v in circle.items()))
    return {
        "arms": {arm: {fire: {"mean": m, "sd": s, "n": n} for fire, (m, s, n) in stats.items()}
                 for arm, stats in by_arm.items()},
        "circle_mean_iou": circle,
    }


if __name__ == "__main__":
    args = c.arg_parser(__doc__).parse_args()
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        missing = [f for f in c.FIRES if not (c.VARIANTS / "uniform_fuel" / f / "config.json").exists()]
        if missing:
            sys.exit(f"uniform_fuel variant missing for {missing}: run make_fuel_variants.py uniform_fuel")
        rows, summary = c.run_all(jobs(), OUT, workers=args.workers)
        summary.update(summarise(rows))
        (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
