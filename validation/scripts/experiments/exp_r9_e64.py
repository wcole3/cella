#!/usr/bin/env python
"""E64 (Round 9): how far does each part of the rim run? TEST_PLAN v3.1.

E63's rim ring moves every lit cell the same distance, and handed the
exact area it still misses 0.13-0.33 of a perfect tolerant F1. Two
shapes that use only what the fire did before the forecast:

- `rim_speed` / `rim_speed_half`: each cell of the live rim spreads at
  its own speed, how far it ran in the window before the forecast (its
  distance from the fire as it stood before that window), to the power
  1 or 0.5. Fire carries the speed of the rim cell it came from.
- `rim2`: the live rim is the edge that burned in the last two windows,
  not one.

Each on two areas: the observed area (what the shape is worth with the
amount known) and yesterday's growth (a forecast). Compared with the
even rim ring on the same area. Deterministic, `nulls` mode with
`SMC_LEAD=3`, six fires, `prefire_lf2016`.

Before any table is printed the runner checks that every E63 forecaster
is unchanged, window for window.

`--table` rebuilds the tables from the reports on disk.

Usage: python exp_r9_e64.py [--dry-run] [--table]
Writes: results/experiments/exp64_rim_shapes.json (raw reports under exp64_rim_shapes/)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp64_rim_shapes.json"
ENV = {"SMC_LEAD": "3", "SMC_AREA_DAMPING": "0.85", "RAYON_NUM_THREADS": "2"}
SHAPES = (("rim2", "Rim of two windows"), ("rim_speed_half", "Rim, speed to the power 0.5"),
          ("rim_speed", "Rim, yesterday's speed"))
AREAS = (("", "handed the observed area"), ("_yesterday", "on yesterday's growth (the gate)"))
E63_DIR = c.EXP / "exp63_ring_forecaster"
PUBLISHED = (("Even rim ring on yesterday's growth, one day ahead (no model)", "rim_yesterday"),
             ("Rim, yesterday's speed, same area, one day ahead (no model)", "rim_speed_yesterday"),
             ("Rim of two windows, same area, one day ahead (no model)", "rim2_yesterday"))


def run():
    r7.check_binary_git()
    for fire in c.FIRES:
        r9.run_rings(c.EXP / OUT.replace(".json", ""), fire, ENV)
    return summarise()


def summarise():
    out = {}
    for fire in c.FIRES:
        rep = json.loads((c.EXP / OUT.replace(".json", "") / f"{fire}_nulls.json").read_text())
        rings = r9.ring_windows(rep)
        before = r9.ring_windows(json.loads((E63_DIR / f"{fire}_nulls.json").read_text()))
        assert all(rings[k] == ws for k, ws in before.items()), f"{fire}: an E63 forecaster changed"
        block = {"binary_git": rep["binary_git"]}
        for lead in r9.LEADS:
            block[str(lead)] = {arm: r9.pool(ws) for (arm, ld), ws in rings.items() if ld == lead}
            block[str(lead)]["share_obs_from_live"] = \
                sum(w["obs_from_live"] for w in rings[("rim", lead)]) / sum(w["obs_growth"] for w in rings[("rim", lead)])
            for arm in ("rim", *(s for s, _ in SHAPES)):
                ws = rings[(arm, lead)]
                block[str(lead)][arm]["share_from_live"] = sum(w["fc_from_live"] for w in ws) / sum(w["fc_growth"] for w in ws)
        out[fire] = block
    (c.EXP / OUT).write_text(json.dumps(out, indent=1))
    print(f"Every forecaster in {E63_DIR.name} is unchanged, window for window (six fires, three leads)")
    return out


def tables(s):
    for key, label in (("f1", "Tolerant F1"), ("iou", "Strict IoU")):
        for suffix, area in AREAS:
            print(f"\n{label} on fire since the forecast was issued, {area}: pooled over every forecast; each shape "
                  "minus the even rim ring on the same area\n")
            print("| Fire | Lead | Even rim ring | " + " | ".join(t for _, t in SHAPES) + " |")
            print("|---|---|---|" + "---|" * len(SHAPES))
            for fire in c.FIRES:
                for lead in r9.LEADS:
                    x = s[fire][str(lead)]
                    base = x["rim" + suffix][key]
                    cells = [f"{x[shape + suffix][key]:.3f} ({x[shape + suffix][key] - base:+.3f})" for shape, _ in SHAPES]
                    print(f"| {r9.name(fire)} | {lead} | {base:.3f} | " + " | ".join(cells) + " |")
    print(f"\nThe gate, tolerant F1 on yesterday's growth, pre-fire fires (Chimney not counted): a shape above the "
          f"even rim ring by more than {r9.GATE} on at least three of five, below by {r9.GATE} on none\n")
    print("| Shape | Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |")
    print("|---|---|---|---|---|")
    for shape, title in SHAPES:
        for lead in r9.LEADS:
            diffs = {f: s[f][str(lead)][shape + "_yesterday"]["f1"] - s[f][str(lead)]["rim_yesterday"]["f1"]
                     for f in c.FIRES if f not in r9.NOT_PREFIRE}
            above, below, ok = r9.gate_row(diffs)
            print(f"| {title} | {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} "
                  f"| {'yes' if ok else 'no'} |")
    print("\nShare of the growth nearer the rim that moved than the rest of the issuing edge, handed the observed "
          "area\n")
    print("| Fire | Lead | Observed fire | Even rim ring | " + " | ".join(t for _, t in SHAPES) + " |")
    print("|---|---|---|---|" + "---|" * len(SHAPES))
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][str(lead)]
            print(f"| {r9.name(fire)} | {lead} | {x['share_obs_from_live']:.3f} | {x['rim']['share_from_live']:.3f} | "
                  + " | ".join(f"{x[shape]['share_from_live']:.3f}" for shape, _ in SHAPES) + " |")
    cum = lambda arm, lead: {f: s[f][str(lead)][arm]["cum_iou"] for f in c.FIRES}  # noqa: E731
    print("\n" + c.published_block([(title, cum(arm, 1)) for title, arm in PUBLISHED]))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        print(f"[dry-run] nulls mode with {ENV} on {len(c.FIRES)} fires, variant {r9.VARIANT}")
    else:
        tables(summarise() if args.table else run())
