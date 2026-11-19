#!/usr/bin/env python
"""Hourly weather for each fire: HRRR analyses and gridMET fuel moisture.

Why: the scenarios carry one ERA5 wind per day, a domain mean of a 31 km
reanalysis, between 0.1 and 3 m/s on every fire. A day's vector mean
cancels the afternoon upslope wind against the night drainage wind, and
the hours in which a fire runs are exactly the ones it hides. This script
writes `weather.json` (FORMATS.md) beside each scenario: one row per hour
of 3 km HRRR wind, gust, temperature and humidity, the dead fuel
moistures that follow from them, and gridMET's daily 100-hour moisture.
Nothing in the committed scenarios changes.

Sources (both public, no key):

- HRRR analysis, 3 km, hourly: `s3://noaa-hrrr-bdp-pds`, the surface file
  `hrrr.YYYYMMDD/conus/hrrr.tHHz.wrfsfcf00.grib2`. Only the five fields
  used are downloaded, by byte range from the file's `.idx`. An hour with
  no analysis in the archive takes the shortest forecast valid at that
  hour (f01 from the run an hour earlier, up to f06); an hour with
  neither is interpolated in time. Which was used is recorded per hour.
- gridMET, 4 km, daily (Abatzoglou 2013, CC0): `fm100`, `fm1000`, `erc`,
  `vpd`, subset to the fire's box by the THREDDS subset service.

What is computed here, so that every reader uses the same numbers:

- Wind components are turned from HRRR's grid axes to this grid's
  (east, north in EPSG:3310), using each projection's own direction of
  true north at each point.
- `from_deg` is the direction of the vector-mean wind over the fire's
  grid; `speed_ms` is the mean of the speeds (a scalar mean: wind that
  points different ways in different valleys is not calm).
  `speed_vector_ms`, the speed of the vector mean, is kept beside it.
- Relative humidity is from temperature and dew point (Magnus).
- 1-hour and 10-hour dead fuel moisture: the equilibrium moisture content
  for the hour's temperature and humidity (Simard 1968, the NFDRS
  equations), approached with a 1 h and a 10 h time lag, started 72 h
  before the scenario's first hour (later if the archive has a gap
  there, never less than 24 h). No correction for sun on the fuel.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_weather.py [fire ...]
    validation/.venv/bin/python validation/scripts/fetch_weather.py --table   # inspection table, no download
    validation/.venv/bin/python validation/scripts/fetch_weather.py --station-check

`--station-check` is the test of the direction handling (TEST_PLAN
section 2.1): it reads HRRR at the nearest ISD station's own position
(`station_hourly.json`, written by `wind_station.py`) for up to 60 hours
per fire in which the station reported 3 m/s or more, and prints how far
HRRR's direction is from the station's. A sign slip in the 14 degree
grid rotation would show as a 28 degree offset on every fire.
"""
import datetime as dt
import json
import math
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import h5py
import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SCEN = DATA / "scenarios"
VARIANTS = DATA / "scenario_variants"
CACHE = DATA / "weather"
GRID_CRS = "EPSG:3310"
HRRR = "https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{day}/conus/hrrr.t{hour:02d}z.wrfsfcf{fcst:02d}.grib2"
GRIDMET = ("http://thredds.northwestknowledge.net:8080/thredds/ncss/MET/{name}/{name}_{year}.nc?var={var}"
           "&north={north:.4f}&west={west:.4f}&east={east:.4f}&south={south:.4f}&disableProjSubset=on&horizStride=1"
           "&time_start={start}T00:00:00Z&time_end={end}T00:00:00Z&timeStride=1&accept=netcdf")
GRIDMET_VARS = {"fm100": "dead_fuel_moisture_100hr", "fm1000": "dead_fuel_moisture_1000hr",
                "erc": "energy_release_component-g", "vpd": "mean_vapor_pressure_deficit"}
# (GRIB element, level as the .idx writes it, level as GDAL tags it) -> our key
FIELDS = {("UGRD", "10 m above ground"): "u", ("VGRD", "10 m above ground"): "v", ("GUST", "surface"): "gust",
          ("TMP", "2 m above ground"): "temp", ("DPT", "2 m above ground"): "dew"}
GDAL_LEVEL = {"10 m above ground": "10-HTGL", "2 m above ground": "2-HTGL", "surface": "0-SFC"}
COARSE_M = 3000.0
SPINUP_H = 72
# Hours kept after the last observation. The truth's time labels run about
# 34 h early (E67, the FEDS audit), so the weather of the last windows lies
# after the last label.
TAIL_H = 48
MAX_FCST = 6
WORKERS = 6
FIRES = ["Bear_2020", "Brattain_2020", "Buck_2017", "Chimney_2016", "Ferguson_2018", "Pier_2017"]


def get(url: str, byte_range: tuple | None = None, tries: int = 4) -> bytes | None:
    """GET `url` (optionally a byte range). None on 404; raises on anything else after retries."""
    req = urllib.request.Request(url)
    if byte_range:
        req.add_header("Range", f"bytes={byte_range[0]}-{'' if byte_range[1] is None else byte_range[1]}")
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == tries - 1:
                raise
        time.sleep(2.0 * (attempt + 1))
    return None


class Fire:
    """One fire's grid, hours and the coarse grid its weather is stored on."""

    def __init__(self, name: str, pack: h5py.File):
        self.name = name
        scenario = json.loads((SCEN / name / "scenario.json").read_text())
        truth = json.loads((SCEN / name / "truth.json").read_text())
        self.t0 = dt.datetime.strptime(scenario["t0_utc"], "%Y-%m-%dT%H:%M:%SZ")
        self.hours = list(range(-SPINUP_H, int(math.ceil(truth["observed_at"][-1])) + TAIL_H + 1))
        self.observed_at = truth["observed_at"]
        self.era5 = scenario["wind"]
        g = pack[name]
        self.w, self.h = int(g.attrs["width"]), int(g.attrs["height"])
        # The grid covers the pack's buffered bounds (scenario.json's origin is
        # the unbuffered one); fetch_landfire.py refines it by half a cell.
        placed = DATA / "landfire" / name / "lf2016.json"
        if placed.exists():
            self.west, self.north = json.loads(placed.read_text())["grid"]["upper_left"]
        else:
            west, _, _, north = (float(x) for x in g.attrs["buffered_bounds_in_3310"])
            self.west, self.north = west, north
        self.east, self.south = self.west + 30.0 * self.w, self.north - 30.0 * self.h
        # Coarse grid: 3 km cells, one cell of margin all round.
        self.cw, self.cn = self.west - COARSE_M, self.north + COARSE_M
        self.nx = int(math.ceil((self.east - self.west) / COARSE_M)) + 2
        self.ny = int(math.ceil((self.north - self.south) / COARSE_M)) + 2
        self.transform = from_origin(self.cw, self.cn, COARSE_M, COARSE_M)
        xs = self.cw + COARSE_M * (np.arange(self.nx) + 0.5)
        ys = self.cn - COARSE_M * (np.arange(self.ny) + 0.5)
        self.cx, self.cy = np.meshgrid(xs, ys)
        self.inside = (self.cx > self.west) & (self.cx < self.east) & (self.cy > self.south) & (self.cy < self.north)
        self.rotation = None  # set once the HRRR projection is known

    def valid(self, hour: int) -> dt.datetime:
        return self.t0 + dt.timedelta(hours=hour)


def north_east(crs, lon: np.ndarray, lat: np.ndarray):
    """Unit vectors of true east and true north at each point, in `crs`'s own x, y axes."""
    tr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    d = 1e-3
    x0, y0 = tr.transform(lon, lat)
    xe, ye = tr.transform(lon + d, lat)
    xn, yn = tr.transform(lon, lat + d)
    east = np.stack([xe - x0, ye - y0])
    north = np.stack([xn - x0, yn - y0])
    return east / np.hypot(*east), north / np.hypot(*north)


def rotation(fire: Fire, hrrr_crs) -> tuple:
    """Per coarse cell: the 2x2 matrix that turns HRRR grid-relative (u, v) into EPSG:3310 (east, north)."""
    lon, lat = Transformer.from_crs(GRID_CRS, "EPSG:4326", always_xy=True).transform(fire.cx, fire.cy)
    he, hn = north_east(hrrr_crs, lon, lat)
    ge, gn = north_east(GRID_CRS, lon, lat)
    # Earth-relative components, then laid along this grid's east and north.
    return (ge[0] * he[0] + gn[0] * hn[0], ge[0] * he[1] + gn[0] * hn[1],
            ge[1] * he[0] + gn[1] * hn[0], ge[1] * he[1] + gn[1] * hn[1])


def read_index(url: str, fcst: int) -> list | None:
    """Byte ranges of the wanted messages in one HRRR file, adjacent ones merged; None if the file is missing."""
    raw = get(url + ".idx")
    if raw is None:
        return None
    step = "anl" if fcst == 0 else f"{fcst} hour fcst"
    lines = [ln.split(":") for ln in raw.decode().splitlines() if ln.strip()]
    wanted = [k for k, ln in enumerate(lines) if (ln[3], ln[4]) in FIELDS and ln[5] == step]
    if {(lines[k][3], lines[k][4]) for k in wanted} != set(FIELDS):
        return None
    runs = []
    for k in wanted:
        end = int(lines[k + 1][1]) - 1 if k + 1 < len(lines) else None
        # Merge with the previous run when at most one unwanted message lies between.
        if runs and k - runs[-1][2] <= 2:
            runs[-1] = (runs[-1][0], end, k)
        else:
            runs.append((int(lines[k][1]), end, k))
    return [(a, b) for a, b, _ in runs]


def fetch_hour(valid: dt.datetime, fires: list) -> None:
    """Download one valid hour and write each fire's crop to its cache."""
    todo = [f for f in fires if not cache_path(f, valid).exists()]
    if not todo:
        return
    blob, used = None, None
    for fcst in range(MAX_FCST + 1):
        run = valid - dt.timedelta(hours=fcst)
        url = HRRR.format(day=run.strftime("%Y%m%d"), hour=run.hour, fcst=fcst)
        ranges = read_index(url, fcst)
        if ranges is None:
            continue
        parts = [get(url, r) for r in ranges]
        if any(p is None for p in parts):
            continue
        blob, used = b"".join(parts), fcst
        break
    if blob is None:
        for f in todo:
            np.savez(cache_path(f, valid), missing=True)
        return
    tmp = CACHE / "tmp" / f"{valid:%Y%m%d%H}.grib2"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(blob)
    with rasterio.open(tmp) as src:
        bands = {}
        for b in range(1, src.count + 1):
            tags = src.tags(b)
            for (element, level), key in FIELDS.items():
                if tags.get("GRIB_ELEMENT") == element and tags.get("GRIB_SHORT_NAME") == GDAL_LEVEL[level]:
                    bands[key] = (b, tags.get("GRIB_UNIT", ""))
        assert set(bands) == set(FIELDS.values()), f"{valid}: fields {sorted(bands)}"
        for f in todo:
            out = {}
            for key, (b, unit) in bands.items():
                dst = np.full((f.ny, f.nx), np.nan, dtype=np.float32)
                reproject(rasterio.band(src, b), dst, dst_transform=f.transform, dst_crs=GRID_CRS,
                          resampling=Resampling.bilinear, dst_nodata=np.nan)
                if key in ("temp", "dew") and "K" in unit:
                    dst -= 273.15
                out[key] = dst
            if f.rotation is None:
                f.rotation = rotation(f, src.crs)
            a, b_, c, d = f.rotation
            out["u"], out["v"] = a * out["u"] + b_ * out["v"], c * out["u"] + d * out["v"]
            assert all(np.isfinite(v).all() for v in out.values()), f"{f.name} {valid}: gaps in the crop"
            np.savez(cache_path(f, valid), missing=False, fcst=used, **{k: v.astype(np.float32) for k, v in out.items()})
    tmp.unlink()


def cache_path(fire: Fire, valid: dt.datetime) -> Path:
    return CACHE / "hrrr" / fire.name / f"{valid:%Y%m%d%H}.npz"


def emc(temp_c: float, rh: float) -> float:
    """Equilibrium moisture content, percent (Simard 1968; temperature in Fahrenheit inside)."""
    t = temp_c * 9.0 / 5.0 + 32.0
    if rh < 10.0:
        return 0.03229 + 0.281073 * rh - 0.000578 * rh * t
    if rh < 50.0:
        return 2.22749 + 0.160107 * rh - 0.014784 * t
    return 21.0606 + 0.005565 * rh * rh - 0.00035 * rh * t - 0.483199 * rh


def lagged(equilibrium: list, lag_h: float) -> list:
    """Moisture that approaches each hour's equilibrium with time lag `lag_h` hours."""
    keep = math.exp(-1.0 / lag_h)
    out, m = [], equilibrium[0]
    for e in equilibrium:
        m = e + (m - e) * keep
        out.append(m)
    return out


def gridmet(fire: Fire) -> dict:
    """Daily gridMET values, mean over the fire's box. Day D runs from D 07:00 UTC to D+1 07:00 UTC."""
    west, south, east, north = transform_bounds(GRID_CRS, "EPSG:4326", fire.west, fire.south, fire.east, fire.north)
    start = (fire.valid(fire.hours[0]) - dt.timedelta(days=1)).date()
    end = fire.valid(fire.hours[-1]).date()
    out = {}
    for name, var in GRIDMET_VARS.items():
        path = CACHE / "gridmet" / f"{fire.name}_{name}_tail{TAIL_H}.nc"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            # Pad the box by a cell so a small fire still gets one.
            raw = get(GRIDMET.format(name=name, var=var, year=start.year, north=north + 0.05, south=south - 0.05,
                                     west=west - 0.05, east=east + 0.05, start=start.isoformat(), end=end.isoformat()))
            assert raw, f"gridMET {name} for {fire.name}: not found"
            path.write_bytes(raw)
        with rasterio.open(path) as src:
            days = [int(d) for d in src.tags()["NETCDF_DIM_day_VALUES"].strip("{}").split(",")]
            data = src.read(masked=True).astype(np.float64)
            scale = np.array(src.scales).reshape(-1, 1, 1)
            offset = np.array(src.offsets).reshape(-1, 1, 1)
            values = (data * scale + offset).reshape(len(days), -1).mean(axis=1)
        out["day"] = [(dt.date(1900, 1, 1) + dt.timedelta(days=d)).isoformat() for d in days]
        out[name] = [round(float(v), 2) for v in values]
    return out


def assemble(fire: Fire) -> dict:
    n = len(fire.hours)
    stack = {k: np.full((n, fire.ny, fire.nx), np.nan, dtype=np.float64) for k in FIELDS.values()}
    source = []
    for i, hour in enumerate(fire.hours):
        z = np.load(cache_path(fire, fire.valid(hour)))
        if bool(z["missing"]):
            source.append(-1)
            continue
        source.append(int(z["fcst"]))
        for k in stack:
            stack[k][i] = z[k]
    have = [i for i, s in enumerate(source) if s >= 0]
    assert have and have[-1] == n - 1, f"{fire.name}: no HRRR at the last hour"
    # The archive may not reach back to the start of the spin-up (Chimney,
    # August 2016): start at the first hour it has, with a day of spin-up at least.
    first = have[0]
    assert fire.hours[first] <= -24, f"{fire.name}: HRRR starts at hour {fire.hours[first]}, under a day before t0"
    hours, source, n = fire.hours[first:], source[first:], n - first
    stack = {k: v[first:] for k, v in stack.items()}
    have = [i - first for i in have]
    for i, s in enumerate(source):
        if s < 0:
            lo = max(j for j in have if j < i)
            hi = min(j for j in have if j > i)
            w = (i - lo) / (hi - lo)
            for k in stack:
                stack[k][i] = (1 - w) * stack[k][lo] + w * stack[k][hi]
    inside = fire.inside
    rh_cells = 100.0 * np.exp(17.625 * stack["dew"] / (243.04 + stack["dew"])) \
        / np.exp(17.625 * stack["temp"] / (243.04 + stack["temp"]))
    mean = lambda a: a[:, inside].mean(axis=1)  # noqa: E731
    um, vm = mean(stack["u"]), mean(stack["v"])
    temp, rh = mean(stack["temp"]), np.clip(mean(rh_cells), 0.0, 100.0)
    equilibrium = [emc(t, h) for t, h in zip(temp, rh)]
    daily = gridmet(fire)
    by_day = dict(zip(daily["day"], daily["fm100"]))
    fm100 = [by_day[(fire.valid(h) - dt.timedelta(hours=7)).date().isoformat()] for h in hours]
    r2 = lambda a: [round(float(x), 2) for x in a]  # noqa: E731
    return {
        "format_version": 1,
        "fire": fire.name,
        "t0_utc": fire.t0.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hours": hours,
        "mean": {
            "from_deg": r2(np.degrees(np.arctan2(-um, -vm)) % 360.0),
            "speed_ms": r2(mean(np.hypot(stack["u"], stack["v"]))),
            "speed_vector_ms": r2(np.hypot(um, vm)),
            "gust_ms": r2(mean(stack["gust"])),
            "temp_c": r2(temp),
            "rh_pct": r2(rh),
            "fm1_pct": r2(lagged(equilibrium, 1.0)),
            "fm10_pct": r2(lagged(equilibrium, 10.0)),
            "fm100_pct": fm100,
        },
        "grid": {"crs": GRID_CRS, "cell_size_m": COARSE_M, "width": fire.nx, "height": fire.ny,
                 "upper_left": [fire.cw, fire.cn],
                 # Where the 30 m scenario grid's upper-left corner sits on this one, in coarse cells.
                 "scenario_upper_left_cells": [(fire.west - fire.cw) / COARSE_M, (fire.cn - fire.north) / COARSE_M],
                 "scenario_cell_size_m": 30.0},
        "cells": {"u_ms": [r2(a.ravel()) for a in stack["u"]], "v_ms": [r2(a.ravel()) for a in stack["v"]],
                  "gust_ms": [r2(a.ravel()) for a in stack["gust"]]},
        "daily": daily,
        "hour_source": source,
        "provenance": {
            "retrieved": dt.date.today().isoformat(),
            "converter": "validation/scripts/fetch_weather.py",
            "weather": {
                "source": "NOAA HRRR surface analyses (s3://noaa-hrrr-bdp-pds, wrfsfcf00); gridMET daily fm100 "
                          "(Abatzoglou 2013, CC0)",
                "variables": "10 m u/v wind and surface gust (m/s), 2 m temperature and dew point",
                "wind_height_m": 10.0,
                "native_resolution": "HRRR 3 km hourly, resampled bilinearly to 3 km cells in EPSG:3310; "
                                     "gridMET 4 km daily",
                "averaging": "mean: over the coarse cells whose centres lie on the scenario grid. from_deg is the "
                             "direction of the vector-mean wind; speed_ms is the mean of the cell speeds (scalar); "
                             "speed_vector_ms is the speed of the vector mean. No averaging in time: each row is "
                             "one analysis, valid on the hour",
                "source_direction_convention": "u/v along the HRRR Lambert grid's axes, turned to true east/north "
                                               "and then to this grid's axes (cells.u_ms eastward, cells.v_ms "
                                               "northward)",
                "conversion": "from_deg = degrees(atan2(-u, -v)) mod 360, clockwise from north",
                "hour_source": "per hour: 0 = analysis; k = k-hour forecast valid at that hour, used when the "
                               "analysis is absent from the archive; -1 = interpolated in time",
                "hours_not_analysis": sum(1 for s in source if s != 0),
                "fuel_moisture": "fm1_pct, fm10_pct: Simard (1968) equilibrium moisture for the hour's mean "
                                 "temperature and humidity, approached with a 1 h and a 10 h time lag from the "
                                 "first row (72 h before t0 where the archive allows); no correction for sun on the fuel. fm100_pct: gridMET's value for the "
                                 "day containing the hour (its days end at 07:00 UTC), mean over the fire's box",
                "caveat": "3 km still smooths canyon and ridge winds. HRRR's model version changed on 2016-08-23 "
                          "and 2018-07-12.",
            },
        },
    }


def hrrr_at(valid: dt.datetime, lon: float, lat: float) -> tuple | None:
    """HRRR 10 m wind at one point, as true (eastward, northward) m/s; None if the hour is not in the archive."""
    url = HRRR.format(day=valid.strftime("%Y%m%d"), hour=valid.hour, fcst=0)
    ranges = read_index(url, 0)
    if ranges is None:
        return None
    tmp = CACHE / "tmp" / f"station_{valid:%Y%m%d%H}_{lon:.3f}.grib2"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(b"".join(get(url, r) for r in ranges))
    with rasterio.open(tmp) as src:
        x, y = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True).transform(lon, lat)
        value = {}
        for b in range(1, src.count + 1):
            tags = src.tags(b)
            if tags.get("GRIB_SHORT_NAME") == "10-HTGL" and tags.get("GRIB_ELEMENT") in ("UGRD", "VGRD"):
                value[tags["GRIB_ELEMENT"]] = float(next(src.sample([(x, y)], indexes=b))[0])
        east, north = north_east(src.crs, np.array([lon]), np.array([lat]))
    tmp.unlink()
    u, v = value["UGRD"], value["VGRD"]
    return (u * east[0][0] + v * east[1][0], u * north[0][0] + v * north[1][0])


def station_check(names: list) -> None:
    print("| Fire | Station | km from fire | Hours compared | HRRR minus station direction, circular mean "
          "| mean absolute | HRRR / station speed |")
    print("|---|---|---|---|---|---|---|")
    for name in names:
        st = json.loads((SCEN / name / "station_hourly.json").read_text())
        t0 = dt.datetime.strptime(json.loads((SCEN / name / "scenario.json").read_text())["t0_utc"],
                                  "%Y-%m-%dT%H:%M:%SZ")
        windy = [r for r in st["rows"] if r["speed_ms"] >= 3.0]
        picked = windy[::max(1, len(windy) // 60)][:60]
        lon, lat = st["station"]["lon"], st["station"]["lat"]
        with ThreadPoolExecutor(WORKERS) as pool:
            got = list(pool.map(lambda r: hrrr_at(t0 + dt.timedelta(hours=r["hours"]), lon, lat), picked))
        diffs, ratio = [], []
        for r, uv in zip(picked, got):
            if uv is None:
                continue
            hrrr_from = math.degrees(math.atan2(-uv[0], -uv[1])) % 360.0
            diffs.append(math.radians((hrrr_from - r["from_deg"] + 180.0) % 360.0 - 180.0))
            ratio.append(math.hypot(*uv) / r["speed_ms"])
        mean = math.degrees(math.atan2(np.mean(np.sin(diffs)), np.mean(np.cos(diffs))))
        print(f"| {name.split('_')[0]} | {st['station']['name'].title()} | {st['station']['distance_km']:.0f} "
              f"| {len(diffs)} | {mean:+.0f} | {np.degrees(np.mean(np.abs(diffs))):.0f} | {np.mean(ratio):.2f} |")


def table(names: list) -> None:
    """Per window: the scenario's ERA5 wind beside HRRR's, daily vector mean and hourly range."""
    print("| Fire | Window (h) | ERA5 speed / from | HRRR day vector mean speed / from | HRRR mean hourly speed "
          "| HRRR hourly max | HRRR gust max | Direction, ERA5 minus HRRR | RH min-max | fm1 min-max |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name in names:
        wx = json.loads((SCEN / name / "weather.json").read_text())
        scenario = json.loads((SCEN / name / "scenario.json").read_text())
        m, at = wx["mean"], {h: i for i, h in enumerate(wx["hours"])}
        for cur, nxt in zip(scenario["wind"], scenario["wind"][1:]):
            idx = [at[h] for h in range(int(cur["hours"]), int(nxt["hours"]))]
            rad = np.radians([m["from_deg"][i] for i in idx])
            spd = np.array([m["speed_ms"][i] for i in idx])
            u, v = float(np.mean(-spd * np.sin(rad))), float(np.mean(-spd * np.cos(rad)))
            from_day = math.degrees(math.atan2(-u, -v)) % 360.0
            diff = (cur["from_deg"] - from_day + 180.0) % 360.0 - 180.0
            rh = [m["rh_pct"][i] for i in idx]
            fm1 = [m["fm1_pct"][i] for i in idx]
            print(f"| {name.split('_')[0]} | {cur['hours']:.0f}-{nxt['hours']:.0f} | {cur['speed_ms']:.1f} / "
                  f"{cur['from_deg']:.0f} | {math.hypot(u, v):.1f} / {from_day:.0f} | {spd.mean():.1f} | {spd.max():.1f} "
                  f"| {max(m['gust_ms'][i] for i in idx):.1f} | {diff:+.0f} | {min(rh):.0f}-{max(rh):.0f} "
                  f"| {min(fm1):.1f}-{max(fm1):.1f} |")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    names = args or FIRES
    if "--table" in sys.argv:
        table(names)
        return
    if "--station-check" in sys.argv:
        station_check(names)
        return
    with h5py.File(DATA / "dataset.hdf5", "r") as pack:
        fires = [Fire(n, pack) for n in names]
    wanted = {}
    for f in fires:
        (CACHE / "hrrr" / f.name).mkdir(parents=True, exist_ok=True)
        for hour in f.hours:
            wanted.setdefault(f.valid(hour), []).append(f)
    todo = sorted(v for v, fs in wanted.items() if any(not cache_path(f, v).exists() for f in fs))
    print(f"{len(wanted)} valid hours, {len(todo)} to download", flush=True)
    done = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for _ in pool.map(lambda v: fetch_hour(v, wanted[v]), todo):
            done += 1
            if done % 200 == 0:
                print(f"  {done}/{len(todo)}", flush=True)
    for f in fires:
        wx = assemble(f)
        text = json.dumps(wx)
        targets = [SCEN / f.name] + [p / f.name for p in sorted(VARIANTS.iterdir()) if (p / f.name).is_dir()]
        for d in targets:
            (d / "weather.json").write_text(text)
        src = wx["hour_source"]
        print(f"{f.name}: {len(src)} hours ({sum(s > 0 for s in src)} from a forecast, {sum(s < 0 for s in src)} "
              f"interpolated), coarse grid {f.nx}x{f.ny}, written to {len(targets)} scenario folders", flush=True)


if __name__ == "__main__":
    main()
