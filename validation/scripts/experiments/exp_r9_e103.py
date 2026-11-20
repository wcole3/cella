#!/usr/bin/env python
"""E103 (Round 9, DS-054): a no-model depth profile of the forecast's own length. TEST_PLAN v3.42.

E102: what the spread model adds to a distance table on the pack is its
depth profile, and a table with no model, keyed on the share of the same
distance row that burned over the day before, matches the model's table
at one observation ahead and trails it at three. Yesterday's share
describes one day and was asked about three.

Here the no-model key has the forecast's own length: for a forecast L
observations ahead, the share of each distance row that burned over the
last L observations, from the edge as it was L observations ago (the
report's forecast of lead L issued L observations earlier holds it; a
fire's first L forecasts use the longest window there is). E102's
forecasts, reports, edges and scoring; tables from the 47 pre-fire FEDS
fires of 2017-2019, split by whether the fire grew the day before:

  distance                      the reference
  distance x probability        the model's whole table (E88): the thing to match
  yesterday's share             E102's no-model arm
  matched share                 the share over the last L observations
  yesterday's and matched       both no-model keys together
  a share x the model's profile does the model's profile add to the no-model one? (for each single share)
  a share x rank                the no-model profile with the model's place (for each single share)

`--scan`: the three no-model tables five-fold by fire inside the 47
training fires; the plan's rule promotes one as "the no-model profile".
Then scored on the pack's five pre-fire fires at 120 m (primary) and
30 m and on the 44 FEDS fires of 2020-2021 (`--promote KEY`). Both
filters; the gate is on amount weights and reads the promoted table.

Usage: python exp_r9_e103.py --edges | --check | --scan | --promote KEY | --table
Writes: results/experiments/exp103_scan.json, exp103_matched_profile.json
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
import exp_r9_e102 as e102  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT, SCAN = "exp103_matched_profile.json", "exp103_scan.json"
YC, PC, RC = e102.YC, e102.PC, e96.CLASSES
NO_MODEL = ("yesterday", "matched", "both_shares")
KINDS = ("distance", "whole", *NO_MODEL, "yesterday_profile", "yesterday_where", "matched_profile", "matched_where")
MARGIN = 0.005
SHARE, GAIN = 0.6, 0.01                        # the standing gate (v3.30), for the matched share on the test fires


def load(path, variant, name, end=None):
    """Per lead, the fire's forecasts in order of issue: (cells, burned) by distance row and probability column,
    the day-before state, and (cells, burned) by distance row over the day before and over the last `lead`
    observations (each None on a fire's first forecast)."""
    rep = json.loads(Path(path).read_text())
    st = e88.states(variant, name)
    obs = json.loads((c.scenario_root(variant) / name / "truth.json").read_text())["observed_at"]
    at = {t: k for k, t in enumerate(obs)}
    hist = lambda p: (np.array(p["hist_cells"], float), np.array(p["hist_burned"], float))  # noqa: E731
    past = {(p["issued_hours"], p["lead"]): (tuple(x.sum(1) for x in hist(p)), p["hours"])
            for p in rep["lead"]["probability"]}

    def window(k, length):
        if k < 1:
            return None
        m = min(length, k)
        rows, hours = past[(obs[k - m], m)]
        assert abs(hours - obs[k]) < 1e-6, (name, k, m)
        return rows

    out = {lead: [] for lead in r9.LEADS}
    for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
        if end is None or p["hours"] <= end:
            k = at[p["issued_hours"]]
            out[p["lead"]].append((*hist(p), st[p["issued_hours"]], window(k, 1), window(k, p["lead"])))
    return out


def keyed(n, b, prev, matched):
    """(cells, burned) by distance row, class of a share, the model's profile class and rank class, for yesterday's
    share and for the matched share; and by row, class of yesterday's share and class of the matched share."""
    rows = np.arange(n.shape[0])
    y1, ym = e102.y_class(prev), e102.y_class(matched)
    rn, rb = e96.by_rank(n, b)
    pc = e102.p_class(n)
    out = []
    for y in (y1, ym):
        kn, kb = np.zeros((n.shape[0], YC, PC, RC)), np.zeros((n.shape[0], YC, PC, RC))
        kn[rows, y, pc], kb[rows, y, pc] = rn, rb
        out += [kn, kb]
    sn, sb = np.zeros((n.shape[0], YC, YC)), np.zeros((n.shape[0], YC, YC))
    sn[rows, y1, ym], sb[rows, y1, ym] = n.sum(1), b.sum(1)
    return (*out, sn, sb)


def build(forecasts):
    """Tables by state. Each falls back to the next coarser one where a bin has under 200 cells."""
    out = []
    for s in range(3):
        part = forecasts if s == 0 else [w for w in forecasts if w[2] == s]
        n, b = sum(w[0] for w in part), sum(w[1] for w in part)
        yn, yb, mn, mb, sn, sb = (sum(x) for x in zip(*(keyed(w[0], w[1], w[3], w[4])
                                                        for w in part if w[3] is not None)))
        dist = hundred.share(b.sum(1), n.sum(1))
        fill = lambda cells, burned, under: np.where(cells >= e88.MIN_CELLS, hundred.share(burned, cells), under)  # noqa: E731
        t = {"distance": dist, "whole": fill(n, b, dist[:, None])}
        for key, kn, kb in (("yesterday", yn, yb), ("matched", mn, mb)):
            t[key] = fill(kn.sum((2, 3)), kb.sum((2, 3)), dist[:, None])
            t[f"{key}_profile"] = fill(kn.sum(3), kb.sum(3), t[key][:, :, None])
            t[f"{key}_where"] = fill(kn.sum(2), kb.sum(2), t[key][:, :, None])
        t["both_shares"] = fill(sn, sb, t["yesterday"][:, :, None])
        out.append(t)
    return out


def skills(forecasts, tables):
    """Brier skill over "no growth" of each table on these forecasts, in the order of KINDS."""
    e = np.zeros(len(KINDS))
    for n, b, state, prev, matched in forecasts:
        t = tables[state]
        nr, br = n.sum(1), b.sum(1)
        err = lambda q: float((br * (1 - q) ** 2 + (nr - br) * q ** 2).sum())  # noqa: E731
        e[:2] += [err(t["distance"]), e88.sse(n, b, t["whole"])]
        if prev is None:                        # a fire's first forecast: every keyed table reads the distance table
            e[2:] += err(t["distance"])
            continue
        rows, rn_rb = np.arange(n.shape[0]), e96.by_rank(n, b)
        y1, ym, pc = e102.y_class(prev), e102.y_class(matched), e102.p_class(n)
        e[2:] += [err(t["yesterday"][rows, y1]), err(t["matched"][rows, ym]), err(t["both_shares"][rows, y1, ym]),
                  err(t["yesterday_profile"][rows, y1, pc]), e88.sse(*rn_rb, t["yesterday_where"][rows, y1]),
                  err(t["matched_profile"][rows, ym, pc]), e88.sse(*rn_rb, t["matched_where"][rows, ym])]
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
    """Before the plan: how the matched share falls in E102's classes on the training fires. No table, no score."""
    index, data = feds("amount")
    train = [k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"]]
    for lead in r9.LEADS:
        y, w, short = [], [], 0
        for k in train:
            for j, (n, _, _, prev, matched) in enumerate(data[k][0][lead]):
                if prev is not None:
                    y.append(e102.y_class(matched))
                    w.append(n.sum(1))
                    short += int(j < lead)
        occ = np.bincount(np.concatenate(y), weights=np.concatenate(w), minlength=YC) / np.concatenate(w).sum()
        print(f"lead {lead}: {len(y)} forecasts with a day before ({short} with a window shorter than the lead); "
              f"share of cells by class of the matched share {np.round(occ, 3).tolist()}")


def scan():
    """The no-model tables five-fold by fire inside the training fires (they do not depend on the filter)."""
    index, data = feds("amount")
    train = sorted(k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"])
    res = {"scan": {}}
    for fold in range(5):
        held = [k for j, k in enumerate(train) if j % 5 == fold]
        for lead in r9.LEADS:
            tabs = build([w for k in train if k not in held for w in data[k][0][lead]])
            for k in held:
                ws = data[k][0][lead]
                if len(ws) >= e88.MIN_FORECASTS and sum(w[1].sum() for w in ws) > 0:
                    res["scan"][f"{k}|{lead}"] = skills(ws, tabs).tolist()
    (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
    return res


def run(check=False, promote=None):
    res = {"pack": {}, "feds": {}, "train": {}, "promoted": promote}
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


NAME = {"whole": "The model's whole table", "yesterday": "Yesterday's share", "matched": "Matched share",
        "both_shares": "Yesterday's and matched", "yesterday_profile": "Yesterday's x the model's profile",
        "yesterday_where": "Yesterday's x the model's rank", "matched_profile": "Matched x the model's profile",
        "matched_where": "Matched x the model's rank"}
LABEL = tuple((k, NAME[k]) for k in KINDS[1:])


def tables(res, check=False):
    arms = list(hundred.ARMS)
    i = {k: j for j, k in enumerate(KINDS)}
    if "scan" in res:
        print("\nFive-fold by fire inside the 47 training fires, no model: gain over the distance table, median "
              "(quartiles), fires above zero\n")
        print("| Lead | Fires | " + " | ".join(NAME[k] for k in NO_MODEL) + " |")
        print("|---|---|" + "---|" * len(NO_MODEL))
        for lead in r9.LEADS:
            x = np.array([v for k, v in res["scan"].items() if k.endswith(f"|{lead}")])
            cells = []
            for k in NO_MODEL:
                d = x[:, i[k]] - x[:, 0]
                q = np.percentile(d, [25, 50, 75])
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(d > 0).sum()}")
            print(f"| {lead} | {len(x)} | " + " | ".join(cells) + " |")
        return
    key = res.get("promoted")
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
        print("| Fire | Lead | " + " | ".join(label for _, label in LABEL) + f" | {NAME[key]} (promoted), even-, "
              "odd-numbered forecasts | The model's whole table, even, odd (amount weights) |")
        print("|---|---|" + "---|" * (len(LABEL) + 2))
        med = {lead: {a: [] for a in arms} for lead in r9.LEADS}
        for f in e95.FIRES:
            for lead in r9.LEADS:
                v = {a: res["pack"][f"{grain}|{a}|{f}|{lead}"] for a in arms}
                g = lambda a, k, h="all": v[a][h][i[k]] - v[a][h][0]  # noqa: E731
                for a in arms:
                    med[lead][a].append([g(a, k) for k, _ in LABEL])
                halves = lambda k: ", ".join(f"{g('amount', k, h):+.3f}" for h in ("even", "odd"))  # noqa: E731
                print(f"| {r9.name(f)} | {lead} | " + " | ".join(" / ".join(f"{g(a, k):+.3f}" for a in arms)
                                                               for k, _ in LABEL)
                      + f" | {halves(key)} | {halves('whole')} |")
        for lead in r9.LEADS:
            print(f"| median of five | {lead} | " + " | ".join(
                " / ".join(f"{statistics.median(x[j] for x in med[lead][a]):+.3f}" for a in arms)
                for j in range(len(LABEL))) + " | | |")
            ahead = [r9.name(f) for f in e95.FIRES
                     if (lambda v: v[i[key]] >= v[i["whole"]] - MARGIN)(res["pack"][f"{grain}|amount|{f}|{lead}"]["all"])]
            print(f"| {NAME[key]} within {MARGIN} of the model or above | {lead} | {len(ahead)}: "
                  f"{', '.join(ahead) or 'none'} |" + " |" * (len(LABEL) + 1))
    print("\nThe 44 FEDS fires of 2020-2021, tables from the 47: gain over distance, median (quartiles), fires above "
          "zero\n")
    print("| Filter | Lead | Fires | " + " | ".join(label for _, label in LABEL)
          + f" | {NAME[key]} above the model's whole table on |")
    print("|---|---|---|" + "---|" * (len(LABEL) + 1))
    for a in arms:
        for lead in r9.LEADS:
            x = np.array([v for k, v in res["feds"].items() if k.startswith(f"{a}|") and k.endswith(f"|{lead}")])
            cells = []
            for k, _ in LABEL:
                d = x[:, i[k]] - x[:, 0]
                q = np.percentile(d, [25, 50, 75])
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(d > 0).sum()}")
            print(f"| {a} | {lead} | {len(x)} | " + " | ".join(cells)
                  + f" | {(x[:, i[key]] > x[:, i['whole']]).sum()} |")
    lead = 3
    ok = [f for f in e95.FIRES
          if (lambda v: v[i[key]] >= v[i["whole"]] - MARGIN)(res["pack"][f"120|amount|{f}|{lead}"]["all"])]
    print(f"\nThe gate, the pack at 120 m, amount weights, three observations ahead: {NAME[key]} (promoted) is within "
          f"{MARGIN} of the model's whole table or above it on at least four of five fires ({len(ok)}: "
          f"{', '.join(r9.name(f) for f in ok) or 'none'}) -> "
          f"{'passes: a no-model profile matches the model at three ahead' if len(ok) >= 4 else 'fails: the model is ahead'}")
    x = np.array([v for k, v in res["feds"].items() if k.startswith("amount|") and k.endswith(f"|{lead}")])
    d = x[:, i[key]] - x[:, 0]
    print(f"The standing gate for the promoted no-model table on the test fires, three ahead: above the distance table on "
          f"{(d > 0).mean():.0%} of {len(d)} fires (asked {SHARE:.0%}), median {np.median(d):+.4f} (asked {GAIN:+.2f}) "
          f"-> {'passes' if (d > 0).mean() >= SHARE and np.median(d) >= GAIN else 'fails'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edges", action="store_true", help="the matched share's classes on the training fires; no score")
    ap.add_argument("--check", action="store_true", help="in-sample numbers on the 47 training fires only")
    ap.add_argument("--scan", action="store_true", help="the no-model tables five-fold inside the training fires")
    ap.add_argument("--promote", metavar="KEY", choices=NO_MODEL, help="score on the pack and the test fires")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.edges:
        edges()
    elif args.scan:
        tables(scan())
    elif args.check:
        tables(run(check=True), check=True)
    elif args.promote:
        tables(run(promote=args.promote))
    elif args.table:
        for name in (SCAN, OUT):
            if (c.EXP / name).exists():
                tables(json.loads((c.EXP / name).read_text()))
    else:
        ap.error("--edges, --check, --scan, --promote KEY or --table")
