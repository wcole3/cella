#!/usr/bin/env python
"""Archived GFS forecasts for the FEDS fire set through the archive's own subset service (DS-044).

Why a second fetcher. `fetch_feds_fires_forecast.py` asks the archive's THREDDS server to cut a box out of one
global GRIB2 file per request: about 24,000 requests for the set, each making the server open a 230-530 MB file.
In the pilot of 2026-11-19 (1,269 requests, 4 connections) the server answered 200 on 1,251, never answered 429,
slowed from 2 s to 30 s a request, hung eight requests to the 300 s timeout and then refused connections. That is
a server under load, not a published limit, and no limit is documented; either way it is the wrong door.

The right door is the archive's batch subset service, which exists for this: NCAR GDEX "Get a Subset" for dataset
d084001 (NCEP GFS 0.25 degree forecasts, doi:10.5065/D65D8PWK). One request names parameters, levels, forecast
hours, a range of run times and a box; the archive cuts it on its own machines and leaves the result for download
for 7 days. API (read on 2026-11-20 from https://github.com/NCAR/gdex-api-client and the endpoints themselves):

    GET    https://gdex.ucar.edu/api/summary/d084001/                no token   subsetting available: true
    GET    https://gdex.ucar.edu/api/metadata/d084001/               no token   parameters, levels, products, dates
    GET    https://gdex.ucar.edu/api/control_file_template/d084001/  no token
    POST   https://gdex.ucar.edu/api/submit/?token=...               the control file as JSON -> a request index
    GET    https://gdex.ucar.edu/api/status/<index>/?token=...
    GET    https://gdex.ucar.edu/api/get_req_files/<index>/?token=...
    DELETE https://gdex.ucar.edu/api/purge/<index>/?token=...

A token belongs to a GDEX account (free; sign in at https://gdex.ucar.edu, the token is on the profile page). It
is read from the environment variable GDEX_TOKEN and is never written to disk or to the log. An account may hold
8 open requests at a time.

What is asked for. The forecaster reads the weather of a window's own one to three days (E99, E106). Issued the
evening before day D, that is the 00 UTC run of D: forecast hours 9-30 cover gridMET's day D (about 07 UTC to 07
UTC), 33-54 day D+1, 57-78 day D+2. One request per fire:

    dataset   d084001
    date      the fire's first day 00 UTC to its last day 18 UTC, `datetype=init` (the range also brings the 06, 12
              and 18 UTC runs: the service takes a range of run times, not a list; they are used for `lead0`)
    param     TMP, R H at 2 m; U GRD, V GRD at 10 m; PRATE at the surface
    product   "9-hour Forecast" ... "78-hour Forecast" every 3 hours, and for the rain the twelve
              "6-hour Average (initial+h-6 to initial+h)" with h = 12, 18, ..., 78
    box       the 0.25 degree nodes around the fire's `box_lonlat` with one node of margin
    oformat   netCDF

106 requests replace about 24,000 calls. Checked without a token (`--plan`): every product and level named here
is in the dataset's metadata for the whole of 2015-2026.

What comes back (first request, fire 2016_53789, 2026-11-20: accepted as written, finished in under five minutes).
One tar archive per request holding one NetCDF-3 file per run and forecast hour,
`gfs.0p25.<YYYYMMDDHH>.f<FFF>.grib2.nc`, 3 to 4 kB each (1,368 files, 4.8 MB for a 15-day fire with a 5 x 5 node
box; most of a file is its header, so the set is about six times the `--plan` figure for bare floats). Every entry
of the file list names the same archive as its `web_path`: the archive is downloaded once, kept as it came and read
in place; nothing is unpacked to disk. In a file: `lat` north to south, `lon` 0-360, `TMP_L103` and `R_H_L103`
(2 m), `U_GRD_L103` and `V_GRD_L103` (10 m), on hours divisible by 6 `PRATE_L1_Avg_1` with its interval in
`valid_date_time_range1`, and `TMP_L1` (surface temperature, which the `SFC:0` level brings along; not used).

Reading (`--build`). The daily terms, the box mean and the checks are those of `fetch_feds_fires_forecast.py`
(imported, not copied), so a value here equals the one built from the THREDDS responses of the same GFS files.
Per fire-day D, four leads, each from eight 3-hourly valid times 09 UTC on D to 06 UTC on D+1:

    lead1   the 00 UTC run of D, forecast hours 9-30: the forecast issued the evening before day D
    lead2   the 00 UTC run of D-1, hours 33-54
    lead3   the 00 UTC run of D-2, hours 57-78
    lead0   the shortest hours asked for: hours 9 and 12 of the 00, 06, 12 and 18 UTC runs of D. A stand-in for
            "the model's own analysis of the day", to separate how GFS differs from gridMET from how a forecast
            degrades with lead. (The THREDDS fetcher's `lead0` used hours 3 and 6; they are not the same series.)

`lead2` of a fire's first day and `lead3` of its first two days are null: their runs are before the request's
range. No forecast in the experiments is issued that early (weather files start three days before a fire's t0).

State: `data/feds_fires/cache/forecast_subset/requests.json` (fire -> request index, status, archives) and
`<key>/` with the downloaded archive. A re-run continues from it. `--build` writes `forecast/<key>.json`
(format_version 2) and `forecast/report.md`; where `forecast/thredds_pilot/<key>.json` exists (the three fires of
the THREDDS pilot), `lead1` and `lead2` are compared value for value.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --plan           # no request
    GDEX_TOKEN=... validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --step --only KEY
    GDEX_TOKEN=... validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --step

    validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --build          # no request

`--step` makes one pass: ask the status of open requests, download and purge the finished ones, submit new ones up
to `--open` (default 4, at most 8). Run it again every few minutes until `--plan` shows nothing left.

Requests that fail at the archive (full fetch, 2026-11-20: 5 of the first 30 came back with status "Error", no
reason given; their dates and boxes were ordinary and other requests over the same dates finished). The archive
keeps a purged request for hours as "Set for Purge" and answers an identical request with that same dead index, so
a retry has to differ: it asks for one more day of runs after the fire's last day (runs no fire-day reads). A
request the archive calls completed but that lists no file (2 of 106 fires) is counted as such a failure. After
five failures a fire is set aside as "failed" and the others carry on. Statuses in the state file: submitted,
queued, processing (open); downloaded; error (failed at the archive, will be asked again); failed; refused (the
submit call itself was turned down; not repeated); incomplete (the download lacks listed files; left on the server).
"""
import argparse
import datetime as dt
import io
import json
import math
import os
import re
import sys
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file

import fetch_feds_fires_forecast as thredds     # the daily terms, the box mean and the working grid: one definition

ROOT = Path(__file__).resolve().parents[1]
FIRES = ROOT / "data" / "feds_fires"
WEATHER = FIRES / "weather"
CACHE = FIRES / "cache" / "forecast_subset"
STATE = CACHE / "requests.json"
API = "https://gdex.ucar.edu/api"
DATASET = "d084001"
AGENT = "python-urllib (fire weather research)"
HOURS = list(range(9, 79, 3))
PRODUCTS = [f"{h}-hour Forecast" for h in HOURS]
RAIN = [f"6-hour Average (initial+{h - 6} to initial+{h})" for h in range(12, 79, 6)]
PARAMS = {"TMP": ("HTGL", "2"), "R H": ("HTGL", "2"), "U GRD": ("HTGL", "10"), "V GRD": ("HTGL", "10"),
          "PRATE": ("SFC", "0")}
PAUSE = 2.0                                     # seconds between calls to the API
OUT = FIRES / "forecast"
MEMBER = re.compile(r"gfs\.0p25\.(\d{10})\.f(\d{3})\.grib2\.nc$")
LEADS = ["lead0", "lead1", "lead2", "lead3"]
LEAD_TEXT = {
    "lead0": "hours 9 and 12 of the 00, 06, 12 and 18 UTC runs of D (valid 09, 12, ..., 21 UTC on D and 00, 03, 06 "
             "UTC on D+1): the shortest forecast hours asked for",
    "lead1": "00 UTC run of D, f009-f030 every 3 hours (the same valid times)",
    "lead2": "00 UTC run of D-1, f033-f054",
    "lead3": "00 UTC run of D-2, f057-f078",
}
OPEN = ("submitted", "queued", "processing")
TRIES = 5                                       # times a request may fail at the archive before it is set aside


def call(path, token=None, method="GET", body=None):
    """One call to the API. Returns the parsed JSON. The token is sent and never printed."""
    url = f"{API}/{path.strip('/')}/" + (f"?token={token}" if token else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": AGENT, "Content-Type": "application/json"})
    time.sleep(PAUSE)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"status": "error", "http_response": e.code, "error_messages": [e.read().decode(errors="replace")[:500]]}
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:    # no answer: the next pass asks again
        return {"status": "error", "http_response": None, "error_messages": [f"no answer: {type(e).__name__}"]}


def metadata():
    """The dataset's subset metadata, kept on disk (12 MB; no token)."""
    path = CACHE / "metadata_d084001.json"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(call(f"metadata/{DATASET}")))
    return json.loads(path.read_text())["data"]["data"]


def check(rows):
    """Every parameter, level and product asked for is in the metadata; returns the first and last date held."""
    lo, hi = 10 ** 12, 0
    for param, (kind, value) in PARAMS.items():
        mine = [r for r in rows if r["param"] == param]
        have = {r["product"] for r in mine}
        missing = [p for p in (RAIN if param == "PRATE" else PRODUCTS) if p not in have]
        assert not missing, (param, missing[:3])
        assert any(lv["level"] == kind and lv.get("level_value") == value for r in mine for lv in r["levels"]), param
        lo, hi = min(lo, *(r["start_date"] for r in mine)), max(hi, *(r["end_date"] for r in mine))
    return lo, hi


def control(w, extra=0):
    """The control file of one fire, and the number of grid nodes in its box. `extra` days are added after the last
    day: runs no fire-day reads, asked for only so that a request that failed at the archive is a new request."""
    west, south, east, north = w["box_lonlat"]
    q = lambda x, f: f(x * 4) / 4  # noqa: E731
    wlon, slat, elon, nlat = q(west, math.floor) - 0.25, q(south, math.floor) - 0.25, q(east, math.ceil) + 0.25, \
        q(north, math.ceil) + 0.25
    day = lambda s, hh, n=0: (dt.date.fromisoformat(s) + dt.timedelta(days=n)).strftime("%Y%m%d") + hh  # noqa: E731
    nodes = round((elon - wlon) * 4 + 1) * round((nlat - slat) * 4 + 1)
    return {"dataset": DATASET, "date": f"{day(w['day'][0], '0000')}/to/{day(w['day'][-1], '1800', extra)}",
            "datetype": "init",
            "param": "/".join(PARAMS), "level": "HTGL:2/10;SFC:0", "product": "/".join(PRODUCTS + RAIN),
            "oformat": "netCDF", "nlat": nlat, "slat": slat, "wlon": wlon, "elon": elon}, nodes


def fires(only):
    out = {}
    for path in sorted(WEATHER.glob("*.json")):
        w = json.loads(path.read_text())
        if not only or w["key"] in only:
            out[w["key"]] = w
    return out


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save_state(state):
    CACHE.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=1))


def plan(todo, state):
    lo, hi = check(metadata())
    print(f"dataset {DATASET}: every parameter, level and product asked for is listed, {lo} to {hi}")
    total = 0
    for k, w in todo.items():
        c, nodes = control(w)
        runs = 4 * len(w["day"])
        size = nodes * runs * (4 * len(HOURS) + len(RAIN)) * 4
        total += size
        print(f"{k}  {state.get(k, {}).get('status', 'not asked'):<12} {c['date']}  box {c['wlon']:.2f},{c['slat']:.2f}"
              f" to {c['elon']:.2f},{c['nlat']:.2f}  {nodes:>4} nodes  {runs:>4} runs  ~{size / 1e6:.1f} MB as floats")
    done = sum(1 for k in todo if state.get(k, {}).get("status") == "downloaded")
    print(f"{len(todo)} fires, {done} downloaded, about {total / 1e6:.0f} MB in all if every field is a 4-byte float")
    if todo:
        print("the first control file:", json.dumps(control(next(iter(todo.values())))[0], indent=1))


def step(todo, state, token, limit):
    """One pass: status of open requests, download and purge the finished, submit new ones up to `limit` open."""
    for k, s in state.items():
        if s.get("status") not in OPEN:
            continue
        r = call(f"status/{s['index']}", token)
        if r.get("http_response") is None:
            print(k, s["index"], "->", r["error_messages"])
            continue
        status = str((r.get("data") or r.get("result") or {}).get("status", "")).lower()
        print(k, s["index"], "->", status or r.get("error_messages"))
        listed = []
        if status.startswith("completed"):
            files = call(f"get_req_files/{s['index']}", token)
            if files.get("http_response") is None:
                print(k, "file list got", files["error_messages"], "- the next pass asks again")
                continue
            listed = (files.get("data") or files.get("result") or {}).get("web_files", [])
            if not listed:                      # seen twice in 106 fires: "completed", and nothing to fetch
                print(k, s["index"], "completed with no files: counted as a failure at the archive")
                status = "error"
        if status.startswith("completed"):
            folder = CACHE / k
            folder.mkdir(parents=True, exist_ok=True)
            # Many entries of the list name one archive: each distinct address is fetched once.
            saved = []
            try:
                for url in sorted({f["web_path"] for f in listed}):
                    name = Path(url.split("?")[0]).name
                    assert name.endswith((".tar", ".nc")) and "/" not in name, f"{k}: unexpected result file {url}"
                    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
                    time.sleep(PAUSE)
                    with urllib.request.urlopen(req, timeout=600) as src:
                        (folder / name).write_bytes(src.read())
                    saved.append(name)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                print(k, "download did not finish:", type(e).__name__, "- the next pass tries again")
                continue
            have, asked = set(members(folder)), {MEMBER.search(f["wfile"]).groups() for f in listed}
            if {(f"{run:%Y%m%d%H}", f"{f:03d}") for run, f in have} != asked:
                s.update(status="incomplete", archives=saved, files=len(have), listed=len(asked))
                print(k, "the download holds", len(have), "of", len(asked), "files: left on the server, not purged")
                save_state(state)
                continue
            s.update(status="downloaded", archives=saved, files=len(have),
                     bytes=sum((folder / n).stat().st_size for n in saved),
                     retrieved=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
            save_state(state)                   # the download is kept whatever the purge call does
            s["purged"] = call(f"purge/{s['index']}", token, method="DELETE").get("status") == "ok"
        elif status == "error" or "purge" in status:
            # The archive's own processing failed. It is purged; the archive keeps a purged request for hours as
            # "Set for Purge" and answers an identical request with it, so the next try asks for one day more
            # (`control`). After TRIES failures the fire is set aside as "failed" and the others carry on.
            gone = "purge" in status or call(f"purge/{s['index']}", token, method="DELETE").get("status") == "ok"
            s["failures"] = s.get("failures", 0) + gone
            s["status"] = "error" if gone and s["failures"] < TRIES else "failed" if gone else "submitted"
            print(k, s["index"], "failed at the archive", s["failures"], "time(s):",
                  "purged" if gone else "purge got no answer, asked again next pass")
        elif status:
            s["status"] = "queued" if "queue" in status else "processing" if "process" in status else status
        save_state(state)
    # A request that was downloaded but whose purge call got no answer still counts against the account's limit.
    for k, s in state.items():
        if s.get("status") == "downloaded" and s.get("purged") is False:
            s["purged"] = call(f"purge/{s['index']}", token, method="DELETE").get("status") == "ok"
            save_state(state)
    open_now = sum(1 for s in state.values() if s.get("status") in OPEN or s.get("purged") is False)
    for k, w in todo.items():
        if open_now >= limit:
            break
        if k in state and state[k].get("status") not in ("error",):
            continue
        failures = state.get(k, {}).get("failures", 0)
        body = control(w, extra=failures)[0]
        r = call("submit", token, method="POST", body=body)
        if r.get("http_response") is None:      # no answer: it may or may not have been taken; ask nothing more now
            print(k, "submit got", r["error_messages"])
            break
        index = (r.get("data") or r.get("result") or {}).get("request_id")
        state[k] = ({"index": index, "status": "submitted", "date": body["date"], "failures": failures}
                    if index else {"status": "refused", "message": r.get("error_messages") or r.get("messages")})
        print(k, "submitted as", index if index else state[k])
        save_state(state)
        if not index:
            break                               # do not repeat a refused request for every fire
        open_now += 1


def members(folder):
    """(run, forecast hour) -> the bytes of every result file of one fire, read from the archives in place."""
    out = {}
    for path in sorted(folder.glob("*.tar")):
        with tarfile.open(path) as tar:
            for m in tar:
                hit = MEMBER.search(m.name)
                if m.isfile() and hit:
                    out[dt.datetime.strptime(hit[1], "%Y%m%d%H"), int(hit[2])] = tar.extractfile(m).read()
    for path in sorted(folder.glob("*.nc")):
        hit = MEMBER.search(path.name)
        if hit:
            out[dt.datetime.strptime(hit[1], "%Y%m%d%H"), int(hit[2])] = path.read_bytes()
    return out


def read(raw, run, f):
    """The fields of one result file laid into the THREDDS fetcher's working grid (NaN outside the file's box):
    t (K), rh (%), u, v (m/s), and pr (mm in the 6 hours ending at the valid time) when f % 6 == 0."""
    g, name = thredds, f"gfs.0p25.{run:%Y%m%d%H}.f{f:03d}"
    text = lambda a: b"".join(np.asarray(a).ravel()).decode()  # noqa: E731
    with netcdf_file(io.BytesIO(raw), mmap=False) as nc:
        v = nc.variables
        lat, lon = v["lat"].data.astype(float), v["lon"].data.astype(float) - 360.0
        assert np.allclose(np.diff(lat), -g.STEP) and np.allclose(np.diff(lon), g.STEP), f"{name}: not the 0.25 grid"
        i0, j0 = round((g.NORTH - lat[0]) / g.STEP), round((lon[0] - g.WEST) / g.STEP)
        rows = [(i, i0 + i) for i in range(len(lat)) if 0 <= i0 + i < g.NY]
        cols = [(j, j0 + j) for j in range(len(lon)) if 0 <= j0 + j < g.NX]
        tail = "0" if "time0" in v else ""
        assert text(v[f"ref_date_time{tail}"].data) == f"{run:%Y%m%d%H}", f"{name}: run in the file"
        assert int(v[f"forecast_hour{tail}"].data[0]) == f, f"{name}: forecast hour in the file"

        def lay(key, metres=None):
            var = v[key]
            if metres:
                assert var.level.decode().endswith(f"value: {metres} m"), f"{name}: {key} at {var.level.decode()}"
            values = np.array(var.data[0], dtype=np.float64)
            assert values.shape == (len(lat), len(lon)) and (np.abs(values) < 1e30).all(), f"{name}: {key} has a gap"
            full = np.full((g.NY, g.NX), np.nan)
            full[np.ix_([b for _, b in rows], [b for _, b in cols])] = values[np.ix_([a for a, _ in rows],
                                                                                    [a for a, _ in cols])]
            return full

        out = {"t": lay("TMP_L103", 2), "rh": lay("R_H_L103", 2), "u": lay("U_GRD_L103", 10),
               "v": lay("V_GRD_L103", 10)}
        if f % 6 == 0:
            span = [text(x) for x in v["valid_date_time_range1"].data[0]]
            want = [f"{run + dt.timedelta(hours=h):%Y%m%d%H}" for h in (f - 6, f)]
            assert span == want, f"{name}: rate over {span}"
            out["pr"] = lay("PRATE_L1_Avg_1") * 21600.0
    return out


def files_of(day):
    """lead -> the eight (run, forecast hour) of one fire-day, in the order of the valid times 09 UTC ... 06 UTC."""
    d0 = dt.datetime.combine(day, dt.time(0))
    back = lambda n, first: [(d0 - dt.timedelta(days=n), f) for f in range(first, first + 22, 3)]  # noqa: E731
    return {"lead0": [(d0 + dt.timedelta(hours=h), f) for h in (0, 6, 12, 18) for f in (9, 12)],
            "lead1": back(0, 9), "lead2": back(1, 33), "lead3": back(2, 57)}


def build(todo, state):
    """`forecast/<key>.json` for every downloaded fire, and `forecast/report.md`."""
    OUT.mkdir(parents=True, exist_ok=True)
    built, checks, against = {}, {}, {}
    for k, w in todo.items():
        s = state.get(k, {})
        if s.get("status") != "downloaded":
            continue
        raw, cache = members(CACHE / k), {}
        days = [dt.date.fromisoformat(d) for d in w["day"]]
        first, last = dt.datetime.combine(days[0], dt.time(0)), dt.datetime.combine(days[-1], dt.time(18))
        nodes, wt = thredds.box_weights(w["box_lonlat"])
        values = {lead: {t: [None] * len(days) for t in thredds.TERMS} for lead in LEADS}
        missing = {lead: {} for lead in LEADS}
        for i, d in enumerate(days):
            for lead, files in files_of(d).items():
                parts, gone = [], []
                for run, f in files:
                    if (run, f) in raw:
                        if (run, f) not in cache:
                            cache[run, f] = read(raw[run, f], run, f)
                        parts.append(cache[run, f])
                    else:
                        parts.append(None)
                        if first <= run <= last:
                            gone.append(f"gfs.0p25.{run:%Y%m%d%H}.f{f:03d}")
                for term, field in thredds.daily(parts).items():
                    if field is not None:
                        value = float(field.ravel()[nodes] @ wt)
                        assert math.isfinite(value), f"{k} {d} {lead} {term}: the result's box does not hold the fire"
                        values[lead][term][i] = round(value, 3)
                if gone:
                    missing[lead][w["day"][i]] = gone
        out = {"format_version": 2, "key": k, "box_lonlat": w["box_lonlat"], "day": w["day"], **values,
               "units": thredds.UNITS, "daily_definition": thredds.DEFINITION, "leads": LEAD_TEXT,
               "day_definition": ("day D uses the eight valid times 09, 12, 15, 18, 21 UTC on D and 00, 03, 06 UTC "
                                  "on D+1 (gridMET's day D is about 07 UTC on D to 07 UTC on D+1); pr covers 06 UTC "
                                  "on D to 06 UTC on D+1"),
               "n_nodes": len(nodes), "missing": missing,
               "notes": ("A value is null when a file it needs is not in the result. `missing` lists such files "
                         "(lead -> day -> files) when their run is inside the request's range; lead2 of the first "
                         "day and lead3 of the first two days are null because their runs are before it. The box "
                         "mean is the mean of the field interpolated bilinearly to 8 x 8 points of box_lonlat; no "
                         "land mask. tmmx is in kelvin and comes from instantaneous 3-hourly values."),
               "model": "NCEP GFS, operational runs, 0.25 degree; 3-hourly forecast hours",
               "grid": {"step_deg": thredds.STEP, "nodes": "multiples of 0.25 degrees in latitude and longitude"},
               "source": ("NCAR GDEX d084001 (doi:10.5065/D65D8PWK), batch subset service https://gdex.ucar.edu/api, "
                          f"one request per fire (run times {s.get('date', 'as in the state file')}); written by "
                          "scripts/fetch_feds_fires_forecast_subset.py"),
               "retrieved": s.get("retrieved")}
        (OUT / f"{k}.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
        built[k] = out
        checks[k] = {(a, b, t): thredds.pair(out[a][t], (w if b == "gridMET" else out[b])[t])
                     for a, b in (("lead0", "gridMET"), ("lead1", "gridMET"), ("lead1", "lead0"), ("lead2", "lead0"),
                                  ("lead3", "lead0")) for t in thredds.TERMS}
        pilot = OUT / "thredds_pilot" / f"{k}.json"
        if pilot.exists():
            p = json.loads(pilot.read_text())
            both = [(a, b) for lead in ("lead1", "lead2") for t in thredds.TERMS
                    for a, b in zip(out[lead][t], p[lead][t]) if a is not None and b is not None]
            against[k] = (len(both), max(abs(a - b) for a, b in both))
    fire_days = sum(len(o["day"]) for o in built.values())
    lines = [f"# Archived GFS forecasts for the FEDS fire set through the subset service (DS-044): {len(built)} of "
             f"{len(todo)} fires, {fire_days} fire-days", "",
             "Built by `scripts/fetch_feds_fires_forecast_subset.py --build`; definitions in that script and in each "
             "fire's file.", "",
             "## Coverage", "", "| Lead | Fire-days with every term | Fire-days with a file missing inside the range |",
             "|---|---|---|"]
    for lead in LEADS:
        full = sum(all(o[lead][t][i] is not None for t in thredds.TERMS) for o in built.values()
                   for i in range(len(o["day"])))
        lines.append(f"| {lead} | {full} of {fire_days} | {sum(len(o['missing'][lead]) for o in built.values())} |")
    lines += ["", "## How the series differ", "",
              "Median over fires of the within-fire correlation (fires with at least 5 days), and the mean over "
              "fires of the mean difference (first minus second).", "",
              "| Comparison | " + " | ".join(f"{t} ({thredds.UNITS[t]})" for t in thredds.TERMS) + " |",
              "|---|" + "---|" * len(thredds.TERMS)]
    for a, b in (("lead0", "gridMET"), ("lead1", "gridMET"), ("lead1", "lead0"), ("lead2", "lead0"),
                 ("lead3", "lead0")):
        cells = []
        for t in thredds.TERMS:
            got = [c[a, b, t] for c in checks.values() if c[a, b, t][2]]
            rs = [r for r, _, _ in got if r is not None]
            cells.append(f"r {np.median(rs):.2f}, {np.mean([m for _, m, _ in got]):+.2f}" if rs else "-")
        lines.append(f"| {a} against {b} | " + " | ".join(cells) + " |")
    if against:
        lines += ["", "## Against the THREDDS pilot", "",
                  "`lead1` and `lead2` of the same fire built from the THREDDS responses (`forecast/thredds_pilot/`): "
                  "values on both sides, and the largest absolute difference over all terms.", "",
                  "| Fire | Values compared | Largest difference |", "|---|---|---|"]
        lines += [f"| {k} | {n} | {worst:.3f} |" for k, (n, worst) in against.items()]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true", help="check the request against the metadata and list it; no token")
    ap.add_argument("--step", action="store_true", help="one pass of status, download, submit; needs GDEX_TOKEN")
    ap.add_argument("--build", action="store_true", help="read the downloaded results into forecast/<key>.json")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires")
    ap.add_argument("--open", type=int, default=4, choices=range(1, 9), help="requests open at a time (default 4)")
    args = ap.parse_args()
    todo, state = fires(args.only), load_state()
    if args.step:
        token = os.environ.get("GDEX_TOKEN")
        if not token:
            sys.exit("GDEX_TOKEN is not set: sign in at https://gdex.ucar.edu and copy the API token from the profile")
        step(todo, state, token, args.open)
    elif args.build:
        build(todo, state)
    else:
        plan(todo, state)


if __name__ == "__main__":
    main()
