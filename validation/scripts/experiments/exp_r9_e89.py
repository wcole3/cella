#!/usr/bin/env python
"""E89 (Round 9, DS-045): distance through burnable ground. TEST_PLAN v3.27.

E87: facts about the ground under a cell add nothing to a forecast of
whether it burns. E76: the model, which spreads fire through the ground
between the edge and the cell, does add something on six fires. The
simplest thing that also looks at what lies between is a distance
measured through burnable ground only: a cell behind a lake is as far as
the way round the lake.

E83's forecasts and split, on the pre-fire fires (tables from the 47
FEDS fires of 2017-2019, scored on the 44 of 2020-2021; every night pass;
one, two and three days ahead; split by whether the fire grew the day
before). Three tables:

  straight line   distance from the edge that moved (the reference: E83's table, counted on these 47 fires)
  grid path       the shortest path over the grid's eight directions with nothing in the way. Such a path is up
                  to 8 % longer than the straight line, so this is the fair partner of the next table
  through fuel    the shortest path from the edge that moved to the cell that never crosses a cell at least
                  half of which cannot burn (LANDFIRE 2016: water, rock, farmland, town; cells with no fuel data
                  count as passable), in 125 m steps to 10 km. A cell no such path reaches within the grid keeps
                  its straight-line distance and is read from a third table of its own.

Usage: python exp_r9_e89.py [--check] [--table]
Writes: results/experiments/exp89_through_fuel.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from skimage.graph import MCP_Geometric

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp89_through_fuel.json"
TRAIN_YEARS = (2017, 2018, 2019)
MIN_FORECASTS = 5
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2


def fire_days(f):
    """E83's forecasts for one fire: per night pass, each outside cell's straight-line bin, its through-fuel bin
    (-1 where no path reaches it), the state (0 first day, 1 after a quiet day, 2 after growth), and per lead
    whether it burned."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    g = np.load(e72.DATA / "ground" / f"{f['key']}.npz", allow_pickle=False)
    arrival = z["arrival_step"]
    cost = np.where(np.nan_to_num(g["unburnable"], nan=0.0) >= 0.5, -1.0, 1.0)
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am])
    for i, a in enumerate(am):
        if a > last_seen:
            break
        base = (arrival >= 0) & (arrival <= a)
        if not base.any():
            continue
        edge, last = e76.rim_of(base, arrival)
        day = base & (arrival >= last - 1)
        rim = edge & day if (edge & day).any() else edge
        out = ~base
        straight = e76.bins(ndimage.distance_transform_edt(~rim) * e76.BIN_M, out)
        local = cost.copy()
        local[base] = 1.0                       # burned ground carries the path (it burned), whatever the map says
        starts = list(zip(*np.nonzero(rim)))
        geo = MCP_Geometric(local).find_costs(starts)[0][out]
        geo = np.where(np.isfinite(geo), geo, -1.0)
        through = np.where(geo >= 0, np.clip(np.rint(geo).astype(int), 1, e76.DMAX + 1), -1)
        free = np.clip(np.rint(MCP_Geometric(np.ones_like(local)).find_costs(starts)[0][out]).astype(int),
                       1, e76.DMAX + 1)
        state = 0 if i == 0 else 1 + int(area[i] - area[i - 1] >= e73.GROWS)
        burned = {lead: ((arrival >= 0) & (arrival <= am[i + lead]))[out] for lead in r9.LEADS if i + lead < len(am)}
        yield straight, free, through, state, burned


def run(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    # counts: [lead] -> table kind -> (cells, burned) by state and bin; kinds: straight, through, cut off, grid path
    acc = {lead: np.zeros((4, 2, 3, D)) for lead in r9.LEADS}
    differ = np.zeros(3)                        # cells, cells whose through-fuel bin differs, cells cut off
    for f in train:
        for straight, free, through, state, burned in fire_days(f):
            near = straight <= e76.DMAX
            differ += [near.sum(), (near & (through != free) & (through >= 0)).sum(), (near & (through < 0)).sum()]
            reach = through >= 0
            for lead, y in burned.items():
                a = acc[lead]
                a[0, 0, state] += np.bincount(straight, minlength=D)
                a[0, 1, state] += np.bincount(straight, weights=y, minlength=D)
                a[1, 0, state] += np.bincount(through[reach], minlength=D)
                a[1, 1, state] += np.bincount(through[reach], weights=y[reach], minlength=D)
                a[2, 0, state] += np.bincount(straight[~reach], minlength=D)
                a[2, 1, state] += np.bincount(straight[~reach], weights=y[~reach], minlength=D)
                a[3, 0, state] += np.bincount(free, minlength=D)
                a[3, 1, state] += np.bincount(free, weights=y, minlength=D)
        print(f"train {f['key']}", flush=True)
    if check:
        print(f"training cells within 10 km: {int(differ[0])}; through-fuel bin differs from the grid path's on "
              f"{differ[1] / differ[0]:.2%}; cut off (no path) {differ[2] / differ[0]:.2%}")
        return None
    prob = {}
    for lead, a in acc.items():
        a = a.copy()
        a[:, :, 0] = a.sum(2)                   # a fire's first day: every day's cells, as E83
        p = np.where(a[:, 0] > 0, a[:, 1] / np.maximum(a[:, 0], 1), 0.0)
        p[:, :, D - 1] = 0.0
        prob[lead] = p
    res = {"train": {"cells": differ[0], "differ": differ[1], "cut_off": differ[2]}, "fires": {}}
    for f in test:
        s = {lead: np.zeros(5) for lead in r9.LEADS}          # forecasts, burned, sse: straight, through, grid path
        for straight, free, through, state, burned in fire_days(f):
            reach = through >= 0
            for lead, y in burned.items():
                y = y.astype(float)
                p = prob[lead]
                q = np.where(reach, p[1, state][np.maximum(through, 0)], p[2, state][straight])
                s[lead] += [1, y.sum(), ((p[0, state][straight] - y) ** 2).sum(), ((q - y) ** 2).sum(),
                            ((p[3, state][free] - y) ** 2).sum()]
        res["fires"][f["key"]] = {str(lead): {"forecasts": x[0], "straight": 1 - x[2] / x[1], "through": 1 - x[3] / x[1],
                                              "free": 1 - x[4] / x[1]}
                                  for lead, x in s.items() if x[0] >= MIN_FORECASTS and x[1] > 0}
        print(f"test {f['key']}", flush=True)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    t = res["train"]
    print(f"\nOn the training fires, of the cells within 10 km of the moving edge: {t['differ'] / t['cells']:.2%} are "
          f"further through fuel than by the open grid path by a 125 m step or more; {t['cut_off'] / t['cells']:.2%} "
          "are cut off")
    print("\nBrier skill against \"no growth\" on the 44 fires of 2020-2021\n")
    print("| Days ahead | Straight-line table: median (quartiles) | Grid-path table: median | Through-fuel table: "
          "median (quartiles) | Through fuel above the straight line on | Median gain (quartiles) | Above the grid "
          "path on | Median gain | Gate |")
    print("|---|---|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        a, b, f = (np.array([r[k] for r in rows]) for k in ("straight", "through", "free"))
        qa, qb, g = (np.percentile(x, [25, 50, 75]) for x in (a, b, b - a))
        ok = ((b - a) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
        print(f"| {lead} | {qa[1]:+.3f} ({qa[0]:+.3f} to {qa[2]:+.3f}) | {np.median(f):+.3f} "
              f"| {qb[1]:+.3f} ({qb[0]:+.3f} to {qb[2]:+.3f}) | {((b - a) > 0).sum()} of {len(rows)} "
              f"| {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {((b - f) > 0).sum()} of {len(rows)} "
              f"| {np.median(b - f):+.4f} | {('passes' if ok else 'fails') if lead == 1 else ''} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="count how often the two distances differ and stop")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        r = run(args.check)
        if r:
            tables(r)
