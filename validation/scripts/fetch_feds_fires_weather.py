#!/usr/bin/env python
"""Daily gridMET fire weather for every fire of the FEDS out-of-sample set (DS-018 follow-up).

Why: `fetch_feds_fires.py` wrote 106 fires (100 sampled, 6 campaign) as 125 m rasters of 12-hourly arrival steps.
To test whether weather predicts the day-to-day changes in a fire's growth, each fire needs the weather of each of
its days. This script writes one small JSON per fire with gridMET's daily fire-weather variables, each a mean over
the fire's box. It prepares data only; no existing file changes.

Source: gridMET (Abatzoglou 2013, doi:10.1002/joc.3413, public domain), 1/24 degree (about 4 km), daily, from the
THREDDS NetCDF Subset Service at thredds.northwestknowledge.net, the same service and URL pattern as
`fetch_weather.py` (`GRIDMET`, imported from there, not changed). One file per variable per year on the server,
`MET/<name>/<name>_<year>.nc`, so one request per fire, variable and year: the service subsets one file at a
time, and a request cannot span variables. The names, read from each file's `dataset.xml` on 2026-11-19:

    key      file name   variable in the file            units as the file gives them
    erc      erc         energy_release_component-g      Unitless (NFDRS fuel model G)
    bi       bi          burning_index_g                 Unitless (NFDRS fuel model G)
    fm100    fm100       dead_fuel_moisture_100hr        Percent
    fm1000   fm1000      dead_fuel_moisture_1000hr       Percent
    vpd      vpd         mean_vapor_pressure_deficit     kPa
    vs       vs          wind_speed                      m/s   (daily mean, 10 m)
    th       th          wind_from_direction             Degrees Clockwise from north (daily mean)
    rmin     rmin        relative_humidity               %     (daily minimum)
    rmax     rmax        relative_humidity               %     (daily maximum)
    tmmx     tmmx        air_temperature                 K     (daily maximum; kept in kelvin)
    pr       pr          precipitation_amount            mm    (daily total)

gridMET's day D is not the UTC day: it runs from about 07:00 UTC on D to 07:00 UTC on D+1 (the files say "calendar
days ending at midnight, Mountain Standard Time"; FORMATS.md, `weather.json`, the `daily` block). A step of a fire
at `t0_utc + step_hours` therefore belongs to gridMET day `date(t0_utc + step_hours - 7 h)`.

What is written, under `validation/data/feds_fires/`:

- `weather/<key>.json` per fire (`key` as in `index.json`, e.g. `2020_60198`):

      key, t0_utc        as in the fire's .npz
      box_lonlat         [west, south, east, north], degrees: the raster's extent (`upper_left`, `cell_m`, `shape`,
                         EPSG:9311) transformed to EPSG:4326 by pyproj's default transformation (edges densified),
                         padded by 0.05 degrees so a small fire still gets a gridMET cell. The request is this box.
      day                ISO dates, consecutive, from 3 days before the date of the first step to 2 days after the
                         date of the last step (dates of `t0_utc + step_hours`, which on all 106 fires equal the
                         dates of the step labels)
      erc, bi, fm100, fm1000, vpd, vs, th, rmin, rmax, tmmx, pr
                         one value per day: the mean over the valid gridMET cells of the box (null if the service
                         returned no value for that day). `vs` is the mean of the cells' speeds (a scalar mean).
                         `th` is the direction the vector-mean wind blows FROM: each cell's daily direction is
                         turned into a vector of its daily speed, the vectors are averaged, and the direction of
                         the average is taken; it is not a mean of degrees.
      units              per variable, the file's own `units` attribute
      variables          per variable, the server file name and the variable name inside it
      n_cells            gridMET cells with a value in the box (the smallest count over variables and days)
      grid_shape         [rows, cols] of the gridMET subset
      missing_days       per variable, the days of `day` the service did not return (empty lists when complete)
      day_definition, source, retrieved (UTC time of the newest download used)

- `cache/gridmet/<key>_<name>_<start>_<end>.nc`: every response as the service sent it (NetCDF), and
  `cache/gridmet/requests.log`, one line per HTTP request made. A re-run reads the cache and makes no request.

Checks, printed on stdout: (a) the six campaign fires' `erc`, `fm100`, `fm1000`, `vpd` against the `daily` block
of `scenario_variants/prefire_lf2016/<Fire>/weather.json` on the dates both have (that block is the mean over the
30 m scenario grid's box, this one over the FEDS raster's box, so they differ a little); (b) per variable, the
minimum, median and maximum over all fire-days; (c) fires with missing days or an empty box, and totals.

Manners: at most 2 connections at once, a pause after every request, a wait (the server's `Retry-After` if it
gives one) on HTTP 429 or 503 that holds both connections, a generic User-Agent and nothing else in the headers.

Usage:
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_weather.py            # all 106 fires
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_weather.py --limit 3  # the first 3
    nice -n 10 validation/.venv/bin/python validation/scripts/fetch_feds_fires_weather.py --only 2020_60198

Needs numpy, rasterio (with GDAL's netCDF driver), pyproj, and h5py through the import of `fetch_weather.py`
(validation/.venv).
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
import rasterio
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_weather import GRIDMET, GRIDMET_VARS  # noqa: E402  (URL pattern and the four names already in use)

ROOT = Path(__file__).resolve().parents[1]
FIRES = ROOT / "data" / "feds_fires"
OUT = FIRES / "weather"
CACHE = FIRES / "cache" / "gridmet"
LOG = CACHE / "requests.log"
CAMPAIGN = ROOT / "data" / "scenario_variants" / "prefire_lf2016"
USER_AGENT = "python-geodata-client/1.0"
# key -> variable name inside MET/<key>/<key>_<year>.nc. The first four come from fetch_weather.py.
VARS = {**GRIDMET_VARS, "bi": "burning_index_g", "vs": "wind_speed", "th": "wind_from_direction",
        "rmin": "relative_humidity", "rmax": "relative_humidity", "tmmx": "air_temperature",
        "pr": "precipitation_amount"}
ORDER = ["erc", "bi", "fm100", "fm1000", "vpd", "vs", "th", "rmin", "rmax", "tmmx", "pr"]
PAD_DEG = 0.05
DAYS_BEFORE, DAYS_AFTER = 3, 2
WORKERS = 2          # connections at once
PAUSE_S = 0.3        # after every request, per connection
TRIES = 6
COMPARE = ["erc", "fm100", "fm1000", "vpd"]
EPOCH = dt.date(1900, 1, 1)

_lock = threading.Lock()
_wait_until = 0.0
_requests = {"n": 0, "bytes": 0}


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def note_request(status, size: int, url: str):
    with _lock:
        _requests["n"] += 1
        _requests["bytes"] += size
        with open(LOG, "a") as f:
            f.write(f"{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\t{status}\t{size}\t{url}\n")


def fetch(url: str, path: Path):
    """GET `url` into `path` (atomically). Waits on 429/503 and holds the other connection back too."""
    global _wait_until
    last = None
    for attempt in range(TRIES):
        delay = _wait_until - time.time()
        if delay > 0:
            time.sleep(delay)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                raw = r.read()
            note_request(200, len(raw), url)
            time.sleep(PAUSE_S)
            # NetCDF classic starts "CDF", NetCDF-4 with the HDF5 signature; anything else is an error page.
            if not (raw[:3] == b"CDF" or raw[:4] == b"\x89HDF"):
                raise RuntimeError(f"not NetCDF ({len(raw)} bytes, starts {raw[:60]!r})")
            tmp = path.with_suffix(path.suffix + ".part")
            tmp.write_bytes(raw)
            tmp.replace(path)
            return
        except urllib.error.HTTPError as e:
            body = e.read()[:200]
            note_request(e.code, 0, url)
            last = f"HTTP {e.code} {body!r}"
            if e.code in (429, 503):
                retry_after = e.headers.get("Retry-After", "")
                wait = float(retry_after) if retry_after.isdigit() else min(300.0, 30.0 * 2 ** attempt)
                log(f"  HTTP {e.code}, waiting {wait:.0f} s")
                with _lock:
                    _wait_until = max(_wait_until, time.time() + wait)
            elif e.code in (400, 404):
                break          # the request itself is wrong, or the file is not there: asking again will not help
            else:
                time.sleep(5.0 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError, RuntimeError) as e:
            if not isinstance(e, RuntimeError):
                note_request(type(e).__name__, 0, url)
            last = repr(e)
            time.sleep(5.0 * (attempt + 1))
    raise RuntimeError(f"gave up: {last}\n  {url}")


def selected() -> list:
    index = json.loads((FIRES / "index.json").read_text())
    return [r for r in index["fires"] if r.get("sampled") or r.get("campaign_fire")]


def plan(row: dict) -> dict:
    """The fire's box and day range, from its .npz."""
    z = np.load(FIRES / row["file"])
    assert str(z["crs"]) == "EPSG:9311", row["key"]
    west, north = (float(v) for v in z["upper_left"])
    cell = float(z["cell_m"])
    height, width = (int(v) for v in z["shape"])
    box = Transformer.from_crs(str(z["crs"]), "EPSG:4326", always_xy=True).transform_bounds(
        west, north - height * cell, west + width * cell, north, densify_pts=21)
    box = [round(box[0] - PAD_DEG, 4), round(box[1] - PAD_DEG, 4), round(box[2] + PAD_DEG, 4), round(box[3] + PAD_DEG, 4)]
    t0 = dt.datetime.strptime(str(z["t0_utc"]), "%Y-%m-%dT%H:%M:%SZ")
    hours = z["step_hours"].astype(float)
    first = (t0 + dt.timedelta(hours=float(hours.min()))).date()
    last = (t0 + dt.timedelta(hours=float(hours.max()))).date()
    start, end = first - dt.timedelta(days=DAYS_BEFORE), last + dt.timedelta(days=DAYS_AFTER)
    # The server keeps one file per year: a range over New Year is asked for in two parts.
    parts = [(max(start, dt.date(y, 1, 1)), min(end, dt.date(y, 12, 31))) for y in range(start.year, end.year + 1)]
    return {"key": row["key"], "t0_utc": str(z["t0_utc"]), "box": box, "start": start, "end": end, "parts": parts,
            "campaign_name": row.get("campaign_name")}


def jobs(p: dict) -> list:
    """(url, cache path) of every response this fire needs."""
    west, south, east, north = p["box"]
    out = []
    for name in ORDER:
        for a, b in p["parts"]:
            url = GRIDMET.format(name=name, var=VARS[name], year=a.year, north=north, south=south, west=west,
                                 east=east, start=a.isoformat(), end=b.isoformat())
            out.append((name, url, CACHE / f"{p['key']}_{name}_{a.isoformat()}_{b.isoformat()}.nc"))
    return out


def read(path: Path):
    """Days, values (days, rows, cols) as a masked float array in physical units, and the units string.

    The reading is `fetch_weather.gridmet()`'s (rasterio, scale and offset per band), kept per cell."""
    with rasterio.open(path) as src:
        days = [int(d) for d in src.tags()["NETCDF_DIM_day_VALUES"].strip("{}").split(",")]
        data = src.read(masked=True).astype(np.float64)
        scale = np.array(src.scales).reshape(-1, 1, 1)
        offset = np.array(src.offsets).reshape(-1, 1, 1)
        units = src.tags(1).get("units", "")
    assert data.shape[0] == len(days), path
    return [EPOCH + dt.timedelta(days=d) for d in days], data * scale + offset, units


def build(p: dict) -> dict:
    days = [p["start"] + dt.timedelta(days=i) for i in range((p["end"] - p["start"]).days + 1)]
    pos = {d: i for i, d in enumerate(days)}
    cells, units, newest, shape = {}, {}, 0.0, None
    for name, _, path in jobs(p):
        got, values, units[name] = read(path)
        newest = max(newest, path.stat().st_mtime)
        assert shape in (None, values.shape[1:]), f"{p['key']} {name}: grid {values.shape[1:]} differs from {shape}"
        shape = values.shape[1:]
        full = cells.setdefault(name, np.ma.masked_all((len(days),) + shape))
        for d, v in zip(got, values):
            assert d in pos, f"{p['key']} {name}: the service returned {d}, outside {p['start']}..{p['end']}"
            full[pos[d]] = v

    def series(a) -> list:
        mean = a.reshape(len(days), -1).mean(axis=1)
        return [None if m is np.ma.masked else round(float(m), 3) for m in mean]

    out = {"format_version": 1, "key": p["key"], "t0_utc": p["t0_utc"], "box_lonlat": p["box"],
           "day": [d.isoformat() for d in days]}
    for name in ORDER:
        out[name] = series(cells[name])
    # Wind direction: the vector mean of the cells' (speed, from-direction), speed-weighted by construction.
    rad = np.ma.masked_array(np.deg2rad(cells["th"]), mask=np.ma.getmaskarray(cells["th"]) | np.ma.getmaskarray(cells["vs"]))
    east = (cells["vs"] * np.ma.sin(rad)).reshape(len(days), -1).mean(axis=1)
    north = (cells["vs"] * np.ma.cos(rad)).reshape(len(days), -1).mean(axis=1)
    out["th"] = [None if e is np.ma.masked else round(float(np.degrees(np.arctan2(e, n)) % 360.0), 1)
                 for e, n in zip(east, north)]
    out["units"] = {name: units[name] for name in ORDER}
    out["variables"] = {name: {"file": f"MET/{name}/{name}_<year>.nc", "variable": VARS[name]} for name in ORDER}
    counts = {name: [int(c) for c in cells[name].reshape(len(days), -1).count(axis=1)] for name in ORDER}
    have = [c for name in ORDER for c in counts[name] if c > 0]
    out["n_cells"] = min(have) if have else 0
    out["grid_shape"] = list(shape)
    out["missing_days"] = {name: [d.isoformat() for d, c in zip(days, counts[name]) if c == 0] for name in ORDER}
    out["day_definition"] = "gridMET day D runs from about 07:00 UTC on D to 07:00 UTC on D+1 (midnight to midnight MST)"
    out["notes"] = ("Every series is the mean over the box's valid gridMET cells. vs is the scalar mean of the cells' "
                    "daily mean speeds. th is the direction the vector-mean wind blows from (vectors of the cells' "
                    "daily speed and direction), not a mean of degrees. tmmx is in kelvin.")
    out["source"] = ("gridMET (Abatzoglou 2013, doi:10.1002/joc.3413), 1/24 degree daily, THREDDS NetCDF Subset Service "
                     "http://thredds.northwestknowledge.net:8080/thredds/ncss/MET/<name>/<name>_<year>.nc, "
                     "one request per variable and year for box_lonlat; written by scripts/fetch_feds_fires_weather.py")
    out["retrieved"] = dt.datetime.fromtimestamp(newest, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return out


def compare(plans: list, built: dict):
    print("## (a) Campaign fires: this box mean against the `daily` block of prefire_lf2016/<Fire>/weather.json\n")
    print("mean absolute difference on the dates both have (and the mean of ours minus theirs)\n")
    print("| fire | key | dates | " + " | ".join(COMPARE) + " |")
    print("|---|---|---:|" + "---:|" * len(COMPARE))
    for p in plans:
        if not p["campaign_name"] or p["key"] not in built:
            continue
        path = CAMPAIGN / p["campaign_name"] / "weather.json"
        if not path.exists():
            print(f"| {p['campaign_name']} | {p['key']} | no {path.relative_to(ROOT)} |" + " |" * len(COMPARE))
            continue
        theirs, ours = json.loads(path.read_text())["daily"], built[p["key"]]
        at = {d: i for i, d in enumerate(ours["day"])}
        both = [(i, at[d]) for i, d in enumerate(theirs["day"]) if d in at]
        cols = []
        for name in COMPARE:
            diff = np.array([ours[name][j] - theirs[name][i] for i, j in both if ours[name][j] is not None])
            cols.append(f"{np.abs(diff).mean():.2f} ({diff.mean():+.2f})" if len(diff) else "n/a")
        print(f"| {p['campaign_name']} | {p['key']} | {len(both)} | " + " | ".join(cols) + " |")
    print()


def ranges(built: dict):
    print("## (b) Per variable, over all fire-days\n")
    print("| variable | units | fire-days | missing | min | median | max |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for name in ORDER:
        values = [v for w in built.values() for v in w[name]]
        have = np.array([v for v in values if v is not None])
        units = next(iter(built.values()))["units"][name]
        if len(have):
            print(f"| {name} | {units} | {len(have)} | {len(values) - len(have)} | {have.min():.2f} | "
                  f"{np.median(have):.2f} | {have.max():.2f} |")
        else:
            print(f"| {name} | {units} | 0 | {len(values)} | | | |")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limit", type=int, help="only the first N fires of the set")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires (keys as in index.json)")
    args = ap.parse_args()
    rows = selected()
    total = len(rows)
    if args.only:
        rows = [r for r in rows if r["key"] in args.only]
    if args.limit:
        rows = rows[:args.limit]
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    plans = [plan(r) for r in rows]
    todo = [(p["key"], name, url, path) for p in plans for name, url, path in jobs(p) if not path.exists()]
    log(f"{len(plans)} of {total} fires, {sum(len(jobs(p)) for p in plans)} responses needed, {len(todo)} to download")
    failed, done = {}, [0]

    def one(job):
        key, name, url, path = job
        try:
            fetch(url, path)
        except Exception as e:  # noqa: BLE001  (one failed response must not stop the rest)
            with _lock:
                failed.setdefault(key, []).append(f"{name}: {e}")
        with _lock:
            done[0] += 1
            if done[0] % 50 == 0 or done[0] == len(todo):
                log(f"  {done[0]}/{len(todo)} responses, {_requests['n']} requests, {_requests['bytes'] / 1e6:.1f} MB")

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(one, todo))

    built, days, problems = {}, 0, []
    for p in plans:
        if p["key"] in failed:
            problems.append(f"{p['key']}: NOT WRITTEN, download failed: " + "; ".join(failed[p["key"]]))
            continue
        w = built[p["key"]] = build(p)
        (OUT / f"{p['key']}.json").write_text(json.dumps(w, separators=(",", ":")) + "\n")
        days += len(w["day"])
        gaps = {n: len(m) for n, m in w["missing_days"].items() if m}
        if gaps:
            problems.append(f"{p['key']}: days without a value: {gaps}")
        if w["n_cells"] == 0:
            problems.append(f"{p['key']}: no gridMET cell in the box {w['box_lonlat']}")

    print(f"# gridMET daily weather for the FEDS fire set: {len(built)} of {len(plans)} fires written, {days} fire-days\n")
    if built:
        compare(plans, built)
        ranges(built)
    print("## (c) Problems and totals\n")
    print("\n".join(f"- {s}" for s in problems) if problems else "- no fire with a missing day, an empty box or a failed download")
    n = [w["n_cells"] for w in built.values()]
    if n:
        print(f"- gridMET cells per box: min {min(n)}, median {int(np.median(n))}, max {max(n)}")
    cached = list(CACHE.glob("*.nc"))
    logged = len(LOG.read_text().splitlines()) if LOG.exists() else 0
    print(f"- requests this run: {_requests['n']} ({_requests['bytes'] / 1e6:.1f} MB); in requests.log over all runs: {logged}")
    print(f"- cache: {len(cached)} files, {sum(f.stat().st_size for f in cached) / 1e6:.1f} MB in {CACHE.relative_to(ROOT.parent)}; "
          f"weather: {sum(f.stat().st_size for f in OUT.glob('*.json')) / 1e6:.2f} MB in {OUT.relative_to(ROOT.parent)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
