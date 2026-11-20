#!/usr/bin/env python
"""E109: is FEDS's lead over the filed perimeter a matter of space or of time? (TEST_PLAN v3.49, DS-060)

E108's fires, nights and halves. FEDS is read at the night step of N+1 moved by j half-day steps and shrunk by r
cells; per fire, the mean over its growing nights of the overlap with the filed burned area. The best shift alone,
the best shrink alone and the best pair are chosen on the odd-numbered fires and reported on the even-numbered.

Usage:
    validation/.venv/bin/python validation/scripts/experiments/exp_r9_e109.py
"""
import datetime as dt
import json

import numpy as np
from scipy import ndimage

import exp_r9_e108 as e108

OUT = e108.OUT.with_name("exp109_shrink_or_shift.json")
SHIFTS = (1, 0, -1, -2, -3, -4, -6)             # half-day steps of FEDS, from the night step of N+1
SHRINKS = tuple(range(7))                       # cells of 125 m
GROWING = (0.05, 0.95)                          # of the final filed area


def feds_mask(fire, night, shift, cache):
    """FEDS's burned area at the night step of N+1 moved by `shift` half-days (label time, not step count)."""
    target = dt.datetime.combine(night + dt.timedelta(days=1), dt.time(0)) + dt.timedelta(hours=12 * shift)
    step = int(np.searchsorted([x.timestamp() for x in fire["labels"]], target.timestamp(), side="right")) - 1
    if step not in cache:
        mask = (fire["feds"] >= 0) & (fire["feds"] <= step)
        cache[step] = ndimage.distance_transform_edt(mask)
    return cache[step]


def overlaps(fire):
    """(shift, shrink) -> mean overlap over the fire's growing nights; None when it has none."""
    last = e108.nights_of(fire)
    final = float((fire["filed"] >= 0).sum())
    cache, got = {}, {(j, r): [] for j in SHIFTS for r in SHRINKS}
    for n in sorted(last):
        filed = (fire["filed"] >= 0) & (fire["filed"] <= last[n])
        if not GROWING[0] * final <= filed.sum() <= GROWING[1] * final:
            continue
        for j in SHIFTS:
            depth = feds_mask(fire, n, j, cache)
            for r in SHRINKS:
                feds = depth > r
                got[j, r].append(float((filed & feds).sum() / max((filed | feds).sum(), 1)))
    return {k: float(np.mean(v)) for k, v in got.items()} if got[0, 0] else None


def shrunk(fire, r):
    """The fire with FEDS's arrival step replaced by the first step at which the cell is inside the shrunk area."""
    arrival = np.full(fire["feds"].shape, -1, np.int16)
    for step in range(len(fire["labels"])):
        inside = ndimage.distance_transform_edt((fire["feds"] >= 0) & (fire["feds"] <= step)) > r
        arrival[inside & (arrival < 0)] = step
    return {**fire, "feds": arrival}


def main():
    index = json.loads((e108.FIRES / "perimeters" / "index.json").read_text())
    keys = sorted(r["key"] for r in index if "skipped" not in r and r["final_union_km2"] > 0
                  and r["largest_outside_km2"] <= e108.OUTSIDE * r["final_union_km2"])
    fires = [e108.load(k) for k in keys]
    table = {f["key"]: overlaps(f) for f in fires}
    halves = {"choose": [f["key"] for f in fires[0::2] if table[f["key"]]],
              "report": [f["key"] for f in fires[1::2] if table[f["key"]]]}
    med = lambda half, k: float(np.median([table[x][k] for x in halves[half]]))  # noqa: E731
    best_shift = max(SHIFTS, key=lambda j: med("choose", (j, 0)))
    best_shrink = max(SHRINKS, key=lambda r: med("choose", (0, r)))
    best_pair = max(table[halves["choose"][0]], key=lambda k: med("choose", k))
    print(f"{len(fires)} fires; with growing nights: {len(halves['choose'])} choosing, "
          f"{len(halves['report'])} reporting")
    print(f"chosen on the choosing half: shift {best_shift:+d} half-days, shrink {best_shrink} cells, "
          f"pair (shift {best_pair[0]:+d}, shrink {best_pair[1]})\n")
    print("Median overlap by shift (r = 0) and by shrink (j = 0): choosing, reporting")
    for j in SHIFTS:
        print(f"  shift {j:+d}   {med('choose', (j, 0)):.3f}  {med('report', (j, 0)):.3f}")
    for r in SHRINKS:
        print(f"  shrink {r}   {med('choose', (0, r)):.3f}  {med('report', (0, r)):.3f}")
    out = {"best_shift": best_shift, "best_shrink": best_shrink, "best_pair": list(best_pair), "halves": halves,
           "table": {k: ({f"{j},{r}": v for (j, r), v in t.items()} if t else None) for k, t in table.items()}}
    for half, ks in halves.items():
        over = sum(table[k][0, best_shrink] > table[k][best_shift, 0] for k in ks)
        print(f"\n{half}: as it is {med(half, (0, 0)):.3f}; best shift {med(half, (best_shift, 0)):.3f}; best shrink "
              f"{med(half, (0, best_shrink)):.3f}; best pair {med(half, best_pair):.3f}; shrink above shift on "
              f"{over} of {len(ks)} fires; median of shrink minus shift "
              f"{np.median([table[k][0, best_shrink] - table[k][best_shift, 0] for k in ks]):+.3f}")
        out[half] = {}
        for name, r in (("as it is", 0), ("shrunk", best_shrink)):
            rows = [e108.measures(shrunk(f, r) if r else f, e108.EXPECTED) for f in fires if f["key"] in ks]
            p = e108.pooled(rows)
            out[half][name] = p
            print(f"  {name:<9} cells same night {p['cells_same']:.0%}, within one {p['cells_within1']:.0%}, FEDS "
                  f"earlier by 2+ {p['cells_feds_earlier']:.0%}, later by 2+ {p['cells_feds_later']:.0%} "
                  f"({p['cells']} cells); "
                  f"growth correlation {p['rho'][1]:+.2f} ({p['fires_rho']} fires); grew-or-not {p['grew_agree']:.0%}; "
                  f"big nights {p['big'][2]:.0%}; filed/FEDS area {p['ratio'][1]:.2f}")
    OUT.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
