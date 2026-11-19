#!/usr/bin/env python
"""E82 (Round 9, DS-040): a measured wind, on the right clock, as the
model's driver. TEST_PLAN v3.20.

Every model run so far took the pack's daily wind: one vector per day,
the mean over a 31 km reanalysis box and over 24 hours, which on these
fires is close to calm. E46 (Round 7) tried the nearest airport's hourly
wind instead and found it mattered on Ferguson; that was the old forecast
mode, post-fire fuel layers and a station log read 34 hours early (E77).
Since the re-stamp the station log is on the fire's clock. E68 and E69
moved the daily wind to the right day and nothing changed; this asks
whether a *different* wind does.

The default forecast mode, named (`fresh`, `recent`), `prefire_lf2016`,
32 members, seeds 0-4, `SMC_LEAD=3`, with the driver's wind per window
taken from (`SMC_WIND_SOURCE=station`, a file per fire through
`SMC_STATION_WIND`):

  era5        the pack's daily wind: E76's 30 runs, not re-run
  station     the nearest airport's hourly wind, vector mean over the window (10:00 to 10:00 UTC)
  afternoon   HRRR's hourly wind over the fire's own box (`weather.json`: direction of the box's vector-mean
              wind, speed the mean of the cells' speeds), vector mean over the window's burning hours only
              (19:00 to 03:00 UTC, about noon to 8 pm local)

Two batches of 30 runs at 2 workers, one at a time (`--arm station`, `--arm afternoon`).

Scores, one to three observations ahead, against the era5 arm: tolerant F1 (375 m), strict IoU and cumulative
IoU of the model's forecast; the Brier skill of its probability map over "no growth" (E76); the growth it
forecasts over the growth observed; the wind-strength gene the filter learns.

Beside it, with no model (`--nulls`): the Ellipse on station wind and on the pack's daily wind, on the pack as it
was (`data/clock_v2`) and re-stamped. Twelve `nulls` runs of a few seconds.

Usage: python exp_r9_e82.py --arm {station,afternoon} [--dry-run] [--workers N] | --nulls | --check | --table
Writes: results/experiments/exp82_wind_<arm>/ (+ .json), exp82_wind_sources.json, exp82_wind_files/
"""
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r6_common as r6  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp82_wind_sources.json"
ARMS = ("station", "afternoon")
E76 = c.EXP / "exp76_model_vs_table"
FILES = c.EXP / "exp82_wind_files"
PM = range(9, 17)              # hours of a window (it opens at 10:00 UTC) that are 19:00 to 02:59 UTC
MODEL = "consensus"
SCORES = (("f1", "Tolerant F1 (375 m) on new fire"), ("iou", "Strict IoU on new fire"),
          ("cum_iou", "Cumulative IoU"), ("growth_ratio", "Forecast growth / observed"))


def wind_file(fire, arm):
    """The hourly log the binary reads for this arm: the re-stamped airport log, or HRRR's box wind for the
    burning hours written in the same shape."""
    if arm == "station":
        return c.VAL / "data" / "scenarios" / fire / "station_hourly.json"
    path = FILES / f"{fire}_afternoon.json"
    if not path.exists():
        root = c.scenario_root(r9.VARIANT) / fire
        wx = json.loads((root / "weather.json").read_text())
        t0 = json.loads((root / "scenario.json").read_text())["t0_utc"]
        assert wx["t0_utc"] == t0, fire
        rows = [{"hours": float(h), "from_deg": wx["mean"]["from_deg"][i], "speed_ms": wx["mean"]["speed_ms"][i]}
                for i, h in enumerate(wx["hours"]) if h >= 0 and int(h) % 24 in PM]
        FILES.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "format_version": 1, "fire": fire, "t0_utc": t0,
            "what": "HRRR box wind from weather.json for the burning hours only (window hours 9-16, 19:00 to "
                    "02:59 UTC): from_deg of the box's vector-mean wind, speed the mean of the cells' speeds; "
                    "written by exp_r9_e82.py in station_hourly.json's shape so SMC_WIND_SOURCE=station reads it",
            "rows": rows}))
    return path


def window_winds(fire, arm):
    """(speed m/s, from-bearing) the driver gets in each window under this arm, by the binary's own arithmetic:
    the vector mean of the log's rows in [open, close)."""
    sc = json.loads((c.scenario_root(r9.VARIANT) / fire / "scenario.json").read_text())
    if arm == "era5":
        return [(w["speed_ms"], w["from_deg"]) for w in sc["wind"][:-1]]
    rows = json.loads(wind_file(fire, arm).read_text())["rows"]
    out = []
    for a, b in zip(sc["wind"], sc["wind"][1:]):
        sel = [r for r in rows if a["hours"] - 1e-6 <= r["hours"] < b["hours"] - 1e-6]
        if not sel:
            out.append((a["speed_ms"], a["from_deg"]))      # the binary falls back to the pack's entry
            continue
        u = statistics.mean(-r["speed_ms"] * math.sin(math.radians(r["from_deg"])) for r in sel)
        v = statistics.mean(-r["speed_ms"] * math.cos(math.radians(r["from_deg"])) for r in sel)
        out.append((math.hypot(u, v), math.degrees(math.atan2(-u, -v)) % 360))
    return out


def jobs(arm):
    env = {**r5.REBUILT_ENV, "SMC_LEAD": "3", "SMC_WIND_SOURCE": "station"}
    return [(fire, f"lead3_seed{seed}", {**env, "SMC_SEED": str(seed), "SMC_STATION_WIND": str(wind_file(fire, arm))},
             32, "assim", r9.VARIANT) for fire in c.FIRES for seed in range(5)]


def out_name(arm):
    return f"exp82_wind_{arm}.json"


def read(path, source):
    rep = json.loads(path.read_text())
    assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent" and rep["scenario_format"] == 3, path
    assert rep["wind_source"] == source and rep["wind_shift_days"] == 0, path
    prob = {}
    for p in rep["lead"]["probability"]:
        s = prob.setdefault(p["lead"], [0.0, 0.0])
        s[0] += p["sse"]
        s[1] += p["burned"]
    return {"windows": {(a["arm"], a["lead"]): a["windows"] for a in rep["lead"]["arms"]},
            "skill": {lead: 1 - s[0] / s[1] for lead, s in prob.items()},
            "wind_scale": statistics.mean(s["wind_scale_mean"] for s in rep["scores"]),
            "fallbacks": rep["station_fallback_windows"]}


def angle(a, b):
    return abs((a - b + 180) % 360 - 180)


def summarise():
    res = {}
    for fire in c.FIRES:
        runs = {"era5": [read(E76 / f"{fire}_lead3_seed{s}.json", "era5") for s in range(5)]}
        for arm in ARMS:
            d = c.EXP / out_name(arm).replace(".json", "")
            if (d / f"{fire}_lead3_seed4.json").exists():
                runs[arm] = [read(d / f"{fire}_lead3_seed{s}.json", "station") for s in range(5)]
        era5 = window_winds(fire, "era5")
        block = {"wind": {}}
        for arm in runs:
            w = window_winds(fire, arm)
            block["wind"][arm] = {"mean_speed": statistics.mean(x[0] for x in w),
                                  "median_angle_from_era5": statistics.median(angle(x[1], e[1]) for x, e in zip(w, era5)),
                                  "gene": statistics.mean(r["wind_scale"] for r in runs[arm]),
                                  "fallback_windows": runs[arm][0]["fallbacks"]}
        for lead in r9.LEADS:
            # The rings and "no growth" take no wind: they must not move between arms.
            for arm in runs:
                for null in ("rim_yesterday", "persistence"):
                    assert all(r["windows"][(null, lead)] == runs["era5"][0]["windows"][(null, lead)]
                               for r in runs[arm]), f"{fire} {arm} {null}@{lead} moved"
            block[str(lead)] = {arm: {**r9.over_seeds([r["windows"][(MODEL, lead)] for r in rs]),
                                      "skill": (statistics.mean(r["skill"][lead] for r in rs),
                                                statistics.stdev(r["skill"][lead] for r in rs))}
                                for arm, rs in runs.items()}
            block[str(lead)]["rim_yesterday"] = r9.pool(runs["era5"][0]["windows"][("rim_yesterday", lead)])
        res[fire] = block
    nulls = c.EXP / "exp82_wind_nulls.json"
    if nulls.exists():
        res["nulls"] = json.loads(nulls.read_text())
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def run_nulls():
    out = {}
    for fire in c.FIRES:
        row = {}
        for tag, root in (("old", c.VAL / "data" / "clock_v2" / "scenarios"), ("new", c.VAL / "data" / "scenarios")):
            rep = r6.run_nulls(c.EXP / "exp82_wind_nulls" / tag, fire, argv_prefix=c.NICE_PREFIX, scenario_root=root)
            assert rep["scenario_format"] == (2 if tag == "old" else 3) and rep["station_available"], fire
            row[tag] = {k: rep[k] for k in ("mean_radial_iou", "mean_ellipse_era5_iou", "mean_ellipse_station_iou")}
        out[fire] = row
    (c.EXP / "exp82_wind_nulls.json").write_text(json.dumps(out, indent=1))
    return out


def tables(res):
    arms = [a for a in ("era5", *ARMS) if a in res[c.FIRES[0]]["wind"]]
    name = {"era5": "Pack's daily wind (E76)", "station": "Airport, whole window", "afternoon": "HRRR, burning hours"}
    print("\nThe wind the driver is given: mean speed over the fire's windows (m/s), median angle from the pack's "
          "daily wind, and the wind-strength gene the filter learns\n")
    print("| Fire | " + " | ".join(f"{name[a]}: speed / angle / gene" for a in arms) + " |")
    print("|---|" + "---|" * len(arms))
    for f in c.FIRES:
        w = res[f]["wind"]
        print(f"| {r9.name(f)} | " + " | ".join(
            f"{w[a]['mean_speed']:.2f} / {w[a]['median_angle_from_era5']:.0f}° / {w[a]['gene']:.2f}" for a in arms) + " |")
    for key, title in SCORES:
        print(f"\n{title} of the model's forecast; mean ± sd over five seeds, pooled over every forecast\n")
        print("| Fire | Lead | " + " | ".join(name[a] for a in arms) + " | Rim ring on yesterday's growth |")
        print("|---|---|" + "---|" * (len(arms) + 1))
        for f in c.FIRES:
            for lead in r9.LEADS:
                x = res[f][str(lead)]
                print(f"| {r9.name(f)} | {lead} | " + " | ".join(r9.pm(x[a][key]) for a in arms)
                      + f" | {r9.num(x['rim_yesterday'][key])} |")
    print("\nBrier skill of the model's probability map over \"no growth\" (E76); mean ± sd over five seeds\n")
    print("| Fire | Lead | " + " | ".join(name[a] for a in arms) + " |")
    print("|---|---|" + "---|" * len(arms))
    for f in c.FIRES:
        for lead in r9.LEADS:
            x = res[f][str(lead)]
            print(f"| {r9.name(f)} | {lead} | " + " | ".join(f"{x[a]['skill'][0]:+.3f} ± {x[a]['skill'][1]:.3f}" for a in arms)
                  + " |")
    for arm in arms[1:]:
        print(f"\nThe gate for \"{name[arm]}\", tolerant F1 against the pack's daily wind, pre-fire fires (Chimney "
              f"not counted): more than {r9.GATE} above on at least three of five, below by {r9.GATE} on none\n")
        print("| Lead | Above by more than 0.05 | Below by more than 0.05 | Passes | Mean change, six fires "
              "| Largest change |")
        print("|---|---|---|---|---|---|")
        for lead in r9.LEADS:
            d = {f: res[f][str(lead)][arm]["f1"][0] - res[f][str(lead)]["era5"]["f1"][0] for f in c.FIRES}
            above, below, ok = r9.gate_row({f: v for f, v in d.items() if f not in r9.NOT_PREFIRE})
            big = max(d, key=lambda f: abs(d[f]))
            print(f"| {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} | {'yes' if ok else 'no'} "
                  f"| {statistics.mean(d.values()):+.3f} | {r9.name(big)} {d[big]:+.3f} |")
    if "nulls" in res:
        print("\nNo model: mean IoU of the Ellipse on each wind, on the pack as it was and re-stamped (the Circle "
              "takes no wind and is the same on both)\n")
        print("| Fire | Circle | Ellipse, pack's daily wind: old clock | re-stamped | Ellipse, airport wind: old clock "
              "| re-stamped | Change |")
        print("|---|---|---|---|---|---|---|")
        for f in c.FIRES:
            o, n = res["nulls"][f]["old"], res["nulls"][f]["new"]
            assert o["mean_radial_iou"] == n["mean_radial_iou"], f
            print(f"| {r9.name(f)} | {o['mean_radial_iou']:.3f} | {o['mean_ellipse_era5_iou']:.3f} "
                  f"| {n['mean_ellipse_era5_iou']:.3f} | {o['mean_ellipse_station_iou']:.3f} "
                  f"| {n['mean_ellipse_station_iou']:.3f} "
                  f"| {n['mean_ellipse_station_iou'] - o['mean_ellipse_station_iou']:+.3f} |")
    cum = lambda arm, lead: {f: res[f][str(lead)][arm]["cum_iou"][0] for f in c.FIRES}  # noqa: E731
    print("\n" + c.published_block(
        [(f"Ours, {name[a].lower()}, one day ahead", cum(a, 1)) for a in arms]
        + [("Rim ring on yesterday's growth, one day ahead (no model)",
            {f: res[f]["1"]["rim_yesterday"]["cum_iou"] for f in c.FIRES})]))


def check():
    """What wind each arm hands the driver; no run."""
    print("| Fire | Windows | " + " | ".join(f"{a}: mean speed m/s" for a in ("era5", *ARMS))
          + " | station rows | afternoon rows |")
    for f in c.FIRES:
        w = {a: window_winds(f, a) for a in ("era5", *ARMS)}
        n = {a: len(json.loads(wind_file(f, a).read_text())["rows"]) for a in ARMS}
        print(f"| {f} | {len(w['era5'])} | " + " | ".join(f"{statistics.mean(x[0] for x in w[a]):.2f}"
                                                            for a in w) + f" | {n['station']} | {n['afternoon']} |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--arm", choices=ARMS, help="run this arm's 30 runs")
    p.add_argument("--nulls", action="store_true", help="the twelve no-model runs")
    p.add_argument("--check", action="store_true", help="print the wind each arm hands the driver and stop")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk")
    args = p.parse_args()
    if args.check:
        check()
    elif args.nulls:
        run_nulls()
    elif args.table:
        tables(summarise())
    elif args.dry_run:
        c.dry_run(jobs(args.arm), out_name(args.arm))
    else:
        c.run_all(jobs(args.arm), out_name(args.arm), workers=args.workers)
