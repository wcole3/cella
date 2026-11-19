#!/usr/bin/env python
"""E86 (Round 9, DS-018): a forecaster learned from the fires themselves,
perimeters only. TEST_PLAN v3.24.

Three single facts added to the distance table one at a time have each
gained under 0.003 of Brier skill (E75's weather split, E84, E85). Before
anything from outside the perimeters is brought in, the fair last word on
the perimeters alone: every fact tried so far, and the fire's heading,
given together to a learner that can combine them.

One row per sampled cell outside the perimeter at a night pass. Target:
burned by the next night pass. Features, all from the fire's perimeters
up to the forecast:

  d_rim        distance from the edge that moved in the last day, m
  d_edge       distance from the whole perimeter, m
  run          how far the nearest stretch of the moving edge ran the day before, m (E84)
  surround     share of the 1.1 km square around the cell already burned (E85); the same for a 4.1 km square
  rim_near     share of the 1.1 km square that is moving edge (E85)
  ahead        cosine of the angle between "nearest moving-edge cell to this cell" and the fire's heading (from
               the centre of what had burned a day before to the centre of what burned since); 0 with no heading
  growth       ln(1 + cells grown) in each of the last three days; the fire's ln area; its age in days

Learner: boosted trees (scikit-learn HistGradientBoosting, defaults, seed 0), fitted on cells of the 56 FEDS
fires of 2016-2019, scored on the 44 of 2020-2021, one day ahead. Reference: E83's table (distance from the
moving edge, split by whether the fire grew the day before), scored on the same cells.

Cells are sampled, not all used: per fire-day, up to SAMPLE cells in each 125 m distance bin out to 10 km, each
weighted by the number of cells it stands for (cells beyond 10 km get probability zero from both forecasters and
are counted exactly). The table's skill on the sample is printed beside its exact skill from E83 as a check of
the sampling.

`--features NAME,...` restricts the learner to some features (for the ablations in the plan).

Usage: python exp_r9_e86.py [--check] [--table]
Writes: results/experiments/exp86_learned_perimeter.json, exp86_cells_{train,test}.npz (the sampled rows)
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
import r8_common as c  # noqa: E402

OUT = "exp86_learned_perimeter.json"
SAMPLE = 150
FEATURES = ("d_rim", "d_edge", "run", "surround", "surround_wide", "rim_near", "ahead", "g1", "g2", "g3", "area", "age")
SETS = {"all": FEATURES,
        "distance": ("d_rim", "g1"),                              # what the reference table knows
        "no_heading": tuple(f for f in FEATURES if f != "ahead"),
        "geometry_only": ("d_rim", "d_edge", "run", "surround", "surround_wide", "rim_near", "ahead")}
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2


def fire_rows(f, rng):
    """Sampled cells of one fire: per night pass, [fire-day id, weight, burned, distance bin, state, features...],
    and per fire-day the exact count of cells that burned (the "no growth" error)."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am])
    yy, xx = np.mgrid[:arrival.shape[0], :arrival.shape[1]]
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
        # cells that burned, and those of them beyond the tables' reach: every forecaster here gives them zero
        days.append((len(days), float(y[out].sum()), float(y[out & (b > e76.DMAX)].sum())))
        # the sample: up to SAMPLE cells per distance bin within reach, weighted by what they stand for
        cand = np.flatnonzero(out & (b <= e76.DMAX))
        cb = b.ravel()[cand]
        keep, weight = [], []
        for k in np.unique(cb):
            cells = cand[cb == k]
            take = cells if len(cells) <= SAMPLE else rng.choice(cells, SAMPLE, replace=False)
            keep.append(take)
            weight.append(np.full(len(take), len(cells) / len(take)))
        if not keep:
            continue
        keep, weight = np.concatenate(keep), np.concatenate(weight)
        ky, kx = np.unravel_index(keep, arrival.shape)
        before = (arrival >= 0) & (arrival <= am[i - 1]) if i > 0 else np.zeros_like(base)
        run = ndimage.distance_transform_edt(~before) if before.any() else np.zeros(base.shape)
        share = lambda mask, size: ndimage.uniform_filter(mask.astype(np.float32), size, mode="constant")  # noqa: E731
        # heading: from the centre of what had burned a day before to the centre of what burned since
        ahead = np.zeros(len(keep))
        grown = base & ~before
        if before.any() and grown.any():
            hy, hx = yy[grown].mean() - yy[before].mean(), xx[grown].mean() - xx[before].mean()
            norm = np.hypot(hy, hx)
            if norm > 0:
                vy, vx = ky - iy[ky, kx], kx - ix[ky, kx]
                ahead = (vy * hy + vx * hx) / (np.maximum(np.hypot(vy, vx), 1e-9) * norm)
        g = [np.log1p(max(area[i - j] - area[i - j - 1], 0)) if i - j - 1 >= 0 else 0.0 for j in range(3)]
        state = 0 if i == 0 else 1 + int(area[i] - area[i - 1] >= e73.GROWS)
        feats = np.column_stack([
            d_rim[ky, kx] * e76.BIN_M, ndimage.distance_transform_edt(~edge)[ky, kx] * e76.BIN_M,
            run[iy[ky, kx], ix[ky, kx]] * e76.BIN_M, share(base, 9)[ky, kx], share(base, 33)[ky, kx],
            share(rim, 9)[ky, kx], ahead, *[np.full(len(keep), v) for v in (*g, np.log(max(area[i], 1)), i)]])
        rows.append(np.column_stack([np.full(len(keep), len(days) - 1), weight, y.ravel()[keep], b.ravel()[keep],
                                     np.full(len(keep), state), feats]))
    if not rows:
        return np.zeros((0, 5 + len(FEATURES))), np.zeros((0, 3))
    return np.vstack(rows), np.array(days)


def build(fires, tag, rng):
    path = c.EXP / f"exp86_cells_{tag}.npz"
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


# columns of `rows`: fire, fire-day, weight, burned, distance bin, state, then FEATURES
FIRE, DAY, W, Y, BIN, STATE, F0 = 0, 1, 2, 3, 4, 5, 6


def skills(rows, days, p):
    """Per fire: 1 - (weighted squared error of `p` over the sampled cells, plus one for every cell that burned
    beyond the tables' reach) / (cells that burned, exact)."""
    err = rows[:, W] * (p - rows[:, Y]) ** 2
    out = {}
    for j in np.unique(days[:, 0]):
        burned, far = days[days[:, 0] == j, 2].sum(), days[days[:, 0] == j, 3].sum()
        if (days[:, 0] == j).sum() >= 5 and burned > 0:
            out[int(j)] = 1 - (err[rows[:, FIRE] == j].sum() + far) / burned
    return out


def run(check=False, only=None):
    from sklearn.ensemble import HistGradientBoostingClassifier
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    rng = np.random.default_rng(0)
    tr, tr_days = build(train, "train", rng)
    te, te_days = build(test, "test", rng)
    if check:
        print(f"training: {len(tr)} sampled cells standing for {tr[:, W].sum():.0f}, on {len(tr_days)} fire-days of "
              f"{len(train)} fires; test: {len(te)} cells for {te[:, W].sum():.0f}, {len(te_days)} fire-days of "
              f"{len(test)} fires; features {len(FEATURES)}")
        return None
    # the reference table, counted on the training sample (weighted) exactly as E83 counts it on all cells
    n = np.zeros((3, D))
    t = np.zeros((3, D))
    for s in (1, 2):
        m = tr[:, STATE] == s
        n[s] = np.bincount(tr[m, BIN].astype(int), weights=tr[m, W], minlength=D)
        t[s] = np.bincount(tr[m, BIN].astype(int), weights=tr[m, W] * tr[m, Y], minlength=D)
    n[0], t[0] = (np.bincount(tr[:, BIN].astype(int), weights=tr[:, W] * k, minlength=D) for k in (1, tr[:, Y]))
    table = np.where(n > 0, t / np.maximum(n, 1), 0.0)
    ref = skills(te, te_days, table[te[:, STATE].astype(int), te[:, BIN].astype(int)])
    res = {"cells": {"train": len(tr), "test": len(te)}, "fires": {str(k): {"table": v} for k, v in ref.items()},
           "keys": [f["key"] for f in test]}
    for name, feats in SETS.items():
        if only and name not in only:
            continue
        cols = [F0 + FEATURES.index(k) for k in feats]
        m = HistGradientBoostingClassifier(random_state=0).fit(tr[:, cols], tr[:, Y] > 0, sample_weight=tr[:, W])
        s = skills(te, te_days, m.predict_proba(te[:, cols])[:, 1])
        for k, v in s.items():
            res["fires"][str(k)][name] = v
        print(f"fitted {name}", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = {"table": "Reference table (E83), on the sampled cells", "all": "Trees, every perimeter feature (primary)",
         "distance": "Trees, what the table knows (distance, yesterday's growth)",
         "no_heading": "Trees, all but the heading", "geometry_only": "Trees, the geometry only (no growth history)"}


def tables(res):
    fires = res["fires"]
    ref = np.array([v["table"] for v in fires.values()])
    e83 = json.loads((c.EXP / "exp83_table_leads.json").read_text())["fires"]
    exact = np.array([e83[res["keys"][int(k)]]["1"]["split"] for k in fires])
    print(f"\nSampling check: the reference table's skill on the sampled cells against its exact skill (E83), "
          f"{len(ref)} fires: median {np.median(ref):+.3f} against {np.median(exact):+.3f}; largest difference on a "
          f"fire {np.abs(ref - exact).max():.3f}")
    print("\nBrier skill against \"no growth\", one day ahead, on the 44 fires of 2020-2021\n")
    print("| Forecaster | Median skill (quartiles) | Above the reference on | Median gain (quartiles) | Fires above "
          "zero | Gate |")
    print("|---|---|---|---|---|---|")
    for name, label in LABEL.items():
        if name not in next(iter(fires.values())):
            continue
        x = np.array([v[name] for v in fires.values()])
        q = np.percentile(x, [25, 50, 75])
        if name == "table":
            print(f"| {label} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | | {(x > 0).sum()} | |")
            continue
        g = np.percentile(x - ref, [25, 50, 75])
        ok = ((x - ref) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
        print(f"| {label} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {((x - ref) > 0).sum()} of {len(x)} "
              f"| {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {(x > 0).sum()} "
              f"| {('passes' if ok else 'fails') if name == 'all' else ''} |")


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
