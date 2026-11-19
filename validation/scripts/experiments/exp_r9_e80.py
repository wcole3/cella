#!/usr/bin/env python
"""E80 (Round 9, DS-043): what is the weather-aware fit using? TEST_PLAN v3.18.

The day's weather improves "does the fire grow tomorrow" a little on
unseen fires (E73: Brier 0.150 to 0.137, AUC 0.864 to 0.894), and the
gain is the same kind of small on every kind of day and fire (E78, E79).
Two things a forecaster needs to know about it:

  Which terms carry it?  the weather's levels or its day-to-day changes; the slow terms that move over weeks
                         (ERC, 100-hour fuel moisture) or the fast ones (VPD, wind speed, minimum humidity,
                         maximum temperature, rain).
  How fresh must it be?  E73 gave the fit the weather of the day being forecast: a perfect weather forecast.
                         The same terms from one, two and three days earlier need none.

Every fit is E73's (boosted trees, defaults, seed 0, the fire's history always in), fitted on the fires of
2016-2019 and scored on the 1,279 days of the 44 fires of 2020-2021. Score: Brier score and AUC, and each fit's
share of the full weather fit's Brier gain over the history-only fit, with a 5-95 % interval from 2,000
resamples of fires.

Usage: python exp_r9_e80.py [--check] [--table]
Writes: results/experiments/exp80_weather_terms.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp80_weather_terms.json"
LAGS = (0, 1, 2, 3)
SLOW, FAST = ("erc", "fm100"), ("vpd", "vs", "rmin", "tmmx", "pr")
NH, NW = len(e73.HISTORY), len(e73.WX)
BOOT = 2000


def fire_days(f):
    """E73's rows for one fire, with the weather terms of the day itself and of one, two and three days earlier:
    columns [day, growth, history (5), then for each lag: levels (7), changes (7)]. A row needs every lag."""
    z = np.load(e73.DATA / f["file"], allow_pickle=False)
    wx = json.loads((e73.DATA / "weather" / f"{f['key']}.json").read_text())
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    area = np.array([(arrival >= 0) & (arrival <= s) for s in range(n)]).reshape(n, -1).sum(1)
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    day_of = {d: i for i, d in enumerate(wx["day"])}
    rows, growth = [], []
    for a, b in zip(am, am[1:]):
        if a > last_seen:
            break
        i = day_of.get(str(z["step_label"][a])[:10])
        g = int(area[b] - area[a])
        ok = (i is not None and len(growth) >= 3 and i - max(LAGS) >= 1
              and all(wx[k][j] is not None for k in e73.WX for j in range(i - max(LAGS) - 1, i + 1)))
        if ok:
            row = [len(growth), g, *[math.log1p(x) for x in growth[-1:-4:-1]], len(growth), math.log(max(area[a], 1))]
            for lag in LAGS:
                j = i - lag
                row += [float(wx[k][j]) for k in e73.WX] + [float(wx[k][j]) - float(wx[k][j - 1]) for k in e73.WX]
            rows.append(row)
        growth.append(g)
    return np.array(rows, float).reshape(-1, 2 + NH + 2 * NW * len(LAGS))


def columns(terms=e73.WX, levels=True, changes=True, lag=0):
    """Column indices of a feature set: history, plus the chosen weather terms at one lag."""
    base = 2 + NH + lag * 2 * NW
    idx = list(range(2, 2 + NH))
    for k in terms:
        i = e73.WX.index(k)
        idx += ([base + i] if levels else []) + ([base + NW + i] if changes else [])
    return idx


SETS = (("history", "History only", []),
        ("all", "All weather: levels and changes, the day itself (E73)", columns()),
        ("levels", "Levels only", columns(changes=False)),
        ("changes", "Day-to-day changes only", columns(levels=False)),
        ("slow", "Slow terms only (ERC, 100-hour fuel moisture)", columns(SLOW)),
        ("fast", "Fast terms only (VPD, wind, humidity, temperature, rain)", columns(FAST)),
        ("slow_levels", "Slow terms, levels only", columns(SLOW, changes=False)),
        ("lag1", "All weather, one day old", columns(lag=1)),
        ("lag2", "All weather, two days old", columns(lag=2)),
        ("lag3", "All weather, three days old", columns(lag=3)))


def load():
    index = json.loads((e73.DATA / "index.json").read_text())
    return {f["key"]: (f["year"], fire_days(f)) for f in index["fires"] if f.get("sampled")}


def run(check=False):
    from sklearn.ensemble import HistGradientBoostingClassifier
    fires = load()
    train = np.vstack([t for y, t in fires.values() if y in e73.TRAIN_YEARS and len(t)])
    test = [t for y, t in fires.values() if y in e73.TEST_YEARS and len(t)]
    if check:
        old = e73.load()
        same = all(len(fires[k][1]) == len(old[k][1]) for k in fires)
        print(f"{len(train)} training days, {sum(map(len, test))} test days on {len(test)} fires; every fire has "
              f"E73's rows: {same}; feature sets: " + ", ".join(f"{k} {len(cols) or NH}" for k, _, cols in SETS))
        return None
    grows = train[:, 1] >= e73.GROWS
    y = np.concatenate([t[:, 1] >= e73.GROWS for t in test])
    fire_of = np.concatenate([[i] * len(t) for i, t in enumerate(test)])
    te = np.vstack(test)
    prob = {}
    for key, _, cols in SETS:
        cols = cols or list(range(2, 2 + NH))
        prob[key] = HistGradientBoostingClassifier(random_state=0).fit(train[:, cols], grows).predict_proba(
            te[:, cols])[:, 1]
        print(f"fitted {key}", flush=True)
    err = {k: (p - y) ** 2 for k, p in prob.items()}
    rng = np.random.default_rng(0)
    groups = [np.flatnonzero(fire_of == i) for i in range(len(test))]
    boot = []
    for _ in range(BOOT):
        idx = np.concatenate([groups[j] for j in rng.integers(0, len(groups), len(groups))])
        boot.append([err[k][idx].mean() for k, _, _ in SETS])
    boot = np.array(boot)
    i = {k: n for n, (k, _, _) in enumerate(SETS)}
    full_gain = boot[:, i["history"]] - boot[:, i["all"]]
    res = {"days": {"train": len(train), "test": len(te)}, "fires": len(test), "sets": {}}
    for k, label, cols in SETS:
        gain = boot[:, i["history"]] - boot[:, i[k]]
        res["sets"][k] = {"label": label, "terms": len(cols) - NH if cols else 0,
                          "brier": float(err[k].mean()), "auc": e73.auc(prob[k], y),
                          "gain": float(err["history"].mean() - err[k].mean()),
                          "gain_ci": np.percentile(gain, [5, 95]).tolist(),
                          "share": float((err["history"].mean() - err[k].mean())
                                         / (err["history"].mean() - err["all"].mean())),
                          "share_ci": np.percentile(gain / full_gain, [5, 95]).tolist()}
    pair = lambda a, b: float(np.mean(boot[:, i[a]] < boot[:, i[b]]))  # noqa: E731
    res["first_better_in"] = {"levels over changes": pair("levels", "changes"), "fast over slow": pair("fast", "slow"),
                              "the day itself over one day old": pair("all", "lag1"),
                              "one day old over history only": pair("lag1", "history")}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(r):
    print(f"\n{r['fires']} test fires of 2020-2021, {r['days']['test']} days; fits on {r['days']['train']} days of "
          "2016-2019. Gain = the history-only fit's Brier score minus the fit's; share = of the full weather fit's "
          "gain\n")
    print("| Fit: history plus | Weather terms | Brier score | AUC | Gain (5-95 %) | Share of the full gain (5-95 %) |")
    print("|---|---|---|---|---|---|")
    for k, v in r["sets"].items():
        if k == "history":
            print(f"| nothing (history only) | 0 | {v['brier']:.4f} | {v['auc']:.3f} | | |")
            continue
        print(f"| {v['label']} | {v['terms']} | {v['brier']:.4f} | {v['auc']:.3f} | {v['gain']:+.4f} "
              f"({v['gain_ci'][0]:+.4f} to {v['gain_ci'][1]:+.4f}) | {v['share']:.0%} ({v['share_ci'][0]:.0%} to "
              f"{v['share_ci'][1]:.0%}) |")
    print("\nShare of resamples in which the first has the lower Brier score\n")
    print("| Comparison | Share |")
    print("|---|---|")
    for k, v in r["first_better_in"].items():
        print(f"| {k} | {v:.0%} |")
    lag1 = r["sets"]["lag1"]
    ok = lag1["gain_ci"][0] > 0 and lag1["share"] >= 0.6
    print(f"\nThe gate: the weather of the day before keeps at least 60 % of the full gain ({lag1['share']:.0%}) and "
          f"its own gain over the history-only fit is above zero ({lag1['gain_ci'][0]:+.4f} at the 5 % end) -> "
          f"{'passes' if ok else 'fails'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="print the row counts and feature sets and stop (no fit)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        res = run(args.check)
        if res:
            tables(res)
