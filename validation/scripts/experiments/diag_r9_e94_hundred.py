#!/usr/bin/env python
"""After E94 (not pre-registered; TEST_PLAN rule 10): the second sample for "what the model adds to a distance
table is how much, not where".

diag_r9_e94_amount_or_place.py, on the pack's six fires: with the default filter a distance table scaled to the
model's own expected count (one number per forecast) scores as well as the table that reads every cell's
probability; with amount weights the full map adds to its own sum at two and three observations ahead. The same
forecasts on runs that share nothing with those: the model on the FEDS fires at 125 m (E88's default filter and
E92's confirmed amount-weighted arm, five seeds each), tables counted on the 47 fires of 2017-2019 and scored on
the 44 of 2020-2021, all split by whether the fire grew the day before, as E88:

  distance                E88's reference
  distance, model's sum   the distance table scaled, forecast by forecast, to the model's expected count times
                          the ratio burned / expected on the training fires
  distance x probability  E88's primary
  distance, true amount   the distance table scaled to each forecast's true count (a ceiling)

Usage: python diag_r9_e94_hundred.py
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

ARMS = {"default": c.EXP / "exp88_model_hundred", "amount": c.EXP / "exp90_confirm_amount_floor_b3"}
KINDS = ("distance", "sum", "both", "true")


def load(path, key):
    """Per lead, the fire's forecasts: (cells, burned) by distance row and probability column, the model's expected
    count, the day-before state."""
    rep = json.loads(Path(path).read_text())
    st = e88.states(e88.VARIANT, key)
    out = {lead: [] for lead in r9.LEADS}
    for p in rep["lead"]["probability"]:
        out[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float), p["expected"],
                               st[p["issued_hours"]]))
    return out


def share(b, n):
    return np.where(n > 0, b / np.maximum(n, 1), 0.0)


def score(data, train, test, lead):
    """{fire: skill by kind, mean over seeds} on the test fires with at least five forecasts."""
    seen = [w for k in train for d in data[k] for w in d[lead]]
    dist, both = [], []
    for s in range(3):
        part = seen if s == 0 else [w for w in seen if w[3] == s]       # the first-day table pools every day
        n, b = sum(w[0] for w in part), sum(w[1] for w in part)
        dist.append(share(b.sum(1), n.sum(1)))
        both.append(np.where(n >= e88.MIN_CELLS, share(b, n), dist[s][:, None]))
    ratio = sum(w[1].sum() for w in seen) / sum(w[2] for w in seen)
    out = {}
    for k in test:
        per_seed = []
        for d in data[k]:
            burned = sum(w[1].sum() for w in d[lead])
            if len(d[lead]) < e88.MIN_FORECASTS or burned <= 0:
                continue
            e = np.zeros(len(KINDS))
            for n, b, expected, s in d[lead]:
                nr, br = n.sum(1), b.sum(1)
                err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
                e += [err(dist[s]), err(e76.scaled(dist[s], nr, ratio * expected)), e88.sse(n, b, both[s]),
                      err(e76.scaled(dist[s], nr, br.sum()))]
            per_seed.append(1 - e / burned)
        if per_seed:
            out[k] = np.mean(per_seed, 0)
    return out


if __name__ == "__main__":
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
    print(f"\nTables from {len(train)} fires of 2017-2019; Brier skill over \"no growth\" on the fires of 2020-2021\n")
    print("| Filter | Lead | Fires | Distance: median | Distance, model's sum | Distance x probability | Distance, true "
          "amount | How much (sum - distance): median, fires above zero | All of the map (probability - distance) "
          "| Where (probability - sum): median (quartiles), fires above zero |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for arm, d in ARMS.items():
        data = {k: [load(d / f"{k}_lead3_seed{s}.json", k) for s in e88.SEEDS] for k in index}
        for lead in r9.LEADS:
            x = np.array(list(score(data, train, test, lead).values()))
            med = np.median(x, 0)
            much, whole, where = x[:, 1] - x[:, 0], x[:, 2] - x[:, 0], x[:, 2] - x[:, 1]
            q = np.percentile(where, [25, 50, 75])
            print(f"| {arm} | {lead} | {len(x)} | {med[0]:+.3f} | {med[1]:+.3f} | {med[2]:+.3f} | {med[3]:+.3f} "
                  f"| {np.median(much):+.4f}, {(much > 0).sum()} | {np.median(whole):+.4f}, {(whole > 0).sum()} "
                  f"| {q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(where > 0).sum()} |")
