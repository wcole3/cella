#!/usr/bin/env python
"""After E95 (not pre-registered): the same fires, the same grain, the same tables; only the scenario's source
differs.

E95: the pack coarsened to 120 m keeps what the model adds to a distance table. The model on FEDS fires at 125 m
adds +0.006 (E88, E92). Those are different fires and different tables. The five pre-fire campaign fires were
also run in FEDS form in E88 and E92's confirmation (FEDS perimeters, gridMET daily wind, LANDFIRE 2016 fuel on
the FEDS grid, 125 m, twelve ticks a day). Here both forms are scored the same way: the gain of distance x the
model's probability over distance, tables counted on the other four fires of the same form and filter (200-cell
bins, not split by yesterday), five seeds. FEDS's Bear is the whole North Complex (92-two-truths.md).

Usage: python diag_r9_e95_same_fires.py
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

FEDS = {"default": c.EXP / "exp88_model_hundred", "amount": c.EXP / "exp90_confirm_amount_floor_b3"}


def load_feds(arm, key, seed):
    rep = json.loads((FEDS[arm] / f"{key}_lead3_seed{seed}.json").read_text())
    out = {}
    for lead in r9.LEADS:
        ps = [p for p in rep["lead"]["probability"] if p["lead"] == lead]
        ws = [w for a in rep["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == lead for w in a["windows"]]
        out[lead] = {"hist": (sum(np.array(p["hist_cells"], float) for p in ps),
                              sum(np.array(p["hist_burned"], float) for p in ps)),
                     "sse": sum(p["sse"] for p in ps), "burned": sum(p["burned"] for p in ps),
                     "n": len(ps), "mask": r9.pool(ws)}
    return out


if __name__ == "__main__":
    keys = {f["campaign_name"]: f["key"] for f in e88.fires(e88.VARIANT) if f["campaign_name"]}
    res = json.loads((c.EXP / e95.OUT).read_text())
    feds = {arm: {f: [load_feds(arm, keys[f], s) for s in e88.SEEDS] for f in e95.FIRES} for arm in FEDS}
    print("\nDefault filter / amount weights. Pack: the pack's masks and wind coarsened to 120 m (E95). FEDS: the same "
          "fire from FEDS perimeters at 125 m with gridMET wind (E88, E92)\n")
    print("| Fire | Lead | Forecasts scored: pack, FEDS | Gain over distance, pack 120 m | Gain, FEDS 125 m "
          "| Distance table's skill: pack, FEDS | Raw map, pack | Raw map, FEDS | Mask growth / observed, FEDS |")
    print("|---|---|---|---|---|---|---|---|---|")
    for f in e95.FIRES:
        for lead in r9.LEADS:
            pk = {arm: res[f"120|{arm}|{f}|{lead}"] for arm in FEDS}
            fd, n_pack = {}, 0
            for arm in FEDS:
                dist, both = e95.table_scores(feds[arm], f, lead, e76.MIN_CELLS)
                d = [x[lead] for x in feds[arm][f]]
                fd[arm] = {"gain": both - dist, "distance": dist,
                           "raw": statistics.mean(1 - x["sse"] / x["burned"] for x in d),
                           "growth": statistics.mean(x["mask"]["growth_ratio"] for x in d), "n": d[0]["n"]}
            rep = json.loads(e95.report(120, "amount", f, 0).read_text())
            n_pack = sum(1 for p in rep["lead"]["probability"] if p["lead"] == lead)
            pair = lambda g: " / ".join(f"{g(arm):+.3f}" for arm in FEDS)  # noqa: E731
            print(f"| {r9.name(f)} | {lead} | {n_pack}, {fd['amount']['n']} | {pair(lambda a: pk[a]['gain'])} "
                  f"| {pair(lambda a: fd[a]['gain'])} | {pk['amount']['distance']:+.3f}, {fd['amount']['distance']:+.3f} "
                  f"| {pair(lambda a: pk[a]['raw'])} | {pair(lambda a: fd[a]['raw'])} "
                  f"| {fd['default']['growth']:.2f} / {fd['amount']['growth']:.2f} |")
