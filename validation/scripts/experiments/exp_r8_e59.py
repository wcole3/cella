#!/usr/bin/env python
"""E59 (Round 8, DS-030): a true rebuild from yesterday's perimeter, with
the whole rim or only the rim that moved. TEST_PLAN v2.10.

E58 found that `SMC_STATE_CORRECTION=all` never rebuilt a member's grid:
the observation was painted onto a clone of a parent's stepped grid, so
`SMC_SEED_RIM=recent` changed nothing and its two arms came out
identical. `SMC_STATE_CORRECTION=fresh` puts the grid back to the
scenario's starting grid first.

One batch, 66 runs at 2 workers, the recommended configuration on the
`prefire_lf2016` variant:

- `fresh_whole`: `SMC_STATE_CORRECTION=fresh`; the whole rim of the
  observed burn is set burning. The model's counterpart of the plain
  lagged ring. Six fires x seeds 0-4.
- `fresh_recent`: the same with `SMC_SEED_RIM=recent`; only the part of
  the rim that burned since the last different observation is set
  burning. The model's counterpart of the lagged active ring. Six fires
  x seeds 0-4.
- `sc_all`, seed 0 only, six runs: a check that E58's `sc_all` rows are
  reproduced exactly on this binary. E58's 30 `sc_all` rows are the
  third arm in the tables.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the rows on disk.

Usage: python exp_r8_e59.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp59_fresh_rebuild.json (+ _summary.json)
"""
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp59_fresh_rebuild.json"
E58 = "exp58_recent_rim.json"
VARIANT = "prefire_lf2016"
ARMS = [("fresh_whole", {"SMC_STATE_CORRECTION": "fresh"}),
        ("fresh_recent", {"SMC_STATE_CORRECTION": "fresh", "SMC_SEED_RIM": "recent"})]
SHOWN = ["sc_all", "fresh_whole", "fresh_recent"]
METRICS = [("pooled_f1_tol", "tolerant F1 on new fire", "growth_f1_tol"), ("pooled_iou", "growth IoU", "growth_iou"),
           ("pooled_recall_step", "recall within a step", None), ("mean_abs_log_area_ratio", "|ln area ratio|", None)]
NOT_PREFIRE = {"Chimney_2016"}


def jobs():
    out = [(fire, f"{arm}_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", VARIANT)
           for fire in c.FIRES for arm, env in ARMS for seed in range(5)]
    out += [(fire, "sc_all_seed0", {"SMC_STATE_CORRECTION": "all", "SMC_SEED": "0"}, 32, "assim", VARIANT)
            for fire in c.FIRES]
    return out


def check_reproduction(rows):
    """This binary's `sc_all` seed 0 against E58's, to the last digit."""
    old = {r["fire"]: r for r in json.loads((c.EXP / E58).read_text()) if r["config"] == "sc_all_seed0"}
    for r in rows:
        if r["config"] == "sc_all_seed0":
            for key in ("mean_consensus_iou", "mean_area_matched_iou", "final_consensus_iou"):
                assert r[key] == old[r["fire"]][key], f"{r['fire']} {key}: {r[key]} is not E58's {old[r['fire']][key]}"
    print("E58's sc_all seed 0 is reproduced exactly on all six fires")


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def stats(vals):
    vals = [v for v in vals if v is not None]
    return (statistics.mean(vals), statistics.stdev(vals) if len(vals) > 1 else 0.0) if vals else (None, None)


def summarise(rows):
    rows = [r for r in rows if not r["config"].startswith("sc_all_")]
    rows += [r for r in json.loads((c.EXP / E58).read_text()) if r["config"].startswith("sc_all_")]
    out = {}
    for fire in c.FIRES:
        out[fire] = {}
        for arm in SHOWN:
            mine = [r for r in rows if r["fire"] == fire and r["config"].startswith(arm + "_seed")]
            assert len(mine) == 5, f"{fire} {arm}: {len(mine)} rows"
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
        print("| Fire | Lagged barrier ring | Lagged active ring | `sc_all` (E58) | `fresh_whole` | `fresh_recent` "
              "| `fresh_whole` − `sc_all` | `fresh_recent` − `fresh_whole` | `fresh_recent` as share of the active ring |")
        print("|---|---|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            s = summary[fire]
            a, w, r = (s[arm]["consensus"][key] for arm in SHOWN)
            ring = [f"{rings[(fire, x)][ring_key]:.3f}" if ring_key and (fire, x) in rings else "n/a"
                    for x in ("barrier", "active")]
            share = f"{100 * r[0] / rings[(fire, 'active')][ring_key]:.0f} %" if ring[1] != "n/a" else "n/a"
            print(f"| {name(fire)} | {ring[0]} | {ring[1]} | {fmt(a)} | {fmt(w)} | {fmt(r)} | {verdict(a, w)} "
                  f"| {verdict(w, r)} | {share} |")
    print("\nCumulative consensus IoU (mean ± sd over five seeds)\n")
    print("| Fire | Lagged persistence | Lagged Circle | `sc_all` (E58) | `fresh_whole` | `fresh_recent` "
          "| `fresh_whole` − `sc_all` | `fresh_recent` − `fresh_whole` |")
    print("|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        a, w, r = (s[arm]["cumulative"] for arm in SHOWN)
        print(f"| {name(fire)} | {s['sc_all']['lagged_persistence']:.3f} | {s['sc_all']['lagged_circle_cumulative']:.3f} "
              f"| {fmt(a)} | {fmt(w)} | {fmt(r)} | {verdict(a, w)} | {verdict(w, r)} |")
    print("\n" + c.published_block([
        ("Ours, observation painted on the member's own grid (`sc_all`; one day ahead)",
         {f: summary[f]["sc_all"]["cumulative"][0] for f in c.FIRES}),
        ("Ours, rebuilt from yesterday's perimeter, whole rim lit (one day ahead)",
         {f: summary[f]["fresh_whole"]["cumulative"][0] for f in c.FIRES}),
        ("Ours, rebuilt, only the rim that moved lit (one day ahead)",
         {f: summary[f]["fresh_recent"]["cumulative"][0] for f in c.FIRES}),
        ("Lagged persistence (no model, predicts no growth)",
         {f: summary[f]["sc_all"]["lagged_persistence"] for f in c.FIRES}),
    ]))


OUT_SHAPE = "exp59_shape.json"


def shape_jobs():
    return [(fire, f"fresh_recent_seed{seed}", {**ARMS[1][1], "SMC_SEED": str(seed)}, 32, "assim", VARIANT)
            for fire in c.FIRES for seed in range(5)]


def shape_table(rows):
    """The model handed the observed area, beside the active ring (TEST_PLAN v2.11)."""
    rings = {(r["fire"], r["rung"]): r for r in json.loads((c.EXP / "exp57_active_ladder.json").read_text())
             if r["form"] == "lagged"}
    for key, ring_key, title in (("pooled_f1_tol", "growth_f1_tol", "tolerant F1 on new fire"),
                                 ("pooled_iou", "growth_iou", "growth IoU")):
        print(f"\n{title}: the model handed the observed area (mean ± sd over five seeds)\n")
        print("| Fire | Lagged barrier ring | Lagged active ring | `fresh_recent`, its own area | `fresh_recent`, handed "
              "the area | handed the area − active ring |")
        print("|---|---|---|---|---|---|")
        for fire in c.FIRES:
            mine = [r for r in rows if r["fire"] == fire]
            free = stats([r["growth"]["consensus"][key] for r in mine])
            matched = stats([r["growth"]["consensus_area_matched"][key] for r in mine])
            ring = rings[(fire, "active")][ring_key]
            print(f"| {name(fire)} | {rings[(fire, 'barrier')][ring_key]:.3f} | {ring:.3f} | {fmt(free)} | {fmt(matched)} "
                  f"| {matched[0] - ring:+.3f} |")


def run_shape(workers):
    rows, _ = c.run_all(shape_jobs(), OUT_SHAPE, workers=workers)
    old = {(r["fire"], r["config"]): r for r in json.loads((c.EXP / OUT).read_text())}
    for r in rows:
        o = old[(r["fire"], r["config"])]
        assert r["mean_consensus_iou"] == o["mean_consensus_iou"] and r["growth"]["consensus"] == o["growth"]["consensus"], \
            f"{r['fire']} {r['config']}: not E59's run"
    print("E59's fresh_recent runs are reproduced exactly; only the area-matched growth scores are new")
    return rows


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the rows on disk; launch nothing")
    p.add_argument("--stage", choices=["main", "shape"], default="main",
                   help="shape: rerun fresh_recent with the area-matched growth arm scored as re-seeded (v2.11)")
    args = p.parse_args()
    if args.stage == "shape":
        if args.dry_run:
            c.dry_run(shape_jobs(), OUT_SHAPE)
        else:
            shape_table(json.loads((c.EXP / OUT_SHAPE).read_text()) if args.table else run_shape(args.workers))
    elif args.dry_run:
        c.dry_run(jobs(), OUT)
    elif args.table:
        print_tables(summarise(json.loads((c.EXP / OUT).read_text())))
    else:
        rows, summary = c.run_all(jobs(), OUT, workers=args.workers)
        check_reproduction(rows)
        summary["growth"] = summarise(rows)
        (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
        print_tables(summary["growth"])
