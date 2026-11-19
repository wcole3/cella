#!/usr/bin/env python
"""E77 (Round 9, DS-036): does re-stamping the six-fire pack make it agree
with the hundred fires? TEST_PLAN v3.13.

The six-fire pack's masks carry dates; the converter put each at 00:00
UTC of its date. Against FEDS each is the fire at about 10:00 UTC the
next day (E67). The proposal is to re-stamp the pack: move every time
34 hours on and drop the shift knobs.

Part A, here: a test that does not use the evidence the proposal came
from. E73's fits ("does the fire grow tomorrow", from the fire's recent
growth and the day's gridMET weather) are fitted on the hundred FEDS
fires, whose clock is the satellite's own, and applied to the pack's six
fires with the pack's masks. The only thing varied is which gridMET day
is paired with each window between two masks:

  offset -1   the day the old stamps imply (the day before the closing mask's date)
  offset  0   the day the re-stamped clock implies (the closing mask's date)
  -2, +1, +2  controls either side

A fit learned on a right clock should find its weather useful on the six
fires when their clock is right and not otherwise. Score: area under the
ROC curve for "grows by at least 0.8 km2", pooled over the six fires'
windows; the weather's gain is the AUC with weather minus the AUC of the
history-only fit (which no offset changes). Beside it, the rank
correlation of the weather-aware regressor's forecast growth with the
observed. Uncertainty: 2,000 resamples of windows, drawn within each
fire.

Part B (the re-stamped files themselves) is `scripts/restamp_pack.py
--verify`.

Usage: python exp_r9_e77.py [--check] [--table]
Writes: results/experiments/exp77_restamp_consistency.json
"""
import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp77_restamp_consistency.json"
OFFSETS = (-2, -1, 0, 1, 2)
OLD, NEW = -1, 0
CELL_KM2 = 0.125 ** 2          # the hundred fires' cell: the fits' unit of area
BOOT = 2000


def pack_rows(fire, key):
    """One row per window between two masks of the pack, from the fourth on: (growth in 125 m cells, the history
    predictors as E73 builds them) and, per offset, the weather predictors (None where gridMET has no day)."""
    d = c.SCENARIOS / fire
    t0 = json.loads((d / "scenario.json").read_text())["t0_utc"]
    truth = json.loads((d / "truth.json").read_text())
    arrival = np.array(truth["arrival_hours"])
    area = np.array([((arrival >= 0) & (arrival <= h)).sum() * 0.0009 / CELL_KM2 for h in truth["observed_at"]])
    growth = np.diff(area)
    wx = json.loads((e73.DATA / "weather" / f"{key}.json").read_text())
    day_of = {d: i for i, d in enumerate(wx["day"])}
    first = date.fromisoformat(t0[:10])
    # The mask dates as the pack gives them, whatever clock the files are on now.
    clock = json.loads((d / "scenario.json").read_text()).get("clock")
    if clock:
        first = date.fromisoformat(clock["pack_t0_utc"][:10])
    rows = []
    for k in range(4, len(area)):                # window k: mask k-1 to mask k; three windows of history before it
        hist = [math.log1p(g) for g in growth[k - 2::-1][:3]]
        row = {"growth": float(growth[k - 1]), "history": [*hist, k - 1, math.log(max(area[k - 1], 1))], "wx": {}}
        for off in OFFSETS:
            i = day_of.get((first + timedelta(days=k + off)).isoformat())
            ok = i is not None and i >= 1 and all(wx[v][i] is not None and wx[v][i - 1] is not None for v in e73.WX)
            row["wx"][off] = ([float(wx[v][i]) for v in e73.WX]
                              + [float(wx[v][i]) - float(wx[v][i - 1]) for v in e73.WX]) if ok else None
        if all(v is not None for v in row["wx"].values()):
            rows.append(row)
    return rows


def campaign():
    index = json.loads((e73.DATA / "index.json").read_text())
    return {f["campaign_name"]: f["key"] for f in index["fires"] if f.get("campaign_fire")}


def run(check=False):
    from scipy.stats import spearmanr
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
    keys = campaign()
    rows = {fire: pack_rows(fire, keys[fire]) for fire in c.FIRES}
    if check:
        for fire, r in rows.items():
            g = np.array([x["growth"] for x in r])
            print(f"{fire:15s} {len(r):3d} windows, grows on {(g >= e73.GROWS).sum()}")
        return None
    train = np.vstack([t for _, t in e73.load().values() if len(t)])
    h, hw = slice(2, 2 + len(e73.HISTORY)), slice(2, None)
    grows = train[:, 1] >= e73.GROWS
    clf_h = HistGradientBoostingClassifier(random_state=0).fit(train[:, h], grows)
    clf_w = HistGradientBoostingClassifier(random_state=0).fit(train[:, hw], grows)
    reg_w = HistGradientBoostingRegressor(random_state=0, loss="absolute_error").fit(train[:, hw], np.log1p(train[:, 1]))
    fire_of = np.concatenate([[i] * len(rows[f]) for i, f in enumerate(c.FIRES)])
    y = np.concatenate([[x["growth"] for x in rows[f]] for f in c.FIRES])
    label = y >= e73.GROWS
    hist = np.vstack([x["history"] for f in c.FIRES for x in rows[f]])
    p_hist = clf_h.predict_proba(hist)[:, 1]
    p_wx, f_wx = {}, {}
    for off in OFFSETS:
        x = np.hstack([hist, np.vstack([x["wx"][off] for f in c.FIRES for x in rows[f]])])
        p_wx[off] = clf_w.predict_proba(x)[:, 1]
        f_wx[off] = reg_w.predict(x)

    def stats(idx):
        base = e73.auc(p_hist[idx], label[idx])
        return {off: (e73.auc(p_wx[off][idx], label[idx]) - base, float(spearmanr(f_wx[off][idx], y[idx])[0]))
                for off in OFFSETS}, base

    full, base = stats(np.arange(len(y)))
    rng = np.random.default_rng(0)
    groups = [np.flatnonzero(fire_of == i) for i in range(len(c.FIRES))]
    boot = []
    while len(boot) < BOOT:
        idx = np.concatenate([rng.choice(g, len(g)) for g in groups])
        if label[idx].all() or not label[idx].any():
            continue
        boot.append([list(stats(idx)[0][off]) for off in OFFSETS])
    boot = np.array(boot)                          # resample, offset, (gain, rho)
    o, n = OFFSETS.index(OLD), OFFSETS.index(NEW)
    res = {"train_days": len(train), "windows": {f: len(rows[f]) for f in c.FIRES},
           "grows": int(label.sum()), "auc_history": base,
           "offsets": {str(off): {"gain": full[off][0], "rho": full[off][1],
                                  "gain_ci": np.percentile(boot[:, i, 0], [5, 95]).tolist(),
                                  "rho_ci": np.percentile(boot[:, i, 1], [5, 95]).tolist()}
                       for i, off in enumerate(OFFSETS)},
           "new_over_old": {"gain": float((boot[:, n, 0] > boot[:, o, 0]).mean()),
                            "rho": float((boot[:, n, 1] > boot[:, o, 1]).mean())},
           "per_fire": {}}
    for i, f in enumerate(c.FIRES):
        idx = groups[i]
        if label[idx].all() or not label[idx].any():
            res["per_fire"][f] = None
            continue
        s, b = stats(idx)
        res["per_fire"][f] = {"auc_history": b, **{str(off): list(s[off]) for off in OFFSETS}}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(r):
    n = sum(r["windows"].values())
    print(f"\nFits from {r['train_days']} fire-days of the hundred FEDS fires; {n} windows of the six-fire pack, "
          f"the fire grows (0.8 km2 or more) in {r['grows']}. AUC of the history-only fit: {r['auc_history']:.3f}\n")
    print("| gridMET day paired with a window | What the weather adds to the AUC (5-95 %) | Rank correlation, "
          "forecast against observed growth (5-95 %) |")
    print("|---|---|---|")
    name = {-2: "two days before the closing mask's date", -1: "the day before (the old stamps)",
            0: "the closing mask's date (re-stamped)", 1: "the day after", 2: "two days after"}
    for off in OFFSETS:
        v = r["offsets"][str(off)]
        print(f"| {name[off]} | {v['gain']:+.3f} ({v['gain_ci'][0]:+.3f} to {v['gain_ci'][1]:+.3f}) "
              f"| {v['rho']:+.3f} ({v['rho_ci'][0]:+.3f} to {v['rho_ci'][1]:+.3f}) |")
    b = r["new_over_old"]
    print(f"\nShare of {BOOT} resamples in which the re-stamped day beats the old one: on the weather's gain "
          f"{b['gain']:.0%}, on the rank correlation {b['rho']:.0%}")
    print("\nFire by fire: what the weather adds to the AUC / the rank correlation\n")
    print("| Fire | Old stamps | Re-stamped |")
    print("|---|---|---|")
    for f, v in r["per_fire"].items():
        if v is None:
            print(f"| {r9.name(f)} | grows in every window: no AUC | |")
        else:
            print(f"| {r9.name(f)} | {v[str(OLD)][0]:+.3f} / {v[str(OLD)][1]:+.2f} "
                  f"| {v[str(NEW)][0]:+.3f} / {v[str(NEW)][1]:+.2f} |")
    best = max(OFFSETS, key=lambda off: r["offsets"][str(off)]["gain"])
    ok = best == NEW and b["gain"] >= 0.9
    against = b["gain"] <= 0.1
    print(f"\nThe gate: the re-stamped day has the largest gain of the five offsets (largest: {best:+d}) and beats "
          f"the old one in at least 90 % of resamples ({b['gain']:.0%}) -> "
          f"{'passes' if ok else 'fails'}{'; and the old day beats it in 90 %: the re-stamp is contradicted' if against else ''}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="print the pack's row counts and stop (no fit, no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        res = run(args.check)
        if res:
            tables(res)
