#!/usr/bin/env python
"""E66 (Round 9, DS-033): the model's shape on the ring's amount.
TEST_PLAN v3.3.

The rebuilt model burns 1.1-3.9 times the real growth (E61, E63), and its
amount follows how much rim was lit, not the day. Here the amount is
taken from "the same growth as yesterday" (E63's area forecast) and only
the model's *shape* is kept: its burn-probability map is cut at that
area (the most probable cells first).

One batch, 30 runs at 2 workers: E61's runs again (six fires x seeds
0-4, the default forecast mode named explicitly, `prefire_lf2016`,
`SMC_LEAD=3`) on a binary whose lead block records two more forecasters:

- `consensus_area_yesterday`: the probability map cut at the area forecast;
- `rim_yesterday`: the rim ring grown to the same area (E63's primary).

Before any table is printed the runner checks that every forecaster E61
recorded is unchanged, seed for seed and window for window, and that
`rim_yesterday` equals E63's.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the reports on disk.

Usage: python exp_r9_e66.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp66_model_on_ring_area.json (+ _summary.json)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp66_model_on_ring_area.json"
DIR = c.EXP / OUT.replace(".json", "")
MODEL, CUT, RING = "consensus", "consensus_area_yesterday", "rim_yesterday"
E61_ARMS = ("consensus", "consensus_area_matched", "ring", "rim", "persistence")
SCORES = (("f1", "Tolerant F1 (375 m)"), ("iou", "Strict IoU"))


def jobs():
    env = {**r5.REBUILT_ENV, "SMC_LEAD": "3"}
    return [(fire, f"lead3_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", r9.VARIANT)
            for fire in c.FIRES for seed in range(5)]


def lead_windows(path):
    rep = json.loads(path.read_text())
    assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent", path
    return {(a["arm"], a["lead"]): a["windows"] for a in rep["lead"]["arms"]}


def summarise():
    out = {}
    e63 = c.EXP / "exp63_ring_forecaster"
    for fire in c.FIRES:
        seeds = [lead_windows(DIR / f"{fire}_lead3_seed{seed}.json") for seed in range(5)]
        for seed, mine in enumerate(seeds):
            before = lead_windows(r9.E61_DIR / f"{fire}_lead3_seed{seed}.json")
            for arm in E61_ARMS:
                for lead in r9.LEADS:
                    assert mine[(arm, lead)] == before[(arm, lead)], f"{fire} seed {seed} {arm}@{lead} is not E61's"
        rings = r9.ring_windows(json.loads((e63 / f"{fire}_nulls.json").read_text()))
        block = {}
        for lead in r9.LEADS:
            assert all(s[(RING, lead)] == rings[(RING, lead)] for s in seeds), f"{fire} {RING}@{lead} is not E63's"
            cell = {arm: r9.over_seeds([s[(arm, lead)] for s in seeds])
                    for arm in (MODEL, CUT, "consensus_area_matched")}
            cell[RING], cell["rim"] = r9.pool(rings[(RING, lead)]), r9.pool(rings[("rim", lead)])
            cell["persistence"] = r9.pool(rings[("persistence", lead)])
            block[str(lead)] = cell
        out[fire] = block
    print("Every forecaster E61 recorded is unchanged (30 runs, seed for seed, window for window); "
          "the rim ring on yesterday's growth equals E63's")
    return out


def tables(s):
    for key, title in SCORES:
        print(f"\n{title} on fire since the forecast was issued, pooled over every forecast; model rows mean ± sd "
              "over five seeds\n")
        print("| Fire | Lead | Model, its own amount | Model's map cut at yesterday's growth "
              "| Rim ring on yesterday's growth | Cut − model | Cut − rim ring |")
        print("|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            for lead in r9.LEADS:
                x = s[fire][str(lead)]
                m, cut, ring = x[MODEL][key], x[CUT][key], x[RING][key]
                print(f"| {r9.name(fire)} | {lead} | {r9.pm(m)} | {r9.pm(cut)} | {r9.num(ring)} "
                      f"| {r9.num(cut[0] - m[0], True)} | {r9.num(cut[0] - ring, True)} |")
    print(f"\nThe gates, tolerant F1, pre-fire fires (Chimney not counted): above by more than {r9.GATE} on at least "
          f"three of five, below by {r9.GATE} on none\n")
    print("| Gate | Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |")
    print("|---|---|---|---|---|")
    for label, ref in (("A: the cut map against the model's own amount", MODEL),
                       ("B: the cut map against the rim ring on the same area", RING)):
        for lead in r9.LEADS:
            diffs = {}
            for f in c.FIRES:
                if f not in r9.NOT_PREFIRE:
                    x = s[f][str(lead)]
                    diffs[f] = x[CUT]["f1"][0] - (x[ref]["f1"][0] if ref == MODEL else x[ref]["f1"])
            above, below, ok = r9.gate_row(diffs)
            print(f"| {label} | {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} "
                  f"| {'yes' if ok else 'no'} |")
    print("\nCumulative IoU (whole burned mask; mean over every forecast)\n")
    print("| Fire | Lead | No growth since the forecast | Model, its own amount | Model's map cut at yesterday's growth "
          "| Rim ring on yesterday's growth |")
    print("|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][str(lead)]
            print(f"| {r9.name(fire)} | {lead} | {r9.num(x['persistence']['cum_iou'])} | {r9.pm(x[MODEL]['cum_iou'])} "
                  f"| {r9.pm(x[CUT]['cum_iou'])} | {r9.num(x[RING]['cum_iou'])} |")
    print("\nPrecision and recall within 375 m, every forecast\n")
    print("| Fire | Lead | Model precision | recall | Cut map precision | recall | Rim ring precision | recall |")
    print("|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][str(lead)]
            print(f"| {r9.name(fire)} | {lead} | {r9.num(x[MODEL]['precision'][0])} | {r9.num(x[MODEL]['recall'][0])} "
                  f"| {r9.num(x[CUT]['precision'][0])} | {r9.num(x[CUT]['recall'][0])} "
                  f"| {r9.num(x[RING]['precision'])} | {r9.num(x[RING]['recall'])} |")
    cum = lambda arm, lead: {f: (s[f][str(lead)][arm]["cum_iou"][0] if arm != RING  # noqa: E731
                                 else s[f][str(lead)][arm]["cum_iou"]) for f in c.FIRES}
    print("\n" + c.published_block([
        ("Ours, its own amount, one day ahead", cum(MODEL, 1)),
        ("Ours, map cut at yesterday's growth, one day ahead", cum(CUT, 1)),
        ("Rim ring on yesterday's growth, one day ahead (no model)", cum(RING, 1)),
        ("Ours, map cut at yesterday's growth, three days ahead", cum(CUT, 3)),
        ("Rim ring on yesterday's growth, three days ahead (no model)", cum(RING, 3)),
    ]))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            _, batch = c.run_all(jobs(), OUT, workers=args.workers)
        summary = summarise()
        if not args.table:
            batch["lead"] = summary
            (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(batch, indent=1))
        print_tables = tables
        print_tables(summary)
