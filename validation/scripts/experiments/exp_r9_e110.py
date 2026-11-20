#!/usr/bin/env python
"""E110: E108 and E109 again on the test-year fires, against infrared flights alone (TEST_PLAN v3.50, DS-060)

The FEDS fires of 2020-2021 with a matched incident in the published set of infrared-flight perimeters
(`build_feds_fires_flights.py`). Nothing is chosen here: FEDS is read at the night step of the same night, and the
band is 2 cells, as E108 and E109 left them. All fires are reported together.

Usage:
    validation/.venv/bin/python validation/scripts/experiments/exp_r9_e110.py
"""
import json

import numpy as np

import exp_r9_e108 as e108
import exp_r9_e109 as e109

e108.SOURCE = "perimeters_flights"
OUT = e108.OUT.with_name("exp110_flights.json")
BAND = 2


def main():
    fires = e108.usable()
    print(f"{len(fires)} fires of 2020-2021 with infrared flights\n")
    print("Median within-fire rank correlation of night-to-night growth, by the FEDS step read (fires with a value):")
    by_reading = {}
    for rd in e108.READINGS:
        p = e108.pooled([e108.measures(f, rd) for f in fires])
        by_reading[rd] = p
        print(f"  {rd:<14} {p['rho'][1]:+.3f} ({p['fires_rho']})")
    table = {f["key"]: e109.overlaps(f) for f in fires}
    keys = [k for k, t in table.items() if t]
    med = lambda k: float(np.median([table[x][k] for x in keys]))  # noqa: E731
    print(f"\nMedian overlap on growing nights ({len(keys)} fires), FEDS shifted (no band) and shrunk (no shift):")
    for j in e109.SHIFTS:
        print(f"  shift {j:+d}   {med((j, 0)):.3f}")
    for r in e109.SHRINKS:
        print(f"  shrink {r}   {med((0, r)):.3f}")
    d = [table[k][0, BAND] - table[k][0, 0] for k in keys]
    print(f"  band of {BAND} above FEDS as it is on {sum(x > 0 for x in d)} of {len(d)} fires, "
          f"median {np.median(d):+.3f}")
    out = {"fires": [f["key"] for f in fires], "by_reading": by_reading,
           "overlap": {k: ({f"{j},{r}": v for (j, r), v in t.items()} if t else None) for k, t in table.items()}}
    rows = {}
    for name, r in (("as it is", 0), ("shrunk", BAND)):
        rows[name] = [dict(e108.measures(e109.shrunk(f, r) if r else f, e108.EXPECTED), key=f["key"]) for f in fires]
        p = out[name] = e108.pooled(rows[name])
        print(f"\nFEDS {name}: {p['fires']} fires, {p['pairs']} consecutive-night pairs")
        print(f"  filed/FEDS area {p['ratio'][1]:.2f} ({p['ratio'][0]:.2f} to {p['ratio'][2]:.2f}); final overlap "
              f"{p['iou'][1]:.2f} ({p['iou'][0]:.2f} to {p['iou'][2]:.2f})")
        print(f"  growth rank correlation {p['rho'][1]:+.2f} ({p['rho'][0]:+.2f} to {p['rho'][2]:+.2f}), "
              f"{p['fires_rho']} fires; grew-or-not {p['grew_agree']:.0%}, kappa {p['kappa']:.2f}; big nights "
              f"{p['big'][0]} of {p['big'][1]} ({p['big'][2]:.0%})")
        print(f"  cells ({p['cells']}): same night {p['cells_same']:.0%}, within one {p['cells_within1']:.0%}, FEDS "
              f"earlier by 2+ {p['cells_feds_earlier']:.0%}, later by 2+ {p['cells_feds_later']:.0%}")
    out["scores"] = rows
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print("\nPer fire, FEDS as it is: key, pairs, growth correlation, grew-or-not, same night, FEDS earlier by 2+, "
          "overlap on growing nights (as it is, band)")
    for r in rows["as it is"]:
        g, c, t = r["grew"], r["cells"], table[r["key"]]
        print(f"  {r['key']}  {r['pairs']:>3}  " + (f"{r['rho']:+.2f}" if r["rho"] is not None else "  -  ")
              + f"  {(g[0] + g[3]) / max(sum(g), 1):.0%}  {c[1] / max(c[0], 1):.0%}  {c[3] / max(c[0], 1):.0%}  "
              + (f"{t[0, 0]:.2f} {t[0, BAND]:.2f}" if t else "-"))


if __name__ == "__main__":
    main()
