#!/usr/bin/env python
"""E96 (Round 9, DS-048): where, or how much? A table that reads only the rank. TEST_PLAN v3.35.

E94, E95: a table reading distance x the amount-weighted model's
probability beats distance by +0.02 to +0.03 on the pack, whatever the
grain and whichever fires the tables are counted on. E94's attempt to
say whether that is knowledge of place or of amount (a table scaled to
the model's expected count) agreed with itself on the pack and not on the
hundred fires.

A cleaner cut. Within one forecast and one distance row every cell has a
rank: the share of that row's cells the model rates strictly lower. The
rank says which cells at this distance the model prefers and nothing
about how much it expects to burn: every forecast and every row has the
same ranks to give out. Three tables, all counted the same way and split
by whether the fire grew the day before (as E88):

  distance                 the reference
  distance x rank          five rank classes: 0 (nothing rated lower: where the model has zeros, its zeros);
                           up to 0.5; up to 0.8; up to 0.95; above. Where: place only
  distance x probability   E88's and E94's table: place and amount together

No model run: the stored reports of E88 and E92's confirmation (FEDS fires
at 125 m), E95 (the pack at 120 m) and E76 and E94 (the pack at 30 m).
Tables from the 47 pre-fire FEDS fires of 2017-2019; scored on the pack's
five pre-fire fires at 120 m (primary), at 30 m, and on the 44 FEDS fires
of 2020-2021. Both filters.

Usage: python exp_r9_e96.py [--check]
Writes: results/experiments/exp96_rank_table.json
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diag_r9_e94_hundred as hundred  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp96_rank_table.json"
EDGES = (0.5, 0.8, 0.95)                       # rank classes: 0 | (0, 0.5] | (0.5, 0.8] | (0.8, 0.95] | (0.95, 1)
CLASSES = len(EDGES) + 2
GATE_SHARE = 0.5


def by_rank(n, b):
    """(cells, burned) by distance row and probability column -> by distance row and rank class."""
    tot = n.sum(1, keepdims=True)
    below = np.where(tot > 0, (np.cumsum(n, 1) - n) / np.maximum(tot, 1), 0.0)
    cls = np.where(below <= 0, 0, 1 + np.searchsorted(EDGES, below, side="left"))
    rn, rb = np.zeros((n.shape[0], CLASSES)), np.zeros((n.shape[0], CLASSES))
    for k in range(CLASSES):
        rn[:, k] = np.where(cls == k, n, 0).sum(1)
        rb[:, k] = np.where(cls == k, b, 0).sum(1)
    return rn, rb


def build(forecasts):
    """Tables by state from forecasts (cells, burned, state): the distance row's share, distance x rank and
    distance x probability, the last two falling back to the row where a bin has under 200 cells. State 0 (a
    fire's first forecast) pools every day, as E83."""
    out = []
    for s in range(3):
        part = forecasts if s == 0 else [w for w in forecasts if w[2] == s]
        n, b = sum(w[0] for w in part), sum(w[1] for w in part)
        rn, rb = (sum(x) for x in zip(*(by_rank(w[0], w[1]) for w in part)))
        dist = hundred.share(b.sum(1), n.sum(1))
        out.append((dist, np.where(rn >= e88.MIN_CELLS, hundred.share(rb, rn), dist[:, None]),
                    np.where(n >= e88.MIN_CELLS, hundred.share(b, n), dist[:, None])))
    return out


def skills(forecasts, tables):
    """Brier skill over "no growth" of the three tables on these forecasts."""
    e = np.zeros(3)
    for n, b, state in forecasts:
        dist, rank, prob = tables[state]
        nr, br = n.sum(1), b.sum(1)
        rn, rb = by_rank(n, b)
        e += [float((br * (1 - dist) ** 2 + (nr - br) * dist ** 2).sum()), e88.sse(rn, rb, rank), e88.sse(n, b, prob)]
    return 1 - e / sum(w[1].sum() for w in forecasts)


def feds(arm):
    """{key: per seed, per lead, forecasts} for every FEDS-form scenario of this filter."""
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    return index, {k: [{lead: [(n, b, s) for n, b, _, s in ws]
                        for lead, ws in hundred.load(hundred.ARMS[arm] / f"{k}_lead3_seed{seed}.json", k).items()}
                       for seed in e88.SEEDS] for k in index}


def pack(grain, arm, fire):
    """Per seed, per lead, the pack fire's forecasts as (cells, burned, state), read by its last observation."""
    variant = e95.GRAINS[grain][1]
    st = e88.states(variant, fire)
    end = json.loads((c.scenario_root(variant) / fire / "truth.json").read_text())["observed_at"][-1] + 1e-6
    out = []
    for seed in range(5):
        rep = json.loads(e95.report(grain, arm, fire, seed).read_text())
        d = {lead: [] for lead in r9.LEADS}
        for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
            if p["hours"] <= end:
                d[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float),
                                     st[p["issued_hours"]]))
        out.append(d)
    return out


def run(check=False):
    res = {"pack": {}, "feds": {}, "train": {}}
    for arm in hundred.ARMS:
        index, data = feds(arm)
        train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
        test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
        tabs = {lead: build([w for k in train for d in data[k] for w in d[lead]]) for lead in r9.LEADS}
        for lead in r9.LEADS:
            # in sample, on the fires the tables were counted on: only to see that the instrument runs
            x = [np.mean([skills(d[lead], tabs[lead]) for d in data[k]], 0) for k in train
                 if len(data[k][0][lead]) >= e88.MIN_FORECASTS and sum(w[1].sum() for w in data[k][0][lead]) > 0]
            res["train"][f"{arm}|{lead}"] = np.array(x).tolist()
        if check:
            continue
        for lead in r9.LEADS:
            for k in test:
                if len(data[k][0][lead]) >= e88.MIN_FORECASTS and sum(w[1].sum() for w in data[k][0][lead]) > 0:
                    res["feds"][f"{arm}|{k}|{lead}"] = np.mean([skills(d[lead], tabs[lead]) for d in data[k]], 0).tolist()
        for grain in (120, 30):
            runs = {f: pack(grain, arm, f) for f in e95.FIRES}
            for f in e95.FIRES:
                others = [g for g in e95.FIRES if g != f]
                for lead in r9.LEADS:
                    four = build([w for g in others for d in runs[g] for w in d[lead]])
                    res["pack"][f"{grain}|{arm}|{f}|{lead}"] = {
                        "big": np.mean([skills(d[lead], tabs[lead]) for d in runs[f]], 0).tolist(),
                        "even": np.mean([skills(d[lead][0::2], tabs[lead]) for d in runs[f]], 0).tolist(),
                        "odd": np.mean([skills(d[lead][1::2], tabs[lead]) for d in runs[f]], 0).tolist(),
                        "four": np.mean([skills(d[lead], four) for d in runs[f]], 0).tolist()}
    if not check:
        (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res, check=False):
    arms = list(hundred.ARMS)
    print("\nIn sample, on the 47 fires the tables are counted on (the instrument only): median gain over distance, "
          "default filter / amount weights\n")
    print("| Lead | Fires | Distance x rank | Distance x probability |")
    print("|---|---|---|---|")
    for lead in r9.LEADS:
        x = {arm: np.array(res["train"][f"{arm}|{lead}"]) for arm in arms}
        print(f"| {lead} | {len(x[arms[0]])} | " + " / ".join(f"{np.median(x[a][:, 1] - x[a][:, 0]):+.4f}" for a in arms)
              + " | " + " / ".join(f"{np.median(x[a][:, 2] - x[a][:, 0]):+.4f}" for a in arms) + " |")
    if check:
        return
    pair = lambda g: " / ".join(f"{g(a):+.3f}" for a in arms)  # noqa: E731
    for grain, which, label in ((120, "big", "tables from 47 FEDS fires"), (30, "big", "tables from 47 FEDS fires"),
                                (120, "four", "tables from the other four pack fires")):
        print(f"\nThe pack at {grain} m, {label}: gain over distance, default filter / amount weights\n")
        print("| Fire | Lead | Where: distance x rank | Where and how much: distance x probability | Share of the "
              "gain that is where (amount weights) | Where, even-, odd-numbered forecasts (amount weights) |")
        print("|---|---|---|---|---|---|")
        med = {lead: {a: [] for a in arms} for lead in r9.LEADS}
        for f in e95.FIRES:
            for lead in r9.LEADS:
                v = {a: res["pack"][f"{grain}|{a}|{f}|{lead}"] for a in arms}
                w, full = v["amount"][which][1] - v["amount"][which][0], v["amount"][which][2] - v["amount"][which][0]
                halves = ", ".join(f"{v['amount'][h][1] - v['amount'][h][0]:+.3f}" for h in ("even", "odd"))
                for a in arms:
                    med[lead][a].append((v[a][which][1] - v[a][which][0], v[a][which][2] - v[a][which][0]))
                print(f"| {r9.name(f)} | {lead} | {pair(lambda a: v[a][which][1] - v[a][which][0])} "
                      f"| {pair(lambda a: v[a][which][2] - v[a][which][0])} "
                      f"| {(f'{w / full:.0%}' if full > 0 else 'no gain')} | {halves if which == 'big' else ''} |")
        for lead in r9.LEADS:
            print(f"| median of five | {lead} | " + " / ".join(f"{statistics.median(x[0] for x in med[lead][a]):+.3f}"
                                                              for a in arms)
                  + " | " + " / ".join(f"{statistics.median(x[1] for x in med[lead][a]):+.3f}" for a in arms) + " | | |")
    print("\nThe 44 FEDS fires of 2020-2021, tables from the 47: gain over distance\n")
    print("| Filter | Lead | Fires | Where: median (quartiles) | Fires above zero | Where and how much: median "
          "(quartiles) | Fires above zero |")
    print("|---|---|---|---|---|---|---|")
    for a in arms:
        for lead in r9.LEADS:
            x = np.array([v for k, v in res["feds"].items() if k.startswith(f"{a}|") and k.endswith(f"|{lead}")])
            w, full = x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]
            qw, qf = np.percentile(w, [25, 50, 75]), np.percentile(full, [25, 50, 75])
            print(f"| {a} | {lead} | {len(x)} | {qw[1]:+.4f} ({qw[0]:+.4f} to {qw[2]:+.4f}) | {(w > 0).sum()} "
                  f"| {qf[1]:+.4f} ({qf[0]:+.4f} to {qf[2]:+.4f}) | {(full > 0).sum()} |")
    lead = 3
    ok = []
    for f in e95.FIRES:
        v = res["pack"][f"120|amount|{f}|{lead}"]["big"]
        if v[1] - v[0] >= GATE_SHARE * (v[2] - v[0]) and v[2] - v[0] > 0:
            ok.append(f)
    print(f"\nThe gate, the pack at 120 m, amount weights, three observations ahead, 47-fire tables: where is at "
          f"least half of the gain on at least four of five fires ({len(ok)}: "
          f"{', '.join(r9.name(f) for f in ok) or 'none'}) -> "
          f"{'passes: mostly where' if len(ok) >= 4 else 'fails: mostly how much'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="in-sample numbers on the 47 training fires only; score nothing")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        tables(run(args.check), args.check)
