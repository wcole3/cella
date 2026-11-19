#!/usr/bin/env python
"""E87 (Round 9, DS-018): does the ground ahead say which side burns?
TEST_PLAN v3.25.

Seven tenths of the forecast error is direction (E85), and nothing in the
fire's perimeters says it, in a table or in a learner (E84, E85, E86).
The one large input not yet tried on the hundred fires is the ground:
what is there to burn, what cannot burn, and which way is uphill.

E86's learner and cells (boosted trees; one row per sampled cell outside
the perimeter at a night pass; target "burned by the next night pass";
up to 150 cells per 125 m distance bin per fire-day), with E86's geometry
features less the heading, and beside them the ground under and around
the cell, from LANDFIRE 2016 Remap fuel and canopy and LANDFIRE elevation
on each fire's own grid (`scripts/fetch_feds_fires_ground.py`):

  barriers   share of the cell that cannot burn (water, rock, farmland, town); the same over the 1.1 km square
             around it; the same at five points on the straight line from the nearest moving-edge cell to it
  fuel       share of the cell in each of six fuel groups (grass, grass-shrub, shrub, timber understorey, timber
             litter, slash); canopy cover; share disturbed in the decade before
  terrain    slope; climb from the nearest moving-edge cell to the cell, m; that climb over the distance

The fuel map describes 2016, so the fires of 2016 carry their own scars in it (rule 7; the fetch's report shows
70-94 % of their interiors marked as fresh fire). They are left out: fitted on the 47 fires of 2017-2019, scored
on the 44 of 2020-2021. Arms: geometry only; geometry + all ground (primary); geometry + each of the three
groups. Reference beside them: the table (distance from the moving edge, split by yesterday), counted on the
same 47 fires.

Usage: python exp_r9_e87.py [--check] [--table]
Writes: results/experiments/exp87_ground.json, exp87_cells_{train,test}.npz
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e86 as e86  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp87_ground.json"
GROUND = e72.DATA / "ground"
GEOMETRY = ("d_rim", "d_edge", "run", "surround", "surround_wide", "rim_near")
BARRIERS = ("unburnable", "unburnable_near", "unburnable_between")
FUEL = ("grass", "grass_shrub", "shrub", "timber_under", "timber_litter", "slash", "canopy", "disturbed")
TERRAIN = ("slope", "climb", "grade")
FEATURES = (*GEOMETRY, *BARRIERS, *FUEL, *TERRAIN)
SETS = {"geometry": GEOMETRY, "ground": FEATURES, "barriers": (*GEOMETRY, *BARRIERS), "fuel": (*GEOMETRY, *FUEL),
        "terrain": (*GEOMETRY, *TERRAIN)}
TRAIN_YEARS = (2017, 2018, 2019)
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2
FIRE, DAY, W, Y, BIN, STATE, F0 = e86.FIRE, e86.DAY, e86.W, e86.Y, e86.BIN, e86.STATE, e86.F0


def fire_rows(f, rng):
    """E86's sampled cells for one fire, with the geometry and ground features. Same sampling rule."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    g = np.load(GROUND / f"{f['key']}.npz", allow_pickle=False)
    assert bool(g["prefire"]), f["key"]
    arrival = z["arrival_step"]
    assert g["unburnable"].shape == arrival.shape, f["key"]
    unb = g["unburnable"]
    unb_near = ndimage.uniform_filter(np.nan_to_num(unb, nan=1.0), 9, mode="nearest")
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am])
    h, w = arrival.shape
    rows, days = [], []
    for i, a in enumerate(am):
        if a > last_seen or i + 1 >= len(am):
            break
        base = (arrival >= 0) & (arrival <= a)
        if not base.any():
            continue
        edge, last = e76.rim_of(base, arrival)
        new = base & (arrival >= last - 1)
        rim = edge & new if (edge & new).any() else edge
        out = ~base
        d_rim, (iy, ix) = ndimage.distance_transform_edt(~rim, return_indices=True)
        b = np.clip(np.rint(d_rim).astype(int), 1, e76.DMAX + 1)
        y = (arrival >= 0) & (arrival <= am[i + 1])
        days.append((len(days), float(y[out].sum()), float(y[out & (b > e76.DMAX)].sum())))
        cand = np.flatnonzero(out & (b <= e76.DMAX))
        cb = b.ravel()[cand]
        keep, weight = [], []
        for k in np.unique(cb):
            cells = cand[cb == k]
            take = cells if len(cells) <= e86.SAMPLE else rng.choice(cells, e86.SAMPLE, replace=False)
            keep.append(take)
            weight.append(np.full(len(take), len(cells) / len(take)))
        if not keep:
            continue
        keep, weight = np.concatenate(keep), np.concatenate(weight)
        ky, kx = np.unravel_index(keep, arrival.shape)
        ry, rx = iy[ky, kx], ix[ky, kx]                       # the nearest moving-edge cell
        before = (arrival >= 0) & (arrival <= am[i - 1]) if i > 0 else np.zeros_like(base)
        run = ndimage.distance_transform_edt(~before) if before.any() else np.zeros(base.shape)
        share = lambda mask, size: ndimage.uniform_filter(mask.astype(np.float32), size, mode="constant")  # noqa: E731
        between = np.nanmean([unb[np.clip(np.rint(ry + t * (ky - ry)).astype(int), 0, h - 1),
                                  np.clip(np.rint(rx + t * (kx - rx)).astype(int), 0, w - 1)]
                              for t in (1 / 6, 2 / 6, 3 / 6, 4 / 6, 5 / 6)], axis=0)
        dist_m = d_rim[ky, kx] * e76.BIN_M
        climb = g["elev_m"][ky, kx] - g["elev_m"][ry, rx]
        state = 0 if i == 0 else 1 + int(area[i] - area[i - 1] >= e73.GROWS)
        feats = np.column_stack([
            dist_m, ndimage.distance_transform_edt(~edge)[ky, kx] * e76.BIN_M, run[ry, rx] * e76.BIN_M,
            share(base, 9)[ky, kx], share(base, 33)[ky, kx], share(rim, 9)[ky, kx],
            unb[ky, kx], unb_near[ky, kx], between,
            *[g["fuel_share"][j][ky, kx] for j in range(6)], g["canopy_cover"][ky, kx], g["disturbed"][ky, kx],
            g["slope_deg"][ky, kx], climb, climb / np.maximum(dist_m, e76.BIN_M)])
        rows.append(np.column_stack([np.full(len(keep), len(days) - 1), weight, y.ravel()[keep], b.ravel()[keep],
                                     np.full(len(keep), state), feats]))
    if not rows:
        return np.zeros((0, 5 + len(FEATURES))), np.zeros((0, 3))
    return np.vstack(rows), np.array(days)


def build(fires, tag, rng):
    path = c.EXP / f"exp87_cells_{tag}.npz"
    if path.exists():
        z = np.load(path)
        return z["rows"], z["days"]
    rows, days = [], []
    for j, f in enumerate(fires):
        r, d = fire_rows(f, rng)
        rows.append(np.column_stack([np.full(len(r), j), r]))
        days.append(np.column_stack([np.full(len(d), j), d]))
        print(f"{tag} {f['key']:12s} {len(r):8d} cells", flush=True)
    rows, days = np.vstack(rows).astype(np.float32), np.vstack(days)
    np.savez_compressed(path, rows=rows, days=days)
    return rows, days


def run(check=False):
    from sklearn.ensemble import HistGradientBoostingClassifier
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    rng = np.random.default_rng(0)
    tr, tr_days = build(train, "train", rng)
    te, te_days = build(test, "test", rng)
    if check:
        nan = {k: float(np.isnan(tr[:, F0 + i]).mean()) for i, k in enumerate(FEATURES)}
        print(f"training: {len(tr)} sampled cells on {len(tr_days)} fire-days of {len(train)} fires; test: {len(te)} "
              f"cells on {len(te_days)} fire-days of {len(test)} fires; features {len(FEATURES)}; share of training "
              f"cells with no value, largest: {max(nan, key=nan.get)} {max(nan.values()):.3%}")
        return None
    n, t = np.zeros((3, D)), np.zeros((3, D))
    for s in (1, 2):
        m = tr[:, STATE] == s
        n[s] = np.bincount(tr[m, BIN].astype(int), weights=tr[m, W], minlength=D)
        t[s] = np.bincount(tr[m, BIN].astype(int), weights=tr[m, W] * tr[m, Y], minlength=D)
    n[0], t[0] = (np.bincount(tr[:, BIN].astype(int), weights=tr[:, W] * k, minlength=D) for k in (1, tr[:, Y]))
    table = np.where(n > 0, t / np.maximum(n, 1), 0.0)
    ref = e86.skills(te, te_days, table[te[:, STATE].astype(int), te[:, BIN].astype(int)])
    res = {"cells": {"train": len(tr), "test": len(te)}, "fires": {str(k): {"table": v} for k, v in ref.items()},
           "keys": [f["key"] for f in test], "importance": {}}
    for name, feats in SETS.items():
        cols = [F0 + FEATURES.index(k) for k in feats]
        m = HistGradientBoostingClassifier(random_state=0).fit(tr[:, cols], tr[:, Y] > 0, sample_weight=tr[:, W])
        for k, v in e86.skills(te, te_days, m.predict_proba(te[:, cols])[:, 1]).items():
            res["fires"][str(k)][name] = v
        print(f"fitted {name}", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = {"table": "Reference table, counted on the same 47 fires", "geometry": "Trees, geometry only",
         "ground": "Trees, geometry + all the ground (primary)", "barriers": "Trees, geometry + barriers",
         "fuel": "Trees, geometry + fuel", "terrain": "Trees, geometry + terrain"}


def tables(res):
    fires = res["fires"]
    base = np.array([v["geometry"] for v in fires.values()])
    ref = np.array([v["table"] for v in fires.values()])
    print(f"\nBrier skill against \"no growth\", one day ahead, on the {len(fires)} fires of 2020-2021\n")
    print("| Forecaster | Median skill (quartiles) | Above the geometry-only trees on | Median gain over them "
          "(quartiles) | Above the table on | Median gain over the table | Gate |")
    print("|---|---|---|---|---|---|---|")
    for name, label in LABEL.items():
        x = np.array([v[name] for v in fires.values()])
        q = np.percentile(x, [25, 50, 75])
        over_table = "" if name == "table" else f"{(x > ref).sum()} of {len(x)} | {np.median(x - ref):+.4f}"
        if name in ("table", "geometry"):
            print(f"| {label} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | | {over_table or ' | '} | |")
            continue
        g = np.percentile(x - base, [25, 50, 75])
        ok = ((x - base) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
        print(f"| {label} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {((x - base) > 0).sum()} of {len(x)} "
              f"| {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {over_table} "
              f"| {('passes' if ok else 'fails') if name == 'ground' else ''} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="build the sampled cells and print their counts (no fit)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run(args.check)
        if r:
            tables(r)
