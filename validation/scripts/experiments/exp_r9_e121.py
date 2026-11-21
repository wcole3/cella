#!/usr/bin/env python
"""E121 (Round 9, DS-062): what a filed-perimeter fit lacks, its labels or its history. TEST_PLAN v3.61.

E119: on the same fires and nights a fit taught by FEDS finds weather worth +0.002 to +0.005 in either truth and a
fit taught by the second record (filed perimeters) finds none. The two fits are shown different things in two
places: the label (the class of the window's growth, as each record dates it) and the seven history terms (what
each record says the fire did before issue). The weather terms are the same nights' weather.

Here the two are crossed on the training pairs. A training row is one side's features with one side's label:

  SS   second record's history, second record's label    (E119's "second fit")
  SF   second record's history, FEDS's label
  FS   FEDS's history, second record's label
  FF   FEDS's history, FEDS's label                       (E119's "FEDS fit, the training pairs")

Class edges are those of the record that gives the label. Each fit is scored twice, as E119: on the second
record's side of the test pairs (its tables) and on FEDS's side (FEDS's tables from the training pairs). The
weather's worth: the mean with the window's own weather minus the same with the night before's, both logistic.

Usage: python exp_r9_e121.py --check | --scan | (no flag) | --table [--scan]
Writes: results/experiments/exp121_labels_history_scan.json, exp121_labels_history.json
"""
import argparse
import json

import numpy as np

import exp_r9_e119 as e119

e73, e100, c, r9 = e119.e73, e119.e100, e119.c, e119.r9
OUT, SCAN = "exp121_labels_history.json", "exp121_labels_history_scan.json"
FITS = ("SS", "SF", "FS", "FF")                  # history from, label from
TRUTHS = (("second", 0, "the second record"), ("feds", 1, "FEDS"))
NAME = {"SS": "second record's history, second record's label", "SF": "second record's history, FEDS's label",
        "FS": "FEDS's history, second record's label", "FF": "FEDS's history, FEDS's label"}
BAR_GAIN, BAR_SHARE = 0.003, 0.6
HIST = 7                                         # the first seven terms of a feature vector are the history


def crossed(pairs, keys, fit):
    """Training rows for one fit: features from one side of each pair, the label (gain, advance) from one side."""
    hist, label = ("SF".index(ch) for ch in fit)
    return [{**p[hist], "gain": p[label]["gain"], "adv": p[label]["adv"]} for k in keys for p in pairs[k]]


def configs(pairs, train, test):
    side = lambda keys, j: [p[j] for k in keys for p in pairs[k]]  # noqa: E731
    return {f"{truth}_{fit}": e119.score(crossed(pairs, train, fit), side(train, j), side(test, j))
            for truth, j, _ in TRUTHS for fit in FITS}


def run(scan=False):
    pairs, _, train, test = e119.load()
    if scan:
        res = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            for cfg, got in configs(pairs, [k for k in train if k not in held], held).items():
                res.setdefault(cfg, {}).update(got)
        res = {"scan": res, "fires": len(train)}
        (c.EXP / SCAN).write_text(json.dumps(res, indent=1))
        return res
    res = {"scores": configs(pairs, train, test), "train_fires": len(train), "test_fires": len(test)}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def worth(scores, cfg, lead):
    return np.array([v[str(lead)]["mean_own"] - v[str(lead)]["mean_night"] for v in scores[cfg].values()
                     if str(lead) in v])


def tables(res):
    scan = "scan" in res
    scores = res["scan"] if scan else res["scores"]
    print(f"Five-fold by fire inside the {res['fires']} fires of 2017-2019." if scan else
          f"Fits and tables from the training pairs of {res['train_fires']} fires of 2017-2019; scored on the pairs of "
          f"{res['test_fires']} fires of 2020-2021.")
    print("\nThe weather's worth (own weather over night before, logistic both): median, fires above; * clears the "
          "bar\n")
    for truth, _, label in TRUTHS:
        print(f"Scored on {label}:\n")
        print("| Fit taught with | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " | Leads clearing |")
        print("|---|" + "---|" * (len(r9.LEADS) + 1))
        med = {}
        for fit in FITS:
            cells, clear = [], 0
            for lead in r9.LEADS:
                g = worth(scores, f"{truth}_{fit}", lead)
                med[(fit, lead)] = np.median(g)
                ok = np.median(g) >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
                clear += ok
                cells.append(f"{np.median(g):+.4f}, {(g > 0).sum()} of {len(g)}{' *' if ok else ''}")
            print(f"| {NAME[fit]} | " + " | ".join(cells) + f" | {clear} |")
        lab = [(med[("SF", ld)] + med[("FF", ld)] - med[("SS", ld)] - med[("FS", ld)]) / 2 for ld in r9.LEADS]
        his = [(med[("FS", ld)] + med[("FF", ld)] - med[("SS", ld)] - med[("SF", ld)]) / 2 for ld in r9.LEADS]
        print(f"\nEffect of FEDS's label over the second record's: " + ", ".join(f"{x:+.4f}" for x in lab)
              + f" (mean {np.mean(lab):+.4f}); of FEDS's history over the second record's: "
              + ", ".join(f"{x:+.4f}" for x in his) + f" (mean {np.mean(his):+.4f})\n")
    print("The references, median gain over the distance table of the mean with night-before weather:")
    for truth, _, label in TRUTHS:
        for fit in FITS:
            ref = [np.median([v[str(ld)]["mean_night"] - v[str(ld)]["distance"]
                              for v in scores[f"{truth}_{fit}"].values() if str(ld) in v]) for ld in r9.LEADS]
            print(f"  {label}, {NAME[fit]}: " + ", ".join(f"{x:+.4f}" for x in ref))


def check():
    """Before the plan; no crossed fit is scored. The two sides' weather terms, their history terms, their labels;
    and the two uncrossed fits against E119's results on disk."""
    pairs, _, train, test = e119.load()
    for label, keys in (("fires of 2017-2019", train), ("fires of 2020-2021", test)):
        ps = [p for k in keys for p in pairs[k]]
        for feat in ("night", "perfect"):
            a, b = (np.array([p[j][feat] for p in ps], float) for j in (0, 1))
            wx = np.abs(a[:, HIST:] - b[:, HIST:])
            r = [np.corrcoef(a[:, i], b[:, i])[0, 1] if a[:, i].std() > 0 and b[:, i].std() > 0 else float("nan")
                 for i in range(HIST)]
            print(f"{label}, `{feat}`: weather terms, largest difference between the sides {wx.max():.2e} (share of "
                  f"pairs differing {(wx.max(1) > 1e-9).mean():.0%}); history terms, correlation between the sides: "
                  + ", ".join(f"{x:+.2f}" for x in r))
        for lead in r9.LEADS:
            pl = [p for p in ps if p[0]["lead"] == lead]
            ks = []
            for j in (0, 1):
                edges = np.percentile([p[j]["adv"] for p in pl if p[j]["gain"] >= e73.GROWS], [25, 50, 75])
                ks.append(np.array([e100.klass(p[j]["gain"], p[j]["adv"], edges) for p in pl]))
            print(f"   {lead} day(s): {len(pl)} pairs; same class in both records {(ks[0] == ks[1]).mean():.0%}, "
                  f"within one class {(np.abs(ks[0] - ks[1]) <= 1).mean():.0%}")
    got = configs(pairs, train, test)
    old = json.loads((c.EXP / e119.OUT).read_text())["scores"]
    same = {"second_SS": "S_own", "second_FF": "S_crossp", "feds_FF": "F_pair", "feds_SS": "F_cross"}
    worst = max(abs(got[a][k][lead][arm] - old[b][k][lead][arm]) for a, b in same.items() for k in old[b]
                for lead in old[b][k] for arm in old[b][k][lead] if arm != "forecasts")
    assert worst < 1e-9, worst
    print(f"\nthe four uncrossed configurations equal E119's on the test pairs (largest difference {worst:.1e})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="the sides' terms and labels; no crossed fit is scored")
    ap.add_argument("--scan", action="store_true", help="five-fold by fire inside the fires of 2017-2019")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.check:
        check()
    elif args.table:
        tables(json.loads((c.EXP / (SCAN if args.scan else OUT)).read_text()))
    else:
        tables(run(scan=args.scan))
