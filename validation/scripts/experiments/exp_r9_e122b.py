#!/usr/bin/env python
"""E125 (Round 9, DS-063): the weather rate fed with what is on hand at issue. TEST_PLAN v3.64.

E122 gave the model's spread rate the window's own weather: a bound. Here the same switch (gain a gene on [0, 3])
is fed twice more:

  `gfs`     E115's anomaly form: for a window on day D forecast j days ahead, the gridMET day before issue plus the
            change the GFS run on hand at issue expects (its j-day forecast for D minus its short-lead value for
            the day before issue); the night-before weather where a GFS value is missing
  `night`   the gridMET day before issue, at every lead: no forecast at all

The run itself steps a window under the one-day-ahead value; the lead forks under the two- and three-day ones.
The index's coefficients are E122's (window's own weather, training fires, out of fold).

Usage: python exp_r9_e122b.py --build | --scan | --promote | --score SET | --table SET     (SET: scan, test)
Writes: data/scenario_variants/feds125_t12/<fire>/rate_{gfs,night}.json, results/experiments/exp125_*.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e122 as e122  # noqa: E402

e73, e115, c, r9 = e122.e73, e122.e115, e122.c, e122.r9
VARIANT = e122.VARIANT
GFS = ("vpd", "vs", "rmin", "tmmx", "pr")
assert GFS == e122.TERMS
e122.ARMS = {"gfs": {"SMC_RATE_INDEX": "rate_gfs.json", "SMC_RATE_GAIN_MAX": "3"},
             "night": {"SMC_RATE_INDEX": "rate_night.json", "SMC_RATE_GAIN_MAX": "3"}}
e122.BATCH = {"scan": "exp125_rate_forecast_scan.json", "test": "exp125_rate_forecast.json"}
OWN = {"scan": "exp122_weather_rate_scan", "test": "exp122_weather_rate"}


def coefficients():
    """E122's fits: for a training fire the fit that leaves its fold out, else the fit on all 47."""
    index, train, _, _ = e122.fires()
    wins = {k: e122.windows(VARIANT, k, k) for k in train}
    rows = lambda keys: [(k, x, a) for k in keys for x, a in wins[k] if x is not None and a is not None]  # noqa: E731
    coef = {k: e122.fit(rows(train)) for k in index}
    for fold in range(5):
        held = [k for i, k in enumerate(train) if i % 5 == fold]
        part = e122.fit(rows([k for k in train if k not in held]))
        coef.update({k: part for k in held})
    return index, coef


def build():
    index, coef = coefficients()
    fallback = total = 0
    worst = 0.0
    for k in index:
        root = c.VARIANTS / VARIANT / k
        sc = json.loads((root / "scenario.json").read_text())
        wx = json.loads((e73.DATA / "weather" / f"{k}.json").read_text())
        f = json.loads((e115.FORECAST / f"{k}.json").read_text())
        assert f["day"] == wx["day"], k
        day_of = {d: i for i, d in enumerate(wx["day"])}
        t0 = dt.datetime.fromisoformat(sc["t0_utc"].replace("Z", "+00:00"))
        own = json.loads((root / e122.FILE).read_text())["lead1"]
        out = {"gfs": {}, "night": {}}
        for j in (1, 2, 3):
            zs = {"gfs": [], "night": []}
            for n, w in enumerate(sc["wind"]):
                i = day_of.get((t0 + dt.timedelta(hours=w["hours"] - 7.0)).strftime("%Y-%m-%d"))
                b = None if i is None or i - j < 0 else i - j          # the gridMET day before issue
                if b is None:
                    for arm in zs:
                        zs[arm].append(0.0)
                    continue
                before = [float(wx[t][b]) for t in GFS]
                got, ref = [f[f"lead{j}"][t][i] for t in GFS], [f["lead0"][t][b] for t in GFS]
                total += 1
                if any(v is None for v in (*got, *ref)):
                    fallback += 1
                    anom = list(before)
                else:
                    anom = [p + g - r for p, g, r in zip(before, got, ref)]
                    anom[GFS.index("pr")] = max(anom[GFS.index("pr")], 0.0)
                    anom[GFS.index("rmin")] = min(max(anom[GFS.index("rmin")], 0.0), 100.0)
                for arm, x in (("gfs", anom), ("night", before)):
                    x = list(x)
                    x[-1] = float(np.log1p(x[-1]))
                    zs[arm].append(round(e122.index_of(x, coef[k]), 4))
                if j == 1:                                         # the check: the own-weather file from the same code
                    x = [float(wx[t][i]) for t in GFS]
                    x[-1] = float(np.log1p(x[-1]))
                    worst = max(worst, abs(round(e122.index_of(x, coef[k]), 4) - own[n]))
            for arm in zs:
                out[arm][f"lead{j}"] = zs[arm]
        for arm, leads in out.items():
            (root / f"rate_{arm}.json").write_text(json.dumps(
                {"what": f"E125: weather rate index per wind window as forecast one to three days ahead ({arm})",
                 "terms": GFS, **leads}))
    print(f"wrote rate_gfs.json and rate_night.json for {len(index)} fires; window-leads {total}, of which the GFS "
          f"form fell back to the night before for {fallback}; own-weather index rebuilt here against E122's file, "
          f"largest difference {worst:.1e}")
    # how well each input tracks the window's own index (training fires)
    _, train, _, _ = e122.fires()
    for arm in ("gfs", "night"):
        for j in (1, 2, 3):
            a, b = [], []
            for k in train:
                root = c.VARIANTS / VARIANT / k
                a += json.loads((root / e122.FILE).read_text())["lead1"][j:]
                b += json.loads((root / f"rate_{arm}.json").read_text())[f"lead{j}"][j:]
            print(f"  {arm}, {j} day(s) ahead: correlation with the window's own index {np.corrcoef(a, b)[0, 1]:+.2f}")


def link_own():
    """The own-weather arm's reports beside these, so one scoring pass reads all three."""
    for which, src in OWN.items():
        dst = c.EXP / e122.BATCH[which].replace(".json", "")
        dst.mkdir(exist_ok=True)
        for p in (c.EXP / src).glob("*_gene_seed*.json"):
            link = dst / p.name.replace("_gene_", "_own_")
            if not link.exists():
                link.symlink_to(p)


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--build", action="store_true", help="write the two rate files and print how they track the bound")
    p.add_argument("--scan", action="store_true", help="both arms on the training fires (their tables)")
    p.add_argument("--promote", action="store_true", help="both arms on the fires of 2020-2021")
    p.add_argument("--score", choices=("scan", "test"))
    p.add_argument("--table", choices=("scan", "test"))
    args = p.parse_args()
    if args.build:
        build()
    elif args.scan or args.promote:
        which = "scan" if args.scan else "test"
        js = [j for arm in e122.ARMS for j in e122.jobs(which, arm)]
        c.dry_run(js, e122.BATCH[which]) if args.dry_run else c.run_all(js, e122.BATCH[which], workers=args.workers)
    elif args.score:
        link_own()
        e122.tables(e122.score(args.score, ["own", "gfs", "night"]))
    elif args.table:
        e122.tables(json.loads((c.EXP / e122.BATCH[args.table].replace(".json", "_scores.json")).read_text()))
