#!/usr/bin/env python
"""How many fires of the FEDS set have mapped daily perimeters in the NIFC archive (a second truth; survey only).

Why. Both truths in hand come from satellite active-fire detections: FEDS from VIIRS 375 m, and the six-fire pack
from MODIS and VIIRS detections interpolated to daily perimeters (Cheng et al. 2022, doi:10.3390/rs14133228, after
Scaduto et al. 2020). A truth made another way would say whether a result holds for the fire or only for the
detections. The public candidate for 2016-2019 is the incident perimeters that fire teams filed each day, many of
them from night-time infrared flights: NIFC Open Data, "Historic Perimeters <year>" (the GeoMAC archive), one layer
per year, every filed perimeter a record with `perimeterdatetime`, `mapmethod` and `gisacres`. No login.

    https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/Historic_Geomac_Perimeters_<2016|2017|2018>
    https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/Historic_GeoMAC_Perimeters_2019
        /FeatureServer/0/query?geometry=<west,south,east,north>&inSR=4326&spatialRel=esriSpatialRelIntersects
        &where=fireyear=<year>&outFields=...&returnGeometry=false&f=json

This script asks only for attributes (no shapes): one request per fire of 2016-2019 with a weather file (the 106
sampled fires), for every record whose perimeter touches the fire's `box_lonlat`. Records are grouped by
`uniquefireidentifier`. The incident taken as the fire's is the one with the most mapped days inside the FEDS
fire's own span of dates (first to last label, with two days of slack); its largest `gisacres` is printed beside
the FEDS final area so a wrong match shows.

Per fire it reports: the incident, records, distinct mapped days inside the span, how many of those days have an
infrared record (`mapmethod` holding "Infrared" or "IR"), and the areas. Nothing is scored here. The archive says
of itself that a record is "not the final or official perimeter for any incident" and it has no accuracy
assessment: mixed methods (infrared image, GPS, hand sketch) and irregular filing times are the known risks.

Writes `data/feds_fires/perimeters_survey.json`; responses are kept under `data/feds_fires/cache/nifc_survey/`.

Usage:
    validation/.venv/bin/python validation/scripts/survey_nifc_perimeters.py
"""
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRES = ROOT / "data" / "feds_fires"
CACHE = FIRES / "cache" / "nifc_survey"
BASE = "https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services"
LAYER = {2016: "Historic_Geomac_Perimeters_2016", 2017: "Historic_Geomac_Perimeters_2017",
         2018: "Historic_Geomac_Perimeters_2018", 2019: "Historic_GeoMAC_Perimeters_2019"}
FIELDS = "incidentname,uniquefireidentifier,mapmethod,perimeterdatetime,gisacres,agency,state"
AGENT = "python-geodata-client/1.0"
SLACK = dt.timedelta(days=2)
ACRES_PER_KM2 = 247.105


def records(key, year, box):
    """Every record of the year's layer whose perimeter touches the box: attributes only, cached."""
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    out, offset = [], 0
    while True:
        q = {"geometry": ",".join(f"{x:.4f}" for x in box), "geometryType": "esriGeometryEnvelope", "inSR": "4326",
             "spatialRel": "esriSpatialRelIntersects", "where": f"fireyear={year}", "outFields": FIELDS,
             "returnGeometry": "false", "resultOffset": offset, "f": "json"}
        url = f"{BASE}/{LAYER[year]}/FeatureServer/0/query?{urllib.parse.urlencode(q)}"
        time.sleep(1.0)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
            page = json.loads(r.read())
        assert "error" not in page, (key, page["error"])
        out += [f["attributes"] for f in page["features"]]
        if not page.get("exceededTransferLimit"):
            break
        offset = len(out)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    return out


def main():
    index = {f["key"]: f for f in json.loads((FIRES / "index.json").read_text())["fires"]}
    rows = []
    for path in sorted((FIRES / "weather").glob("*.json")):
        w = json.loads(path.read_text())
        fire = index[w["key"]]
        if fire["year"] not in LAYER:
            continue
        first, last = (dt.datetime.fromisoformat(fire[k]) for k in ("first_label", "last_label"))
        groups = defaultdict(list)
        for a in records(w["key"], fire["year"], w["box_lonlat"]):
            if a["perimeterdatetime"] is not None:
                when = dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=a["perimeterdatetime"])
                groups[a["uniquefireidentifier"] or a["incidentname"]].append((when, a))
        best = None
        for ident, recs in groups.items():
            inside = [(t, a) for t, a in recs if first - SLACK <= t <= last + SLACK]
            days = {t.date() for t, _ in inside}
            if best is None or len(days) > len(best["days"]):
                infrared = {t.date() for t, a in inside
                            if any(s in (a["mapmethod"] or "") for s in ("Infrared", "IR"))}
                best = {"incident": ident, "name": recs[0][1]["incidentname"], "records": len(recs), "days": days,
                        "infrared_days": len(infrared), "methods": Counter(a["mapmethod"] for _, a in inside),
                        "km2": max((a["gisacres"] or 0.0) for _, a in recs) / ACRES_PER_KM2}
        row = {"key": w["key"], "feds_km2": fire["final_km2"], "feds_days": (last - first).days + 1,
               "incidents_touching_box": len(groups)}
        if best:
            row.update({**best, "days": len(best["days"]), "methods": dict(best["methods"])})
        rows.append(row)
        print(f"{row['key']}  FEDS {row['feds_km2']:>7.1f} km2 {row['feds_days']:>3} d  |  "
              + (f"{best['name'][:24]:<24} {row['km2']:>7.1f} km2  {row['days']:>3} mapped days, "
                 f"{row['infrared_days']:>3} infrared  ({row['records']} records)" if best else "no record"))
    (FIRES / "perimeters_survey.json").write_text(json.dumps(rows, indent=1, default=str) + "\n")
    got = [r for r in rows if r.get("days")]
    area_ok = [r for r in got if 0.5 <= r["km2"] / r["feds_km2"] <= 2.0]
    print(f"\n{len(rows)} fires of 2016-2019; {len(got)} with a mapped day inside the FEDS span; "
          f"{len(area_ok)} of those with a final area within a factor 2 of FEDS")
    for least in (3, 5, 8, 12):
        print(f"  at least {least:>2} mapped days: {sum(r['days'] >= least for r in area_ok):>2} fires; "
              f"at least {least:>2} infrared days: {sum(r['infrared_days'] >= least for r in area_ok):>2}")


if __name__ == "__main__":
    main()
