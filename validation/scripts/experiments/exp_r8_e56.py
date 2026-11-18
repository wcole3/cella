#!/usr/bin/env python
"""E56 (Round 8, DS-010): hourly weather on the area-matched ladder.
TEST_PLAN v2.7.

Deterministic, no ensemble: `wildfire_smc ... nulls` on all six fires of
the `prefire_lf2016` variant, which now carries `weather.json` (hourly
HRRR wind, gust and fuel moisture; `fetch_weather.py`) beside
`layers.json`. That switches on the ladder's seven hourly rungs (`hday`,
`hwind`, `ros_hday`, `ros_h`, `ros_hm`, `ros_hm_gust`, `ros_hm_cell`; see
`hourly.rs`). Fuel moisture scenario for the fixed-moisture rungs and
the live fuels: D2L2, as E55.

Each rung is compared with the `barrier` rung in the same form, from
the same report. The gate is the lagged form: pooled tolerant F1 on new
fire (primary, bar 0.05) and pooled growth IoU (secondary, bar 0.02).
From the ignition the tie bar is the fire's E33 sd or 0.010, whichever
is larger.

The rungs E55 ran are in the same report; the run checks they reproduce
E55's numbers exactly before anything else is read.

`--table` prints the tables from the results on disk and launches nothing.

Usage: python exp_r8_e56.py [--table]
Writes: results/experiments/exp56_hourly_ladder.json (raw reports under exp56_hourly_ladder/)
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp56_hourly_ladder.json"
VARIANT = "prefire_lf2016"
MOISTURE = "d2l2"
DAILY = ["barrier", "wind", "ros"]
HOURLY = ["hday", "hwind", "ros_hday", "ros_h", "ros_hm", "ros_hm_gust", "ros_hm_cell"]
SHOWN = DAILY + HOURLY
SUFFIX = {"ignition": "", "lagged": "_lagged", "continuous": "_continuous"}
TIE = dict(r7._E33_FALLBACK)
NOT_PREFIRE = {"Chimney_2016"}
F1_BAR, IOU_BAR = 0.05, 0.02


def tie_bar(fire):
    return max(TIE[fire][1], 0.010)


def run():
    r7.check_binary_git()
    e55 = {(r["fire"], r["rung"], r["form"]): r for r in json.loads((c.EXP / "exp55_ros_ladder.json").read_text())
           if r["moisture"] == MOISTURE}
    rows = []
    for fire in c.FIRES:
        assert (c.scenario_root(VARIANT) / fire / "weather.json").exists(), f"{fire}: run fetch_weather.py first"
        rep = r6.run_nulls(c.EXP / "exp56_hourly_ladder", fire, env={"SMC_LADDER_MOISTURE": MOISTURE},
                           argv_prefix=c.NICE_PREFIX, scenario_root=c.scenario_root(VARIANT))
        assert rep["ladder"]["hourly"], f"{fire}: hourly rungs did not run"
        growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
        base = {"fire": fire, "moisture": MOISTURE, "binary_git": rep["binary_git"]}
        for arm in rep["ladder"]["arms"]:
            g = growth[arm["rung"] + SUFFIX[arm["form"]]]
            row = {**base, "rung": arm["rung"], "form": arm["form"], "mean_iou": arm["mean_iou"],
                   "growth_iou": g["pooled_iou"], "growth_f1_tol": g["pooled_f1_tol"]}
            old = e55.get((fire, arm["rung"], arm["form"]))
            if old is not None:
                for k in ("mean_iou", "growth_iou", "growth_f1_tol"):
                    assert row[k] == old[k], f"{fire} {arm['rung']} {arm['form']} {k}: {row[k]} is not E55's {old[k]}"
            rows.append(row)
    (c.EXP / OUT).write_text(json.dumps(rows, indent=1))
    print("every rung E55 ran is reproduced exactly")
    return rows


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def verdict(delta, bar):
    return "tie" if abs(delta) < bar else ("above" if delta > 0 else "below")


def tables(rows):
    cell = {(r["fire"], r["rung"], r["form"]): r for r in rows}
    views = (("lagged", "growth_f1_tol", "pooled tolerant F1 on new fire, lagged (the gate)", lambda f: F1_BAR),
             ("lagged", "growth_iou", "pooled growth IoU, lagged", lambda f: IOU_BAR),
             ("ignition", "mean_iou", "mean cumulative IoU, from the ignition", tie_bar))
    for form, field, title, bar in views:
        print(f"\n{title}\n")
        print("| Fire | " + " | ".join(SHOWN) + " | bar |")
        print("|---|" + "---|" * (len(SHOWN) + 1))
        for fire in c.FIRES:
            print(f"| {name(fire)} | " + " | ".join(f"{cell[(fire, r, form)][field]:.3f}" for r in SHOWN)
                  + f" | {bar(fire):.3f} |")
        print(f"\nagainst `barrier`: {title}\n")
        rungs = [r for r in SHOWN if r != "barrier"]
        print("| Fire | " + " | ".join(rungs) + " |")
        print("|---|" + "---|" * len(rungs))
        wins = {r: 0 for r in rungs}
        losses = {r: 0 for r in rungs}
        for fire in c.FIRES:
            out = []
            for rung in rungs:
                d = cell[(fire, rung, form)][field] - cell[(fire, "barrier", form)][field]
                v = verdict(d, bar(fire))
                out.append(f"{d:+.3f} {v}")
                if fire not in NOT_PREFIRE:
                    wins[rung] += v == "above"
                    losses[rung] += v == "below"
            print(f"| {name(fire)} | " + " | ".join(out) + " |")
        print("| pre-fire fires above / below | " + " | ".join(f"{wins[r]} / {losses[r]}" for r in rungs) + " |")
    pairs = (("hday", "wind", "source: HRRR day mean against ERA5 day mean, E41 ellipse"),
             ("ros_hday", "ros", "source: the same, Rothermel"),
             ("hwind", "hday", "hour by hour against the day's mean, E41 ellipse"),
             ("ros_h", "ros_hday", "hour by hour against the day's mean, Rothermel"),
             ("ros_hm", "ros_h", "hourly dead fuel moisture"),
             ("ros_hm_gust", "ros_hm", "gust as the wind speed"),
             ("ros_hm_cell", "ros_hm", "wind per cell from the 3 km grid"))
    print("\nwhat each step adds: lagged tolerant F1 (lagged growth IoU)\n")
    print("| Fire | " + " | ".join(f"{a} − {b}: {what}" for a, b, what in pairs) + " |")
    print("|---|" + "---|" * len(pairs))
    for fire in c.FIRES:
        out = []
        for a, b, _ in pairs:
            d = {k: cell[(fire, a, "lagged")][k] - cell[(fire, b, "lagged")][k] for k in ("growth_f1_tol", "growth_iou")}
            out.append(f"{d['growth_f1_tol']:+.3f} ({d['growth_iou']:+.3f})")
        print(f"| {name(fire)} | " + " | ".join(out) + " |")
    matched = c.EXP / "exp54_area_matched.json"
    if matched.exists():
        e54 = [r for r in json.loads(matched.read_text()) if r["config"].startswith("prefire_")]
        mine = {f: [r for r in e54 if r["fire"] == f] for f in c.FIRES}
        ours = [("Ours, pre-fire fuels (one day ahead, learning as it goes)",
                 {f: statistics.mean(r["mean_consensus_iou"] for r in mine[f]) for f in c.FIRES}),
                ("Circle (no model, handed the observed area)", {f: mine[f][0]["mean_radial_iou"] for f in c.FIRES})]
        for rung, label in (("ros", "Rothermel rates, one ERA5 wind a day"),
                            ("ros_hm", "Rothermel rates, hourly HRRR wind and fuel moisture")):
            ours.append((f"{label} (no model, handed the observed area, clock restarted daily)",
                         {f: cell[(f, rung, "ignition")]["mean_iou"] for f in c.FIRES}))
        print("\n" + c.published_block(ours))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="print tables from the results on disk; launch nothing")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    elif args.dry_run:
        print(f"[dry-run] nulls mode on {len(c.FIRES)} fires, variant {VARIANT}, moisture {MOISTURE}")
    else:
        tables(run())
