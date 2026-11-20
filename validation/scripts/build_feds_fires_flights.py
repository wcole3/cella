#!/usr/bin/env python
"""Infrared-flight perimeters on the grid of each FEDS fire of 2020-2021 (a second truth for the test years; DS-060).

Why. E108 compared FEDS with the perimeters fire teams filed, for 2016-2019; that archive stops in 2019 and mixes
infrared flights with hand-drawn records. For 2020 on there is a published, checked set of the infrared flights
alone: Magstadt and co-authors 2026, "NIROPS 2020-2024, USFS Regions 1-6" (Mendeley Data, doi suffix 95rj5d379g,
version 2; the record says CC BY 4.0): one shapefile, 12,706 perimeters of 737 incidents, each with the incident,
the flight's time in UTC, its acres and the IRWIN identifier. The authors' own cautions: flights start after
ignition, gaps are irregular, missing times were set to 21:00 local, positions were not independently verified.

The archive (1.39 GB) is downloaded once by hand into `data/nirops/` and unpacked to `data/nirops/shp/`:

    https://data.mendeley.com/datasets/95rj5d379g/2      NIROPS_2020_2024_R1_R6.zip

What this script does, per sampled FEDS fire of 2020-2021 (those with a weather file):

1. Survey, as `survey_nifc_perimeters.py` does: the records of the fire's year whose bounding box touches the
   fire's `box_lonlat`, grouped by incident; the incident with the most flight nights inside the FEDS fire's span
   (two days of slack) is taken as the fire's. A night is noon to noon in local solar time (UTC + longitude / 15 h,
   at the fire's centroid).
2. Rule, the same as for the filed perimeters: at least 3 nights and a largest area within a factor 2 of FEDS's
   final area; otherwise the fire is listed as skipped with the reason.
3. The incident's perimeters are laid on the fire's grid by `fetch_feds_fires_perimeters.lay` (cell centre inside;
   first record that holds the cell), with each record's time stored as local solar time so that the readers of
   `perimeters/<key>.npz` read these files the same way.

Writes `data/feds_fires/perimeters_flights/<key>.npz` and `index.json` (the layout of `perimeters/`; every record's
method is "Infrared flight").

Usage:
    validation/.venv/bin/python validation/scripts/build_feds_fires_flights.py [--only KEY ...]
"""
import argparse
import datetime as dt
import json
import warnings

import numpy as np
import pandas as pd
import pyogrio

import fetch_feds_fires_perimeters as filed
import survey_nifc_perimeters as survey

FIRES = survey.FIRES
SHP = survey.ROOT / "data" / "nirops" / "shp" / "NIROPS_2020_2024_R1_R6.shp"
OUT = FIRES / "perimeters_flights"
YEARS = (2020, 2021)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="+", metavar="KEY")
    args = ap.parse_args()
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    table = pyogrio.read_dataframe(SHP, read_geometry=False)
    fids, bounds = pyogrio.read_bounds(SHP)
    assert list(fids) == list(range(len(table))), "records are not in file order"
    table["utc"] = pd.to_datetime(table["UTC"])
    table["west"], table["south"], table["east"], table["north"] = bounds
    fires = {f["key"]: f for f in json.loads((FIRES / "index.json").read_text())["fires"]}
    index = []
    for path in sorted((FIRES / "weather").glob("*.json")):
        w = json.loads(path.read_text())
        fire = fires[w["key"]]
        if fire["year"] not in YEARS or (args.only and w["key"] not in args.only):
            continue
        west, south, east, north = w["box_lonlat"]
        solar = dt.timedelta(hours=fire["centroid_lonlat"][0] / 15.0)
        first, last = (dt.datetime.fromisoformat(fire[k]) for k in ("first_label", "last_label"))
        near = table[(table["utc"].dt.year == fire["year"]) & (table["west"] <= east) & (table["east"] >= west)
                     & (table["south"] <= north) & (table["north"] >= south)]
        best = None
        for incident, recs in near.groupby("Incident_C"):
            local = [t.to_pydatetime() + solar for t in recs["utc"]]
            nights = {(t - dt.timedelta(hours=12)).date() for t in local
                      if first - survey.SLACK <= t <= last + survey.SLACK}
            if best is None or len(nights) > best["nights"]:
                best = {"incident": incident, "nights": len(nights), "rows": recs.index.to_list(), "local": local,
                        "km2": float(recs["Acres"].max()) / survey.ACRES_PER_KM2,
                        "name": str(recs["Inc Name"].iloc[0])}
        ratio = best["km2"] / fire["final_km2"] if best else 0.0
        if best is None or best["nights"] < 3 or not 0.5 <= ratio <= 2.0:
            why = "no flight touches the fire's box" if best is None else (
                f"{best['nights']} nights, flown area {ratio:.2f} of FEDS ({best['incident']})")
            index.append({"key": w["key"], "skipped": why, "incidents_touching_box": int(near["Incident_C"].nunique())})
            print(w["key"], f"FEDS {fire['final_km2']:>7.1f} km2  skipped:", why)
            continue
        shapes = pyogrio.read_dataframe(SHP, fids=best["rows"])
        records = [(when, int(fid), "Infrared flight", float(acres) / survey.ACRES_PER_KM2, geom)
                   for when, fid, acres, geom in zip(best["local"], best["rows"], shapes["Acres"], shapes.geometry)
                   if geom is not None]
        row = filed.lay(w["key"], fire, records, best["incident"], best["name"], out=OUT)
        row.update(nights_in_span=best["nights"], incidents_touching_box=int(near["Incident_C"].nunique()),
                   time="local solar: UTC + longitude / 15 h")
        index.append(row)
        print(f"{row['key']}  {row['name'][:22]:<22} {row['records']:>3} flights {best['nights']:>3} nights  "
              f"union {row['final_union_km2']:>7.1f}  flown {row['final_filed_km2']:>7.1f}  "
              f"FEDS {row['feds_raster_km2']:>7.1f} km2  outside {row['largest_outside_km2']:.1f}")
    if not args.only:
        (OUT / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    done = [r for r in index if "skipped" not in r]
    print(f"{len(done)} fires written, {len(index) - len(done)} skipped")
    for least in (3, 5, 8, 12):
        print(f"  at least {least:>2} flight nights inside the span: {sum(r['nights_in_span'] >= least for r in done)}")


if __name__ == "__main__":
    main()
