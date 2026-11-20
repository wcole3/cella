#!/usr/bin/env python
"""E113: a forecast of the flown edge issued from the satellite record (TEST_PLAN v3.53, DS-060)

E112: "yesterday's share" works made and scored in FEDS (+0.058) and in the infrared flights (+0.042), and made
from FEDS and scored on the flights it gains +0.001. That arm spoke only about cells outside FEDS's edge, and
counted as burned every such cell the flights hold on the next night, growth or not. Here the target is fixed
first and the FEDS-made forecast is allowed to speak about every cell the target covers.

A forecast is E112's: three consecutive flown nights N-1, N, N+1; FEDS read at the night step of the same night.
One domain and one target for every arm: the cells the other record does not hold at night N; burned if it
holds them at night N+1 (the other record's growth, nothing else).

Counted first, per forecast: the share of that growth that lies inside FEDS's mask at night N (E112's cross arm
could not see it), and the share of E112's cross-arm "burned" cells that the other record already held at night N.

Arms (what the forecaster reads):
  flown, distance        rows by distance from the other record's mask at N (E112's reference)
  flown, yesterday       that, by class of yesterday's share in the other record (E112's "other -> other")
  FEDS, outside only     rows by distance from FEDS's mask at N for cells outside it; cells inside FEDS's mask
                         get "no growth" (what E112's cross arm amounts to on this target)
  FEDS, signed           rows by signed distance from FEDS's edge: outside as above, inside by depth (1 to 40 cells)
  FEDS, signed x yest.   that, the outside rows by class of yesterday's share in FEDS

Tables counted on the fires of 2016-2019 (filed perimeters), scored on those of 2020-2021 (infrared flights), per
fire with at least 5 forecasts: Brier skill over "no growth".

Usage: python exp_r9_e113.py --check (in sample, the 2016-2019 fires only) | (no flag)
Writes: results/experiments/exp113_flown_edge_from_feds.json
"""
import argparse
import json

import numpy as np
from scipy.ndimage import distance_transform_edt

import exp_r9_e108 as e108
import exp_r9_e112 as e112

OUT = e108.OUT.with_name("exp113_flown_edge_from_feds.json")
ROWS, YC = e112.ROWS, e112.YC
DEPTH = 40                                       # rows inside FEDS's edge: depth 1 to 40 cells (5 km), deeper clamps
SIGNED = DEPTH + ROWS                            # index DEPTH - depth for inside cells, DEPTH + row for outside
ARMS = ("flown_distance", "flown_yesterday", "feds_outside", "feds_signed", "feds_signed_yesterday")
NAME = {"flown_distance": "flown, distance", "flown_yesterday": "flown, yesterday's share",
        "feds_outside": "FEDS, outside only", "feds_signed": "FEDS, signed distance",
        "feds_signed_yesterday": "FEDS, signed x yesterday's"}
KEEP = 0.5                                       # the gate: share of the flown-state skill a FEDS-state forecast keeps


def signed_rows(mask):
    """Row index by signed distance from the mask's edge, for every cell of the grid."""
    out = DEPTH + np.clip(np.rint(distance_transform_edt(~mask)), 1, ROWS - 1).astype(int)
    depth = np.clip(np.rint(distance_transform_edt(mask)), 1, DEPTH).astype(int)
    return np.where(mask, DEPTH - depth, out)


def count(rows, domain, burned, size):
    return (np.bincount(rows[domain], minlength=size).astype(float),
            np.bincount(rows[domain], weights=burned[domain], minlength=size).astype(float))


def forecasts(fire):
    """The fire's forecasts in order: counts by row for each state, yesterday's counts, and the parts of the growth."""
    s = e108.series(fire, e108.EXPECTED)
    other = lambda n: (fire["filed"] >= 0) & (fire["filed"] <= s["last"][n])  # noqa: E731
    feds = lambda n: (fire["feds"] >= 0) & (fire["feds"] <= e108.feds_step(fire, n, e108.EXPECTED))  # noqa: E731
    out = []
    for (a, b), (b2, c) in zip(s["pairs"], s["pairs"][1:]):
        if b != b2:
            continue
        fa, fb, oa, ob, oc = feds(a), feds(b), other(a), other(b), other(c)
        domain = ~ob
        flown = count(np.clip(np.rint(distance_transform_edt(~ob)), 1, ROWS - 1).astype(int), domain, oc, ROWS)
        signed = count(signed_rows(fb), domain, oc, SIGNED)
        growth = oc & ~ob
        out.append({"flown": flown, "signed": signed, "y_flown": e112.by_row(oa, ob), "y_feds": e112.by_row(fa, fb),
                    "growth": int(growth.sum()), "growth_inside_feds": int((growth & fb).sum()),
                    "cross_burned": int((oc & ~fb).sum()), "cross_stale": int((oc & ob & ~fb).sum())})
    return out


def build(windows):
    rows, srows = np.arange(ROWS), np.arange(SIGNED)
    n, b = sum(w["flown"][0] for w in windows), sum(w["flown"][1] for w in windows)
    sn, sb = sum(w["signed"][0] for w in windows), sum(w["signed"][1] for w in windows)
    yn, yb, zn, zb = np.zeros((ROWS, YC)), np.zeros((ROWS, YC)), np.zeros((SIGNED, YC)), np.zeros((SIGNED, YC))
    for w in windows:
        cls = e112.y_class(*w["y_flown"])
        yn[rows, cls] += w["flown"][0]
        yb[rows, cls] += w["flown"][1]
        cls = signed_class(w)
        zn[srows, cls] += w["signed"][0]
        zb[srows, cls] += w["signed"][1]
    dist, sdist = e112.share(b, n), e112.share(sb, sn)
    outside = sdist.copy()
    outside[:DEPTH] = 0.0
    def fill(cells, burned, under):
        return np.where(cells >= e112.MIN_CELLS, e112.share(burned, cells), under)

    return {"flown_distance": dist, "flown_yesterday": fill(yn, yb, dist[:, None]), "feds_outside": outside,
            "feds_signed": sdist, "feds_signed_yesterday": fill(zn, zb, sdist[:, None])}


def signed_class(w):
    """Class of FEDS's yesterday's share for each signed row: the outside rows carry it, the inside rows class 0."""
    cls = np.zeros(SIGNED, int)
    cls[DEPTH:] = e112.y_class(*w["y_feds"])
    return cls


def skills(windows, t):
    burned = sum(w["flown"][1].sum() for w in windows)
    if burned <= 0:
        return None
    e, rows, srows = np.zeros(len(ARMS)), np.arange(ROWS), np.arange(SIGNED)
    for w in windows:
        err = lambda nb, q: float((nb[1] * (1 - q) ** 2 + (nb[0] - nb[1]) * q ** 2).sum())  # noqa: E731
        e += [err(w["flown"], t["flown_distance"]),
              err(w["flown"], t["flown_yesterday"][rows, e112.y_class(*w["y_flown"])]),
              err(w["signed"], t["feds_outside"]), err(w["signed"], t["feds_signed"]),
              err(w["signed"], t["feds_signed_yesterday"][srows, signed_class(w)])]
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
            tot = {x: sum(w[x] for w in d) for x in ("growth", "growth_inside_feds", "cross_burned", "cross_stale")}
            res[k] = {"forecasts": len(d), **dict(zip(ARMS, s)), **tot}
    print(f"{what}: {len(res)} fires with at least {e112.MIN_FORECASTS} forecasts and growth, "
          f"{sum(r['forecasts'] for r in res.values())} forecasts\n")
    inside = [r["growth_inside_feds"] / r["growth"] for r in res.values()]
    stale = [r["cross_stale"] / r["cross_burned"] for r in res.values() if r["cross_burned"]]
    print("the other record's growth of a night:")
    pooled = sum(r["growth_inside_feds"] for r in res.values()) / sum(r["growth"] for r in res.values())
    print(e112.line("share inside FEDS's mask", inside, ".2f") + f"; pooled {pooled:.2f}")
    print(e112.line("E112 cross arm: share stale", stale, ".2f"))
    print("\nBrier skill over \"no growth\", one domain and target:")
    for a in ARMS:
        print(e112.line(NAME[a], [r[a] for r in res.values()]) + f"; above zero on "
              f"{sum(r[a] > 0 for r in res.values())} of {len(res)}")
    ref = np.array([r["flown_distance"] for r in res.values()])
    print("\nagainst the flown-state distance table, same fires:")
    for a in ARMS[1:]:
        d = np.array([r[a] for r in res.values()]) - ref
        print(e112.line(NAME[a], d, "+.4f") + f"; above on {(d > 0).sum()} of {len(d)}")
    d = np.array([r["feds_signed_yesterday"] - r["feds_signed"] for r in res.values()])
    print(e112.line("yesterday's over signed (FEDS)", d, "+.4f") + f"; above zero on {(d > 0).sum()} of {len(d)}")
    med = lambda a: float(np.median([r[a] for r in res.values()]))  # noqa: E731
    kept = med("feds_signed") / med("flown_distance")
    print(f"\nthe gate: the signed FEDS table keeps at least {KEEP:.0%} of the flown-state distance table's median "
          f"skill ({med('feds_signed'):+.3f} of {med('flown_distance'):+.3f} = {kept:.0%}) and is above zero on at "
          f"least 60% of fires ({np.mean([r['feds_signed'] > 0 for r in res.values()]):.0%}) -> "
          f"{'passes' if kept >= KEEP and np.mean([r['feds_signed'] > 0 for r in res.values()]) >= 0.6 else 'fails'}")
    if not args.check:
        OUT.write_text(json.dumps({"fires_train": sorted(train), "scores": res}, indent=1) + "\n")
        print("\nper fire: key, forecasts, growth inside FEDS, " + ", ".join(NAME[a] for a in ARMS))
        for k, r in res.items():
            print(f"  {k} {r['forecasts']:>3}  {r['growth_inside_feds'] / r['growth']:.2f}  "
                  + "  ".join(f"{r[a]:+.3f}" for a in ARMS))


if __name__ == "__main__":
    main()
