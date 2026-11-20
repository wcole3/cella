#!/usr/bin/env python
"""Daily perimeters filed by fire teams, on the grid of each FEDS fire of 2016-2019 (a second truth; DS-060).

Why, the source and its warnings: see `survey_nifc_perimeters.py`, which must be run first. It picks, per FEDS
fire, the incident of the NIFC "Historic Perimeters <year>" layer with the most mapped days inside the FEDS fire's
span, and writes `data/feds_fires/perimeters_survey.json`. This script fetches that incident's shapes and lays
them on the fire's own grid (EPSG:9311, 125 m, the grid of `data/feds_fires/<key>.npz`), so that the two truths can
be compared cell for cell.

Which fires: those of the survey whose incident has at least 3 mapped days inside the span and a largest filed
area within a factor 2 of the FEDS final area. The others are listed as skipped with the reason; a FEDS fire that
is a complex of several incidents fails the area rule and is not attempted here.

One request per page of 25 records:

    .../<layer>/FeatureServer/0/query?where=fireyear=<y> AND uniquefireidentifier='<id>'
        &outFields=OBJECTID,incidentname,mapmethod,perimeterdatetime,gisacres&outSR=4326&f=geojson
        &orderByFields=perimeterdatetime&resultOffset=<n>&resultRecordCount=25

Per record: the polygon is projected to EPSG:9311 and rasterised with the rule FEDS's conversion used (a cell is
inside when its centre is). Records are ordered by `perimeterdatetime`. That field is what the team filed: often
a date at 00:00, sometimes the time of the flight; its time zone is not stated by the archive. It is stored as
given (`record_time`, naive) and as hours since the fire's `t0_utc` read as if it were UTC (`record_hours`);
which real time a record stands for is a question for the comparison with FEDS, not settled here.

What is written, under `data/feds_fires/perimeters/`:

- `<key>.npz`: `arrival_record` int16 (height, width), the first record whose perimeter holds the cell centre,
  -1 if none (a cell dropped by a later record keeps its first arrival, as in FEDS's `arrival_step`);
  `record_time`, `record_hours`, `record_method`, `record_infrared` (bool), `record_filed_km2` (`gisacres`),
  `record_raster_km2` (the record's own polygon on the grid), `record_union_km2` (cells arrived up to it),
  `record_outside_km2` (part of the polygon outside the grid), `record_id` (OBJECTID).
- `index.json`: one row per fire (incident, records, days, areas, skipped and why).
- the responses, under `data/feds_fires/cache/nifc_perimeters/<key>/`.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_feds_fires_perimeters.py [--only KEY ...]
"""
import argparse
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pyproj
import shapely
from affine import Affine
from rasterio import features
from shapely.geometry import shape
from shapely.ops import transform

import survey_nifc_perimeters as survey

FIRES = survey.FIRES
OUT = FIRES / "perimeters"
CACHE = FIRES / "cache" / "nifc_perimeters"
PAGE = 25
TO_GRID = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:9311", always_xy=True).transform


def pages(key, year, ident):
    """Every record of one incident with its shape, ordered by time: GeoJSON features, cached page by page."""
    out, n = [], 0
    while True:
        path = CACHE / key / f"page_{n:03d}.json"
        if not path.exists():
            q = {"where": f"fireyear={year} AND uniquefireidentifier='{ident}'",
                 "outFields": "OBJECTID,incidentname,mapmethod,perimeterdatetime,gisacres", "outSR": "4326",
                 "orderByFields": "perimeterdatetime,OBJECTID", "resultOffset": n * PAGE, "resultRecordCount": PAGE,
                 "f": "geojson"}
            url = f"{survey.BASE}/{survey.LAYER[year]}/FeatureServer/0/query?{urllib.parse.urlencode(q)}"
            time.sleep(1.0)
            req = urllib.request.Request(url, headers={"User-Agent": survey.AGENT})
            with urllib.request.urlopen(req, timeout=300) as r:
                raw = r.read()
            assert "error" not in json.loads(raw), (key, raw[:300])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        page = json.loads(path.read_text())
        out += page["features"]
        if len(page["features"]) < PAGE:
            return out
        n += 1


def lay(key, fire, records, incident, name, out=None):
    """Lay one fire's records on its grid and write `<key>.npz`. `records`: (time as filed, id, method, filed km2,
    shapely geometry in longitude and latitude). Returns the index row."""
    out = out or OUT
    g = fire["grid"]
    grid = Affine(g["cell_m"], 0.0, g["upper_left"][0], 0.0, -g["cell_m"], g["upper_left"][1])
    shape_hw = (g["height"], g["width"])
    cell_km2 = (g["cell_m"] / 1000.0) ** 2
    t0 = dt.datetime.fromisoformat(fire["t0_utc"].replace("Z", ""))
    recs = []
    for when, ident, method, filed, geometry in records:
        poly = shapely.make_valid(transform(TO_GRID, geometry))
        if poly.is_empty or poly.area == 0:
            continue
        mask = features.rasterize([(poly, 1)], out_shape=shape_hw, transform=grid, fill=0, dtype="uint8").astype(bool)
        recs.append({"when": when, "id": ident, "method": method, "filed": filed, "mask": mask,
                     "poly_km2": poly.area / 1e6})
    recs.sort(key=lambda r: (r["when"], r["id"]))
    arrival, union = np.full(shape_hw, -1, np.int16), []
    for i, r in enumerate(recs):
        arrival[r["mask"] & (arrival < 0)] = i
        union.append(float((arrival >= 0).sum()) * cell_km2)
    raster = [float(r["mask"].sum()) * cell_km2 for r in recs]
    infrared = [any(s in r["method"] for s in ("Infrared", "IR")) for r in recs]
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out / f"{key}.npz", arrival_record=arrival,
        record_time=np.array([r["when"].isoformat() for r in recs]),
        record_hours=np.array([(r["when"] - t0).total_seconds() / 3600.0 for r in recs], np.float32),
        record_method=np.array([r["method"] for r in recs]), record_infrared=np.array(infrared),
        record_filed_km2=np.array([r["filed"] for r in recs], np.float32),
        record_raster_km2=np.array(raster, np.float32), record_union_km2=np.array(union, np.float32),
        record_outside_km2=np.array([r["poly_km2"] - a for r, a in zip(recs, raster)], np.float32),
        record_id=np.array([r["id"] for r in recs], np.int64), upper_left=np.array(g["upper_left"]),
        cell_m=g["cell_m"], crs="EPSG:9311", t0_utc=fire["t0_utc"], incident=incident, name=name)
    days = sorted({r["when"].date() for r in recs})
    return {"key": key, "incident": incident, "name": name, "records": len(recs),
            "days": len(days), "first": str(days[0]), "last": str(days[-1]), "infrared_records": sum(infrared),
            "final_union_km2": round(union[-1], 2), "final_filed_km2": round(max(r["filed"] for r in recs), 2),
            "largest_outside_km2": round(max(r["poly_km2"] - a for r, a in zip(recs, raster)), 2),
            "feds_raster_km2": fire["raster_final_km2"]}


def one(row, fire):
    """Fetch one fire's incident and lay its records on the fire's grid. Returns the index row."""
    records = []
    for f in pages(row["key"], fire["year"], row["incident"]):
        a = f["properties"]
        if a["perimeterdatetime"] is None or f["geometry"] is None:
            continue
        when = dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=a["perimeterdatetime"])
        records.append((when, a.get("OBJECTID", a.get("objectid")), a["mapmethod"] or "",
                        (a["gisacres"] or 0.0) / survey.ACRES_PER_KM2, shape(f["geometry"])))
    return lay(row["key"], fire, records, row["incident"], row["name"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", nargs="+", metavar="KEY")
    args = ap.parse_args()
    fires = {f["key"]: f for f in json.loads((FIRES / "index.json").read_text())["fires"]}
    rows, index = json.loads((FIRES / "perimeters_survey.json").read_text()), []
    for row in rows:
        if args.only and row["key"] not in args.only:
            continue
        ratio = row.get("km2", 0.0) / row["feds_km2"]
        if row.get("days", 0) < 3 or not 0.5 <= ratio <= 2.0:
            index.append({"key": row["key"], "skipped": f"{row.get('days', 0)} mapped days, filed area "
                                                        f"{ratio:.2f} of FEDS ({row.get('name')})"})
            print(index[-1])
            continue
        index.append(one(row, fires[row["key"]]))
        r = index[-1]
        print(f"{r['key']}  {r['name'][:22]:<22} {r['records']:>3} records {r['days']:>3} days  "
              f"union {r['final_union_km2']:>7.1f}  filed {r['final_filed_km2']:>7.1f}  "
              f"FEDS {r['feds_raster_km2']:>7.1f} km2  outside {r['largest_outside_km2']:.1f}")
    if not args.only:
        (OUT / "index.json").write_text(json.dumps(index, indent=1) + "\n")
    done = [r for r in index if "skipped" not in r]
    print(f"{len(done)} fires written, {len(index) - len(done)} skipped")


if __name__ == "__main__":
    main()
