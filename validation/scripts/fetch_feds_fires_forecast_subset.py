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
    date      the fire's first day 00 UTC to its last day 00 UTC, `datetype=init` (the range also brings the 06, 12
              and 18 UTC runs: the service takes a range of run times, not a list)
    param     TMP, R H at 2 m; U GRD, V GRD at 10 m; PRATE at the surface
    product   "9-hour Forecast" ... "78-hour Forecast" every 3 hours, and for the rain the twelve
              "6-hour Average (initial+h-6 to initial+h)" with h = 12, 18, ..., 78
    box       the 0.25 degree nodes around the fire's `box_lonlat` with one node of margin
    oformat   netCDF

106 requests of a few hundred kilobytes each replace about 24,000 calls. Checked without a token (`--plan`): every
product and level named here is in the dataset's metadata for the whole of 2015-2026.

Not yet done, and why: reading the result files into `forecast/<key>.json`. The layout of a subset result (file
names, variable names, how the four runs a day are laid out) is only known from a real result. `--step` therefore
stops at the downloaded files; the first fire's files are to be read by hand and the reader written then. The
`level` line with two level types in one request ("HTGL:2/10;SFC:0") is written as the template suggests and is
likewise confirmed only by the first request.

State: `data/feds_fires/cache/forecast_subset/requests.json` (fire -> request index, status, files) and
`<key>/` with the downloaded files. A re-run continues from it.

Usage:
    validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --plan           # no request
    GDEX_TOKEN=... validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --step --only KEY
    GDEX_TOKEN=... validation/.venv/bin/python validation/scripts/fetch_feds_fires_forecast_subset.py --step

`--step` makes one pass: ask the status of open requests, download and purge the finished ones, submit new ones up
to `--open` (default 4, at most 8). Run it again every 10 to 30 minutes until `--plan` shows nothing left.
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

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


def control(w):
    """The control file of one fire, and the number of grid nodes in its box."""
    west, south, east, north = w["box_lonlat"]
    q = lambda x, f: f(x * 4) / 4  # noqa: E731
    wlon, slat, elon, nlat = q(west, math.floor) - 0.25, q(south, math.floor) - 0.25, q(east, math.ceil) + 0.25, \
        q(north, math.ceil) + 0.25
    day = lambda s: dt.date.fromisoformat(s).strftime("%Y%m%d") + "0000"  # noqa: E731
    nodes = round((elon - wlon) * 4 + 1) * round((nlat - slat) * 4 + 1)
    return {"dataset": DATASET, "date": f"{day(w['day'][0])}/to/{day(w['day'][-1])}", "datetype": "init",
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
        runs = 4 * (len(w["day"]) - 1) + 1
        size = nodes * runs * (4 * len(HOURS) + len(RAIN)) * 4
        total += size
        print(f"{k}  {state.get(k, {}).get('status', 'not asked'):<12} {c['date']}  box {c['wlon']:.2f},{c['slat']:.2f} "
              f"to {c['elon']:.2f},{c['nlat']:.2f}  {nodes:>4} nodes  {runs:>4} runs  ~{size / 1e6:.1f} MB as floats")
    done = sum(1 for k in todo if state.get(k, {}).get("status") == "downloaded")
    print(f"{len(todo)} fires, {done} downloaded, about {total / 1e6:.0f} MB in all if every field is a 4-byte float")
    if todo:
        print("the first control file:", json.dumps(control(next(iter(todo.values())))[0], indent=1))


def step(todo, state, token, limit):
    """One pass: status of open requests, download and purge the finished, submit new ones up to `limit` open."""
    for k, s in state.items():
        if s.get("status") not in ("submitted", "queued", "processing"):
            continue
        r = call(f"status/{s['index']}", token)
        status = str((r.get("data") or r.get("result") or {}).get("status", "")).lower()
        print(k, s["index"], "->", status or r.get("error_messages"))
        if status.startswith("completed"):
            files = call(f"get_req_files/{s['index']}", token)
            listed = (files.get("data") or files.get("result") or {}).get("web_files", [])
            folder = CACHE / k
            folder.mkdir(parents=True, exist_ok=True)
            for f in listed:
                req = urllib.request.Request(f["web_path"], headers={"User-Agent": AGENT})
                time.sleep(PAUSE)
                with urllib.request.urlopen(req, timeout=600) as src:
                    (folder / f["wfile"]).write_bytes(src.read())
            s.update(status="downloaded", files=[f["wfile"] for f in listed],
                     retrieved=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
            call(f"purge/{s['index']}", token, method="DELETE")
        elif status:
            s["status"] = "processing" if "process" in status else "queued" if "queue" in status else status
        save_state(state)
    open_now = sum(1 for s in state.values() if s.get("status") in ("submitted", "queued", "processing"))
    for k, w in todo.items():
        if open_now >= limit:
            break
        if k in state and state[k].get("status") not in ("error",):
            continue
        r = call("submit", token, method="POST", body=control(w)[0])
        index = (r.get("data") or r.get("result") or {}).get("request_id")
        state[k] = ({"index": index, "status": "submitted"} if index
                    else {"status": "error", "message": r.get("error_messages") or r.get("messages")})
        print(k, "submitted as", index if index else state[k])
        save_state(state)
        if not index:
            break                               # do not repeat a refused request for every fire
        open_now += 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true", help="check the request against the metadata and list it; no token")
    ap.add_argument("--step", action="store_true", help="one pass of status, download, submit; needs GDEX_TOKEN")
    ap.add_argument("--only", nargs="+", metavar="KEY", help="only these fires")
    ap.add_argument("--open", type=int, default=4, choices=range(1, 9), help="requests open at a time (default 4)")
    args = ap.parse_args()
    todo, state = fires(args.only), load_state()
    if args.step:
        token = os.environ.get("GDEX_TOKEN")
        if not token:
            sys.exit("GDEX_TOKEN is not set: sign in at https://gdex.ucar.edu and copy the API token from the profile")
        step(todo, state, token, args.open)
    else:
        plan(todo, state)


if __name__ == "__main__":
    main()
