#!/usr/bin/env python
"""E58 (Round 8, DS-030): put yesterday's growth into the model.
TEST_PLAN v2.9.

One batch, 60 runs at 2 workers: six fires x seeds 0-4 x two arms, the
recommended configuration on the `prefire_lf2016` variant, every
resampled member rebuilt from the observed perimeter at each
observation (`SMC_STATE_CORRECTION=all`).

- `sc_all`: the whole rim of the observed burn is set burning (E40's
  rule; E53's arm, here on the pre-fire fuel map).
- `sc_recent`: only the part of the rim that burned since the last
  different observation is set burning; the rest is burnt out
  (`SMC_SEED_RIM=recent`, `WildfireDriver::seed_recent_rim`).

Both arms forecast each window from yesterday's observed perimeter, so
they are set beside the lagged nulls: the lagged Circle (every report),
and the lagged barrier ring and lagged active ring from E57's reports.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the rows on disk.

Usage: python exp_r8_e58.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp58_recent_rim.json (+ _summary.json)
"""
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp58_recent_rim.json"
VARIANT = "prefire_lf2016"
ARMS = [("sc_all", {"SMC_STATE_CORRECTION": "all"}),
        ("sc_recent", {"SMC_STATE_CORRECTION": "all", "SMC_SEED_RIM": "recent"})]
METRICS = [("pooled_f1_tol", "tolerant F1 on new fire", "growth_f1_tol"), ("pooled_iou", "growth IoU", "growth_iou"),
           ("pooled_recall_step", "recall within a step", None), ("mean_abs_log_area_ratio", "|ln area ratio|", None)]
NOT_PREFIRE = {"Chimney_2016"}


def jobs():
    return [
        (fire, f"{arm}_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", VARIANT)
        for fire in c.FIRES
        for arm, env in ARMS
        for seed in range(5)
    ]


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def stats(vals):
    vals = [v for v in vals if v is not None]
    return (statistics.mean(vals), statistics.stdev(vals) if len(vals) > 1 else 0.0) if vals else (None, None)


def summarise(rows):
    out = {}
    for fire in c.FIRES:
        out[fire] = {}
        for arm, _ in ARMS:
            mine = [r for r in rows if r["fire"] == fire and r["config"].startswith(arm + "_")]
            block = {"cumulative": list(stats([r["mean_consensus_iou"] for r in mine])),
                     "lagged_persistence": mine[0]["mean_lagged_persistence_iou"],
                     "lagged_circle_cumulative": mine[0]["mean_lagged_circle_iou"]}
            for forecaster in ("consensus", "lagged_circle"):
                block[forecaster] = {key: list(stats([r["growth"].get(forecaster, {}).get(key) for r in mine]))
                                     for key, _, _ in METRICS}
            out[fire][arm] = block
    return out


def fmt(pair):
    return "n/a" if pair[0] is None else f"{pair[0]:.3f} ± {pair[1]:.3f}"


def verdict(a, b):
    """`b` against `a`, each (mean, sd): beyond two pooled sd or not."""
    diff = b[0] - a[0]
    pooled = math.sqrt((a[1] ** 2 + b[1] ** 2) / 2)
    word = "tie" if abs(diff) <= 2 * pooled else ("above" if diff > 0 else "below")
    return f"{diff:+.3f} {word}"


def print_tables(summary):
    e57 = c.EXP / "exp57_active_ladder.json"
    rings = {(r["fire"], r["rung"]): r for r in json.loads(e57.read_text()) if r["form"] == "lagged"} \
        if e57.exists() else {}
    for key, title, ring_key in METRICS:
        print(f"\n{title} (pooled over windows; ensemble: mean ± sd over five seeds)\n")
        print("| Fire | Lagged Circle | Lagged barrier ring | Lagged active ring | `sc_all` | `sc_recent` "
              "| `sc_recent` − `sc_all` | `sc_recent` as share of the active ring |")
        print("|---|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            s = summary[fire]
            a, b = s["sc_all"]["consensus"][key], s["sc_recent"]["consensus"][key]
            ring = [f"{rings[(fire, r)][ring_key]:.3f}" if ring_key and (fire, r) in rings else "n/a"
                    for r in ("barrier", "active")]
            share = f"{100 * b[0] / rings[(fire, 'active')][ring_key]:.0f} %" if ring[1] != "n/a" else "n/a"
            print(f"| {name(fire)} | {s['sc_all']['lagged_circle'][key][0]:.3f} | {ring[0]} | {ring[1]} "
                  f"| {fmt(a)} | {fmt(b)} | {verdict(a, b)} | {share} |")
    print("\nCumulative consensus IoU (mean ± sd over five seeds)\n")
    print("| Fire | Lagged persistence | Lagged Circle | `sc_all` | `sc_recent` | `sc_recent` − `sc_all` |")
    print("|---|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        a, b = s["sc_all"]["cumulative"], s["sc_recent"]["cumulative"]
        print(f"| {name(fire)} | {s['sc_all']['lagged_persistence']:.3f} | {s['sc_all']['lagged_circle_cumulative']:.3f} "
              f"| {fmt(a)} | {fmt(b)} | {verdict(a, b)} |")
    print("\n" + c.published_block([
        ("Ours, whole rim re-lit (one day ahead from yesterday's perimeter)",
         {f: summary[f]["sc_all"]["cumulative"][0] for f in c.FIRES}),
        ("Ours, recent rim re-lit (same)", {f: summary[f]["sc_recent"]["cumulative"][0] for f in c.FIRES}),
        ("Lagged persistence (no model, predicts no growth)",
         {f: summary[f]["sc_all"]["lagged_persistence"] for f in c.FIRES}),
    ]))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the rows on disk; launch nothing")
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
