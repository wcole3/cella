#!/usr/bin/env python
"""E68 (Round 9): does wind place fire, read on the right day?
TEST_PLAN v3.5.

E54, E56 and E60 found that no wind or weather-driven spread rate places
new fire better than a rate-free ring. E67 found that all three read the
weather about a day and a half early. Here E60's ladder runs again with
the hourly weather read 34 h later (`SMC_WEATHER_SHIFT_H=34`) and the
scenario's daily wind one day later (`SMC_WIND_SHIFT_DAYS=1`).

Deterministic, no ensemble: `wildfire_smc ... nulls` on the six fires of
`prefire_lf2016`, lagged form (each ring grown from yesterday's observed
perimeter to today's observed area), scored on new fire. Rungs of
interest, each against the rate-free `rim` (which the shift cannot
change) and against its own unshifted value in E60:

  rim_wind     daily wind (the pack's ERA5), from the rim that moved
  rim_hwind    hourly 3 km HRRR wind, from the rim
  rim_ros      Rothermel rate, daily wind, from the rim
  rim_ros_hm   Rothermel rate, hourly wind and fuel moisture, from the rim
  wind, hwind  the same winds from the whole perimeter (against `barrier`)

Before any table is printed the runner checks that every rung the shift
should not touch (geometry, slope, fuel) equals E60's exactly.

`--table` rebuilds the tables from the reports on disk.

Usage: python exp_r9_e68.py [--dry-run] [--table]
Writes: results/experiments/exp68_wind_realigned.json (raw reports under exp68_wind_realigned/)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp68_wind_realigned.json"
ENV = {"SMC_LADDER_MOISTURE": "d2l2", "SMC_WEATHER_SHIFT_H": "34", "SMC_WIND_SHIFT_DAYS": "1"}
RIM_RUNGS = (("rim_wind", "Daily wind"), ("rim_hwind", "Hourly wind"), ("rim_ros", "Rothermel, daily wind"),
             ("rim_ros_hm", "Rothermel, hourly wind and moisture"))
WHOLE_RUNGS = (("wind", "Daily wind"), ("hwind", "Hourly wind"))
FIXED = ("barrier", "active", "rim", "rim_slope", "rim_ros_fuel", "rim_ros_slope", "slope", "fuel")
F1_BAR = 0.05


def cells(rep):
    growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
    return {a["rung"]: {"f1": growth[a["rung"] + "_lagged"]["pooled_f1_tol"],
                        "iou": growth[a["rung"] + "_lagged"]["pooled_iou"]}
            for a in rep["ladder"]["arms"] if a["form"] == "lagged"}


def run():
    r7.check_binary_git()
    for fire in c.FIRES:
        r6.run_nulls(c.EXP / OUT.replace(".json", ""), fire, env=ENV, argv_prefix=c.NICE_PREFIX,
                     scenario_root=c.scenario_root(r9.VARIANT))
    return summarise()


def summarise():
    e60 = {(r["fire"], r["rung"]): r for r in json.loads((c.EXP / "exp60_rim_ladder.json").read_text())
           if r["form"] == "lagged"}
    out = {}
    for fire in c.FIRES:
        rep = json.loads((c.EXP / OUT.replace(".json", "") / f"{fire}_nulls.json").read_text())
        assert rep["weather_shift_h"] == 34.0 and rep["wind_shift_days"] == 1, fire
        new = cells(rep)
        for rung in FIXED:
            assert new[rung]["f1"] == e60[(fire, rung)]["growth_f1_tol"], f"{fire} {rung} moved with the shift"
        out[fire] = {"binary_git": rep["binary_git"], "shifted": new,
                     "unshifted": {rung: {"f1": e60[(fire, rung)]["growth_f1_tol"], "iou": e60[(fire, rung)]["growth_iou"]}
                                   for rung in new if (fire, rung) in e60}}
    (c.EXP / OUT).write_text(json.dumps(out, indent=1))
    print(f"The rungs the shift should not touch ({', '.join(FIXED)}) equal E60's exactly on all six fires")
    return out


def tables(s):
    for key, label in (("f1", "Pooled tolerant F1 on new fire (the gate)"), ("iou", "Pooled growth IoU")):
        for rungs, base, where in ((RIM_RUNGS, "rim", "from the rim that moved"),
                                   (WHOLE_RUNGS, "barrier", "from the whole perimeter")):
            print(f"\n{label}, lagged, {where}: each rung read on the right day, with its difference from the "
                  f"rate-free `{base}` and, in brackets, its value on the old clock (E60)\n")
            print(f"| Fire | {base} | " + " | ".join(t for _, t in rungs) + " |")
            print("|---|---|" + "---|" * len(rungs))
            for fire in c.FIRES:
                x = s[fire]
                b = x["shifted"][base][key]
                out = [f"{x['shifted'][r][key]:.3f} {x['shifted'][r][key] - b:+.3f} ({x['unshifted'][r][key]:.3f})"
                       for r, _ in rungs]
                print(f"| {r9.name(fire)} | {b:.3f} | " + " | ".join(out) + " |")
    print(f"\nThe gate, tolerant F1, pre-fire fires (Chimney not counted): a rung above `rim` by more than {F1_BAR} on "
          f"at least three of five, below by {F1_BAR} on none; and how many of the six fires moved up from the old "
          "clock\n")
    print("| Rung | Above `rim` by more than 0.05 | Below by more than 0.05 | Passes | Fires better than on the old "
          "clock | Mean change from the old clock |")
    print("|---|---|---|---|---|---|")
    for rung, title in RIM_RUNGS:
        diffs = {f: s[f]["shifted"][rung]["f1"] - s[f]["shifted"]["rim"]["f1"] for f in c.FIRES
                 if f not in r9.NOT_PREFIRE}
        above, below, ok = r9.gate_row(diffs)
        moved = [s[f]["shifted"][rung]["f1"] - s[f]["unshifted"][rung]["f1"] for f in c.FIRES]
        print(f"| {title} (`{rung}`) | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} "
              f"| {'yes' if ok else 'no'} | {sum(d > 0 for d in moved)} of 6 | {sum(moved) / len(moved):+.3f} |")
    print("\n**Published results beside ours.** These are area-matched rings scored on new fire, not forecasts "
          "scored on the whole burned mask, so no published row is on the same metric; see "
          "`validation/external_benchmarks.json`. E63 and E66 carry the like-for-like block for this round.")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        print(f"[dry-run] nulls mode with {ENV} on {len(c.FIRES)} fires, variant {r9.VARIANT}")
    else:
        tables(summarise() if args.table else run())
