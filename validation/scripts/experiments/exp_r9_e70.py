#!/usr/bin/env python
"""E70 (Round 9, DS-011): does the satellite's active fire say which edge
runs? TEST_PLAN v3.6.

The even rim ring starts fire from the edge that burned in the last
window. The FEDS product (`feds.json`) records, at every satellite pass,
where active fire was detected. Shapes that use it, each grown evenly
from the chosen edge:

- `rim_hot`: the whole edge within 750 m of a new fire pixel in the
  passes of the last 24 h before the issuing mask's real time;
- `rim_hot_last`: the same, the last pass only;
- `rim_hotline`: the whole edge within 750 m of FEDS's active fire line,
  last 24 h;
- `rim_live_hot`, `rim_live_hot_last`: the rim that moved, kept only
  where it is within 750 m of a new fire pixel (last 24 h / last pass):
  the moving rim pruned to the part still hot.

A shape with no hot edge at an issue falls back to the rim that moved.
The issuing mask's real time is its label plus 34 h (E67). Each shape on
the observed area and on yesterday's growth, against the even rim ring
on the same area. Deterministic, `nulls` mode, `SMC_LEAD=3`, six fires.

The tables are E64's (`exp_r9_e64.py`), with these shapes.

Usage: python exp_r9_e70.py [--dry-run] [--table]
Writes: results/experiments/exp70_hot_rim.json (raw reports under exp70_hot_rim/)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e64 as e64  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

e64.OUT = "exp70_hot_rim.json"
e64.ENV = {"SMC_LEAD": "3", "SMC_AREA_DAMPING": "0.85", "RAYON_NUM_THREADS": "2",
           "SMC_TRUTH_LAG_H": "34", "SMC_HOT_REACH_M": "750"}
e64.SHAPES = (("rim_hot", "Edge near new fire pixels, last 24 h"), ("rim_hot_last", "Edge near new fire pixels, last pass"),
              ("rim_hotline", "Edge near the active fire line, last 24 h"),
              ("rim_live_hot", "Moving rim still hot, last 24 h"), ("rim_live_hot_last", "Moving rim still hot, last pass"))
# The earlier forecasters must be unchanged: compare with E64's reports, which hold E63's too.
e64.E63_DIR = c.EXP / "exp64_rim_shapes"
e64.PUBLISHED = (("Even rim ring on yesterday's growth, one day ahead (no model)", "rim_yesterday"),
                 ("Moving rim still hot at the last pass, same area, one day ahead (no model)",
                  "rim_live_hot_last_yesterday"),
                 ("Edge near new fire pixels, same area, one day ahead (no model)", "rim_hot_yesterday"))

if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        print(f"[dry-run] nulls mode with {e64.ENV} on {len(c.FIRES)} fires, variant {r9.VARIANT}")
    else:
        e64.tables(e64.summarise() if args.table else e64.run())
