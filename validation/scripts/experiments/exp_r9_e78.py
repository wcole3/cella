#!/usr/bin/env python
"""E78 (Round 9, DS-041): where does the weather signal live? TEST_PLAN v3.16.

E73: on 44 unseen FEDS fires the day's weather adds +0.030 to the AUC of
"does the fire grow tomorrow" over the fire's own recent growth. E77: on
the campaign's six fires it adds +0.012, with FEDS's own clock and masks.
Those six are large fires where "did it grow yesterday" already ranks the
days at 0.93 to 0.95.

Idea: weather can only help on the days the fire's history leaves open.
Take E73's two fits (boosted trees on history; on history + weather;
fitted on the fires of 2016-2019) and sort every test day of 2020-2021 by
what the history-only fit says:

  sure quiet   history gives growth under 20 %
  open         20 % to 80 %
  sure grow    over 80 %

In each group: the Brier score of the history-only fit minus that of the
weather-aware fit (above zero: the weather helped), with a 5-95 %
interval from 2,000 resamples of fires. Then the share of days that are
open, on the test fires and on FEDS's record of the campaign's six.

Usage: python exp_r9_e78.py [--check]
Writes: results/experiments/exp78_weather_where.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp78_weather_where.json"
GROUPS = (("sure quiet", 0.0, 0.2), ("open", 0.2, 0.8), ("sure grow", 0.8, 1.0001))
BOOT = 2000


def fits():
    from sklearn.ensemble import HistGradientBoostingClassifier
    fires = e73.load()
    train = np.vstack([t for y, t in fires.values() if y in e73.TRAIN_YEARS and len(t)])
    h, hw = slice(2, 2 + len(e73.HISTORY)), slice(2, None)
    grows = train[:, 1] >= e73.GROWS
    clf_h = HistGradientBoostingClassifier(random_state=0).fit(train[:, h], grows)
    clf_w = HistGradientBoostingClassifier(random_state=0).fit(train[:, hw], grows)
    return fires, (lambda t: clf_h.predict_proba(t[:, h])[:, 1]), (lambda t: clf_w.predict_proba(t[:, hw])[:, 1])


def group_of(p):
    return np.digitize(p, [g[1] for g in GROUPS[1:]])


def run(check=False):
    fires, p_hist, p_wx = fits()
    test = {k: t for k, (y, t) in fires.items() if y in e73.TEST_YEARS and len(t)}
    rows = []                                       # fire index, group, outcome, history p, weather p
    for i, t in enumerate(test.values()):
        ph = p_hist(t)
        rows.append(np.column_stack([np.full(len(t), i), group_of(ph), t[:, 1] >= e73.GROWS, ph, p_wx(t)]))
    rows = np.vstack(rows)
    index = json.loads((e73.DATA / "index.json").read_text())
    six = np.vstack([e73.fire_days(f) for f in index["fires"] if f.get("campaign_fire")])
    six_group = group_of(p_hist(six))
    counts = {"test": [int((rows[:, 1] == g).sum()) for g in range(3)],
              "six": [int((six_group == g).sum()) for g in range(3)]}
    if check:
        print(f"{len(test)} test fires, {len(rows)} days; by what history says (sure quiet / open / sure grow): "
              f"{counts['test']}; the campaign's six on FEDS's record, {len(six)} days: {counts['six']}")
        return None

    def gains(r):
        out = []
        for g in range(3):
            x = r[r[:, 1] == g]
            if not len(x):
                out.append((np.nan, np.nan))
                continue
            y = x[:, 2]
            bh, bw = ((x[:, 3] - y) ** 2).mean(), ((x[:, 4] - y) ** 2).mean()
            out.append((bh - bw, bh))
        y = r[:, 2]
        out.append((((r[:, 3] - y) ** 2).mean() - ((r[:, 4] - y) ** 2).mean(), ((r[:, 3] - y) ** 2).mean()))
        return np.array(out)

    full = gains(rows)
    rng = np.random.default_rng(0)
    by_fire = [rows[rows[:, 0] == i] for i in range(len(test))]
    boot = np.array([gains(np.vstack([by_fire[j] for j in rng.integers(0, len(by_fire), len(by_fire))]))[:, 0]
                     for _ in range(BOOT)])
    # Per fire: the AUC gain against how well history alone does, for fires with ten days and both outcomes.
    per_fire = []
    for r in by_fire:
        y = r[:, 2].astype(bool)
        if len(r) >= 10 and y.any() and not y.all():
            a = e73.auc(r[:, 3], y)
            per_fire.append((a, e73.auc(r[:, 4], y) - a, len(r), float((r[:, 1] == 1).mean())))
    per_fire = np.array(per_fire)
    from scipy.stats import spearmanr
    six_y = six[:, 1] >= e73.GROWS
    six_gain = gains(np.column_stack([np.zeros(len(six)), six_group, six_y, p_hist(six), p_wx(six)]))
    res = {"fires": len(test), "days": len(rows), "counts": counts,
           "groups": {name: {"days": counts["test"][g], "grew": float(rows[rows[:, 1] == g][:, 2].mean()),
                             "brier_history": float(full[g, 1]), "gain": float(full[g, 0]),
                             "gain_ci": np.nanpercentile(boot[:, g], [5, 95]).tolist(),
                             "six_days": counts["six"][g], "six_gain": float(six_gain[g, 0])}
                      for g, (name, _, _) in enumerate(GROUPS)},
           "all": {"gain": float(full[3, 0]), "gain_ci": np.percentile(boot[:, 3], [5, 95]).tolist(),
                   "brier_history": float(full[3, 1]), "six_gain": float(six_gain[3, 0])},
           "open_over_sure": float(np.mean(boot[:, 1] > np.maximum(boot[:, 0], boot[:, 2]))),
           "per_fire": {"fires": len(per_fire),
                        "rho_gain_vs_history_auc": float(spearmanr(per_fire[:, 0], per_fire[:, 1])[0]),
                        "rho_gain_vs_open_share": float(spearmanr(per_fire[:, 3], per_fire[:, 1])[0]),
                        "rho_gain_vs_days": float(spearmanr(per_fire[:, 2], per_fire[:, 1])[0])}}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(r):
    print(f"\n{r['fires']} test fires of 2020-2021, {r['days']} days, sorted by what the history-only fit says. "
          "Gain = Brier score of the history-only fit minus the weather-aware fit's (above zero: weather helped)\n")
    print("| Days where history says | Days | Share that grew | Brier, history only | Gain from weather (5-95 %) "
          "| Share of the gain |")
    print("|---|---|---|---|---|---|")
    total = sum(v["gain"] * v["days"] for v in r["groups"].values())
    for name, v in r["groups"].items():
        print(f"| {name} | {v['days']} | {v['grew']:.0%} | {v['brier_history']:.3f} | {v['gain']:+.4f} "
              f"({v['gain_ci'][0]:+.4f} to {v['gain_ci'][1]:+.4f}) | {v['gain'] * v['days'] / total:.0%} |")
    a = r["all"]
    print(f"| all days | {r['days']} | | {a['brier_history']:.3f} | {a['gain']:+.4f} ({a['gain_ci'][0]:+.4f} to "
          f"{a['gain_ci'][1]:+.4f}) | |")
    print(f"\nShare of resamples in which the open days' gain is above both sure groups': {r['open_over_sure']:.0%}")
    t, s = r["counts"]["test"], r["counts"]["six"]
    print("\nHow many days are open\n")
    print("| Fires | Days | Sure quiet | Open | Sure grow | Gain from weather, all days | on open days |")
    print("|---|---|---|---|---|---|---|")
    print(f"| The {r['fires']} test fires | {sum(t)} | {t[0] / sum(t):.0%} | {t[1] / sum(t):.0%} | {t[2] / sum(t):.0%} "
          f"| {a['gain']:+.4f} | {r['groups']['open']['gain']:+.4f} |")
    print(f"| The campaign's six (FEDS's record) | {sum(s)} | {s[0] / sum(s):.0%} | {s[1] / sum(s):.0%} "
          f"| {s[2] / sum(s):.0%} | {a['six_gain']:+.4f} | {r['groups']['open']['six_gain']:+.4f} |")
    p = r["per_fire"]
    print(f"\nFire by fire ({p['fires']} test fires with ten days and both outcomes): rank correlation of the "
          f"weather's AUC gain with the history-only AUC {p['rho_gain_vs_history_auc']:+.2f}, with the share of "
          f"open days {p['rho_gain_vs_open_share']:+.2f}, with the number of days {p['rho_gain_vs_days']:+.2f}")
    g = r["groups"]
    ok = g["open"]["gain_ci"][0] > 0 and all(g[k]["gain_ci"][0] <= 0 <= g[k]["gain_ci"][1]
                                              for k in ("sure quiet", "sure grow"))
    print(f"\nThe gate: the gain on open days is above zero (its 5-95 % interval excludes zero) and the gain on "
          f"each sure group is not (its interval includes zero) -> {'passes' if ok else 'fails'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="print how many days fall in each group and stop (no score)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = p.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        res = run(args.check)
        if res:
            tables(res)
