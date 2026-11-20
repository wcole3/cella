#!/usr/bin/env python
"""Put the six-fire pack on the satellite's clock (E77, ticket DS-036).

The pack gives one burned mask per date and `convert_pytorchfire.py` put
each at 00:00 UTC of its date. Checked against FEDS, which keeps the real
time of every satellite pass, the mask for date D is the fire at about
10:00 UTC on D+1: everything seen through the night pass that closes
local day D (E67; the median over detections is +33.5 to +35.1 h on all
six fires). So every time in the pack was 34 hours early, and anything
that paired a mask with weather paired it with the weather of a day and a
half before.

This script moves the files, once, instead of asking every reader to
remember a shift. For every scenario directory under `data/scenarios/`
and `data/scenario_variants/*/` that is still format 2:

  scenario.json        format 3. `t0_utc` 34 h later. Each wind entry keeps its hours and takes the speed and
                       direction of the entry one pack day later (the last keeps its own): the pack's daily wind
                       for date D covers 00-24 UTC of D, and the window that opens at mask k now runs from 10:00
                       UTC on pack day k+1, so that day's value is the one with the most of the window and all of
                       its afternoon's start. This is what `SMC_WIND_SHIFT_DAYS=1` did. A `clock` block records
                       the shift, the pack's own t0 and the pack's wind as it was.
  truth.json           format 3, `t0_utc` added. No time and no cell changes: hour 0 is still the first mask.
  weather.json         `t0_utc` 34 h later, every hour 34 less: the same rows at the same real times. What
                       `SMC_WEATHER_SHIFT_H=34` did. The `daily` block is keyed by date and does not move.
  feds.json            `t0_utc` 34 h later; step hours and new-pixel hours 34 less; `arrival_hours` 34 less and
                       clamped at 0 as before ("burned at or before t0"). What `SMC_TRUTH_LAG_H=34` did.
  station_hourly.json  `t0_utc` added, every row's hours 34 less. No knob ever did this: the station rows of
                       every report before E77 were read 34 h early. Run `wind_station.py` afterwards to fill the
                       last 34 hours of each fire from the cached station files (it re-makes the log on the new
                       t0; up to six rows at either end then differ from the moved ones, because the fetcher
                       cuts the readings at t0 and at the last mask before it bins and fills gaps).

`config.json` and `layers.json` hold no times and are not touched (the starting wind in `config.json` is
replaced by the schedule before the first step).

Before anything is written the two directories are copied to `data/clock_v2/` and made read-only: the pack as
every report up to E76 read it. `CELLA_PACK_CLOCK=v2` points the experiment runners at that copy.

`--verify` re-reads both and checks, file by file, that the re-stamped pack is the old one moved and nothing
else; then prints, per fire, the median of (FEDS detection time - our arrival time), which should be near zero.

Usage:
    python restamp_pack.py            # report what would change
    python restamp_pack.py --apply    # copy the old pack aside, then re-stamp
    python restamp_pack.py --verify
"""
import argparse
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import numpy as np

VAL = Path(__file__).resolve().parent.parent
DATA = VAL / "data"
ROOTS = ("scenarios", "scenario_variants")
OLD = DATA / "clock_v2"
SHIFT_H = 34
WIND_DAY_SHIFT = 1
ISO = "%Y-%m-%dT%H:%M:%SZ"
EVIDENCE = ("validation/experiments/70-e67-clock-and-weather.md (FEDS audit: detections a median 33.5-35.1 h after "
            "the pack's stamps on all six fires) and 80-e77-restamp.md")


def git_hash() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=VAL, text=True).strip()
    except Exception:
        return "unknown"


def later(t0: str) -> str:
    return (dt.datetime.strptime(t0, ISO) + dt.timedelta(hours=SHIFT_H)).strftime(ISO)


def scenario_dirs(base: Path) -> list:
    return sorted(p.parent for root in ROOTS for p in (base / root).rglob("scenario.json"))


def write_like(path: Path, obj, original: str):
    """Write `obj` in the layout the file had (indented, spaced or compact), through a temporary file."""
    if original[1:2] == "\n":
        text = json.dumps(obj, indent=1)
    elif '": ' in original[:200]:
        text = json.dumps(obj)
    else:
        text = json.dumps(obj, separators=(",", ":"))
    tmp = path.with_suffix(path.suffix + ".restamp")
    tmp.write_text(text)
    os.replace(tmp, path)


def less(h):
    """An hour count 34 less, keeping whole numbers whole and the two decimals the FEDS files carry."""
    v = h - SHIFT_H
    return v if isinstance(h, int) else round(v, 2)


def restamp_scenario(sc: dict, today: str) -> dict:
    assert sc["format_version"] == 2 and "clock" not in sc, sc["id"]
    wind = sc["wind"]
    n = len(wind)
    moved = [{**w, "speed_ms": wind[min(i + WIND_DAY_SHIFT, n - 1)]["speed_ms"],
              "from_deg": wind[min(i + WIND_DAY_SHIFT, n - 1)]["from_deg"]} for i, w in enumerate(wind)]
    out = dict(sc)
    out["format_version"] = 3
    out["t0_utc"] = later(sc["t0_utc"])
    out["wind"] = moved
    out["clock"] = {
        "shift_h": float(SHIFT_H),
        "pack_t0_utc": sc["t0_utc"],
        "what": "the pack's mask for date D is the fire at about 10:00 UTC on D+1 (the night satellite pass that "
                "closes local day D); every time in this scenario is real UTC to within the 12 h between passes",
        "wind_day_shift": WIND_DAY_SHIFT,
        "wind": "entry k carries the pack's daily value for pack day k+1 (00-24 UTC of the date of the mask that "
                "closes window k); the last entry keeps the last pack day's",
        "pack_wind": wind,
        "evidence": EVIDENCE,
        "restamped_by": "validation/scripts/restamp_pack.py",
        "restamped_git": git_hash(),
        "restamped": today,
    }
    return out


def restamp_dir(d: Path, today: str, apply: bool) -> list:
    done = []
    sc_text = (d / "scenario.json").read_text()
    sc = json.loads(sc_text)
    if sc["format_version"] == 3:
        return done
    new_t0 = later(sc["t0_utc"])

    def change(name, fn):
        path = d / name
        if not path.exists():
            return
        text = path.read_text()
        obj = fn(json.loads(text))
        if apply:
            write_like(path, obj, text)
        done.append(name)

    def truth(t):
        assert t["format_version"] == 2
        return {**t, "format_version": 3, "t0_utc": new_t0}

    def weather(w):
        assert w["t0_utc"] == sc["t0_utc"], f"{d}: weather.json is not on the scenario's t0"
        return {**w, "t0_utc": new_t0, "hours": [less(h) for h in w["hours"]],
                "clock": f"re-stamped: every hour {SHIFT_H} less than fetched, against a t0 {SHIFT_H} h later (E77)"}

    def feds(f):
        assert f["t0_utc"] == sc["t0_utc"], f"{d}: feds.json is not on the scenario's t0"
        out = dict(f)
        out["t0_utc"] = new_t0
        out["steps"] = [{**s, "hours": less(s["hours"])} for s in f["steps"]]
        out["newfirepix"] = [{**p, "hours": [less(h) for h in p["hours"]]} if "hours" in p else p
                             for p in f["newfirepix"]]
        out["arrival_hours"] = [max(less(h), 0.0) if s >= 0 else h
                                for h, s in zip(f["arrival_hours"], f["arrival_step"])]
        out["clock"] = f"re-stamped: every hour {SHIFT_H} less than fetched, against a t0 {SHIFT_H} h later (E77)"
        return out

    def station(s):
        assert "t0_utc" not in s, f"{d}: station_hourly.json already states a t0"
        return {**s, "t0_utc": new_t0, "rows": [{**r, "hours": r["hours"] - SHIFT_H} for r in s["rows"]]}

    # scenario.json last: it is the marker that a directory is done, so a run that dies half way is re-done whole.
    change("truth.json", truth)
    change("weather.json", weather)
    change("feds.json", feds)
    change("station_hourly.json", station)
    if apply:
        write_like(d / "scenario.json", restamp_scenario(sc, today), sc_text)
    done.append("scenario.json")
    return done


def keep_old():
    if OLD.exists():
        print(f"{OLD.relative_to(VAL)} exists: the old pack is already kept, not copied again")
        return
    for root in ROOTS:
        shutil.copytree(DATA / root, OLD / root)
    for p in OLD.rglob("*"):
        p.chmod(p.stat().st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    print(f"old pack copied to {OLD.relative_to(VAL)} (read-only)")


def apply(do: bool):
    dirs = scenario_dirs(DATA)
    todo = [d for d in dirs if json.loads((d / "scenario.json").read_text())["format_version"] == 2]
    print(f"{len(dirs)} scenario directories, {len(todo)} still format 2")
    if do and todo:
        if OLD.exists():
            # A half-finished earlier run: the copy must still be the whole old pack.
            assert all(json.loads((d / "scenario.json").read_text())["format_version"] == 2
                       for d in scenario_dirs(OLD)), "data/clock_v2 is not the old pack"
        keep_old()
    today = dt.date.today().isoformat()
    for d in todo:
        files = restamp_dir(d, today, do)
        print(f"  {'re-stamped' if do else 'would re-stamp'} {d.relative_to(DATA)}: {', '.join(files)}")


def verify() -> bool:
    """The re-stamped pack is the old pack moved, and nothing else."""
    ok = True

    def check(cond, what):
        nonlocal ok
        if not cond:
            ok = False
            print(f"  FAIL {what}")

    dirs = scenario_dirs(DATA)
    for d in dirs:
        rel = d.relative_to(DATA)
        o = OLD / rel
        if not (o / "scenario.json").exists():
            continue                       # a variant built after the re-stamp: nothing to compare with
        new, old = json.loads((d / "scenario.json").read_text()), json.loads((o / "scenario.json").read_text())
        # A scenario ended early since (trim_pack.py) is compared on the observations it kept.
        kept = new.get("trimmed", {}).get("observations_kept")
        new.pop("trimmed", None)
        check(new["format_version"] == 3 and old["format_version"] == 2, f"{rel}: formats")
        t_new, t_old = dt.datetime.strptime(new["t0_utc"], ISO), dt.datetime.strptime(old["t0_utc"], ISO)
        check((t_new - t_old) == dt.timedelta(hours=SHIFT_H), f"{rel}: t0 moved {SHIFT_H} h")
        check(new["clock"]["pack_wind"] == old["wind"] and new["clock"]["pack_t0_utc"] == old["t0_utc"],
              f"{rel}: the clock block keeps the pack's wind and t0")
        n = len(old["wind"])
        check(len(new["wind"]) == (kept or n), f"{rel}: wind entries")
        check(all(a["hours"] == b["hours"] for a, b in zip(new["wind"], old["wind"]))
              and all(new["wind"][i]["speed_ms"] == old["wind"][min(i + 1, n - 1)]["speed_ms"]
                      and new["wind"][i]["from_deg"] == old["wind"][min(i + 1, n - 1)]["from_deg"]
                      for i in range(kept or n)),
              f"{rel}: wind entry k is the pack's k+1")
        skip = {"format_version", "t0_utc", "wind", "clock"}
        check({k: v for k, v in new.items() if k not in skip} == {k: v for k, v in old.items() if k not in skip},
              f"{rel}: scenario.json otherwise unchanged")
        tn, to = json.loads((d / "truth.json").read_text()), json.loads((o / "truth.json").read_text())
        check(tn["format_version"] == 3 and tn["t0_utc"] == new["t0_utc"], f"{rel}: truth format and t0")
        if kept:
            last = to["observed_at"][kept - 1]
            to["observed_at"] = to["observed_at"][:kept]
            to["arrival_hours"] = [a if a <= last else -1.0 for a in to["arrival_hours"]]
        check(all(tn[k] == to[k] for k in to if k != "format_version"), f"{rel}: truth cells and times unchanged")
        for name in ("config.json", "layers.json"):
            if (o / name).exists():
                check((d / name).read_bytes() == (o / name).read_bytes(), f"{rel}: {name} untouched")
        if (o / "weather.json").exists():
            wn, wo = json.loads((d / "weather.json").read_text()), json.loads((o / "weather.json").read_text())
            check(wn["t0_utc"] == new["t0_utc"] and wn["hours"] == [h - SHIFT_H for h in wo["hours"]],
                  f"{rel}: weather hours {SHIFT_H} less")
            skip = {"t0_utc", "hours", "clock"}
            check({k: v for k, v in wn.items() if k not in skip} == {k: v for k, v in wo.items() if k not in skip},
                  f"{rel}: weather rows unchanged")
        if (o / "feds.json").exists():
            fn, fo = json.loads((d / "feds.json").read_text()), json.loads((o / "feds.json").read_text())
            check(fn["t0_utc"] == new["t0_utc"], f"{rel}: feds t0")
            check(all(abs(a["hours"] - (b["hours"] - SHIFT_H)) < 1e-9 for a, b in zip(fn["steps"], fo["steps"])),
                  f"{rel}: feds step hours {SHIFT_H} less")
            check(fn["arrival_step"] == fo["arrival_step"] and fn["fireline_steps"] == fo["fireline_steps"]
                  and [p["cells"] for p in fn["newfirepix"]] == [p["cells"] for p in fo["newfirepix"]],
                  f"{rel}: feds cells unchanged")
        if (o / "station_hourly.json").exists():
            sn = json.loads((d / "station_hourly.json").read_text())
            so = json.loads((o / "station_hourly.json").read_text())
            check(sn.get("t0_utc") == new["t0_utc"], f"{rel}: station t0")
            # After `wind_station.py` has re-made the log on the new clock, the rows at either end differ: the
            # fetcher cuts the station's readings at t0 and at the last mask before it bins and fills gaps.
            at = {r["hours"] + SHIFT_H: r for r in sn["rows"]}
            same = [r for r in so["rows"] if r["hours"] in at]
            differ = sum({k: v for k, v in r.items() if k != "hours"}
                         != {k: v for k, v in at[r["hours"]].items() if k != "hours"} for r in same)
            check(len(same) >= len(so["rows"]) - SHIFT_H and differ <= 8,
                  f"{rel}: station rows the same readings at the same real times ({differ} of {len(same)} differ)")
    print(f"{len(dirs)} directories checked against {OLD.relative_to(VAL)}: {'all the same pack, moved' if ok else 'DIFFERENCES'}")

    print("\nAgainst FEDS, as E67 counted it: the detections that push the FEDS perimeter out, in cells our truth "
          "burns after its first mask; real time of the detection minus the time our truth gives the cell (hours)\n")
    print("| Fire | Detections | Median, old stamps | Median, re-stamped | Middle half, re-stamped |")
    print("|---|---|---|---|---|")
    for d in sorted((DATA / "scenarios").iterdir()):
        if not (d / "feds.json").exists():
            continue
        row = []
        for base in (OLD / "scenarios" / d.name, d):
            truth = np.array(json.loads((base / "truth.json").read_text())["arrival_hours"])
            feds = json.loads((base / "feds.json").read_text())
            first = np.array(feds["arrival_step"])
            diff = []
            for p in feds["newfirepix"]:
                cells, hours = np.array(p["cells"], int), np.array(p["hours"], float)
                if p["step"] == 0 or not len(cells):
                    continue
                moved = (truth[cells] > 0) & (first[cells] == p["step"])
                diff.extend(hours[moved] - truth[cells][moved])
            row.append(np.array(diff))
        q = np.percentile(row[1], [25, 50, 75])
        near = abs(q[1]) <= 3.0
        ok = ok and near
        print(f"| {d.name} | {len(row[1])} | {np.median(row[0]):+.1f} | {q[1]:+.1f}{'' if near else ' FAIL'} "
              f"| {q[0]:+.1f} to {q[2]:+.1f} |")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="copy the old pack to data/clock_v2 and re-stamp in place")
    ap.add_argument("--verify", action="store_true", help="check the re-stamped pack against the kept copy")
    args = ap.parse_args()
    if args.verify:
        sys.exit(0 if verify() else 1)
    apply(args.apply)
