#!/usr/bin/env python
"""After E94 (not pre-registered; TEST_PLAN rule 10): is "the amount-weighted model adds more to distance than the
default filter" the same in every seed and in each half of a fire's forecasts, and where does it come from?

E94's gate asked only that the gain over distance not fall by more than 0.005. It rose on six fires of six at every
lead. That reading was not registered, so it is checked on samples that share less before it is written up:

  1. the gain seed by seed (each seed's own ensemble on the held-out fire; tables from the other five fires of the
     same arm, all seeds): the lowest amount-weighted seed against the highest default seed;
  2. the gain on the held-out fire's even-numbered and odd-numbered forecasts separately, both arms;
  3. how the two maps spread their probability: of the outside cells within 5 km of the live edge, the share in
     each band of the model's probability and how often each band burned;
  4. within one forecast and one distance row, the odds that the model's higher-rated cells burn against its
     lower-rated (Mantel-Haenszel), both arms.

Both arms are cut at each scenario's last kept observation (E76's Bear ran past 2 September).

Usage: python diag_r9_e94_by_seed.py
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

NEAR = slice(1, 41)                             # distance rows to 5 km
BANDS = (("none", slice(0, 1)), ("up to 0.5", slice(1, 6)), ("0.5 to 0.9", slice(6, 10)), ("over 0.9", slice(10, 11)))


def load(arm, fire, seed):
    rep = json.loads((e94.ARMS[arm] / f"{fire}_lead3_seed{seed}.json").read_text())
    end = e94.last_hour(fire) + 1e-6
    out = {lead: [] for lead in r9.LEADS}
    for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
        if p["hours"] <= end:
            out[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float)))
    return out


def tot(ws):
    return sum(w[0] for w in ws), sum(w[1] for w in ws)


def share(b, n):
    return np.where(n > 0, b / np.maximum(n, 1), 0.0)


def gains(data, fire, lead):
    """Per seed, and on even and odd forecasts: the gain of distance x probability over distance on `fire`, tables
    from the other five fires."""
    others = [g for g in c.FIRES if g != fire]
    cells = sum(tot(d[lead])[0] for g in others for d in data[g])
    burned = sum(tot(d[lead])[1] for g in others for d in data[g])
    by_dist = share(burned.sum(1), cells.sum(1))[:, None] * np.ones_like(cells)
    both = np.where(cells >= e76.MIN_CELLS, share(burned, cells), by_dist)

    def gain(ws):
        n, b = tot(ws)
        return (e76.hist_sse(n, b, by_dist) - e76.hist_sse(n, b, both)) / b.sum()

    return ([gain(d[lead]) for d in data[fire]], np.mean([gain(d[lead][0::2]) for d in data[fire]]),
            np.mean([gain(d[lead][1::2]) for d in data[fire]]))


def mh(ws, hi, lo):
    num = den = 0.0
    for n, b in ws:
        a, a_n = b[NEAR, hi].sum(1), n[NEAR, hi].sum(1)
        cc, c_n = b[NEAR, lo].sum(1), n[NEAR, lo].sum(1)
        ok = (a_n > 0) & (c_n > 0)
        tot_n = (a_n + c_n)[ok]
        num += (a[ok] * (c_n - cc)[ok] / tot_n).sum()
        den += ((a_n - a)[ok] * cc[ok] / tot_n).sum()
    return num / den if den > 0 else float("nan")


if __name__ == "__main__":
    data = {arm: {f: [load(arm, f, s) for s in range(5)] for f in c.FIRES} for arm in e94.ARMS}

    print("\nGain of distance x the model's probability over distance alone (tables from the other five fires of the "
          "same arm): default filter / amount weights\n")
    print("| Fire | Lead | Mean over seeds | Seeds, lowest to highest: default | Amount | Lowest amount seed above "
          "the highest default seed | Even-numbered forecasts | Odd-numbered |")
    print("|---|---|---|---|---|---|---|---|")
    clear = halves = rows = 0
    for fire in c.FIRES:
        for lead in r9.LEADS:
            (ds, de, do), (as_, ae, ao) = (gains(data[arm], fire, lead) for arm in ("default", "amount"))
            rows += 1
            clear += int(min(as_) > max(ds))
            halves += int(ae > de) + int(ao > do)
            print(f"| {r9.name(fire)} | {lead} | {np.mean(ds):+.3f} / {np.mean(as_):+.3f} "
                  f"| {min(ds):+.3f} to {max(ds):+.3f} | {min(as_):+.3f} to {max(as_):+.3f} "
                  f"| {'yes' if min(as_) > max(ds) else 'no'} | {de:+.3f} / {ae:+.3f} | {do:+.3f} / {ao:+.3f} |")
    print(f"\nEvery amount-weighted seed above every default seed on {clear} of {rows} fire-leads; the amount-weighted "
          f"half above the default half on {halves} of {2 * rows} halves")

    print("\nOutside cells within 5 km of the live edge, one observation ahead, all seeds: share of cells in each band "
          "of the model's probability (share of them that burned): default filter / amount weights\n")
    print("| Fire | " + " | ".join(name for name, _ in BANDS) + " |")
    print("|---|" + "---|" * len(BANDS))
    for fire in c.FIRES:
        cell = []
        for _, band in BANDS:
            parts = []
            for arm in e94.ARMS:
                n, b = tot([w for d in data[arm][fire] for w in d[1]])
                parts.append(f"{n[NEAR, band].sum() / n[NEAR].sum():.1%} ({share(b[NEAR, band].sum(), n[NEAR, band].sum()):.0%})")
            cell.append(" / ".join(parts))
        print(f"| {r9.name(fire)} | " + " | ".join(cell) + " |")

    print("\nWithin the same forecast and the same distance row (to 5 km): odds that a cell burns, the model's cells "
          "rated over a half against those rated under (Mantel-Haenszel): default filter / amount weights\n")
    print("| Fire | " + " | ".join(f"Lead {lead}" for lead in r9.LEADS) + " |")
    print("|---|" + "---|" * len(r9.LEADS))
    for fire in c.FIRES:
        print(f"| {r9.name(fire)} | " + " | ".join(
            " / ".join(f"{mh([w for d in data[arm][fire] for w in d[lead]], slice(6, 11), slice(1, 6)):.2f}"
                       for arm in e94.ARMS) for lead in r9.LEADS) + " |")
