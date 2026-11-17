#!/usr/bin/env python
"""E53 (Round 8, DS-009): growth scores for the recommended configuration.
TEST_PLAN v2.2.

One batch, 60 runs at 2 workers: six fires x seeds 0-4 x two arms, on the
committed scenarios.

- `base`: the recommended configuration (E33 itself, with the `growth`
  block the binary now writes).
- `sc_all`: the same with `SMC_STATE_CORRECTION=all`: every resampled
  member rebuilt from the observed perimeter. The model arm that sees
  what the lagged Circle sees.

The table sets the ensemble consensus beside the two nulls every report
carries: the Circle (grown from the ignition) and the lagged Circle
(grown from yesterday's observed mask), both handed the true area.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
table from the rows on disk.

Usage: python exp_r8_e53.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp53_growth_scores.json (+ _summary.json)
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp53_growth_scores.json"
ARMS = [("base", {}), ("sc_all", {"SMC_STATE_CORRECTION": "all"})]
METRICS = [("pooled_iou", "growth IoU"), ("pooled_f1_tol", "tolerant F1"),
           ("pooled_recall_step", "recall within a step"), ("mean_abs_log_area_ratio", "|ln area ratio|")]


def jobs():
    return [
        (fire, f"{arm}_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", None)
        for fire in c.FIRES
        for arm, env in ARMS
        for seed in range(5)
    ]


def mean_sd(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None, None
    return statistics.mean(vals), (statistics.stdev(vals) if len(vals) > 1 else 0.0)


def summarise(rows):
    """{fire: {arm: {forecaster: {metric: [mean, sd]}}}} plus cumulative IoU."""
    out = {}
    for fire in c.FIRES:
        out[fire] = {}
        for arm, _ in ARMS:
            mine = [r for r in rows if r["fire"] == fire and r["config"].startswith(arm + "_")]
            block = {"cumulative_consensus_iou": list(mean_sd([r["mean_consensus_iou"] for r in mine]))}
            for forecaster in ("consensus", "circle", "lagged_circle"):
                block[forecaster] = {
                    key: list(mean_sd([r["growth"].get(forecaster, {}).get(key) for r in mine]))
                    for key, _ in METRICS
                }
            out[fire][arm] = block
    return out


def fmt(pair, sd=True):
    mean, dev = pair
    if mean is None:
        return "n/a"
    return f"{mean:.3f} ± {dev:.3f}" if sd else f"{mean:.3f}"


def print_tables(summary):
    for key, title in METRICS:
        print(f"\n{title} (pooled over windows; consensus: mean ± sd over five seeds)\n")
        print("| Fire | Circle | Lagged Circle | Consensus, base | Consensus, sc_all |")
        print("|---|---|---|---|---|")
        for fire in c.FIRES:
            s = summary[fire]
            name = fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "")
            print(f"| {name} | {fmt(s['base']['circle'][key], sd=False)} | "
                  f"{fmt(s['base']['lagged_circle'][key], sd=False)} | "
                  f"{fmt(s['base']['consensus'][key])} | {fmt(s['sc_all']['consensus'][key])} |")
    print("\nCumulative consensus IoU (mean ± sd over five seeds)\n")
    print("| Fire | base | sc_all |")
    print("|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        name = fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "")
        print(f"| {name} | {fmt(s['base']['cumulative_consensus_iou'])} | {fmt(s['sc_all']['cumulative_consensus_iou'])} |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the table from the rows on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    elif args.table:
        print_tables(summarise(json.loads((c.EXP / OUT).read_text())))
    else:
        rows, summary = c.run_all(jobs(), OUT, workers=args.workers)
        summary["growth"] = summarise(rows)
        (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
        print_tables(summary["growth"])
