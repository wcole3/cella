#!/usr/bin/env python
"""After E95 (not pre-registered): is the pack's gain the model, or a weak reference table?

E94, E95: on the pack a table reading distance x the model's probability gains +0.03 over distance, at 30 m and at
120 m. Both tables are counted on four or five other fires. diag_r9_e95_same_fires.py: scored that way, the same
fires in FEDS form gain as much, where E92's tables counted on 47 fires gave +0.006 on 44 unseen fires. A table from
four fires is a poor forecast of a fifth (Buck's is below "no growth"), and a map from a filter fitted to the fire's
own recent growth can repair that without knowing anything about place.

Here the pack's runs are read by tables counted on the 47 pre-fire FEDS fires of 2017-2019 (E88's default-filter
runs and E92's amount-weighted runs at 125 m, split by whether the fire grew the day before, as E88): the distance
table, and distance x the model's probability of the same filter. No campaign fire is among the 47. Primary: the
pack at 120 m (E95), the grain the tables were counted at; the 30 m runs (E76, E94) beside it.

Usage: python diag_r9_e95_big_table.py
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diag_r9_e94_hundred as hundred  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402


def big_tables(arm):
    """[lead][state] -> (distance table, distance x probability table) from the 47 training fires' runs."""
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    data = {k: [hundred.load(hundred.ARMS[arm] / f"{k}_lead3_seed{s}.json", k) for s in e88.SEEDS] for k in train}
    out = {}
    for lead in r9.LEADS:
        seen = [w for k in train for d in data[k] for w in d[lead]]
        out[lead] = []
        for s in range(3):
            part = seen if s == 0 else [w for w in seen if w[3] == s]
            n, b = sum(w[0] for w in part), sum(w[1] for w in part)
            dist = hundred.share(b.sum(1), n.sum(1))
            out[lead].append((dist, np.where(n >= e88.MIN_CELLS, hundred.share(b, n), dist[:, None])))
    return out


def pack_forecasts(grain, arm, fire, seed):
    """Per lead: the fire's forecasts as (cells, burned, state)."""
    variant = e95.GRAINS[grain][1]
    rep = json.loads(e95.report(grain, arm, fire, seed).read_text())
    st = e88.states(variant, fire)
    end = json.loads((c.scenario_root(variant) / fire / "truth.json").read_text())["observed_at"][-1] + 1e-6
    out = {lead: [] for lead in r9.LEADS}
    for p in rep["lead"]["probability"]:
        if p["hours"] <= end:
            out[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float),
                                   st[p["issued_hours"]]))
    return out


if __name__ == "__main__":
    four = json.loads((c.EXP / e95.OUT).read_text())
    tabs = {arm: big_tables(arm) for arm in hundred.ARMS}
    for grain in (120, 30):
        print(f"\nThe pack at {grain} m read by tables from 47 FEDS fires at 125 m: default filter / amount weights\n")
        print("| Fire | Lead | Distance table, 47 fires | Distance x probability, 47 fires | Gain | Halves of the "
              "forecasts (amount weights): even, odd | Gain with four-fire tables (E95) | Four-fire distance table |")
        print("|---|---|---|---|---|---|---|---|")
        gains = {arm: {lead: [] for lead in r9.LEADS} for arm in hundred.ARMS}
        for f in e95.FIRES:
            for lead in r9.LEADS:
                row, halves = {}, []
                for arm in hundred.ARMS:
                    per_seed, per_half = [], [[], []]
                    for s in range(5):
                        ws = pack_forecasts(grain, arm, f, s)[lead]

                        def skills(part):
                            e = np.zeros(2)
                            for n, b, state in part:
                                dist, both = tabs[arm][lead][state]
                                nr, br = n.sum(1), b.sum(1)
                                e += [float((br * (1 - dist) ** 2 + (nr - br) * dist ** 2).sum()), e88.sse(n, b, both)]
                            return 1 - e / sum(w[1].sum() for w in part)

                        per_seed.append(skills(ws))
                        for h in (0, 1):
                            x = skills(ws[h::2])
                            per_half[h].append(x[1] - x[0])
                    row[arm] = np.mean(per_seed, 0)
                    gains[arm][lead].append(row[arm][1] - row[arm][0])
                    if arm == "amount":
                        halves = [statistics.mean(h) for h in per_half]
                pair = lambda g: " / ".join(f"{g(arm):+.3f}" for arm in hundred.ARMS)  # noqa: E731
                print(f"| {r9.name(f)} | {lead} | {pair(lambda a: row[a][0])} | {pair(lambda a: row[a][1])} "
                      f"| {pair(lambda a: row[a][1] - row[a][0])} | {halves[0]:+.3f}, {halves[1]:+.3f} "
                      f"| {pair(lambda a: four[f'{grain}|{a}|{f}|{lead}']['gain'])} "
                      f"| {four[f'{grain}|amount|{f}|{lead}']['distance']:+.3f} |")
        for lead in r9.LEADS:
            print(f"| median of five | {lead} | | | "
                  + " / ".join(f"{statistics.median(gains[arm][lead]):+.3f}" for arm in hundred.ARMS) + " | | | |")

    # The campaign fires in FEDS form (125 m, FEDS perimeters, gridMET wind) read by the same tables, and whether
    # the gain on the 44 unseen fires goes with a fire's size.
    from scipy.stats import spearmanr  # noqa: E402
    import exp_r9_e73 as e73  # noqa: E402
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
    camp = {f["campaign_name"]: k for k, f in index.items() if f["campaign_name"]}
    data = {arm: {k: [hundred.load(d / f"{k}_lead3_seed{s}.json", k) for s in e88.SEEDS] for k in index}
            for arm, d in hundred.ARMS.items()}
    print("\nThe same fires in FEDS form (125 m) read by the same 47-fire tables: gain of distance x probability over "
          "distance, default filter / amount weights (FEDS's Bear is the whole North Complex)\n")
    print("| Fire | " + " | ".join(f"Lead {lead}" for lead in r9.LEADS) + " |")
    print("|---|" + "---|" * len(r9.LEADS))
    sc = {arm: {lead: hundred.score(data[arm], train, list(camp.values()), lead) for lead in r9.LEADS}
          for arm in hundred.ARMS}
    for f in e95.FIRES:
        print(f"| {r9.name(f)} | " + " | ".join(
            " / ".join(f"{sc[arm][lead][camp[f]][2] - sc[arm][lead][camp[f]][0]:+.3f}" for arm in hundred.ARMS)
            for lead in r9.LEADS) + " |")
    print("\nOn the 44 unseen fires: rank correlation of the gain with the cells that burned in the fire's forecasts "
          "(amount weights)\n")
    for lead in r9.LEADS:
        s44 = hundred.score(data["amount"], train, test, lead)
        gain = [v[2] - v[0] for v in s44.values()]
        size = [np.mean([sum(w[1].sum() for w in d[lead]) for d in data["amount"][k]]) for k in s44]
        print(f"lead {lead}: {spearmanr(gain, size)[0]:+.2f} over {len(gain)} fires; median gain {np.median(gain):+.4f}")
