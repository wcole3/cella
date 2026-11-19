#!/usr/bin/env python
"""Does a day's growth point down the wind, on the old clock and the right
one? (Round 9, after E67 and E68; a direction count from masks and
weather, no forecaster, not a gated experiment.)

E57 counted, per observation window with at least 200 new cells, the
cosine between the net direction of new fire and the window's wind, and
found growth following the wind on one fire of six. That count read the
wind of the wrong day (E67). Here the same count (E57's own growth
direction and weighting, `exp_r8_e57.direction_rows`) is repeated with
the wind read later:

  hrrr_day   HRRR vector-mean wind over the window, read +0, +24, +34, +48 h
  hrrr_pm    the same over the afternoon and evening only (19:00-03:00 UTC,
             noon to 8 pm Pacific) of the burning day at +34 h
  era5       the scenario's daily wind, the window's own entry and the next
             one and two days' entries

Cosine: 1 = growth straight downwind, 0 = across, -1 = upwind. Weighted
by new cells x one-sidedness, as E57. In brackets: windows within 45
degrees / windows.

Usage: python diag_r9_growth_vs_wind.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r8_e57 as e57  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

HRRR_SHIFTS = (0, 24, 34, 48)
ERA5_DAYS = (0, 1, 2)


def winds(fire):
    """Per window start hour: the candidate wind directions (unit vectors blown toward)."""
    r9.old_clock_only()
    root = c.scenario_root(r9.VARIANT) / fire
    wx = json.loads((root / "weather.json").read_text())
    scenario = json.loads((root / "scenario.json").read_text())
    obs = json.loads((root / "truth.json").read_text())["observed_at"]
    row = {int(x): i for i, x in enumerate(wx["hours"])}
    m = wx["mean"]
    entries = scenario["wind"]
    at = {e["hours"]: i for i, e in enumerate(entries)}

    def mean_dir(hours):
        idx = [row[x] for x in hours if x in row]
        if not idx:
            return None
        vecs = [tuple(m["speed_ms"][i] * k for k in e57.toward(m["from_deg"][i])) for i in idx]
        return e57.unit((sum(v[0] for v in vecs), sum(v[1] for v in vecs)))

    out = {}
    for t0, t1 in zip(obs, obs[1:]):
        t0i, t1i = int(t0), int(t1)
        refs = {f"hrrr_day+{s}": mean_dir(range(t0i + s, t1i + s)) for s in HRRR_SHIFTS}
        # Afternoon and evening of the burning day: the window at +34 h starts near 10:00 UTC,
        # so 19:00-03:00 UTC is hours 9 to 17 of each of its days.
        pm = [t0i + 34 + 24 * d + k for d in range(max(1, (t1i - t0i) // 24)) for k in range(9, 17)]
        refs["hrrr_pm+34"] = mean_dir(pm)
        for d in ERA5_DAYS:
            i = at.get(t0)
            refs[f"era5+{d}d"] = (e57.toward(entries[i + d]["from_deg"])
                                  if i is not None and i + d < len(entries) else None)
        out[t0] = refs
    return out


def growth_rows(fire):
    """Per window with at least E57's minimum of new cells: the net direction of new fire, as E57 measures it
    (each new cell's offset from the nearest cell of the previous mask, averaged)."""
    root = c.scenario_root(r9.VARIANT) / fire
    grid = json.loads((root / "scenario.json").read_text())["grid"]
    truth = json.loads((root / "truth.json").read_text())
    arrival = np.array(truth["arrival_hours"], dtype=np.float64).reshape(grid["height"], grid["width"])
    rows, obs = [], truth["observed_at"]
    for t0, t1 in zip(obs, obs[1:]):
        prev = (arrival >= 0) & (arrival <= t0)
        new = (arrival > t0) & (arrival <= t1)
        if int(new.sum()) < e57.MIN_NEW or not prev.any():
            continue
        _, (iy, ix) = ndimage.distance_transform_edt(~prev, return_indices=True)
        ys, xs = np.nonzero(new)
        vx, vy = xs - ix[ys, xs], ys - iy[ys, xs]
        net = (float(vx.mean()), float(vy.mean()))
        rows.append({"from_h": t0, "new_cells": int(new.sum()), "growth_dir": e57.unit(net),
                     "one_sided": math.hypot(*net) / float(np.hypot(vx, vy).mean())})
    return rows


if __name__ == "__main__":
    keys = [f"hrrr_day+{s}" for s in HRRR_SHIFTS] + ["hrrr_pm+34"] + [f"era5+{d}d" for d in ERA5_DAYS]
    titles = ["HRRR day wind, old clock", "HRRR, +24 h", "HRRR, +34 h", "HRRR, +48 h",
              "HRRR, afternoon of the burning day", "Daily wind, old clock", "Daily wind, next day's",
              "Daily wind, two days on"]
    print("| Fire | Windows | " + " | ".join(titles) + " |")
    print("|---|---|" + "---|" * len(keys))
    for fire in c.FIRES:
        ref = winds(fire)
        rows = growth_rows(fire)
        # The old-clock columns must be E57's own numbers.
        for mine, theirs in zip(rows, e57.direction_rows(fire), strict=True):
            g, v = mine["growth_dir"], ref[mine["from_h"]]["hrrr_day+0"]
            assert mine["from_h"] == theirs["from_h"] and mine["new_cells"] == theirs["new_cells"], fire
            assert abs(g[0] * v[0] + g[1] * v[1] - theirs["cos_hrrr_day"]) < 1e-9, fire
        cells = []
        for key in keys:
            use = []
            for r in rows:
                g = r.get("growth_dir")
                v = ref[r["from_h"]][key]
                if g is not None and v is not None:
                    use.append((r["new_cells"] * r["one_sided"], g[0] * v[0] + g[1] * v[1]))
            wsum = sum(w for w, _ in use)
            mean = sum(w * cos for w, cos in use) / wsum if wsum else float("nan")
            near = sum(cos > math.cos(math.radians(45)) for _, cos in use)
            cells.append(f"{mean:+.2f} ({near}/{len(use)})")
        print(f"| {r9.name(fire)} | {len(rows)} | " + " | ".join(cells) + " |")
