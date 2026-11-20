#!/usr/bin/env python
"""E112: does "yesterday's share" hold in a record made another way? (TEST_PLAN v3.52, DS-060)

The no-model forecast that leads at short range (E102 on) reads, for each distance row outside the fire's edge, the
share of the same row that burned over the day before. FEDS draws its edge as a hull around satellite detections
and the pack interpolates detections to daily masks: both could make consecutive days look alike whatever the fire
did. Here the forecast is made and scored twice on the same fires and the same nights, once in FEDS and once in
the record made another way (filed perimeters for 2016-2019, infrared flights for 2020-2021). No model.

A forecast is a triple of consecutive nights N-1, N, N+1 that the other record has (E108's nights). In a record,
its domain is the cells outside that record's mask at night N; a cell's row is its distance from the mask in cells
of 125 m, rounded (1 to 81, as the binary's report); it burned if it is inside the mask at night N+1. Yesterday's
share of a row is the same count made from night N-1 to night N. FEDS is read at the night step of the same night
(E108's reading "night N+1").

Arms (state from -> outcome in):
  FEDS -> FEDS       the standing no-model forecast, day steps
  other -> other     the same forecast made and scored in the other record
  FEDS -> other      made from FEDS (what a forecaster has), scored on the other record: cells outside FEDS's mask
                     at night N that are inside the other record's mask at night N+1

Tables, per arm, counted on the fires of 2016-2019 (filed) and scored on those of 2020-2021 (flights): share
burned by distance row (the reference), and by row and class of yesterday's share (E102's classes; a bin with under
200 cells falls back to the row). Score: Brier skill over "no growth", per fire; the gain is yesterday's share over
the distance table.

Usage: python exp_r9_e112.py --check (in sample, the 2016-2019 fires only) | (no flag)
Writes: results/experiments/exp112_yesterday_two_truths.json
"""
import argparse
import json

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.stats import spearmanr

import exp_r9_e108 as e108

OUT = e108.OUT.with_name("exp112_yesterday_two_truths.json")
ROWS = 82                                        # as the binary's DIST_ROWS; row 0 is never used
Y_EDGES = (0.02, 0.10, 0.30)                     # E102's classes of yesterday's share
YC = len(Y_EDGES) + 2
MIN_CELLS = 200                                  # E88's fallback
MIN_FORECASTS = 5                                # E88's rule for a scored fire
ARMS = ("feds_feds", "other_other", "feds_other")
NAME = {"feds_feds": "FEDS -> FEDS", "other_other": "other -> other", "feds_other": "FEDS -> other"}
SHARE, GAIN = 0.6, 0.01                          # the standing gate (v3.30)


def by_row(mask, later):
    """(cells, burned) by distance row: the cells outside `mask`, burned if inside `later`."""
    row = np.clip(np.rint(distance_transform_edt(~mask)), 1, ROWS - 1).astype(int)[~mask]
    return (np.bincount(row, minlength=ROWS).astype(float),
            np.bincount(row, weights=later[~mask], minlength=ROWS).astype(float))


def forecasts(fire):
    """Per arm, the fire's forecasts in order: (cells, burned) by row for the day ahead and for the day before."""
    s = e108.series(fire, e108.EXPECTED)
    other = lambda n: (fire["filed"] >= 0) & (fire["filed"] <= s["last"][n])  # noqa: E731
    feds = lambda n: (fire["feds"] >= 0) & (fire["feds"] <= e108.feds_step(fire, n, e108.EXPECTED))  # noqa: E731
    out = {a: [] for a in ARMS}
    for (a, b), (b2, c) in zip(s["pairs"], s["pairs"][1:]):
        if b != b2:
            continue
        fa, fb, fc, oa, ob, oc = feds(a), feds(b), feds(c), other(a), other(b), other(c)
        out["feds_feds"].append((*by_row(fb, fc), *by_row(fa, fb)))
        out["other_other"].append((*by_row(ob, oc), *by_row(oa, ob)))
        out["feds_other"].append((*by_row(fb, oc), *by_row(fa, fb)))
    return out


def share(b, n):
    return np.where(n > 0, b / np.maximum(n, 1), 0.0)


def y_class(pn, pb):
    y = share(pb, pn)
    return np.where(y <= 0, 0, 1 + np.searchsorted(Y_EDGES, y, side="left"))


def build(windows):
    n, b = sum(w[0] for w in windows), sum(w[1] for w in windows)
    yn, yb = np.zeros((ROWS, YC)), np.zeros((ROWS, YC))
    rows = np.arange(ROWS)
    for wn, wb, pn, pb in windows:
        cls = y_class(pn, pb)
        yn[rows, cls] += wn
        yb[rows, cls] += wb
    dist = share(b, n)
    return {"distance": dist, "yesterday": np.where(yn >= MIN_CELLS, share(yb, yn), dist[:, None])}


def skills(windows, t):
    """Brier skill over "no growth" of the distance table and of yesterday's share; None if nothing burned."""
    e, rows, burned = np.zeros(2), np.arange(ROWS), sum(w[1].sum() for w in windows)
    for wn, wb, pn, pb in windows:
        err = lambda q: float((wb * (1 - q) ** 2 + (wn - wb) * q ** 2).sum())  # noqa: E731
        e += [err(t["distance"]), err(t["yesterday"][rows, y_class(pn, pb)])]
    return (1 - e / burned).tolist() if burned > 0 else None


def alike(windows):
    """Median over the fire's forecasts of the rank correlation, across rows either day reached, of yesterday's
    share with the day's own."""
    out = []
    for wn, wb, pn, pb in windows:
        keep = (wn > 0) & (pn > 0) & ((wb > 0) | (pb > 0))
        if keep.sum() >= 5 and np.ptp(share(wb, wn)[keep]) > 0 and np.ptp(share(pb, pn)[keep]) > 0:
            out.append(float(spearmanr(share(wb, wn)[keep], share(pb, pn)[keep])[0]))
    return float(np.median(out)) if out else None


def load(source):
    e108.SOURCE = source
    return {f["key"]: forecasts(f) for f in e108.usable()}


def line(label, v, fmt="+.3f"):
    q = np.percentile(v, [25, 50, 75])
    return f"  {label:<30} {q[1]:{fmt}} ({q[0]:{fmt}} to {q[2]:{fmt}})"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="in sample on the 2016-2019 fires only: the instrument")
    args = ap.parse_args()
    train = load("perimeters")
    tables = {a: build([w for d in train.values() for w in d[a]]) for a in ARMS}
    print(f"tables from {len(train)} fires of 2016-2019, {sum(len(d['feds_feds']) for d in train.values())} forecasts")
    for a in ARMS:
        n = sum(w[0].sum() for d in train.values() for w in d[a])
        b = sum(w[1].sum() for d in train.values() for w in d[a])
        print(f"  {NAME[a]:<16} cells {n:.0f}, burned {b:.0f} ({b / n:.4%})")
    test = train if args.check else load("perimeters_flights")
    what = "in sample, the 2016-2019 fires (the instrument only)" if args.check else "the 2020-2021 fires"
    res = {}
    for k, d in test.items():
        if len(d["feds_feds"]) < MIN_FORECASTS:
            continue
        row = {"forecasts": len(d["feds_feds"])}
        for a in ARMS:
            row[a] = skills(d[a], tables[a])
            row[f"alike_{a}"] = alike(d[a])
        res[k] = row
    print(f"\n{what}: {len(res)} fires with at least {MIN_FORECASTS} forecasts, "
          f"{sum(r['forecasts'] for r in res.values())} forecasts")
    gains = {}
    for a in ARMS:
        ok = [r[a] for r in res.values() if r[a] is not None]
        gains[a] = {k: r[a][1] - r[a][0] for k, r in res.items() if r[a] is not None}
        g = np.array(list(gains[a].values()))
        print(f"\n{NAME[a]} ({len(ok)} fires with growth)")
        print(line("distance table, skill", [x[0] for x in ok]))
        print(line("yesterday's share, skill", [x[1] for x in ok]))
        print(line("gain of yesterday's share", g, "+.4f") + f"; above zero on {(g > 0).sum()} of {len(g)}")
        print(f"  standing gate (above zero on {SHARE:.0%}, median {GAIN:+.2f}): "
              f"{'passes' if (g > 0).mean() >= SHARE and np.median(g) >= GAIN else 'fails'}")
    both = sorted(set(gains["feds_feds"]) & set(gains["other_other"]))
    d = np.array([gains["other_other"][k] - gains["feds_feds"][k] for k in both])
    print(f"\ngain in the other record minus gain in FEDS, same fires ({len(both)}):")
    print(line("difference", d, "+.4f") + f"; other above FEDS on {(d > 0).sum()} of {len(d)}")
    print("\nrank correlation across rows of yesterday's share with the day's own (median within fire, then over "
          "fires):")
    for a in ("feds_feds", "other_other"):
        v = [r[f"alike_{a}"] for r in res.values() if r[f"alike_{a}"] is not None]
        print(line(f"{NAME[a]} ({len(v)} fires)", v, "+.2f"))
    if not args.check:
        OUT.write_text(json.dumps({"fires_train": sorted(train), "scores": res}, indent=1) + "\n")
        print("\nper fire: key, forecasts, gain FEDS -> FEDS, other -> other, FEDS -> other")
        for k, r in res.items():
            print(f"  {k} {r['forecasts']:>3}  " + "  ".join(
                f"{gains[a][k]:+.4f}" if k in gains[a] else "   -   " for a in ARMS))


if __name__ == "__main__":
    main()
