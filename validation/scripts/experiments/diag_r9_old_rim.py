#!/usr/bin/env python
"""Diagnostic before E123 (DS-063, not registered): how much of a night's growth starts from the stalled edge?

The model's default seeding ("recent rim") lights only the part of the observed edge that moved since the last
observation; the rest is set burned and cannot spread. This reads the FEDS truth of the 47 training fires: for
each observation after a day with growth, the cells that burn in the next window are assigned to the nearer of the
recent rim (edge cells new since the last observation) and the old rim (edge cells already burned then); and the
share of cells that burn within reach of each.

Usage: python diag_r9_old_rim.py [variant]
"""
import json
import sys

import numpy as np
from scipy import ndimage

import exp_r9_e122 as e122

c, e76 = e122.c, e122.e76
REACH = (1, 2, 4, 8)                             # cells of 125 m


def fire(variant, key):
    root = c.VARIANTS / variant / key
    sc, truth = (json.loads((root / f"{n}.json").read_text()) for n in ("scenario", "truth"))
    g = sc["grid"]
    arrival = np.array(truth["arrival_hours"]).reshape(g["height"], g["width"])
    obs = truth["observed_at"]
    out = []
    for k in range(1, len(obs) - 1):
        prev = (arrival >= 0) & (arrival <= obs[k - 1] + 1e-6)
        base = (arrival >= 0) & (arrival <= obs[k] + 1e-6)
        new = (arrival > obs[k] + 1e-6) & (arrival <= obs[k + 1] + 1e-6)
        rim = base & ndimage.binary_dilation(~base, e76.EIGHT)
        recent, old = rim & ~prev, rim & prev
        if not recent.any() or not old.any():
            continue
        d_recent = ndimage.distance_transform_edt(~recent)
        d_old = ndimage.distance_transform_edt(~old)
        outside = ~base
        row = {"new": int(new.sum()), "new_old": int((new & (d_old < d_recent)).sum()),
               "rim_recent": int(recent.sum()), "rim_old": int(old.sum())}
        for r in REACH:
            near_old = outside & (d_old <= r) & (d_old < d_recent)
            near_recent = outside & (d_recent <= r) & (d_recent <= d_old)
            row[f"old{r}"] = (int(near_old.sum()), int((near_old & new).sum()))
            row[f"recent{r}"] = (int(near_recent.sum()), int((near_recent & new).sum()))
        out.append(row)
    return out


def main(variant):
    _, train, _, _ = e122.fires()
    keys = train if variant == e122.VARIANT else sorted(p.name for p in (c.VARIANTS / variant).iterdir() if p.is_dir())
    halves = {"all": [], "even": [], "odd": []}
    for i, k in enumerate(keys):
        rows = fire(variant, k)
        if sum(r["new"] for r in rows) == 0:
            continue
        halves["all"].append(rows)
        halves["even" if i % 2 == 0 else "odd"].append(rows)
    for name, fires in halves.items():
        share = [sum(r["new_old"] for r in rows) / sum(r["new"] for r in rows) for rows in fires]
        edge = [sum(r["rim_old"] for r in rows) / sum(r["rim_old"] + r["rim_recent"] for r in rows) for rows in fires]
        print(f"{name}: {len(fires)} fires; share of the next window's new cells nearer the old rim, median "
              f"{np.median(share):.2f} (quartiles {np.percentile(share, 25):.2f} to {np.percentile(share, 75):.2f}); "
              f"the old rim's share of the edge, median {np.median(edge):.2f}")
        for r in REACH:
            p = {}
            for side in ("old", "recent"):
                n = sum(row[f"{side}{r}"][0] for rows in fires for row in rows)
                b = sum(row[f"{side}{r}"][1] for rows in fires for row in rows)
                p[side] = b / max(n, 1)
            print(f"   within {r} cell(s): burns next window {p['old']:.3f} beside the old rim, {p['recent']:.3f} beside "
                  "the recent rim (pooled)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else e122.VARIANT)
