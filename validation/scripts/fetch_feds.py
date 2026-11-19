#!/usr/bin/env python
"""FEDS 12-hourly fire perimeters, active fire lines and new fire pixels on each fire's grid (DS-011).

Why: the truth is one cumulative burned mask per day. It cannot say which
part of the edge was burning at the last satellite pass, nor when within
the day the fire ran. FEDS (Fire Events Data Suite) tracks each fire as an
object every 12 hours from the same VIIRS 375 m detections and publishes,
per step, the perimeter, the *active* part of the perimeter and the newly
detected fire pixels. This script writes `feds.json` beside each scenario;
nothing in the committed scenarios changes.

Source (public, no key): "Fire Events Data Suite CONUS Archive
(2012-2025)", Zenodo record 22921773, doi 10.5281/zenodo.22921773,
CC-BY-4.0, S-NPP VIIRS (VNP14IMGML collection 2), FEDS algorithm v1.4.1.
Method: Chen et al. 2022, Sci. Data 9:249, doi 10.1038/s41597-022-01343-0.
Files used, per year:

- `feds_YYYY_lf_perimeter.fgb`, `feds_YYYY_lf_fireline.fgb`,
  `feds_YYYY_lf_newfirepix.fgb` (FlatGeobuf, "lf" = fires above 4 km2,
  post-processed). One row per fire object per step, keyed `fireID`, `t`.
  Read over HTTP by bounding box (`/vsicurl/`, a few range requests), or
  from `validation/data/feds/raw/` if the whole file has been put there.
- `feds_allpixels_YYYY1231_PM.csv`: every VIIRS detection with its UTC
  time, FRP, lon/lat and FEDS x/y. Downloaded whole (90-150 MB, md5
  checked) into `validation/data/feds/raw/`. Used for three things only:
  the real UTC time of each step, the FRP of each new fire pixel, and a
  check of the coordinate transformation.

The part of each file inside a fire's box is cached in
`validation/data/feds/subset/<fire>/`; `--refresh` reads the source again.

Three things about the source that are easy to get wrong:

1. Time. `t` is not UTC. FEDS bins detections by *local solar* half-day:
   `...T00:00:00` is the AM step (the night overpass, about 01:50 local
   solar time) and `...T12:00:00` the PM step (the afternoon overpass,
   about 13:00). In California the AM step of day D is seen near
   D 09:50 UTC and the PM step near D 20:50 UTC. `steps[i].utc` here is
   the median UTC time of the detections of that step inside the fire's
   box (`utc_source: "pixels"`); a step with no detection in the box gets
   the fire's own median offset for AM or PM steps (`"nominal"`).
   `steps[i].label` keeps the FEDS `t` as published.
2. Coordinates. The files are in EPSG:9311 (NAD27 / US National Atlas
   Equal Area). FEDS made its x/y from WGS 84 lon/lat with one particular
   datum shift; undoing it with a different one (or with none) moves
   everything by up to 90 m. The shift is recovered, not assumed: of the
   transformations PROJ offers, the one that reproduces the x/y of the
   detections in the fire's box from their lon/lat is used (error printed
   and stored, < 0.01 m on all six fires: "NAD27 to WGS 84 (6)").
3. The grid. `scenario.json`'s `grid.origin` is the south-west corner of
   the *unbuffered* fire box, not a corner of the grid. The grid's upper
   left corner is `validation/data/landfire/<fire>/lf2016.json`'s
   `grid.upper_left` (the pack's `buffered_bounds_in_3310`), row 0 north,
   as in fetch_weather.py. The script checks that the truth mask's own
   bounding box, placed that way, lands on `grid.origin`.

Matching. Every FEDS object with a perimeter in the grid's box between
60 h before t0 and 60 h after the last observation is a candidate. An
object is kept if its footprint, at its last step no later than 12 h
after our last observation, covers at least 5 % of our final burned mask,
or if at least half of its own in-grid footprint lies inside our mask.
In the "lf" files a fire that absorbed others carries their whole history
under its own id, so one id per fire is the usual result.

`feds.json` (written to `validation/data/scenario_variants/prefire_lf2016/<fire>/`
and, identical, to `validation/data/scenarios/<fire>/`). All cell arrays
are on the scenario grid, row-major, row 0 north; a "cell index" is
`row * width + col`.

    format_version   1
    fire, t0_utc     as scenario.json
    time_unit        "hours_since_t0" (real UTC, see 1 above)
    grid             width, height, cell_size_m, crs, upper_left
    feds_fire_ids    the objects kept
    feds_objects     every candidate with its overlap numbers and whether kept
    provenance       source, version, retrieval date, method, known error,
                     the coordinate transformation and its measured error
    steps            one per FEDS step from 60 h before t0 to 60 h after the
                     last observation: index, label (FEDS `t`), ampm, utc,
                     hours, utc_source, utc_first/utc_last (spread of the
                     detections; two overpasses 100 min apart are common),
                     farea_km2 / flinelen_km / n_newpixels / mean_frp_mw as
                     FEDS reports them for the whole object(s), and
                     area_km2_in_grid (cumulative, rasterised),
                     fireline_cells, newpix_in_grid (counts on this grid)
    arrival_step     per cell: index of the first step whose perimeter
                     contains the cell centre, -1 if none. Step 0's
                     perimeter contains everything burned before it.
    arrival_hours    per cell: that step's `hours`, with steps before t0
                     clamped to 0.0 ("burned at or before t0"), -1 if none.
                     Same convention as truth.json: the mask at time h is
                     `arrival_hours >= 0 and arrival_hours <= h`.
    fireline_steps   [{step, cells}] for steps with an active fire line in
                     the grid: the sorted cell indices the line passes
                     through (every cell touched). The line lies on the
                     FEDS perimeter, which is the hull of the detections
                     pushed out 187.5 m; it is not on our truth's edge.
    newfirepix       [{step, cells, frp_mw, hours}] for steps with new fire
                     pixels in the grid: the cell holding each detection's
                     centre (a detection is about 375 m, 12 cells, across),
                     its fire radiative power in MW and its own UTC time in
                     hours since t0 (null where the detection could not be
                     found in the all-pixels file).

Known error of the product (Chen et al. 2022): the perimeter is a 1 km
alpha hull of all detections so far plus a 187.5 m buffer; areas between
detections count as burned (about 9 % of the interior was unburned
islands against MCD64A1; total area 1.09 times FRAP's over California in
2018, per-fire IoU 0.71-0.93). Successive perimeters are not strictly
nested; `arrival_step` uses the first step that contains the cell.

Comparison (`--compare`), all on stdout as markdown. Per fire, for each of
our observation times: the IoU and area ratio (FEDS / ours) between our
mask and the cumulative FEDS mask at the step nearest in time, and the
step within 36 h either side that gives the best IoU (`*` where that is
the last step in range, so the shift is only a bound). Then two timing
tables over all fires (`timing()` below): the IoU against the FEDS step
labelled D-1 PM ... D+2 AM for a truth mask labelled date D, and the
times of the FEDS detections that move the FEDS edge against the time
our truth gives the same cell. Both say what real time a truth mask
labelled "24 k hours" belongs to.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_feds.py [fire ...]             # fetch, write feds.json
    validation/.venv/bin/python validation/scripts/fetch_feds.py --compare [fire ...]   # and print the comparison
    validation/.venv/bin/python validation/scripts/fetch_feds.py --compare-only         # tables from the written files
    validation/.venv/bin/python validation/scripts/fetch_feds.py --refresh              # ignore the cached subsets

Needs geopandas, pyogrio, shapely, rasterio, pyproj, pandas (validation/.venv).
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import statistics
import sys
import urllib.request
from pathlib import Path

USER_AGENT = "python-geodata-client/1.0"
os.environ.setdefault("GDAL_HTTP_USERAGENT", USER_AGENT)
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "4")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "3")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".fgb,content")
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shapely  # noqa: E402
from pyproj import Transformer  # noqa: E402
from pyproj.enums import TransformDirection  # noqa: E402
from pyproj.transformer import TransformerGroup  # noqa: E402
from rasterio import features  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCEN = DATA / "scenarios"
VARIANT = DATA / "scenario_variants" / "prefire_lf2016"
FEDS = DATA / "feds"
RAW = FEDS / "raw"
SUBSET = FEDS / "subset"
RECORD = "22921773"
RECORD_URL = f"https://zenodo.org/records/{RECORD}"
API = f"https://zenodo.org/api/records/{RECORD}"
GRID_CRS = "EPSG:3310"
FEDS_CRS = "EPSG:9311"
LAYERS = ("perimeter", "fireline", "newfirepix")
FIRES = ["Bear_2020", "Brattain_2020", "Buck_2017", "Chimney_2016", "Ferguson_2018", "Pier_2017"]
FORMAT_VERSION = 1
PAD_H = 60.0              # steps kept this far outside [t0, last observation]
SHIFT_H = 36.0            # the best-shift search looks this far either side of an observation
BBOX_MARGIN_M = 1000.0    # the box read from the source is the grid plus this
# Local solar time of the two S-NPP overpasses as the all-pixels files show it (medians over
# the western US, 2017); only used for a step with no detection in the box and no better offset.
NOMINAL_LST_H = {"AM": 1.85, "PM": 13.0}
KEEP_SHARE_OF_OURS = 0.05
KEEP_SHARE_OF_FEDS = 0.5
PIXEL_COLS = ["Lat", "Lon", "FRP", "datetime", "ampm", "x", "y", "t", "fid", "in_fline"]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def iso(t: dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class Grid:
    """One fire's grid, placed as fetch_weather.py places it, with its truth."""

    def __init__(self, name: str):
        self.name = name
        a = json.loads((VARIANT / name / "scenario.json").read_text())
        b = json.loads((SCEN / name / "scenario.json").read_text())
        if a["grid"] != b["grid"] or a["t0_utc"] != b["t0_utc"]:
            raise SystemExit(f"{name}: scenarios/ and scenario_variants/prefire_lf2016/ do not share a grid or t0; "
                             f"{a['grid']} {a['t0_utc']} against {b['grid']} {b['t0_utc']}")
        g = a["grid"]
        if g["crs"] != GRID_CRS:
            raise SystemExit(f"{name}: grid CRS {g['crs']}, expected {GRID_CRS}")
        self.w, self.h, self.cell = int(g["width"]), int(g["height"]), float(g["cell_size_m"])
        self.origin = [float(v) for v in g["origin"]]
        self.t0_utc = a["t0_utc"]
        self.t0 = dt.datetime.strptime(a["t0_utc"], "%Y-%m-%dT%H:%M:%SZ")
        ta = json.loads((VARIANT / name / "truth.json").read_text())
        tb = json.loads((SCEN / name / "truth.json").read_text())
        self.same_truth = ta["observed_at"] == tb["observed_at"] and ta["arrival_hours"] == tb["arrival_hours"]
        self.observed_at = [float(v) for v in ta["observed_at"]]
        self.arrival = np.asarray(ta["arrival_hours"], dtype=float).reshape(self.h, self.w)
        self.west, self.north, self.placed_from = self._upper_left()
        self.east, self.south = self.west + self.cell * self.w, self.north - self.cell * self.h
        self.transform = from_origin(self.west, self.north, self.cell, self.cell)
        # The truth mask's own south-west corner, placed this way, must be scenario.json's origin.
        rows, cols = np.nonzero(self.arrival >= 0)
        sw = (self.west + self.cell * cols.min(), self.north - self.cell * (rows.max() + 1))
        self.origin_miss_m = (sw[0] - self.origin[0], sw[1] - self.origin[1])
        if max(abs(v) for v in self.origin_miss_m) > 2 * self.cell:
            raise SystemExit(f"{name}: the truth mask's south-west corner {sw} is not at scenario origin {self.origin}; "
                             "the grid placement is not understood, stopping")
        lonlat = Transformer.from_crs(GRID_CRS, "EPSG:4326", always_xy=True)
        self.centre_lonlat = lonlat.transform((self.west + self.east) / 2, (self.south + self.north) / 2)
        self.burn_centre_lonlat = lonlat.transform(self.west + self.cell * (cols.mean() + 0.5),
                                                   self.north - self.cell * (rows.mean() + 0.5))

    def _upper_left(self):
        placed = DATA / "landfire" / self.name / "lf2016.json"
        if placed.exists():
            west, north = json.loads(placed.read_text())["grid"]["upper_left"]
            return float(west), float(north), "landfire/lf2016.json grid.upper_left"
        import h5py
        with h5py.File(DATA / "dataset.hdf5", "r") as pack:
            west, _, _, north = (float(x) for x in pack[self.name].attrs["buffered_bounds_in_3310"])
        return west, north, "dataset.hdf5 buffered_bounds_in_3310"

    def box_in(self, crs: str, margin: float = 0.0) -> tuple:
        """The grid's extent (plus `margin` metres) as a bounding box in `crs`, edges densified."""
        tr = Transformer.from_crs(GRID_CRS, crs, always_xy=True)
        xs = np.linspace(self.west - margin, self.east + margin, 41)
        ys = np.linspace(self.south - margin, self.north + margin, 41)
        x, y = tr.transform(*np.meshgrid(xs, ys))
        return float(x.min()), float(y.min()), float(x.max()), float(y.max())

    def cell_index(self, x: np.ndarray, y: np.ndarray):
        """Cell index of points in grid coordinates, and which of them are inside the grid."""
        col = np.floor((x - self.west) / self.cell).astype(np.int64)
        row = np.floor((self.north - y) / self.cell).astype(np.int64)
        inside = (col >= 0) & (col < self.w) & (row >= 0) & (row < self.h)
        return row * self.w + col, inside


# ---------------------------------------------------------------------------------------------
# Source

_record = None


def record() -> dict:
    global _record
    if _record is None:
        req = urllib.request.Request(API, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=120) as r:
            _record = json.load(r)
    return _record


def download(key: str) -> Path:
    """The whole file `key` of the record in RAW, md5 checked against the record. One connection."""
    dest = RAW / key
    if dest.exists():
        return dest
    entry = next((f for f in record()["files"] if f["key"] == key), None)
    if entry is None:
        raise SystemExit(f"{key} is not in Zenodo record {RECORD}; the record's files are "
                         f"{sorted(f['key'] for f in record()['files'])[:6]} ...")
    RAW.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    log(f"  downloading {key} ({entry['size'] / 1e6:.0f} MB)")
    md5 = hashlib.md5()
    req = urllib.request.Request(entry["links"]["self"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as r, open(part, "wb") as out:
        while chunk := r.read(1 << 20):
            md5.update(chunk)
            out.write(chunk)
    if entry.get("checksum", "").startswith("md5:") and md5.hexdigest() != entry["checksum"][4:]:
        part.unlink()
        raise SystemExit(f"{key}: md5 {md5.hexdigest()} is not the record's {entry['checksum']}")
    part.rename(dest)
    return dest


def layer_source(year: int, layer: str) -> str:
    key = f"feds_{year}_lf_{layer}.fgb"
    return str(RAW / key) if (RAW / key).exists() else f"/vsicurl/{API}/files/{key}/content"


def read_subset(grid: Grid, refresh: bool) -> tuple[dict, pd.DataFrame, dict]:
    """The three layers and the detections inside the fire's box, from the cache or the source."""
    folder = SUBSET / grid.name
    meta_path = folder / "meta.json"
    box = grid.box_in(FEDS_CRS, BBOX_MARGIN_M)
    last = grid.t0 + dt.timedelta(hours=grid.observed_at[-1] + PAD_H)
    years = sorted({(grid.t0 - dt.timedelta(hours=PAD_H)).year, last.year})
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else None
    if refresh or meta is None or not np.allclose(meta["box_epsg9311"], box, atol=0.01) or meta["years"] != years:
        folder.mkdir(parents=True, exist_ok=True)
        meta = {"retrieved": dt.date.today().isoformat(), "record": RECORD_URL, "years": years,
                "box_epsg9311": list(box), "features": {}, "sources": {}}
        for layer in LAYERS:
            parts = []
            for year in years:
                src = layer_source(year, layer)
                log(f"  reading {layer} {year} in the box from {'the local file' if not src.startswith('/vsi') else 'Zenodo'}")
                parts.append(gpd.read_file(src, bbox=box, engine="pyogrio"))
                meta["sources"][f"{layer}_{year}"] = src.replace("/vsicurl/", "")
            g = pd.concat(parts, ignore_index=True) if len(parts) > 1 else parts[0]
            meta["features"][layer] = len(g)
            path = folder / f"{layer}.fgb"
            path.unlink(missing_ok=True)
            if len(g):
                g.to_file(path, driver="FlatGeobuf", engine="pyogrio")
        chunks = []
        for year in years:
            raw = download(f"feds_allpixels_{year}1231_PM.csv")
            for chunk in pd.read_csv(raw, usecols=PIXEL_COLS, chunksize=500_000, dtype={"t": str, "datetime": str, "in_fline": str}):
                keep = (chunk.x >= box[0]) & (chunk.x <= box[2]) & (chunk.y >= box[1]) & (chunk.y <= box[3])
                chunks.append(chunk[keep])
        pix = pd.concat(chunks, ignore_index=True)[PIXEL_COLS]
        pix.to_csv(folder / "allpixels.csv", index=False)
        meta["features"]["allpixels"] = len(pix)
        meta_path.write_text(json.dumps(meta, indent=1))
    layers = {}
    for layer in LAYERS:
        path = folder / f"{layer}.fgb"
        if meta["features"][layer]:
            g = gpd.read_file(path, engine="pyogrio")
            g["label"] = pd.to_datetime(g["t"], format="mixed")
            g["fireID"] = g["fireID"].astype(np.int64)
            layers[layer] = g
        else:
            layers[layer] = None
    pix = pd.read_csv(folder / "allpixels.csv", dtype={"t": str, "datetime": str, "in_fline": str})
    pix["label"] = pd.to_datetime(pix["t"], format="mixed")
    pix["utc"] = pd.to_datetime(pix["datetime"], format="mixed")
    return layers, pix, meta


def feds_to_grid(pix: pd.DataFrame):
    """Functions taking FEDS x/y to grid x/y and to lon/lat, the datum shift recovered from the detections."""
    group = TransformerGroup("EPSG:4326", FEDS_CRS, always_xy=True)
    if len(pix):
        best = None
        for tr in group.transformers:
            x, y = tr.transform(pix.Lon.values, pix.Lat.values)
            err = float(np.hypot(x - pix.x.values, y - pix.y.values).max())
            if best is None or err < best[0]:
                best = (err, tr)
        err, forward = best
        if err > 0.5:
            raise SystemExit(f"no PROJ transformation reproduces FEDS x/y from lon/lat (best {err:.2f} m, {forward.description})")
        how = f"{forward.description}; reproduces the x/y of {len(pix)} detections in the box from their lon/lat to {err:.4f} m"
    else:
        forward = next(tr for tr in group.transformers if "NAD27 to WGS 84 (6)" in tr.description)
        err, how = None, f"{forward.description}; not checked, no detections in the box"
    to_3310 = Transformer.from_crs("EPSG:4326", GRID_CRS, always_xy=True)

    def lonlat(x, y):
        return forward.transform(x, y, direction=TransformDirection.INVERSE)

    def grid_xy(coords: np.ndarray) -> np.ndarray:
        lon, lat = lonlat(coords[:, 0], coords[:, 1])
        return np.column_stack(to_3310.transform(lon, lat))

    return grid_xy, how, err


# ---------------------------------------------------------------------------------------------
# One fire

def nominal_hours(grid: Grid, label: pd.Timestamp) -> float:
    """Hours since t0 of a step from its label alone (local solar overpass time at the grid's longitude)."""
    ampm = "AM" if label.hour < 12 else "PM"
    local = label.normalize() + pd.Timedelta(hours=NOMINAL_LST_H[ampm])
    return ((local - pd.Timestamp(grid.t0)).total_seconds() / 3600.0) - grid.centre_lonlat[0] / 15.0


def raster(geoms, grid: Grid, all_touched: bool = False) -> np.ndarray:
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros((grid.h, grid.w), dtype=bool)
    return features.rasterize([(g, 1) for g in geoms], out_shape=(grid.h, grid.w), transform=grid.transform,
                              fill=0, all_touched=all_touched, dtype="uint8").astype(bool)


def build(grid: Grid, refresh: bool) -> dict:
    layers, pix, meta = read_subset(grid, refresh)
    perim = layers["perimeter"]
    if perim is None:
        raise SystemExit(f"{grid.name}: no FEDS perimeter in the grid's box in {meta['years']}; nothing written")
    grid_xy, how, err = feds_to_grid(pix)
    last = grid.observed_at[-1]
    ours = grid.arrival >= 0

    for name, g in layers.items():
        if g is not None:
            g["nominal_h"] = [nominal_hours(grid, t) for t in g["label"]]
            if name != "newfirepix":   # the detections stay in FEDS x/y until they are looked up
                g["geometry"] = shapely.transform(g.geometry.values, grid_xy)
    window = perim[(perim.nominal_h >= -PAD_H - 12) & (perim.nominal_h <= last + PAD_H + 12)]

    # Which objects are this fire.
    objects = []
    for fid, rows in window.groupby("fireID"):
        upto = rows[rows.nominal_h <= last + 12]
        foot = raster(upto.geometry.values, grid)
        both = int((foot & ours).sum())
        obj = {"fire_id": int(fid), "merge_ids": sorted({int(v) for v in rows.mergeid}),
               "t_st": str(rows.t_st.min())[:19], "first_label_in_window": rows.t.min(), "last_label_in_window": rows.t.max(),
               "steps_in_window": int(len(rows)),
               "farea_km2_at_last_step": round(float(rows.sort_values("label").farea.iloc[-1]), 2),
               "in_grid_km2": round(float(foot.sum()) * grid.cell ** 2 / 1e6, 2),
               "share_of_our_final_mask": round(both / max(int(ours.sum()), 1), 4),
               "share_of_its_in_grid_area_inside_ours": round(both / max(int(foot.sum()), 1), 4)}
        obj["kept"] = bool(obj["share_of_our_final_mask"] >= KEEP_SHARE_OF_OURS
                           or (foot.any() and obj["share_of_its_in_grid_area_inside_ours"] >= KEEP_SHARE_OF_FEDS))
        objects.append(obj)
    objects.sort(key=lambda o: -o["share_of_our_final_mask"])
    ids = [o["fire_id"] for o in objects if o["kept"]]
    if not ids:
        raise SystemExit(f"{grid.name}: no FEDS object overlaps the truth mask; candidates {objects}; nothing written")

    kept = {name: (g[g.fireID.isin(ids)] if g is not None else None) for name, g in layers.items()}
    kperim = window[window.fireID.isin(ids)]
    labels = sorted(kperim.label.unique())

    # Real time of each step: the detections of that step in the box, whichever object they belong to.
    seen = {label: rows.utc for label, rows in pix.groupby("label")}
    offsets = {"AM": [], "PM": []}
    for label, utc in seen.items():
        offsets["AM" if label.hour < 12 else "PM"].append((utc.median() - label).total_seconds() / 3600.0)
    t0 = pd.Timestamp(grid.t0)
    steps = []
    for label in labels:
        ampm = "AM" if label.hour < 12 else "PM"
        if label in seen:
            utc, first, lastseen, source = seen[label].median(), seen[label].min(), seen[label].max(), "pixels"
        elif offsets[ampm]:
            utc, first, lastseen, source = label + pd.Timedelta(hours=statistics.median(offsets[ampm])), None, None, "nominal"
        else:
            utc, first, lastseen, source = t0 + pd.Timedelta(hours=nominal_hours(grid, label)), None, None, "nominal"
        utc = utc.round("s")
        steps.append({"label": label, "ampm": ampm, "utc_ts": utc, "hours": round((utc - t0).total_seconds() / 3600.0, 2),
                      "utc_source": source, "utc_first": first, "utc_last": lastseen})
    steps = [s for s in steps if -PAD_H <= s["hours"] <= last + PAD_H]
    labels = [s["label"] for s in steps]
    expected = int(round((labels[-1] - labels[0]).total_seconds() / 43200.0)) + 1

    # Detections by position and step, to give each new fire pixel its FRP and time.
    by_place = {}
    for lab, x, y, frp, utc in zip(pix.label, pix.x, pix.y, pix.FRP, pix.utc):
        by_place[(lab, round(x, 1), round(y, 1))] = (float(frp), round((utc - t0).total_seconds() / 3600.0, 2))

    arrival_step = np.full((grid.h, grid.w), -1, dtype=np.int32)
    retreat_max = 0
    fireline_steps, newfirepix = [], []
    matched = unmatched = 0
    for i, s in enumerate(steps):
        rows = kperim[kperim.label == s["label"]]
        mask = raster(rows.geometry.values, grid)
        retreat_max = max(retreat_max, int(((arrival_step >= 0) & ~mask).sum()))
        arrival_step[mask & (arrival_step < 0)] = i
        n_new = int(rows.n_newpixels.sum())
        s.update(index=i, farea_km2=round(float(rows.farea.sum()), 3), flinelen_km=round(float(rows.flinelen.sum()), 3),
                 n_newpixels=n_new,
                 mean_frp_mw=round(float((rows.meanFRP * rows.n_newpixels).sum() / n_new), 2) if n_new else None,
                 area_km2_in_grid=round(float((arrival_step >= 0).sum()) * grid.cell ** 2 / 1e6, 3),
                 fireline_cells=0, newpix_in_grid=0, fireline_in_feds=False)
        fl = kept["fireline"]
        if fl is not None:
            lines = [g for g in fl[fl.label == s["label"]].geometry.values if g is not None and not g.is_empty]
            s["fireline_in_feds"] = bool(lines)
            cells = np.flatnonzero(raster(lines, grid, all_touched=True))
            if len(cells):
                s["fireline_cells"] = int(len(cells))
                fireline_steps.append({"step": i, "cells": cells.tolist()})
        nf = kept["newfirepix"]
        if nf is not None:
            geoms = [g for g in nf[nf.label == s["label"]].geometry.values if g is not None and not g.is_empty]
            if geoms:
                src = shapely.get_coordinates(geoms)   # still FEDS x/y: the key the detections are looked up by
                xy = grid_xy(src)
                idx, inside = grid.cell_index(xy[:, 0], xy[:, 1])
                cells, frp, hours = [], [], []
                for k in np.flatnonzero(inside):
                    hit = by_place.get((s["label"], round(src[k, 0], 1), round(src[k, 1], 1)))
                    matched, unmatched = matched + (hit is not None), unmatched + (hit is None)
                    cells.append(int(idx[k]))
                    frp.append(hit[0] if hit else None)
                    hours.append(hit[1] if hit else None)
                if cells:
                    order = np.argsort(cells, kind="stable")
                    s["newpix_in_grid"] = len(cells)
                    newfirepix.append({"step": i, "cells": [cells[k] for k in order], "frp_mw": [frp[k] for k in order],
                                       "hours": [hours[k] for k in order]})

    hours_of = [max(s["hours"], 0.0) for s in steps]
    flat = arrival_step.ravel().tolist()
    arrival_hours = [hours_of[i] if i >= 0 else -1 for i in flat]

    in_window = [s for s in steps if 0.0 <= s["hours"] <= last]
    summary = {
        "steps_total": len(steps), "steps_in_our_window": len(in_window),
        "steps_missing_in_feds": expected - len(steps),
        "steps_with_real_time": sum(s["utc_source"] == "pixels" for s in steps),
        "fireline_share_in_feds": round(sum(s["fireline_in_feds"] for s in in_window) / max(len(in_window), 1), 3),
        "fireline_share_in_grid": round(sum(s["fireline_cells"] > 0 for s in in_window) / max(len(in_window), 1), 3),
        "newpix_share_in_grid": round(sum(s["newpix_in_grid"] > 0 for s in in_window) / max(len(in_window), 1), 3),
        "newpix_with_frp": matched, "newpix_without_frp": unmatched,
        "largest_perimeter_retreat_km2": round(retreat_max * grid.cell ** 2 / 1e6, 3),
        "median_utc_offset_from_label_h": {k: round(statistics.median(v), 2) if v else None for k, v in offsets.items()},
    }
    out_steps = [{"index": s["index"], "label": s["label"].strftime("%Y-%m-%dT%H:%M:%S"), "ampm": s["ampm"],
                  "utc": iso(s["utc_ts"].to_pydatetime()), "hours": s["hours"], "utc_source": s["utc_source"],
                  "utc_first": iso(s["utc_first"].to_pydatetime()) if s["utc_first"] is not None else None,
                  "utc_last": iso(s["utc_last"].to_pydatetime()) if s["utc_last"] is not None else None,
                  "farea_km2": s["farea_km2"], "flinelen_km": s["flinelen_km"], "n_newpixels": s["n_newpixels"],
                  "mean_frp_mw": s["mean_frp_mw"], "area_km2_in_grid": s["area_km2_in_grid"],
                  "fireline_cells": s["fireline_cells"], "newpix_in_grid": s["newpix_in_grid"]} for s in steps]
    return {
        "format_version": FORMAT_VERSION,
        "fire": grid.name,
        "t0_utc": grid.t0_utc,
        "time_unit": "hours_since_t0",
        "grid": {"width": grid.w, "height": grid.h, "cell_size_m": grid.cell, "crs": GRID_CRS,
                 "upper_left": [grid.west, grid.north], "upper_left_from": grid.placed_from,
                 "centre_lonlat": [round(v, 5) for v in grid.centre_lonlat]},
        "feds_fire_ids": ids,
        "feds_objects": objects,
        "provenance": {
            "source": "Fire Events Data Suite (FEDS) CONUS Archive 2012-2025, large-fire files",
            "source_url": RECORD_URL,
            "doi": "10.5281/zenodo.22921773",
            "license": "CC-BY-4.0",
            "version": "FEDS algorithm v1.4.1; S-NPP VIIRS VNP14IMGML collection 2",
            "files": sorted(meta["sources"].values()) + [f"{API}/files/feds_allpixels_{y}1231_PM.csv/content" for y in meta["years"]],
            "retrieved": meta["retrieved"],
            "converter": "validation/scripts/fetch_feds.py",
            "method": ("Chen et al. 2022, Sci. Data 9:249, doi 10.1038/s41597-022-01343-0. Every 12 h the detections of a fire "
                       "object so far are wrapped in an alpha hull (alpha = 1 km) and buffered by 187.5 m; the active fire line "
                       "is the part of that perimeter near the step's new detections. Here each perimeter is rasterised by "
                       "cell centre, the fire line by every cell it touches, the detections by the cell holding their centre."),
            "known_error": ("Perimeter = 1 km alpha hull + 187.5 m buffer of 375 m detections; unburned islands count as burned "
                            "(about 9 % of the interior against MCD64A1); total area 1.09 x FRAP over California 2018 and "
                            "per-fire IoU 0.71-0.93 against FRAP/NIFC (Chen et al. 2022). Over-mapping of 20-30 % against "
                            "infrared perimeters is quoted in the ticket (DS-011), not checked here. Cloud and smoke hide "
                            "detections; a step without detections repeats the previous perimeter."),
            "time_convention": ("FEDS `t` (steps[].label) is a local-solar half-day bin, not UTC: T00:00 = the night overpass, "
                                "T12:00 = the afternoon overpass of that local date. steps[].utc is the median UTC time of the "
                                "detections of that step inside the box; `nominal` steps use the fire's median offset."),
            "coordinate_transformation": f"EPSG:9311 -> WGS 84 by the inverse of [{how}]; WGS 84 -> EPSG:3310 by PROJ default",
            "coordinate_check_m": err,
            "matching": (f"objects with a perimeter in the grid box within {PAD_H:.0f} h of our record; kept if covering >= "
                         f"{KEEP_SHARE_OF_OURS:.0%} of our final mask or >= {KEEP_SHARE_OF_FEDS:.0%} inside it"),
        },
        "summary": summary,
        "steps": out_steps,
        "arrival_step": flat,
        "arrival_hours": arrival_hours,
        "fireline_steps": fireline_steps,
        "newfirepix": newfirepix,
    }


# ---------------------------------------------------------------------------------------------
# Comparison with the truth

def compare(grid: Grid, feds: dict) -> dict:
    """Our mask at each observation against the cumulative FEDS mask at the nearest and at the best step."""
    arrival_step = np.asarray(feds["arrival_step"], dtype=np.int32).reshape(grid.h, grid.w)
    hours = np.array([s["hours"] for s in feds["steps"]])
    km2 = grid.cell ** 2 / 1e6
    burned = arrival_step >= 0
    # Cells of ours and of both, by FEDS step, so each IoU is three sums.
    feds_by_step = np.bincount(arrival_step[burned], minlength=len(hours)).cumsum()
    rows = []
    for h in grid.observed_at:
        ours = (grid.arrival >= 0) & (grid.arrival <= h)
        n_ours = int(ours.sum())
        both_by_step = np.bincount(arrival_step[ours & burned], minlength=len(hours)).cumsum()
        union = feds_by_step + n_ours - both_by_step
        iou = np.where(union > 0, both_by_step / np.maximum(union, 1), 0.0)
        near = int(np.argmin(np.abs(hours - h)))
        reach = np.flatnonzero(np.abs(hours - h) <= SHIFT_H)
        best = int(reach[np.argmax(iou[reach])]) if len(reach) else near
        at_bound = bool(len(reach)) and best in (int(reach[0]), int(reach[-1])) and 0 < best < len(hours) - 1
        rows.append({"hours": h, "utc": iso(grid.t0 + dt.timedelta(hours=h)), "ours_km2": n_ours * km2,
                     "near": near, "near_dt": float(hours[near] - h), "feds_km2": float(feds_by_step[near]) * km2,
                     "iou": float(iou[near]), "ratio": float(feds_by_step[near]) / n_ours if n_ours else float("nan"),
                     "best": best, "shift": float(hours[best] - h), "best_iou": float(iou[best]), "at_bound": at_bound,
                     "best_ratio": float(feds_by_step[best]) / n_ours if n_ours else float("nan")})
    return {"rows": rows,
            "mean_iou": float(np.mean([r["iou"] for r in rows])),
            "mean_ratio": float(np.nanmean([r["ratio"] for r in rows])),
            "median_shift": float(np.median([r["shift"] for r in rows])),
            "mean_best_iou": float(np.mean([r["best_iou"] for r in rows]))}


TIMING_CLASSES = [(-1, "PM"), (0, "AM"), (0, "PM"), (1, "AM"), (1, "PM"), (2, "AM")]


def class_name(day: int, ampm: str) -> str:
    return f"D{day:+d} {ampm}".replace("D+0", "D")


def timing(grid: Grid, feds: dict) -> dict:
    """What real time a truth mask labelled date D (t0 + 24 k hours) belongs to, two ways.

    `iou`: mean IoU (and mean area ratio) of our mask at D against the cumulative FEDS mask at the step
    labelled D-1 PM ... D+2 AM, over the observations in which our fire grew by at least 2 % of its final
    area (a mask that is not growing matches every step equally).
    `pixels`: the FEDS detections that push the FEDS perimeter out (their cell first enters the FEDS mask
    at that step), sorted by their step relative to the date D on which our truth first marks the same
    cell, and the median of (detection UTC - our arrival time).
    """
    steps = feds["steps"]
    arrival_step = np.asarray(feds["arrival_step"], dtype=np.int32)
    ours_arrival = grid.arrival.ravel()
    labels = {pd.Timestamp(s["label"]): s["index"] for s in steps}
    t0 = pd.Timestamp(grid.t0)
    burned = arrival_step >= 0
    feds_by_step = np.bincount(arrival_step[burned], minlength=len(steps)).cumsum()
    final = int((ours_arrival >= 0).sum())
    iou = {c: [] for c in TIMING_CLASSES}
    ratio = {c: [] for c in TIMING_CLASSES}
    before, n_obs = 0, 0
    for h in grid.observed_at:
        ours = (ours_arrival >= 0) & (ours_arrival <= h)
        n_ours = int(ours.sum())
        grew, before = n_ours - before, n_ours
        if h == 0 or grew < 0.02 * final:
            continue
        n_obs += 1
        both_by_step = np.bincount(arrival_step[ours & burned], minlength=len(steps)).cumsum()
        day = (t0 + pd.Timedelta(hours=h)).normalize()
        for c in TIMING_CLASSES:
            i = labels.get(day + pd.Timedelta(days=c[0], hours=0 if c[1] == "AM" else 12))
            if i is not None:
                union = feds_by_step[i] + n_ours - both_by_step[i]
                iou[c].append(both_by_step[i] / union if union else 0.0)
                ratio[c].append(feds_by_step[i] / n_ours)
    count = {c: 0 for c in TIMING_CLASSES}
    earlier = later = 0
    deltas = []
    for group in feds["newfirepix"]:
        step = steps[group["step"]]
        label = pd.Timestamp(step["label"]).normalize()
        for cell, hours in zip(group["cells"], group["hours"]):
            a = ours_arrival[cell]
            if a <= 0 or group["step"] == 0 or arrival_step[cell] != group["step"]:
                continue   # not ours, burned by t0 (no date to compare), or not a detection that moved the FEDS edge
            c = ((label - (t0 + pd.Timedelta(hours=float(a))).normalize()).days, step["ampm"])
            if c in count:
                count[c] += 1
            elif c < TIMING_CLASSES[0]:
                earlier += 1
            else:
                later += 1
            deltas.append((hours if hours is not None else step["hours"]) - a)
    n = max(len(deltas), 1)
    return {"n_obs": n_obs, "iou": {c: float(np.mean(v)) if v else None for c, v in iou.items()},
            "ratio": {c: float(np.mean(v)) if v else None for c, v in ratio.items()},
            "n_pixels": len(deltas), "earlier": earlier / n, "later": later / n,
            "pixels": {c: v / n for c, v in count.items()},
            "median_delta_h": float(np.median(deltas)) if deltas else None}


def print_timing(rows: list):
    names = [class_name(*c) for c in TIMING_CLASSES]
    print("\n### What time a truth mask labelled date D belongs to\n")
    print("Mean IoU (mean area FEDS/ours) of our mask at date D against the cumulative FEDS mask at each step, growth days only:\n")
    print("| fire | growth days | " + " | ".join(names) + " |")
    print("|---|---:|" + "---:|" * len(names))
    for name, t in rows:
        print(f"| {name} | {t['n_obs']} | " + " | ".join(
            "-" if t["iou"][c] is None else f"{t['iou'][c]:.3f} ({t['ratio'][c]:.2f})" for c in TIMING_CLASSES) + " |")
    print("\nFEDS detections that push the FEDS perimeter out, by their step relative to the date D our truth gives the same cell:\n")
    print("| fire | detections | earlier | " + " | ".join(names) + " | later | median (detection UTC - our arrival) h |")
    print("|---|---:|---:|" + "---:|" * len(names) + "---:|---:|")
    for name, t in rows:
        med = "-" if t["median_delta_h"] is None else f"{t['median_delta_h']:+.1f}"
        print(f"| {name} | {t['n_pixels']} | {t['earlier']:.1%} | " + " | ".join(f"{t['pixels'][c]:.1%}" for c in TIMING_CLASSES)
              + f" | {t['later']:.1%} | {med} |")


def print_comparison(grid: Grid, feds: dict):
    c, s, steps = compare(grid, feds), feds["summary"], feds["steps"]
    print(f"\n### {grid.name}\n")
    print(f"FEDS fire id(s) {feds['feds_fire_ids']} (the files carry no fire name); grid centre lon/lat "
          f"{grid.centre_lonlat[0]:.4f}, {grid.centre_lonlat[1]:.4f}; {s['steps_in_our_window']} FEDS steps in our record "
          f"(0 to {grid.observed_at[-1]:.0f} h), {s['steps_total']} with the {PAD_H:.0f} h margins, {s['steps_missing_in_feds']} missing; "
          f"active fire line non-empty at {s['fireline_share_in_feds']:.0%} of the steps in our record "
          f"({s['fireline_share_in_grid']:.0%} with cells in the grid), new fire pixels in the grid at {s['newpix_share_in_grid']:.0%}.\n")
    print("| obs h | obs UTC (nominal) | ours km2 | nearest FEDS step (local label) | its UTC - obs h | FEDS km2 | IoU | area FEDS/ours "
          "| best step | best shift h | best IoU |")
    print("|---:|---|---:|---|---:|---:|---:|---:|---|---:|---:|")
    for r in c["rows"]:
        near, best = steps[r["near"]], steps[r["best"]]
        print(f"| {r['hours']:.0f} | {r['utc'][:13]}Z | {r['ours_km2']:.1f} | {near['label'][:13]} {near['ampm']} | {r['near_dt']:+.1f} "
              f"| {r['feds_km2']:.1f} | {r['iou']:.3f} | {r['ratio']:.2f} | {best['label'][:13]} {best['ampm']} "
              f"| {r['shift']:+.1f}{'*' if r['at_bound'] else ''} | {r['best_iou']:.3f} |")
    print(f"\nOverall: mean IoU {c['mean_iou']:.3f}, mean area ratio {c['mean_ratio']:.2f}, median best shift {c['median_shift']:+.1f} h "
          f"(mean IoU at the best step {c['mean_best_iou']:.3f}). `*`: the best step is the last one within {SHIFT_H:.0f} h, "
          f"so the shift is a bound, not an optimum ({sum(r['at_bound'] for r in c['rows'])} of {len(c['rows'])}).")
    return c


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("fires", nargs="*", default=FIRES)
    ap.add_argument("--compare", action="store_true", help="print the comparison with truth.json after writing")
    ap.add_argument("--compare-only", action="store_true", help="no fetch, no write: tables from the feds.json already there")
    ap.add_argument("--refresh", action="store_true", help="read the source again instead of the cached subsets")
    args = ap.parse_args()
    overall = []
    for name in args.fires:
        if name not in FIRES:
            raise SystemExit(f"unknown fire {name}; one of {FIRES}")
        grid = Grid(name)
        log(f"{name}: grid {grid.w} x {grid.h}, upper left ({grid.west:.1f}, {grid.north:.1f}) from {grid.placed_from}; "
            f"truth corner misses scenario origin by ({grid.origin_miss_m[0]:+.1f}, {grid.origin_miss_m[1]:+.1f}) m; "
            f"scenarios/ and prefire_lf2016/ share grid and t0, truth {'identical' if grid.same_truth else 'DIFFERENT'}")
        targets = [VARIANT / name / "feds.json", SCEN / name / "feds.json"]
        if args.compare_only:
            feds = json.loads(targets[0].read_text())
        else:
            feds = build(grid, args.refresh)
            text = json.dumps(feds, separators=(",", ":"))
            for path in targets:
                path.write_text(text)
            s = feds["summary"]
            log(f"  ids {feds['feds_fire_ids']}; {s['steps_total']} steps ({s['steps_in_our_window']} in our record, "
                f"{s['steps_missing_in_feds']} missing, {s['steps_with_real_time']} with real times); "
                f"new pixels with FRP {s['newpix_with_frp']}, without {s['newpix_without_frp']}; "
                f"transformation check {feds['provenance']['coordinate_check_m']} m")
            for o in feds["feds_objects"]:
                log(f"  candidate {o['fire_id']}: {'KEPT' if o['kept'] else 'dropped'}, covers {o['share_of_our_final_mask']:.1%} of ours, "
                    f"{o['share_of_its_in_grid_area_inside_ours']:.1%} of its {o['in_grid_km2']} km2 in the grid is inside ours, "
                    f"t_st {o['t_st']}, FEDS area {o['farea_km2_at_last_step']} km2 at {o['last_label_in_window']}")
            for path in targets:
                log(f"  wrote {path.relative_to(ROOT.parent)} ({path.stat().st_size / 1e6:.1f} MB)")
        if args.compare or args.compare_only:
            c = print_comparison(grid, feds)
            overall.append((name, feds, c, timing(grid, feds)))
    if overall:
        print("\n### All fires\n")
        print("| fire | FEDS id(s) | steps in record | fire line non-empty | mean IoU | mean area FEDS/ours | median best shift h | mean IoU at best |")
        print("|---|---|---:|---:|---:|---:|---:|---:|")
        for name, feds, c, _ in overall:
            s = feds["summary"]
            print(f"| {name} | {', '.join(str(i) for i in feds['feds_fire_ids'])} | {s['steps_in_our_window']} | {s['fireline_share_in_feds']:.0%} "
                  f"| {c['mean_iou']:.3f} | {c['mean_ratio']:.2f} | {c['median_shift']:+.1f} | {c['mean_best_iou']:.3f} |")

        print_timing([(name, t) for name, _, _, t in overall])


if __name__ == "__main__":
    main()
