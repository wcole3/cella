#!/usr/bin/env python
"""E65 (Round 9, DS-014): does fire weather say which days grow more than
yesterday? TEST_PLAN v3.2.

No model and no masks: each fire's burned-area series (`truth.json`) and
its hourly weather (`weather.json`: HRRR analyses, gridMET daily). "The
same growth as yesterday" guesses a day's growth within a factor of
1.7-2.2 (E63). The question is whether the change in the weather from
one window to the next predicts the change in growth.

One row per pair of consecutive observation windows in which the fire
grew in both. Target: y = ln(growth rate of the later window / growth
rate of the earlier). Predictors: the later window's weather minus the
earlier's (differences of logs for the wind terms):

  wind   ln mean 10 m wind speed over the window
  gust   ln max gust
  vpd    max hourly vapour pressure deficit (kPa, from 2 m T and RH)
  rh     min relative humidity (%)
  hdw    ln max hourly wind speed x VPD (a surface stand-in for Hot-Dry-Windy)
  fm1    mean 1-hour dead fuel moisture (%)
  erc    gridMET energy release component, mean over the window's days
  fm100  gridMET 100-hour fuel moisture, same

The weather of the window being forecast is the analysis: a perfect
weather forecast. Forecasters of y, all fitted on the training fires only:

  same as yesterday   y = 0
  drift               y = the training fires' mean y
  momentum            intercept + the previous change in growth
  one predictor       intercept + one weather difference (eight of them)
  ridge               intercept + all eight, standardised; the penalty
                      chosen by leave-one-fire-out inside the training fires

Scored by mean |y - forecast| = mean |ln(forecast growth / observed
growth)|. The gate is on the holdout: fitted on Bear, Brattain, Buck and
Chimney, tested on Ferguson and Pier. Leave-one-fire-out over all six is
printed beside it.

`--features FIRE` prints one fire's window weather and stops (no growth
is read): the check run before the plan was written.

Usage: python exp_r9_e65.py [--features FIRE]
Writes: results/experiments/exp65_growth_weather.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp65_growth_weather.json"
FEATURES = ("wind", "gust", "vpd", "rh", "hdw", "fm1", "erc", "fm100")
ALPHAS = (0.1, 1.0, 10.0, 100.0)
CAL = [f for f in c.FIRES if f not in c.HOLDOUT]
GATE_GAIN = 0.10


def vpd_kpa(temp_c, rh_pct):
    es = 0.6108 * np.exp(17.27 * temp_c / (temp_c + 237.3))
    return es * (1.0 - rh_pct / 100.0)


def window_weather(fire, shift_h=0.0):
    """Per observation window (obs k-1, obs k], k = 1..n-1: the weather terms.

    `shift_h` (E67) reads the weather of (obs k-1 + shift, obs k + shift]: the
    truth's time labels run early. A window whose shifted hours run past the
    end of the weather record gets `None`."""
    r9.old_clock_only()
    root = c.scenario_root(r9.VARIANT) / fire
    truth = json.loads((root / "truth.json").read_text())
    w = json.loads((root / "weather.json").read_text())
    hours = np.array(w["hours"], float)
    m = {k: np.array(v, float) for k, v in w["mean"].items()}
    vpd = vpd_kpa(m["temp_c"], m["rh_pct"])
    # gridMET's day D ends at 07:00 UTC on D+1: give every hour the value of the day it falls in.
    t0 = np.datetime64(w["t0_utc"].rstrip("Z"))
    stamps = t0 + (hours * 3600).astype("timedelta64[s]")
    day_of_hour = (stamps - np.timedelta64(7, "h")).astype("datetime64[D]")
    daily = {str(d): i for i, d in enumerate(w["daily"]["day"])}
    idx = np.array([daily.get(str(d), -1) for d in day_of_hour])
    at = truth["observed_at"]
    rows = []
    for k in range(1, len(at)):
        sel = (hours > at[k - 1] + shift_h) & (hours <= at[k] + shift_h)
        if shift_h and sel.sum() != round(at[k] - at[k - 1]):
            rows.append(None)
            continue
        assert sel.sum() == round(at[k] - at[k - 1]), f"{fire}: window {k} is missing weather hours"
        days = idx[sel]
        assert (days >= 0).all(), f"{fire}: window {k} has hours outside the daily record"
        rows.append({
            "wind": math.log(m["speed_ms"][sel].mean()), "gust": math.log(m["gust_ms"][sel].max()),
            "vpd": vpd[sel].max(), "rh": m["rh_pct"][sel].min(),
            "hdw": math.log(max((m["speed_ms"][sel] * vpd[sel]).max(), 1e-6)), "fm1": m["fm1_pct"][sel].mean(),
            "erc": float(np.mean([w["daily"]["erc"][i] for i in days])),
            "fm100": float(np.mean([w["daily"]["fm100"][i] for i in days])),
        })
    return at, rows


def table(fire, shift_h=0.0):
    """Rows of (issue index k, y, previous change, weather differences) for one fire."""
    truth = json.loads((c.scenario_root(r9.VARIANT) / fire / "truth.json").read_text())
    arrival = np.array(truth["arrival_hours"])
    at, wx = window_weather(fire, shift_h)
    area = [int(((arrival >= 0) & (arrival <= h)).sum()) for h in at]
    rate = [(area[k] - area[k - 1]) / (at[k] - at[k - 1]) for k in range(1, len(at))]   # rate[j] is window j+1
    out = []
    for j in range(1, len(rate)):
        if rate[j] > 0 and rate[j - 1] > 0 and wx[j] is not None and wx[j - 1] is not None:
            prev = math.log(rate[j - 1] / rate[j - 2]) if j >= 2 and rate[j - 2] > 0 else 0.0
            out.append((j, math.log(rate[j] / rate[j - 1]), prev, *[wx[j][f] - wx[j - 1][f] for f in FEATURES]))
    return np.array(out, float)


def levels(fire):
    """Post hoc (added after the run): per window, the growth rate and the weather *levels*."""
    truth = json.loads((c.scenario_root(r9.VARIANT) / fire / "truth.json").read_text())
    arrival = np.array(truth["arrival_hours"])
    at, wx = window_weather(fire)
    area = [int(((arrival >= 0) & (arrival <= h)).sum()) for h in at]
    rate = np.array([(area[k] - area[k - 1]) / (at[k] - at[k - 1]) for k in range(1, len(at))])
    return rate, {f: np.array([w[f] for w in wx]) for f in FEATURES}


def post_hoc():
    out = {}
    for fire in c.FIRES:
        rate, wx = levels(fire)
        t = table(fire)
        grew = rate > 0
        block = {"windows": int(len(rate)), "lag1_autocorrelation_of_change": float(spearmanr(t[1:, 1], t[:-1, 1])[0]),
                 "lag1_rank_corr_of_growth": float(spearmanr(rate[1:], rate[:-1])[0]), "level": {}, "share_top20": {}}
        for f in FEATURES:
            block["level"][f] = float(spearmanr(wx[f][grew], rate[grew])[0])
            # Share of the fire's growth on the fifth of its windows with the highest value of the index
            # (lowest, for humidity and fuel moisture).
            sign = -1.0 if f in ("rh", "fm1", "fm100") else 1.0
            top = np.argsort(-sign * wx[f])[:max(1, round(0.2 * len(rate)))]
            w = np.array(truth_hours(fire))
            block["share_top20"][f] = float((rate[top] * w[top]).sum() / (rate * w).sum())
        w = np.array(truth_hours(fire))
        best = np.argsort(-rate * w)[:max(1, round(0.2 * len(rate)))]
        block["share_top20"]["the fifth of windows that grew most"] = float((rate[best] * w[best]).sum() / (rate * w).sum())
        out[fire] = block
    return out


def truth_hours(fire):
    at = json.loads((c.scenario_root(r9.VARIANT) / fire / "truth.json").read_text())["observed_at"]
    return [at[k] - at[k - 1] for k in range(1, len(at))]


def fit_ols(x, y):
    a = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(a, y, rcond=None)
    return lambda q: np.column_stack([np.ones(len(q)), q]) @ coef


def fit_ridge(x, y, alpha):
    mu, sd = x.mean(0), x.std(0) + 1e-12
    z = (x - mu) / sd
    beta = np.linalg.solve(z.T @ z + alpha * np.eye(z.shape[1]), z.T @ (y - y.mean()))
    return lambda q: y.mean() + ((q - mu) / sd) @ beta


def pick_alpha(tables, fires):
    """Leave-one-fire-out inside `fires`: the penalty with the smallest mean |error|."""
    def err(alpha):
        e = []
        for held in fires:
            tr = np.vstack([tables[f] for f in fires if f != held])
            e.append(np.abs(tables[held][:, 1] - fit_ridge(tr[:, 3:], tr[:, 1], alpha)(tables[held][:, 3:])))
        return np.concatenate(e).mean()
    return min(ALPHAS, key=err)


def forecasters(tables, train):
    tr = np.vstack([tables[f] for f in train])
    y, prev, x = tr[:, 1], tr[:, 2:3], tr[:, 3:]
    alpha = pick_alpha(tables, train)
    out = {"same as yesterday": lambda t: np.zeros(len(t)), "drift": lambda t: np.full(len(t), y.mean()),
           "momentum": (lambda g: lambda t: g(t[:, 2:3]))(fit_ols(prev, y))}
    for i, f in enumerate(FEATURES):
        out[f] = (lambda g, i=i: lambda t: g(t[:, 3 + i:4 + i]))(fit_ols(x[:, i:i + 1], y))
    out["ridge"] = (lambda g: lambda t: g(t[:, 3:]))(fit_ridge(x, y, alpha))
    return out, alpha


def run():
    tables = {f: table(f) for f in c.FIRES}
    res = {"rows": {f: len(t) for f, t in tables.items()}, "spearman": {}, "holdout": {}, "lofo": {}}
    pooled = np.vstack(list(tables.values()))
    for i, f in enumerate(FEATURES):
        res["spearman"][f] = {"pooled": float(spearmanr(pooled[:, 3 + i], pooled[:, 1])[0]),
                              **{fire: float(spearmanr(t[:, 3 + i], t[:, 1])[0]) for fire, t in tables.items()}}
    models, alpha = forecasters(tables, CAL)
    res["holdout_alpha"] = alpha
    for fire in c.HOLDOUT:
        t = tables[fire]
        res["holdout"][fire] = {name: float(np.abs(t[:, 1] - g(t)).mean()) for name, g in models.items()}
    for fire in c.FIRES:
        m, _ = forecasters(tables, [f for f in c.FIRES if f != fire])
        t = tables[fire]
        res["lofo"][fire] = {name: float(np.abs(t[:, 1] - g(t)).mean()) for name, g in m.items()}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables_out(res):
    names = ["same as yesterday", "drift", "momentum", *FEATURES, "ridge"]
    print("\nRank correlation of each weather change with the change in growth, ln(growth / growth the window "
          "before)\n")
    print("| Predictor | Pooled | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
    print("|---|---|" + "---|" * len(c.FIRES))
    for f in FEATURES:
        s = res["spearman"][f]
        print(f"| {f} | {s['pooled']:+.2f} | " + " | ".join(f"{s[fire]:+.2f}" for fire in c.FIRES) + " |")
    for key, title in (("holdout", f"Fitted on the four calibration fires, tested on the holdout (the gate; ridge "
                                   f"penalty {res['holdout_alpha']})"),
                       ("lofo", "Leave one fire out, all six (descriptive)")):
        print(f"\n{title}: mean |ln(forecast growth / observed growth)|, one window ahead (0.69 = a factor of two)\n")
        fires = list(res[key])
        print("| Forecaster | " + " | ".join(f"{r9.name(f)} ({res['rows'][f]} rows)" for f in fires) + " |")
        print("|---|" + "---|" * len(fires))
        for n in names:
            print(f"| {n} | " + " | ".join(f"{res[key][f][n]:.3f}" for f in fires) + " |")
    print(f"\nThe gate: on each holdout fire the ridge's error at least {GATE_GAIN:.0%} below \"same as yesterday\" "
          "and below \"drift\"\n")
    print("| Fire | Same as yesterday | Drift | Ridge | Ridge against same as yesterday | Passes |")
    print("|---|---|---|---|---|---|")
    for fire in c.HOLDOUT:
        h = res["holdout"][fire]
        gain = 1 - h["ridge"] / h["same as yesterday"]
        ok = gain >= GATE_GAIN and h["ridge"] < h["drift"]
        print(f"| {r9.name(fire)} | {h['same as yesterday']:.3f} | {h['drift']:.3f} | {h['ridge']:.3f} "
              f"| {-gain:+.1%} | {'yes' if ok else 'no'} |")


def post_hoc_tables(ph):
    print("\nAdded after the run. Within each fire: rank correlation of a window's growth rate with the weather "
          "*level* in that window (windows that grew)\n")
    print("| Predictor | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
    print("|---|" + "---|" * len(c.FIRES))
    for f in FEATURES:
        print(f"| {f} | " + " | ".join(f"{ph[fire]['level'][f]:+.2f}" for fire in c.FIRES) + " |")
    print("\nAdded after the run. Share of each fire's growth that fell in the fifth of its windows with the highest "
          "value of each index (lowest, for humidity and the fuel moistures); 0.20 is what an index that knows "
          "nothing gets\n")
    keys = [*FEATURES, "the fifth of windows that grew most"]
    print("| Index | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
    print("|---|" + "---|" * len(c.FIRES))
    for k in keys:
        print(f"| {k} | " + " | ".join(f"{ph[fire]['share_top20'][k]:.2f}" for fire in c.FIRES) + " |")
    print("\nAdded after the run. How growth follows itself: rank correlation of a window's growth with the "
          "window before, and of one change in growth with the change before it\n")
    print("| Fire | Windows | Growth against the window before | Change against the change before |")
    print("|---|---|---|---|")
    for fire in c.FIRES:
        b = ph[fire]
        print(f"| {r9.name(fire)} | {b['windows']} | {b['lag1_rank_corr_of_growth']:+.2f} "
              f"| {b['lag1_autocorrelation_of_change']:+.2f} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--features", metavar="FIRE", help="print one fire's window weather and stop")
    args = p.parse_args()
    if args.features:
        at, rows = window_weather(args.features)
        print("window_end_h | " + " | ".join(FEATURES))
        for k, r in enumerate(rows, 1):
            print(f"{at[k]:6.0f} | " + " | ".join(f"{r[f]:.2f}" for f in FEATURES))
    else:
        res = run()
        res["post_hoc"] = post_hoc()
        (c.EXP / OUT).write_text(json.dumps(res, indent=1))
        tables_out(res)
        post_hoc_tables(res["post_hoc"])
