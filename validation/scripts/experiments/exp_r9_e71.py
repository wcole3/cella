#!/usr/bin/env python
"""E71 (Round 9): what says how deep each stretch of the lit rim runs?
TEST_PLAN v3.8.

A ring grown evenly from the edge that moved misses the depth of the
day's run: 26-67 % of a day's new fire lies more than 375 m past any
edge (E68). Yesterday's speed does not say where the deep runs go (E64),
nor does the box-mean wind (E68), nor the satellite's hot pixels (E70).
This is a count, stretch by stretch, of what does.

Unit: a **stretch** is the lit rim (the edge that burned in the last
window) inside one 300 m block (10 x 10 cells), with at least 5 rim
cells. Windows with at least 200 new cells and at least 8 stretches.

Target: the stretch's **depth**, the 90th percentile of the distance
from the lit rim of the next window's new cells whose nearest lit-rim
cell is in the stretch (0 if there are none). Only its rank within the
window is used: the question is where along the rim, not how much.

What is known when the forecast is issued, per stretch (mean over its
rim cells; "ahead" = along the outward normal, 15 cells = 450 m):

  slope      rise ahead, metres per 100 m (uphill positive)
  wind       how much the right day's wind (HRRR, +34 h) blows along the outward normal: cosine x ln(1 + speed)
  advance    how far the fire ran to reach the stretch in the last window (E64's speed), cells
  canopy     mean canopy cover ahead, %
  nonburn    share of cells ahead the fuel map calls unburnable
  grass, shrub, timber   share of cells ahead in each fuel group
  burned     share of cells ahead already burned (a pocket in the perimeter)
  head       distance of the stretch from the ignition's centroid over the fire's equivalent radius
  rimlen     lit rim cells in the stretch (a long straight front against a ragged tip)

Forecasters of the depth rank, fitted on training fires only:
  advance alone (E64's idea, the bar)
  each feature alone (its rank within the window; sign fitted)
  boosted trees on all of them (scikit-learn HistGradientBoostingRegressor, defaults, seed 0), on within-window ranks

Score: the rank correlation between forecast and depth within each
window, pooled over a fire's windows (weighted by stretches); and the
share of a window's deepest quarter of stretches found in the forecast's
top quarter (0.25 = chance).

The gate is on the holdout: fitted on Bear, Brattain, Buck and Chimney,
the boosted trees reach a pooled within-window rank correlation of at
least 0.30 on Ferguson and on Pier. Leave-one-fire-out beside it.

`--features FIRE` prints one fire's feature summary and stops (no depth
is computed): the check run before the plan was written.

Usage: python exp_r9_e71.py [--features FIRE]
Writes: results/experiments/exp71_rim_depth.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.stats import rankdata, spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp71_rim_depth.json"
FEATURES = ("slope", "wind", "advance", "canopy", "nonburn", "grass", "shrub", "timber", "burned", "head", "rimlen")
BLOCK, MIN_RIM, MIN_NEW, MIN_STRETCHES, AHEAD, LAG_H = 10, 5, 200, 8, 15, 34
CAL = [f for f in c.FIRES if f not in c.HOLDOUT]
GATE = 0.30


def load(fire):
    root = c.scenario_root(r9.VARIANT) / fire
    grid = json.loads((root / "scenario.json").read_text())["grid"]
    h, w = grid["height"], grid["width"]
    truth = json.loads((root / "truth.json").read_text())
    config = json.loads((root / "config.json").read_text())
    layers = json.loads((root / "layers.json").read_text())
    wx = json.loads((root / "weather.json").read_text())
    fb = np.array(layers["fbfm40"]).reshape(h, w)
    return {
        "arrival": np.array(truth["arrival_hours"], dtype=np.float64).reshape(h, w), "obs": truth["observed_at"],
        "elev": np.array(config["model"]["wildfire"]["env"]["elevation"], dtype=np.float32).reshape(h, w),
        "canopy": np.array(layers["canopy_cover_pct"], dtype=np.float32).reshape(h, w),
        "nonburn": ((fb >= 91) & (fb <= 99)).astype(np.float32),
        "grass": (((fb >= 101) & (fb <= 109)) | ((fb >= 121) & (fb <= 124))).astype(np.float32),
        "shrub": ((fb >= 141) & (fb <= 149)).astype(np.float32),
        "timber": (((fb >= 161) & (fb <= 165)) | ((fb >= 181) & (fb <= 189))).astype(np.float32),
        "wx_row": {int(x): i for i, x in enumerate(wx["hours"])}, "wx": wx["mean"], "cell_m": grid["cell_size_m"],
    }


def wind_toward(d, t0, t1):
    """Unit vector the right day's mean wind blows toward (+x east, +y south), and its mean speed."""
    r9.old_clock_only()
    idx = [d["wx_row"][x] for x in range(int(t0) + LAG_H, int(t1) + LAG_H) if x in d["wx_row"]]
    if not idx:
        return None, 0.0
    vx = vy = speed = 0.0
    for i in idx:
        rad = math.radians(d["wx"]["from_deg"][i])
        vx, vy = vx - math.sin(rad) * d["wx"]["speed_ms"][i], vy + math.cos(rad) * d["wx"]["speed_ms"][i]
        speed += d["wx"]["speed_ms"][i]
    n = math.hypot(vx, vy)
    return ((vx / n, vy / n) if n > 0 else None), speed / len(idx)


def stretches(d, k, with_depth=True):
    """The stretches of the lit rim at observation k: features, and (unless told not to) depths."""
    arrival, obs = d["arrival"], d["obs"]
    h, w = arrival.shape
    base = (arrival >= 0) & (arrival <= obs[k])
    before = (arrival >= 0) & (arrival <= obs[k - 1]) if k > 0 else np.zeros_like(base)
    recent = base & ~before
    if not recent.any():
        return None
    edge = base & ndimage.binary_dilation(~base, np.ones((3, 3), bool))
    lit = edge & recent
    ys, xs = np.nonzero(lit)
    if len(ys) == 0:
        return None
    # Outward normal: away from the centroid of the burned cells within 10 cells.
    size = 21
    mass = ndimage.uniform_filter(base.astype(np.float32), size, mode="constant")
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    cx = ndimage.uniform_filter(gx * base, size, mode="constant")[ys, xs] / mass[ys, xs]
    cy = ndimage.uniform_filter(gy * base, size, mode="constant")[ys, xs] / mass[ys, xs]
    nx, ny = xs - cx, ys - cy
    norm = np.hypot(nx, ny)
    ok = norm > 0.5
    ys, xs, nx, ny = ys[ok], xs[ok], nx[ok] / norm[ok], ny[ok] / norm[ok]
    steps = np.arange(1, AHEAD + 1)
    ry = np.clip(np.rint(ys[:, None] + steps * ny[:, None]).astype(int), 0, h - 1)
    rx = np.clip(np.rint(xs[:, None] + steps * nx[:, None]).astype(int), 0, w - 1)
    far_y, far_x = ry[:, -1], rx[:, -1]
    feat = {
        "slope": (d["elev"][far_y, far_x] - d["elev"][ys, xs]) / (AHEAD * d["cell_m"]) * 100.0,
        "canopy": d["canopy"][ry, rx].mean(1), "nonburn": d["nonburn"][ry, rx].mean(1),
        "grass": d["grass"][ry, rx].mean(1), "shrub": d["shrub"][ry, rx].mean(1),
        "timber": d["timber"][ry, rx].mean(1), "burned": base[ry, rx].mean(1),
    }
    toward, speed = wind_toward(d, obs[k], obs[k + 1])
    feat["wind"] = (nx * toward[0] + ny * toward[1]) * math.log1p(speed) if toward else np.zeros(len(ys))
    feat["advance"] = (ndimage.distance_transform_edt(~before)[ys, xs] if before.any()
                       else np.ones(len(ys)))
    ign = (arrival >= 0) & (arrival <= obs[0])
    iy, ix = np.nonzero(ign)
    feat["head"] = np.hypot(ys - iy.mean(), xs - ix.mean()) / math.sqrt(base.sum() / math.pi)
    block = (ys // BLOCK) * (w // BLOCK + 1) + xs // BLOCK
    ids, inverse, counts = np.unique(block, return_inverse=True, return_counts=True)
    keep = counts >= MIN_RIM
    out = {f: (np.bincount(inverse, v, len(ids)) / counts)[keep] for f, v in feat.items()}
    out["rimlen"] = counts[keep].astype(float)
    if with_depth:
        target = (arrival > obs[k]) & (arrival <= obs[k + 1])
        if target.sum() < MIN_NEW:
            return None
        lit_ok = np.zeros_like(lit)
        lit_ok[ys, xs] = True
        dist, (ny_i, nx_i) = ndimage.distance_transform_edt(~lit_ok, return_indices=True)
        ty, tx = np.nonzero(target)
        owner_block = (ny_i[ty, tx] // BLOCK) * (w // BLOCK + 1) + nx_i[ty, tx] // BLOCK
        tdist = dist[ty, tx]
        depth = np.zeros(len(ids))
        order = np.argsort(owner_block)
        ob, td = owner_block[order], tdist[order]
        pos = np.searchsorted(ob, ids)
        end = np.searchsorted(ob, ids, side="right")
        for i, (a, b) in enumerate(zip(pos, end)):
            if b > a:
                depth[i] = np.percentile(td[a:b], 90)
        out["depth"] = depth[keep]
    n = int(keep.sum())
    return out if n >= MIN_STRETCHES else None


def table(fire):
    """One row per stretch: window index, depth rank in the window (0..1), then each feature's rank in the window."""
    d = load(fire)
    rows = []
    for k in range(len(d["obs"]) - 1):
        s = stretches(d, k)
        if s is None:
            continue
        n = len(s["depth"])
        rank = lambda v: (rankdata(v) - 0.5) / n  # noqa: E731
        rows.append(np.column_stack([np.full(n, k), rank(s["depth"]), *[rank(s[f]) for f in FEATURES]]))
    return np.vstack(rows)


def within(t, pred):
    """Pooled within-window rank correlation of `pred` with depth, weighted by stretches; and the share of each
    window's deepest quarter found in the forecast's top quarter."""
    num = den = hit = top = 0.0
    for k in np.unique(t[:, 0]):
        m = t[:, 0] == k
        y, p = t[m, 1], pred[m]
        if np.ptp(p) == 0 or np.ptp(y) == 0:
            continue
        num, den = num + m.sum() * spearmanr(p, y)[0], den + m.sum()
        deep, called = y >= np.quantile(y, 0.75), p >= np.quantile(p, 0.75)
        hit, top = hit + (deep & called).sum(), top + deep.sum()
    return num / den, hit / top


def forecasters(tables, train):
    from sklearn.ensemble import HistGradientBoostingRegressor
    tr = np.vstack([tables[f] for f in train])
    out = {}
    for i, f in enumerate(FEATURES):
        sign = 1.0 if spearmanr(tr[:, 2 + i], tr[:, 1])[0] >= 0 else -1.0
        out[f] = (lambda i, sign: lambda t: sign * t[:, 2 + i])(i, sign)
    model = HistGradientBoostingRegressor(random_state=0).fit(tr[:, 2:], tr[:, 1])
    out["boosted trees, all"] = lambda t: model.predict(t[:, 2:])
    no_adv = [j for j, f in enumerate(FEATURES) if f != "advance"]
    model2 = HistGradientBoostingRegressor(random_state=0).fit(tr[:, 2:][:, no_adv], tr[:, 1])
    out["boosted trees, without advance"] = lambda t: model2.predict(t[:, 2:][:, no_adv])
    return out


def run():
    tables = {f: table(f) for f in c.FIRES}
    res = {"rows": {f: [int(len(t)), int(len(np.unique(t[:, 0])))] for f, t in tables.items()}, "holdout": {}, "lofo": {}}
    models = forecasters(tables, CAL)
    for fire in c.HOLDOUT:
        res["holdout"][fire] = {name: list(within(tables[fire], g(tables[fire]))) for name, g in models.items()}
    for fire in c.FIRES:
        m = forecasters(tables, [f for f in c.FIRES if f != fire])
        res["lofo"][fire] = {name: list(within(tables[fire], g(tables[fire]))) for name, g in m.items()}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables_out(res):
    names = [*FEATURES, "boosted trees, all", "boosted trees, without advance"]
    print("\nStretches and windows: " + ", ".join(f"{r9.name(f)} {n} in {w}" for f, (n, w) in res["rows"].items()))
    for key, title in (("holdout", "Fitted on the four calibration fires, tested on the holdout (the gate)"),
                       ("lofo", "Leave one fire out, all six (descriptive)")):
        fires = list(res[key])
        print(f"\n{title}: rank correlation of the forecast with the depth of the run, within each window; in "
              "brackets, the share of each window's deepest quarter of stretches found in the forecast's top "
              "quarter (0.25 = chance). A single feature's sign is fitted on the training fires.\n")
        print("| Forecaster | " + " | ".join(r9.name(f) for f in fires) + " |")
        print("|---|" + "---|" * len(fires))
        for n in names:
            print(f"| {n} | " + " | ".join(f"{res[key][f][n][0]:+.2f} ({res[key][f][n][1]:.2f})" for f in fires) + " |")
    print(f"\nThe gate: boosted trees on all features reach {GATE:.2f} on both holdout fires\n")
    print("| Fire | Yesterday's speed alone | Boosted trees, all | Passes |")
    print("|---|---|---|---|")
    for fire in c.HOLDOUT:
        h = res["holdout"][fire]
        print(f"| {r9.name(fire)} | {h['advance'][0]:+.2f} | {h['boosted trees, all'][0]:+.2f} "
              f"| {'yes' if h['boosted trees, all'][0] >= GATE else 'no'} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--features", metavar="FIRE", help="print one fire's feature summary and stop (no depth)")
    args = p.parse_args()
    if args.features:
        d = load(args.features)
        print("window | stretches | " + " | ".join(f"{f} (min/median/max)" for f in FEATURES))
        for k in range(1, len(d["obs"]) - 1):
            s = stretches(d, k, with_depth=False)
            if s is not None:
                print(f"{k} | {len(s['rimlen'])} | " + " | ".join(
                    f"{np.min(s[f]):.2f}/{np.median(s[f]):.2f}/{np.max(s[f]):.2f}" for f in FEATURES))
    else:
        tables_out(run())
