#!/usr/bin/env python
"""Diagnostic (DS-063, not registered): how far from the burned area does a window's growth land?

A member's fire moves at most one cell per tick, to any of eight neighbours: under twelve ticks a day nothing
over twelve cells (chessboard distance) from the burned area at issue can burn in the first window, 24 in two, 36
in three. This reads FEDS's truth: for each observation, the cells that burn in the next one, two and three
windows, by their chessboard distance from the area burned at the observation; and, with E122's index (the
window's own weather, out of fold), where the cells past the cap fall among a fire's days.

Usage: python diag_r9_reach.py [train|test]
"""
import json
import sys

import numpy as np
from scipy import ndimage

import exp_r9_e122 as e122

c = e122.c
EDGES = (1, 2, 4, 8, 12, 24, 36)


def fire(key):
    root = c.VARIANTS / e122.VARIANT / key
    sc, truth = (json.loads((root / f"{n}.json").read_text()) for n in ("scenario", "truth"))
    g = sc["grid"]
    arrival = np.array(truth["arrival_hours"]).reshape(g["height"], g["width"])
    obs = truth["observed_at"]
    ticks = [round((obs[k + 1] - obs[k]) * sc["steps_per_hour"]) for k in range(len(obs) - 1)]
    z = json.loads((root / e122.FILE).read_text())["lead1"]
    wind_at = [w["hours"] for w in sc["wind"]]
    out = []
    for k in range(1, len(obs) - 1):
        base = (arrival >= 0) & (arrival <= obs[k] + 1e-6)
        d = ndimage.distance_transform_cdt(~base, metric="chessboard")
        zi = max((i for i, h in enumerate(wind_at) if h <= obs[k] + 1e-6), default=0)
        row = {"z": z[zi], "ticks": ticks[k]}
        for lead in (1, 2, 3):
            if k + lead >= len(obs):
                break
            new = (arrival > obs[k] + 1e-6) & (arrival <= obs[k + lead] + 1e-6)
            cap = sum(ticks[k:k + lead])
            row[lead] = {"new": int(new.sum()), "past": int((new & (d > cap)).sum()),
                         "hist": [int((new & (d <= e)).sum()) for e in EDGES]}
        out.append(row)
    return out


def main(which):
    _, train, test, _ = e122.fires()
    keys = train if which == "train" else test
    rows = {k: fire(k) for k in keys}
    print(f"{len(keys)} fires ({which}); ticks in a window: median "
          f"{np.median([r['ticks'] for v in rows.values() for r in v]):.0f}")
    for lead in (1, 2, 3):
        rs = [r[lead] for v in rows.values() for r in v if lead in r and r[lead]["new"] > 0]
        new = sum(r["new"] for r in rs)
        hist = np.sum([r["hist"] for r in rs], 0) / new
        per = [sum(r[lead]["past"] for r in v if lead in r) / max(sum(r[lead]["new"] for r in v if lead in r), 1)
               for v in rows.values()]
        big = sorted(rs, key=lambda r: -r["new"])
        top = big[:max(len(big) // 10, 1)]
        print(f"{lead} window(s): {len(rs)} forecasts with growth, {new} new cells; share within "
              + ", ".join(f"{e}: {h:.2f}" for e, h in zip(EDGES, hist))
              + f"; past the tick cap {sum(r['past'] for r in rs) / new:.3f} pooled (median fire {np.median(per):.3f}, "
              f"largest {max(per):.2f}); forecasts with any cell past the cap "
              f"{np.mean([r['past'] > 0 for r in rs]):.2f}; the tenth of forecasts with most growth holds "
              f"{sum(r['new'] for r in top) / new:.2f} of the cells and "
              f"{sum(r['past'] for r in top) / max(sum(r['past'] for r in rs), 1):.2f} of those past the cap")
    # where a fire's far growth falls among its days, by the index
    for name, f in (("new cells", lambda r: r[1]["new"]),
                    ("cells over 4 cells out", lambda r: r[1]["new"] - r[1]["hist"][2]),
                    ("cells over 8 cells out", lambda r: r[1]["new"] - r[1]["hist"][3])):
        share = []
        for v in rows.values():
            v = [r for r in v if 1 in r]
            if len(v) < 6 or sum(f(r) for r in v) == 0:
                continue
            cut = np.percentile([r["z"] for r in v], 200 / 3)
            share.append(sum(f(r) for r in v if r["z"] >= cut) / sum(f(r) for r in v))
        print(f"a fire's top third of days by the index holds, of its {name} (one window): median "
              f"{np.median(share):.2f} ({len(share)} fires)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "train")
