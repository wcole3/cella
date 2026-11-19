#!/usr/bin/env python
"""An out-of-sample set of about 100 large western-US fires from the FEDS archive, one compact raster file per fire (DS-018).

Why: the validation campaign has six fires, and on those six the best forecaster of the next day's fire is a rule
with no model in it. Six fires are too few to trust that. The FEDS archive tracks every fire over 4 km2 in the
conterminous US, 2012-2025, with a perimeter every 12 hours. This script selects fires by a fixed rule, and writes
each one as a 125 m raster of arrival steps with the real UTC time of every step, so that mask-only forecasters
can be re-run out of sample. It prepares data only; nothing in the committed scenarios changes.

Source: the same as `fetch_feds.py` (read its docstring first): Zenodo record 22921773, "Fire Events Data Suite
CONUS Archive (2012-2025)", FEDS v1.4.1, CC-BY-4.0. Per year this script uses

- `feds_YYYY_lf_perimeter.fgb`, `_fireline.fgb`, `_newfirepix.fgb`: downloaded WHOLE (about 550 MB a year, md5
  checked) into `validation/data/feds_fires/cache/`. `fetch_feds.py` reads these by bounding box over HTTP, which
  is right for six fires; here the selection needs the attributes and the final perimeter of every large fire of
  six years, which is most of the western part of each file, and 18 whole-file requests are kinder to Zenodo's
  rate limit (133 requests a minute) than several thousand range requests.
- `feds_allpixels_YYYY1231_PM.csv`: every VIIRS detection with its UTC time and FRP, into
  `validation/data/feds/raw/` (shared with `fetch_feds.py`).
- `feds_allfires_YYYY1231_PM.parq`: only four scalar columns (about 2.4 MB of the 550 MB, read by HTTP range
  through pyarrow), to count the fire objects that FEDS merged into each selected fire. This file is NOT one row
  per fire: it has one row per fire object per step in which the object changed, 99,009 objects in 2016 alone,
  and its geometry columns are 520 MB. The selection therefore uses the large-fire perimeter file, which carries
  the same attributes (`farea`, `n_newpixels`, `t`) for every 12-hour step of every fire above 4 km2.

Selection rule (recorded in `index.json`; all of it is computed from `feds_YYYY_lf_perimeter.fgb`):

1. Years 2016-2021; the centroid of the fire's perimeter at its last step lies in lon -125..-102, lat 31..49.
2. `farea` at the last step between 50 and 3,000 km2.
3. At least 12 half-day steps between the first and the last step label, and at least 8 steps with
   `n_newpixels > 0`.
4. The six campaign fires are taken out of the pool. If more than 110 fires remain, 100 are drawn: the 100 are
   shared between the years in proportion to the number of qualifying fires (largest remainder, ties to the
   earlier year), and within each year, ascending, `numpy.random.default_rng(0).choice(sorted ids, k, replace=False)`
   with one generator used for all years in turn. Otherwise all are taken.
5. The six campaign fires are built as well, flagged `campaign_fire`, outside the count.
6. Every qualifying fire has a row in `index.json`, sampled or not.

What is written, all under `validation/data/feds_fires/`:

- `index.json`: the rule, the source, the counts, the array list, and one row per qualifying or campaign fire.
- `<year>_<fireID>.npz` per sampled or campaign fire (`numpy.load`). The grid is 125 m in the archive's own
  CRS, EPSG:9311 (NAD27 / US National Atlas Equal Area), NOT reprojected, on the lattice of multiples of 125 m,
  covering the bounding box of all the fire's perimeters (the last one included) plus 3 km; row 0 is north, a
  cell index is `row * width + col`, and the centre of cell (row, col) is
  `(upper_left[0] + (col + 0.5) * cell_m, upper_left[1] - (row + 0.5) * cell_m)`.

      arrival_step      int16 (height, width)  first step whose perimeter contains the cell centre, -1 if none.
                                               A cell that a later perimeter drops keeps its first arrival.
      step_label        str (n_steps)          FEDS `t` as published: a local-solar half-day label, not UTC
      step_ampm         str                    "AM" (night overpass, about 01:50 local solar) or "PM" (about 13:00)
      step_hours        float32                real UTC hours since `t0_utc`: the median time of this fire's new
                                               detections of that step; for a step without one, the label plus
                                               the fire's own median (detection time - label) of AM or PM steps
      step_nominal      bool                   true where step_hours is that fallback
      step_hours_first, step_hours_last  float32   spread of the step's detections (two overpasses 100 min
                                               apart are common), NaN for nominal steps
      step_area_km2     float32                FEDS `farea` of the step's perimeter
      step_raster_km2   float32                area of `arrival_step <= i` on this grid (never shrinks)
      step_newpixels    int32                  FEDS `n_newpixels`
      step_nparts       int16                  number of separate polygons in the step's perimeter
      step_detached_km2 float32                area first burned at this step in patches that do not touch the
                                               earlier burned area (8-neighbour): a new separate object
      pix_step, pix_cell, pix_frp, pix_hours   int16, int32, float32, float32: one entry per new fire pixel of
                                               the fire: its step, the cell holding its centre (a detection is
                                               about 375 m, 3 cells, across), fire radiative power in MW and its
                                               own UTC time in hours since t0 (NaN if not found in all-pixels).
                                               A few detections FEDS gives a fire lie outside its perimeter,
                                               some beyond the grid; those are dropped and counted
      fireline_step, fireline_cell             int16, int32: every cell the active fire line of a step touches
      upper_left, cell_m, crs, shape           grid: [west, north] of the upper-left corner, 125.0, "EPSG:9311",
                                               [height, width]
      t0_utc                                   00:00 UTC of the date of the first step label
      fire_id, year, meta_json                 identity, and the fire's `index.json` row as a JSON string

- `cache/`: the downloaded layer files, their attribute tables, the scalar columns of the all-fires files.

Borrowed from `fetch_feds.py`: imported as they are, `record()`, `log()`, `iso()` and the constants `RAW`, `DATA`,
`API`, `RECORD`, `RECORD_URL`, `FEDS_CRS`, `USER_AGENT`, `NOMINAL_LST_H` (the import also sets GDAL's user agent).
Copied and changed: `download()` became `fetch()` (resumes, waits on HTTP 429, any folder); the choice of datum
shift in `feds_to_grid()` became `pick_datum()` (same test: the PROJ transformation that reproduces the detections'
x/y from their lon/lat; pyproj's default, which chooses the shift per point, is added to the candidates and wins;
here it only serves lon/lat of centroids and the comparison below, the rasters stay in EPSG:9311); the per-step
loop of `build()` became `build_fire()`.

Two things about the rule as it meets the archive. A record runs on for 7 to 9 half-days after the fire's last
detection, so "12 steps between first and last" is passed by a fire seen for two days; the 8 steps with new
pixels are what binds. And a step has a real time exactly when it has new pixels: `step_nominal` is true on
the steps without detections, and on no step where the perimeter grew.

Things the archive does that a forecasting test should know (see `index.json` "caveats" and each fire's
`anomalies`): perimeters are 1 km alpha hulls of 375 m detections plus 187.5 m, so edges are smooth and unburned
islands count as burned; a fire that absorbed other objects carries their history under its own id, so the
"fire" can be several separate fires early on (`step_nparts`, `step_detached_km2`, `absorbed_objects`); cloud
and smoke hide detections, and a step without detections repeats the previous perimeter; each fire's record
runs on for about five days of no change after its last detection; the archive is cut at each year's end.

Validation, printed on stdout: (a) the six campaign fires against the `feds.json` that `fetch_feds.py` wrote
(30 m, EPSG:3310): the new raster is looked up at every old cell centre and the two cumulative masks are
compared step by step; (b) one line per built fire; (c) totals.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_feds_fires.py              # everything; reuses what is there
    validation/.venv/bin/python validation/scripts/fetch_feds_fires.py --limit 3    # only the first 3 fires
    validation/.venv/bin/python validation/scripts/fetch_feds_fires.py --only 2020_60198
    validation/.venv/bin/python validation/scripts/fetch_feds_fires.py --rebuild    # write every .npz again
    validation/.venv/bin/python validation/scripts/fetch_feds_fires.py --download-only [--years 2019 2020]

Needs geopandas, pyogrio, shapely, rasterio, pyproj, pandas, scipy (validation/.venv); pyarrow only for the
merge counts (without it they are left out and the index says so).
"""
import argparse
import datetime as dt
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_feds as ff  # noqa: E402  (constants, the Zenodo record, logging; sets the GDAL user agent)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyogrio  # noqa: E402
import shapely  # noqa: E402
from pyproj import Transformer  # noqa: E402
from pyproj.enums import TransformDirection  # noqa: E402
from pyproj.transformer import TransformerGroup  # noqa: E402
from rasterio import features  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402

warnings.filterwarnings("ignore", message="Best transformation is not available")   # a Canadian grid PROJ would like; not ours

OUT = ff.DATA / "feds_fires"
CACHE = OUT / "cache"
FORMAT_VERSION = 1
YEARS = list(range(2016, 2022))
LAYERS = ("perimeter", "fireline", "newfirepix")
WEST = {"lon": (-125.0, -102.0), "lat": (31.0, 49.0)}
AREA_KM2 = (50.0, 3000.0)
MIN_SPAN_STEPS = 12
MIN_NEWPIX_STEPS = 8
SAMPLE, SAMPLE_IF_MORE_THAN, SEED = 100, 110, 0
CELL = 125.0
MARGIN_M = 3000.0
CAMPAIGN = {(2020, 60198): "Bear_2020", (2020, 65185): "Brattain_2020", (2017, 73164): "Buck_2017",
            (2017, 69748): "Pier_2017", (2016, 66277): "Chimney_2016", (2018, 58351): "Ferguson_2018"}
OLD_FEDS = ff.DATA / "scenario_variants" / "prefire_lf2016"
PERIMETER_COLS = ["fireID", "t", "mergeid", "farea", "n_pixels", "n_newpixels", "flinelen", "low_confidence_grouping"]
HALF_DAY = pd.Timedelta(hours=12)
log = ff.log

ARRAYS = {
    "arrival_step": "int16 (height, width): first step whose perimeter contains the cell centre, -1 if none; a cell dropped by a later perimeter keeps its first arrival",
    "step_label": "str (n_steps): FEDS `t`, a local-solar half-day label, not UTC",
    "step_ampm": "str: AM (night overpass) or PM (afternoon overpass)",
    "step_hours": "float32: real UTC hours since t0_utc; median time of the fire's new detections of the step, else the nominal fallback",
    "step_nominal": "bool: step_hours is the label plus the fire's own median AM or PM offset (no detection at that step)",
    "step_hours_first": "float32: earliest detection of the step, NaN if nominal",
    "step_hours_last": "float32: latest detection of the step, NaN if nominal",
    "step_area_km2": "float32: FEDS `farea` of the step's perimeter",
    "step_raster_km2": "float32: area of arrival_step <= i on this grid",
    "step_newpixels": "int32: FEDS `n_newpixels`",
    "step_nparts": "int16: separate polygons in the step's perimeter",
    "step_detached_km2": "float32: area first burned at this step in patches not touching the earlier burned area",
    "pix_step": "int16 (n_pix): step of each new fire pixel",
    "pix_cell": "int32: row * width + col of the cell holding the detection's centre",
    "pix_frp": "float32: fire radiative power, MW; NaN if the detection is not in the all-pixels file",
    "pix_hours": "float32: the detection's own UTC time, hours since t0_utc; NaN likewise",
    "fireline_step": "int16 (n_fl): step of each fire-line cell",
    "fireline_cell": "int32: row * width + col of a cell the step's active fire line touches",
    "upper_left": "float64 [west, north] of the grid's upper-left corner, EPSG:9311 metres",
    "cell_m": "float64: 125.0",
    "crs": "str: EPSG:9311",
    "shape": "int32 [height, width]",
    "t0_utc": "str: 00:00 UTC of the date of the first step label",
    "fire_id": "int64", "year": "int16",
    "meta_json": "str: this fire's index.json row",
}

CAVEATS = [
    "Perimeters are alpha hulls (alpha 1 km) of all 375 m VIIRS detections so far, buffered 187.5 m (Chen et al. 2022): "
    "edges are smoothed at the kilometre scale, unburned islands and gaps between detections count as burned, and a "
    "perimeter cannot move by less than about one detection. Rules that grow a mask evenly are favoured by this.",
    "An object is not always one fire. A fire that absorbed other objects carries their whole history under its own "
    "id in the large-fire files, so before the merge the perimeter is several separate polygons growing at once "
    "(step_nparts, step_detached_km2; anomalies.absorbed_objects from the all-fires file). Named complexes "
    "(id 60198 in 2020 is the whole North Complex) are single objects.",
    "A step without detections (cloud, smoke, no overpass hit) repeats the previous perimeter, and the next clear "
    "pass shows the growth of several half-days at once. step_newpixels == 0 marks such steps; they are not evidence "
    "that the fire stood still.",
    "Each record runs on after the last detection (about five days of unchanged perimeter) until FEDS declares the "
    "fire inactive; persistence is exactly right on those steps. Trim with step_newpixels or step_area_km2.",
    "Night (AM) and afternoon (PM) steps are not 12 h apart in real time: about 11 h from AM to PM and 13 h from PM "
    "to the next AM, and each is the median of up to two overpasses 100 min apart. Use step_hours.",
    "The archive is cut at each year's end; a fire burning over New Year is two objects (anomalies.at_year_edge).",
    "Selecting on final area between 50 and 3,000 km2 and on duration conditions the sample on the outcome: every "
    "fire here did grow large and did last six days.",
]


# ---------------------------------------------------------------------------------------------
# Source

def fetch(key: str, folder: Path) -> Path:
    """The whole file `key` of the Zenodo record, from RAW or `folder` if already there, else downloaded into `folder`.

    One connection, resumed by byte range after a dropped connection, HTTP 429 honoured (Retry-After), md5
    checked against the record. (`fetch_feds.download` with those three things added.)
    """
    for place in (ff.RAW, folder):
        if (place / key).exists():
            return place / key
    entry = next((f for f in ff.record()["files"] if f["key"] == key), None)
    if entry is None:
        raise SystemExit(f"{key} is not in Zenodo record {ff.RECORD}")
    folder.mkdir(parents=True, exist_ok=True)
    dest, part = folder / key, folder / (key + ".part")
    size = int(entry["size"])
    log(f"  downloading {key} ({size / 1e6:.0f} MB)")
    tries = 0
    while (have := part.stat().st_size if part.exists() else 0) < size:
        tries += 1
        if tries > 12:
            raise SystemExit(f"{key}: gave up after {tries - 1} attempts with {have} of {size} bytes")
        headers = {"User-Agent": ff.USER_AGENT}
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            with urllib.request.urlopen(urllib.request.Request(entry["links"]["self"], headers=headers), timeout=300) as r:
                if have and r.status != 206:
                    part.unlink()
                    continue
                with open(part, "ab") as out:
                    while chunk := r.read(1 << 20):
                        out.write(chunk)
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("Retry-After") or 60) + 5 if e.code == 429 else 30 * tries
            log(f"  {key}: HTTP {e.code}, waiting {wait} s")
            time.sleep(wait)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            log(f"  {key}: {type(e).__name__} {e}, waiting {20 * tries} s")
            time.sleep(20 * tries)
    md5 = hashlib.md5()
    with open(part, "rb") as f:
        while chunk := f.read(1 << 22):
            md5.update(chunk)
    if entry.get("checksum", "").startswith("md5:") and md5.hexdigest() != entry["checksum"][4:]:
        part.unlink()
        raise SystemExit(f"{key}: md5 {md5.hexdigest()} is not the record's {entry['checksum']}")
    part.rename(dest)
    return dest


def layer_path(year: int, layer: str) -> Path:
    return fetch(f"feds_{year}_lf_{layer}.fgb", CACHE)


def layer_attrs(year: int, layer: str) -> pd.DataFrame:
    """Attributes of every feature of a layer, indexed by feature id (the row number in the FlatGeobuf file)."""
    path = CACHE / "attrs" / f"{year}_{layer}.csv.gz"
    if not path.exists():
        cols = PERIMETER_COLS if layer == "perimeter" else ["fireID", "t", "mergeid"]
        a = pyogrio.read_dataframe(layer_path(year, layer), read_geometry=False, columns=cols, fid_as_index=True)
        a.index.name = "fid"
        path.parent.mkdir(parents=True, exist_ok=True)
        a.to_csv(path)
    a = pd.read_csv(path, index_col="fid", dtype={"t": str})
    a["fireID"] = a["fireID"].astype(np.int64)
    a["label"] = pd.to_datetime(a["t"], format="ISO8601")
    return a


def read_fire(year: int, layer: str, attrs: pd.DataFrame, fire_id: int):
    """All features of one fire in one layer, sorted by step label (empty frame if none)."""
    fids = attrs.index[attrs.fireID == fire_id].values
    if not len(fids):
        return None
    g = pyogrio.read_dataframe(layer_path(year, layer), fids=np.sort(fids), columns=["fireID", "t"])
    if not (g.fireID.astype(np.int64) == fire_id).all() or len(g) != len(fids):
        raise SystemExit(f"{year} {layer} {fire_id}: reading by feature id returned other features; stopping")
    g["label"] = pd.to_datetime(g["t"], format="ISO8601")
    return g.sort_values("label").reset_index(drop=True)


_pixels = {}


def pixels(year: int) -> pd.DataFrame:
    """Every detection of a year with its UTC time, keyed by step label and FEDS x/y to 0.1 m (one row per key)."""
    if year not in _pixels:
        _pixels.clear()
        raw = fetch(f"feds_allpixels_{year}1231_PM.csv", ff.RAW)
        p = pd.read_csv(raw, usecols=["Lat", "Lon", "FRP", "datetime", "x", "y", "t", "fid"], dtype={"t": str, "datetime": str})
        p["label"] = pd.to_datetime(p["t"], format="mixed").astype("datetime64[ns]")
        p["utc"] = pd.to_datetime(p["datetime"], format="mixed").astype("datetime64[ns]")
        p["xi"] = np.round(p.x.values * 10).astype(np.int64)
        p["yi"] = np.round(p.y.values * 10).astype(np.int64)
        n = len(p)
        p = p.sort_values("utc", kind="stable").drop_duplicates(["label", "xi", "yi"], keep="first")
        p.attrs["duplicates_dropped"] = n - len(p)
        _pixels[year] = p.drop(columns=["t", "datetime"])
    return _pixels[year]


_datum = {}


def pick_datum(year: int):
    """The PROJ transformation WGS 84 -> EPSG:9311 that reproduces FEDS x/y from lon/lat (`fetch_feds.feds_to_grid`'s test).

    Tested on a sample of the year's western detections. The candidates are pyproj's default transformer,
    which lets PROJ choose the datum shift for each point by area of use, and every single shift PROJ offers.
    The default wins: a single shift ("NAD27 to WGS 84 (6)", the one `fetch_feds.py` found) is exact in the
    conterminous US but 11 m off for the few detections on Vancouver Island (2017). Run backwards the default
    is exact in the US and those 11 m off on Vancouver Island; backwards it only gives the centroids' lon/lat
    (4 decimals) here. Returns (transformer, description, max forward error in metres, detections tested,
    max backward error in metres).
    """
    if year not in _datum:
        p = pixels(year)
        p = p[(p.Lon >= WEST["lon"][0]) & (p.Lon <= WEST["lon"][1]) & (p.Lat >= WEST["lat"][0]) & (p.Lat <= WEST["lat"][1])]
        p = p.iloc[:: max(len(p) // 20000, 1)]
        default = Transformer.from_crs("EPSG:4326", ff.FEDS_CRS, always_xy=True)
        names = {id(default): "pyproj default for EPSG:4326 -> EPSG:9311 (PROJ picks the NAD27 shift per point by area of use)"}
        best = None
        for tr in [default] + list(TransformerGroup("EPSG:4326", ff.FEDS_CRS, always_xy=True).transformers):
            x, y = tr.transform(p.Lon.values, p.Lat.values)
            err = float(np.hypot(x - p.x.values, y - p.y.values).max())
            if best is None or err < best[0]:
                best = (err, tr)
        if best is None or best[0] > 0.5:
            raise SystemExit(f"{year}: no PROJ transformation reproduces FEDS x/y from lon/lat (best {best})")
        lon, lat = best[1].transform(p.x.values, p.y.values, direction=TransformDirection.INVERSE)
        back = float(np.hypot((lon - p.Lon.values) * np.cos(np.radians(p.Lat.values)), lat - p.Lat.values).max() * 111_195.0)
        if back > 50.0:
            raise SystemExit(f"{year}: the transformation chosen does not invert (lon/lat off by {back:.2f} m)")
        what = names.get(id(best[1]), best[1].description)
        _datum[year] = (best[1], what, best[0], len(p), back)
        log(f"  {year}: [{what}] reproduces x/y of {len(p)} western detections to {best[0]:.2e} m, lon/lat back to {back:.2e} m")
    return _datum[year]


def to_lonlat(year: int, x, y):
    return pick_datum(year)[0].transform(x, y, direction=TransformDirection.INVERSE)


class HttpFile(io.RawIOBase):
    """A remote file read by HTTP range requests, enough of a file for pyarrow to read chosen parquet columns."""

    def __init__(self, url: str):
        self.url, self.pos, self.requests, self.bytes = url, 0, 0, 0
        with self._open({}, "HEAD") as r:
            self.size = int(r.headers["content-length"])

    def _open(self, headers: dict, method: str = "GET"):
        for attempt in range(1, 8):
            try:
                self.requests += 1
                req = urllib.request.Request(self.url, method=method, headers={"User-Agent": ff.USER_AGENT, **headers})
                return urllib.request.urlopen(req, timeout=300)
            except urllib.error.HTTPError as e:
                if e.code != 429 and e.code < 500:
                    raise
                time.sleep(int(e.headers.get("Retry-After") or 60) + 5 if e.code == 429 else 20 * attempt)
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(20 * attempt)
        raise SystemExit(f"{self.url}: no answer after 7 attempts")

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = offset if whence == 0 else self.pos + offset if whence == 1 else self.size + offset
        return self.pos

    def read(self, n=-1):
        n = self.size - self.pos if n < 0 else min(n, self.size - self.pos)
        if n <= 0:
            return b""
        with self._open({"Range": f"bytes={self.pos}-{self.pos + n - 1}"}) as r:
            data = r.read()
        self.pos += len(data)
        self.bytes += len(data)
        return data

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def absorbed_objects(year: int):
    """Per final fire id, the objects FEDS merged into it: from four scalar columns of the all-fires parquet.

    In that file a fire object that was merged away keeps its own rows and has `mergeid` = the id it ended in
    (constant over its rows; checked on 2016: no chains). Returns None if pyarrow is missing.
    """
    path = CACHE / f"allfires_scalars_{year}.csv.gz"
    if not path.exists():
        try:
            import pyarrow.parquet as pq
        except ImportError:
            return None
        remote = HttpFile(f"{ff.API}/files/feds_allfires_{year}1231_PM.parq/content")
        a = pq.ParquetFile(remote).read(columns=["fireID", "t", "mergeid", "farea"]).to_pandas()
        if "fireID" not in a.columns:
            a = a.reset_index()
        log(f"  {year}: all-fires scalar columns, {len(a)} rows, {remote.requests} requests, {remote.bytes / 1e6:.1f} MB")
        path.parent.mkdir(parents=True, exist_ok=True)
        a[["fireID", "t", "mergeid", "farea"]].to_csv(path, index=False)
    a = pd.read_csv(path, parse_dates=["t"])
    last = a.sort_values("t", kind="stable").groupby("fireID").tail(1)
    gone = last[last.mergeid != last.fireID]
    out = {}
    for final, rows in gone.groupby("mergeid"):
        big = rows.loc[rows.farea.idxmax()]
        out[int(final)] = {"n": int(len(rows)), "n_over_4km2": int((rows.farea >= 4).sum()),
                           "largest_km2": round(float(big.farea), 2), "largest_last_label": big.t.strftime("%Y-%m-%dT%H:%M:%S"),
                           "sum_km2": round(float(rows.farea.sum()), 2)}
    return out


# ---------------------------------------------------------------------------------------------
# Selection

def fire_table(year: int) -> pd.DataFrame:
    """One row per large-fire object of a year, with the selection quantities; centroids for fires of 50 km2 and more."""
    a = layer_attrs(year, "perimeter").sort_values(["fireID", "label"], kind="stable")
    a["fid"] = a.index
    a["other_mergeid"] = a.mergeid != a.fireID
    g = a.groupby("fireID", sort=True)
    t = pd.DataFrame({
        "first_label": g.label.first(), "last_label": g.label.last(), "n_steps": g.size(),
        "n_newpix_steps": g.n_newpixels.agg(lambda v: int((v > 0).sum())),
        "final_km2": g.farea.last(), "max_km2": g.farea.max(), "last_fid": g.fid.last(),
        "low_confidence_steps": g.low_confidence_grouping.agg(lambda v: int((v.fillna(0) != 0).sum())),
        "mergeid_differs_steps": g.other_mergeid.sum().astype(int),
        "duplicate_labels": g.label.agg(lambda v: int(v.duplicated().sum())),
    })
    t["year"] = year
    t["span_steps"] = ((t.last_label - t.first_label) / HALF_DAY).round().astype(int)
    big = t[t.final_km2 >= AREA_KM2[0]]
    geoms = pyogrio.read_dataframe(layer_path(year, "perimeter"), fids=np.sort(big.last_fid.values), columns=["fireID", "t"])
    geoms["fireID"] = geoms.fireID.astype(np.int64)
    geoms = geoms.set_index("fireID")
    if set(geoms.index) != set(big.index) or (pd.to_datetime(geoms.t, format="ISO8601") != big.last_label.reindex(geoms.index)).any():
        raise SystemExit(f"{year}: the last-step perimeters read by feature id are not the ones asked for")
    c = geoms.geometry.centroid
    lon, lat = to_lonlat(year, c.x.values, c.y.values)
    t.loc[geoms.index, "lon"], t.loc[geoms.index, "lat"] = lon, lat
    t["in_west"] = t.lon.between(*WEST["lon"]) & t.lat.between(*WEST["lat"])
    t["area_ok"] = t.final_km2.between(*AREA_KM2)
    t["span_ok"] = t.span_steps >= MIN_SPAN_STEPS
    t["newpix_ok"] = t.n_newpix_steps >= MIN_NEWPIX_STEPS
    t["qualifies"] = t.in_west & t.area_ok & t.span_ok & t.newpix_ok
    t["campaign"] = [(year, int(i)) in CAMPAIGN for i in t.index]
    return t


def select(tables: dict) -> tuple[set, dict]:
    """The sampled (year, id) keys and the counts that describe how they were drawn."""
    pool = {y: sorted(int(i) for i in t.index[t.qualifies & ~t.campaign]) for y, t in tables.items()}
    total = sum(len(v) for v in pool.values())
    counts = {"qualifying_per_year": {str(y): int(t.qualifies.sum()) for y, t in tables.items()},
              "pool_per_year": {str(y): len(v) for y, v in pool.items()}, "pool": total}
    if total <= SAMPLE_IF_MORE_THAN:
        counts.update(drawn=False, quota_per_year=counts["pool_per_year"])
        return {(y, i) for y, v in pool.items() for i in v}, counts
    years = sorted(pool)
    exact = {y: SAMPLE * len(pool[y]) / total for y in years}
    quota = {y: int(np.floor(exact[y])) for y in years}
    for y in sorted(years, key=lambda y: (-(exact[y] - quota[y]), y))[:SAMPLE - sum(quota.values())]:
        quota[y] += 1
    rng = np.random.default_rng(SEED)
    sampled = set()
    for y in years:
        sampled |= {(y, int(i)) for i in rng.choice(np.array(pool[y], dtype=np.int64), size=quota[y], replace=False)}
    counts.update(drawn=True, quota_per_year={str(y): quota[y] for y in years})
    return sampled, counts


# ---------------------------------------------------------------------------------------------
# One fire

def raster(geoms, shape, transform, all_touched=False) -> np.ndarray:
    geoms = [g for g in geoms if g is not None and not g.is_empty]
    if not geoms:
        return np.zeros(shape, dtype=bool)
    return features.rasterize([(g, 1) for g in geoms], out_shape=shape, transform=transform, fill=0,
                              all_touched=all_touched, dtype="uint8").astype(bool)


def build_fire(year: int, fire_id: int, row: pd.Series, attrs: dict, absorbed) -> tuple[dict, dict]:
    """The arrays of one fire's .npz and its index row (without the selection flags)."""
    from scipy import ndimage

    perim = read_fire(year, "perimeter", attrs["perimeter"], fire_id)
    info = attrs["perimeter"][attrs["perimeter"].fireID == fire_id].sort_values("label")
    if perim.label.duplicated().any() or list(perim.label) != list(info.label):
        raise SystemExit(f"{year}_{fire_id}: step labels are not unique or do not match the attribute table")
    labels = list(perim.label)
    n = len(labels)
    index_of = {lab: i for i, lab in enumerate(labels)}
    ampm = ["AM" if lab.hour < 12 else "PM" for lab in labels]
    t0 = labels[0].normalize()

    # Grid: the lattice of multiples of CELL, around every perimeter of the fire plus the margin.
    x0, y0, x1, y1 = perim.total_bounds
    last_bounds = perim.geometry.iloc[-1].bounds
    west, south = np.floor((x0 - MARGIN_M) / CELL) * CELL, np.floor((y0 - MARGIN_M) / CELL) * CELL
    east, north = np.ceil((x1 + MARGIN_M) / CELL) * CELL, np.ceil((y1 + MARGIN_M) / CELL) * CELL
    w, h = int(round((east - west) / CELL)), int(round((north - south) / CELL))
    shape, transform = (h, w), from_origin(west, north, CELL, CELL)
    km2 = CELL * CELL / 1e6

    arrival = np.full(shape, -1, dtype=np.int16)
    ever_dropped = np.zeros(shape, dtype=bool)
    raster_km2, detached, nparts = np.zeros(n, np.float32), np.zeros(n, np.float32), np.zeros(n, np.int16)
    worst_retreat = 0
    eight = np.ones((3, 3), dtype=bool)
    mask = None
    for i, geom in enumerate(perim.geometry.values):
        mask = raster([geom], shape, transform)
        dropped = (arrival >= 0) & ~mask
        worst_retreat = max(worst_retreat, int(dropped.sum()))
        ever_dropped |= dropped
        new = mask & (arrival < 0)
        if i and new.any():
            before = ndimage.binary_dilation(arrival >= 0, structure=eight)
            patches, k = ndimage.label(new, structure=eight)
            touching = np.unique(patches[before & new])
            apart = np.setdiff1d(np.arange(1, k + 1), touching)
            if len(apart):
                detached[i] = float(np.isin(patches, apart).sum()) * km2
        arrival[new] = i
        raster_km2[i] = float((arrival >= 0).sum()) * km2
        nparts[i] = 0 if geom is None or geom.is_empty else shapely.get_num_geometries(geom)
    not_in_last = int(((arrival >= 0) & ~mask).sum())

    # New fire pixels, with FRP and UTC time from the all-pixels file by step label and position.
    nfp = read_fire(year, "newfirepix", attrs["newfirepix"], fire_id)
    stray_labels = 0
    pts = []
    if nfp is not None:
        for lab, geom in zip(nfp.label, nfp.geometry.values):
            if geom is None or geom.is_empty:
                continue
            if lab not in index_of:
                stray_labels += 1
                continue
            xy = shapely.get_coordinates(geom)
            pts.append(pd.DataFrame({"step": index_of[lab], "label": lab, "x": xy[:, 0], "y": xy[:, 1]}))
    pix = pd.concat(pts, ignore_index=True) if pts else pd.DataFrame(
        {"step": np.zeros(0, np.int64), "label": pd.to_datetime([]), "x": np.zeros(0), "y": np.zeros(0)})
    pix["label"] = pix.label.astype("datetime64[ns]")
    pix["xi"] = np.round(pix.x.values * 10).astype(np.int64)
    pix["yi"] = np.round(pix.y.values * 10).astype(np.int64)
    pix = pix.merge(pixels(year)[["label", "xi", "yi", "FRP", "utc", "fid", "Lon", "Lat", "x", "y"]], how="left",
                    on=["label", "xi", "yi"], suffixes=("", "_csv"))
    found = pix.utc.notna()
    pix["hours"] = (pix.utc - t0) / pd.Timedelta(hours=1)
    col = np.floor((pix.x.values - west) / CELL).astype(np.int64)
    rw = np.floor((north - pix.y.values) / CELL).astype(np.int64)
    inside = (col >= 0) & (col < w) & (rw >= 0) & (rw < h)
    pix["cell"] = rw * w + col
    coord_check = None
    if found.any():
        fx, fy = pick_datum(year)[0].transform(pix.Lon[found].values, pix.Lat[found].values)
        coord_check = float(np.hypot(fx - pix.x_csv[found].values, fy - pix.y_csv[found].values).max())
    other_fid = int((found & (pix.fid != fire_id)).sum())
    fid_rows = int((pixels(year).fid == fire_id).sum())

    # Real time of each step.
    hours = np.full(n, np.nan)
    first, lastseen = np.full(n, np.nan, np.float32), np.full(n, np.nan, np.float32)
    offsets = {"AM": [], "PM": []}
    for i, rows in pix[found].groupby("step"):
        hours[i] = float(rows.hours.median())
        first[i], lastseen[i] = rows.hours.min(), rows.hours.max()
        offsets[ampm[i]].append(hours[i] - (labels[i] - t0) / pd.Timedelta(hours=1))
    nominal = np.isnan(hours)
    lon = float(row.lon)
    fallback = {k: (float(np.median(v)) if v else ff.NOMINAL_LST_H[k] - (12.0 if k == "PM" else 0.0) - lon / 15.0)
                for k, v in offsets.items()}
    for i in np.flatnonzero(nominal):
        hours[i] = (labels[i] - t0) / pd.Timedelta(hours=1) + fallback[ampm[i]]
    backwards = int((np.diff(hours) <= 0).sum())

    # Active fire line.
    fl = read_fire(year, "fireline", attrs["fireline"], fire_id)
    fl_step, fl_cell = [], []
    fl_steps = 0
    if fl is not None:
        for lab, geom in zip(fl.label, fl.geometry.values):
            if lab not in index_of:
                stray_labels += 1
                continue
            cells = np.flatnonzero(raster([geom], shape, transform, all_touched=True))
            if len(cells):
                fl_steps += 1
                fl_step.append(np.full(len(cells), index_of[lab], np.int16))
                fl_cell.append(cells.astype(np.int32))
    order = np.lexsort((pix.cell.values[inside], pix.step.values[inside]))
    keep = pix[inside].iloc[order]

    growth = np.diff(info.farea.values, prepend=0.0)
    big = int(np.argmax(growth[1:]) + 1) if n > 1 else 0
    final_raster = float(raster_km2[-1])
    year_end = pd.Timestamp(year=year, month=12, day=31)
    anomalies = {
        "shrunk_cells": int(ever_dropped.sum()),                 # cells inside some perimeter and outside a later one
        "largest_retreat_cells": worst_retreat,                  # most such cells at one step
        "cells_not_in_last_perimeter": not_in_last,
        "steps_missing": int(row.span_steps) + 1 - n,            # half-days between first and last label without a row
        "nominal_steps": int(nominal.sum()),
        "nominal_share": round(float(nominal.mean()), 3),
        "step_hours_not_increasing": backwards,
        "newpix_not_in_allpixels": int((~found).sum()),
        "newpix_outside_grid": int((~inside).sum()),
        "newpix_fid_differs": other_fid,                         # found, but the all-pixels row names another fire id
        "newpix_layer_minus_attribute": int(len(pix) - info.n_newpixels.sum()),
        "allpixels_rows_with_this_fid_minus_layer": fid_rows - int(len(pix)),
        "layer_rows_with_unknown_label": stray_labels,
        "low_confidence_grouping_steps": int(row.low_confidence_steps),
        "mergeid_differs_steps": int(row.mergeid_differs_steps),
        "final_below_max_km2": round(float(row.max_km2 - row.final_km2), 3),
        "at_year_edge": [s for s, hit in (("starts 01-01", labels[0] < pd.Timestamp(year=year, month=1, day=2)),
                                          ("ends 12-31", labels[-1] >= year_end)) if hit],
        "max_parts": int(nparts.max()), "parts_at_last_step": int(nparts[-1]),
        "detached_km2": round(float(detached.sum()), 2),
        "detached_share": round(float(detached.sum()) / max(final_raster, 1e-9), 3),
        "largest_step_growth_km2": round(float(growth[big]), 2),
        "largest_step_growth_share": round(float(growth[big]) / float(row.final_km2), 3),
        "largest_step_growth_label": labels[big].strftime("%Y-%m-%dT%H:%M:%S"),
        "absorbed_objects": None if absorbed is None else absorbed.get(fire_id, {"n": 0, "n_over_4km2": 0, "largest_km2": 0.0,
                                                                                  "largest_last_label": None, "sum_km2": 0.0}),
    }
    name = f"{year}_{fire_id}.npz"
    meta = {
        "key": f"{year}_{fire_id}", "fire_id": fire_id, "year": year,
        "centroid_lonlat": [round(lon, 4), round(float(row.lat), 4)],
        "final_km2": round(float(row.final_km2), 2),
        "first_label": labels[0].strftime("%Y-%m-%dT%H:%M:%S"), "last_label": labels[-1].strftime("%Y-%m-%dT%H:%M:%S"),
        "last_label_with_new_pixels": info.label[info.n_newpixels > 0].max().strftime("%Y-%m-%dT%H:%M:%S"),
        "n_steps": n, "span_steps": int(row.span_steps), "n_steps_with_new_pixels": int(row.n_newpix_steps),
        "t0_utc": ff.iso(t0.to_pydatetime()),
        "grid": {"crs": ff.FEDS_CRS, "cell_m": CELL, "upper_left": [float(west), float(north)], "width": w, "height": h},
        "file": name,
        "raster_final_km2": round(final_raster, 2),
        "n_new_pixels": int(len(keep)), "n_fireline_cells": int(sum(len(c) for c in fl_cell)), "steps_with_fireline": fl_steps,
        "last_perimeter_bounds": [round(float(v), 1) for v in last_bounds],
        "median_utc_minus_label_h": {k: (round(float(np.median(v)), 2) if v else None) for k, v in offsets.items()},
        "coordinate_check_m": coord_check,
        "anomalies": anomalies,
    }
    arrays = {
        "arrival_step": arrival,
        "step_label": np.array([lab.strftime("%Y-%m-%dT%H:%M:%S") for lab in labels]),
        "step_ampm": np.array(ampm),
        "step_hours": hours.astype(np.float32), "step_nominal": nominal,
        "step_hours_first": first, "step_hours_last": lastseen,
        "step_area_km2": info.farea.values.astype(np.float32), "step_raster_km2": raster_km2,
        "step_newpixels": info.n_newpixels.values.astype(np.int32),
        "step_nparts": nparts, "step_detached_km2": detached,
        "pix_step": keep.step.values.astype(np.int16), "pix_cell": keep.cell.values.astype(np.int32),
        "pix_frp": keep.FRP.values.astype(np.float32), "pix_hours": keep.hours.values.astype(np.float32),
        "fireline_step": np.concatenate(fl_step) if fl_step else np.zeros(0, np.int16),
        "fireline_cell": np.concatenate(fl_cell) if fl_cell else np.zeros(0, np.int32),
        "upper_left": np.array([west, north], dtype=np.float64), "cell_m": np.float64(CELL),
        "crs": np.array(ff.FEDS_CRS), "shape": np.array([h, w], dtype=np.int32),
        "t0_utc": np.array(meta["t0_utc"]), "fire_id": np.int64(fire_id), "year": np.int16(year),
    }
    return arrays, meta


# ---------------------------------------------------------------------------------------------
# Validation against the six fires' feds.json

def compare_campaign(key: tuple, name: str):
    """The new 125 m raster looked up at every cell centre of the old 30 m EPSG:3310 raster; cumulative masks per step."""
    old_path, new_path = OLD_FEDS / name / "feds.json", OUT / f"{key[0]}_{key[1]}.npz"
    if not old_path.exists() or not new_path.exists():
        return None
    old, new = json.loads(old_path.read_text()), np.load(new_path)
    g = old["grid"]
    w, h, cell = int(g["width"]), int(g["height"]), float(g["cell_size_m"])
    xs = g["upper_left"][0] + (np.arange(w) + 0.5) * cell
    ys = g["upper_left"][1] - (np.arange(h) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)
    lon, lat = Transformer.from_crs(g["crs"], "EPSG:4326", always_xy=True).transform(x.ravel(), y.ravel())
    fx, fy = pick_datum(key[0])[0].transform(lon, lat)
    nh, nw = new["shape"]
    col = np.floor((fx - new["upper_left"][0]) / float(new["cell_m"])).astype(np.int64)
    row = np.floor((new["upper_left"][1] - fy) / float(new["cell_m"])).astype(np.int64)
    inside = (col >= 0) & (col < nw) & (row >= 0) & (row < nh)
    looked = np.full(w * h, -1, dtype=np.int64)
    looked[inside] = new["arrival_step"][row[inside], col[inside]]
    old_arrival = np.asarray(old["arrival_step"], dtype=np.int64)
    new_index = {lab: i for i, lab in enumerate(new["step_label"].tolist())}
    t0_old, t0_new = pd.Timestamp(old["t0_utc"][:19]), pd.Timestamp(str(new["t0_utc"])[:19])
    km2 = cell * cell / 1e6
    rows = []
    for s in old["steps"]:
        i = new_index.get(s["label"])
        if i is None:
            rows.append(None)
            continue
        a = (old_arrival >= 0) & (old_arrival <= s["index"])
        b = (looked >= 0) & (looked <= i)
        union = int((a | b).sum())
        clock = None
        if s["utc_source"] == "pixels" and not new["step_nominal"][i]:
            clock = ((t0_new + pd.Timedelta(hours=float(new["step_hours"][i]))) - (t0_old + pd.Timedelta(hours=s["hours"]))) / pd.Timedelta(hours=1)
        rows.append({"old_km2": float(a.sum()) * km2, "new_km2": float(b.sum()) * km2,
                     "iou": float((a & b).sum()) / union if union else 1.0, "clock_h": clock,
                     "nominal_old": s["utc_source"] != "pixels", "nominal_new": bool(new["step_nominal"][i])})
    seen = [r for r in rows if r is not None]
    sized = [r for r in seen if r["old_km2"] >= 5.0]
    ratios = np.array([r["new_km2"] / r["old_km2"] for r in sized])
    clocks = np.array([abs(r["clock_h"]) for r in seen if r["clock_h"] is not None])
    return {"name": name, "key": f"{key[0]}_{key[1]}", "steps_old": len(rows), "steps_matched": len(seen),
            "old_final_km2": seen[-1]["old_km2"], "new_final_km2": seen[-1]["new_km2"],
            "ratio_final": seen[-1]["new_km2"] / seen[-1]["old_km2"],
            "ratio_min": float(ratios.min()), "ratio_max": float(ratios.max()),
            "ratio_mean_abs_dev": float(np.abs(ratios - 1).mean()), "steps_sized": len(sized),
            "iou_mean": float(np.mean([r["iou"] for r in sized])), "iou_min": float(np.min([r["iou"] for r in sized])),
            "clock_steps": len(clocks), "clock_median_abs_h": float(np.median(clocks)) if len(clocks) else None,
            "clock_max_abs_h": float(clocks.max()) if len(clocks) else None,
            "nominal_old": sum(r["nominal_old"] for r in seen), "nominal_new": sum(r["nominal_new"] for r in seen)}


# ---------------------------------------------------------------------------------------------

def index_row(key: tuple, t: pd.Series, sampled: set) -> dict:
    """The part of a fire's index row that the selection alone gives (a built fire's row adds to it)."""
    return {
        "key": f"{key[0]}_{key[1]}", "fire_id": key[1], "year": key[0],
        "centroid_lonlat": [round(float(t.lon), 4), round(float(t.lat), 4)],
        "final_km2": round(float(t.final_km2), 2),
        "first_label": t.first_label.strftime("%Y-%m-%dT%H:%M:%S"), "last_label": t.last_label.strftime("%Y-%m-%dT%H:%M:%S"),
        "n_steps": int(t.n_steps), "span_steps": int(t.span_steps), "n_steps_with_new_pixels": int(t.n_newpix_steps),
        "grid": None, "file": None,
        "qualifies": bool(t.qualifies), "sampled": key in sampled, "campaign_fire": key in CAMPAIGN,
        "campaign_name": CAMPAIGN.get(key),
        "rules": {"in_west": bool(t.in_west), "area": bool(t.area_ok), "span": bool(t.span_ok), "new_pixel_steps": bool(t.newpix_ok)},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int, default=None, help="build only the first N fires of the list (sampled by year and id, then campaign)")
    ap.add_argument("--only", nargs="*", default=None, metavar="YEAR_ID", help="build only these fires, e.g. 2020_60198")
    ap.add_argument("--rebuild", action="store_true", help="write every .npz again instead of keeping the ones already there")
    ap.add_argument("--download-only", action="store_true", help="fetch the source files and stop")
    ap.add_argument("--years", type=int, nargs="*", default=YEARS, help="with --download-only: these years only")
    args = ap.parse_args()
    if args.download_only:
        for year in args.years:
            fetch(f"feds_allpixels_{year}1231_PM.csv", ff.RAW)
            for layer in ("newfirepix", "perimeter", "fireline"):
                layer_path(year, layer)
                time.sleep(2)
        return

    OUT.mkdir(parents=True, exist_ok=True)
    tables = {}
    for year in YEARS:
        log(f"{year}: selection")
        tables[year] = fire_table(year)
    sampled, counts = select(tables)
    build = sorted(sampled) + sorted(CAMPAIGN)
    todo = build
    if args.only is not None:
        todo = [k for k in build if f"{k[0]}_{k[1]}" in set(args.only)]
        if len(todo) != len(set(args.only)):
            raise SystemExit(f"--only: {sorted(set(args.only) - {f'{k[0]}_{k[1]}' for k in todo})} are not sampled or campaign fires")
    if args.limit is not None:
        todo = todo[:args.limit]

    built = {}
    for year in YEARS:
        keys = [k for k in todo if k[0] == year]
        fresh = [k for k in keys if args.rebuild or not (OUT / f"{k[0]}_{k[1]}.npz").exists()]
        if fresh:
            attrs = {layer: layer_attrs(year, layer) for layer in LAYERS}
            absorbed = absorbed_objects(year)
            for k in fresh:
                arrays, meta = build_fire(year, k[1], tables[year].loc[k[1]], attrs, absorbed)
                meta = {**index_row(k, tables[year].loc[k[1]], sampled), **meta}
                np.savez_compressed(OUT / meta["file"], **arrays, meta_json=np.array(json.dumps(meta)))
                a = meta["anomalies"]
                log(f"  {meta['key']}: {meta['final_km2']:.0f} km2, {meta['n_steps']} steps ({a['nominal_steps']} nominal), "
                    f"grid {meta['grid']['width']} x {meta['grid']['height']}, {meta['n_new_pixels']} pixels, "
                    f"{(OUT / meta['file']).stat().st_size / 1e3:.0f} kB")
        for k in build:
            path = OUT / f"{k[0]}_{k[1]}.npz"
            if k[0] == year and path.exists():
                with np.load(path) as z:
                    meta = json.loads(str(z["meta_json"]))
                # the selection flags come from this run; everything else from the file
                built[k] = {**meta, **index_row(k, tables[year].loc[k[1]], sampled), "grid": meta["grid"], "file": meta["file"]}

    # index.json
    fires, west_big = [], {}
    for year, t in tables.items():
        w50 = t[t.in_west & (t.final_km2 >= AREA_KM2[0])]
        west_big[str(year)] = {
            "western_fires_of_50_km2_or_more": int(len(w50)),
            "over_area_cap": [{"fire_id": int(i), "final_km2": round(float(r.final_km2), 1), "span_steps": int(r.span_steps)}
                              for i, r in w50[w50.final_km2 > AREA_KM2[1]].iterrows()],
            "area_ok_but_span_under_12": int((w50.area_ok & ~w50.span_ok).sum()),
            "area_and_span_ok_but_under_8_new_pixel_steps": int((w50.area_ok & w50.span_ok & ~w50.newpix_ok).sum()),
            "qualifying": int(w50.qualifies.sum()),
        }
        for i, r in t[t.qualifies | t.campaign].iterrows():
            fires.append(built.get((year, int(i))) or index_row((year, int(i)), r, sampled))
    fires.sort(key=lambda f: (f["year"], f["fire_id"]))
    source_files = sorted(p for p in list(CACHE.glob("feds_*_lf_*.fgb")) + list(ff.RAW.glob("feds_allpixels_*.csv"))
                          + list(ff.RAW.glob("feds_*_lf_*.fgb")) if any(str(y) in p.name for y in YEARS))
    index = {
        "format_version": FORMAT_VERSION, "ticket": "DS-018", "written_by": "validation/scripts/fetch_feds_fires.py",
        "written": dt.date.today().isoformat(),
        "source": {
            "name": "Fire Events Data Suite (FEDS) CONUS Archive 2012-2025, large-fire files and all-pixels files",
            "url": ff.RECORD_URL, "doi": "10.5281/zenodo.22921773", "license": "CC-BY-4.0",
            "version": "FEDS algorithm v1.4.1; S-NPP VIIRS VNP14IMGML collection 2",
            "method": "Chen et al. 2022, Sci. Data 9:249, doi 10.1038/s41597-022-01343-0",
            "files": {p.name: {"bytes": p.stat().st_size, "retrieved": dt.date.fromtimestamp(p.stat().st_mtime).isoformat()}
                      for p in source_files},
            "all_fires_parquet": "feds_allfires_YYYY1231_PM.parq: columns fireID, t, mergeid, farea only, by HTTP range",
            "datum_shift": {str(y): {"transformation": d[1], "max_error_m": d[2], "detections_tested": d[3],
                                     "max_error_backwards_m": d[4]} for y, d in _datum.items()},
        },
        "selection": {
            "computed_from": "feds_YYYY_lf_perimeter.fgb (one row per fire object per 12 h step)",
            "years": YEARS, "centroid_of": "the perimeter at the fire's last step", "lon": WEST["lon"], "lat": WEST["lat"],
            "final_km2": AREA_KM2, "final_km2_is": "`farea` at the last step",
            "min_span_steps": MIN_SPAN_STEPS, "span_steps_is": "(last step label - first step label) / 12 h",
            "min_steps_with_new_pixels": MIN_NEWPIX_STEPS,
            "sampling": (f"campaign fires removed from the pool; if the pool is larger than {SAMPLE_IF_MORE_THAN}, {SAMPLE} drawn: "
                         "quota per year proportional to the pool (largest remainder, ties to the earlier year), then for "
                         f"each year ascending rng.choice(sorted ids, quota, replace=False) with one numpy default_rng({SEED})"),
            **counts,
            "sampled": len(sampled), "campaign_fires": [f"{k[0]}_{k[1]}" for k in sorted(CAMPAIGN)],
            "per_year": west_big,
        },
        "grid": {"crs": ff.FEDS_CRS, "cell_m": CELL, "margin_m": MARGIN_M, "row_0": "north",
                 "extent": "bounding box of all the fire's perimeters plus the margin, on the lattice of multiples of cell_m",
                 "cell_index": "row * width + col"},
        "arrays": ARRAYS,
        "caveats": CAVEATS,
        "fires": fires,
    }
    (OUT / "index.json").write_text(json.dumps(index, indent=1))

    # Report
    print("## (a) Campaign fires: new 125 m EPSG:9311 raster against feds.json (30 m, EPSG:3310), cumulative masks per step\n")
    print("| fire | key | steps matched | final km2 old | final km2 new | new/old final | new/old range (steps >= 5 km2) | mean abs dev "
          "| IoU mean | IoU min | step time: steps, median, max abs difference h |")
    print("|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|")
    for key, name in sorted(CAMPAIGN.items(), key=lambda kv: kv[1]):
        c = compare_campaign(key, name)
        if c is None:
            print(f"| {name} | {key[0]}_{key[1]} | not built or no feds.json | | | | | | | | |")
            continue
        clock = "-" if c["clock_steps"] == 0 else f"{c['clock_steps']}, {c['clock_median_abs_h']:.2f}, {c['clock_max_abs_h']:.2f}"
        print(f"| {name} | {c['key']} | {c['steps_matched']} of {c['steps_old']} | {c['old_final_km2']:.2f} | {c['new_final_km2']:.2f} "
              f"| {c['ratio_final']:.4f} | {c['ratio_min']:.3f} to {c['ratio_max']:.3f} ({c['steps_sized']}) | {c['ratio_mean_abs_dev']:.4f} "
              f"| {c['iou_mean']:.4f} | {c['iou_min']:.4f} | {clock} |")

    print("\n## (b) Built fires\n")
    print("| key | lon | lat | final km2 | raster km2 | steps | with new pixels | nominal time | grid w x h | new pixels | parts max | detached | "
          "largest step | shrunk cells | absorbed objects (>= 4 km2) | flag |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|")
    for k in build:
        m = built.get(k)
        if m is None:
            continue
        a = m["anomalies"]
        ab = a["absorbed_objects"]
        print(f"| {m['key']} | {m['centroid_lonlat'][0]:.2f} | {m['centroid_lonlat'][1]:.2f} | {m['final_km2']:.1f} | {m['raster_final_km2']:.1f} "
              f"| {m['n_steps']} | {m['n_steps_with_new_pixels']} | {a['nominal_share']:.0%} | {m['grid']['width']} x {m['grid']['height']} "
              f"| {m['n_new_pixels']} | {a['max_parts']} | {a['detached_share']:.0%} | {a['largest_step_growth_share']:.0%} "
              f"| {a['shrunk_cells']} | {'-' if ab is None else str(ab['n']) + ' (' + str(ab['n_over_4km2']) + ')'} "
              f"| {'campaign ' + m['campaign_name'] if m['campaign_fire'] else ''}{' year edge' if a['at_year_edge'] else ''} |")

    print("\n## (c) Totals\n")
    print("| year | western fires >= 50 km2 | over 3,000 km2 | span < 12 steps | < 8 steps with new pixels | qualifying | pool (less campaign) | sampled | built |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for year in YEARS:
        y, wb = str(year), west_big[str(year)]
        print(f"| {year} | {wb['western_fires_of_50_km2_or_more']} | {len(wb['over_area_cap'])} | {wb['area_ok_but_span_under_12']} "
              f"| {wb['area_and_span_ok_but_under_8_new_pixel_steps']} | {wb['qualifying']} | {counts['pool_per_year'][y]} "
              f"| {sum(k[0] == year for k in sampled)} | {sum(k[0] == year for k in built)} |")
    files = [OUT / m["file"] for m in built.values()]
    size = sum(p.stat().st_size for p in files) + (OUT / "index.json").stat().st_size
    cache = sum(p.stat().st_size for p in CACHE.rglob("*") if p.is_file())
    print(f"\nQualifying {sum(int(t.qualifies.sum()) for t in tables.values())}, pool {counts['pool']}, sampled {len(sampled)}, "
          f"campaign {len(CAMPAIGN)}, built {len(built)} of {len(build)}.")
    print(f"On disk: {len(files)} .npz and index.json {size / 1e6:.1f} MB; cache/ {cache / 1e9:.2f} GB "
          f"(the downloaded layer files; safe to delete, the script fetches them again).")


if __name__ == "__main__":
    main()
