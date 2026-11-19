#!/usr/bin/env python
"""E73 (Round 9, DS-018): the amount of growth, on a hundred fires.
TEST_PLAN v3.10.

On six fires the weather tracked day-to-day growth once the clock was
right, and too weakly to beat "the same as yesterday" by 10 % (E67: 130
pairs of days). On the hundred-fire set "no growth" beats every ring on
the whole-mask score, because a fire adds nothing on half its steps
(E72). Both say the same thing: the amount is the problem, and six fires
were too few to learn it from. Here: about three thousand fire-days.

Unit: a **fire-day**. Day D of a fire runs from the night pass that opens
local day D to the night pass that closes it (FEDS "AM" steps, about
10:00 UTC), so it holds one afternoon's burning. Its growth is the area
added between those two passes (125 m cells). Its weather is gridMET's
day D over the fire's box (`data/feds_fires/weather/`). Days after the
fire's last detection are dropped.

Two questions, each for the day ahead, from what is known the night
before plus the day's own weather (a perfect weather forecast):

  A. Does the fire grow at all (at least 50 cells, 0.8 km2)?
     Score: area under the ROC curve.
  B. Given that it grew yesterday and grows today, by how much more or
     less? Target ln(growth / yesterday's growth).
     Score: mean |ln(forecast / observed)| (0.69 = a factor of two).

Predictors
  history   ln(1 + growth) of each of the last three days; days since the first detection; ln area
  weather   the day's ERC, VPD, wind speed, min humidity, max temperature, 100-hour fuel moisture, rain, and each
            one's change from the day before

Forecasters, fitted on the fires of 2016-2019 and tested on those of
2020-2021 (no fire is on both sides):
  A: "as yesterday" (grew yesterday -> grows today, as a 0/1 score); boosted trees on history; on history + weather
  B: "same as yesterday" (0); the training mean; boosted trees on history; on history + weather
(scikit-learn HistGradientBoosting, defaults, seed 0.)

Usage: python exp_r9_e73.py [--check]
Writes: results/experiments/exp73_amount_hundred_fires.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp73_amount_hundred_fires.json"
DATA = c.VAL / "data" / "feds_fires"
GROWS = 50
WX = ("erc", "vpd", "vs", "rmin", "tmmx", "fm100", "pr")
HISTORY = ("g1", "g2", "g3", "age", "area")
TRAIN_YEARS, TEST_YEARS = (2016, 2017, 2018, 2019), (2020, 2021)
GATE_AUC, GATE_GAIN = 0.03, 0.10


def fire_days(f, with_steps=False):
    """Rows for one fire: (day index, growth cells, growth of the three days before, age, ln area, weather levels,
    weather changes). One row per local day that starts and ends at a night pass. With `with_steps` (E74), also
    the (opening step, closing step) of each row's day."""
    z = np.load(DATA / f["file"], allow_pickle=False)
    wx = json.loads((DATA / "weather" / f"{f['key']}.json").read_text())
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    area = np.array([(arrival >= 0) & (arrival <= s) for s in range(n)]).reshape(n, -1).sum(1)
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    day_of = {d: i for i, d in enumerate(wx["day"])}
    rows, steps = [], []
    growth = []
    for a, b in zip(am, am[1:]):
        if a > last_seen:
            break
        date = str(z["step_label"][a])[:10]          # the local day that opens at this night pass
        i = day_of.get(date)
        g = int(area[b] - area[a])
        if i is not None and i >= 1 and len(growth) >= 3 and all(wx[k][i] is not None and wx[k][i - 1] is not None
                                                                for k in WX):
            level = [float(wx[k][i]) for k in WX]
            change = [float(wx[k][i]) - float(wx[k][i - 1]) for k in WX]
            rows.append([len(growth), g, *[math.log1p(x) for x in growth[-1:-4:-1]], len(growth),
                         math.log(max(area[a], 1)), *level, *change])
            steps.append((a, b))
        growth.append(g)
    table = np.array(rows, float).reshape(-1, 2 + len(HISTORY) + 2 * len(WX))
    return (table, steps) if with_steps else table


def load():
    index = json.loads((DATA / "index.json").read_text())
    out = {}
    for f in index["fires"]:
        if f.get("sampled"):
            out[f["key"]] = (f["year"], fire_days(f))
    return out


def auc(score, label):
    from scipy.stats import rankdata
    r = rankdata(score)
    pos = label.sum()
    neg = len(label) - pos
    return float((r[label].sum() - pos * (pos + 1) / 2) / (pos * neg))


def run():
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    fires = load()
    stack = lambda years: np.vstack([t for y, t in fires.values() if y in years and len(t)])  # noqa: E731
    tr, te = stack(TRAIN_YEARS), stack(TEST_YEARS)
    h = slice(2, 2 + len(HISTORY))
    hw = slice(2, None)
    res = {"fires": {"train": sum(1 for y, _ in fires.values() if y in TRAIN_YEARS),
                     "test": sum(1 for y, _ in fires.values() if y in TEST_YEARS)},
           "days": {"train": len(tr), "test": len(te)}}
    # A: grows at all
    ya, yb = tr[:, 1] >= GROWS, te[:, 1] >= GROWS
    res["A"] = {"share_grows": {"train": float(ya.mean()), "test": float(yb.mean())}, "auc": {}}
    res["A"]["auc"]["as yesterday"] = auc((np.expm1(te[:, 2]) >= GROWS).astype(float), yb)
    res["A"]["auc"]["yesterday's growth, ranked"] = auc(te[:, 2], yb)
    for name, cols in (("history", h), ("history + weather", hw)):
        m = HistGradientBoostingClassifier(random_state=0).fit(tr[:, cols], ya)
        res["A"]["auc"][f"boosted trees, {name}"] = auc(m.predict_proba(te[:, cols])[:, 1], yb)
    # B: how much more or less than yesterday, on days that grew after a day that grew
    both = lambda t: (t[:, 1] >= GROWS) & (np.expm1(t[:, 2]) >= GROWS)  # noqa: E731
    trb, teb = tr[both(tr)], te[both(te)]
    y_tr, y_te = np.log(trb[:, 1]) - trb[:, 2], np.log(teb[:, 1]) - teb[:, 2]   # ln(1+g) ~ ln g at these sizes
    res["B"] = {"days": {"train": len(trb), "test": len(teb)}, "error": {}}
    res["B"]["error"]["same as yesterday"] = float(np.abs(y_te).mean())
    res["B"]["error"]["training mean"] = float(np.abs(y_te - y_tr.mean()).mean())
    for name, cols in (("history", h), ("history + weather", hw)):
        m = HistGradientBoostingRegressor(random_state=0, loss="absolute_error").fit(trb[:, cols], y_tr)
        res["B"]["error"][f"boosted trees, {name}"] = float(np.abs(y_te - m.predict(teb[:, cols])).mean())
    # which weather terms carry it: rank correlation with the target of B, pooled over the test fires
    from scipy.stats import spearmanr
    names = [*WX, *[f"change in {k}" for k in WX]]
    off = 2 + len(HISTORY)
    allb = np.vstack([trb, teb])
    y_all = np.concatenate([y_tr, y_te])
    res["B"]["spearman"] = {nm: float(spearmanr(allb[:, off + i], y_all)[0]) for i, nm in enumerate(names)}
    alla = np.vstack([tr, te])
    res["A"]["spearman"] = {nm: float(spearmanr(alla[:, off + i], alla[:, 1] >= GROWS)[0])
                            for i, nm in enumerate(names)}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(r):
    print(f"\nFire-days: {r['days']['train']} from {r['fires']['train']} fires of 2016-2019 (fitted on), "
          f"{r['days']['test']} from {r['fires']['test']} fires of 2020-2021 (tested on)")
    a = r["A"]
    print(f"\nA. Does the fire grow tomorrow (at least 0.8 km2)? It does on {a['share_grows']['test']:.0%} of test "
          "days. Area under the ROC curve on the test fires (0.5 = no skill, 1 = perfect)\n")
    print("| Forecaster | AUC |")
    print("|---|---|")
    for k, v in a["auc"].items():
        print(f"| {k} | {v:.3f} |")
    gain = a["auc"]["boosted trees, history + weather"] - a["auc"]["boosted trees, history"]
    print(f"\nGate A: weather adds at least {GATE_AUC} to the AUC of the history-only trees: "
          f"{gain:+.3f} -> {'passes' if gain >= GATE_AUC else 'fails'}")
    b = r["B"]
    print(f"\nB. How much more or less than yesterday ({b['days']['test']} test days that grew after a day that "
          "grew)? Mean |ln(forecast / observed)| on the test fires (0.69 = a factor of two)\n")
    print("| Forecaster | Error | Against \"same as yesterday\" |")
    print("|---|---|---|")
    base = b["error"]["same as yesterday"]
    for k, v in b["error"].items():
        print(f"| {k} | {v:.3f} | {v / base - 1:+.1%} |")
    w, hist = b["error"]["boosted trees, history + weather"], b["error"]["boosted trees, history"]
    ok = w <= (1 - GATE_GAIN) * base and w < hist
    print(f"\nGate B: the trees with weather are at least {GATE_GAIN:.0%} below \"same as yesterday\" and below the "
          f"history-only trees: {w / base - 1:+.1%}, {w - hist:+.3f} -> {'passes' if ok else 'fails'}")
    print("\nRank correlation of each weather term with the two targets, all fire-days\n")
    print("| Term | A: grows at all | B: change in growth |")
    print("|---|---|---|")
    for k in b["spearman"]:
        print(f"| {k} | {a['spearman'][k]:+.2f} | {b['spearman'][k]:+.2f} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="print row counts per fire and stop (no fit, no score)")
    args = p.parse_args()
    if args.check:
        fires = load()
        n = [len(t) for _, t in fires.values()]
        print(f"{len(fires)} fires, {sum(n)} fire-days (min {min(n)}, median {int(np.median(n))}, max {max(n)}); "
              f"fires with none: {sum(1 for x in n if x == 0)}")
    else:
        tables(run())
