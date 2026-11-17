#!/usr/bin/env python
"""E55 (Round 8, DS-012): Rothermel spread rates per fuel model on the
area-matched ladder. TEST_PLAN v2.6.

Deterministic, no ensemble: `wildfire_smc ... nulls` on all six fires of
the `prefire_lf2016` variant, whose `layers.json` (fuel model code and
canopy per cell) switches on the ladder's five spread-rate rungs
(`ros_fuel`, `ros_slope`, `ros_wind`, `ros`, `ros_onefuel`; see
`ladder.rs`). Run twice: fuel moisture scenario D2L2 (the pre-registered
baseline) and D1L1 (the sensitivity run).

Each rung is compared with E54's `barrier` rung in the same form, from
the same report. Tie bar: the fire's E33 sd or 0.010, whichever is
larger.

`--table` prints the tables from the results on disk and launches nothing.

Usage: python exp_r8_e55.py [--table]
Writes: results/experiments/exp55_ros_ladder.json (raw reports under exp55_ros_ladder/<moisture>/)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp55_ros_ladder.json"
VARIANT = "prefire_lf2016"
MOISTURES = ["d2l2", "d1l1"]
ROS = ["ros_fuel", "ros_slope", "ros_wind", "ros", "ros_onefuel"]
SHOWN = ["barrier", "slope", "fuel", "wind", "all"] + ROS
SUFFIX = {"ignition": "", "lagged": "_lagged", "continuous": "_continuous"}
TIE = dict(r7._E33_FALLBACK)
NOT_PREFIRE = {"Chimney_2016"}


def tie_bar(fire):
    return max(TIE[fire][1], 0.010)


def run():
    r7.check_binary_git()
    rows = []
    for moisture in MOISTURES:
        for fire in c.FIRES:
            rep = r6.run_nulls(c.EXP / "exp55_ros_ladder" / moisture, fire, env={"SMC_LADDER_MOISTURE": moisture},
                               argv_prefix=c.NICE_PREFIX, scenario_root=c.scenario_root(VARIANT))
            assert rep["ladder"]["ros_moisture"] == moisture, f"{fire}: spread-rate rungs did not run"
            growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
            nulls_growth = {a["arm"]: a for a in rep["growth"]["arms"]}
            base = {"fire": fire, "moisture": moisture, "binary_git": rep["binary_git"],
                    "one_code": rep["ladder"]["ros_one_code"]}
            rows.append({**base, "rung": "circle", "form": "ignition", "mean_iou": rep["mean_radial_iou"],
                         "growth_iou": nulls_growth["circle"]["pooled_iou"],
                         "growth_f1_tol": nulls_growth["circle"]["pooled_f1_tol"]})
            rows.append({**base, "rung": "circle", "form": "lagged", "mean_iou": None,
                         "growth_iou": nulls_growth["lagged_circle"]["pooled_iou"],
                         "growth_f1_tol": nulls_growth["lagged_circle"]["pooled_f1_tol"]})
            for arm in rep["ladder"]["arms"]:
                g = growth[arm["rung"] + SUFFIX[arm["form"]]]
                rows.append({**base, "rung": arm["rung"], "form": arm["form"], "mean_iou": arm["mean_iou"],
                             "growth_iou": g["pooled_iou"], "growth_f1_tol": g["pooled_f1_tol"]})
    (c.EXP / OUT).write_text(json.dumps(rows, indent=1))
    return rows


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def verdict(delta, bar):
    return "tie" if abs(delta) < bar else ("above" if delta > 0 else "below")


def tables(rows):
    cell = {(r["fire"], r["moisture"], r["rung"], r["form"]): r for r in rows}
    for moisture in MOISTURES:
        if (c.FIRES[0], moisture, "ros", "ignition") not in cell:
            continue
        for form, field, title in (
                ("continuous", "mean_iou", "mean cumulative IoU, from the ignition, one clock (restart form in brackets)"),
                ("lagged", "growth_iou", "pooled growth IoU, lagged"),
                ("lagged", "growth_f1_tol", "pooled tolerant F1 on growth, lagged")):
            print(f"\nMoisture {moisture}: {title}\n")
            print("| Fire | " + " | ".join(SHOWN) + " | tie bar | commonest fuel model |")
            print("|---|" + "---|" * (len(SHOWN) + 2))
            for fire in c.FIRES:
                vals = []
                for rung in SHOWN:
                    v = f"{cell[(fire, moisture, rung, form)][field]:.3f}"
                    if form == "continuous":
                        v += f" ({cell[(fire, moisture, rung, 'ignition')][field]:.3f})"
                    vals.append(v)
                print(f"| {name(fire)} | " + " | ".join(vals) + f" | {tie_bar(fire):.3f} | "
                      f"{cell[(fire, moisture, 'ros', 'ignition')]['one_code']} |")
        for form, field, title in (("continuous", "mean_iou", "from the ignition (one clock; restart form in brackets if it differs)"),
                                   ("lagged", "growth_iou", "lagged, growth IoU")):
            print(f"\nMoisture {moisture}: verdict against `barrier`, {title}\n")
            print("| Fire | " + " | ".join(ROS) + " |")
            print("|---|" + "---|" * len(ROS))
            for fire in c.FIRES:
                out = []
                for rung in ROS:
                    d = cell[(fire, moisture, rung, form)][field] - cell[(fire, moisture, "barrier", form)][field]
                    v = f"{d:+.3f} {verdict(d, tie_bar(fire))}"
                    if form == "continuous":
                        d0 = (cell[(fire, moisture, rung, "ignition")][field]
                              - cell[(fire, moisture, "barrier", "ignition")][field])
                        if verdict(d0, tie_bar(fire)) != verdict(d, tie_bar(fire)):
                            v += f" ({d0:+.3f} {verdict(d0, tie_bar(fire))})"
                    out.append(v)
                print(f"| {name(fire)} | " + " | ".join(out) + " |")
    both = [(f, r, form) for f in c.FIRES for r in ROS for form in ("continuous", "lagged")
            if (f, "d1l1", r, form) in cell and (f, "d2l2", r, form) in cell]
    if both:
        field = {"continuous": "mean_iou", "lagged": "growth_iou"}
        same = sum(
            verdict(cell[(f, "d1l1", r, form)][field[form]] - cell[(f, "d1l1", "barrier", form)][field[form]], tie_bar(f))
            == verdict(cell[(f, "d2l2", r, form)][field[form]] - cell[(f, "d2l2", "barrier", form)][field[form]], tie_bar(f))
            for f, r, form in both)
        print(f"\nverdicts unchanged between d2l2 and d1l1: {same} of {len(both)}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="print tables from the results on disk; launch nothing")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    elif args.dry_run:
        print(f"[dry-run] nulls mode on {len(c.FIRES)} fires x {MOISTURES}, variant {VARIANT}")
    else:
        tables(run())
