#!/usr/bin/env python
"""E57 (Round 8, DS-029): does yesterday's growth say where today's goes?
TEST_PLAN v2.8.

Two parts, both from past observations only.

Part 1, the ladder (`--stage ladder`). `wildfire_smc ... nulls` on all
six fires of the `prefire_lf2016` variant; the report's `ladder` block
now holds three active-perimeter rungs (`active_half`, `active`,
`active_3`; see `ladder.rs`): a barrier ring in which each perimeter
cell starts late by alpha times its distance, through the burn, to the
cells that burned in the previous window. Compared with the `barrier`
rung in the same form. Gate (lagged form): pooled tolerant F1 on new
fire, bar 0.05; growth IoU beside it, bar 0.02. The hourly weather
rungs are switched off (`SMC_LADDER_HOURLY=0`); every rung E55 ran is
checked to reproduce exactly.

Part 2, the direction count (`--stage direction`). No forecaster. For
every observation window with at least 200 new cells (18 ha):

- the net direction of growth: the mean, over new cells, of the vector
  from the nearest cell of the previous perimeter to the new cell; and
  how one-sided the growth was (length of that mean over the mean
  length, 0 for an even ring, 1 for one direction);
- its cosine with the previous window's growth direction, with the
  HRRR day vector-mean wind, the HRRR wind at the window's windiest
  hour, and the scenario's ERA5 wind (all as directions blown toward);
- the share of new cells whose nearest previous-perimeter cell burned in
  the window before ("starts from yesterday's new fire"), beside the
  same share for an equal-area ring around the previous perimeter;
- the share of new cells higher than the perimeter cell they are
  nearest to, beside the same share for the ring.

`--table` prints the tables from the results on disk and launches nothing.

Usage: python exp_r8_e57.py [--stage ladder|direction|all] [--table]
Writes: results/experiments/exp57_active_ladder.json (raw reports under exp57_active_ladder/),
        results/experiments/exp57_direction.json
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_common as r6  # noqa: E402
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp57_active_ladder.json"
OUT_DIRECTION = "exp57_direction.json"
VARIANT = "prefire_lf2016"
ACTIVE = ["active_half", "active", "active_3"]
SHOWN = ["barrier"] + ACTIVE
SUFFIX = {"ignition": "", "lagged": "_lagged", "continuous": "_continuous"}
TIE = dict(r7._E33_FALLBACK)
NOT_PREFIRE = {"Chimney_2016"}
F1_BAR, IOU_BAR = 0.05, 0.02
MIN_NEW = 200
REFERENCES = [("previous", "the previous window's growth"), ("hrrr_day", "HRRR day vector-mean wind"),
              ("hrrr_peak", "HRRR wind, windiest hour"), ("era5", "ERA5 day wind")]


def tie_bar(fire):
    return max(TIE[fire][1], 0.010)


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def verdict(delta, bar):
    return "tie" if abs(delta) < bar else ("above" if delta > 0 else "below")


def run_ladder():
    r7.check_binary_git()
    e55 = {(r["fire"], r["rung"], r["form"]): r for r in json.loads((c.EXP / "exp55_ros_ladder.json").read_text())
           if r["moisture"] == "d2l2"}
    rows = []
    for fire in c.FIRES:
        rep = r6.run_nulls(c.EXP / "exp57_active_ladder", fire,
                           env={"SMC_LADDER_MOISTURE": "d2l2", "SMC_LADDER_HOURLY": "0"},
                           argv_prefix=c.NICE_PREFIX, scenario_root=c.scenario_root(VARIANT))
        growth = {a["arm"]: a for a in rep["ladder"]["growth"]["arms"]}
        seen = set()
        for arm in rep["ladder"]["arms"]:
            g = growth[arm["rung"] + SUFFIX[arm["form"]]]
            row = {"fire": fire, "binary_git": rep["binary_git"], "rung": arm["rung"], "form": arm["form"],
                   "mean_iou": arm["mean_iou"], "growth_iou": g["pooled_iou"], "growth_f1_tol": g["pooled_f1_tol"]}
            old = e55.get((fire, arm["rung"], arm["form"]))
            if old is not None:
                for k in ("mean_iou", "growth_iou", "growth_f1_tol"):
                    assert row[k] == old[k], f"{fire} {arm['rung']} {arm['form']} {k}: {row[k]} is not E55's {old[k]}"
            seen.add(arm["rung"])
            rows.append(row)
        assert set(ACTIVE) <= seen, f"{fire}: active rungs did not run"
    (c.EXP / OUT).write_text(json.dumps(rows, indent=1))
    print("every rung E55 ran is reproduced exactly")
    return rows


def ladder_tables(rows):
    cell = {(r["fire"], r["rung"], r["form"]): r for r in rows}
    views = (("lagged", "growth_f1_tol", "pooled tolerant F1 on new fire, lagged (the gate)", lambda f: F1_BAR),
             ("lagged", "growth_iou", "pooled growth IoU, lagged", lambda f: IOU_BAR),
             ("ignition", "mean_iou", "mean cumulative IoU, from the ignition (clock restarted each window)", tie_bar))
    for form, field, title, bar in views:
        print(f"\n{title}: difference from `barrier`\n")
        print("| Fire | barrier | " + " | ".join(ACTIVE) + " |")
        print("|---|" + "---|" * (len(ACTIVE) + 1))
        wins = {r: 0 for r in ACTIVE}
        losses = {r: 0 for r in ACTIVE}
        for fire in c.FIRES:
            base = cell[(fire, "barrier", form)][field]
            out = []
            for rung in ACTIVE:
                d = cell[(fire, rung, form)][field] - base
                v = verdict(d, bar(fire))
                out.append(f"{d:+.3f} {v}")
                if fire not in NOT_PREFIRE:
                    wins[rung] += v == "above"
                    losses[rung] += v == "below"
            print(f"| {name(fire)} | {base:.3f} | " + " | ".join(out) + " |")
        print("| pre-fire fires above / below | | " + " | ".join(f"{wins[r]} / {losses[r]}" for r in ACTIVE) + " |")
    matched = c.EXP / "exp54_area_matched.json"
    if matched.exists():
        import statistics
        e54 = [r for r in json.loads(matched.read_text()) if r["config"].startswith("prefire_")]
        mine = {f: [r for r in e54 if r["fire"] == f] for f in c.FIRES}
        print("\n" + c.published_block([
            ("Ours, pre-fire fuels (one day ahead, learning as it goes)",
             {f: statistics.mean(r["mean_consensus_iou"] for r in mine[f]) for f in c.FIRES}),
            ("Circle (no model, handed the observed area)", {f: mine[f][0]["mean_radial_iou"] for f in c.FIRES}),
            ("Barrier ring (no model, handed the observed area, clock restarted daily)",
             {f: cell[(f, "barrier", "ignition")]["mean_iou"] for f in c.FIRES}),
            ("Ring grown from its own last growth, `active` (same)",
             {f: cell[(f, "active", "ignition")]["mean_iou"] for f in c.FIRES}),
        ]))


def unit(v):
    n = math.hypot(*v)
    return (v[0] / n, v[1] / n) if n > 0 else None


def toward(from_deg):
    """Compass bearing the wind blows from -> the grid unit vector it blows toward (+x east, +y south)."""
    rad = math.radians(from_deg)
    return (-math.sin(rad), math.cos(rad))


def direction_rows(fire):
    root = c.scenario_root(VARIANT) / fire
    scenario = json.loads((root / "scenario.json").read_text())
    truth = json.loads((root / "truth.json").read_text())
    wx = json.loads((root / "weather.json").read_text())
    w, h = scenario["grid"]["width"], scenario["grid"]["height"]
    arrival = np.array(truth["arrival_hours"], dtype=np.float64).reshape(h, w)
    config = json.loads((root / "config.json").read_text())
    elev = np.array(config["model"]["wildfire"]["env"]["elevation"], dtype=np.float32).reshape(h, w)
    hour_row = {int(x): i for i, x in enumerate(wx["hours"])}
    era5 = {e["hours"]: e for e in scenario["wind"]}
    obs = truth["observed_at"]
    rows, previous, before_prev = [], None, None
    for t0, t1 in zip(obs, obs[1:]):
        prev = (arrival >= 0) & (arrival <= t0)
        new = (arrival > t0) & (arrival <= t1)
        n_new = int(new.sum())
        # The cells that burned in the window before this one (the last window that grew).
        recent = prev & ~before_prev if before_prev is not None and (prev & ~before_prev).any() else None
        if recent is not None:
            last_recent = recent
        elif before_prev is None:
            last_recent = prev
        before_prev = prev
        if n_new < MIN_NEW or not prev.any():
            continue
        dist, (iy, ix) = ndimage.distance_transform_edt(~prev, return_indices=True)
        ys, xs = np.nonzero(new)
        vx, vy = xs - ix[ys, xs], ys - iy[ys, xs]
        net = (float(vx.mean()), float(vy.mean()))
        sided = math.hypot(*net) / float(np.hypot(vx, vy).mean())
        g = unit(net)
        # An equal-area ring around the previous perimeter, for reference.
        outside = np.where(prev, np.inf, dist).ravel()
        ring = np.zeros(w * h, dtype=bool)
        ring[np.argpartition(outside, n_new)[:n_new]] = True
        ring = ring.reshape(h, w)
        ry, rx = np.nonzero(ring)

        def shares(yy, xx):
            near_y, near_x = iy[yy, xx], ix[yy, xx]
            return (float(last_recent[near_y, near_x].mean()),
                    float((elev[yy, xx] > elev[near_y, near_x]).mean()))

        from_recent, uphill = shares(ys, xs)
        ring_recent, ring_uphill = shares(ry, rx)
        idx = [hour_row[x] for x in range(int(t0), int(t1))]
        m = wx["mean"]
        vecs = [tuple(m["speed_ms"][i] * k for k in toward(m["from_deg"][i])) for i in idx]
        day = unit((sum(v[0] for v in vecs), sum(v[1] for v in vecs)))
        peak = toward(m["from_deg"][max(idx, key=lambda i: m["speed_ms"][i])])
        refs = {"previous": previous, "hrrr_day": day, "hrrr_peak": peak,
                "era5": toward(era5[t0]["from_deg"]) if t0 in era5 else None}
        rows.append({"fire": fire, "from_h": t0, "to_h": t1, "new_cells": n_new, "one_sided": sided,
                     "from_recent": from_recent, "ring_from_recent": ring_recent,
                     "uphill": uphill, "ring_uphill": ring_uphill,
                     **{f"cos_{k}": (None if v is None or g is None else g[0] * v[0] + g[1] * v[1])
                        for k, v in refs.items()}})
        previous = g
    return rows


def direction_tables(rows):
    print("\nGrowth direction against candidate predictors. Cosine: 1 = same direction, 0 = at right angles, "
          "-1 = opposite; weighted by new cells x one-sidedness. In brackets: windows within 45 degrees / windows.\n")
    print("| Fire | Windows | One-sidedness, median | " + " | ".join(label for _, label in REFERENCES) + " |")
    print("|---|---|---|" + "---|" * len(REFERENCES))
    for fire in c.FIRES:
        mine = [r for r in rows if r["fire"] == fire]
        out = []
        for key, _ in REFERENCES:
            use = [r for r in mine if r[f"cos_{key}"] is not None]
            wsum = sum(r["new_cells"] * r["one_sided"] for r in use)
            mean = sum(r["new_cells"] * r["one_sided"] * r[f"cos_{key}"] for r in use) / wsum if wsum else float("nan")
            near = sum(r[f"cos_{key}"] > math.cos(math.radians(45)) for r in use)
            out.append(f"{mean:+.2f} ({near}/{len(use)})")
        sided = sorted(r["one_sided"] for r in mine)
        print(f"| {name(fire)} | {len(mine)} | {sided[len(sided) // 2]:.2f} | " + " | ".join(out) + " |")
    print("\nWhere new fire starts from, and whether it is uphill. Shares of new cells, pooled over windows; "
          "the same for an equal-area ring around the previous perimeter.\n")
    print("| Fire | New fire nearest to yesterday's new fire | Ring | New fire higher than the perimeter it is "
          "nearest to | Ring |")
    print("|---|---|---|---|---|")
    for fire in c.FIRES:
        mine = [r for r in rows if r["fire"] == fire]
        n = sum(r["new_cells"] for r in mine)
        pooled = {k: sum(r[k] * r["new_cells"] for r in mine) / n
                  for k in ("from_recent", "ring_from_recent", "uphill", "ring_uphill")}
        print(f"| {name(fire)} | {100 * pooled['from_recent']:.0f} % | {100 * pooled['ring_from_recent']:.0f} % "
              f"| {100 * pooled['uphill']:.0f} % | {100 * pooled['ring_uphill']:.0f} % |")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--stage", choices=["ladder", "direction", "all"], default="all")
    p.add_argument("--table", action="store_true", help="print tables from the results on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        print(f"[dry-run] nulls mode on {len(c.FIRES)} fires, variant {VARIANT}; direction count on the same")
        sys.exit(0)
    if args.stage in ("ladder", "all"):
        ladder_tables(json.loads((c.EXP / OUT).read_text()) if args.table else run_ladder())
    if args.stage in ("direction", "all"):
        if args.table:
            rows = json.loads((c.EXP / OUT_DIRECTION).read_text())
        else:
            rows = [r for fire in c.FIRES for r in direction_rows(fire)]
            (c.EXP / OUT_DIRECTION).write_text(json.dumps(rows, indent=1))
        direction_tables(rows)
