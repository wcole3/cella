#!/usr/bin/env python
"""Archived GFS forecasts of daily fire weather for every fire of the FEDS out-of-sample set (DS-044).

Why: E80 found that a weather-aware fit gains from the day's own weather, read from gridMET, which is an analysis
made after the fact ("perfect forecast"). To measure how much of that gain survives a real forecast, each fire needs
the weather of each of its days as it was forecast the evening before. This script writes one small JSON per fire
with five daily terms (`vpd`, `vs`, `rmin`, `tmmx`, `pr`) at three leads from one model, the NCEP GFS. It prepares
data only; no existing file changes.

Source: NCAR GDEX (formerly RDA) dataset d084001, "NCEP GFS 0.25 Degree Global Forecast Grids Historical Archive"
(doi:10.5065/D65D8PWK), the operational GFS `pgrb2.0p25` files from 2015-01-15 on, four runs a day, 3-hourly
forecast hours. No login. The files are 230-530 MB of global GRIB2 each and have no byte index, so they are not
downloaded; the archive's THREDDS server cuts a box out of one file per request (NetCDF Subset Service):

    https://tds.gdex.ucar.edu/thredds/ncss/grid/files/d084001/<YYYY>/<YYYYMMDD>/gfs.0p25.<YYYYMMDDHH>.f<FFF>.grib2
        ?var=<name>&var=<name>...&north=49.25&south=31.0&west=-124.0&east=-104.5&accept=netcdf3

`<YYYYMMDDHH>` is the run (00, 06, 12 or 18 UTC), `<FFF>` the forecast hour. The box is fixed: 74 x 79 nodes of the
0.25 degree grid, which holds the box of every one of the 106 fires (checked at start). One response serves every
fire burning on that date, so the requests are per unique date, not per fire. The names asked for (read from the
files' `dataset.xml` on 2026-11-19, the same in files of 2016, 2017, 2019 and 2021):

    Temperature_height_above_ground             K           levels 2, 80, 100 m   the 2 m level is used
    Relative_humidity_height_above_ground       %           level 2 m
    u-component_of_wind_height_above_ground     m/s         levels 10, 80, 100 m  the 10 m level is used
    v-component_of_wind_height_above_ground     m/s         levels 10, 80, 100 m  the 10 m level is used
    Precipitation_rate_surface_6_Hour_Average   kg m-2 s-1  only from forecast hours divisible by 6: the mean
                                                            rate over the 6 hours ending at the valid time

The service cannot pick the 2 m and 10 m levels in one request (its `vertCoord` wants every variable on the same
levels), so all three levels come back and the others are dropped here. Precipitation is taken from the mean rate
times 21600 s, not from `Total_precipitation_surface_6_Hour_Accumulation`: from the GFS of June 2019 on, the files
hold two accumulations (from hour 0 and over the last 6 hours), the server calls the pair
`..._Mixed_intervals_Accumulation`, and a request for it fails ("Index out of range=-1"). On the 00 UTC run of
2016-08-01, hour 12, rate x 21600 and the 6-hour accumulation agree within 0.05 mm at every node of the box.

Days and leads. gridMET's day D runs from about 07:00 UTC on D to 07:00 UTC on D+1. The GFS valid times used for
day D are the eight 3-hourly times 09, 12, 15, 18, 21 UTC on D and 00, 03, 06 UTC on D+1; precipitation is the four
6-hour totals ending 12, 18 UTC on D and 00, 06 UTC on D+1, that is 06 UTC on D to 06 UTC on D+1 (one hour earlier
than gridMET's day). Per day, 8 files per lead:

    lead0   the shortest forecast hours of the most recent runs: 06 UTC run of D, hours 3 and 6 (valid 09, 12);
            12 UTC run, hours 3 and 6 (15, 18); 18 UTC run, hours 3 and 6 (21, 00); 00 UTC run of D+1, hours 3 and
            6 (03, 06). Hour 0 (the analysis) is not used because it carries no precipitation.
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
- `cache/forecast/<YYYYMMDD>/gfs.0p25.<YYYYMMDDHH>.f<FFF>.nc`: every response as the service sent it (NetCDF-3);
  the same name with `.missing` where the server answered 404 (the archive does not hold that file); and
  `cache/forecast/requests.log`, one line per HTTP request (UTC time, status, bytes, seconds, URL). A re-run reads
  the cache and makes no request; `--offline` forbids requests outright.

Checks, printed on stdout and written to the report: (a) per year, the within-fire correlation and the mean
difference of `lead0` against gridMET for each term (different products: this says how different), and of `lead1`
and `lead2` against `lead0`; (b) the same per fire; (c) coverage, gaps, bytes and request times; and, when the run
covers only some fires, the projected cost of the whole set. Every response is also checked as it is read: run
time and forecast hour inside the file equal the ones asked for, the grid is the expected 74 x 79 nodes, the 2 m
and 10 m levels are present, the precipitation interval is the 6 hours ending at the valid time, no value is NaN.

Manners: at most 4 connections at once, a short pause after every request, retries with growing waits, a wait
that holds all connections on HTTP 429 or 503, a generic User-Agent and nothing else in the headers.

Usage:
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py            # all 106 fires
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py --only 2016_53789
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast.py --offline  # cache only

Needs numpy and scipy (validation/.venv); scipy.io reads the NetCDF-3 responses.
"""
import argparse
import datetime as dt
import json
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
NORTH, SOUTH, WEST, EAST, STEP = 49.25, 31.0, -124.0, -104.5, 0.25
NY, NX = 74, 79
T2, RH2, U10, V10 = ("Temperature_height_above_ground", "Relative_humidity_height_above_ground",
                     "u-component_of_wind_height_above_ground", "v-component_of_wind_height_above_ground")
RATE = "Precipitation_rate_surface_6_Hour_Average"
TERMS = ["vpd", "vs", "rmin", "tmmx", "pr"]
LEADS = ["lead0", "lead1", "lead2"]
VALID = list(range(9, 31, 3))   # hours after 00 UTC of day D: 09, 12, ..., 21 on D and 00, 03, 06 on D+1
SAMPLES = 8                     # the box mean uses SAMPLES x SAMPLES interpolated points
WORKERS = 4                     # connections at once
PAUSE_S = 0.1                   # after every request, per connection
TRIES = 5
TIMEOUT_S = 300                 # the server indexes a file on its first use; that alone has taken up to 54 s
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
_requests = {"n": 0, "bytes": 0, "seconds": 0.0, "ok": 0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def note_request(status, size: int, seconds: float, url: str):
    with _lock:
        _requests["n"] += 1
        _requests["bytes"] += size
        _requests["seconds"] += seconds
        _requests["ok"] += status == 200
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


def path_of(run: dt.datetime, f: int) -> Path:
    return CACHE / f"{run:%Y%m%d}" / (name_of(run, f) + ".nc")


def url_of(run: dt.datetime, f: int) -> str:
    names = [T2, RH2, U10, V10] + ([RATE] if f % 6 == 0 else [])
    query = "&".join(f"var={n}" for n in names)
    return (NCSS.format(y=run.year, ymd=f"{run:%Y%m%d}", hh=run.hour, f=f)
            + f"?{query}&north={NORTH}&south={SOUTH}&west={WEST}&east={EAST}&accept=netcdf3")


def fetch(run: dt.datetime, f: int) -> str:
    """GET one box into the cache (atomically). Returns "ok", or "missing" after a 404 (a marker is written)."""
    global _wait_until
    url, path = url_of(run, f), path_of(run, f)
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
            tmp = path.with_suffix(".part")
            tmp.write_bytes(raw)
            tmp.replace(path)
            return "ok"
        except urllib.error.HTTPError as e:
            body = e.read()[:200]
            note_request(e.code, 0, time.time() - t0, url)
            last = f"HTTP {e.code} {body!r}"
            if e.code == 404:          # the archive does not hold this file: remember it, do not ask again
                stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                path.with_suffix(".missing").write_text(f"{stamp}\tHTTP 404\t{url}\n")
                return "missing"
            if e.code in (429, 503):
                retry_after = e.headers.get("Retry-After", "")
                wait = float(retry_after) if retry_after.isdigit() else min(300.0, 30.0 * 2 ** attempt)
                log(f"  HTTP {e.code}, waiting {wait:.0f} s")
                with _lock:
                    _wait_until = max(_wait_until, time.time() + wait)
            elif e.code == 400:
                break                  # the request itself is wrong: asking again will not help
            else:
                time.sleep(10.0 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError, RuntimeError, OSError) as e:
            if not isinstance(e, RuntimeError):
                note_request(type(e).__name__, 0, time.time() - t0, url)
            last = repr(e)
            time.sleep(10.0 * (attempt + 1))
    raise RuntimeError(f"gave up: {last}\n  {url}")


# ---------------------------------------------------------------------------------------------------------------
# Reading one response

def read(run: dt.datetime, f: int) -> dict:
    """The 2 m and 10 m fields of one cached response as (NY, NX) float arrays, north to south, west to east.

    Keys: t (K), rh (%), u, v (m/s), and pr (mm in the 6 hours ending at the valid time) when f % 6 == 0."""
    path = path_of(run, f)
    with netcdf_file(str(path), mmap=False) as nc:
        v = nc.variables
        lat, lon = v["latitude"].data.astype(float), v["longitude"].data.astype(float)
        assert lat.shape == (NY,) and lon.shape == (NX,), f"{path.name}: grid {lat.shape} x {lon.shape}"
        assert abs(lat[0] - NORTH) < 1e-6 and abs(lat[-1] - SOUTH) < 1e-6, f"{path.name}: lat {lat[0]}..{lat[-1]}"
        assert abs(lon[0] - 360 - WEST) < 1e-6 and abs(lon[-1] - 360 - EAST) < 1e-6, f"{path.name}: lon {lon[0]}"
        ref = v["reftime"].units.decode().replace("Hour since ", "")
        assert ref == f"{run:%Y-%m-%dT%H:%M:%SZ}", f"{path.name}: run time in the file is {ref}"

        def level(name: str, metres: float):
            var = v[name]
            tdim, zdim = var.dimensions[0], var.dimensions[1]
            assert float(v[tdim].data[0]) == f and var.shape[0] == 1, f"{path.name}: {name} valid at {v[tdim].data}"
            k = np.flatnonzero(np.isclose(v[zdim].data, metres))
            assert len(k) == 1, f"{path.name}: {name} has no {metres} m level, only {v[zdim].data}"
            return np.array(var.data[0, k[0]], dtype=np.float64)

        out = {"t": level(T2, 2.0), "rh": level(RH2, 2.0), "u": level(U10, 10.0), "v": level(V10, 10.0)}
        if f % 6 == 0:
            var = v[RATE]
            bounds = v[v[var.dimensions[0]].bounds.decode()].data[0]
            assert var.shape[0] == 1 and list(bounds) == [f - 6, f], f"{path.name}: rate over hours {bounds}"
            out["pr"] = np.array(var.data[0], dtype=np.float64) * 21600.0
    for k, a in out.items():
        assert a.shape == (NY, NX) and np.isfinite(a).all(), f"{path.name}: {k} has shape {a.shape} or a NaN"
    return out


def daily(parts: list) -> dict:
    """Daily fields per node from the eight 3-hourly readings of one day and lead (None for a missing file)."""
    out = dict.fromkeys(TERMS)
    if all(p is not None for p in parts):
        t, rh = np.stack([p["t"] for p in parts]), np.stack([p["rh"] for p in parts])
        tc = t - 273.15
        out["tmmx"] = t.max(axis=0)
        out["rmin"] = rh.min(axis=0)
        out["vpd"] = (0.6108 * np.exp(17.27 * tc / (tc + 237.3)) * (1.0 - rh / 100.0)).mean(axis=0)
        out["vs"] = np.stack([np.hypot(p["u"], p["v"]) for p in parts]).mean(axis=0)
    six = [p for p, hour in zip(parts, VALID) if hour % 6 == 0]
    if all(p is not None for p in six):
        out["pr"] = np.sum([p["pr"] for p in six], axis=0)
    return out


def box_weights(box: list) -> np.ndarray:
    """(NY, NX) weights whose sum with a field is the mean of its bilinear interpolation to 8 x 8 points of the box."""
    west, south, east, north = box
    assert WEST <= west < east <= EAST and SOUTH <= south < north <= NORTH, f"box {box} outside the request box"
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
    return w / SAMPLES ** 2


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
    lines = []
    years = sorted({k[:4] for k in built})
    for comp, title in COMPARISONS:
        lines += [f"### {title}", "",
                  "Per term: the median over fires of the within-fire correlation over days [the lowest fire], and "
                  "the mean difference over all fire-days. A fire with fewer than 5 common days or a constant "
                  "series (e.g. no rain at all) has no correlation and is left out of the median.", "",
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


# ---------------------------------------------------------------------------------------------------------------
# The report

SOURCE_TEXT = """\
## Source and why

Used: **NCEP GFS 0.25 degree forecasts from NCAR GDEX dataset d084001** (doi:10.5065/D65D8PWK), read through the
archive's THREDDS NetCDF Subset Service, one request per GFS file for a fixed box over the western US
(lat 31.0..49.25, lon -124.0..-104.5, 74 x 79 nodes). URL pattern, variables and the forming of daily values are in
the docstring of `validation/scripts/fetch_feds_fires_forecast.py` and repeated in every `<key>.json`.

Why this one. The candidates were checked on 2026-11-19 by listing or fetching, not from memory:

- **NCEI historical GFS archive (0.5 degree, grid 004).** The old path
  `https://www.ncei.noaa.gov/data/global-forecast-system/access/...` answers 404. The archive now sits in an object
  store, `https://www.ncei.noaa.gov/oa/prod-model/` (S3 listing). Its listing of
  `global-forecast-system/access/historical/forecast/grid-004-0.5-degree/` holds the months 201908 to 202005 only,
  and `.../access/grid-004-0.5-degree/forecast/` holds 202211 to 202311 and 202512 on. The 1.0 degree listing holds
  201804, 201805, 201807, 201812 and 201905 to 202005. So 2016 to mid-2019 and June 2020 to 2021 are not online
  there. (Only the analysis archive, hours 0 to 6, is listed back to 2004.)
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
- **NCAR GDEX d084001.** Has a directory for every year 2015 on, needs no login (`HEAD` of
  `https://data.gdex.ucar.edu/d084001/2016/20160801/gfs.0p25.2016080100.f009.grib2` answers 200, 228 MB, byte ranges
  accepted). There is no `.idx` next to the files (404), and five global 0.25 degree fields per file would be far
  over the 8 GB limit in any case, so byte ranges were not used; the subset service returns the box at about
  0.25 MB per file.

One model family, not one model version: the GFS changed over these years (new versions in May 2016, July 2017,
June 2019 with the FV3 core, and March 2021; dates from memory, not checked here). The June 2019 change is visible
in the files (two precipitation accumulations instead of one). `lead0` is from the same version as `lead1` and
`lead2` on any date, so comparisons between leads are not affected by a version change; comparisons with gridMET
may be.
"""


def write_report(lines: list):
    (OUT / "report.md").write_text("\n".join(lines) + "\n")


def logged() -> list:
    """Rows of requests.log: (status, bytes, seconds)."""
    if not LOG.exists():
        return []
    rows = [line.split("\t") for line in LOG.read_text().splitlines()]
    return [(r[1], int(r[2]), float(r[3])) for r in rows if len(r) == 5]


# ---------------------------------------------------------------------------------------------------------------

def selected() -> list:
    index = json.loads((FIRES / "index.json").read_text())
    return [r for r in index["fires"] if r.get("file") and (r.get("sampled") or r.get("campaign_fire"))]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, help="only the first N fires of the set")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires (keys as in index.json)")
    ap.add_argument("--offline", action="store_true", help="make no request; a file not in the cache counts as missing")
    args = ap.parse_args()
    rows = selected()
    total = len(rows)
    gridmet_all = {r["key"]: json.loads((WEATHER / f"{r['key']}.json").read_text()) for r in rows}
    all_days = {d for w in gridmet_all.values() for d in w["day"]}
    for key, w in gridmet_all.items():
        box_weights(w["box_lonlat"])       # asserts that every fire's box lies inside the request box
    if args.only:
        rows = [r for r in rows if r["key"] in args.only]
    if args.limit:
        rows = rows[:args.limit]
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    gridmet = {r["key"]: gridmet_all[r["key"]] for r in rows}
    days = sorted({d for w in gridmet.values() for d in w["day"]})
    plan = {d: files_of(dt.date.fromisoformat(d)) for d in days}
    needed = [rf for d in days for lead in LEADS for rf in plan[d][lead]]
    assert len(set(needed)) == len(needed) == 24 * len(days)
    todo = [rf for rf in needed if not path_of(*rf).exists() and not path_of(*rf).with_suffix(".missing").exists()]
    log(f"{len(rows)} of {total} fires, {len(days)} unique days, {len(needed)} files needed, {len(todo)} to download")
    failed, done, started = {}, [0], time.time()
    if args.offline:
        failed = {rf: "not in the cache (--offline)" for rf in todo}
        todo = []

    def one(rf):
        try:
            fetch(*rf)
        except Exception as e:  # noqa: BLE001  (one failed response must not stop the rest)
            with _lock:
                failed[rf] = str(e)
        with _lock:
            done[0] += 1
            if done[0] % 100 == 0 or done[0] == len(todo):
                el = time.time() - started
                log(f"  {done[0]}/{len(todo)} files, {_requests['bytes'] / 1e6:.1f} MB, {el / 60:.1f} min, "
                    f"{el / done[0]:.2f} s per file, about {el / done[0] * (len(todo) - done[0]) / 60:.0f} min left")

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(one, todo))
    elapsed, downloaded = time.time() - started, len(todo) - len(failed) if todo else 0

    # Daily fields per day and lead, then the box mean of every fire burning that day.
    weights = {k: box_weights(w["box_lonlat"]) for k, w in gridmet.items()}
    at = {}
    for k, w in gridmet.items():
        for i, d in enumerate(w["day"]):
            at.setdefault(d, []).append((k, i))
    values = {k: {lead: {t: [None] * len(w["day"]) for t in TERMS} for lead in LEADS} for k, w in gridmet.items()}
    missing = {k: {lead: {} for lead in LEADS} for k in gridmet}
    newest, absent = 0.0, {}
    for n, d in enumerate(days):
        for lead in LEADS:
            parts, gone = [], []
            for rf in plan[d][lead]:
                path = path_of(*rf)
                if path.exists():
                    parts.append(read(*rf))
                    newest = max(newest, path.stat().st_mtime)
                else:
                    parts.append(None)
                    gone.append(name_of(*rf))
                    absent[rf] = "404" if path.with_suffix(".missing").exists() else "failed"
            fields = daily(parts)
            for k, i in at[d]:
                for term in TERMS:
                    if fields[term] is not None:
                        values[k][lead][term][i] = round(float((weights[k] * fields[term]).sum()), 3)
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
        out["n_nodes"] = int((weights[k] > 0).sum())
        out["missing"] = missing[k]
        out["notes"] = ("A value is null when a file it needs is missing (see `missing`: lead -> day -> files). The "
                        "box mean is the mean of the field interpolated bilinearly to 8 x 8 points of box_lonlat; no "
                        "land mask. tmmx is in kelvin and comes from instantaneous 3-hourly values.")
        out["model"] = "NCEP GFS, operational runs, pgrb2 0.25 degree files; 3-hourly forecast hours"
        out["grid"] = {"step_deg": STEP, "north": NORTH, "south": SOUTH, "west": WEST, "east": EAST, "shape": [NY, NX]}
        out["source"] = ("NCAR GDEX d084001 (doi:10.5065/D65D8PWK), THREDDS NetCDF Subset Service "
                         "https://tds.gdex.ucar.edu/thredds/ncss/grid/files/d084001/<YYYY>/<YYYYMMDD>/"
                         "gfs.0p25.<YYYYMMDDHH>.f<FFF>.grib2, one request per file for the grid box; written by "
                         "scripts/fetch_feds_fires_forecast.py")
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
        lines += [f"**This run covers {len(built)} of the {total} fires** ({', '.join(built)}). "
                  "See the projection at the end for the whole set.", ""]
    lines += SOURCE_TEXT.splitlines() + ["", "## (a) Check tables per year", ""]
    lines += year_tables(checks, built)
    lines += ["## (b) Coverage per year, gaps and bytes", "",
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
    cached = [path_of(*rf) for rf in needed if path_of(*rf).exists()]
    size = sum(p.stat().st_size for p in cached)
    all_cached = list(CACHE.glob("*/*.nc"))
    rows_logged = logged()
    ok = [r for r in rows_logged if r[0] == "200"]
    lines += ["", f"- cache used by this run: {len(cached)} files, {size / 1e6:.1f} MB "
              f"({size / max(1, len(cached)) / 1e3:.0f} kB per file); whole cache: {len(all_cached)} files, "
              f"{sum(p.stat().st_size for p in all_cached) / 1e6:.1f} MB in {CACHE.relative_to(ROOT.parent)}",
              f"- requests this run: {_requests['n']} ({_requests['bytes'] / 1e6:.1f} MB); in requests.log over all "
              f"runs: {len(rows_logged)} requests, {len(ok)} with status 200, "
              f"{sum(r[1] for r in rows_logged) / 1e6:.1f} MB downloaded"]
    if ok:
        secs = np.array([r[2] for r in ok])
        lines.append(f"- seconds per successful request (requests.log, all runs): median {np.median(secs):.1f}, mean "
                     f"{secs.mean():.1f}, 90th percentile {np.percentile(secs, 90):.1f}, longest {secs.max():.0f}")
    if downloaded:
        lines.append(f"- this run downloaded {downloaded} files in {elapsed / 60:.1f} min with {WORKERS} connections: "
                     f"{elapsed / downloaded:.2f} s of wall time per file")
    lines += [f"- forecast JSON: {sum(f.stat().st_size for f in OUT.glob('*.json')) / 1e6:.2f} MB in "
              f"{OUT.relative_to(ROOT.parent)}", "", "## (c) Check table per fire", ""]
    lines += fire_table(checks, built)
    if len(built) < total:
        n_all = 24 * len(all_days)
        per_file = size / max(1, len(cached))
        lines += ["## Projection for the whole set", "",
                  f"- the {total} fires have {len(all_days)} unique days, so {n_all} files",
                  f"- bytes: {n_all} x {per_file / 1e3:.0f} kB = {n_all * per_file / 1e9:.1f} GB"]
        if ok:
            wall = float(np.mean([r[2] for r in ok])) / WORKERS
            lines.append(f"- time: {n_all} x {wall:.2f} s (mean seconds per successful request in requests.log, "
                         f"divided by {WORKERS} connections) = {n_all * wall / 3600:.1f} hours")
        if downloaded:
            lines.append(f"- time, from this run's wall clock: {n_all} x {elapsed / downloaded:.2f} s = "
                         f"{n_all * elapsed / downloaded / 3600:.1f} hours")
        lines.append("")
    write_report(lines)
    print("\n".join(lines))
    if failed:
        log(f"{len(failed)} files failed, e.g. {next(iter(failed.values()))}")
    return 1 if failed and not args.offline else 0


if __name__ == "__main__":
    sys.exit(main())
