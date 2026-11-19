#!/usr/bin/env python
"""E79 (Round 9, DS-042): use weather when the fire stops following its
own record. TEST_PLAN v3.17.

E78: the weather's gain in "does the fire grow tomorrow" sits in the
fires whose history is a poor guide, and on fires whose history is a good
guide the weather-aware fit is the worse of the two. Which kind a fire is
was read off its whole record. A forecaster only has the record so far.

Two forecasters that choose, each day, between E73's history-only fit
and its weather-aware fit, using nothing from after that day:

  follow the leader   whichever fit has the lower Brier score on this fire's days so far (primary). For the
                      first WARM days of a fire, the fit that is better over all training fires.
  switch on history   the weather-aware fit once the history-only fit's Brier score on this fire so far is above
                      a cut; the history-only fit until then and for the first WARM days. The cut is the one
                      that gives the best score on the training fires.

Everything that is chosen (the warm-up default, the cut) is chosen on the fires of 2016-2019, with each training
fire's days forecast by fits that did not see that fire (five folds, by fire). The test is the 44 fires of
2020-2021, with the fits from all training fires, as in E73 and E78.

Scores on the 1,279 test days: Brier score and AUC of the four forecasters; differences with a 5-95 % interval
from 2,000 resamples of fires. Beside them, the same on FEDS's record of the campaign's six.

Second part, from results already on disk: for each of E75's 37 test fires, the Brier skill of the table split
by the weather fit's call minus the skill of the table split by "grew yesterday", against the fire's history-only
AUC. If weather earns its place on the unpredictable fires only, that difference falls as the AUC rises.

Usage: python exp_r9_e79.py [--check] [--table]
Writes: results/experiments/exp79_follow_the_leader.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp79_follow_the_leader.json"
WARM = 5
BOOT = 2000
H, HW = slice(2, 2 + len(e73.HISTORY)), slice(2, None)
NAMES = (("history", "History only"), ("weather", "History + weather"), ("leader", "Follow the leader (primary)"),
         ("switch", "Switch on history's running error"))


def fit(tables):
    from sklearn.ensemble import HistGradientBoostingClassifier
    tr = np.vstack(tables)
    y = tr[:, 1] >= e73.GROWS
    return (HistGradientBoostingClassifier(random_state=0).fit(tr[:, H], y),
            HistGradientBoostingClassifier(random_state=0).fit(tr[:, HW], y))


def forecasts(fits, t):
    return fits[0].predict_proba(t[:, H])[:, 1], fits[1].predict_proba(t[:, HW])[:, 1]


def running(p, y):
    """Mean squared error of `p` over the fire's days before each day (nan on the first)."""
    e = (p - y) ** 2
    out = np.full(len(p), np.nan)
    out[1:] = np.cumsum(e)[:-1] / np.arange(1, len(p))
    return out


def leader(ph, pw, y, default_weather):
    rh, rw = running(ph, y), running(pw, y)
    use_w = np.where(np.arange(len(y)) < WARM, default_weather, rw < rh)
    return np.where(use_w, pw, ph), use_w


def switch(ph, pw, y, cut):
    use_w = (np.arange(len(y)) >= WARM) & (running(ph, y) > cut)
    return np.where(use_w, pw, ph), use_w


def brier(p, y):
    return float(((p - y) ** 2).mean())


def choose_on_training(train):
    """Out-of-fold forecasts for every training fire (five folds by fire), then the warm-up default and the cut
    that score best on them."""
    keys = sorted(train)
    folds = [keys[i::5] for i in range(5)]
    days = {}
    for held in folds:
        fits = fit([train[k] for k in keys if k not in held])
        for k in held:
            t = train[k]
            ph, pw = forecasts(fits, t)
            days[k] = (ph, pw, (t[:, 1] >= e73.GROWS).astype(float))
    pool = lambda f: np.mean(np.concatenate([f(*v) for v in days.values()]))  # noqa: E731
    default_weather = bool(pool(lambda ph, pw, y: (pw - y) ** 2) < pool(lambda ph, pw, y: (ph - y) ** 2))
    cuts = np.round(np.arange(0.02, 0.401, 0.02), 2)
    score = [pool(lambda ph, pw, y, cut=cut: (switch(ph, pw, y, cut)[0] - y) ** 2) for cut in cuts]
    return default_weather, float(cuts[int(np.argmin(score))]), {
        "brier_history": float(pool(lambda ph, pw, y: (ph - y) ** 2)),
        "brier_weather": float(pool(lambda ph, pw, y: (pw - y) ** 2)),
        "brier_leader": float(pool(lambda ph, pw, y: (leader(ph, pw, y, default_weather)[0] - y) ** 2)),
        "brier_switch_by_cut": dict(zip(map(str, cuts), map(float, score)))}


def per_fire(fits, t, default_weather, cut):
    ph, pw = forecasts(fits, t)
    y = (t[:, 1] >= e73.GROWS).astype(float)
    pl, used_l = leader(ph, pw, y, default_weather)
    ps, used_s = switch(ph, pw, y, cut)
    return {"y": y, "history": ph, "weather": pw, "leader": pl, "switch": ps, "leader_w": used_l, "switch_w": used_s}


def run(check=False):
    fires = e73.load()
    train = {k: t for k, (y, t) in fires.items() if y in e73.TRAIN_YEARS and len(t)}
    test = {k: t for k, (y, t) in fires.items() if y in e73.TEST_YEARS and len(t)}
    default_weather, cut, training = choose_on_training(train)
    fits = fit(list(train.values()))
    rows = {k: per_fire(fits, t, default_weather, cut) for k, t in test.items()}
    n = sum(len(r["y"]) for r in rows.values())
    picks = {a: int(sum(r[a + "_w"].sum() for r in rows.values())) for a in ("leader", "switch")}
    if check:
        print(f"chosen on the training fires: warm-up default {'history + weather' if default_weather else 'history'}"
              f", cut {cut}; training out-of-fold Brier: history {training['brier_history']:.4f}, weather "
              f"{training['brier_weather']:.4f}, leader {training['brier_leader']:.4f}, switch at the cut "
              f"{training['brier_switch_by_cut'][str(cut)]:.4f}")
        print(f"{len(test)} test fires, {n} days; days on which the weather-aware fit is used: follow the leader "
              f"{picks['leader']}, switch {picks['switch']}")
        return None
    cat = lambda rs, a: np.concatenate([r[a] for r in rs])  # noqa: E731

    def scores(rs):
        y = cat(rs, "y")
        return {a: (brier(cat(rs, a), y), e73.auc(cat(rs, a), y.astype(bool))) for a, _ in NAMES}

    full = scores(list(rows.values()))
    rng = np.random.default_rng(0)
    keys = list(rows)
    boot = []
    for _ in range(BOOT):
        s = scores([rows[keys[j]] for j in rng.integers(0, len(keys), len(keys))])
        boot.append([[s[a][0] for a, _ in NAMES], [s[a][1] for a, _ in NAMES]])
    boot = np.array(boot)                      # resample, (brier, auc), forecaster
    idx = {a: i for i, (a, _) in enumerate(NAMES)}
    diff = lambda a, b, m: np.percentile(boot[:, m, idx[a]] - boot[:, m, idx[b]], [5, 95]).tolist()  # noqa: E731
    fire_brier = {k: {a: brier(r[a], r["y"]) for a, _ in NAMES} for k, r in rows.items()}
    index = json.loads((e73.DATA / "index.json").read_text())
    six = {f["campaign_name"]: per_fire(fits, e73.fire_days(f), default_weather, cut)
           for f in index["fires"] if f.get("campaign_fire")}
    # Second part: E75's per-fire skills against the fire's history-only AUC.
    e75 = json.loads((c.EXP / "exp75_probability_rings.json").read_text())["fires"]
    pairs = []
    for k, v in e75.items():
        y = rows[k]["y"].astype(bool)
        if y.any() and not y.all():
            pairs.append((e73.auc(rows[k]["history"], y), v["skill"]["rim_weather"] - v["skill"]["rim_yesterday"]))
    pairs = np.array(pairs)
    from scipy.stats import spearmanr
    res = {"chosen": {"default_weather": default_weather, "cut": cut, "warm": WARM, **training},
           "fires": len(test), "days": n, "days_weather_used": picks,
           "scores": {a: {"brier": full[a][0], "auc": full[a][1]} for a, _ in NAMES},
           "leader_minus": {b: {"brier": full["leader"][0] - full[b][0], "brier_ci": diff("leader", b, 0),
                                "auc": full["leader"][1] - full[b][1], "auc_ci": diff("leader", b, 1)}
                            for b in ("history", "weather", "switch")},
           "switch_minus": {b: {"brier": full["switch"][0] - full[b][0], "brier_ci": diff("switch", b, 0)}
                            for b in ("history", "weather")},
           "fires_leader_worse_than_history": int(sum(v["leader"] > v["history"] + 0.005 for v in fire_brier.values())),
           "fires_weather_worse_than_history": int(sum(v["weather"] > v["history"] + 0.005
                                                       for v in fire_brier.values())),
           "six": {name: {a: brier(r[a], r["y"]) for a, _ in NAMES} | {"days": len(r["y"])}
                   for name, r in six.items()},
           "six_pooled": {a: s[0] for a, s in scores(list(six.values())).items()},
           "e75": {"fires": len(pairs), "rho": float(spearmanr(pairs[:, 0], pairs[:, 1])[0]),
                   "median_diff_low_auc": float(np.median(pairs[pairs[:, 0] < np.median(pairs[:, 0]), 1])),
                   "median_diff_high_auc": float(np.median(pairs[pairs[:, 0] >= np.median(pairs[:, 0]), 1]))}}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(r):
    ch = r["chosen"]
    print(f"\nChosen on the training fires (out of fold): warm-up default "
          f"{'history + weather' if ch['default_weather'] else 'history'}; cut {ch['cut']}; first {ch['warm']} days "
          "of a fire are warm-up")
    print(f"\n{r['fires']} test fires of 2020-2021, {r['days']} days\n")
    print("| Forecaster | Brier score | AUC | Days it uses the weather-aware fit |")
    print("|---|---|---|---|")
    used = {"history": 0, "weather": r["days"], **r["days_weather_used"]}
    for a, label in NAMES:
        print(f"| {label} | {r['scores'][a]['brier']:.4f} | {r['scores'][a]['auc']:.3f} | {used[a]} |")
    print("\nFollow the leader against the others (below zero on Brier and above zero on AUC favour the leader; "
          "5-95 % over resampled fires)\n")
    print("| Against | Brier difference | AUC difference |")
    print("|---|---|---|")
    lab = dict(NAMES)
    for b, v in r["leader_minus"].items():
        print(f"| {lab[b]} | {v['brier']:+.4f} ({v['brier_ci'][0]:+.4f} to {v['brier_ci'][1]:+.4f}) "
              f"| {v['auc']:+.3f} ({v['auc_ci'][0]:+.3f} to {v['auc_ci'][1]:+.3f}) |")
    print(f"\nFires on which a forecaster's Brier score is more than 0.005 worse than the history-only fit's: "
          f"history + weather {r['fires_weather_worse_than_history']} of {r['fires']}, follow the leader "
          f"{r['fires_leader_worse_than_history']}")
    print("\nThe campaign's six on FEDS's record: Brier score\n")
    print("| Fire | Days | " + " | ".join(label for _, label in NAMES) + " |")
    print("|---|---|" + "---|" * len(NAMES))
    for name in sorted(r["six"]):
        v = r["six"][name]
        print(f"| {name.split('_')[0]} | {v['days']} | " + " | ".join(f"{v[a]:.3f}" for a, _ in NAMES) + " |")
    print("| All six | | " + " | ".join(f"{r['six_pooled'][a]:.3f}" for a, _ in NAMES) + " |")
    e = r["e75"]
    print(f"\nE75's tables, fire by fire ({e['fires']} fires): skill of the weather split minus the yesterday "
          f"split, against the fire's history-only AUC: rank correlation {e['rho']:+.2f}; median difference on the "
          f"half of fires with the lower AUC {e['median_diff_low_auc']:+.4f}, on the half with the higher "
          f"{e['median_diff_high_auc']:+.4f}")
    lm = r["leader_minus"]
    ok = lm["history"]["brier_ci"][1] < 0 and lm["weather"]["brier"] <= 0
    print(f"\nThe gate: follow the leader has a lower Brier score than the history-only fit with the interval "
          f"excluding zero ({lm['history']['brier']:+.4f}, to {lm['history']['brier_ci'][1]:+.4f}) and is not "
          f"above the weather-aware fit's ({lm['weather']['brier']:+.4f}) -> {'passes' if ok else 'fails'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true",
                   help="print what is chosen on the training fires and how often each fit is used; no test score")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        res = run(args.check)
        if res:
            tables(res)
