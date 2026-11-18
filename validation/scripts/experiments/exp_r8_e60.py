#!/usr/bin/env python
"""E60 (Round 8, DS-031): slope, wind and spread rates asked again, from
the recent rim. TEST_PLAN v2.12.

E54-E56 tested each "where" input by letting the whole of yesterday's
perimeter spread at its rate, and none beat the plain ring. E57 and E59
showed that the whole perimeter is the wrong starting line. Here the
same rates start from the recent rim only (the cells of yesterday's
observed fire that burned the day before and touch unburned ground),
which is how the model is now re-lit.

Deterministic, no ensemble: `wildfire_smc ... nulls` on all six fires
of the `prefire_lf2016` variant (with `layers.json` and `weather.json`).
Rungs, lagged form only: `rim` (rate 1; the base), `rim_slope`,
`rim_wind`, `rim_ros_fuel`, `rim_ros_slope`, `rim_ros`, `rim_hwind`,
`rim_ros_hm` (see `ladder.rs`). Each is compared with `rim`. Gate:
pooled tolerant F1 on new fire more than 0.05 above `rim` on at least
three of the five pre-fire fires and below it by more than 0.05 on
none; growth IoU beside it, bar 0.02.

Every rung E55, E56 and E57 ran is checked to reproduce exactly.

`--table` prints the tables from the results on disk and launches nothing.

Usage: python exp_r8_e60.py [--table]
Writes: results/experiments/exp60_rim_ladder.json (raw reports under exp60_rim_ladder/)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp60_rim_ladder.json"
VARIANT = "prefire_lf2016"
RATES = ["rim_slope", "rim_wind", "rim_ros_fuel", "rim_ros_slope", "rim_ros", "rim_hwind", "rim_ros_hm"]
SUFFIX = {"ignition": "", "lagged": "_lagged", "continuous": "_continuous"}
NOT_PREFIRE = {"Chimney_2016"}
F1_BAR, IOU_BAR = 0.05, 0.02
EARLIER = [("exp55_ros_ladder.json", lambda r: r.get("moisture") == "d2l2"),
           ("exp56_hourly_ladder.json", lambda r: True), ("exp57_active_ladder.json", lambda r: True)]


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def run():
    r7.check_binary_git()
    old = {}
    for path, keep in EARLIER:
        for r in json.loads((c.EXP / path).read_text()):
            if keep(r):
                old[(r["fire"], r["rung"], r["form"])] = r
    rows, checked = [], 0
    for fire in c.FIRES:
        rep = r6.run_nulls(c.EXP / "exp60_rim_ladder", fire, env={"SMC_LADDER_MOISTURE": "d2l2"},
                           argv_prefix=c.NICE_PREFIX, scenario_root=c.scenario_root(VARIANT))
        growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
        seen = set()
        for arm in rep["ladder"]["arms"]:
            g = growth[arm["rung"] + SUFFIX[arm["form"]]]
            row = {"fire": fire, "binary_git": rep["binary_git"], "rung": arm["rung"], "form": arm["form"],
                   "mean_iou": arm["mean_iou"], "growth_iou": g["pooled_iou"], "growth_f1_tol": g["pooled_f1_tol"]}
            before = old.get((fire, arm["rung"], arm["form"]))
            if before is not None:
                for k in ("mean_iou", "growth_iou", "growth_f1_tol"):
                    assert row[k] == before[k], f"{fire} {arm['rung']} {arm['form']} {k}: {row[k]} is not {before[k]}"
                checked += 1
            seen.add(arm["rung"])
            rows.append(row)
        assert {"rim", *RATES} <= seen, f"{fire}: rim rungs missing: {sorted({'rim', *RATES} - seen)}"
    (c.EXP / OUT).write_text(json.dumps(rows, indent=1))
    print(f"every earlier rung is reproduced exactly ({checked} rung-form-fire cells)")
    return rows


def tables(rows):
    cell = {(r["fire"], r["rung"]): r for r in rows if r["form"] == "lagged"}
    for field, title, bar in (("growth_f1_tol", "pooled tolerant F1 on new fire, lagged (the gate)", F1_BAR),
                              ("growth_iou", "pooled growth IoU, lagged", IOU_BAR)):
        print(f"\n{title}\n")
        print("| Fire | barrier | active | rim | " + " | ".join(RATES) + " |")
        print("|---|---|---|---|" + "---|" * len(RATES))
        wins = {r: 0 for r in RATES}
        losses = {r: 0 for r in RATES}
        for fire in c.FIRES:
            base = cell[(fire, "rim")][field]
            out = []
            for rung in RATES:
                d = cell[(fire, rung)][field] - base
                word = "tie" if abs(d) <= bar else ("above" if d > 0 else "below")
                out.append(f"{d:+.3f} {word}")
                if fire not in NOT_PREFIRE:
                    wins[rung] += word == "above"
                    losses[rung] += word == "below"
            print(f"| {name(fire)} | {cell[(fire, 'barrier')][field]:.3f} | {cell[(fire, 'active')][field]:.3f} "
                  f"| {base:.3f} | " + " | ".join(out) + " |")
        print("| pre-fire fires above / below `rim` | | | | " + " | ".join(f"{wins[r]} / {losses[r]}" for r in RATES) + " |")
    print("\nthe same rate from the whole perimeter (E54-E56) and from the recent rim: tolerant F1, each minus its own base\n")
    pairs = [("slope", "rim_slope"), ("wind", "rim_wind"), ("ros_fuel", "rim_ros_fuel"), ("ros_slope", "rim_ros_slope"),
             ("ros", "rim_ros"), ("hwind", "rim_hwind"), ("ros_hm", "rim_ros_hm")]
    print("| Fire | " + " | ".join(f"{a} − barrier / {b} − rim" for a, b in pairs) + " |")
    print("|---|" + "---|" * len(pairs))
    for fire in c.FIRES:
        out = [f"{cell[(fire, a)]['growth_f1_tol'] - cell[(fire, 'barrier')]['growth_f1_tol']:+.3f} / "
               f"{cell[(fire, b)]['growth_f1_tol'] - cell[(fire, 'rim')]['growth_f1_tol']:+.3f}" for a, b in pairs]
        print(f"| {name(fire)} | " + " | ".join(out) + " |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="print tables from the results on disk; launch nothing")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    elif args.dry_run:
        print(f"[dry-run] nulls mode on {len(c.FIRES)} fires, variant {VARIANT}")
    else:
        tables(run())
