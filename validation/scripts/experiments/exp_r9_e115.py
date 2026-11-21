#!/usr/bin/env python
"""E115 (Round 9, DS-044): what a real weather forecast keeps of the weather bound. TEST_PLAN v3.56.

E106: given the window's own weather (gridMET, an analysis: an upper bound on any weather forecast) the mean of
the fitted amount forecast and yesterday's share gains +0.023, +0.029, +0.032 on unseen FEDS fires against +0.011,
+0.013, +0.018 without. Here the window's weather is the archived GFS forecast that was on hand at the time of
issue (`data/feds_fires/forecast/<key>.json`, built by `fetch_feds_fires_forecast_subset.py`).

E106's pipeline, forecasts and arms. For a forecast issued on day w whose window covers days w .. w+n-1 (n is the
days ahead, 1 to 3), day w+j is read from the 00 UTC run of day w: `lead1` at day w, `lead2` at day w+1, `lead3` at
day w+2. That run is complete about four hours before the earliest issue time (the night pass, 08 to 11 UTC). GFS
gives five of the seven terms (vpd, vs, rmin, tmmx, pr); erc and fm100 are kept at the night before's values in
every forecast form. A window longer than three days (gaps between the pack's observations) has no forecast in the
files and is dropped.

Three forms of the forecast-fed class fit (E100's logistic fit; the bound arm's inputs with the window's weather
replaced):

  raw          the window's days are the GFS values; the fit is trained on such inputs
  anomaly      a window day is the night before's gridMET value plus GFS's change from its own value for the night
               before's day (`lead0` at day w-1: the shortest forecast hours of that day's runs, all issued before
               the issue time); the fit is trained on such inputs
  bound-fit    the anomaly inputs put through the fit trained on the window's own weather (no forecast needed for
               training)

Each gives an amount forecast and its mean with yesterday's share. A forecast with a missing GFS value is dropped
from every arm, so all arms are scored on the same forecasts; fires without a forecast file are listed.

Scored on the FEDS fires of 2020-2021 (the gate), on the pack at 120 m (reported: E118 found the pack's masks carry
the model's lead there), and on the second record (E114's runs and regular forecasts of `second125_t12`: tables and
fits from its fires of 2017-2019, scored on those of 2020-2021; reported).

Usage: python exp_r9_e115.py --inputs | --scan | (no flag, with --promote FORM or none) | --table
Writes: results/experiments/exp115_gfs_scan.json, exp115_gfs.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e104 as e104  # noqa: E402
import exp_r9_e114 as e114  # noqa: E402  (sets e104.MEAN and adds the mean's two arms)
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT, SCAN = "exp115_gfs.json", "exp115_gfs_scan.json"
FORECAST = e73.DATA / "forecast"
GFS = ("vpd", "vs", "rmin", "tmmx", "pr")       # the terms GFS gives; erc and fm100 are persisted
FORMS = ("raw", "anomaly", "boundfit")
NAME = {"raw": "raw", "anomaly": "anomaly", "boundfit": "anomaly through the bound's fit"}
LEADS = 3                                       # the files hold `lead1` to `lead3`
HIST = 7                                        # E100: history terms before the weather in a predictor row
BOOT = 10000                                    # resamples of the fires for the share of the bound kept
MARGIN, BAR_GAIN, BAR_SHARE = 0.005, 0.003, 0.6  # E106's bars
e104.PERFECT = True
e104.ARMS = (*e104.ARMS, "amount_perfect", "mean_perfect")
assert e104.MEAN and len(set(e104.ARMS)) == len(e104.ARMS) and "mean" in e104.ARMS
BASE = ("model", "amount", "yesterday", "mean", "amount_perfect", "mean_perfect")


def attach(rows, key):
    """Add the forecast inputs to one fire's forecasts (`raw`, `anomaly`), None where a GFS value is missing.
    Returns False if the fire has no forecast file."""
    path = FORECAST / f"{key}.json"
    if not path.exists():
        return False
    f = json.loads(path.read_text())
    wx = json.loads((e73.DATA / "weather" / f"{key}.json").read_text())
    assert f["day"] == wx["day"], key
    for x in rows:
        hist, before = x["night"][:HIST], x["night"][HIST:HIST + len(e73.WX)]
        w, n = x["w"], x["days"]
        assert before == [wx[k][w - 1] for k in e73.WX], (key, w)
        x["raw"] = x["anomaly"] = None
        if n > LEADS:
            continue
        got = {k: [f[f"lead{j + 1}"][k][w + j] for j in range(n)] for k in GFS}
        ref = {k: f["lead0"][k][w - 1] for k in GFS}
        if any(v is None for k in GFS for v in (*got[k], ref[k])):
            continue
        raw, anom = [], []
        for j in range(n):
            r, a = list(before), list(before)
            for i, k in enumerate(e73.WX):
                if k in GFS:
                    r[i] = got[k][j]
                    a[i] = before[i] + got[k][j] - ref[k]
                    if k == "pr":
                        a[i] = max(a[i], 0.0)
                    elif k == "rmin":
                        a[i] = min(max(a[i], 0.0), 100.0)
            raw.append(r)
            anom.append(a)
        x["raw"], x["anomaly"] = (
            [*hist, *np.mean(np.array(days, float), 0), *[p - q for p, q in zip(days[0], before)]]
            for days in (raw, anom))
    return True


def load():
    data, train, test, camp = e100.load_feds()
    have = {k: attach(data[k], k) for k in data}
    pack = {}
    for f in e95.FIRES:
        rows = e100.forecasts("pack120", f, camp[f], lambda s, f=f: e95.report(120, "amount", f, s))
        have[f"pack:{f}"] = attach(rows, camp[f])
        pack[f] = rows
    return data, train, test, pack, have


def load_second():
    """E114's regular forecasts of the second record with the forecast inputs: rows by fire, and the training and
    test fires (not campaign fires)."""
    fires = {f["key"]: f for f in e114.index()}
    rows = {}
    for k in fires:
        obs = json.loads((c.VARIANTS / e114.VARIANT / k / "truth.json").read_text())["observed_at"]
        report = lambda s, k=k: e114.RUNS / f"{k}_lead3_seed{s}.json"  # noqa: E731
        rows[k] = e114.regular(e100.forecasts(e114.VARIANT, k, k, report), obs)
        assert attach(rows[k], k), k

    def keys(years):
        return sorted(k for k, f in fires.items() if f["year"] in years and not f["campaign_name"])

    return rows, keys(e88.TRAIN_YEARS), keys(e73.TEST_YEARS)


def usable(rows):
    return [x for x in rows if x.get("raw") is not None]


def swap(rows, feat):
    """The same forecasts with the bound arm's inputs replaced by `feat`."""
    return [{**x, "perfect": x[feat]} for x in rows]


def fit_score(train, test):
    """E106's arms on `test`, and for each form the amount forecast and its mean with yesterday's share."""
    out = e104.fit_score(train, test)
    for form, (tr, te) in {"raw": ("raw", "raw"), "anomaly": ("anomaly", "anomaly"),
                           "boundfit": ("perfect", "anomaly")}.items():
        got = e104.fit_score(swap(train, tr), swap(test, te))
        for fire, leads in got.items():
            for lead, by in leads.items():
                for half, v in by.items():
                    out[fire][lead][half][f"amount_{form}"] = v["amount_perfect"]
                    out[fire][lead][half][f"mean_{form}"] = v["mean_perfect"]
    want = {"forecasts", "distance", "true", *BASE, *[f"{a}_{f}" for f in FORMS for a in ("amount", "mean")]}
    return {f: {lead: {h: {a: v for a, v in x.items() if a in want} for h, x in by.items()}
                for lead, by in leads.items()} for f, leads in out.items()}


def inputs():
    """Before the plan: how many forecasts have inputs, and how the inputs differ from the window's own weather on
    the training fires. No table, no score."""
    data, train, test, pack, have = load()
    for label, keys in (("training fires (2017-2019)", train), ("test fires (2020-2021)", test)):
        rows = [x for k in keys for x in data[k]]
        print(f"{label}: {sum(have[k] for k in keys)} of {len(keys)} with a forecast file; "
              f"{len(usable(rows))} of {len(rows)} forecasts with every GFS value")
    for f, rows in pack.items():
        print(f"pack {r9.name(f)}: file {have[f'pack:{f}']}, {len(usable(rows))} of {len(rows)} forecasts")
    rows = usable([x for k in train for x in data[k]])
    n = len(e73.WX)
    print(f"\ntraining fires, {len(rows)} forecasts: correlation with the window's own weather (window mean | change "
          f"from the night before), and mean difference of the window mean")
    for i, k in enumerate(e73.WX):
        if k not in GFS:
            continue
        own = np.array([x["perfect"] for x in rows], float)
        cells = []
        for form in ("raw", "anomaly"):
            v = np.array([x[form] for x in rows], float)
            cells.append(f"{form}: r {np.corrcoef(own[:, HIST + i], v[:, HIST + i])[0, 1]:.2f} | "
                         f"{np.corrcoef(own[:, HIST + n + i], v[:, HIST + n + i])[0, 1]:.2f}, "
                         f"{np.mean(v[:, HIST + i] - own[:, HIST + i]):+.2f}")
        persist = np.array([x["night"] for x in rows], float)
        cells.append(f"night before: r {np.corrcoef(own[:, HIST + i], persist[:, HIST + i])[0, 1]:.2f}")
        print(f"  {k:<5} " + "; ".join(cells))


def run(scan=False, promote=None):
    data, train, test, pack, have = load()
    rows = lambda keys: usable([x for k in keys for x in data[k]])  # noqa: E731
    missing = sorted(k for k, ok in have.items() if not ok)
    if scan:
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(fit_score(rows([k for k in train if k not in held]), rows(held)))
        res = {"scan": scores, "train_fires": len(train), "train_forecasts": len(rows(train)), "no_file": missing}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    second, train2, test2 = load_second()
    rows2 = lambda keys: usable([x for k in keys for x in second[k]])  # noqa: E731
    res = {"pack": fit_score(rows(train), usable([x for f in e95.FIRES for x in pack[f]])),
           "feds": fit_score(rows(train), rows(test)), "second": fit_score(rows2(train2), rows2(test2)),
           "promoted": promote, "train_fires": len(train), "train_forecasts": len(rows(train)),
           "second_train_fires": len(train2), "second_train_forecasts": len(rows2(train2)), "no_file": missing}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def many(scores, title, arms, ref="distance"):
    print(f"\n{title}\n")
    print("| Ahead | Fires | " + " | ".join(arms) + " |")
    print("|---|---|" + "---|" * len(arms))
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        cells = []
        for a in arms:
            g = np.array([r[a] - r[ref] for r in rows])
            q = np.percentile(g, [25, 50, 75])
            cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()}")
        print(f"| {lead} | {len(rows)} | " + " | ".join(cells) + " |")


def kept(scores, form, lead=3):
    rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
    d = np.array([r[f"mean_{form}"] - r["mean"] for r in rows])
    bound = np.array([r["mean_perfect"] - r["mean"] for r in rows])
    return d, bound


def tables(res):
    amounts = ("amount", *[f"amount_{f}" for f in FORMS], "amount_perfect")
    means = ("mean", *[f"mean_{f}" for f in FORMS], "mean_perfect")
    if res.get("no_file"):
        print("no forecast file:", ", ".join(res["no_file"]))
    if "scan" in res:
        s = res["scan"]
        print(f"Five-fold by fire inside {res['train_fires']} training fires ({res['train_forecasts']} forecasts).")
        many(s, "Gain over the distance table: median (quartiles), fires above", (*amounts, *means))
        many(s, "Gain over the mean of the two (E105)", means[1:], ref="mean")
        best = None
        for form in FORMS:
            d, bound = kept(s, form)
            ok = np.median(d) >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE
            print(f"{NAME[form]}: over the mean at three ahead, median {np.median(d):+.4f}, above on "
                  f"{(d > 0).mean():.0%} of {len(d)} fires; the bound {np.median(bound):+.4f} -> "
                  f"{'clears the bar' if ok else 'does not'}")
            if ok and (best is None or np.median(d) > best[1]):
                best = (form, float(np.median(d)))
        print(f"promoted: {best[0] if best else 'none'}")
        return
    form = res["promoted"]
    print(f"\nTables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts). Promoted by "
          f"the scan: {NAME[form] if form else 'none'}.")
    show = ("model", "mean", *([f"mean_{form}"] if form else []), "mean_perfect")
    print("\nThe pack at 120 m: gain over the distance table\n")
    print("| Fire | Ahead | Forecasts | " + " | ".join(show) + " |")
    print("|---|---|---|" + "---|" * len(show))
    for f in e95.FIRES:
        for lead in r9.LEADS:
            v = res["pack"].get(f, {}).get(str(lead))
            if v:
                print(f"| {r9.name(f)} | {lead} | {v['all']['forecasts']} | " + " | ".join(
                    f"{v['all'][a] - v['all']['distance']:+.3f}" for a in show) + " |")
    many(res["feds"], "The FEDS fires of 2020-2021: gain over the distance table, median (quartiles), fires above",
         (*amounts, *means))
    many(res["feds"], "The FEDS fires of 2020-2021: gain over the mean of the two", means[1:], ref="mean")
    def keeps(scores):
        for f in FORMS:
            for lead in r9.LEADS:
                d, bound = kept(scores, f, lead)
                # the ticket's criterion (added after the plan, before any score): the share over resampled fires
                pick = np.random.default_rng(115).integers(0, len(d), (BOOT, len(d)))
                md, mb = np.median(d[pick], 1), np.median(bound[pick], 1)
                lo, hi = np.percentile(md[mb > 0] / mb[mb > 0], [5, 95])
                print(f"{NAME[f]}{' (promoted)' if f == form else ''}, {lead} ahead: over the mean, median "
                      f"{np.median(d):+.4f}, above on {(d > 0).sum()} of {len(d)}; the bound {np.median(bound):+.4f}; "
                      f"share of the bound kept {np.median(d) / np.median(bound):.0%} (fires resampled, 5th to 95th "
                      f"percentile: {lo:.0%} to {hi:.0%}; bound above zero in {(mb > 0).mean():.0%} of draws); above "
                      f"the bound on {(d > bound).sum()}")

    keeps(res["feds"])
    print(f"\nThe second record (E114's runs): tables and fits from {res['second_train_fires']} fires of 2017-2019 "
          f"({res['second_train_forecasts']} forecasts).")
    many(res["second"], "The second record, fires of 2020-2021: gain over the distance table", (*amounts, *means))
    many(res["second"], "The second record: gain over the mean of the two", means[1:], ref="mean")
    keeps(res["second"])
    if form:
        d, bound = kept(res["feds"], form)
        ok = np.median(d) >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE
        near = [f for f in e95.FIRES if "3" in res["pack"].get(f, {}) and res["pack"][f]["3"]["all"][f"mean_{form}"]
                >= res["pack"][f]["3"]["all"]["model"] - MARGIN]
        print(f"\nThe gate, the test fires, three ahead: the promoted form's mean is above the mean on "
              f"{(d > 0).mean():.0%} of {len(d)} fires (asked {BAR_SHARE:.0%}), median {np.median(d):+.4f} (asked "
              f"{BAR_GAIN:+.3f}) -> {'passes' if ok else 'fails'}")
        print(f"Reported, not a gate (E118): the pack at 120 m, three ahead: within {MARGIN} of the model's table or "
              f"above it on {len(near)} of {sum('3' in res['pack'].get(f, {}) for f in e95.FIRES)} fires "
              f"({', '.join(r9.name(f) for f in near) or 'none'}); with the window's own weather E106 had four of five")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", action="store_true", help="coverage and how the inputs differ; no score")
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the training fires")
    ap.add_argument("--promote", choices=(*FORMS, "none"), help="the form the scan promoted")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.inputs:
        inputs()
    elif args.table:
        tables(json.loads((c.EXP / (SCAN if args.scan else OUT)).read_text()))
    elif args.scan:
        tables(run(scan=True))
    else:
        assert args.promote, "say what the scan promoted: --promote FORM or --promote none"
        tables(run(promote=None if args.promote == "none" else args.promote))
