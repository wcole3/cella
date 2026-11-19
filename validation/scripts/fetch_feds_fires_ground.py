#!/usr/bin/env python
"""Fuel, barrier and terrain layers on the 125 m grid of every fire of the FEDS out-of-sample set (DS-018).

Why: `fetch_feds_fires.py` wrote 106 fires (100 sampled, 6 campaign) as 125 m rasters of 12-hourly arrival steps.
To test whether the ground ahead of a fire says which side of it burns, each fire needs the ground as it was
BEFORE the fire, on exactly its own grid. This script writes that. It prepares data only; no existing file changes.

Source: LANDFIRE, through its open Web Coverage Service (WCS 2.0.1, GeoServer, no account or key), the same service
and request pattern as `fetch_landfire.py` (`WCS`, `NATIVE_CRS` and `coverage_url()` are imported from there, not
changed). Every coverage is a 30 m raster in CONUS Albers (EPSG:5070). One GetCoverage request per fire and
coverage, for the fire's box, GeoTIFF reply:

    layer        workspace    coverage              what it is
    fuel         conus_2016   LF2016_FBFM40_CONUS   Scott & Burgan 40 fire behaviour fuel model, LANDFIRE 2016 Remap
    canopy       conus_2016   LF2016_CC_CONUS       forest canopy cover, percent, LANDFIRE 2016 Remap
    disturbance  conus_2016   LF2016_FDist_CONUS    where that release changed the fuel for a disturbance (a scar)
    terrain      conus_topo   LF2020_Elev_CONUS     elevation, metres (the only elevation the service has)

Which version, and the rule that decides it (campaign rule 7: no input may post-date the fire it is used to
predict; a fuel layer mapped after a fire carries its burn scar). LANDFIRE 2016 Remap (LF 2.0.0, the "LF2016_*"
coverages) describes the ground of about 2016, and its own yearly disturbance layers end with 2016
(`LF2016_Dist16_CONUS`). So it is taken as pre-fire for the fires of 2017-2021 and NOT for the fires of 2016.
The script reads the service's GetCapabilities (cached, one request) and lists every `LF<year>_FBFM40_CONUS` it
offers. On 2026-11-19 these were 2016, 2023, 2024 and 2025: nothing earlier than LF2016. The same was looked for
by hand on that day in the GetCapabilities of the whole GeoServer at edcintl.cr.usgs.gov (workspace `landfire`
holds LF2022 only; workspaces named conus_2014, conus_2012, conus_2010, conus_2001, us_140, us_130 answer 404;
of LANDFIRE 2014 the service has the disturbance layers `LF2014_Dist13/14` only). The 2016 fires are therefore
written from LF2016 as well, marked `prefire: false` in the .npz, the provenance and the report. If the service
ever offers a fuel version earlier than a fire that this script does not know, it stops and says so: add the
version to `FUEL_VERSIONS`. Elevation is LF2020 for every fire: terrain is taken not to change with a fire, and
`prefire` speaks of the fuel, canopy and disturbance layers only.

What "about 2016" means. LANDFIRE's page for the release (landfire.gov/data/lf2016, in a search excerpt read on
2026-11-19, not the whole page) says its fuel "in disturbed areas [has] been revised to expected 2019 or 2020
vegetation conditions for disturbances that occurred between 2009-2016 or 2010-2016". So the layer knows no
disturbance later than 2016, but where something burned or was cut in 2009-2016 the fuel is the regrowth expected
by 2019-2020, a few years ahead of a fire of 2017 or 2018. Not corrected. The run of 2026-11-19 bears the first
part out (report.md, scar check): inside the ten fires of 2016, 70 to 94 % of the native cells carry a fresh
disturbance code (112, 122, 132, the codes of a fire); inside the fires of 2017-2021 the median is 0.5 % and
three of the 96 exceed 20 %. The highest, 2017_45595 with 54 %, was checked by hand against LANDFIRE's yearly
disturbance layers (same service, workspace conus_other, four requests not in the log): 92 % of those cells are
disturbed in `LF2016_Dist16_CONUS`, the layer of 2016. A fire of 2016 burned there first.

How each layer gets on the fire's grid. The fire grid is the one in the fire's .npz (`upper_left`, `cell_m`,
`shape`, EPSG:9311, row 0 = north; `fetch_feds_fires.py`). No raster is warped. Every native 30 m cell is given
to the 125 m cell that holds its centre, and the layers are counts and means over those native cells (16 to 25
per 125 m cell on these fires, 17.4 on average). The centre of a native cell goes EPSG:5070 -> lon/lat by pyproj's
transformation for EPSG:4326 -> EPSG:5070 run backwards (NAD83 is taken as WGS 84 there, 1-2 m), then lon/lat ->
EPSG:9311 by pyproj's default transformer for EPSG:4326 -> EPSG:9311 run FORWARDS: that is the transformation
`fetch_feds_fires.py` showed to reproduce the archive's own x/y from its lon/lat to 3e-9 m (`index.json`,
`source.datum_shift`). EPSG:9311 is on NAD27; pyproj's direct EPSG:5070 -> EPSG:9311 differs from this route by
up to 98 m at some points of the West (measured on 200,000 random points), which is why the route goes through
lon/lat. The request box is the grid's box plus one cell, moved to EPSG:5070 with densified edges, plus 300 m,
snapped outwards to the native 30 m lattice, so the service returns native cells unresampled (the reply's cell
size and lattice are checked, and so is that every 125 m cell received at least 8 native cells). The largest
request was 2432 x 3207 native cells (18 MB); the service did not limit it and nothing is tiled.

What is written, under `validation/data/feds_fires/ground/`:

- `<key>.npz` per fire, every raster of shape (height, width) = the shape of the fire's `arrival_step`:

      elev_m         float32   mean elevation, metres, of the native cells in the cell (NaN if none is valid)
      slope_deg      float32   slope of `elev_m` on the 125 m grid, degrees from horizontal, by Horn's 3x3 formula
                               (the eight neighbours; the grid is built one cell wider so edge cells have all
                               eight). It is the slope of 125 m means: gentler than a 30 m slope.
      aspect_deg     float32   compass direction the slope FACES (the downhill direction), degrees clockwise
                               from TRUE north, 0 = north, 90 = east; NaN where the slope is exactly 0 or unknown.
                               From the same Horn gradient, turned by the cell's `grid_north_deg`.
      grid_north_deg float32   compass bearing of the grid's +y axis (towards row 0) at the cell: the geodesic
                               azimuth, WGS 84, of the cell's south-to-north centre line. The grid's "up" is not
                               north: -3 to -16 degrees on these fires, -13 in California. A direction measured
                               on the grid clockwise from "up" becomes a compass bearing by adding this;
                               `aspect_deg - grid_north_deg` is the downhill direction as the grid sees it.
                               (Extra to the ticket's list; without it `aspect_deg` cannot be used on the grid.)
      unburnable     float32   share 0..1 of the native cells whose FBFM40 code is 91-99 (91 urban, 92 snow/ice,
                               93 agriculture, 98 water, 99 barren)
      fuel_share     float32 (6, height, width)   share of the native cells in each of the six groups of
                               `convert_pytorchfire.FBFM40_GROUPS` (imported), in that order: Grass 101-109,
                               GrassShrub 121-124, Shrub 141-149, TimberUnder 161-165, TimberLitter 181-189,
                               Slash 201-204. `unburnable` + the six shares = 1.
      fbfm40_mode    uint8     the most common FBFM40 code among the native cells (a tie goes to the lower
                               code); 0 where LANDFIRE has no fuel code
      canopy_cover   float32   mean canopy cover, percent, of the native cells (0 where LANDFIRE maps no tree
                               canopy); written only if `LF2016_CC_CONUS` is on the service (it was)
      disturbed      float32   share 0..1 of the native cells with a fuel-disturbance code (FDist not 0): the
                               scars of about 2009-2016 that the fuel layer knows of. (Extra to the ticket's
                               list: it is what the scar check needs, and an old burn is ground too.)
      n_native       uint8     native cells with a fuel code behind the shares. Shares are over these; where it
                               is 0 the shares are NaN. That happens outside LANDFIRE: at sea (then `elev_m` is
                               NaN too) and across the border in Canada or Mexico (there `elev_m` has a value).
      fuel_groups, fuel_ranges   the six group names, and their [first, last] codes
      landfire_version, prefire  the fuel version used, and whether it pre-dates the fire (false: all of 2016)
      terrain_version            the elevation version
      upper_left, cell_m, crs, shape, key, year   the grid, copied from the fire's .npz
      meta_json      the provenance file as a string

  Valid native values: a fuel code in 91-99 or in one of the six ranges; elevation -500..9000 m; canopy 0..100;
  disturbance 0 or 100..999. Everything else is no-data (the only such value met was -9999) and is counted in the
  provenance.

- `<key>.json`: provenance (service URLs, coverage ids, request URLs, bytes, retrieval times, versions, the
  prefire flag and its reason, the placement route, counts) and the fire's checks.
- `report.md`: per fire the version, the prefire flag, the bytes fetched and the checks below; written again on
  every run from the .json files that are there.
- `../cache/ground/<key>/<coverage>_<left>_<bottom>_<right>_<top>.tif`: every reply as the service sent it;
  `../cache/ground/capabilities.xml`; `../cache/ground/requests.log`, one line per HTTP request made (UTC time,
  status, bytes, seconds, URL). A re-run reads the cache and makes no request; `--offline` makes that a promise
  (it stops instead of asking the service for anything). Every run builds every fire asked for again (about
  3 minutes for all); with the cache unchanged the layers come out the same.

Checks (per fire in the .json, together in `report.md`). The thresholds were fixed before the first fetch, except
the one on `disturbed`, fixed after the pilot's single fire of 2016:

- placement: the share of the fire's burned cells (`arrival_step >= 0`) with `unburnable >= 0.9`. A few percent
  is expected (perimeters are smoothed hulls that span lakes and rock); over 5 % is listed, with the codes.
- shift scan: the same count with the ground layer read -3..3 cells away each way, for burned cells and for the
  cells of the VIIRS detections, added over all fires. If the layers sit right, reading them elsewhere should not
  make the count smaller. It can only see errors of a cell or more, and it is weak: see the report.
- the six campaign fires against the campaign pack's own elevation (`dataset.hdf5`, `ELEV2020`, 30 m, EPSG:3310,
  placed as `fetch_landfire.py` recorded): the pack's cells are put on the 125 m grid by the same binning and
  compared with `elev_m`, also with the pack moved by up to 62.5 m each way in steps of 31.25 m. The source is the
  same LANDFIRE elevation, so this checks the placement route (NAD27 shift included) and nothing about the data.
  It is the sharp placement check, and it covers California only.
- scar: mean `unburnable`, the six fuel shares, canopy cover and `disturbed` inside the final perimeter against a
  ring of 1 to 3 km outside it (distance between cell centres). The distance between the two 7-part compositions
  is half the sum of absolute differences (0 = same, 1 = disjoint). Listed: a distance of 0.25 or more, or canopy
  cover differing by 15 points or more. The pilot showed that these cannot tell a scar from a fire's choice of
  ground (a fire of 2021 scored higher than a fire of 2016), so `disturbed` was added: listed is an inside more
  disturbed than the ring by 0.25 or more, with the disturbance codes found inside and the share of the inside
  whose code is fresh (last digit 1 or 2; the fires of 2016 carry 2).
- elevation: minimum, mean, maximum, and the cells without data.

Self-check, run at every start (no data needed) and alone with `--self-check`: the slope and aspect of four
synthetic planes (facing east, north, south-west, and flat); a plane that falls towards true north and one that
falls towards true east at lon -121, lat 40, where the grid is turned 14 degrees (tests `grid_north_deg` and its
sign); `grid_north_deg` against a second method (the grid direction of a small step in latitude); and the
binning arithmetic on a hand-made example. The grid is equal-area, not conformal: at the edge of the West it
stretches lengths by 1 % one way and shrinks them the other, so slopes are off by up to 1 % of their value and
directions by up to about 0.6 degrees (the two methods for grid north differ by 0.3 degrees at lon -121). Not
corrected.

Manners: at most 3 connections at once, a pause after every request, retries with growing waits, a wait that
holds every connection on HTTP 429 or 503, a generic User-Agent and nothing else in the headers. The run of
2026-11-19: 425 requests, all answered 200, 1.44 GB, 4 minutes.

Usage:
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_ground.py              # all 106 fires
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_ground.py --limit 3    # the first 3
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_ground.py --only 2020_60198
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_ground.py --offline    # cache only
    validation/.venv/bin/python validation/scripts/fetch_feds_fires_ground.py --self-check

Needs numpy, scipy, rasterio, pyproj, and h5py (through the imports, and for the campaign check) (validation/.venv).
"""
import argparse
import datetime as dt
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Geod, Transformer
from pyproj.enums import TransformDirection
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from convert_pytorchfire import FBFM40_GROUPS  # noqa: E402  (the six Scott & Burgan groups, not changed)
from fetch_landfire import NATIVE_CRS, WCS, coverage_url  # noqa: E402  (service, EPSG:5070, the request URL)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
FIRES = DATA / "feds_fires"
OUT = FIRES / "ground"
CACHE = FIRES / "cache" / "ground"
LOG = CACHE / "requests.log"
CAPABILITIES = WCS.replace("/{workspace}", "") + "?service=WCS&version=2.0.1&request=GetCapabilities"
USER_AGENT = "python-geodata-client/1.0"
GRID_CRS = "EPSG:9311"
NATIVE_M = 30.0
NATIVE_CORNER = (-2362425.0, 3177435.0)   # a corner of the native lattice (DescribeCoverage of LF2016_FBFM40_CONUS)
PAD = 1                # cells added round the grid while building, so Horn's slope has eight neighbours at the edge
MARGIN_M = 300.0       # added to the request box in EPSG:5070
MIN_NATIVE = 8         # every 125 m cell must receive at least this many native cells (12 to 20 are expected)
WORKERS = 3            # connections at once
PAUSE_S = 0.5          # after every request, per connection
TRIES = 5

# Fuel versions this script knows, by the year the version describes: (workspace, label).
FUEL_VERSIONS = {2016: ("conus_2016", "LANDFIRE 2016 Remap (LF 2.0.0)")}
TERRAIN = ("conus_topo", "LF2020_Elev_CONUS", "LANDFIRE 2020 elevation (coverage LF2020_Elev_CONUS)")
UNBURNABLE = list(range(91, 100))
GROUPS = [(name, list(codes)) for codes, name, _ in FBFM40_GROUPS]
CODES = np.array(UNBURNABLE + [c for _, codes in GROUPS for c in codes], dtype=np.int64)
NB_NAMES = {91: "urban", 92: "snow/ice", 93: "agriculture", 98: "water", 99: "barren"}

# Check thresholds, fixed before the first fetch.
PLACEMENT_FLAG = 0.05
BLOCKED = 0.9
RING_M = (1000.0, 3000.0)
SCAR_DISTANCE_FLAG = 0.25
SCAR_CANOPY_FLAG = 15.0
SCAR_DISTURBED_FLAG = 0.25   # fixed after the pilot's one fire of 2016 (0.89 inside, 0.06 in the ring), before the rest
SCAN = 3
# Checked by hand, not by this script; printed in the report under the table the fire stands out in.
HAND_CHECKS = {
    "2017_45595": ("2026-11-19: of the native cells inside this fire's perimeter with a fresh code, 92 % are disturbed "
                   "in `LF2016_Dist16_CONUS`, LANDFIRE's disturbance layer of 2016 (codes 11 and 12, which the fire "
                   "2016_61448 also carries in that layer), and 13 % in `LF2016_Dist15_CONUS`. `LF2020_Dist17_CONUS`, "
                   "of a later release, marks 95 % of the whole inside. So the fresh scar is of 2016, the year before "
                   "this fire of May and June 2017, which burned over it."),
}

FEDS = Transformer.from_crs("EPSG:4326", GRID_CRS, always_xy=True)       # forwards: checked in index.json
ALBERS = Transformer.from_crs("EPSG:4326", NATIVE_CRS, always_xy=True)   # backwards: native centre -> lon/lat
GEOD = Geod(ellps="WGS84")
INVERSE = TransformDirection.INVERSE

_lock = threading.Lock()
_requests = {"n": 0, "bytes": 0}
_wait_until = 0.0
_offline = False


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------------------------------------------
# the service

def note_request(status, size: int, seconds: float, url: str):
    with _lock:
        _requests["n"] += 1
        _requests["bytes"] += size
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(LOG, "a") as f:
            f.write(f"{now}\t{status}\t{size}\t{seconds:.1f}\t{url}\n")


def fetch(url: str, path: Path, kind: str) -> Path:
    """GET `url` into `path` unless it is there. `kind` is "tiff" or "xml"; any other reply is an error."""
    global _wait_until
    if path.exists():
        return path
    if _offline:
        raise SystemExit(f"--offline, and not in the cache: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for attempt in range(TRIES):
        delay = _wait_until - time.time()
        if delay > 0:
            time.sleep(delay)
        t = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=600) as r:
                ctype = r.headers.get("Content-Type", "")
                raw = r.read()
            note_request(200, len(raw), time.time() - t, url)
            time.sleep(PAUSE_S)
            good = (raw[:4] in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+") if kind == "tiff"
                    else b"Capabilities" in raw[:2000])
            if not good:      # GeoServer reports a refused request as XML, sometimes with status 200
                raise RuntimeError(f"not {kind} ({ctype}, {len(raw)} bytes, starts {raw[:300]!r})")
            tmp = path.with_suffix(path.suffix + ".part")
            tmp.write_bytes(raw)
            tmp.replace(path)
            return path
        except urllib.error.HTTPError as e:
            body = e.read()[:300]
            note_request(e.code, 0, time.time() - t, url)
            last = f"HTTP {e.code} {body!r}"
            if e.code in (429, 503):
                retry_after = e.headers.get("Retry-After", "")
                wait = float(retry_after) if retry_after.isdigit() else min(600.0, 30.0 * 2 ** attempt)
                log(f"  HTTP {e.code}, waiting {wait:.0f} s")
                with _lock:
                    _wait_until = max(_wait_until, time.time() + wait)
            elif e.code in (400, 404):
                break          # the request itself is wrong: asking again will not help
            else:
                time.sleep(10.0 * 2 ** attempt)
        except (urllib.error.URLError, TimeoutError, ConnectionError, RuntimeError) as e:
            if not isinstance(e, RuntimeError):
                note_request(type(e).__name__, 0, time.time() - t, url)
            last = repr(e)
            time.sleep(10.0 * 2 ** attempt)
    raise RuntimeError(f"gave up: {last}\n  {url}")


def offered() -> dict:
    """What the service lists: {"coverages": set of names, "fbfm40_years": the years of LF<year>_FBFM40_CONUS}."""
    text = fetch(CAPABILITIES, CACHE / "capabilities.xml", "xml").read_text(errors="replace")
    names = set(re.findall(r"<wcs:CoverageId>landfire_wcs__([^<]+)</wcs:CoverageId>", text))
    years = sorted(int(m.group(1)) for n in names if (m := re.fullmatch(r"LF(\d{4})_FBFM40_CONUS", n)))
    return {"coverages": names, "fbfm40_years": years}


def fuel_version(year: int, service: dict) -> dict:
    """The fuel version for a fire of `year`: the latest known one that describes an earlier year, else the earliest."""
    earlier = [v for v in service["fbfm40_years"] if v < year]
    unknown = [v for v in earlier if v not in FUEL_VERSIONS]
    if unknown:
        raise SystemExit(f"the service now offers FBFM40 of {unknown}, earlier than a fire of {year}, and "
                         "FUEL_VERSIONS does not know it: add it (workspace, label), then run again")
    known = [v for v in earlier if v in FUEL_VERSIONS]
    v = max(known) if known else min(FUEL_VERSIONS)
    workspace, label = FUEL_VERSIONS[v]
    if known:
        reason = f"the fuel version describes about {v}, the fire is of {year}"
    else:
        reason = (f"the fuel version describes about {v}, its disturbance layers include {v}, and the fire is of "
                  f"{year}: the layer may carry this fire's scar. The service offers FBFM40 of "
                  f"{service['fbfm40_years']} only, nothing earlier")
    return {"describes_year": v, "workspace": workspace, "label": label, "prefire": bool(known), "reason": reason,
            "fuel": f"LF{v}_FBFM40_CONUS", "canopy": f"LF{v}_CC_CONUS", "disturbance": f"LF{v}_FDist_CONUS"}


# ---------------------------------------------------------------------------------------------------------------
# geometry

def native_box(west: float, north: float, h: int, w: int, cell: float) -> tuple:
    """The request box in EPSG:5070 for a fire grid: grid + PAD cells, + MARGIN_M, snapped out to the lattice."""
    x0, x1 = west - PAD * cell, west + (w + PAD) * cell
    y0, y1 = north - (h + PAD) * cell, north + PAD * cell
    t = np.linspace(0.0, 1.0, 41)
    ex = np.concatenate([x0 + (x1 - x0) * t, x0 + (x1 - x0) * t, np.full(41, x0), np.full(41, x1)])
    ey = np.concatenate([np.full(41, y0), np.full(41, y1), y0 + (y1 - y0) * t, y0 + (y1 - y0) * t])
    lon, lat = FEDS.transform(ex, ey, direction=INVERSE)
    X, Y = ALBERS.transform(lon, lat)
    cx, cy = NATIVE_CORNER
    left = cx + np.floor((X.min() - MARGIN_M - cx) / NATIVE_M) * NATIVE_M
    right = cx + np.ceil((X.max() + MARGIN_M - cx) / NATIVE_M) * NATIVE_M
    bottom = cy + np.floor((Y.min() - MARGIN_M - cy) / NATIVE_M) * NATIVE_M
    top = cy + np.ceil((Y.max() + MARGIN_M - cy) / NATIVE_M) * NATIVE_M
    return float(left), float(bottom), float(right), float(top)


def cell_index(transform, shape: tuple, west: float, north: float, cell: float, H: int, W: int) -> np.ndarray:
    """For every native cell (row-major), the index row * W + col of the grid cell holding its centre, -1 if none."""
    rows, cols = shape
    if (transform.a, transform.e, transform.b, transform.d) != (NATIVE_M, -NATIVE_M, 0.0, 0.0):
        raise RuntimeError(f"the reply is not on 30 m north-up cells: {transform}")
    off = ((transform.c - NATIVE_CORNER[0]) / NATIVE_M, (transform.f - NATIVE_CORNER[1]) / NATIVE_M)
    if max(abs(o - round(o)) for o in off) > 1e-6:
        raise RuntimeError(f"the reply is off the native lattice (resampled by the service?): {transform}")
    X = transform.c + (np.arange(cols) + 0.5) * NATIVE_M
    out = np.empty(rows * cols, dtype=np.int32)
    step = max(1, 2_000_000 // cols)
    for r0 in range(0, rows, step):
        r1 = min(rows, r0 + step)
        Y = transform.f - (np.arange(r0, r1) + 0.5) * NATIVE_M
        XX, YY = np.meshgrid(X, Y)
        lon, lat = ALBERS.transform(XX.ravel(), YY.ravel(), direction=INVERSE)
        x, y = FEDS.transform(lon, lat)
        out[r0 * cols:r1 * cols] = bin_points(x, y, west, north, cell, H, W)
    return out


def bin_points(x, y, west: float, north: float, cell: float, H: int, W: int) -> np.ndarray:
    c = np.floor((x - west) / cell).astype(np.int64)
    r = np.floor((north - y) / cell).astype(np.int64)
    return np.where((c >= 0) & (c < W) & (r >= 0) & (r < H), r * W + c, -1).astype(np.int32)


def grid_north(west: float, north: float, h: int, w: int, cell: float) -> np.ndarray:
    """Compass bearing, degrees, of the grid's +y axis at every cell: the azimuth of its south-to-north centre line."""
    XX, YY = np.meshgrid(west + (np.arange(w) + 0.5) * cell, north - (np.arange(h) + 0.5) * cell)
    lon1, lat1 = FEDS.transform(XX.ravel(), YY.ravel() - cell / 2, direction=INVERSE)
    lon2, lat2 = FEDS.transform(XX.ravel(), YY.ravel() + cell / 2, direction=INVERSE)
    az, _, _ = GEOD.inv(lon1, lat1, lon2, lat2)
    return np.asarray(az, dtype=np.float32).reshape(h, w)


def slope_aspect(z: np.ndarray, cell: float, north_deg) -> tuple:
    """Horn's slope (degrees) and the compass direction the slope faces, for the interior of `z` (row 0 = north).

    `z` is one cell wider than the result on every side. `north_deg` is the compass bearing of the grid's +y axis.
    """
    a, b, c = z[:-2, :-2], z[:-2, 1:-1], z[:-2, 2:]
    d, f = z[1:-1, :-2], z[1:-1, 2:]
    g, h, i = z[2:, :-2], z[2:, 1:-1], z[2:, 2:]
    dz_east = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * cell)
    dz_up = ((a + 2 * b + c) - (g + 2 * h + i)) / (8 * cell)          # towards row 0
    slope = np.degrees(np.arctan(np.hypot(dz_east, dz_up)))
    aspect = (np.degrees(np.arctan2(-dz_east, -dz_up)) + north_deg) % 360.0   # downhill, clockwise from true north
    aspect = np.where(slope > 0, aspect, np.nan)
    return slope.astype(np.float32), aspect.astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------
# putting native cells on the grid

def mean_on_grid(idx: np.ndarray, values: np.ndarray, lo: float, hi: float, n: int) -> tuple:
    """Mean of the native values in lo..hi per grid cell (NaN where none), and the number of other values."""
    v = values.ravel()
    ok = (idx >= 0) & (v >= lo) & (v <= hi)
    count = np.bincount(idx[ok], minlength=n)
    total = np.bincount(idx[ok], weights=v[ok].astype(np.float64), minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(count > 0, total / count, np.nan)
    return mean.astype(np.float32), int(((idx >= 0) & ~ok).sum())


def fuel_on_grid(idx: np.ndarray, codes: np.ndarray, n: int) -> dict:
    """Shares of the unburnable codes and of the six groups, the most common code, and the count, per grid cell."""
    v = codes.ravel().astype(np.int64)
    lut = np.full(256, -1, dtype=np.int64)
    lut[CODES] = np.arange(len(CODES))
    k = np.where((v >= 0) & (v < 256), lut[np.clip(v, 0, 255)], -1)
    ok = (idx >= 0) & (k >= 0)
    counts = np.bincount(idx[ok].astype(np.int64) * len(CODES) + k[ok], minlength=n * len(CODES)).reshape(n, -1)
    total = counts.sum(axis=1)
    bad = v[(idx >= 0) & (k < 0)]
    values, times = np.unique(bad, return_counts=True)
    col = {int(c): j for j, c in enumerate(CODES)}

    def share(codes: list) -> np.ndarray:
        with np.errstate(invalid="ignore", divide="ignore"):
            part = counts[:, [col[c] for c in codes]].sum(axis=1)
            return np.where(total > 0, part / total, np.nan).astype(np.float32)

    return {
        "unburnable": share(UNBURNABLE),
        "fuel_share": np.stack([share(codes) for _, codes in GROUPS]),
        "mode": np.where(total > 0, CODES[counts.argmax(axis=1)], 0).astype(np.uint8),
        "n": total,
        "no_data": {str(int(a)): int(b) for a, b in zip(values, times)},
    }


def read(path: Path) -> tuple:
    with rasterio.open(path) as src:
        if src.crs.to_epsg() != int(NATIVE_CRS.split(":")[1]):
            raise RuntimeError(f"{path.name}: the reply is in {src.crs}, not {NATIVE_CRS}")
        return src.read(1), src.transform


# ---------------------------------------------------------------------------------------------------------------
# checks

def shift_counts(marked: np.ndarray, blocked: np.ndarray) -> list:
    """[dy + SCAN][dx + SCAN]: marked cells (r, c) for which the ground layer at (r + dy, c + dx) is blocked."""
    h, w = marked.shape
    wide = np.pad(blocked, SCAN)
    return [[int((marked & wide[SCAN + dy:SCAN + dy + h, SCAN + dx:SCAN + dx + w]).sum())
             for dx in range(-SCAN, SCAN + 1)] for dy in range(-SCAN, SCAN + 1)]


def composition(mask: np.ndarray, g: dict) -> dict:
    out = {"cells": int(mask.sum()), "unburnable": None, "groups": [None] * len(GROUPS), "canopy_cover": None,
           "disturbed": None}
    if (mask & np.isfinite(g["unburnable"])).any():
        out["unburnable"] = round(float(np.nanmean(g["unburnable"][mask])), 4)
        out["groups"] = [round(float(np.nanmean(layer[mask])), 4) for layer in g["fuel_share"]]
    if "canopy_cover" in g and (mask & np.isfinite(g["canopy_cover"])).any():
        out["canopy_cover"] = round(float(np.nanmean(g["canopy_cover"][mask])), 2)
    if "disturbed" in g and (mask & np.isfinite(g["disturbed"])).any():
        out["disturbed"] = round(float(np.nanmean(g["disturbed"][mask])), 4)
    return out


def codes_inside(idx: np.ndarray, values: np.ndarray, burned_padded: np.ndarray) -> tuple:
    """Among the native cells of the burned grid cells: the six most common FDist values as {value: share}, and the
    share with a disturbance code whose last digit (time since) is 1 or 2, the classes a fresh scar carries."""
    ok = idx >= 0
    ok[ok] = burned_padded.ravel()[idx[ok]]
    v = values.ravel()[ok]
    found, times = np.unique(v, return_counts=True)
    top = {str(int(found[i])): round(float(times[i] / max(v.size, 1)), 4) for i in np.argsort(-times)[:6]}
    recent = float(((v >= 100) & (v <= 999) & np.isin(v % 10, (1, 2))).mean()) if v.size else None
    return top, None if recent is None else round(recent, 4)


def checks(z, g: dict, cell: float) -> dict:
    arrival = z["arrival_step"]
    burned = arrival >= 0
    blocked = np.nan_to_num(g["unburnable"], nan=0.0) >= BLOCKED
    hit = burned & blocked
    codes, times = np.unique(g["fbfm40_mode"][hit], return_counts=True)
    detected = np.zeros(burned.size, dtype=bool)
    detected[np.unique(z["pix_cell"])] = True
    detected = detected.reshape(burned.shape)
    away = ndimage.distance_transform_edt(~burned) * cell
    ring = (away > RING_M[0]) & (away <= RING_M[1])
    inside, outside = composition(burned, g), composition(ring, g)
    distance = None
    if inside["unburnable"] is not None and outside["unburnable"] is not None:
        p = np.array([inside["unburnable"]] + inside["groups"])
        q = np.array([outside["unburnable"]] + outside["groups"])
        distance = round(float(0.5 * np.abs(p - q).sum()), 4)
    canopy = disturbed = None
    if inside["canopy_cover"] is not None and outside["canopy_cover"] is not None:
        canopy = round(inside["canopy_cover"] - outside["canopy_cover"], 2)
    if inside["disturbed"] is not None and outside["disturbed"] is not None:
        disturbed = round(inside["disturbed"] - outside["disturbed"], 4)
    elev = g["elev_m"]
    return {
        "placement": {
            "burned_cells": int(burned.sum()),
            "burned_unburnable_cells": int(hit.sum()),
            "share": round(float(hit.sum() / max(burned.sum(), 1)), 5),
            "by_most_common_code": {str(int(c)): int(t) for c, t in zip(codes, times)},
            "burned_cells_without_fuel_data": int((burned & (g["n_native"] == 0)).sum()),
            "whole_grid_share": round(float(blocked.mean()), 5),
        },
        "shift_scan": {"burned": shift_counts(burned, blocked), "detections": shift_counts(detected, blocked),
                       "detection_cells": int(detected.sum())},
        "scar": {"inside": inside, "ring_1_to_3_km": outside, "composition_distance": distance,
                 "canopy_inside_minus_ring": canopy, "disturbed_inside_minus_ring": disturbed},
        "elevation": {"min_m": round(float(np.nanmin(elev)), 1), "mean_m": round(float(np.nanmean(elev)), 1),
                      "max_m": round(float(np.nanmax(elev)), 1),
                      "cells_without": int(np.isnan(elev).sum()),
                      "slope_mean_deg": round(float(np.nanmean(g["slope_deg"])), 2),
                      "slope_max_deg": round(float(np.nanmax(g["slope_deg"])), 2)},
    }


def pack_check(name: str, elev: np.ndarray, west: float, north: float, cell: float):
    """`elev_m` of a campaign fire against the pack's 30 m elevation on the same grid; None if the pack is absent."""
    hdf, placed = DATA / "dataset.hdf5", DATA / "landfire" / name / "lf2016.json"
    if not (hdf.exists() and placed.exists()):
        return None
    import h5py
    with h5py.File(hdf, "r") as f:
        pack = f[name]["ELEV2020"][()].astype(np.float64)
    ux, uy = json.loads(placed.read_text())["grid"]["upper_left"]
    XX, YY = np.meshgrid(ux + (np.arange(pack.shape[1]) + 0.5) * 30.0, uy - (np.arange(pack.shape[0]) + 0.5) * 30.0)
    lon, lat = Transformer.from_crs("EPSG:4326", "EPSG:3310", always_xy=True).transform(
        XX.ravel(), YY.ravel(), direction=INVERSE)
    x, y = FEDS.transform(lon, lat)
    h, w = elev.shape

    def compare(dx: float, dy: float) -> tuple:
        idx = bin_points(x + dx, y + dy, west, north, cell, h, w)
        ok = idx >= 0
        count = np.bincount(idx[ok], minlength=h * w)
        total = np.bincount(idx[ok], weights=pack.ravel()[ok], minlength=h * w)
        use = (count >= 12) & np.isfinite(elev.ravel())
        ours, theirs = elev.ravel()[use].astype(np.float64), total[use] / count[use]
        return float(np.sqrt(np.mean((ours - theirs) ** 2))), float(np.corrcoef(ours, theirs)[0, 1]), int(use.sum())

    rmse, r, n = compare(0.0, 0.0)
    moves = [-62.5, -31.25, 0.0, 31.25, 62.5]
    scan = {(dx, dy): compare(dx, dy)[0] for dx in moves for dy in moves}
    best = min(scan, key=scan.get)
    return {"against": f"dataset.hdf5 {name}/ELEV2020, 30 m, EPSG:3310, upper-left as in landfire/{name}/lf2016.json",
            "cells_compared": n, "rmse_m": round(rmse, 2), "correlation": round(r, 6),
            "rmse_m_pack_moved_by_31_m": round(min(v for k, v in scan.items() if max(map(abs, k)) == 31.25), 2),
            "rmse_m_pack_moved_by_62_m": round(min(v for k, v in scan.items() if max(map(abs, k)) == 62.5), 2),
            "best_move_m": list(best)}


# ---------------------------------------------------------------------------------------------------------------
# one fire

def requests_for(row: dict, service: dict) -> dict:
    """layer -> (workspace, coverage, cache path, URL) for a fire, and its fuel version."""
    g = row["grid"]
    if g["crs"] != GRID_CRS:
        raise SystemExit(f"{row['key']}: grid in {g['crs']}, this script is written for {GRID_CRS}")
    box = native_box(g["upper_left"][0], g["upper_left"][1], g["height"], g["width"], g["cell_m"])
    version = fuel_version(row["year"], service)
    wanted = {"fuel": (version["workspace"], version["fuel"]), "terrain": TERRAIN[:2]}
    for layer in ("canopy", "disturbance"):
        if version[layer] in service["coverages"]:
            wanted[layer] = (version["workspace"], version[layer])
    out = {}
    for layer, (workspace, coverage) in wanted.items():
        if coverage not in service["coverages"]:
            raise SystemExit(f"{coverage} is not in the service's GetCapabilities")
        name = f"{coverage}_{box[0]:.0f}_{box[1]:.0f}_{box[2]:.0f}_{box[3]:.0f}.tif"
        out[layer] = (workspace, coverage, CACHE / row["key"] / name, coverage_url(workspace, coverage, box))
    return {"box": box, "version": version, "layers": out}


def build_fire(row: dict, plan: dict, service: dict) -> dict:
    key = row["key"]
    z = np.load(FIRES / row["file"])
    arrival = z["arrival_step"]
    h, w = arrival.shape
    west, north, cell = float(z["upper_left"][0]), float(z["upper_left"][1]), float(z["cell_m"])
    if str(z["crs"]) != GRID_CRS or [h, w] != [row["grid"]["height"], row["grid"]["width"]]:
        raise SystemExit(f"{key}: the .npz grid is not the one in index.json")
    H, W = h + 2 * PAD, w + 2 * PAD
    west_p, north_p = west - PAD * cell, north + PAD * cell
    inner = (slice(PAD, PAD + h), slice(PAD, PAD + w))

    indices, layers, native, where_of = {}, {}, {}, {}
    for layer, (workspace, coverage, path, url) in plan["layers"].items():
        values, transform = read(path)
        where = (tuple(transform)[:6], values.shape)
        if where not in indices:
            idx = cell_index(transform, values.shape, west_p, north_p, cell, H, W)
            per_cell = np.bincount(idx[idx >= 0], minlength=H * W)
            if per_cell.min() < MIN_NATIVE:
                raise RuntimeError(f"{key}: a grid cell received {per_cell.min()} native cells: the box is too small")
            indices[where] = (idx, per_cell)
        native[layer] = values
        got = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
        layers[layer] = {
            "service": WCS.format(workspace=workspace), "coverage": f"landfire_wcs__{coverage}", "request": url,
            "bytes": path.stat().st_size, "retrieved": got.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "native_shape": list(values.shape), "native_upper_left": [transform.c, transform.f],
            "cache": str(path.relative_to(FIRES)),
        }
        where_of[layer] = where

    idx, per_cell = indices[where_of["fuel"]]
    fuel = fuel_on_grid(idx, native["fuel"], H * W)
    g = {
        "unburnable": fuel["unburnable"].reshape(H, W)[inner],
        "fuel_share": fuel["fuel_share"].reshape(len(GROUPS), H, W)[(slice(None),) + inner],
        "fbfm40_mode": fuel["mode"].reshape(H, W)[inner],
        "n_native": fuel["n"].reshape(H, W)[inner].astype(np.uint8),
    }
    spread_native = [int(per_cell.min()), round(float(per_cell.mean()), 2), int(per_cell.max())]
    counts = {"native_cells_per_grid_cell_min_mean_max": spread_native,
              "grid_cells_without_fuel_data": int((g["n_native"] == 0).sum()),
              "grid_cells_without_fuel_data_or_elevation": None,
              "fuel_values_taken_as_no_data": fuel["no_data"]}
    idx, _ = indices[where_of["terrain"]]
    elev, bad = mean_on_grid(idx, native["terrain"], -500.0, 9000.0, H * W)
    counts["elevation_native_cells_out_of_range"] = bad
    g["elev_m"] = elev.reshape(H, W)[inner]
    counts["grid_cells_without_fuel_data_or_elevation"] = int(((g["n_native"] == 0) & np.isnan(g["elev_m"])).sum())
    g["grid_north_deg"] = grid_north(west, north, h, w, cell)
    g["slope_deg"], g["aspect_deg"] = slope_aspect(elev.reshape(H, W), cell, g["grid_north_deg"])
    if "canopy" in plan["layers"]:
        idx, _ = indices[where_of["canopy"]]
        cover, bad = mean_on_grid(idx, native["canopy"], 0.0, 100.0, H * W)
        counts["canopy_native_cells_out_of_range"] = bad
        g["canopy_cover"] = cover.reshape(H, W)[inner]
    fdist_inside = recent_inside = None
    if "disturbance" in plan["layers"]:
        idx, _ = indices[where_of["disturbance"]]
        v = native["disturbance"]
        flag = np.where(v == 0, 0, np.where((v >= 100) & (v <= 999), 1, -1))
        share, bad = mean_on_grid(idx, flag, 0.0, 1.0, H * W)
        counts["disturbance_native_cells_out_of_range"] = bad
        g["disturbed"] = share.reshape(H, W)[inner]
        fdist_inside, recent_inside = codes_inside(idx, v, np.pad(arrival >= 0, PAD))
    for name, layer in g.items():
        if layer.shape[-2:] != (h, w):
            raise RuntimeError(f"{key}: {name} has shape {layer.shape}, the fire's grid is {(h, w)}")

    version = plan["version"]
    meta = {
        "key": key, "year": row["year"], "ticket": "DS-018",
        "written_by": "validation/scripts/fetch_feds_fires_ground.py",
        "retrieved": max(v["retrieved"] for v in layers.values()),
        "landfire": {
            "fuel_version": version["label"], "fuel_describes_year": version["describes_year"],
            "prefire": version["prefire"], "prefire_reason": version["reason"],
            "prefire_covers": "fuel, canopy and disturbance layers; terrain is taken not to change with a fire",
            "terrain_version": TERRAIN[2],
            "fbfm40_years_on_service": service["fbfm40_years"],
            "capabilities": CAPABILITIES,
        },
        "layers": layers,
        "bytes_fetched": sum(v["bytes"] for v in layers.values()),
        "request_box_epsg5070": list(plan["box"]),
        "resampling": ("none by the service (native 30 m cells, lattice checked). Each native cell goes to the 125 m "
                       "cell holding its centre; shares and means are over those cells"),
        "placement_route": ("native centre EPSG:5070 -> lon/lat (pyproj EPSG:4326 -> EPSG:5070, backwards) -> "
                            "EPSG:9311 (pyproj default EPSG:4326 -> EPSG:9311, forwards: the transformation "
                            "index.json source.datum_shift shows to reproduce the archive's x/y)"),
        "grid": {"crs": GRID_CRS, "cell_m": cell, "upper_left": [west, north], "width": w, "height": h,
                 "row_0": "north", "same_as": row["file"],
                 "grid_north_deg_at_centre": round(float(g["grid_north_deg"][h // 2, w // 2]), 3)},
        "fuel_groups": {name: [codes[0], codes[-1]] for name, codes in GROUPS},
        "unburnable_codes": [UNBURNABLE[0], UNBURNABLE[-1]],
        "counts": counts,
        "checks": checks(z, g, cell),
    }
    meta["checks"]["scar"]["fdist_codes_inside"] = fdist_inside
    meta["checks"]["scar"]["recently_disturbed_inside"] = recent_inside
    if row.get("campaign_name"):
        meta["checks"]["campaign_pack_elevation"] = pack_check(row["campaign_name"], g["elev_m"], west, north, cell)
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps(meta, indent=1)
    np.savez_compressed(
        OUT / f"{key}.npz", **g,
        fuel_groups=np.array([name for name, _ in GROUPS]),
        fuel_ranges=np.array([[codes[0], codes[-1]] for _, codes in GROUPS], dtype=np.int16),
        landfire_version=np.array(version["label"]), prefire=np.array(version["prefire"]),
        terrain_version=np.array(TERRAIN[2]),
        upper_left=z["upper_left"], cell_m=z["cell_m"], crs=z["crs"], shape=z["shape"],
        key=np.array(key), year=z["year"], meta_json=np.array(text))
    (OUT / f"{key}.json").write_text(text + "\n")
    return meta


# ---------------------------------------------------------------------------------------------------------------
# the report

def spread(values: list, digits: int = 1, scale: float = 1.0) -> str:
    if not values:
        return "no fires"
    q = np.percentile(np.array(values, dtype=float) * scale, [0, 25, 50, 75, 90, 100])
    return (f"min {q[0]:.{digits}f}, quartile {q[1]:.{digits}f}, median {q[2]:.{digits}f}, quartile {q[3]:.{digits}f}, "
            f"90th percentile {q[4]:.{digits}f}, max {q[5]:.{digits}f} (n = {len(values)})")


def num(v, digits: int = 2, scale: float = 1.0) -> str:
    return "-" if v is None else f"{v * scale:.{digits}f}"


def scan_table(total: np.ndarray, base: int) -> list:
    lines = ["| ground layer taken from | " + " | ".join(f"{dx:+d} col" for dx in range(-SCAN, SCAN + 1)) + " |",
             "|---|" + "---:|" * (2 * SCAN + 1)]
    for dy in range(-SCAN, SCAN + 1):
        cells = " | ".join(f"{100 * total[dy + SCAN, dx + SCAN] / max(base, 1):.2f}" for dx in range(-SCAN, SCAN + 1))
        lines.append(f"| {dy:+d} row | {cells} |")
    return lines


def write_report(rows: list, n_selected: int) -> str:
    metas = [json.loads((OUT / f"{r['key']}.json").read_text()) for r in rows if (OUT / f"{r['key']}.json").exists()]
    pre = [m for m in metas if m["landfire"]["prefire"]]
    post = [m for m in metas if not m["landfire"]["prefire"]]
    names = [name for name, _ in GROUPS]
    L = ["# Ground layers of the FEDS fires: versions, bytes and checks (DS-018)", "",
         f"Written by `validation/scripts/fetch_feds_fires_ground.py` on {dt.date.today().isoformat()}; read its "
         "docstring for the sources and for how each layer is built. Every number here is computed from the files in "
         "this folder.", "",
         f"- fires built: {len(metas)} of the {n_selected} in `index.json` with a raster",
         f"- `prefire: true`: {len(pre)}; `prefire: false`: {len(post)}"
         + (f" ({', '.join(m['key'] for m in post)})" if post else ""),
         f"- bytes fetched (the cached replies these files were built from): "
         f"{sum(m['bytes_fetched'] for m in metas):,} ({sum(m['bytes_fetched'] for m in metas) / 1e6:.1f} MB)",
         f"- fuel versions used: {sorted({m['landfire']['fuel_version'] for m in metas})}; terrain: "
         f"{sorted({m['landfire']['terrain_version'] for m in metas})}",
         f"- FBFM40 versions the service lists (`LF<year>_FBFM40_CONUS`): "
         f"{sorted({y for m in metas for y in m['landfire']['fbfm40_years_on_service']})}",
         f"- canopy cover written for {sum('canopy' in m['layers'] for m in metas)} of {len(metas)} fires; "
         f"`disturbed` for {sum('disturbance' in m['layers'] for m in metas)}", ""]

    # placement
    share = {m["key"]: m["checks"]["placement"]["share"] for m in metas}
    L += ["## Placement: burned cells that are unburnable ground", "",
          f"Share of a fire's burned cells (`arrival_step >= 0`) with `unburnable >= {BLOCKED}`, percent. Small is "
          "expected; large would mean the layers sit in the wrong place, or a fire that crossed ground LANDFIRE calls "
          "unburnable.", "",
          f"- over all fires: {spread(list(share.values()), 2, 100.0)}",
          f"- the same share over every cell of the grids, burned or not: "
          f"{spread([m['checks']['placement']['whole_grid_share'] for m in metas], 2, 100.0)}",
          f"- burned cells without any fuel data, all fires: "
          f"{sum(m['checks']['placement']['burned_cells_without_fuel_data'] for m in metas)}", ""]
    flagged = sorted((m for m in metas if share[m["key"]] > PLACEMENT_FLAG), key=lambda m: -share[m["key"]])
    L += [f"Fires over {100 * PLACEMENT_FLAG:.0f} % ({len(flagged)}), with the most common code of the cells "
          "concerned (91 urban, 92 snow/ice, 93 agriculture, 98 water, 99 barren):", ""]
    if flagged:
        L += ["| key | burned cells | unburnable | share % | by code |", "|---|---:|---:|---:|---|"]
        for m in flagged:
            p = m["checks"]["placement"]
            codes = ", ".join(f"{NB_NAMES.get(int(c), c)} {t}" for c, t in
                              sorted(p["by_most_common_code"].items(), key=lambda kv: -kv[1]))
            L.append(f"| {m['key']} | {p['burned_cells']} | {p['burned_unburnable_cells']} | {100 * p['share']:.2f} "
                     f"| {codes} |")
    else:
        L.append("none")
    L.append("")

    # shift scan
    for what, base_key, title in (("burned", "burned_cells", "burned cells"),
                                  ("detections", None, "cells holding a VIIRS detection")):
        total = sum(np.array(m["checks"]["shift_scan"][what]) for m in metas)
        base = sum(m["checks"]["placement"][base_key] if base_key else m["checks"]["shift_scan"]["detection_cells"]
                   for m in metas)
        best = np.unravel_index(np.argmin(total), total.shape)
        L += [f"### Shift scan, {title}", "",
              f"Percent of the {base:,} {title} of all fires that are unburnable ground when the ground layer is "
              "read some cells away (+row = further south, +col = further east). A flat table means the scan cannot "
              "see; a clear minimum away from the centre would mean the layers are misplaced. In place: "
              f"{100 * total[SCAN, SCAN] / max(base, 1):.2f} %. Smallest: {100 * total[best] / max(base, 1):.2f} % at "
              f"{best[0] - SCAN:+d} row, {best[1] - SCAN:+d} col.", ""]
        L += scan_table(total, base) + [""]

    # campaign pack
    packs = [(m["key"], m["checks"].get("campaign_pack_elevation")) for m in metas]
    packs = [(k, p) for k, p in packs if p]
    L += ["## Placement: the six campaign fires against the campaign pack's elevation", "",
          "`elev_m` against the pack's 30 m elevation (`dataset.hdf5`, `ELEV2020`, EPSG:3310) put on the same 125 m "
          "grid by the same binning. Same LANDFIRE source, a different route to the grid: this tests the placement "
          "(datum shift included), not the data. The pack is also moved by up to 62.5 m each way in steps of 31.25 m; "
          "if the layers sit right, no move fits better than none.", ""]
    if packs:
        L += ["| key | cells compared | RMSE m | correlation | best RMSE with the pack moved 31 m | moved 62 m | "
              "best move (x, y) m |", "|---|---:|---:|---:|---:|---:|---|"]
        for k, p in packs:
            L.append(f"| {k} | {p['cells_compared']} | {p['rmse_m']:.2f} | {p['correlation']:.5f} | "
                     f"{p['rmse_m_pack_moved_by_31_m']:.2f} | {p['rmse_m_pack_moved_by_62_m']:.2f} | "
                     f"{p['best_move_m']} |")
    else:
        L.append("not run: no campaign fire among the fires built, or the pack is not on this machine")
    L.append("")

    # scar
    L += ["## Scar check: inside the final perimeter against a ring 1 to 3 km outside it", "",
          "Mean `unburnable`, mean share of each fuel group and mean canopy cover over the burned cells and over the "
          "cells more than 1 km and at most 3 km from the nearest burned cell. Distance = half the sum of absolute "
          "differences between the two 7-part compositions (0 = the same, 1 = nothing in common). A fuel layer mapped "
          "before the fire should look alike inside and outside, as far as fires do not pick their ground; one mapped "
          "after it shows the scar.", ""]
    for label, group in (("`prefire: true`", pre), ("`prefire: false`", post)):
        d = [m["checks"]["scar"]["composition_distance"] for m in group]
        c = [m["checks"]["scar"]["canopy_inside_minus_ring"] for m in group]
        f = [m["checks"]["scar"]["disturbed_inside_minus_ring"] for m in group]
        r = [m["checks"]["scar"]["recently_disturbed_inside"] for m in group]
        L += [f"- {label}, distance: {spread([v for v in d if v is not None], 3)}",
              f"- {label}, canopy cover inside minus ring, points: {spread([v for v in c if v is not None], 1)}",
              f"- {label}, `disturbed` inside minus ring: {spread([v for v in f if v is not None], 3)}",
              f"- {label}, share of the inside with a fresh disturbance code: "
              f"{spread([v for v in r if v is not None], 3)}"]
    dist = [[m["checks"]["scar"]["composition_distance"] for m in group
             if m["checks"]["scar"]["composition_distance"] is not None] for group in (pre, post)]
    if all(dist):
        L += ["", "The distances of the two groups " + (
            "overlap, so the fuel shares alone cannot tell a scar from a fire's choice of ground."
            if min(dist[1]) <= max(dist[0]) else "do not overlap.")]
    L += ["", "`disturbed` is the direct test. It is LANDFIRE's own record, in the same release as the fuel layer "
          "(`LF2016_FDist_CONUS`), of where it changed the fuel for a disturbance; for LF2016 these are the "
          "disturbances of 2009 or 2010 to 2016, aged to 2019 or 2020 (landfire.gov/data/lf2016). Its codes are three "
          "digits. The fires of 2016 carry 112, 122 and 132 (tables below), which fits LANDFIRE's convention as I "
          "remember it (not looked up): first digit the kind (1 fire, 2 and 3 mechanical, 4 wind, 5 insects, "
          "6 disease), second the severity (1 low to 3 high), third the time since (1 = one year, 2 = two to five, "
          "3 = six to ten), counted from the year the fuel was aged to. So a last digit of 2 marks the youngest scars "
          "the layer has, those of about 2015 and 2016, and 3 older ones. A fresh disturbance code is one whose last "
          "digit is 1 or 2.", "",
          "Fresh codes inside the perimeter, by the fire's year. If LF2016 carried the scar of a later fire, the "
          "fires of that year would stand out here as the fires of 2016 do:", "",
          "| year | fires | prefire | fresh share inside: median | max | fire of the max |",
          "|---|---:|---|---:|---:|---|"]
    tops = []
    for year in sorted({m["year"] for m in metas}):
        group = [m for m in metas if m["year"] == year and m["checks"]["scar"]["recently_disturbed_inside"] is not None]
        if group:
            top = max(group, key=lambda m: m["checks"]["scar"]["recently_disturbed_inside"])
            values = [m["checks"]["scar"]["recently_disturbed_inside"] for m in group]
            L.append(f"| {year} | {len(group)} | {str(group[0]['landfire']['prefire']).lower()} | "
                     f"{np.median(values):.3f} | {max(values):.3f} | {top['key']} |")
            tops.append(top["key"])
    L.append("")
    L += [f"- {key}, checked by hand, {HAND_CHECKS[key]}" for key in tops if key in HAND_CHECKS]
    L.append("")
    for label, group in (("`prefire: true`", pre), ("`prefire: false`", post)):
        if not group:
            continue
        L += [f"Mean over the {len(group)} fires with {label} (each fire counts once):", "",
              "| where | unburnable | " + " | ".join(names) + " | canopy cover % | disturbed |",
              "|---|---:|" + "---:|" * 8]
        for where, title in (("inside", "inside"), ("ring_1_to_3_km", "ring")):
            parts = [m["checks"]["scar"][where] for m in group if m["checks"]["scar"][where]["unburnable"] is not None]
            cols = [np.mean([p["unburnable"] for p in parts])] + [np.mean([p["groups"][i] for p in parts])
                                                                 for i in range(len(GROUPS))]
            cover = [p["canopy_cover"] for p in parts if p["canopy_cover"] is not None]
            hurt = [p["disturbed"] for p in parts if p["disturbed"] is not None]
            L.append(f"| {title} | " + " | ".join(f"{v:.3f}" for v in cols)
                     + (f" | {np.mean(cover):.1f}" if cover else " | -")
                     + (f" | {np.mean(hurt):.3f} |" if hurt else " | - |"))
        L.append("")

    def scar_rows(group: list) -> list:
        out = ["| key | prefire | distance | disturbed in / ring | fresh inside | unburnable in / ring | "
               + " | ".join(f"{n} in / ring" for n in names) + " | canopy in / ring | FDist codes inside |",
               "|---|---|---:|---|---:|---|" + "---|" * 8]
        for m in group:
            s = m["checks"]["scar"]
            a, b = s["inside"], s["ring_1_to_3_km"]
            pairs = [f"{num(a['disturbed'])} / {num(b['disturbed'])}", num(s["recently_disturbed_inside"]),
                     f"{num(a['unburnable'])} / {num(b['unburnable'])}"]
            pairs += [f"{num(x)} / {num(y)}" for x, y in zip(a["groups"], b["groups"])]
            pairs += [f"{num(a['canopy_cover'], 0)} / {num(b['canopy_cover'], 0)}"]
            inside = (s.get("fdist_codes_inside") or {}).items()
            codes = ", ".join(f"{c} {100 * v:.0f}%" for c, v in inside if v >= 0.02)
            out.append(f"| {m['key']} | {str(m['landfire']['prefire']).lower()} | "
                       f"{num(s['composition_distance'], 3)} | " + " | ".join(pairs) + f" | {codes} |")
        return out + [""]

    marked = [m for m in metas if (m["checks"]["scar"]["disturbed_inside_minus_ring"] or 0) >= SCAR_DISTURBED_FLAG]
    marked.sort(key=lambda m: -m["checks"]["scar"]["disturbed_inside_minus_ring"])
    L += [f"Fires whose inside is more disturbed than the ring by {SCAR_DISTURBED_FLAG} or more (a scar the fuel layer "
          f"knows of): {len(marked)}, of which {sum(m in pre for m in marked)} with `prefire: true`. For a fire with "
          "`prefire: true` read the codes: last digit 3 is an older fire's scar that this fire burned over again, "
          "which is ground as it was before the fire and no fault.", ""]
    if marked:
        L += scar_rows(marked)
    quiet = [m for m in post if m not in marked]
    if quiet:
        L += ["Fires with `prefire: false` whose inside is NOT marked as disturbed:", ""] + scar_rows(quiet)
    sharp = [m for m in metas if m not in marked
             and ((m["checks"]["scar"]["composition_distance"] or 0) >= SCAR_DISTANCE_FLAG
                  or abs(m["checks"]["scar"]["canopy_inside_minus_ring"] or 0) >= SCAR_CANOPY_FLAG)]
    sharp.sort(key=lambda m: -(m["checks"]["scar"]["composition_distance"] or 0))
    L += [f"Other fires where inside and ring differ sharply (distance >= {SCAR_DISTANCE_FLAG}, or canopy cover "
          f"differing by {SCAR_CANOPY_FLAG:.0f} points or more): {len(sharp)}, of which {sum(m in pre for m in sharp)} "
          "with `prefire: true`. Their inside is not marked as more disturbed than the ring, so these are read as "
          "differences of ground, not as "
          "scars.", ""]
    if sharp:
        L += scar_rows(sharp)

    # elevation
    L += ["## Elevation", "",
          f"- lowest cell of any fire: {min(m['checks']['elevation']['min_m'] for m in metas):.0f} m; highest: "
          f"{max(m['checks']['elevation']['max_m'] for m in metas):.0f} m",
          f"- per-fire mean elevation, m: {spread([m['checks']['elevation']['mean_m'] for m in metas], 0)}",
          f"- per-fire mean slope of the 125 m grid, degrees: "
          f"{spread([m['checks']['elevation']['slope_mean_deg'] for m in metas], 1)}",
          f"- cells without elevation, all fires: {sum(m['checks']['elevation']['cells_without'] for m in metas)}; "
          f"cells without fuel data: {sum(m['counts']['grid_cells_without_fuel_data'] for m in metas)}", ""]
    gaps = [m for m in metas
            if m["counts"]["grid_cells_without_fuel_data"] or m["checks"]["elevation"]["cells_without"]]
    if gaps:
        L += ["Fires with cells LANDFIRE does not cover (NaN in the layers, `n_native` 0). Cells without fuel data and "
              "without elevation are open sea on the fires concerned (all on the California coast); cells without "
              "fuel data but with elevation lie in Canada or Mexico, where the fuel layers end at the border (read "
              "off the fires' positions, not checked against a coastline or a border file):", "",
              "| key | grid cells | without fuel data | of which also without elevation | burned cells | "
              "burned without fuel data |", "|---|---:|---:|---:|---:|---:|"]
        L += [f"| {m['key']} | {m['grid']['width'] * m['grid']['height']} | "
              f"{m['counts']['grid_cells_without_fuel_data']} | "
              f"{m['counts']['grid_cells_without_fuel_data_or_elevation']} | "
              f"{m['checks']['placement']['burned_cells']} | "
              f"{m['checks']['placement']['burned_cells_without_fuel_data']} |" for m in gaps]
        L.append("")

    # per fire
    L += ["## Per fire", "",
          "`placed %` is the placement share; `dist` the scar distance; `unb`, `cc`, `disturbed` the mean "
          "`unburnable`, canopy cover and `disturbed` inside / in the ring; `fresh` the share of the inside with a "
          "fresh disturbance code; `north` is `grid_north_deg` at the grid's centre.", "",
          "| key | fuel version | prefire | bytes fetched | grid w x h | burned cells | placed % | dist | "
          "unb in / ring | cc in / ring | disturbed in / ring | fresh | elev min / mean / max m | north |",
          "|---|---|---|---:|---|---:|---:|---:|---|---|---|---:|---|---:|"]
    for m in metas:
        c, s, e = m["checks"]["placement"], m["checks"]["scar"], m["checks"]["elevation"]
        a, b = s["inside"], s["ring_1_to_3_km"]
        L.append(f"| {m['key']} | LF{m['landfire']['fuel_describes_year']} | {str(m['landfire']['prefire']).lower()} | "
                 f"{m['bytes_fetched']:,} | {m['grid']['width']} x {m['grid']['height']} | {c['burned_cells']} | "
                 f"{100 * c['share']:.2f} | {num(s['composition_distance'], 3)} | "
                 f"{num(a['unburnable'])} / {num(b['unburnable'])} | "
                 f"{num(a['canopy_cover'], 0)} / {num(b['canopy_cover'], 0)} | "
                 f"{num(a['disturbed'])} / {num(b['disturbed'])} | {num(s['recently_disturbed_inside'])} | "
                 f"{e['min_m']:.0f} / {e['mean_m']:.0f} / {e['max_m']:.0f} | "
                 f"{m['grid']['grid_north_deg_at_centre']:.1f} |")
    L.append("")
    text = "\n".join(L)
    (OUT / "report.md").write_text(text)
    return text


# ---------------------------------------------------------------------------------------------------------------
# self-check

def self_check() -> None:
    cell = 125.0
    r, c = np.mgrid[0:7, 0:9].astype(np.float64)
    east, up = c * cell, -r * cell
    for name, z, want_slope, want_aspect in (
            ("falls to the east", -0.1 * east, np.degrees(np.arctan(0.1)), 90.0),
            ("falls to the north", -0.2 * up, np.degrees(np.arctan(0.2)), 0.0),
            ("falls to the south-west", 0.1 * east + 0.1 * up, np.degrees(np.arctan(0.1 * np.sqrt(2))), 225.0),
            ("flat", 0.0 * east, 0.0, np.nan)):
        slope, aspect = slope_aspect(z, cell, 0.0)
        turn = (aspect - want_aspect + 180.0) % 360.0 - 180.0
        if not (np.allclose(slope, want_slope, atol=1e-4) and (np.isnan(aspect).all() if np.isnan(want_aspect)
                                                                 else np.abs(turn).max() < 1e-3)):
            raise SystemExit(f"self-check: plane that {name}: slope {slope[0, 0]}, aspect {aspect[0, 0]}")
    # A real place west of the grid's central meridian: planes that fall towards TRUE north and TRUE east.
    x0, y0 = FEDS.transform(-121.0, 40.0)
    h, w = 40, 40
    west, north = np.floor(x0 / cell) * cell, np.floor(y0 / cell) * cell
    XX, YY = np.meshgrid(west + (np.arange(-1, w + 1) + 0.5) * cell, north - (np.arange(-1, h + 1) + 0.5) * cell)
    lon, lat = FEDS.transform(XX.ravel(), YY.ravel(), direction=INVERSE)
    lon, lat = lon.reshape(XX.shape), lat.reshape(XX.shape)
    turned = grid_north(west, north, h, w, cell)
    for name, z, want in (("true north", -1e4 * lat, 0.0), ("true east", -1e4 * lon, 90.0)):
        _, aspect = slope_aspect(z, cell, turned)
        off = np.abs((aspect - want + 180.0) % 360.0 - 180.0).max()
        if off > 1.5:
            raise SystemExit(f"self-check: a plane falling towards {name} at lon -121 gets aspect {off:.2f} deg off")
    # grid_north by a second method: the grid direction of a small step north, sign turned round.
    xc, yc = west + (w / 2 + 0.5) * cell, north - (h / 2 + 0.5) * cell
    lo, la = FEDS.transform(xc, yc, direction=INVERSE)
    x2, y2 = FEDS.transform(lo, la + 1e-3)
    second = -np.degrees(np.arctan2(x2 - xc, y2 - yc))
    first = float(turned[h // 2, w // 2])
    if not (-16.0 < first < -11.0 and abs(first - second) < 1.5):
        raise SystemExit(f"self-check: grid north at lon -121, lat 40: {first:.2f} and {second:.2f} deg")
    # binning: three native cells in grid cell 0 (one urban, two GR1), one TL5 in cell 1, one no-data in cell 1.
    f = fuel_on_grid(np.array([0, 0, 0, 1, 1, -1], dtype=np.int32), np.array([91, 101, 101, 185, 32767, 91]), 3)
    grass, litter = [n for n, _ in GROUPS].index("Grass"), [n for n, _ in GROUPS].index("TimberLitter")
    ok = (np.allclose(f["unburnable"][:2], [1 / 3, 0]) and np.isnan(f["unburnable"][2])
          and np.allclose(f["fuel_share"][grass][:2], [2 / 3, 0]) and np.allclose(f["fuel_share"][litter][:2], [0, 1])
          and list(f["mode"]) == [101, 185, 0] and list(f["n"]) == [3, 1, 0] and f["no_data"] == {"32767": 1})
    mean, bad = mean_on_grid(np.array([0, 0, 1, -1], dtype=np.int32), np.array([100, 200, -9999, 5]), -500, 9000, 3)
    if not (ok and mean[0] == 150 and np.isnan(mean[1]) and np.isnan(mean[2]) and bad == 1):
        raise SystemExit("self-check: the binning arithmetic is wrong")
    found = bin_points(np.array([124.9, 125.0, -0.1]), np.array([-0.1, -125.0, -1.0]), 0.0, 0.0, cell, 2, 2)
    if found.tolist() != [0, 3, -1]:
        raise SystemExit("self-check: cell lookup is wrong")
    log(f"self-check passed: planes, true-north and true-east planes at lon -121 (grid north {first:.2f} deg, "
        f"second method {second:.2f}), binning")


# ---------------------------------------------------------------------------------------------------------------

def selected() -> list:
    index = json.loads((FIRES / "index.json").read_text())
    return [r for r in index["fires"] if r.get("file")]


def main() -> None:
    global _offline
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, help="only the first N fires of the set")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires (keys as in index.json)")
    ap.add_argument("--offline", action="store_true", help="make no request: stop if something is not in the cache")
    ap.add_argument("--self-check", action="store_true", help="run the self-check and stop")
    args = ap.parse_args()
    self_check()
    if args.self_check:
        return
    _offline = args.offline
    CACHE.mkdir(parents=True, exist_ok=True)
    every = selected()
    rows = every
    if args.only:
        unknown = set(args.only) - {r["key"] for r in every}
        if unknown:
            raise SystemExit(f"not in index.json with a raster: {sorted(unknown)}")
        rows = [r for r in every if r["key"] in args.only]
    if args.limit:
        rows = rows[:args.limit]

    service = offered()
    log(f"service lists {len(service['coverages'])} coverages; FBFM40 of {service['fbfm40_years']}")
    plans = {r["key"]: requests_for(r, service) for r in rows}
    t0 = time.time()
    failed = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {key: [pool.submit(fetch, url, path, "tiff") for _, _, path, url in plan["layers"].values()]
                   for key, plan in plans.items()}
        for i, r in enumerate(rows, 1):
            key = r["key"]
            try:
                for f in futures[key]:
                    f.result()
                m = build_fire(r, plans[key], service)
            except RuntimeError as e:
                failed.append(key)
                log(f"{key}: FAILED: {e}")
                continue
            c, s = m["checks"]["placement"], m["checks"]["scar"]
            log(f"[{i}/{len(rows)}] {key}: {m['landfire']['fuel_version']}, prefire {m['landfire']['prefire']}, "
                f"{m['bytes_fetched'] / 1e6:.1f} MB, placement {100 * c['share']:.2f} %, scar distance "
                f"{s['composition_distance']}, {time.time() - t0:.0f} s")
    write_report(every, len(every))
    logged = sum(1 for _ in open(LOG)) if LOG.exists() else 0
    print(f"- fires asked for: {len(rows)}; built: {len(rows) - len(failed)}; failed: {failed or 'none'}")
    print(f"- requests this run: {_requests['n']} ({_requests['bytes'] / 1e6:.1f} MB) in {time.time() - t0:.0f} s; "
          f"in requests.log over all runs: {logged}")
    print(f"- report: {OUT / 'report.md'}")


if __name__ == "__main__":
    main()
