#!/usr/bin/env python
"""How well do two records of the same fire agree on what burned each day? (DS-047; not a forecaster.)

The pack's daily masks (30 m) and FEDS's perimeters (rasterised on the pack's own grid, `feds.json`) are two
satellite-derived records of the same six fires. Since the re-stamp they are on one clock. For each pack
observation after the first, take the cells each record says burned between the previous observation and this
one (each by its own masks), and score one record's growth as if it were a forecast of the other's:

  Brier skill against "no growth"   1 - (cells only one of them burns) / (cells the "truth" burns): the score of
                                    E75 to E89 for a 0/1 map. A perfect forecast scored against the *other*
                                    record would get this.
  tolerant F1 (375 m)               the campaign's mask score, between the two growths

Both ways round. FEDS's step for a pack observation is the one nearest in time (night passes, within 3 h).

Usage: python diag_r9_two_truths.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

TOL_M = 375.0


def fire(name, span=1):
    root = c.scenario_root(r9.VARIANT) / name
    sc = json.loads((root / "scenario.json").read_text())
    truth = json.loads((root / "truth.json").read_text())
    feds = json.loads((root / "feds.json").read_text())
    assert sc["format_version"] == 3 and feds["t0_utc"] == sc["t0_utc"], name
    h, w, cell = sc["grid"]["height"], sc["grid"]["width"], sc["grid"]["cell_size_m"]
    pack = np.array(truth["arrival_hours"]).reshape(h, w)
    fstep = np.array(feds["arrival_step"]).reshape(h, w)
    steps = sorted((s["hours"], s["index"]) for s in feds["steps"])
    hours = np.array([s[0] for s in steps])
    obs = truth["observed_at"]
    tot = {"p_as_truth": np.zeros(3), "f_as_truth": np.zeros(3)}       # truth cells, only-one cells, days
    f1 = np.zeros(4)                                                    # f near p, f, p near f, p
    used = 0
    r = TOL_M / cell
    yy, xx = np.ogrid[-int(r):int(r) + 1, -int(r):int(r) + 1]
    disk = yy * yy + xx * xx <= r * r
    for k in range(span, len(obs)):
        j, j0 = (int(np.argmin(np.abs(hours - t))) for t in (obs[k], obs[k - span]))
        if abs(hours[j] - obs[k]) > 3.0 or abs(hours[j0] - obs[k - span]) > 3.0:
            continue
        # each record's own growth between the two times
        p = (pack > obs[k - span]) & (pack <= obs[k])
        f = (fstep > steps[j0][1]) & (fstep <= steps[j][1])
        if p.sum() == 0 and f.sum() == 0:
            continue
        used += 1
        diff = (p ^ f).sum()
        tot["p_as_truth"] += [p.sum(), diff, 1]
        tot["f_as_truth"] += [f.sum(), diff, 1]
        near_p, near_f = ndimage.binary_dilation(p, disk), ndimage.binary_dilation(f, disk)
        f1 += [(f & near_p).sum(), f.sum(), (p & near_f).sum(), p.sum()]
    prec, rec = f1[0] / max(f1[1], 1), f1[2] / max(f1[3], 1)
    return {"days": used, "skill_feds_vs_pack": 1 - tot["p_as_truth"][1] / tot["p_as_truth"][0],
            "skill_pack_vs_feds": 1 - tot["f_as_truth"][1] / tot["f_as_truth"][0],
            "f1_tol": 2 * prec * rec / (prec + rec), "growth_ratio": tot["f_as_truth"][0] / tot["p_as_truth"][0]}


if __name__ == "__main__":
    for span in (1, 2, 3):
        print(f"\nGrowth over {span} observation{'s' if span > 1 else ''} (each record's own cells burned in the window)\n")
        print("| Fire | Windows | FEDS's growth scored against the pack's: Brier skill over \"no growth\" "
              "| The pack's scored against FEDS's | Tolerant F1 (375 m) between them | FEDS growth / pack growth |")
        print("|---|---|---|---|---|---|")
        for name in c.FIRES:
            v = fire(name, span)
            print(f"| {r9.name(name)} | {v['days']} | {v['skill_feds_vs_pack']:+.3f} | {v['skill_pack_vs_feds']:+.3f} "
                  f"| {v['f1_tol']:.3f} | {v['growth_ratio']:.2f} |")
