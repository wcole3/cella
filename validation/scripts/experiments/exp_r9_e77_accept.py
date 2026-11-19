#!/usr/bin/env python
"""E77 part B (Round 9, DS-036): the binary on the re-stamped pack against
the reports already on disk. TEST_PLAN v3.13.

The re-stamp (`scripts/restamp_pack.py`) is a relabelling: it is built to
change no number. Checked here against reports written before it existed.

  B2  re-stamped pack, no shift knob, against the old pack with the knobs:
      a. `nulls` with the ladder's weather rungs  = E68's reports (`SMC_WEATHER_SHIFT_H=34`,
                                                    `SMC_WIND_SHIFT_DAYS=1`), everything in the report
      b. `nulls` with the forecast rings, hot rim = E70's reports (`SMC_TRUTH_LAG_H=34`), the `forecast_rings`
                                                    block
      c. the model, default forecast mode named,  = E69's reports (`SMC_WIND_SHIFT_DAYS=1`), seed 0, everything
         32 members, `SMC_LEAD=3`
  B3  old pack (`data/clock_v2`), no knob:
      a. `nulls` with the forecast rings          = E63's reports (written before E67), every forecaster both
                                                    binaries have
      b. the model, as above                      = E66's report, seed 0, on Brattain
  B4  the binary refuses a shift knob on a re-stamped scenario, and a `weather.json` on another t0.

All on `prefire_lf2016`, six fires (B3b: one). "Equal" is equal as parsed JSON, every number to its last digit.
Fields that say which binary, which knobs or how long are left out and listed.

Usage: python exp_r9_e77_accept.py [--no-model] [--nulls-from-disk]
Writes: results/experiments/exp77_restamp_accept/ and exp77_restamp_accept.json
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = c.EXP / "exp77_restamp_accept"
NEW = c.VAL / "data" / "scenario_variants" / r9.VARIANT
OLD = c.VAL / "data" / "clock_v2" / "scenario_variants" / r9.VARIANT
# Not results: which binary, which knobs were in force, how long it took.
META = {"binary_git", "binary_built_utc", "wall_time_secs", "scenario_format", "wind_shift_days", "weather_shift_h",
        "truth_lag_h"}
NULLS_ENV = {"SMC_LEAD": "3", "SMC_AREA_DAMPING": "0.85", "RAYON_NUM_THREADS": "2", "SMC_HOT_REACH_M": "750",
             "SMC_LADDER_MOISTURE": "d2l2"}
MODEL_ENV = {**r5.REBUILT_ENV, "SMC_LEAD": "3", "SMC_SEED": "0", "RAYON_NUM_THREADS": "2"}


def diff(a, b, path=""):
    """Paths at which two parsed reports differ; `META` keys are skipped. Returns (differing, only in a, only in b)."""
    out, only_a, only_b = [], [], []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a.keys() | b.keys():
            if k in META:
                continue
            p = f"{path}.{k}" if path else k
            if k not in b:
                only_a.append(p)
            elif k not in a:
                only_b.append(p)
            else:
                d = diff(a[k], b[k], p)
                out += d[0]
                only_a += d[1]
                only_b += d[2]
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            d = diff(x, y, f"{path}[{i}]")
            out += d[0]
            only_a += d[1]
            only_b += d[2]
    elif a != b:
        out.append(path)
    return out, only_a, only_b


def arms(block):
    return {(a["arm"], a["lead"]): a for a in block["arms"]}


def stored(name, fire, label="nulls"):
    return json.loads((c.EXP / name / f"{fire}_{label}.json").read_text())


def verdict(what, differing, only_new=(), only_old=()):
    ok = not differing
    extra = ""
    if only_new:
        extra += f"; only in the new report: {sorted({p.split('[')[0] for p in only_new})}"
    if only_old:
        extra += f"; only in the stored report: {sorted({p.split('[')[0] for p in only_old})}"
    print(f"  {'equal' if ok else 'DIFFERENT'}: {what}{extra}", flush=True)
    for p in differing[:8]:
        print(f"      {p}")
    return ok


def nulls_checks(from_disk=False):
    res = {}
    for fire in c.FIRES:
        if from_disk:
            new, old = (json.loads((OUT / tag / f"{fire}_nulls.json").read_text()) for tag in ("v3", "v2"))
        else:
            new = r6.run_nulls(OUT / "v3", fire, env=NULLS_ENV, argv_prefix=c.NICE_PREFIX, scenario_root=NEW)
            old = r6.run_nulls(OUT / "v2", fire,
                               env={k: v for k, v in NULLS_ENV.items() if k != "SMC_LADDER_MOISTURE"},
                               argv_prefix=c.NICE_PREFIX, scenario_root=OLD)
        assert new["scenario_format"] == 3 and old["scenario_format"] == 2, fire
        # B2a: everything but the ring block, against E68.
        e68 = stored("exp68_wind_realigned", fire)
        d, only_new, only_old = diff({k: v for k, v in new.items() if k != "forecast_rings"}, e68)
        a = verdict(f"B2a {fire}: re-stamped, no knob = E68 (weather +34 h, wind +1 day)", d, only_new, only_old)
        # B2b: the ring block, against E70.
        e70 = stored("exp70_hot_rim", fire)
        d, only_new, only_old = diff(new["forecast_rings"], e70["forecast_rings"])
        b = verdict(f"B2b {fire}: re-stamped, no knob = E70 (truth lag 34 h), forecast rings", d, only_new, only_old)
        # B3a: the old pack, against E63, on the forecasters both binaries have.
        e63 = stored("exp63_ring_forecaster", fire)
        mine, theirs = arms(old["forecast_rings"]), arms(e63["forecast_rings"])
        shared = sorted(mine.keys() & theirs.keys())
        d = [f"{k}: {p}" for k in shared for p in diff(mine[k], theirs[k])[0]]
        top, _, _ = diff({k: v for k, v in old.items() if k not in ("forecast_rings", "ladder")},
                         {k: v for k, v in e63.items() if k not in ("forecast_rings", "ladder")})
        b3 = verdict(f"B3a {fire}: old pack, no knob = E63 ({len(shared)} forecaster-leads; the nulls' own scores)",
                     d + top)
        res[fire] = {"B2a": a, "B2b": b, "B3a": b3}
    return res


def model_checks():
    jobs = [(fire, NEW, "v3", "exp69_model_wind_realigned") for fire in c.FIRES]
    jobs.append(("Brattain_2020", OLD, "v2", "exp66_model_on_ring_area"))

    def one(job):
        fire, root, tag, ref = job
        r5.run(OUT / tag, fire, "lead3_seed0", MODEL_ENV, 32, "assim", argv_prefix=c.NICE_PREFIX, scenario_root=root)
        new = json.loads((OUT / tag / f"{fire}_lead3_seed0.json").read_text())
        return job, new, stored(ref, fire, "lead3_seed0")

    res = {}
    with ThreadPoolExecutor(2) as pool:
        for (fire, _, tag, ref), new, old in pool.map(one, jobs):
            d, only_new, only_old = diff(new, old)
            key = "B2c" if tag == "v3" else "B3b"
            what = ("re-stamped, no knob = E69 (wind +1 day)" if tag == "v3" else "old pack, no knob = E66")
            res.setdefault(fire, {})[key] = verdict(f"{key} {fire}: the model, seed 0, {what}", d, only_new, only_old)
    return res


def guard_checks():
    """B4: the binary stops, and says why."""
    ok = True

    def refuses(what, argv, env, needle):
        nonlocal ok
        p = subprocess.run(argv, capture_output=True, text=True, env={**os.environ, **env})
        good = p.returncode != 0 and needle in p.stderr
        ok = ok and good
        print(f"  {'refused' if good else 'NOT REFUSED'}: {what}", flush=True)

    with tempfile.TemporaryDirectory(prefix="e77_guard_") as tmp:
        rep = str(Path(tmp) / "r.json")
        base = [str(c.BIN), str(NEW / "Bear_2020"), "0", "nulls", rep]
        for knob, value in (("SMC_WEATHER_SHIFT_H", "34"), ("SMC_WIND_SHIFT_DAYS", "1"), ("SMC_TRUTH_LAG_H", "34")):
            refuses(f"B4 {knob}={value} on a re-stamped scenario", base, {knob: value}, "real clock")
        mixed = Path(tmp) / "Bear_2020"
        mixed.mkdir()
        for f in (NEW / "Bear_2020").iterdir():
            src = OLD / "Bear_2020" / f.name if f.name == "weather.json" else f
            (mixed / f.name).symlink_to(src)
        refuses("B4 a re-stamped scenario beside the old weather.json", [str(c.BIN), str(mixed), "0", "nulls", rep],
                {}, "different t0")
    return ok


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--no-model", action="store_true", help="skip the seven model runs (B2c, B3b)")
    p.add_argument("--nulls-from-disk", action="store_true",
                   help="compare the `nulls` reports an earlier run of this script left, instead of re-making them")
    args = p.parse_args()
    stamp, _ = r7.check_binary_git()
    print(f"binary {stamp}; re-stamped pack {NEW}; old pack {OLD}")
    res = {"binary_git": stamp, "guards": guard_checks(), "fires": nulls_checks(args.nulls_from_disk)}
    if not args.no_model:
        for fire, v in model_checks().items():
            res["fires"][fire].update(v)
    res["all_equal"] = res["guards"] and all(all(v.values()) for v in res["fires"].values())
    (c.EXP / "exp77_restamp_accept.json").write_text(json.dumps(res, indent=1))
    print(f"\nPart B: {'every check passes' if res['all_equal'] else 'NOT all equal'}")
