#!/usr/bin/env python
"""E69 (Round 9, DS-035): the model with its wind on the right day.
TEST_PLAN v3.7.

Every model run so far read the scenario's daily wind about a day and a
half early (E67). Here the default forecast mode runs again with each
daily wind entry taking the next day's speed and direction
(`SMC_WIND_SHIFT_DAYS=1`), and nothing else changed.

One batch, 30 runs at 2 workers: six fires x seeds 0-4, the default
forecast mode named explicitly, `prefire_lf2016`, `SMC_LEAD=3`. Compared,
seed for seed, with E66's 30 runs (the same configuration on the old
clock), at one, two and three observations ahead: the model's own
forecast, its probability map cut at yesterday's growth, and the rim ring
on yesterday's growth (which no wind enters).

Before any table is printed the runner checks that every forecaster no
wind enters (the rings, "no growth") equals E66's.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the reports on disk.

Usage: python exp_r9_e69.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp69_model_wind_realigned.json (+ _summary.json)
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp69_model_wind_realigned.json"
DIR = c.EXP / OUT.replace(".json", "")
OLD = c.EXP / "exp66_model_on_ring_area"
MODEL, CUT, RING = "consensus", "consensus_area_yesterday", "rim_yesterday"
NO_WIND = ("ring", "rim", "persistence", "rim_yesterday")
SCORES = (("f1", "Tolerant F1 (375 m)"), ("iou", "Strict IoU"), ("cum_iou", "Cumulative IoU"))


def jobs():
    env = {**r5.REBUILT_ENV, "SMC_LEAD": "3", "SMC_WIND_SHIFT_DAYS": "1"}
    return [(fire, f"lead3_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", r9.VARIANT)
            for fire in c.FIRES for seed in range(5)]


def read(path, shift):
    rep = json.loads(path.read_text())
    assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent", path
    assert rep.get("wind_shift_days", 0) == shift, path
    wind = statistics.mean(s["wind_scale_mean"] for s in rep["scores"])
    return {(a["arm"], a["lead"]): a["windows"] for a in rep["lead"]["arms"]}, wind


def summarise():
    out = {}
    for fire in c.FIRES:
        new = [read(DIR / f"{fire}_lead3_seed{seed}.json", 1) for seed in range(5)]
        old = [read(OLD / f"{fire}_lead3_seed{seed}.json", 0) for seed in range(5)]
        block = {"wind_scale": {"old": statistics.mean(w for _, w in old), "new": statistics.mean(w for _, w in new)}}
        for lead in r9.LEADS:
            for arm in NO_WIND:
                assert all(n[(arm, lead)] == old[0][0][(arm, lead)] for n, _ in new), f"{fire} {arm}@{lead} moved"
            cell = {}
            for arm in (MODEL, CUT):
                cell[arm] = {"old": r9.over_seeds([o[(arm, lead)] for o, _ in old]),
                             "new": r9.over_seeds([n[(arm, lead)] for n, _ in new])}
            cell[RING] = r9.pool(old[0][0][(RING, lead)])
            block[str(lead)] = cell
        out[fire] = block
    print("Every forecaster no wind enters (the rings, \"no growth\") equals E66's on all 30 runs")
    return out


def tables(s):
    for arm, what in ((MODEL, "the model's own forecast"), (CUT, "the model's map cut at yesterday's growth")):
        for key, title in SCORES:
            print(f"\n{title}, {what}: on the old clock (E66) and with the wind one day later; mean ± sd over five "
                  "seeds, pooled over every forecast\n")
            print("| Fire | Lead | Old clock | Wind one day later | Change | Rim ring on yesterday's growth |")
            print("|---|---|---|---|---|---|")
            for fire in c.FIRES:
                for lead in r9.LEADS:
                    x = s[fire][str(lead)]
                    o, n = x[arm]["old"][key], x[arm]["new"][key]
                    print(f"| {r9.name(fire)} | {lead} | {r9.pm(o)} | {r9.pm(n)} | {r9.num(n[0] - o[0], True)} "
                          f"| {r9.num(x[RING][key])} |")
    print(f"\nThe gate, tolerant F1 of the model's own forecast, pre-fire fires (Chimney not counted): with the wind "
          f"one day later more than {r9.GATE} above the old clock on at least three of five, below by {r9.GATE} on "
          "none; and against the rim ring\n")
    print("| Lead | Above the old clock by more than 0.05 | Below by more than 0.05 | Passes | Mean change, six fires "
          "| Above the rim ring by more than 0.05 | Below it by more than 0.05 |")
    print("|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        cell = lambda f: s[f][str(lead)]  # noqa: E731
        diffs = {f: cell(f)[MODEL]["new"]["f1"][0] - cell(f)[MODEL]["old"]["f1"][0] for f in c.FIRES}
        pre = {f: d for f, d in diffs.items() if f not in r9.NOT_PREFIRE}
        above, below, ok = r9.gate_row(pre)
        ring = {f: cell(f)[MODEL]["new"]["f1"][0] - cell(f)[RING]["f1"] for f in pre}
        r_above, r_below, _ = r9.gate_row(ring)
        print(f"| {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} | {'yes' if ok else 'no'} "
              f"| {statistics.mean(diffs.values()):+.3f} | {', '.join(r_above) or 'none'} "
              f"| {', '.join(r_below) or 'none'} |")
    print("\nThe wind-strength gene the filter learns (mean over days and seeds of the members' mean)\n")
    print("| Fire | Old clock | Wind one day later |")
    print("|---|---|---|")
    for fire in c.FIRES:
        w = s[fire]["wind_scale"]
        print(f"| {r9.name(fire)} | {w['old']:.3f} | {w['new']:.3f} |")
    cum = lambda arm, which, lead: {f: s[f][str(lead)][arm][which]["cum_iou"][0] for f in c.FIRES}  # noqa: E731
    print("\n" + c.published_block([
        ("Ours, old clock, one day ahead (E66)", cum(MODEL, "old", 1)),
        ("Ours, wind one day later, one day ahead", cum(MODEL, "new", 1)),
        ("Rim ring on yesterday's growth, one day ahead (no model)",
         {f: s[f]["1"][RING]["cum_iou"] for f in c.FIRES}),
        ("Ours, wind one day later, three days ahead", cum(MODEL, "new", 3)),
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
        tables(summary)
