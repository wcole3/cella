#!/usr/bin/env python
"""E116: the flown edge forecast from both records at once (TEST_PLAN v3.55, DS-060)

E113: the flown state's own table and a table over signed distance from FEDS's edge forecast the next night's
flown growth about equally (+0.049 and +0.074 over "no growth"), from different knowledge: where the flown edge
is, and where the satellite has seen fire since. A fire team has both. Here one table reads both.

E113's forecasts, domain and target: three consecutive flown nights; the cells the other record does not hold at
night N; burned if it holds them at N+1. Arms:

  flown, distance              E113 (a), the reference
  flown, yesterday's share     E113 (b), the best flown-state table
  FEDS, signed distance        E113 (d)
  both                         rows by distance from the other record's mask, split by whether FEDS holds the cell
  both x yesterday's share     that, by class of yesterday's share in the other record

Tables counted on the fires of 2016-2019 (filed perimeters), scored on those of 2020-2021 (infrared flights), per
fire with at least 5 forecasts: Brier skill over "no growth". A bin with under 200 cells falls back to the next
coarser table.

Usage: python exp_r9_e116.py --check (in sample, the 2016-2019 fires only) | (no flag)
Writes: results/experiments/exp116_both_records.json
"""
import argparse
import json

import numpy as np
from scipy.ndimage import distance_transform_edt

import exp_r9_e108 as e108
import exp_r9_e112 as e112
import exp_r9_e113 as e113

OUT = e108.OUT.with_name("exp116_both_records.json")
ROWS, YC = e112.ROWS, e112.YC
ARMS = ("flown_distance", "flown_yesterday", "feds_signed", "both", "both_yesterday")
NAME = {"flown_distance": "flown, distance", "flown_yesterday": "flown, yesterday's share",
        "feds_signed": "FEDS, signed distance", "both": "both records", "both_yesterday": "both x yesterday's"}
GAIN, SHARE = 0.01, 0.6                          # the standing gate (v3.30): both x yesterday's over flown, yesterday's


def forecasts(fire):
    s = e108.series(fire, e108.EXPECTED)
    other = lambda n: (fire["filed"] >= 0) & (fire["filed"] <= s["last"][n])  # noqa: E731
    feds = lambda n: (fire["feds"] >= 0) & (fire["feds"] <= e108.feds_step(fire, n, e108.EXPECTED))  # noqa: E731
    out = []
    for (a, b), (b2, c) in zip(s["pairs"], s["pairs"][1:]):
        if b != b2:
            continue
        fb, oa, ob, oc = feds(b), other(a), other(b), other(c)
        domain = ~ob
        row = np.clip(np.rint(distance_transform_edt(~ob)), 1, ROWS - 1).astype(int)
        two = row * 2 + fb                       # row and whether FEDS holds the cell, in one index
        n2, b2_ = e113.count(two, domain, oc, ROWS * 2)
        out.append({"both": (n2.reshape(ROWS, 2), b2_.reshape(ROWS, 2)),
                    "signed": e113.count(e113.signed_rows(fb), domain, oc, e113.SIGNED),
                    "y_flown": e112.by_row(oa, ob)})
    return out


def build(windows):
    rows = np.arange(ROWS)
    n2, b2 = sum(w["both"][0] for w in windows), sum(w["both"][1] for w in windows)
    sn, sb = sum(w["signed"][0] for w in windows), sum(w["signed"][1] for w in windows)
    yn, yb = np.zeros((ROWS, YC)), np.zeros((ROWS, YC))
    zn, zb = np.zeros((ROWS, 2, YC)), np.zeros((ROWS, 2, YC))
    for w in windows:
        cls = e112.y_class(*w["y_flown"])
        yn[rows, cls] += w["both"][0].sum(1)
        yb[rows, cls] += w["both"][1].sum(1)
        zn[rows, :, cls] += w["both"][0]
        zb[rows, :, cls] += w["both"][1]

    def fill(cells, burned, under):
        return np.where(cells >= e112.MIN_CELLS, e112.share(burned, cells), under)

    dist = e112.share(b2.sum(1), n2.sum(1))
    both = fill(n2, b2, dist[:, None])
    return {"flown_distance": dist, "flown_yesterday": fill(yn, yb, dist[:, None]),
            "feds_signed": e112.share(sb, sn), "both": both, "both_yesterday": fill(zn, zb, both[:, :, None])}


def skills(windows, t):
    burned = sum(w["both"][1].sum() for w in windows)
    if burned <= 0:
        return None
    e, rows = np.zeros(len(ARMS)), np.arange(ROWS)
    for w in windows:
        err = lambda nb, q: float((nb[1] * (1 - q) ** 2 + (nb[0] - nb[1]) * q ** 2).sum())  # noqa: E731
        cls = e112.y_class(*w["y_flown"])
        one = (w["both"][0].sum(1), w["both"][1].sum(1))
        e += [err(one, t["flown_distance"]), err(one, t["flown_yesterday"][rows, cls]),
              err(w["signed"], t["feds_signed"]), err(w["both"], t["both"]),
              err(w["both"], t["both_yesterday"][rows, :, cls])]
    return (1 - e / burned).tolist()


def load(source):
    e108.SOURCE = source
    return {f["key"]: forecasts(f) for f in e108.usable()}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="in sample on the 2016-2019 fires only: the instrument")
    args = ap.parse_args()
    train = load("perimeters")
    tables = build([w for d in train.values() for w in d])
    test = train if args.check else load("perimeters_flights")
    what = "in sample, the 2016-2019 fires (the instrument only)" if args.check else "the 2020-2021 fires"
    res = {}
    for k, d in test.items():
        s = skills(d, tables) if len(d) >= e112.MIN_FORECASTS else None
        if s is not None:
            res[k] = {"forecasts": len(d), **dict(zip(ARMS, s))}
    print(f"{what}: {len(res)} fires with at least {e112.MIN_FORECASTS} forecasts and growth, "
          f"{sum(r['forecasts'] for r in res.values())} forecasts\n")
    print("the table, rows 1, 2, 4, 8 cells from the other record's mask: share burned where FEDS does not hold "
          "the cell | where it does")
    for r in (1, 2, 4, 8):
        print(f"  {r}: {tables['both'][r, 0]:.3f} | {tables['both'][r, 1]:.3f}")
    print("\nBrier skill over \"no growth\":")
    for a in ARMS:
        print(e112.line(NAME[a], [r[a] for r in res.values()]) + f"; above zero on "
              f"{sum(r[a] > 0 for r in res.values())} of {len(res)}")
    for ref, arms in (("flown_distance", ARMS[1:]), ("flown_yesterday", ("both", "both_yesterday")),
                      ("feds_signed", ("both",)), ("both", ("both_yesterday",))):
        print(f"\nagainst {NAME[ref]}, same fires:")
        for a in arms:
            d = np.array([r[a] - r[ref] for r in res.values()])
            print(e112.line(NAME[a], d, "+.4f") + f"; above on {(d > 0).sum()} of {len(d)}")
    d = np.array([r["both_yesterday"] - r["flown_yesterday"] for r in res.values()])
    ok = np.median(d) >= GAIN and (d > 0).mean() >= SHARE
    print(f"\nthe gate: both x yesterday's over the flown state's best table, median {np.median(d):+.4f} (asked "
          f"{GAIN:+.2f}), above on {(d > 0).mean():.0%} (asked {SHARE:.0%}) -> {'passes' if ok else 'fails'}")
    if not args.check:
        OUT.write_text(json.dumps({"fires_train": sorted(train), "scores": res}, indent=1) + "\n")
        print("\nper fire: key, forecasts, " + ", ".join(NAME[a] for a in ARMS))
        for k, r in res.items():
            print(f"  {k} {r['forecasts']:>3}  " + "  ".join(f"{r[a]:+.3f}" for a in ARMS))


if __name__ == "__main__":
    main()
