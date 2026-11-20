#!/usr/bin/env python
"""After E94 (not pre-registered): is what the model adds to a distance table knowledge of how much, or of where?

E94: a table reading distance x the model's probability gains more over distance alone under amount weights than
under the default filter, on six fires of six. The odds that the model's higher-rated cells burn, within one
forecast and one distance row, did not rise (diag_r9_e94_by_seed.py). So the rise may be the model knowing the
day's amount, which a table of distance alone cannot know. Forecasts that take less and less from the model, each
with tables counted on the other five fires of the same arm (all seeds) and scored on the held-out fire:

  distance                the reference
  distance x yesterday    split by whether the fire grew the day before the forecast (E75's split; no model)
  distance, yesterday's   the distance table, scaled forecast by forecast so that its expected count is the cells
  amount                  the fire gained over the observation before the forecast, times the lead, times the
                          ratio burned / that count on the other five fires (a fire's first forecast: unscaled).
                          Persistence of amount: no model
  distance, model's sum   the distance table, scaled forecast by forecast so that its expected count of burned
                          cells is the model's own (the sum of its probabilities, times the ratio burned / expected
                          on the other five fires): one number from the model per forecast
  distance x probability  E76's and E94's table: every cell's probability from the model
  true amount             the distance table scaled to each forecast's true count (a ceiling: no forecast knows it)

"Where" is what distance x probability scores above distance with the model's sum. It is also given on the
even-numbered and odd-numbered forecasts of each fire (rule 10).

Usage: python diag_r9_e94_amount_or_place.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e94 as e94  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402



def growth_before(fire):
    """Cells gained over the observation before each issue hour (None at the first)."""
    root = c.scenario_root(r9.VARIANT) / fire
    truth = json.loads((root / "truth.json").read_text())
    arrival, obs = np.array(truth["arrival_hours"]), truth["observed_at"]
    area = [int(((arrival >= 0) & (arrival <= t)).sum()) for t in obs]
    return {obs[k]: (area[k] - area[k - 1] if k else None) for k in range(len(obs))}


def load(arm, fire, seed, state, before):
    """Per lead, the fire's forecasts in order: (cells, burned) by distance row and probability column, the
    model's expected count, the day-before state, and the cells gained the observation before times the lead."""
    rep = json.loads((e94.ARMS[arm] / f"{fire}_lead3_seed{seed}.json").read_text())
    end = e94.last_hour(fire) + 1e-6
    out = {lead: [] for lead in r9.LEADS}
    for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
        if p["hours"] <= end:
            out[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float),
                                   p["expected"], state[(p["issued_hours"], p["hours"])],
                                   None if before[p["issued_hours"]] is None else before[p["issued_hours"]] * p["lead"]))
    return out


def share(b, n):
    return np.where(n > 0, b / np.maximum(n, 1), 0.0)


def score(data, fire, lead):
    """Squared error of each kind of forecast on each of `fire`'s forecasts: per seed, a list of (sse by kind,
    burned)."""
    others = [w for g in c.FIRES if g != fire for d in data[g] for w in d[lead]]
    cells, burned = sum(w[0] for w in others), sum(w[1] for w in others)
    by_dist = share(burned.sum(1), cells.sum(1))
    both = np.where(cells >= e76.MIN_CELLS, share(burned, cells), by_dist[:, None])
    by_state = []
    for s in range(3):
        n = sum((w[0].sum(1) for w in others if w[3] == s), np.zeros_like(by_dist))
        b = sum((w[1].sum(1) for w in others if w[3] == s), np.zeros_like(by_dist))
        by_state.append(np.where(n >= e76.MIN_CELLS, share(b, n), by_dist))
    ratio = burned.sum() / sum(w[2] for w in others)
    seen = [w for w in others if w[4] is not None]
    persist = sum(w[1].sum() for w in seen) / max(sum(w[4] for w in seen), 1)
    out = []
    for d in data[fire]:
        rows = []
        for n, b, expected, state, before in d[lead]:
            nr, br = n.sum(1), b.sum(1)
            err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
            rows.append(([err(by_dist), err(by_state[state]), err(e76.scaled(by_dist, nr, ratio * expected)),
                          e76.hist_sse(n, b, both), err(e76.scaled(by_dist, nr, br.sum())),
                          err(by_dist if before is None else e76.scaled(by_dist, nr, persist * before))], br.sum()))
        out.append(rows)
    return out


def skills(per_seed, pick=slice(None)):
    """Mean over seeds of the Brier skill of each kind over the chosen forecasts."""
    return np.mean([1 - np.sum([r[0] for r in rows[pick]], 0) / sum(r[1] for r in rows[pick]) for rows in per_seed], 0)


if __name__ == "__main__":
    res = {}
    for arm in e94.ARMS:
        state = {f: {(r["issued_hours"], r["hours"]): r["split"] for r in e76.pack_issues(f)} for f in c.FIRES}
        data = {f: [load(arm, f, s, state[f], growth_before(f)) for s in range(5)] for f in c.FIRES}
        res[arm] = {f: {lead: score(data, f, lead) for lead in r9.LEADS} for f in c.FIRES}

    for lead in r9.LEADS:
        print(f"\n{lead} observation(s) ahead. Brier skill over \"no growth\", tables from the other five fires: "
              "default filter / amount weights\n")
        print("| Fire | Distance | Distance x yesterday | Distance, yesterday's amount | Distance, model's sum | Distance x probability | "
              "Distance, true amount | How much (sum - distance) | Model's sum - yesterday's amount | Where (probability - sum) | Where, even-numbered "
              "forecasts | Where, odd-numbered |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for f in c.FIRES:
            s = {arm: skills(res[arm][f][lead]) for arm in e94.ARMS}
            ev = {arm: skills(res[arm][f][lead], slice(0, None, 2)) for arm in e94.ARMS}
            od = {arm: skills(res[arm][f][lead], slice(1, None, 2)) for arm in e94.ARMS}
            pair = lambda g: " / ".join(f"{g(arm):+.3f}" for arm in e94.ARMS)  # noqa: E731
            print(f"| {r9.name(f)} | {s['default'][0]:+.3f} | {pair(lambda a: s[a][1])} | {s['default'][5]:+.3f} "
                  f"| {pair(lambda a: s[a][2])} "
                  f"| {pair(lambda a: s[a][3])} | {pair(lambda a: s[a][4])} | {pair(lambda a: s[a][2] - s[a][0])} "
                  f"| {pair(lambda a: s[a][2] - s[a][5])} "
                  f"| {pair(lambda a: s[a][3] - s[a][2])} | {pair(lambda a: ev[a][3] - ev[a][2])} "
                  f"| {pair(lambda a: od[a][3] - od[a][2])} |")
