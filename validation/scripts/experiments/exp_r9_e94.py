#!/usr/bin/env python
"""E94 (Round 9, DS-048): the amount-weighted model on the pack, at 30 m.
TEST_PLAN v3.33.

On FEDS perimeters at 125 m the model's map adds about +0.005 to a
distance table whatever is done to its ensemble (E88, E90 to E93). On the
pack's 30 m masks it added +0.03 (E76), with the default filter, a map
that over-burnt 1.1 to 4.2 times, and Bear's unreliable tail. E92 found a
mode that forecasts the right amount on unseen fires (`SMC_WEIGHT=amount`,
the prior floor on p0 at 0.02, `SMC_BETA=3`). This runs that mode on the
pack: the grain the model was built for, an honest amount, judged first at
three observations ahead (TEST_PLAN v3.30).

30 runs: six fires x seeds 0-4, `prefire_lf2016` on the re-stamped pack
(Bear ending at 2 September), default forecast mode named, 32 members,
`SMC_LEAD=3`. Against E76's 30 runs (default filter), with E76's Bear
forecasts cut to the same 15 observations.

Scores per fire and lead: the Brier skill of the raw map over "no growth";
the gain of a table reading distance x the model's probability over
distance alone, tables counted on the other five fires of the same arm
(E76's second gate); the consensus mask's tolerant F1 and forecast growth
over observed.

Usage: python exp_r9_e94.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp94_pack_amount/ , exp94_pack_amount.json
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e90 as e90  # noqa: E402
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp94_pack_amount.json"
ENV = {**r5.REBUILT_ENV, "SMC_LEAD": "3", "SMC_WEIGHT": "amount", "SMC_PRIOR": str(e90.PRIOR), "SMC_BETA": "3"}
ARMS = {"default": c.EXP / "exp76_model_vs_table", "amount": c.EXP / "exp94_pack_amount"}
PRE = [f for f in c.FIRES if f not in r9.NOT_PREFIRE]


def jobs():
    return [(fire, f"lead3_seed{seed}", {**ENV, "SMC_SEED": str(seed)}, 32, "assim", r9.VARIANT)
            for fire in c.FIRES for seed in range(5)]


def last_hour(fire):
    return json.loads((c.scenario_root(r9.VARIANT) / fire / "truth.json").read_text())["observed_at"][-1]


def load(arm, fire, seed):
    """Per lead: (cells, burned) histograms, raw sse, burned, and the consensus mask's windows; forecasts read
    after the scenario's last kept observation are dropped (E76's Bear ran to the pack's last mask)."""
    rep = json.loads((ARMS[arm] / f"{fire}_lead3_seed{seed}.json").read_text())
    end = last_hour(fire) + 1e-6
    out = {}
    for lead in r9.LEADS:
        ps = [p for p in rep["lead"]["probability"] if p["lead"] == lead and p["hours"] <= end]
        ws = [w for a in rep["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == lead
              for w in a["windows"] if w["hours"] <= end]
        out[lead] = {"hist": (sum(np.array(p["hist_cells"], float) for p in ps),
                              sum(np.array(p["hist_burned"], float) for p in ps)),
                     "sse": sum(p["sse"] for p in ps), "burned": sum(p["burned"] for p in ps),
                     "expected": sum(p["expected"] for p in ps), "mask": r9.pool(ws)}
    return out


def summarise():
    res = {}
    for arm in ARMS:
        data = {f: [load(arm, f, s) for s in range(5)] for f in c.FIRES}
        hist = {f: {lead: [d[lead]["hist"] for d in data[f]] for lead in r9.LEADS} for f in c.FIRES}
        five = e76.five_fire_tables(hist)
        res[arm] = {}
        for f in c.FIRES:
            res[arm][f] = {}
            for lead in r9.LEADS:
                d = [x[lead] for x in data[f]]
                res[arm][f][str(lead)] = {
                    "raw": statistics.mean(1 - x["sse"] / x["burned"] for x in d),
                    "expected": statistics.mean(x["expected"] / x["burned"] for x in d),
                    "gain": five[f][lead]["five_both"] - five[f][lead]["five_distance"],
                    "both": five[f][lead]["five_both"], "distance": five[f][lead]["five_distance"],
                    "f1": statistics.mean(x["mask"]["f1"] for x in d),
                    "growth_ratio": statistics.mean(x["mask"]["growth_ratio"] for x in d)}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    for key, title, fmt in (("raw", "Brier skill of the raw map over \"no growth\"", "{:+.3f}"),
                            ("gain", "Gain of distance x the model's probability over distance (five-fire tables)",
                             "{:+.3f}"),
                            ("both", "Brier skill of the table reading distance x the model's probability", "{:+.3f}"),
                            ("f1", "Tolerant F1 (375 m) of the consensus mask", "{:.3f}"),
                            ("growth_ratio", "Forecast growth of the consensus mask / observed", "{:.2f}")):
        print(f"\n{title}: default filter (E76) / amount weights\n")
        print("| Lead | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
        print("|---|" + "---|" * len(c.FIRES))
        for lead in r9.LEADS:
            print(f"| {lead} | " + " | ".join(
                fmt.format(res["default"][f][str(lead)][key]) + " / " + fmt.format(res["amount"][f][str(lead)][key])
                for f in c.FIRES) + " |")
    lead = "3"
    up = [f for f in PRE if res["amount"][f][lead]["raw"] > res["default"][f][lead]["raw"]]
    keep = [f for f in PRE if res["amount"][f][lead]["gain"] >= res["default"][f][lead]["gain"] - 0.005]
    print(f"\nThe gate, three observations ahead, pre-fire fires: the raw map's skill above the default's on at least "
          f"four of five ({len(up)}); the gain over distance not more than 0.005 below the default's on at least "
          f"four of five ({len(keep)}) -> {'passes' if len(up) >= 4 and len(keep) >= 4 else 'fails'}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            c.run_all(jobs(), OUT, workers=args.workers)
        tables(summarise())
