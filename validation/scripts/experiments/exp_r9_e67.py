#!/usr/bin/env python
"""E67 (Round 9): the truth's day labels run early. Does fire weather
predict growth once the two are lined up? TEST_PLAN v3.4.

Part 1, an audit (not pre-registered; no model, no weather): our truth
puts a mask at 00:00 UTC of each date. The FEDS product (`feds.json`,
written by `scripts/fetch_feds.py`) carries the real time of every
satellite pass. Per cell burned in both, how much later does FEDS first
see it than our truth says?

Part 2, pre-registered: E65 again, unchanged except that the weather of
window (obs k-1, obs k] is read from (obs k-1 + 34 h, obs k + 34 h]: the
shift the audit found. Same rows, same forecasters, same gate. Shifts of
0, 12, 24 and 48 h are printed beside it on the same rows (those with
weather at every shift) and are not the gate.

Usage: python exp_r9_e67.py [--audit]
Writes: results/experiments/exp67_weather_realigned.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e65 as e65  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp67_weather_realigned.json"
SHIFT = 34.0
SHIFTS = (0.0, 12.0, 24.0, SHIFT, 48.0)
EXPECTED_SIGN = {"wind": 1, "gust": 1, "vpd": 1, "rh": -1, "hdw": 1, "fm1": -1, "erc": 1, "fm100": -1}


def audit():
    """Per fire: FEDS's first sight of a cell minus our truth's arrival label, over cells burned in both
    after t0; and the share of our growth our truth dates before FEDS's first detection of the fire."""
    out = {}
    for fire in c.FIRES:
        root = c.scenario_root(r9.VARIANT) / fire
        ours = np.array(json.loads((root / "truth.json").read_text())["arrival_hours"])
        feds = json.loads((root / "feds.json").read_text())
        theirs = np.array(feds["arrival_hours"])
        both = (ours > 0) & (theirs > 0)
        lag = theirs[both] - ours[both]
        first = min(s["hours"] for s in feds["steps"] if s["area_km2_in_grid"] > 0)
        out[fire] = {"cells": int(both.sum()), "median_h": float(np.median(lag)),
                     "q25_h": float(np.percentile(lag, 25)), "q75_h": float(np.percentile(lag, 75)),
                     "share_feds_later": float((lag > 0).mean()), "feds_first_fire_h": float(first),
                     "our_km2_before_feds_first": float(((ours >= 0) & (ours <= first)).sum() * 900 / 1e6),
                     "feds_object": feds["feds_fire_ids"]}
    return out


def audit_table(a):
    print("\nHow much later FEDS first sees a cell than our truth dates it (cells burned in both after t0; FEDS "
          "times are the real UTC of the satellite pass)\n")
    print("| Fire | Cells | Median, h | Middle half, h | Share seen later by FEDS | FEDS's first fire in the grid, "
          "h after our t0 | Area our truth has burned by then, km2 |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        x = a[fire]
        print(f"| {r9.name(fire)} | {x['cells']} | {x['median_h']:+.1f} | {x['q25_h']:+.1f} to {x['q75_h']:+.1f} "
              f"| {x['share_feds_later']:.0%} | {x['feds_first_fire_h']:+.1f} | {x['our_km2_before_feds_first']:.1f} |")


def common_rows(tables):
    """Per fire, each shift's table cut to the issue indices present at every shift."""
    out = {s: {} for s in SHIFTS}
    for fire in c.FIRES:
        keep = set.intersection(*[set(tables[s][fire][:, 0]) for s in SHIFTS])
        for s in SHIFTS:
            t = tables[s][fire]
            out[s][fire] = t[np.isin(t[:, 0], sorted(keep))]
    return out


def score(tables):
    pooled = np.vstack(list(tables.values()))
    rho = {f: float(spearmanr(pooled[:, 3 + i], pooled[:, 1])[0]) for i, f in enumerate(e65.FEATURES)}
    models, alpha = e65.forecasters(tables, e65.CAL)
    hold = {fire: {name: float(np.abs(tables[fire][:, 1] - g(tables[fire])).mean()) for name, g in models.items()}
            for fire in c.HOLDOUT}
    lofo = {}
    for fire in c.FIRES:
        m, _ = e65.forecasters(tables, [f for f in c.FIRES if f != fire])
        lofo[fire] = {name: float(np.abs(tables[fire][:, 1] - g(tables[fire])).mean()) for name, g in m.items()}
    per_fire = {f: {fire: float(spearmanr(t[:, 3 + i], t[:, 1])[0]) for fire, t in tables.items()}
                for i, f in enumerate(e65.FEATURES)}
    return {"rows": {f: len(t) for f, t in tables.items()}, "spearman_pooled": rho, "spearman_fire": per_fire,
            "holdout": hold, "lofo": lofo, "alpha": alpha}


def run():
    tables = common_rows({s: {f: e65.table(f, s) for f in c.FIRES} for s in SHIFTS})
    res = {"audit": audit(), "shift": {str(s): score(tables[s]) for s in SHIFTS}}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables_out(res):
    audit_table(res["audit"])
    sh = res["shift"]
    rows = sh[str(SHIFT)]["rows"]
    print(f"\nRows: " + ", ".join(f"{r9.name(f)} {n}" for f, n in rows.items()) + " (pairs of windows with weather "
          "at every shift)")
    print("\nPooled rank correlation of each weather change with the change in growth, by how many hours later the "
          "weather is read; the expected sign in brackets\n")
    print("| Predictor | " + " | ".join(f"+{s:g} h" + (" (the gate)" if s == SHIFT else "") for s in SHIFTS) + " |")
    print("|---|" + "---|" * len(SHIFTS))
    for f in e65.FEATURES:
        sign = "+" if EXPECTED_SIGN[f] > 0 else "−"
        print(f"| {f} ({sign}) | " + " | ".join(f"{sh[str(s)]['spearman_pooled'][f]:+.2f}" for s in SHIFTS) + " |")
    print("| expected signs, of eight | " + " | ".join(
        str(sum(1 for f in e65.FEATURES if sh[str(s)]["spearman_pooled"][f] * EXPECTED_SIGN[f] > 0))
        for s in SHIFTS) + " |")
    print(f"\nPer fire at +{SHIFT:g} h: rank correlation of each weather change with the change in growth\n")
    print("| Predictor | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
    print("|---|" + "---|" * len(c.FIRES))
    for f in e65.FEATURES:
        print(f"| {f} | " + " | ".join(f"{sh[str(SHIFT)]['spearman_fire'][f][fire]:+.2f}" for fire in c.FIRES) + " |")
    names = ["same as yesterday", "drift", "momentum", *e65.FEATURES, "ridge"]
    for fire in c.HOLDOUT:
        print(f"\n{r9.name(fire)}, fitted on the four calibration fires: mean |ln(forecast growth / observed "
              "growth)|, by shift\n")
        print("| Forecaster | " + " | ".join(f"+{s:g} h" for s in SHIFTS) + " |")
        print("|---|" + "---|" * len(SHIFTS))
        for n in names:
            print(f"| {n} | " + " | ".join(f"{sh[str(s)]['holdout'][fire][n]:.3f}" for s in SHIFTS) + " |")
    print(f"\nLeave one fire out at +{SHIFT:g} h, all six (descriptive)\n")
    print("| Forecaster | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
    print("|---|" + "---|" * len(c.FIRES))
    for n in ("same as yesterday", "drift", "hdw", "wind", "ridge"):
        print(f"| {n} | " + " | ".join(f"{sh[str(SHIFT)]['lofo'][f][n]:.3f}" for f in c.FIRES) + " |")
    print(f"\nThe gate at +{SHIFT:g} h: on each holdout fire the ridge's error at least {e65.GATE_GAIN:.0%} below "
          "\"same as yesterday\" and below \"drift\"\n")
    print("| Fire | Same as yesterday | Drift | Ridge | Ridge against same as yesterday | Passes |")
    print("|---|---|---|---|---|---|")
    for fire in c.HOLDOUT:
        h = sh[str(SHIFT)]["holdout"][fire]
        gain = 1 - h["ridge"] / h["same as yesterday"]
        ok = gain >= e65.GATE_GAIN and h["ridge"] < h["drift"]
        print(f"| {r9.name(fire)} | {h['same as yesterday']:.3f} | {h['drift']:.3f} | {h['ridge']:.3f} "
              f"| {-gain:+.1%} | {'yes' if ok else 'no'} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--audit", action="store_true", help="print the timing audit only (no weather is read)")
    args = p.parse_args()
    if args.audit:
        audit_table(audit())
    else:
        tables_out(run())
