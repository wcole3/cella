#!/usr/bin/env python
"""E54 (Round 8, DS-008): the area-matched physics ladder. TEST_PLAN v2.4.

Two stages.

`--stage ladder` (deterministic, a few minutes): `wildfire_smc ... nulls`
on all six fires, on the committed scenarios (`lf2022`) and on the
`prefire_lf2016` variant (`lf2016`). Each report's `ladder` block holds
six rungs (barrier, slope, fuel, slope_fuel, wind, all) in two forms
(from the ignition, lagged), every one matched to the observed area.
Flattened to one row per fire x map x rung x form, with the Circle and
lagged Circle beside them.

`--stage ensemble` (60 runs at 2 workers): the recommended configuration,
seeds 0-4, six fires, on the committed scenarios (`e33`) and on
`prefire_lf2016` (`prefire`). Reads `mean_area_matched_iou`: the
consensus handed the observed area, as the Circle is.

`--stage ladder_posthoc` (deterministic, not pre-registered): the ladder
again with a binary that also writes each rung's `continuous` form (from
the ignition on one running clock; see `ladder.rs`). Added after the
first ladder run showed the `ignition` form's `barrier` rung drifting
from the barrier-obeying Circle. Written to its own file so the
pre-registered run stays as it was; the stage checks that the two
pre-registered forms come out identical to that run.

`--dry-run` prints the ensemble jobs and launches nothing. `--table`
prints the tables from the results on disk.

Usage: python exp_r8_e54.py [--stage ladder|ensemble|all|ladder_posthoc] [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp54_ladder.json, exp54_area_matched.json (+ _summary.json),
        exp54_ladder_posthoc.json
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

LADDER_OUT = "exp54_ladder.json"
POSTHOC_OUT = "exp54_ladder_posthoc.json"
GROWTH_SUFFIX = {"ignition": "", "lagged": "_lagged", "continuous": "_continuous"}
ENSEMBLE_OUT = "exp54_area_matched.json"
MAPS = [("lf2022", None), ("lf2016", "prefire_lf2016")]
ARMS = [("e33", None), ("prefire", "prefire_lf2016")]
RUNGS = ["barrier", "slope", "fuel", "slope_fuel", "wind", "all"]
TIE = dict(r7._E33_FALLBACK)


def tie_bar(fire):
    return max(TIE[fire][1], 0.010)


def run_ladder(out=LADDER_OUT):
    r7.check_binary_git()
    raw = out.replace(".json", "")
    rows = []
    for label, variant in MAPS:
        for fire in c.FIRES:
            rep = r6.run_nulls(c.EXP / raw / label, fire, argv_prefix=c.NICE_PREFIX,
                               scenario_root=c.scenario_root(variant))
            growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
            nulls_growth = {a["arm"]: a for a in rep["growth"]["arms"]}
            base = {"fire": fire, "map": label, "binary_git": rep["binary_git"]}
            rows.append({**base, "rung": "circle", "form": "ignition", "mean_iou": rep["mean_radial_iou"],
                         "growth_iou": nulls_growth["circle"]["pooled_iou"],
                         "growth_f1_tol": nulls_growth["circle"]["pooled_f1_tol"]})
            rows.append({**base, "rung": "circle", "form": "lagged", "mean_iou": None,
                         "growth_iou": nulls_growth["lagged_circle"]["pooled_iou"],
                         "growth_f1_tol": nulls_growth["lagged_circle"]["pooled_f1_tol"]})
            for arm in rep["ladder"]["arms"]:
                g = growth[arm["rung"] + GROWTH_SUFFIX[arm["form"]]]
                rows.append({**base, "rung": arm["rung"], "form": arm["form"], "mean_iou": arm["mean_iou"],
                             "growth_iou": g["pooled_iou"], "growth_f1_tol": g["pooled_f1_tol"]})
    (c.EXP / out).write_text(json.dumps(rows, indent=1))
    return rows


def posthoc_tables(rows):
    """The `continuous` form beside the pre-registered `ignition` form, and
    a check that the pre-registered forms did not move."""
    key = lambda r: (r["fire"], r["map"], r["rung"], r["form"])  # noqa: E731
    cell = {key(r): r for r in rows}
    asrun = {key(r): r for r in json.loads((c.EXP / LADDER_OUT).read_text())}
    moved = [k for k, r in asrun.items()
             if any(r[f] != cell[k][f] for f in ("mean_iou", "growth_iou", "growth_f1_tol"))]
    print(f"\npre-registered forms identical to the first run: {not moved} ({len(asrun)} cells compared)")
    for label, _ in MAPS:
        for field, title in (("mean_iou", "mean cumulative IoU"), ("growth_iou", "pooled growth IoU")):
            print(f"\nFuel map {label}: {title}, from the ignition: one clock (clock restarted each window)\n")
            print("| Fire | circle | " + " | ".join(RUNGS) + " |")
            print("|---|" + "---|" * (len(RUNGS) + 1))
            for fire in c.FIRES:
                name = fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "")
                vals = [f"{cell[(fire, label, rung, 'continuous')][field]:.3f} "
                        f"({cell[(fire, label, rung, 'ignition')][field]:.3f})" for rung in RUNGS]
                circle = cell[(fire, label, "circle", "ignition")][field]
                print(f"| {name} | {circle:.3f} | " + " | ".join(vals) + " |")


def ladder_tables(rows):
    cell = {(r["fire"], r["map"], r["rung"], r["form"]): r for r in rows}
    cols = ["circle"] + RUNGS
    for label, _ in MAPS:
        for form, key, title in (("ignition", "mean_iou", "mean cumulative IoU, grown from the ignition"),
                                 ("lagged", "growth_iou", "pooled growth IoU, lagged (re-seeded from yesterday's observed mask)"),
                                 ("lagged", "growth_f1_tol", "pooled tolerant F1 on growth, lagged")):
            print(f"\nFuel map {label}: {title}\n")
            print("| Fire | " + " | ".join(cols) + " | tie bar |")
            print("|---|" + "---|" * (len(cols) + 1))
            for fire in c.FIRES:
                name = fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "")
                vals = [cell[(fire, label, rung, form)][key] for rung in cols]
                print(f"| {name} | " + " | ".join("n/a" if v is None else f"{v:.3f}" for v in vals)
                      + f" | {tie_bar(fire):.3f} |")


def ensemble_jobs():
    return [
        (fire, f"{arm}_seed{seed}", {"SMC_SEED": str(seed)}, 32, "assim", variant)
        for fire in c.FIRES
        for arm, variant in ARMS
        for seed in range(5)
    ]


def ensemble_table(rows):
    print("\nThe ensemble handed the observed area (mean IoU over five seeds, ± sd)\n")
    print("| Fire | arm | consensus, free-running | consensus, area-matched | Circle | area-matched − Circle |")
    print("|---|---|---|---|---|---|")
    out = {}
    for fire in c.FIRES:
        name = fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "")
        for arm, _ in ARMS:
            mine = [r for r in rows if r["fire"] == fire and r["config"].startswith(arm + "_")]
            free = [r["mean_consensus_iou"] for r in mine]
            matched = [r["mean_area_matched_iou"] for r in mine]
            circle = mine[0]["mean_radial_iou"]
            fm, ms = statistics.mean(free), statistics.mean(matched)
            print(f"| {name} | {arm} | {fm:.3f} ± {statistics.stdev(free):.3f} | {ms:.3f} ± {statistics.stdev(matched):.3f} "
                  f"| {circle:.3f} | {ms - circle:+.3f} |")
            out[f"{fire}/{arm}"] = {"free": fm, "free_sd": statistics.stdev(free), "area_matched": ms,
                                    "area_matched_sd": statistics.stdev(matched), "circle": circle}
    print("\n" + c.published_block([
        ("Ours, pre-fire fuels (one day ahead, learning as it goes)", {f: out[f"{f}/prefire"]["free"] for f in c.FIRES}),
        ("Ours, same, handed the observed area", {f: out[f"{f}/prefire"]["area_matched"] for f in c.FIRES}),
        ("Circle (no model, handed the observed area)", {f: out[f"{f}/prefire"]["circle"] for f in c.FIRES}),
    ]))
    return out


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--stage", choices=["ladder", "ensemble", "all", "ladder_posthoc"], default="all")
    p.add_argument("--table", action="store_true", help="print tables from the results on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        c.dry_run(ensemble_jobs(), ENSEMBLE_OUT)
    elif args.table:
        if (c.EXP / LADDER_OUT).exists():
            ladder_tables(json.loads((c.EXP / LADDER_OUT).read_text()))
        if (c.EXP / POSTHOC_OUT).exists():
            posthoc_tables(json.loads((c.EXP / POSTHOC_OUT).read_text()))
        if (c.EXP / ENSEMBLE_OUT).exists():
            ensemble_table(json.loads((c.EXP / ENSEMBLE_OUT).read_text()))
    elif args.stage == "ladder_posthoc":
        posthoc_tables(run_ladder(POSTHOC_OUT))
    else:
        if args.stage in ("ladder", "all"):
            ladder_tables(run_ladder())
        if args.stage in ("ensemble", "all"):
            rows, summary = c.run_all(ensemble_jobs(), ENSEMBLE_OUT, workers=args.workers)
            summary["area_matched"] = ensemble_table(rows)
            (c.EXP / ENSEMBLE_OUT.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
