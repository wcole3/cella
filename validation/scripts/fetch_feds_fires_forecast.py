#!/usr/bin/env python
"""Archived GFS forecasts of daily fire weather for every fire of the FEDS out-of-sample set (DS-044).

Why: E80 found that a weather-aware fit gains from the day's own weather, read from gridMET, which is an analysis
made after the fact ("perfect forecast"). To measure how much of that gain survives a real forecast, each fire needs
the weather of each of its days as it was forecast the evening before. This script writes one small JSON per fire
with five daily terms (`vpd`, `vs`, `rmin`, `tmmx`, `pr`) at three leads from one model, the NCEP GFS. It prepares
data only; no existing file changes.

Source: NCAR GDEX (formerly RDA) dataset d084001, "NCEP GFS 0.25 Degree Global Forecast Grids"
(doi:10.5065/D65D8PWK), the operational GFS `pgrb2.0p25` files from 2015 on, four runs a day, 3-hourly forecast
hours. No login. The files are 230-530 MB of global GRIB2 each and have no byte index, so they are not downloaded;
the archive's THREDDS server cuts a box out of one file per request (NetCDF Subset Service):

    https://tds.gdex.ucar.edu/thredds/ncss/grid/files/d084001/<YYYY>/<YYYYMMDD>/gfs.0p25.<YYYYMMDDHH>.f<FFF>.grib2
        ?var=<name>&var=<name>...&north=<N>&south=<S>&west=<W>&east=<E>&accept=netcdf3

`<YYYYMMDDHH>` is the run (00, 06, 12 or 18 UTC), `<FFF>` the forecast hour. One request per GFS file. The names
asked for (read from the files' `dataset.xml` on 2026-11-19, the same in files of 2016, 2017, 2019 and 2021):

    Temperature_height_above_ground             K           levels 2, 80, 100 m   the 2 m level is used
    Relative_humidity_height_above_ground       %           level 2 m
    u-component_of_wind_height_above_ground     m/s         levels 10, 80, 100 m  the 10 m level is used
    v-component_of_wind_height_above_ground     m/s         (files of 2019-08 on: 10, 20, 30, 40, 50, 80, 100 m)
    Precipitation_rate_surface_6_Hour_Average   kg m-2 s-1  only from forecast hours divisible by 6: the mean
                                                            rate over the 6 hours ending at the valid time

The service cannot pick the 2 m and 10 m levels in one request (its `vertCoord` wants every variable on the same
levels), so all levels come back and the others are dropped here. A second request per file for the wind alone
(`&vertCoord=10`) was tried on 25 files of 2020 and gives the same 10 m wind, but it took as long as a request for
everything (12 s on average, against 10 s for the pilot's requests to files of 2021), so it would only add time.

Precipitation is taken from the mean rate times 21600 s, not from
`Total_precipitation_surface_6_Hour_Accumulation`: in the files of 2019-08-01 and 2021-08-01 (hours 9, 12, 30) the
server offers the accumulation only as `..._Mixed_intervals_Accumulation` (from memory: these GFS versions write
two accumulations, from hour 0 and over the last 6 hours), and a request for it fails ("Index out of range=-1").
On the 00 UTC run of 2016-08-01, hour 12, rate x 21600 and the 6-hour accumulation agree within 0.05 mm at every
node of the western US.

The box of a request. All files of day D are cut to one box: the smallest box of 0.25 degree nodes that holds the
`box_lonlat` of every fire of the set (all 106, whatever `--only` says) that has D among its days. One response
therefore serves every fire burning on that date, and requests are per unique date, not per fire. A fixed box over
the whole western US (74 x 79 nodes) was used for the first pilot; it costs 0.25 MB per file in 2016 and 2018 and
0.44 MB in 2021 (seven wind levels), which projects to 8.5 GB for the set. The per-day box projects to about 2 GB.
The box is part of the cache file name, and any cached response whose box holds the day's box is used, so the
pilot's files stay valid. Values at the same node do not depend on the box asked for (checked on the 00 UTC run of
2016-06-11, hour 12: a 3 x 3 and a 2 x 2 node response equal the full-box response node for node).

Days and leads. gridMET's day D runs from about 07:00 UTC on D to 07:00 UTC on D+1. The GFS valid times used for
day D are the eight 3-hourly times 09, 12, 15, 18, 21 UTC on D and 00, 03, 06 UTC on D+1; precipitation is the four
6-hour totals ending 12, 18 UTC on D and 00, 06 UTC on D+1, that is 06 UTC on D to 06 UTC on D+1 (one hour earlier
than gridMET's day). Per day, 8 files per lead:

    lead0   the shortest forecast hours of the most recent runs: 06 UTC run of D, hours 3 and 6 (valid 09, 12);
            12 UTC run, hours 3 and 6 (15, 18); 18 UTC run, hours 3 and 6 (21, 00); 00 UTC run of D+1, hours 3 and
            6 (03, 06). Hour 0 (the analysis) is not used because it carries no precipitation (assumed from
            the GFS products in general; not looked up in this archive).
    lead1   the 00 UTC run of D, forecast hours 9, 12, ..., 30. This run is complete around 04-05 UTC, the local
            evening before day D's burning period (assumed from the GFS schedule, not checked here).
    lead2   the 00 UTC run of D-1, forecast hours 33, 36, ..., 54: the same run time one day earlier.

Daily values. Each term is first formed at every grid node from the 3-hourly fields, then averaged over the fire's
box (the same order as gridMET, whose `tmmx` is the mean over cells of each cell's daily maximum):

    tmmx  K     maximum of the eight 2 m temperatures (instantaneous values every 3 hours, so a little below the
                true daily maximum)
    rmin  %     minimum of the eight 2 m relative humidities
    vpd   kPa   mean of the eight values of es(T) * (1 - RH / 100), es(T) = 0.6108 * exp(17.27 Tc / (Tc + 237.3))
                with Tc = T - 273.15 (Tetens, over water)
    vs    m/s   mean of the eight values of hypot(u10, v10): a scalar mean of speeds
    pr    mm    sum of the four 6-hour totals, each the mean rate x 21600 s

The box mean: the fire's `box_lonlat` (copied from its gridMET file) is covered by 8 x 8 sample points, each field
is interpolated bilinearly to them from the 0.25 degree nodes, and the 64 values are averaged. A box smaller than a
grid cell therefore still gets a value, from the 4 nodes around it. No land mask is applied: a coastal box takes
weight from sea nodes.

A value is null when any file it needs is missing: one missing 3-hourly file empties `tmmx`, `rmin`, `vpd` and `vs`
of that day and lead; `pr` needs only the four files of hours divisible by 6.

What is written, under `validation/data/feds_fires/`:

- `forecast/<key>.json` per fire: `key`, `box_lonlat` and `day` as in `weather/<key>.json`; `lead0`, `lead1`,
  `lead2`, each a dict of the five terms with one value per day; `units`; `daily_definition` per term; `leads`
  (the runs and forecast hours, as above); `n_nodes` (grid nodes with weight in the box mean); `missing` per lead
  (day -> the files that were not there); `model`, `grid`, `source`, `retrieved` (UTC time of the newest download
  used).
- `forecast/report.md`: the source and why, coverage per year, gaps, bytes, and the check tables below. Rewritten
  on every run from the fires of that run.
- `cache/forecast/<YYYYMMDD>/gfs.0p25.<YYYYMMDDHH>.f<FFF>.w<W>_s<S>_e<E>_n<N>.nc`: every response as the service
  sent it (NetCDF-3), the box in the name; `...f<FFF>.missing` where the server answered 404 (the archive does not
  hold that file); and `cache/forecast/requests.log`, one line per HTTP request (UTC time, status, bytes, seconds,
  URL). A re-run reads the cache and makes no request; `--offline` forbids requests outright.

Checks, printed on stdout and written to the report: (a) per year, the within-fire correlation and the mean
difference of `lead0` against gridMET for each term (different products: this says how different), and of `lead1`
and `lead2` against `lead0`; (b) coverage, gaps, bytes and request times; (c) the same checks per fire; (d) what
would change if only the four 6-hourly valid times were used (half the requests); and, when the run covers only
some fires, the projected cost of the whole set. Every response is also checked as it is read:
run time and forecast hour inside the file equal the ones asked for, the nodes are the ones the file name says,
the 2 m and 10 m levels are present, the precipitation interval is the 6 hours ending at the valid time, no value
is NaN.

Manners: 2 connections at once by default (`--workers`, at most 4), a pause after every request, a generic
User-Agent and nothing else in the headers. On HTTP 429 or 503, a timeout or a refused connection, all connections
wait together (1, 2, 4, 8 minutes) before the request is tried again; after 3 files in a row have failed for good
the run stops asking and builds from what is cached. The server stalled or went down three times in the hour of
the pilot at 4 connections (see the report), which is why the default is 2.

Usage:
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py            # all 106 fires
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py --only 2016_53789
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py --offline  # cache only
    (after a stop or an outage, the same command again continues from the cache)

Needs numpy and scipy (validation/.venv); scipy.io reads the NetCDF-3 responses.
"""
import argparse
import datetime as dt
import json
import math
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file

ROOT = Path(__file__).resolve().parents[1]
FIRES = ROOT / "data" / "feds_fires"
WEATHER = FIRES / "weather"
OUT = FIRES / "forecast"
CACHE = FIRES / "cache" / "forecast"
LOG = CACHE / "requests.log"
NCSS = ("https://tds.gdex.ucar.edu/thredds/ncss/grid/files/d084001/{y}/{ymd}/gfs.0p25.{ymd}{hh:02d}.f{f:03d}.grib2")
USER_AGENT = "python-geodata-client/1.0"
# The working grid: the 0.25 degree nodes of the western US. Every response is laid into it; nodes outside the
# response stay NaN. (West, south, east, north) as everywhere in this script.
WEST, SOUTH, EAST, NORTH, STEP = -124.0, 31.0, -104.5, 49.25, 0.25
NY, NX = 74, 79
T2, RH2, U10, V10 = ("Temperature_height_above_ground", "Relative_humidity_height_above_ground",
                     "u-component_of_wind_height_above_ground", "v-component_of_wind_height_above_ground")
RATE = "Precipitation_rate_surface_6_Hour_Average"
TERMS = ["vpd", "vs", "rmin", "tmmx", "pr"]
LEADS = ["lead0", "lead1", "lead2"]
VALID = list(range(9, 31, 3))   # hours after 00 UTC of day D: 09, 12, ..., 21 on D and 00, 03, 06 on D+1
SEVEN_LEVELS_FROM = dt.datetime(2019, 6, 12, 12)   # only for the projection of bytes: wind on 7 levels (assumed date)
SAMPLES = 8                     # the box mean uses SAMPLES x SAMPLES interpolated points
WORKERS, MAX_WORKERS = 2, 4     # connections at once: the default and the most --workers allows
PAUSE_S = 0.5                   # after every request, per connection
TRIES = 5
TIMEOUT_S = 300                 # single requests have taken up to 169 s
GIVE_UP_AFTER = 3               # files failed for good in a row before the run stops asking
BOX_IN_NAME = re.compile(r"\.w(-?[\d.]+)_s(-?[\d.]+)_e(-?[\d.]+)_n(-?[\d.]+)\.nc$")
UNITS = {"vpd": "kPa", "vs": "m/s", "rmin": "%", "tmmx": "K", "pr": "mm"}
DEFINITION = {
    "tmmx": "per node, max of 2 m temperature at the 8 valid times; then the box mean",
    "rmin": "per node, min of 2 m relative humidity at the 8 valid times; then the box mean",
    "vpd": "per node, mean over the 8 valid times of es(T)*(1-RH/100), es(T)=0.6108*exp(17.27*Tc/(Tc+237.3)) kPa, "
           "Tc=T-273.15, T and RH at 2 m; then the box mean",
    "vs": "per node, mean over the 8 valid times of hypot(u, v) at 10 m; then the box mean",
    "pr": "per node, sum of the four 6-hour totals (mean precipitation rate x 21600 s) ending 12, 18 UTC on D and "
          "00, 06 UTC on D+1; then the box mean",
}
LEAD_TEXT = {
    "lead0": "06 UTC run of D f003,f006; 12 UTC run of D f003,f006; 18 UTC run of D f003,f006; 00 UTC run of D+1 "
             "f003,f006 (valid 09,12,15,18,21 UTC on D and 00,03,06 UTC on D+1)",
    "lead1": "00 UTC run of D, f009,f012,f015,f018,f021,f024,f027,f030 (the same valid times)",
    "lead2": "00 UTC run of D-1, f033,f036,f039,f042,f045,f048,f051,f054 (the same valid times)",
}

_lock = threading.Lock()
_wait_until = 0.0
_requests = {"n": 0, "bytes": 0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def note_request(status, size: int, seconds: float, url: str):
    with _lock:
        _requests["n"] += 1
        _requests["bytes"] += size
        with open(LOG, "a") as f:
            now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            f.write(f"{now}\t{status}\t{size}\t{seconds:.2f}\t{url}\n")


# ---------------------------------------------------------------------------------------------------------------
# What to fetch

def files_of(day: dt.date) -> dict:
    """lead -> the eight (run time, forecast hour) of day D, in the order of VALID."""
    d0 = dt.datetime(day.year, day.month, day.day)
    out = {"lead0": [], "lead1": [], "lead2": []}
    for v in VALID:
        f0 = 3 if v % 6 == 3 else 6
        out["lead0"].append((d0 + dt.timedelta(hours=v - f0), f0))
        out["lead1"].append((d0, v))
        out["lead2"].append((d0 - dt.timedelta(days=1), v + 24))
    return out


def name_of(run: dt.datetime, f: int) -> str:
    return f"gfs.0p25.{run:%Y%m%d%H}.f{f:03d}"


def folder_of(run: dt.datetime) -> Path:
    return CACHE / f"{run:%Y%m%d}"


def marker_of(run: dt.datetime, f: int) -> Path:
    return folder_of(run) / (name_of(run, f) + ".missing")


def node_box(boxes: list) -> tuple:
    """The smallest (west, south, east, north) on 0.25 degree nodes that holds every box of the list."""
    west, south = min(b[0] for b in boxes), min(b[1] for b in boxes)
    east, north = max(b[2] for b in boxes), max(b[3] for b in boxes)
    out = (math.floor(west / STEP) * STEP, math.floor(south / STEP) * STEP,
           math.ceil(east / STEP) * STEP, math.ceil(north / STEP) * STEP)
    assert WEST <= out[0] < out[2] <= EAST and SOUTH <= out[1] < out[3] <= NORTH, f"{out} outside the working grid"
    return out


def holds(outer: tuple, inner: tuple) -> bool:
    return outer[0] <= inner[0] and outer[1] <= inner[1] and outer[2] >= inner[2] and outer[3] >= inner[3]


def nodes_in(box: tuple) -> int:
    return (round((box[2] - box[0]) / STEP) + 1) * (round((box[3] - box[1]) / STEP) + 1)


def path_of(run: dt.datetime, f: int, box: tuple) -> Path:
    west, south, east, north = box
    return folder_of(run) / f"{name_of(run, f)}.w{west:.2f}_s{south:.2f}_e{east:.2f}_n{north:.2f}.nc"


def url_of(run: dt.datetime, f: int, box: tuple) -> str:
    west, south, east, north = box
    query = "&".join(f"var={n}" for n in [T2, RH2, U10, V10] + ([RATE] if f % 6 == 0 else []))
    return (NCSS.format(y=run.year, ymd=f"{run:%Y%m%d}", hh=run.hour, f=f)
            + f"?{query}&north={north}&south={south}&west={west}&east={east}&accept=netcdf3")


def cache_index() -> dict:
    """File name without the box -> [(box, path)] of the cached responses, smallest box first."""
    index = {}
    for path in CACHE.glob("*/*.nc"):
        m = BOX_IN_NAME.search(path.name)
        if m:
            index.setdefault(path.name[:m.start()], []).append((tuple(float(g) for g in m.groups()), path))
    for found in index.values():
        found.sort(key=lambda bp: nodes_in(bp[0]))
    return index


def cached(index: dict, run: dt.datetime, f: int, box: tuple):
    """The smallest cached response of this file whose box holds `box`, or None."""
    return next((path for b, path in index.get(name_of(run, f), []) if holds(b, box)), None)


def hold(seconds: float, why: str):
    """Make every connection wait `seconds` before its next request (never shortens a wait already set)."""
    global _wait_until
    with _lock:
        until = time.time() + min(600.0, seconds)
        if until > _wait_until + 1.0:
            log(f"  {why}: all connections wait {min(600.0, seconds):.0f} s")
        _wait_until = max(_wait_until, until)


def fetch(path: Path, url: str, marker: Path) -> str:
    """GET one box into the cache (atomically). Returns "ok", or "missing" after a 404 (a marker is written)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for attempt in range(TRIES):
        delay = _wait_until - time.time()
        if delay > 0:
            time.sleep(delay)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                raw = r.read()
            note_request(200, len(raw), time.time() - t0, url)
            time.sleep(PAUSE_S)
            if raw[:3] != b"CDF":      # NetCDF-3 starts "CDF"; anything else is an error page
                raise RuntimeError(f"not NetCDF-3 ({len(raw)} bytes, starts {raw[:60]!r})")
            tmp = path.with_name(path.name + ".part")
            tmp.write_bytes(raw)
            tmp.replace(path)
            return "ok"
        except urllib.error.HTTPError as e:
            body = e.read()[:200]
            note_request(e.code, 0, time.time() - t0, url)
            last = f"HTTP {e.code} {body!r}"
            if e.code == 404:          # the archive does not hold this file: remember it, do not ask again
                stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                marker.write_text(f"{stamp}\tHTTP 404\t{url}\n")
                return "missing"
            if e.code in (429, 503):
                retry_after = e.headers.get("Retry-After", "")
                hold(float(retry_after) if retry_after.isdigit() else 60.0 * 2 ** attempt, f"HTTP {e.code}")
            elif e.code == 400:
                break                  # the request itself is wrong: asking again will not help
            else:
                time.sleep(10.0 * (attempt + 1))
        except RuntimeError as e:      # a body that is not NetCDF
            last = repr(e)
            time.sleep(10.0 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            note_request(type(e).__name__, 0, time.time() - t0, url)
            last = repr(e)             # no answer: the server is busy or down, so every connection backs off
            hold(60.0 * 2 ** attempt, type(e).__name__)
    raise RuntimeError(f"gave up: {last}\n  {url}")


# ---------------------------------------------------------------------------------------------------------------
# Reading one response

def read(path: Path, run: dt.datetime, f: int) -> dict:
    """The 2 m and 10 m fields of one cached response, laid into the working grid: (NY, NX) float arrays, north
    to south, west to east, NaN outside the response's box.

    Keys: t (K), rh (%), u, v (m/s), and pr (mm in the 6 hours ending at the valid time) when f % 6 == 0."""
    west, south, east, north = (float(g) for g in BOX_IN_NAME.search(path.name).groups())
    i0, j0 = round((NORTH - north) / STEP), round((west - WEST) / STEP)
    ny, nx = round((north - south) / STEP) + 1, round((east - west) / STEP) + 1
    out = {}
    with netcdf_file(str(path), mmap=False) as nc:
        v = nc.variables
        lat, lon = v["latitude"].data.astype(float), v["longitude"].data.astype(float) - 360.0
        assert np.allclose(lat, north - STEP * np.arange(ny)), f"{path.name}: latitudes {lat[0]}..{lat[-1]}"
        assert np.allclose(lon, west + STEP * np.arange(nx)), f"{path.name}: longitudes {lon[0]}..{lon[-1]}"
        ref = v["reftime"].units.decode().replace("Hour since ", "")
        assert ref == f"{run:%Y-%m-%dT%H:%M:%SZ}", f"{path.name}: run time in the file is {ref}"

        def lay(values) -> np.ndarray:
            full = np.full((NY, NX), np.nan)
            full[i0:i0 + ny, j0:j0 + nx] = values
            assert values.shape == (ny, nx) and np.isfinite(values).all(), f"{path.name}: a NaN or shape {values.shape}"
            return full

        for key, name, metres in (("t", T2, 2.0), ("rh", RH2, 2.0), ("u", U10, 10.0), ("v", V10, 10.0)):
            var = v[name]
            tdim, zdim = var.dimensions[0], var.dimensions[1]
            assert var.shape[0] == 1 and float(v[tdim].data[0]) == f, f"{path.name}: {name} valid at {v[tdim].data}"
            k = np.flatnonzero(np.isclose(v[zdim].data, metres))
            assert len(k) == 1, f"{path.name}: {name} has no {metres} m level, only {v[zdim].data}"
            out[key] = lay(np.array(var.data[0, k[0]], dtype=np.float64))
        if f % 6 == 0:
            var = v[RATE]
            bounds = v[v[var.dimensions[0]].bounds.decode()].data[0]
            assert var.shape[0] == 1 and list(bounds) == [f - 6, f], f"{path.name}: rate over hours {bounds}"
            out["pr"] = lay(np.array(var.data[0], dtype=np.float64) * 21600.0)
    return out


def daily(parts: list, every: int = 3) -> dict:
    """Daily fields per node from the eight 3-hourly readings of one day and lead (None for a missing file).

    `every=6` uses only the four valid times 12, 18, 00, 06 UTC: check (d), not what is written to the fire files."""
    out = dict.fromkeys(TERMS)
    inst = [p for p, hour in zip(parts, VALID) if hour % every == 0]
    if all(p is not None for p in inst):
        t, rh = np.stack([p["t"] for p in inst]), np.stack([p["rh"] for p in inst])
        tc = t - 273.15
        out["tmmx"] = t.max(axis=0)
        out["rmin"] = rh.min(axis=0)
        out["vpd"] = (0.6108 * np.exp(17.27 * tc / (tc + 237.3)) * (1.0 - rh / 100.0)).mean(axis=0)
        out["vs"] = np.stack([np.hypot(p["u"], p["v"]) for p in inst]).mean(axis=0)
    six = [p for p, hour in zip(parts, VALID) if hour % 6 == 0]
    if all(p is not None for p in six):
        out["pr"] = np.sum([p["pr"] for p in six], axis=0)
    return out


def box_weights(box: list) -> tuple:
    """(flat node indices, weights): their product summed with a working-grid field is the mean of the field's
    bilinear interpolation to 8 x 8 points of the box."""
    west, south, east, north = box
    assert WEST <= west < east <= EAST and SOUTH <= south < north <= NORTH, f"box {box} outside the working grid"
    w = np.zeros((NY, NX))
    xs = (west + (np.arange(SAMPLES) + 0.5) / SAMPLES * (east - west) - WEST) / STEP
    ys = (NORTH - (south + (np.arange(SAMPLES) + 0.5) / SAMPLES * (north - south))) / STEP
    for y in ys:
        i = min(int(y), NY - 2)
        for x in xs:
            j = min(int(x), NX - 2)
            a, b = y - i, x - j
            w[i, j] += (1 - a) * (1 - b)
            w[i, j + 1] += (1 - a) * b
            w[i + 1, j] += a * (1 - b)
            w[i + 1, j + 1] += a * b
    nodes = np.flatnonzero(w)
    return nodes, w.ravel()[nodes] / SAMPLES ** 2


# ---------------------------------------------------------------------------------------------------------------
# Checks

def pair(a: list, b: list):
    """(correlation or None, mean of a - b, n) over the days both have."""
    both = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if not both:
        return None, None, 0
    x, y = np.array(both).T
    r = float(np.corrcoef(x, y)[0, 1]) if len(x) >= 5 and x.std() > 0 and y.std() > 0 else None
    return r, float((x - y).mean()), len(x)


def fire_checks(fc: dict, gm: dict) -> dict:
    """(comparison, term) -> (r, mean difference, n) for one fire."""
    out = {}
    for term in TERMS:
        out["lead0-gridMET", term] = pair(fc["lead0"][term], gm[term])
        out["lead1-lead0", term] = pair(fc["lead1"][term], fc["lead0"][term])
        out["lead2-lead0", term] = pair(fc["lead2"][term], fc["lead0"][term])
    return out


COMPARISONS = [("lead0-gridMET", "`lead0` against gridMET (difference = lead0 - gridMET)"),
               ("lead1-lead0", "`lead1` against `lead0` (difference = lead1 - lead0)"),
               ("lead2-lead0", "`lead2` against `lead0` (difference = lead2 - lead0)")]


def year_tables(checks: dict, built: dict) -> list:
    lines = ["Per term: the median over fires of the within-fire correlation over days [the lowest fire], and the mean "
             "difference over all fire-days. A fire with fewer than 5 common days or a constant series (e.g. no rain "
             "at all) has no correlation and is left out of the median. Units: vpd kPa, vs m/s, rmin %, tmmx K, "
             "pr mm.", ""]
    years = sorted({k[:4] for k in built})
    for comp, title in COMPARISONS:
        lines += [f"### {title}", "",
                  "| year | fires | fire-days | " + " | ".join(f"{t} r | {t} diff" for t in TERMS) + " |",
                  "|---|---:|---:|" + "---:|" * (2 * len(TERMS))]
        for year in years + ["all"]:
            keys = [k for k in built if year == "all" or k[:4] == year]
            cells = []
            for term in TERMS:
                got = [checks[k][comp, term] for k in keys]
                rs = [g[0] for g in got if g[0] is not None]
                n = sum(g[2] for g in got)
                diff = sum(g[1] * g[2] for g in got if g[2]) / n if n else None
                cells.append(f"{np.median(rs):.2f} [{min(rs):.2f}]" if rs else "n/a")
                cells.append(f"{diff:+.2f}" if diff is not None else "n/a")
            days = sum(len(built[k]["day"]) for k in keys)
            lines.append(f"| {year} | {len(keys)} | {days} | " + " | ".join(cells) + " |")
        lines.append("")
    return lines


def fire_table(checks: dict, built: dict) -> list:
    lines = ["Per fire: correlation over days (r) and mean difference (d). `0-g` is `lead0` against gridMET, `1-0` is "
             "`lead1` against `lead0`.", "",
             "| fire | days | " + " | ".join(f"{t} 0-g r | {t} 0-g d | {t} 1-0 r | {t} 1-0 d" for t in TERMS) + " |",
             "|---|---:|" + "---:|" * (4 * len(TERMS))]
    for key in built:
        cells = []
        for term in TERMS:
            for comp in ("lead0-gridMET", "lead1-lead0"):
                r, d, _ = checks[key][comp, term]
                cells += ["n/a" if r is None else f"{r:.2f}", "n/a" if d is None else f"{d:+.2f}"]
        lines.append(f"| {key} | {len(built[key]['day'])} | " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def six_hourly_table(built: dict, coarse: dict, gridmet: dict) -> list:
    """Check (d): the daily terms from 4 valid times a day (12, 18, 00, 06 UTC) against those from all 8."""
    lines = ["Would half the files do? Each term formed from the four valid times 12, 18, 00, 06 UTC (`6h`) against "
             "the same term from all eight (`3h`), on the fires of this run. Median over fires of the within-fire "
             "correlation [the lowest fire]; `pr` is 6-hourly in both and is left out.", "",
             "| term | lead0: r of 6h with 3h | lead0: mean 6h - 3h | r of lead0 with gridMET, 3h | same, 6h | "
             "r of lead1 with lead0, 3h | same, 6h |", "|---|---:|---:|---:|---:|---:|---:|"]

    def med(pairs: list) -> str:
        rs = [r for r, _, _ in pairs if r is not None]
        return f"{np.median(rs):.2f} [{min(rs):.2f}]" if rs else "n/a"

    for term in TERMS[:-1]:
        own = [pair(coarse[k]["lead0"][term], built[k]["lead0"][term]) for k in built]
        n = sum(p[2] for p in own)
        diff = f"{sum(p[1] * p[2] for p in own if p[2]) / n:+.2f}" if n else "n/a"
        lines.append(f"| {term} | {med(own)} | {diff} | "
                     f"{med([pair(built[k]['lead0'][term], gridmet[k][term]) for k in built])} | "
                     f"{med([pair(coarse[k]['lead0'][term], gridmet[k][term]) for k in built])} | "
                     f"{med([pair(built[k]['lead1'][term], built[k]['lead0'][term]) for k in built])} | "
                     f"{med([pair(coarse[k]['lead1'][term], coarse[k]['lead0'][term]) for k in built])} |")
    lines.append("")
    return lines


# ---------------------------------------------------------------------------------------------------------------
# The report

SOURCE_TEXT = """\
## Source and why

Used: **NCEP GFS 0.25 degree forecasts from NCAR GDEX dataset d084001** (doi:10.5065/D65D8PWK), read through the
archive's THREDDS NetCDF Subset Service, one request per GFS file, cut to the box of the fires burning that day.
URL pattern, variables, leads and the forming of daily values are in the docstring of
`validation/scripts/fetch_feds_fires_forecast.py` and repeated in every `<key>.json`.

Why this one. The candidates were checked on 2026-11-19 by listing or fetching, not from memory:

- **NCEI historical GFS archive (0.5 degree, grid 004).** The old path
  `https://www.ncei.noaa.gov/data/global-forecast-system/access/...` answers 404. The archive now sits in an object
  store, `https://www.ncei.noaa.gov/oa/prod-model/` (S3 listing). Its listing of
  `global-forecast-system/access/historical/forecast/grid-004-0.5-degree/` holds the months 201908 to 202005 only,
  and `.../access/grid-004-0.5-degree/forecast/` holds 202211 to 202311 and 202512 on. The 1.0 degree listing holds
  201804, 201805, 201807, 201812 and 201905 to 202005. So 2016 to mid-2019 and June 2020 to 2021 are not online
  there. (Only the analysis archive is listed back to 2004.)
- **NOAA GFS on AWS (`noaa-gfs-bdp-pds`) and on Google Cloud (`global-forecast-system`).** Both listings start at
  `gfs.20210101`; neither has a `gfs.2016` to `gfs.2020` prefix.
- **HRRR on AWS (`noaa-hrrr-bdp-pds`).** The 00 UTC run of 2016-08-01 has surface files for hours 0 to 15 only; none
  is listed for the 00 UTC run of 2017-08-01; hours beyond 30 exist for 2018-08-01, 2019-08-01 and 2021-08-01. A
  07-to-07 UTC day at a day-ahead lead needs hours 9 to 30 and `lead2` needs 33 to 54, so HRRR cannot give the three
  leads over 2016 to 2021.
- **GEFS on AWS (`noaa-gefs-pds`).** Starts at `gefs.20170101` (no 2016). The control member is 1.0 degree and
  6-hourly in the 2017 and 2019 listings and 0.5 degree, 3-hourly in 2021: not one grid.
- **ECMWF HRES in WeatherBench 2 (`gs://weatherbench2/datasets/hres/2016-2022-0012-1440x721.zarr`).** Covers the
  years, but has no 2 m humidity or dew point (humidity only on pressure levels), so `rmin` and `vpd` cannot be
  formed, and every chunk is one whole global field.
- **NCAR GDEX d084001.** Lists directories from 2015 on (files of 2016 to 2021 were fetched), needs no login (`HEAD` of
  `https://data.gdex.ucar.edu/d084001/2016/20160801/gfs.0p25.2016080100.f009.grib2` answers 200, 228 MB, byte ranges
  accepted). There is no `.idx` next to the files (404), and five global 0.25 degree fields per file would be far
  over the 8 GB limit in any case, so byte ranges were not used. The subset service returns only the box asked
  for, so bytes are small. Its price is time: several seconds per request, whatever the size of the box (see the
  request times under (b)).

Observed in the pilot of 2026-11-19 (4 connections, 1269 requests between 14:38 and 15:41 UTC): the server
stopped answering three times. From 14:43 requests hung for about 3 minutes and one got HTTP 503; from 14:58 four
requests ran into the 300 s timeout; from 15:35 four more did, and from 15:40 the server refused connections (still
refused at 15:44; the pilot was stopped there). Whether these requests caused it is not known; single requests
between the runs also took 13 to 25 s. The plain file server (`data.gdex.ucar.edu`) answered at 15:03 and 15:41.
The script now uses 2 connections by default and backs off together on any such sign.

One model family, not one model version: the GFS changed over these years (new versions in May 2016, July 2017,
June 2019 with the FV3 core, and March 2021; dates from memory, not checked here). A change by 2019-08 is visible
in the files (wind on seven levels instead of three, two precipitation accumulations instead of one). `lead0` is
from the same version as `lead1` and `lead2` on any date, so comparisons between leads are not affected by a
version change; comparisons with gridMET may be.
"""


def logged() -> list:
    """Rows of requests.log: (status, bytes, seconds, run time of the file asked for)."""
    if not LOG.exists():
        return []
    out = []
    for line in LOG.read_text().splitlines():
        r = line.split("\t")
        if len(r) == 5:
            run = dt.datetime.strptime(r[4].split("gfs.0p25.")[1][:10], "%Y%m%d%H")
            out.append((r[1], int(r[2]), float(r[3]), run))
    return out


def expected_bytes(run: dt.datetime, f: int, box: tuple) -> float:
    """Size of a response: 4 bytes per node and field plus about 6.5 kB of header (within 1% of the cached files).

    Fields: temperature on 3 levels, humidity on 1, u and v on 3 levels each (7 from SEVEN_LEVELS_FROM), and the
    precipitation rate when f % 6 == 0."""
    fields = 4 + 2 * (7 if run >= SEVEN_LEVELS_FROM else 3) + (f % 6 == 0)
    return 4.0 * nodes_in(box) * fields + 6500.0


# ---------------------------------------------------------------------------------------------------------------

def selected() -> list:
    index = json.loads((FIRES / "index.json").read_text())
    return [r for r in index["fires"] if r.get("file") and (r.get("sampled") or r.get("campaign_fire"))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, help="only the first N fires of the set")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires (keys as in index.json)")
    ap.add_argument("--offline", action="store_true", help="make no request; a file not in the cache counts as missing")
    ap.add_argument("--workers", type=int, default=WORKERS, choices=range(1, MAX_WORKERS + 1),
                    help=f"connections at once (default {WORKERS})")
    args = ap.parse_args()
    rows = selected()
    total = len(rows)
    gridmet_all = {r["key"]: json.loads((WEATHER / f"{r['key']}.json").read_text()) for r in rows}
    # The request box of a day: the node box of all fires of the set burning that day, whatever --only says.
    boxes_of_day = {}
    for w in gridmet_all.values():
        for d in w["day"]:
            boxes_of_day.setdefault(d, []).append(w["box_lonlat"])
    day_box = {d: node_box(boxes) for d, boxes in boxes_of_day.items()}
    if args.only:
        rows = [r for r in rows if r["key"] in args.only]
    if args.limit:
        rows = rows[:args.limit]
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    gridmet = {r["key"]: gridmet_all[r["key"]] for r in rows}
    days = sorted({d for w in gridmet.values() for d in w["day"]})
    plan = {d: files_of(dt.date.fromisoformat(d)) for d in days}
    needed = [(rf, d) for d in days for lead in LEADS for rf in plan[d][lead]]
    assert len({rf for rf, _ in needed}) == len(needed) == 24 * len(days)
    index = cache_index()
    todo = [(rf, d) for rf, d in needed if cached(index, *rf, day_box[d]) is None and not marker_of(*rf).exists()]
    log(f"{len(rows)} of {total} fires, {len(days)} unique days, {len(needed)} files needed, {len(todo)} to download")
    failed, done, streak, started = {}, [0], [0], time.time()
    if args.offline:
        failed = {rf: "not in the cache (--offline)" for rf, _ in todo}
        todo = []

    def one(job):
        rf, d = job
        if streak[0] >= GIVE_UP_AFTER:
            failed[rf] = "not tried: the run stopped asking after repeated failures"
            return
        try:
            fetch(path_of(*rf, day_box[d]), url_of(*rf, day_box[d]), marker_of(*rf))
            streak[0] = 0
        except Exception as e:  # noqa: BLE001  (one failed response must not stop the rest)
            with _lock:
                failed[rf] = str(e)
                streak[0] += 1
                if streak[0] == GIVE_UP_AFTER:
                    log(f"  {GIVE_UP_AFTER} files in a row failed: no more requests in this run")
        with _lock:
            done[0] += 1
            if done[0] % 100 == 0 or done[0] == len(todo):
                el = time.time() - started
                log(f"  {done[0]}/{len(todo)} files, {_requests['bytes'] / 1e6:.1f} MB, {el / 60:.1f} min, "
                    f"{el / done[0]:.2f} s per file, about {el / done[0] * (len(todo) - done[0]) / 60:.0f} min left")

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(one, todo))
    elapsed, downloaded = time.time() - started, len(todo) - len(failed) if todo else 0
    index = cache_index()

    # Daily fields per day and lead, then the box mean of every fire burning that day.
    weights = {k: box_weights(w["box_lonlat"]) for k, w in gridmet.items()}
    at = {}
    for k, w in gridmet.items():
        for i, d in enumerate(w["day"]):
            at.setdefault(d, []).append((k, i))
    values = {k: {lead: {t: [None] * len(w["day"]) for t in TERMS} for lead in LEADS} for k, w in gridmet.items()}
    coarse = {k: {lead: {t: [None] * len(w["day"]) for t in TERMS} for lead in LEADS} for k, w in gridmet.items()}
    missing = {k: {lead: {} for lead in LEADS} for k in gridmet}
    newest, absent, used = 0.0, {}, {}
    for n, d in enumerate(days):
        for lead in LEADS:
            parts, gone = [], []
            for rf in plan[d][lead]:
                path = cached(index, *rf, day_box[d])
                if path is not None:
                    parts.append(read(path, *rf))
                    newest = max(newest, path.stat().st_mtime)
                    used[rf] = path
                else:
                    parts.append(None)
                    gone.append(name_of(*rf))
                    absent[rf] = "404" if marker_of(*rf).exists() else "failed"
            for target, fields in ((values, daily(parts)), (coarse, daily(parts, every=6))):
                for k, i in at[d]:
                    nodes, w = weights[k]
                    for term in TERMS:
                        if fields[term] is not None:
                            value = float(fields[term].ravel()[nodes] @ w)
                            assert math.isfinite(value), f"{k} {d} {lead} {term}: the cached box does not hold the fire"
                            target[k][lead][term][i] = round(value, 3)
            for k, i in at[d]:
                if gone:
                    missing[k][lead][d] = gone
        if (n + 1) % 200 == 0:
            log(f"  read {n + 1}/{len(days)} days")

    built, checks = {}, {}
    for r in rows:
        k, w = r["key"], gridmet[r["key"]]
        out = {"format_version": 1, "key": k, "box_lonlat": w["box_lonlat"], "day": w["day"]}
        out.update({lead: values[k][lead] for lead in LEADS})
        out["units"] = UNITS
        out["daily_definition"] = DEFINITION
        out["leads"] = LEAD_TEXT
        out["day_definition"] = ("day D uses the eight valid times 09, 12, 15, 18, 21 UTC on D and 00, 03, 06 UTC on "
                                 "D+1 (gridMET's day D is about 07 UTC on D to 07 UTC on D+1); pr covers 06 UTC on D "
                                 "to 06 UTC on D+1")
        out["n_nodes"] = len(weights[k][0])
        out["missing"] = missing[k]
        out["notes"] = ("A value is null when a file it needs is missing (see `missing`: lead -> day -> files). The "
                        "box mean is the mean of the field interpolated bilinearly to 8 x 8 points of box_lonlat; no "
                        "land mask. tmmx is in kelvin and comes from instantaneous 3-hourly values.")
        out["model"] = "NCEP GFS, operational runs, pgrb2 0.25 degree files; 3-hourly forecast hours"
        out["grid"] = {"step_deg": STEP, "nodes": "multiples of 0.25 degrees in latitude and longitude"}
        out["source"] = ("NCAR GDEX d084001 (doi:10.5065/D65D8PWK), THREDDS NetCDF Subset Service "
                         "https://tds.gdex.ucar.edu/thredds/ncss/grid/files/d084001/<YYYY>/<YYYYMMDD>/"
                         "gfs.0p25.<YYYYMMDDHH>.f<FFF>.grib2, one request per file for the box of the day's fires; "
                         "written by scripts/fetch_feds_fires_forecast.py")
        out["retrieved"] = dt.datetime.fromtimestamp(newest, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (OUT / f"{k}.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
        built[k] = out
        checks[k] = fire_checks(out, w)

    # The report (also printed).
    fire_days = sum(len(w["day"]) for w in built.values())
    lines = [f"# Archived GFS forecasts for the FEDS fire set (DS-044): {len(built)} of {total} fires, "
             f"{fire_days} fire-days, {len(days)} unique days", "",
             "Written by `validation/scripts/fetch_feds_fires_forecast.py`; rewritten on every run from the fires of "
             "that run.", ""]
    if len(built) < total:
        lines += [f"**This run covers {len(built)} of the {total} fires** ({', '.join(built)}). The whole set was not "
                  "fetched on 2026-11-19: the projection at the end is far over the 3 hours allowed for it, and the "
                  "server stopped answering three times during the pilot (see below).", ""]
    lines += SOURCE_TEXT.splitlines() + ["", "## (a) Check tables per year", ""]
    lines += year_tables(checks, built)
    lines += ["## (b) Coverage per year, gaps, bytes and request times", "",
              "Files are counted per unique day (24 per day: 8 per lead). A fire-day is null at a lead when one of its "
              "8 files is missing (`pr` needs only 4 of them).", "",
              "| year | fires | unique days | files needed | in cache | 404 at the archive | failed | "
              + " | ".join(f"{lead} null fire-days (tmmx / pr)" for lead in LEADS) + " |",
              "|---|---:|---:|---:|---:|---:|---:|" + "---:|" * len(LEADS)]
    for year in sorted({k[:4] for k in built}) + ["all"]:
        keys = [k for k in built if year == "all" or k[:4] == year]
        ydays = sorted({d for k in keys for d in built[k]["day"]})
        yfiles = [rf for d in ydays for lead in LEADS for rf in plan[d][lead]]
        n404 = sum(absent.get(rf) == "404" for rf in yfiles)
        nfail = sum(absent.get(rf) == "failed" for rf in yfiles)
        nulls = [f"{sum(v is None for k in keys for v in built[k][lead]['tmmx'])} / "
                 f"{sum(v is None for k in keys for v in built[k][lead]['pr'])}" for lead in LEADS]
        lines.append(f"| {year} | {len(keys)} | {len(ydays)} | {len(yfiles)} | {len(yfiles) - n404 - nfail} | {n404} | "
                     f"{nfail} | " + " | ".join(nulls) + " |")
    lines.append("")
    if absent:
        lines += ["Files not there (`404`: the archive answered 404 and a `.missing` marker is cached; `failed`: the "
                  "request failed this run and will be tried again on the next):", ""]
        lines += [f"- {name_of(*rf)}: {why}" for rf, why in sorted(absent.items())]
    else:
        lines.append("No file is missing.")
    size = sum(path.stat().st_size for path in used.values())
    all_cached = list(CACHE.glob("*/*.nc"))
    rows_logged = logged()
    ok = [r for r in rows_logged if r[0] == "200"]
    all_size = sum(path.stat().st_size for path in all_cached)
    lines += ["", f"- cache used by this run: {len(used)} files, {size / 1e6:.1f} MB; whole cache: {len(all_cached)} "
              f"files, {all_size / 1e6:.1f} MB in {CACHE.relative_to(ROOT.parent)}",
              f"- requests this run: {_requests['n']} ({_requests['bytes'] / 1e6:.1f} MB); in requests.log over all "
              f"runs: {len(rows_logged)} requests, {len(ok)} with status 200, "
              f"{sum(r[1] for r in rows_logged) / 1e6:.1f} MB downloaded"]
    if ok:
        secs = np.array([r[2] for r in ok])
        lines.append(f"- seconds per successful request (requests.log, all runs): median {np.median(secs):.1f}, mean "
                     f"{secs.mean():.1f}, 90th percentile {np.percentile(secs, 90):.1f}, longest {secs.max():.0f}")
        other = [r[0] for r in rows_logged if r[0] != "200"]
        if other:
            lines.append("- requests that did not return 200: " + ", ".join(
                f"{other.count(kind)} x {kind}" for kind in sorted(set(other))))
    if downloaded:
        lines.append(f"- this run downloaded {downloaded} files in {elapsed / 60:.1f} min with {args.workers} "
                     f"connections: {elapsed / downloaded:.2f} s of wall time per file")
    lines += [f"- forecast JSON: {sum(f.stat().st_size for f in OUT.glob('*.json')) / 1e6:.2f} MB in "
              f"{OUT.relative_to(ROOT.parent)}", "", "## (c) Check table per fire", ""]
    lines += fire_table(checks, built)
    lines += ["## (d) Four valid times a day instead of eight", ""] + six_hourly_table(built, coarse, gridmet)
    if len(built) < total:
        # What is left of the whole set: files not in the cache, their expected bytes, and time from the log.
        left = [(rf, d) for d in sorted(day_box) for rfs in files_of(dt.date.fromisoformat(d)).values() for rf in rfs
                if cached(index, *rf, day_box[d]) is None and not marker_of(*rf).exists()]
        n_all = 24 * len(day_box)
        lines += ["## Projection for the whole set", "",
                  f"The {total} fires have {len(day_box)} unique days, so {n_all} GFS files; {n_all - len(left)} are "
                  f"in the cache or known to be missing, {len(left)} are left. Bytes are 4 per node and field plus a "
                  "header, for the box of each day (see `expected_bytes` in the script). Seconds per request are the "
                  "mean of the successful requests in requests.log for the same years (most of them made with 4 "
                  f"connections open); hours assume {args.workers} connections, the same seconds per request and no "
                  "stall.", "",
                  "| runs of | files left | GB left | mean s per request | hours |", "|---|---:|---:|---:|---:|"]
        gb_all, h_all = 0.0, 0.0
        for label, lo, hi in (("2016 to 2018", 2015, 2018), ("2019 to 2021", 2019, 2022)):
            mine = [(rf, d) for rf, d in left if lo <= rf[0].year <= hi]
            secs = [r[2] for r in ok if lo <= r[3].year <= hi]
            gb = sum(expected_bytes(*rf, day_box[d]) for rf, d in mine) / 1e9
            hours = len(mine) * float(np.mean(secs)) / args.workers / 3600 if secs else float("nan")
            gb_all, h_all = gb_all + gb, h_all + hours
            mean = f"{np.mean(secs):.1f}" if secs else "no sample"
            lines.append(f"| {label} | {len(mine)} | {gb:.2f} | {mean} | {hours:.1f} |")
        lines += [f"| all | {len(left)} | {gb_all:.2f} | | {h_all:.1f} |", ""]
        if downloaded:
            lines += [f"From this run's wall clock ({elapsed / downloaded:.2f} s per file, stalls included): "
                      f"{len(left) * elapsed / downloaded / 3600:.1f} hours for the {len(left)} files left.", ""]
        lines += ["With four valid times a day instead of eight (check (d)) the files left, the bytes and the hours "
                  "are halved.", ""]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if failed:
        log(f"{len(failed)} files failed, e.g. {next(iter(failed.values()))}")
    return 1 if failed and not args.offline else 0


if __name__ == "__main__":
    sys.exit(main())
