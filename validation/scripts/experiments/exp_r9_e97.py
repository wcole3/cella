#!/usr/bin/env python
"""E97 (Round 9, DS-050): the amount in the table, with no model. TEST_PLAN v3.36.

E96: what the spread model adds to a distance table is mostly its
forecast of how much, and on the hundred fires that forecast is worth
+0.003. E94: the true amount is worth +0.07 to +0.10 there. The table
itself knows the amount only as a yes or no: it is split by whether the
fire grew the day before (E75, E83). Here it is split by how much.

E83's forecasts and split (every night pass of a fire up to its last
detection; read one, two and three night passes on; tables counted on the
56 FEDS fires of 2016-2019, scored on the fires of 2020-2021; 125 m
distance bins from the edge that moved, to 10 km). A fire's *advance* over
a day is the cells it gained divided by the cells on its edge at the
start: a mean depth, in cells. Tables:

  grew or not      E83's table: first day / no growth the day before (under 50 cells) / growth. The reference
  yesterday        first day / no growth / four classes of the day before's advance, cut at the quartiles of the
                   training fires' growth days (primary)
  three days       the same with the mean advance of the last three days (a day short of three uses what there is)
  the true amount  the same classes from the advance the fire really made over the forecast's own window: what a
                   perfect forecast of the class would score. A ceiling for a table of this form, not a forecast

A class and distance bin with under 200 training cells takes the pooled
table's value. Score per fire and lead: Brier skill over "no growth".

Usage: python exp_r9_e97.py [--check] [--table]
Writes: results/experiments/exp97_amount_table.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp97_amount_table.json"
KINDS = ("state", "yesterday", "three", "true")
CLASSES = 6                                     # first day, no growth, four classes of advance
MIN_CELLS = 200
MIN_FORECASTS = 5
GATE_SHARE, GATE_GAIN = 0.6, 0.01
D = e76.DMAX + 2


def passes(f, full=True):
    """One fire's forecasts, at each night pass up to its last detection: the day before's advance and the last
    three days' mean advance (None on the first day), the cells gained the day before, and per lead the true
    advance; with `full`, also every outside cell's distance bin and whether it burned by each lead."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am], float)
    for i, a in enumerate(am):
        if a > last_seen:
            break
        base = (arrival >= 0) & (arrival <= a)
        if not base.any():
            continue
        edge = base & ndimage.binary_dilation(~base, e76.EIGHT)
        rim_n = max(int(edge.sum()), 1)
        gains = [area[j] - area[j - 1] for j in range(max(i - 2, 1), i + 1)] if i else []
        row = {"first": i == 0, "gain1": gains[-1] if gains else 0.0, "adv1": gains[-1] / rim_n if gains else None,
               "gain3": float(np.mean(gains)) if gains else 0.0, "adv3": float(np.mean(gains)) / rim_n if gains else None,
               "true": {lead: (area[i + lead] - area[i]) / rim_n for lead in r9.LEADS if i + lead < len(am)},
               "true_gain": {lead: area[i + lead] - area[i] for lead in r9.LEADS if i + lead < len(am)}}
        # for E98 (added after E97 was scored; E97 reads none of these)
        row.update(day=i, date=str(z["step_label"][a])[:10], area=area[i], rim_n=rim_n,
                   gains=[area[j] - area[j - 1] for j in range(1, i + 1)][-3:])
        if full:                                # for E99: the last four 12-hour steps before the forecast
            cells = [float(((arrival >= 0) & (arrival <= t)).sum()) for t in range(max(a - 4, 0), a + 1)]
            row["steps12"] = ([0.0] * 4 + list(np.diff(cells)))[-4:]
            row["pix12"] = ([0.0] * 4 + [float(x) for x in z["step_newpixels"][max(a - 3, 0):a + 1]])[-4:]
        if full:
            _, last = e76.rim_of(base, arrival)
            day = base & (arrival >= last - 1)
            rim = edge & day if (edge & day).any() else edge
            out = ~base
            row["bins"] = e76.bins(ndimage.distance_transform_edt(~rim) * e76.BIN_M, out)
            row["burned"] = {lead: ((arrival >= 0) & (arrival <= am[i + lead]))[out] for lead in row["true"]}
        yield row


def cls(first, gain, adv, edges):
    """0 first day; 1 under 50 cells gained; 2-5 by the advance against the training quartiles."""
    if first:
        return 0
    if gain < e73.GROWS:
        return 1
    return 2 + int(np.searchsorted(edges, adv, side="right"))


def classes(row, lead, edges):
    """The class each kind of table reads this forecast in."""
    return {"state": 0 if row["first"] else 1 + int(row["gain1"] >= e73.GROWS),
            "yesterday": cls(row["first"], row["gain1"], row["adv1"], edges["yesterday"]),
            "three": cls(row["first"], row["gain3"], row["adv3"], edges["three"]),
            "true": cls(False, row["true_gain"][lead], row["true"][lead], edges[f"true{lead}"])}


def quartiles(train):
    """Class edges from the training fires' growth days: the quartiles of each advance."""
    rows = [r for f in train for r in passes(f, full=False)]
    q = lambda v: np.percentile(v, [25, 50, 75]).tolist()  # noqa: E731
    edges = {"yesterday": q([r["adv1"] for r in rows if not r["first"] and r["gain1"] >= e73.GROWS]),
             "three": q([r["adv3"] for r in rows if not r["first"] and r["gain3"] >= e73.GROWS])}
    for lead in r9.LEADS:
        edges[f"true{lead}"] = q([r["true"][lead] for r in rows
                                  if lead in r["true"] and r["true_gain"][lead] >= e73.GROWS])
    return edges, len(rows)


def count(fires, edges):
    """[lead][kind] -> (cells, burned) by class and distance bin."""
    acc = {lead: {k: np.zeros((2, CLASSES, D)) for k in KINDS} for lead in r9.LEADS}
    for f in fires:
        for row in passes(f):
            for lead, y in row["burned"].items():
                n, b = np.bincount(row["bins"], minlength=D), np.bincount(row["bins"], weights=y, minlength=D)
                for kind, k in classes(row, lead, edges).items():
                    acc[lead][kind][0, k] += n
                    acc[lead][kind][1, k] += b
        print(f"train {f['key']}", flush=True)
    return acc


def probabilities(acc):
    """Share burned by class and bin; the pooled share where a class's bin has under 200 cells, and for class 0
    of every kind but the true amount (a fire's first day, as E83)."""
    out = {}
    for lead, by in acc.items():
        out[lead] = {}
        for kind, a in by.items():
            pooled = np.where(a[0].sum(0) > 0, a[1].sum(0) / np.maximum(a[0].sum(0), 1), 0.0)
            p = np.where(a[0] >= MIN_CELLS, a[1] / np.maximum(a[0], 1), pooled[None, :])
            if kind != "true":
                p[0] = pooled
            p[:, D - 1] = 0.0
            out[lead][kind] = p
    return out


def score(fires, prob, edges):
    res = {}
    for f in fires:
        s = {lead: np.zeros(2 + len(KINDS)) for lead in r9.LEADS}          # forecasts, burned, sse by kind
        for row in passes(f):
            for lead, y in row["burned"].items():
                y = y.astype(float)
                k = classes(row, lead, edges)
                s[lead] += [1, y.sum()] + [((prob[lead][kind][k[kind]][row["bins"]] - y) ** 2).sum() for kind in KINDS]
        res[f["key"]] = {str(lead): {"forecasts": x[0], **{kind: 1 - x[2 + j] / x[1] for j, kind in enumerate(KINDS)}}
                         for lead, x in s.items() if x[0] >= MIN_FORECASTS and x[1] > 0}
        print(f"score {f['key']}", flush=True)
    return res


def run(check=False):
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    train = [f for f in fires if f["year"] in e73.TRAIN_YEARS]
    test = [f for f in fires if f["year"] in e73.TEST_YEARS]
    edges, n = quartiles(train)
    acc = count(train, edges)
    prob = probabilities(acc)
    res = {"train_fires": len(train), "train_forecasts": n, "edges": edges,
           "class_cells": {str(lead): acc[lead]["yesterday"][0].sum(1).tolist() for lead in r9.LEADS},
           "fires": score(train if check else test, prob, edges)}
    if not check:
        (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = (("yesterday", "Yesterday's advance, four classes (primary)"), ("three", "Three-day mean advance"),
         ("true", "The true amount's class (a ceiling)"))


def tables(res, check=False):
    e = res["edges"]
    print(f"\n{res['train_fires']} training fires, {res['train_forecasts']} night passes. Quartiles of the advance on "
          f"growth days, in cells per edge cell: the day before {[round(x, 2) for x in e['yesterday']]}; three-day "
          f"mean {[round(x, 2) for x in e['three']]}; the true advance over one, two, three days "
          + "; ".join(str([round(x, 2) for x in e[f'true{lead}']]) for lead in r9.LEADS))
    where = "IN SAMPLE on the training fires (the instrument only)" if check else "on the fires of 2020-2021"
    print(f"\nBrier skill against \"no growth\" {where}\n")
    print("| Days ahead | Table | Fires | Median skill (quartiles) | Above the grew-or-not table on | Median gain "
          "(quartiles) | Gate |")
    print("|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["fires"].values() if str(lead) in v]
        ref = np.array([r["state"] for r in rows])
        q = np.percentile(ref, [25, 50, 75])
        print(f"| {lead} | Grew or not (reference) | {len(rows)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | | |")
        for kind, label in LABEL:
            x = np.array([r[kind] for r in rows])
            q, g = np.percentile(x, [25, 50, 75]), np.percentile(x - ref, [25, 50, 75])
            ok = ((x - ref) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
            gate = ("passes" if ok else "fails") if (kind == "yesterday" and lead == 3 and not check) else ""
            print(f"| {lead} | {label} | {len(rows)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) "
                  f"| {((x - ref) > 0).sum()} of {len(rows)} | {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {gate} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="count and score on the training fires only (in sample)")
    ap.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    args = ap.parse_args()
    if args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    else:
        tables(run(args.check), args.check)
