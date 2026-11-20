#!/usr/bin/env python
"""E108: do two truths made in different ways agree on when a fire grew? (TEST_PLAN v3.48, DS-060)

FEDS (VIIRS active-fire detections) against the perimeters fire teams filed, most from night infrared flights
(NIFC Historic Perimeters, laid on each fire's grid by `fetch_feds_fires_perimeters.py`). No model, no forecast.

A filed record belongs to the night N whose noon-to-noon window holds its stored time (read as local). FEDS's area
"at" night N is read at one of five candidate steps (READINGS). The reading is chosen on the odd-numbered fires
(key order, from 1) by the median within-fire rank correlation of night-to-night growth, and every measure is
reported on the even-numbered ones; the odd half's numbers are printed beside them.

Usage:
    validation/.venv/bin/python validation/scripts/experiments/exp_r9_e108.py
"""
import datetime as dt
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
FIRES = ROOT / "data" / "feds_fires"
OUT = ROOT / "results" / "experiments" / "exp108_two_truths.json"
SOURCE = "perimeters"                            # E110 reads "perimeters_flights"
GROWS = 50                                       # cells of 125 m, as E73's GROWS
MIN_PAIRS = 8
OUTSIDE = 0.02                                   # of the final filed area on the grid
# reading -> (days after night N, hour) of the FEDS step label read for night N
READINGS = {"night N+1": (1, 0), "afternoon N": (0, 12), "afternoon N+1": (1, 12), "night N": (0, 0),
            "night N+2": (2, 0)}
EXPECTED = "night N+1"


def load(key):
    f, p = np.load(FIRES / f"{key}.npz"), np.load(FIRES / SOURCE / f"{key}.npz")
    labels = [dt.datetime.fromisoformat(str(s)) for s in f["step_label"]]
    times = [dt.datetime.fromisoformat(str(s)) for s in p["record_time"]]
    nights = [(t - dt.timedelta(hours=12)).date() for t in times]
    return {"key": key, "feds": f["arrival_step"], "labels": labels, "filed": p["arrival_record"], "nights": nights,
            "infrared": p["record_infrared"]}


def feds_step(fire, night, reading):
    """Index of the last FEDS step labelled at or before the reading's label for this night (-1: before the first)."""
    days, hour = READINGS[reading]
    target = dt.datetime.combine(night + dt.timedelta(days=days), dt.time(hour))
    return int(np.searchsorted([x.timestamp() for x in fire["labels"]], target.timestamp(), side="right")) - 1


def nights_of(fire):
    """night -> index of its last record, for the nights every reading can see inside FEDS's span."""
    first, last = fire["labels"][0], fire["labels"][-1]
    out = {}
    for i, n in enumerate(fire["nights"]):
        lo, hi = dt.datetime.combine(n, dt.time(0)), dt.datetime.combine(n + dt.timedelta(days=2), dt.time(0))
        if first <= lo and hi <= last:
            out[n] = i
    return out


def series(fire, reading):
    """Per night: filed cells, FEDS cells; and the consecutive-night pairs' growths."""
    last = nights_of(fire)
    nights = sorted(last)
    filed = {n: int(((fire["filed"] >= 0) & (fire["filed"] <= last[n])).sum()) for n in nights}
    feds = {n: int(((fire["feds"] >= 0) & (fire["feds"] <= feds_step(fire, n, reading))).sum()) for n in nights}
    pairs = [(a, b) for a, b in zip(nights, nights[1:]) if (b - a).days == 1]
    return {"nights": nights, "filed": filed, "feds": feds, "pairs": pairs, "last": last,
            "g_filed": np.array([filed[b] - filed[a] for a, b in pairs], float),
            "g_feds": np.array([feds[b] - feds[a] for a, b in pairs], float)}


def rho(a, b):
    if len(a) < MIN_PAIRS or np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    return float(spearmanr(a, b)[0])


def measures(fire, reading):
    s = series(fire, reading)
    out = {"pairs": len(s["pairs"]), "rho": rho(s["g_filed"], s["g_feds"])}
    level = [abs(np.log(s["filed"][n] / s["feds"][n])) for n in s["nights"] if s["filed"][n] > 0 and s["feds"][n] > 0]
    ratio = [s["filed"][n] / s["feds"][n] for n in s["nights"] if s["filed"][n] > 0 and s["feds"][n] > 0]
    out["level"] = float(np.median(level)) if level else None
    out["ratio"] = float(np.median(ratio)) if ratio else None
    a, b = fire["filed"] >= 0, fire["feds"] >= 0
    out["iou"] = float((a & b).sum() / max((a | b).sum(), 1))
    grew = (s["g_filed"] >= GROWS, s["g_feds"] >= GROWS)
    out["grew"] = [int((grew[0] & grew[1]).sum()), int((grew[0] & ~grew[1]).sum()), int((~grew[0] & grew[1]).sum()),
                   int((~grew[0] & ~grew[1]).sum())]
    if len(s["pairs"]) >= MIN_PAIRS:
        top = lambda g: (g >= np.percentile(g, 75)) & (g > 0)  # noqa: E731
        out["big"] = [int((top(s["g_feds"]) & top(s["g_filed"])).sum()), int(top(s["g_feds"]).sum())]
    seen = lambda n: bool(fire["infrared"][s["last"][n]])  # noqa: E731
    ir = np.array([seen(x) and seen(y) for x, y in s["pairs"]], bool)
    out["rho_infrared"], out["pairs_infrared"] = rho(s["g_filed"][ir], s["g_feds"][ir]), int(ir.sum())
    # Cells: FEDS's arrival night minus the filed one, for cells whose filed arrival is pinned to one night (the
    # night before also has a record) and whose FEDS arrival is not the first step.
    days, hour = READINGS[reading]
    night_of_step = []
    for lab in fire["labels"]:
        n = lab.date() - dt.timedelta(days=days)
        night_of_step.append(n if lab.hour <= hour else n + dt.timedelta(days=1))
    diffs = []
    pinned = {n for n in s["nights"] if n - dt.timedelta(days=1) in s["last"]}
    rec_night = {i: n for i, n in enumerate(fire["nights"])}
    cells = np.argwhere((fire["filed"] >= 0) & (fire["feds"] >= 1))
    for r, c in cells:
        n = rec_night[int(fire["filed"][r, c])]
        if n in pinned:
            diffs.append((night_of_step[int(fire["feds"][r, c])] - n).days)
    d = np.array(diffs)
    out["cells"] = [int(len(d)), int((d == 0).sum()), int((np.abs(d) <= 1).sum()), int((d < -1).sum()),
                    int((d > 1).sum())]
    return out


def pooled(rows):
    """Summary over fires of one half at one reading."""
    rhos = [r["rho"] for r in rows if r["rho"] is not None]
    g = np.sum([r["grew"] for r in rows], 0)
    n = g.sum()
    po = (g[0] + g[3]) / n
    pe = ((g[0] + g[1]) * (g[0] + g[2]) + (g[2] + g[3]) * (g[1] + g[3])) / n ** 2
    big = np.sum([r["big"] for r in rows if "big" in r], 0)
    cells = np.sum([r["cells"] for r in rows], 0)
    ir = [r["rho_infrared"] for r in rows if r["rho_infrared"] is not None]
    both = [(r["rho_infrared"], r["rho"]) for r in rows if r["rho_infrared"] is not None and r["rho"] is not None]
    q = lambda x: [round(float(v), 3) for v in np.percentile(x, [25, 50, 75])] if len(x) else None  # noqa: E731
    return {"fires": len(rows), "fires_rho": len(rhos), "rho": q(rhos), "pairs": int(n),
            "grew_agree": round(float(po), 3), "kappa": round(float((po - pe) / (1 - pe)), 3),
            "grew_filed": round(float((g[0] + g[1]) / n), 3), "grew_feds": round(float((g[0] + g[2]) / n), 3),
            "big": [int(big[0]), int(big[1]), round(float(big[0] / big[1]), 3)],
            "level": q([r["level"] for r in rows if r["level"] is not None]),
            "ratio": q([r["ratio"] for r in rows if r["ratio"] is not None]), "iou": q([r["iou"] for r in rows]),
            "cells": int(cells[0]), "cells_same": round(float(cells[1] / cells[0]), 3),
            "cells_within1": round(float(cells[2] / cells[0]), 3),
            "cells_feds_earlier": round(float(cells[3] / cells[0]), 3),
            "cells_feds_later": round(float(cells[4] / cells[0]), 3),
            "fires_rho_infrared": len(ir), "rho_infrared": q(ir),
            "infrared_minus_all": q([a - b for a, b in both]) if both else None}


def usable():
    """The fires of SOURCE whose records stay on the fire's grid (v3.48's amendment), loaded, in key order."""
    index = json.loads((FIRES / SOURCE / "index.json").read_text())
    keys = sorted(r["key"] for r in index if "skipped" not in r and r["final_union_km2"] > 0
                  and r["largest_outside_km2"] <= OUTSIDE * r["final_union_km2"])
    return [load(k) for k in keys]


def main():
    fires = usable()
    halves = {"choose (odd-numbered)": fires[0::2], "report (even-numbered)": fires[1::2]}
    scores = {h: {rd: [dict(measures(f, rd), key=f["key"]) for f in fs] for rd in READINGS} for h, fs in halves.items()}
    summary = {h: {rd: pooled(rows) for rd, rows in by.items()} for h, by in scores.items()}
    choose = summary["choose (odd-numbered)"]
    chosen = max(READINGS, key=lambda rd: choose[rd]["rho"][1])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"chosen": chosen, "summary": summary, "scores": scores}, indent=1) + "\n")
    print(f"{len(fires)} fires; reading chosen on the odd-numbered half: {chosen} (expected: {EXPECTED})\n")
    print("Median within-fire rank correlation of night-to-night growth, by reading (fires with a value):")
    for rd in READINGS:
        print(f"  {rd:<14}" + "".join(f"  {h.split()[0]}: {s[rd]['rho'][1]:+.3f} ({s[rd]['fires_rho']})"
                                       for h, s in summary.items()))
    for h, s in summary.items():
        r = s[chosen]
        print(f"\n{h}, reading '{chosen}': {r['fires']} fires, {r['pairs']} consecutive-night pairs")
        print(f"  M1 level   median |ln(filed/FEDS)| {r['level'][1]:.3f} ({r['level'][0]:.3f} to {r['level'][2]:.3f}); "
              f"filed/FEDS {r['ratio'][1]:.2f} ({r['ratio'][0]:.2f} to {r['ratio'][2]:.2f}); final overlap "
              f"{r['iou'][1]:.2f} ({r['iou'][0]:.2f} to {r['iou'][2]:.2f})")
        print(f"  M2 growth  rank correlation {r['rho'][1]:+.2f} ({r['rho'][0]:+.2f} to {r['rho'][2]:+.2f}), "
              f"{r['fires_rho']} fires")
        print(f"  M3 grew    agree on {r['grew_agree']:.0%} of pairs, kappa {r['kappa']:.2f}; grows on "
              f"{r['grew_filed']:.0%} (filed), {r['grew_feds']:.0%} (FEDS)")
        print(f"  M4 big     {r['big'][0]} of {r['big'][1]} FEDS big nights are big in the filed record "
              f"({r['big'][2]:.0%})")
        print(f"  M5 cells   {r['cells']} cells: same night {r['cells_same']:.0%}, within one "
              f"{r['cells_within1']:.0%}; FEDS earlier by 2+ {r['cells_feds_earlier']:.0%}, later by 2+ "
              f"{r['cells_feds_later']:.0%}")
        if r["rho_infrared"]:
            print(f"  M6 infrared pairs only: {r['rho_infrared'][1]:+.2f} ({r['fires_rho_infrared']} fires); minus all "
                  f"pairs, same fires: {r['infrared_minus_all'][1]:+.2f}")
    print("\nPer fire, report half, chosen reading: key, pairs, rho, grew agreement, overlap")
    for r in scores["report (even-numbered)"][chosen]:
        g = r["grew"]
        print(f"  {r['key']}  {r['pairs']:>3}  " + (f"{r['rho']:+.2f}" if r["rho"] is not None else "  -  ")
              + f"  {(g[0] + g[3]) / max(sum(g), 1):.0%}  {r['iou']:.2f}")


if __name__ == "__main__":
    main()
