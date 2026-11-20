#!/usr/bin/env python
"""E111: the pack's Bear against North Complex's infrared flights, with FEDS beside it (TEST_PLAN v3.51, DS-060)

One fire. The pack's daily masks of Bear (30 m, EPSG:3310, the buffered box, row 0 north), the flights of incident
CA-PNF-001308 laid on that grid, and FEDS's North Complex (2020_60198) sampled onto it. A flight belongs to the
night N its local solar time falls in (noon to noon). The pack's mask dated D stands for about 10:00 UTC on D+1
(E67, E77), so the expected reading for night N is the mask dated N; N-1 and N+1 are read beside it. FEDS is read
at the night step labelled N+1, as in E110. No model, no forecast.

Usage:
    validation/.venv/bin/python validation/scripts/experiments/exp_r9_e111.py
"""
import datetime as dt
import json
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pyogrio
import pyproj
import shapely
from affine import Affine
from rasterio import features
from scipy.stats import spearmanr
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[2]
SHP = ROOT / "data" / "nirops" / "shp" / "NIROPS_2020_2024_R1_R6.shp"
OUT = ROOT / "results" / "experiments" / "exp111_pack_bear_flights.json"
INCIDENT, FEDS_KEY, KEPT_TO = "CA-PNF-001308_PNFNorthComplex", "2020_60198", dt.date(2020, 9, 2)
GROWS = round(50 * (125 / 30) ** 2)             # E73's 50 cells of 125 m, in 30 m cells
RES = 30.0


def load():
    g = h5py.File(ROOT / "data" / "dataset.hdf5")["Bear_2020"]
    west, south, east, north = g.attrs["buffered_bounds_in_3310"]
    dates = sorted(g["fire"])
    pack = {dt.date.fromisoformat(d): g["fire"][d][()] > 0 for d in dates}
    h, w = next(iter(pack.values())).shape
    assert round((east - west) / RES) == w and round((north - south) / RES) == h
    seen = np.zeros((h, w), bool)
    for d in sorted(pack):                      # cumulative: a cell once burned stays burned
        seen |= pack[d]
        pack[d] = seen.copy()
    # the flights
    table = pyogrio.read_dataframe(SHP, read_geometry=False)
    rows = table.index[table["Incident_C"] == INCIDENT].to_list()
    shapes = pyogrio.read_dataframe(SHP, fids=rows)
    to3310 = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:3310", always_xy=True).transform
    grid = Affine(RES, 0.0, west, 0.0, -RES, north)
    lon = pyproj.Transformer.from_crs("EPSG:3310", "EPSG:4326", always_xy=True).transform((west + east) / 2,
                                                                                         (south + north) / 2)[0]
    flights = {}
    for utc, geom in sorted(zip(pd.to_datetime(shapes["UTC"]), shapes.geometry), key=lambda x: x[0]):
        local = utc.to_pydatetime() + dt.timedelta(hours=lon / 15.0)
        night = (local - dt.timedelta(hours=12)).date()
        poly = shapely.make_valid(transform(to3310, geom))
        mask = features.rasterize([(poly, 1)], out_shape=(h, w), transform=grid, fill=0, dtype="uint8").astype(bool)
        flights[night] = flights.get(night, np.zeros((h, w), bool)) | mask
    seen = np.zeros((h, w), bool)
    for n in sorted(flights):
        seen |= flights[n]
        flights[n] = seen.copy()
    # FEDS on the pack's grid (the cell holding each pack cell's centre)
    z = np.load(ROOT / "data" / "feds_fires" / f"{FEDS_KEY}.npz")
    to9311 = pyproj.Transformer.from_crs("EPSG:3310", "EPSG:9311", always_xy=True).transform
    X, Y = np.meshgrid(west + (np.arange(w) + 0.5) * RES, north - (np.arange(h) + 0.5) * RES)
    x9, y9 = to9311(X, Y)
    c = np.floor((x9 - z["upper_left"][0]) / float(z["cell_m"])).astype(int)
    r = np.floor((z["upper_left"][1] - y9) / float(z["cell_m"])).astype(int)
    step = np.full((h, w), -1, int)
    ok = (r >= 0) & (r < z["arrival_step"].shape[0]) & (c >= 0) & (c < z["arrival_step"].shape[1])
    step[ok] = z["arrival_step"][r[ok], c[ok]]
    labels = [dt.datetime.fromisoformat(str(s)) for s in z["step_label"]]

    def feds(night):
        target = dt.datetime.combine(night + dt.timedelta(days=1), dt.time(0))
        last = int(np.searchsorted([x.timestamp() for x in labels], target.timestamp(), side="right")) - 1
        return (step >= 0) & (step <= last)
    return pack, flights, feds


def compare(flights, other, nights):
    """Measures of one record (night -> mask, or None) against the flights over `nights`."""
    nights = [n for n in nights if other(n) is not None]
    a = {n: flights[n] for n in nights}
    b = {n: other(n) for n in nights}
    final = a[nights[-1]].sum()
    growing = [n for n in nights if 0.05 * final <= a[n].sum() <= 0.95 * final]
    iou = lambda n: float((a[n] & b[n]).sum() / max((a[n] | b[n]).sum(), 1))  # noqa: E731
    pairs = [(x, y) for x, y in zip(nights, nights[1:]) if (y - x).days == 1]
    ga = np.array([a[y].sum() - a[x].sum() for x, y in pairs], float)
    gb = np.array([b[y].sum() - b[x].sum() for x, y in pairs], float)
    # cells: the night each record first holds a cell, for cells new in both after the first night and pinned
    first = lambda m: {n: (m[n] & ~m[p]) for p, n in pairs}  # noqa: E731
    fa, fb = first(a), first(b)
    order = {n: i for i, n in enumerate(nights)}
    same = early = total = 0
    for n, cells in fa.items():
        for m, other_cells in fb.items():
            k = int((cells & other_cells).sum())
            total += k
            same += k * (m == n)
            early += k * (order[m] <= order[n] - 2)
    part = lambda sel: float(np.mean([iou(n) for n in sel])) if sel else None  # noqa: E731
    return {"nights": len(nights), "growing": len(growing), "pairs": len(pairs),
            "ratio": float(np.median([a[n].sum() / b[n].sum() for n in nights if b[n].sum()])),
            "overlap": part(growing), "overlap_even": part(growing[0::2]), "overlap_odd": part(growing[1::2]),
            "rho": float(spearmanr(ga, gb)[0]) if len(pairs) >= 5 and np.ptp(ga) > 0 and np.ptp(gb) > 0 else None,
            "grew_agree": float(np.mean((ga >= GROWS) == (gb >= GROWS))) if len(pairs) else None,
            "cells": total, "cells_same": same / total if total else None,
            "cells_early2": early / total if total else None,
            "flight_km2": [round(float(a[n].sum()) * 9e-4, 1) for n in nights],
            "other_km2": [round(float(b[n].sum()) * 9e-4, 1) for n in nights]}


def main():
    pack, flights, feds = load()
    last_pack = max(pack)
    spans = {"kept dates (to 2 Sep)": [n for n in sorted(flights) if min(pack) <= n <= KEPT_TO],
             "dropped dates (3 Sep on)": [n for n in sorted(flights)
                                          if KEPT_TO < n <= last_pack - dt.timedelta(days=1)]}
    records = {"pack, mask dated N (expected)": lambda n: pack.get(n),
               "pack, mask dated N-1": lambda n: pack.get(n - dt.timedelta(days=1)),
               "pack, mask dated N+1": lambda n: pack.get(n + dt.timedelta(days=1)),
               "FEDS, night step of N+1": feds}
    out = {}
    for span, nights in spans.items():
        print(f"\n{span}: {len(nights)} flight nights, {nights[0]} to {nights[-1]}")
        print("  record | nights, growing, pairs | flights/record area | overlap on growing nights (even, odd) | "
              "growth rank correlation | grew-or-not | cells same night, record 2+ nights early")
        for name, fn in records.items():
            r = compare(flights, fn, nights)
            out.setdefault(span, {})[name] = r
            f = lambda v, s="{:.2f}": "-" if v is None else s.format(v)  # noqa: E731
            print(f"  {name:<30} | {r['nights']}, {r['growing']}, {r['pairs']} | {f(r['ratio'])} | "
                  f"{f(r['overlap'], '{:.3f}')} ({f(r['overlap_even'], '{:.3f}')}, "
                  f"{f(r['overlap_odd'], '{:.3f}')}) | {f(r['rho'], '{:+.2f}')} | "
                  f"{f(r['grew_agree'], '{:.0%}')} | {f(r['cells_same'], '{:.0%}')}, {f(r['cells_early2'], '{:.0%}')}")
        r = out[span]["pack, mask dated N (expected)"]
        print("  km2 by night: flights", r["flight_km2"], "\n                pack   ", r["other_km2"],
              "\n                FEDS   ", out[span]["FEDS, night step of N+1"]["other_km2"])
    OUT.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
