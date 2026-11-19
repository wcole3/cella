#!/usr/bin/env python
"""Does the lit rim go out, or does the fire out-run it? (Round 9; a count
from the truth masks, no forecaster, not a gated experiment.)

Per fire, over every window in which the fire grew: of the cells on the
edge that burned in the window before (the lit rim), how many have new
fire within 375 m the next day; the same for the rest of the edge; and
of the next day's growth, how much lies within 375 m of the lit rim, and
how much within 375 m of the rest of the edge only. Barriers are ignored
(an edge cell is one with an unburned neighbour).

Usage: python diag_r9_rim_survival.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

REACH_CELLS = 12.5   # 375 m


def count(fire):
    root = c.scenario_root(r9.VARIANT) / fire
    truth = json.loads((root / "truth.json").read_text())
    grid = json.loads((root / "scenario.json").read_text())["grid"]
    arrival = np.array(truth["arrival_hours"]).reshape(grid["height"], grid["width"])
    masks = [(arrival >= 0) & (arrival <= h) for h in truth["observed_at"]]
    eight = np.ones((3, 3), bool)
    lit_alive = lit = rest_alive = rest = growth = near_lit = near_rest_only = windows = 0
    recent = masks[0]
    for k in range(len(masks) - 1):
        base = masks[k]
        if k > 0 and (base & ~masks[k - 1]).any():
            recent = base & ~masks[k - 1]
        target = masks[k + 1] & ~base
        if not target.any():
            continue
        windows += 1
        edge = base & ndi.binary_dilation(~base, eight)
        lit_rim, rest_edge = edge & recent, edge & ~recent
        near_target = ndi.distance_transform_edt(~target) <= REACH_CELLS
        lit_alive, lit = lit_alive + (lit_rim & near_target).sum(), lit + lit_rim.sum()
        rest_alive, rest = rest_alive + (rest_edge & near_target).sum(), rest + rest_edge.sum()
        by_lit = ndi.distance_transform_edt(~lit_rim) <= REACH_CELLS if lit_rim.any() else np.zeros_like(base)
        by_rest = ndi.distance_transform_edt(~rest_edge) <= REACH_CELLS if rest_edge.any() else np.zeros_like(base)
        growth += target.sum()
        near_lit += (target & by_lit).sum()
        near_rest_only += (target & by_rest & ~by_lit).sum()
    return {"windows": windows, "lit_alive": lit_alive / lit, "rest_alive": rest_alive / max(rest, 1),
            "lit_share_of_edge": lit / (lit + rest), "growth_near_lit": near_lit / growth,
            "growth_near_rest_only": near_rest_only / growth,
            "growth_beyond_reach": 1 - (near_lit + near_rest_only) / growth}


if __name__ == "__main__":
    print("| Fire | Windows with growth | Lit rim with new fire within 375 m next day | Rest of the edge, the same "
          "| Lit rim as a share of the edge | Next day's growth within 375 m of the lit rim "
          "| within 375 m of the rest of the edge only | further than 375 m from any edge |")
    print("|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        x = count(fire)
        print(f"| {r9.name(fire)} | {x['windows']} | {x['lit_alive']:.0%} | {x['rest_alive']:.0%} "
              f"| {x['lit_share_of_edge']:.0%} | {x['growth_near_lit']:.0%} | {x['growth_near_rest_only']:.0%} "
              f"| {x['growth_beyond_reach']:.0%} |")
