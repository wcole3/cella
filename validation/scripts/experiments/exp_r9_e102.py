#!/usr/bin/env python
"""E102 (Round 9, DS-053): is the spread model's addition its depth profile? TEST_PLAN v3.41.

E96: of what the model's probability adds to a distance table, the order
of cells within a distance row ("where") is +0.003. E101: the day's
total, as the model's expected count, is yesterday's growth again and
adds nothing. On Bear the model's table still gains +0.033. What is left
is how the model's probability falls with distance on the day: its depth
profile. Here it is measured.

For one forecast and one distance row, the row's mean probability (from
the report's histogram: columns are zero and ten tenths, taken at their
midpoints) says how much of that row the model expects to burn and
nothing about which cells. Tables, all split by whether the fire grew the
day before (as E88, E96), counted on the 47 pre-fire FEDS fires of
2017-2019:

  distance                     the reference
  distance x probability       the whole (E88)
  distance x rank              where (E96)
  distance x row mean          the model's profile: six classes of the row's mean probability
  distance x row mean x rank   profile and where together: should recover the whole if nothing else is in it
  distance x yesterday's share the no-model profile: the share of the same distance row that burned over the
                               day before (from the edge as it then was), five classes

Scored on the pack's five pre-fire fires at 120 m (primary) and at 30 m,
and on the 44 FEDS fires of 2020-2021. Both filters; the gate is on amount
weights.

Usage: python exp_r9_e102.py --edges | --check | (no flag) | --table
Writes: results/experiments/exp102_profile.json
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
import exp_r9_e96 as e96  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp102_profile.json"
MID = np.array([0.0, *[(k - 0.5) / 10 for k in range(1, 11)]])
P_EDGES = (0.01, 0.03, 0.10, 0.30)             # row-mean classes: 0 | (0, .01] | (.01, .03] | (.03, .1] | (.1, .3] | above
Y_EDGES = (0.02, 0.10, 0.30)                   # yesterday's share: 0 | (0, .02] | (.02, .1] | (.1, .3] | above
PC, YC, RC = len(P_EDGES) + 2, len(Y_EDGES) + 2, e96.CLASSES
KINDS = ("distance", "whole", "where", "profile", "profile_where", "yesterday")
GATE_SHARE = 0.5
SHARE, GAIN = 0.6, 0.01                        # the standing gate (v3.30), for the no-model arm on the test fires


def row_mean(n):
    return np.where(n.sum(1) > 0, (n @ MID) / np.maximum(n.sum(1), 1), 0.0)


def p_class(n):
    m = row_mean(n)
    return np.where(m <= 0, 0, 1 + np.searchsorted(P_EDGES, m, side="left"))


def y_class(prev):
    """Classes of the share of each distance row that burned over the day before; None on a fire's first forecast."""
    if prev is None:
        return None
    y = hundred.share(prev[1], prev[0])
    return np.where(y <= 0, 0, 1 + np.searchsorted(Y_EDGES, y, side="left"))


def load(path, variant, name, end=None):
    """Per lead, the fire's forecasts in order of issue: (cells, burned) by distance row and probability column,
    the day-before state, and the day before's (cells, burned) by distance row (None on the first)."""
    rep = json.loads(Path(path).read_text())
    st = e88.states(variant, name)
    obs = json.loads((c.scenario_root(variant) / name / "truth.json").read_text())["observed_at"]
    before = {obs[k]: obs[k - 1] for k in range(1, len(obs))}
    hist = lambda p: (np.array(p["hist_cells"], float), np.array(p["hist_burned"], float))  # noqa: E731
    day = {p["issued_hours"]: tuple(x.sum(1) for x in hist(p)) for p in rep["lead"]["probability"] if p["lead"] == 1}
    out = {lead: [] for lead in r9.LEADS}
    for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
        if end is None or p["hours"] <= end:
            out[p["lead"]].append((*hist(p), st[p["issued_hours"]], day.get(before.get(p["issued_hours"]))))
    return out


def by_profile(n, b):
    """(cells, burned) by distance row, row-mean class and rank class."""
    rn, rb = e96.by_rank(n, b)
    cls = p_class(n)
    pn, pb = np.zeros((n.shape[0], PC, RC)), np.zeros((n.shape[0], PC, RC))
    rows = np.arange(n.shape[0])
    pn[rows, cls], pb[rows, cls] = rn, rb
    return pn, pb


def by_yesterday(n, b, prev):
    yn, yb = np.zeros((n.shape[0], YC)), np.zeros((n.shape[0], YC))
    cls = y_class(prev)
    rows = np.arange(n.shape[0])
    yn[rows, cls], yb[rows, cls] = n.sum(1), b.sum(1)
    return yn, yb


def build(forecasts):
    """Tables by state. Each falls back to the next coarser one where a bin has under 200 cells."""
    out = []
    for s in range(3):
        part = forecasts if s == 0 else [w for w in forecasts if w[2] == s]
        n, b = sum(w[0] for w in part), sum(w[1] for w in part)
        pn, pb = (sum(x) for x in zip(*(by_profile(w[0], w[1]) for w in part)))
        yn, yb = (sum(x) for x in zip(*(by_yesterday(*w[:2], w[3]) for w in part if w[3] is not None)))
        dist = hundred.share(b.sum(1), n.sum(1))
        fill = lambda cells, burned, under: np.where(cells >= e88.MIN_CELLS, hundred.share(burned, cells), under)  # noqa: E731
        prof = fill(pn.sum(2), pb.sum(2), dist[:, None])
        out.append({"distance": dist, "whole": fill(n, b, dist[:, None]),
                    "where": fill(pn.sum(1), pb.sum(1), dist[:, None]), "profile": prof,
                    "profile_where": fill(pn, pb, prof[:, :, None]), "yesterday": fill(yn, yb, dist[:, None])})
    return out


def skills(forecasts, tables):
    """Brier skill over "no growth" of each table on these forecasts, in the order of KINDS."""
    e = np.zeros(len(KINDS))
    for n, b, state, prev in forecasts:
        t = tables[state]
        nr, br = n.sum(1), b.sum(1)
        err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
        rn, rb = e96.by_rank(n, b)
        rows, cls = np.arange(n.shape[0]), p_class(n)
        yest = t["distance"] if prev is None else t["yesterday"][rows, y_class(prev)]
        e += [err(t["distance"]), e88.sse(n, b, t["whole"]), e88.sse(rn, rb, t["where"]),
              err(t["profile"][rows, cls]), e88.sse(rn, rb, t["profile_where"][rows, cls]), err(yest)]
    return 1 - e / sum(w[1].sum() for w in forecasts)


def feds(arm):
    index = {f["key"]: f for f in e88.fires(e88.VARIANT)}
    return index, {k: [load(hundred.ARMS[arm] / f"{k}_lead3_seed{seed}.json", e88.VARIANT, k) for seed in e88.SEEDS]
                   for k in index}


def pack(grain, arm, fire):
    variant = e95.GRAINS[grain][1]
    end = json.loads((c.scenario_root(variant) / fire / "truth.json").read_text())["observed_at"][-1] + 1e-6
    return [load(e95.report(grain, arm, fire, seed), variant, fire, end) for seed in range(5)]


def edges():
    """Before the plan: where the class edges fall on the training fires. No table, no score."""
    index, data = feds("amount")
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    for lead in r9.LEADS:
        m, wm, y, wy = [], [], [], []
        for k in train:
            for n, b, _, prev in data[k][0][lead]:
                m.append(row_mean(n))
                wm.append(n.sum(1))
                if prev is not None:
                    y.append(hundred.share(prev[1], prev[0]))
                    wy.append(n.sum(1))
        for label, v, w, cuts, k in (("row mean of the model's probability", m, wm, P_EDGES, PC),
                                     ("yesterday's share burned", y, wy, Y_EDGES, YC)):
            v, w = np.concatenate(v), np.concatenate(w)
            cls = np.where(v <= 0, 0, 1 + np.searchsorted(cuts, v, side="left"))
            occ = np.bincount(cls, weights=w, minlength=k) / w.sum()
            print(f"lead {lead}, {label}: share of cells by class {np.round(occ, 3).tolist()}")


def run(check=False):
    res = {"pack": {}, "feds": {}, "train": {}}
    for arm in hundred.ARMS:
        index, data = feds(arm)
        train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
        test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
        tabs = {lead: build([w for k in train for d in data[k] for w in d[lead]]) for lead in r9.LEADS}
        scored = lambda k, lead: (len(data[k][0][lead]) >= e88.MIN_FORECASTS  # noqa: E731
                                  and sum(w[1].sum() for w in data[k][0][lead]) > 0)
        for lead in r9.LEADS:
            # in sample, on the fires the tables were counted on: only to see that the instrument runs
            res["train"][f"{arm}|{lead}"] = [np.mean([skills(d[lead], tabs[lead]) for d in data[k]], 0).tolist()
                                             for k in train if scored(k, lead)]
        if check:
            continue
        for lead in r9.LEADS:
            for k in test:
                if scored(k, lead):
                    res["feds"][f"{arm}|{k}|{lead}"] = np.mean([skills(d[lead], tabs[lead]) for d in data[k]], 0).tolist()
        for grain in (120, 30):
            for f in e95.FIRES:
                runs = pack(grain, arm, f)
                for lead in r9.LEADS:
                    res["pack"][f"{grain}|{arm}|{f}|{lead}"] = {
                        h: np.mean([skills(d[lead][sl], tabs[lead]) for d in runs], 0).tolist()
                        for h, sl in (("all", slice(None)), ("even", slice(0, None, 2)), ("odd", slice(1, None, 2)))}
    if not check:
        (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = (("where", "Where: rank"), ("profile", "The model's profile: row mean"),
         ("profile_where", "Profile and where"), ("whole", "The whole probability"),
         ("yesterday", "Yesterday's share (no model)"))


def tables(res, check=False):
    arms = list(hundred.ARMS)
    i = {k: j for j, k in enumerate(KINDS)}
    print("\nIn sample, on the 47 fires the tables are counted on (the instrument only): median gain over distance, "
          "default filter / amount weights\n")
    print("| Lead | Fires | " + " | ".join(label for _, label in LABEL) + " |")
    print("|---|---|" + "---|" * len(LABEL))
    for lead in r9.LEADS:
        x = {arm: np.array(res["train"][f"{arm}|{lead}"]) for arm in arms}
        print(f"| {lead} | {len(x[arms[0]])} | " + " | ".join(
            " / ".join(f"{np.median(x[a][:, i[k]] - x[a][:, 0]):+.4f}" for a in arms) for k, _ in LABEL) + " |")
    if check:
        return
    for grain in (120, 30):
        print(f"\nThe pack at {grain} m, tables from 47 FEDS fires: gain over distance, default filter / amount weights\n")
        print("| Fire | Lead | " + " | ".join(label for _, label in LABEL) + " | Profile's share of the whole (amount "
              "weights) | Profile, even-, odd-numbered forecasts (amount weights) |")
        print("|---|---|" + "---|" * (len(LABEL) + 2))
        med = {lead: {a: [] for a in arms} for lead in r9.LEADS}
        for f in e95.FIRES:
            for lead in r9.LEADS:
                v = {a: res["pack"][f"{grain}|{a}|{f}|{lead}"] for a in arms}
                g = lambda a, k, h="all": v[a][h][i[k]] - v[a][h][0]  # noqa: E731
                for a in arms:
                    med[lead][a].append([g(a, k) for k, _ in LABEL])
                full, prof = g("amount", "whole"), g("amount", "profile")
                part = f"{prof / full:.0%}" if full > 0 else "no gain"
                halves = ", ".join(f"{g('amount', 'profile', h):+.3f}" for h in ("even", "odd"))
                print(f"| {r9.name(f)} | {lead} | " + " | ".join(" / ".join(f"{g(a, k):+.3f}" for a in arms)
                                                               for k, _ in LABEL) + f" | {part} | {halves} |")
        for lead in r9.LEADS:
            print(f"| median of five | {lead} | " + " | ".join(
                " / ".join(f"{statistics.median(x[j] for x in med[lead][a]):+.3f}" for a in arms)
                for j in range(len(LABEL))) + " | | |")
    print("\nThe 44 FEDS fires of 2020-2021, tables from the 47: gain over distance, median (quartiles), fires above "
          "zero\n")
    print("| Filter | Lead | Fires | " + " | ".join(label for _, label in LABEL) + " |")
    print("|---|---|---|" + "---|" * len(LABEL))
    for a in arms:
        for lead in r9.LEADS:
            x = np.array([v for k, v in res["feds"].items() if k.startswith(f"{a}|") and k.endswith(f"|{lead}")])
            cells = []
            for k, _ in LABEL:
                d = x[:, i[k]] - x[:, 0]
                q = np.percentile(d, [25, 50, 75])
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(d > 0).sum()}")
            print(f"| {a} | {lead} | {len(x)} | " + " | ".join(cells) + " |")
    lead = 3
    ok, done = [], []
    for f in e95.FIRES:
        v = res["pack"][f"120|amount|{f}|{lead}"]["all"]
        whole, prof, both = (v[i[k]] - v[0] for k in ("whole", "profile", "profile_where"))
        if whole > 0 and prof >= GATE_SHARE * whole:
            ok.append(f)
        if abs(both - whole) <= 0.003:
            done.append(f)
    print(f"\nThe gate, the pack at 120 m, amount weights, three observations ahead: the model's profile is at least "
          f"half of the whole table's gain on at least four of five fires ({len(ok)}: "
          f"{', '.join(r9.name(f) for f in ok) or 'none'}) -> "
          f"{'passes: mostly the profile' if len(ok) >= 4 else 'fails'}")
    print(f"Profile and where together within 0.003 of the whole on {len(done)} of five "
          f"({', '.join(r9.name(f) for f in done) or 'none'})")
    x = np.array([v for k, v in res["feds"].items() if k.startswith("amount|") and k.endswith(f"|{lead}")])
    d = x[:, i["yesterday"]] - x[:, 0]
    print(f"The standing gate for the no-model profile on the test fires, three ahead: above the distance table on "
          f"{(d > 0).mean():.0%} of {len(d)} fires (asked {SHARE:.0%}), median {np.median(d):+.4f} (asked {GAIN:+.2f}) "
          f"-> {'passes' if (d > 0).mean() >= SHARE and np.median(d) >= GAIN else 'fails'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edges", action="store_true", help="where the class edges fall on the training fires; no score")
    ap.add_argument("--check", action="store_true", help="in-sample numbers on the 47 training fires only")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.edges:
        edges()
    elif args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        tables(run(args.check), args.check)
