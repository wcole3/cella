#!/usr/bin/env python
"""After E76 (not pre-registered): is "the model's probability adds to distance" the same in every seed, and in
each half of a fire's forecasts?

E76's second gate compares two tables counted on the other five fires: distance, and distance x the model's
probability. The gain was above zero on every fire at every lead, a reading that was not the gate. Two checks on
samples that share less: (1) the gain seed by seed (each seed's own ensemble on the held-out fire; tables still
from the other five fires, all seeds); (2) the gain on the held-out fire's even-numbered and odd-numbered
forecasts separately.

Usage: python diag_r9_e76_by_seed.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402


def load(fire, seed):
    rep = json.loads((c.EXP / "exp76_model_vs_table" / f"{fire}_lead3_seed{seed}.json").read_text())
    out = {lead: [] for lead in r9.LEADS}
    for p in sorted(rep["lead"]["probability"], key=lambda p: (p["issued_hours"], p["lead"])):
        out[p["lead"]].append((np.array(p["hist_cells"], float), np.array(p["hist_burned"], float)))
    return out


if __name__ == "__main__":
    data = {f: [load(f, s) for s in range(5)] for f in c.FIRES}
    tot = lambda ws: (sum(w[0] for w in ws), sum(w[1] for w in ws))  # noqa: E731
    print("\nGain of distance x the model's probability over distance alone (both counted on the other five fires)\n")
    print("| Fire | Lead | Mean over seeds | Lowest seed | Highest seed | Even-numbered forecasts | Odd-numbered |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        others = [g for g in c.FIRES if g != fire]
        for lead in r9.LEADS:
            cells = sum(tot(d[lead])[0] for g in others for d in data[g])
            burned = sum(tot(d[lead])[1] for g in others for d in data[g])
            share = lambda b, n: np.where(n > 0, b / np.maximum(n, 1), 0.0)  # noqa: E731
            by_dist = share(burned.sum(1), cells.sum(1))[:, None] * np.ones_like(cells)
            both = np.where(cells >= e76.MIN_CELLS, share(burned, cells), by_dist)

            def gain(ws):
                n, b = tot(ws)
                return (e76.hist_sse(n, b, by_dist) - e76.hist_sse(n, b, both)) / b.sum()

            seeds = [gain(d[lead]) for d in data[fire]]
            even = np.mean([gain(d[lead][0::2]) for d in data[fire]])
            odd = np.mean([gain(d[lead][1::2]) for d in data[fire]])
            print(f"| {r9.name(fire)} | {lead} | {np.mean(seeds):+.3f} | {min(seeds):+.3f} | {max(seeds):+.3f} "
                  f"| {even:+.3f} | {odd:+.3f} |")

    # Direction or amount? Within one forecast and one distance row, do the cells the model rates higher burn more
    # often? Mantel-Haenszel odds ratio over (forecast, distance row) strata, rows to 5 km, all seeds.
    print("\nWithin the same forecast and the same distance: odds that a cell burns, the model's higher-rated cells "
          "against its lower-rated (Mantel-Haenszel over forecast x distance strata, to 5 km)\n")
    print("| Fire | Lead | Probability over a half against under | Any probability against none | Strata with both "
          "kinds (first comparison) |")
    print("|---|---|---|---|---|")

    def mh(ws, hi, lo):
        num = den = 0.0
        strata = 0
        for n, b in ws:
            a, a_n = b[1:41, hi].sum(1), n[1:41, hi].sum(1)
            cc, c_n = b[1:41, lo].sum(1), n[1:41, lo].sum(1)
            ok = (a_n > 0) & (c_n > 0)
            tot_n = (a_n + c_n)[ok]
            num += (a[ok] * (c_n - cc)[ok] / tot_n).sum()
            den += ((a_n - a)[ok] * cc[ok] / tot_n).sum()
            strata += int(ok.sum())
        return (num / den if den > 0 else float("nan")), strata

    for fire in c.FIRES:
        for lead in r9.LEADS:
            ws = [w for d in data[fire] for w in d[lead]]
            (o1, s1), (o2, _) = mh(ws, slice(6, 11), slice(1, 6)), mh(ws, slice(1, 11), slice(0, 1))
            print(f"| {r9.name(fire)} | {lead} | {o1:.2f} | {o2:.2f} | {s1} |")
