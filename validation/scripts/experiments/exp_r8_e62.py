#!/usr/bin/env python
"""E62 (Round 8, DS-021): our model under two published protocols.
TEST_PLAN v2.14.

One batch, 140 runs at 2 workers, on the committed scenarios (the same
LANDFIRE 2022 layers both papers' inputs come from) and on the
`prefire_lf2016` variant.

Neural-CA protocol (Zhenirovskyy et al. 2026): learn from the first ten
daily perimeters, then forecast days 11-20 with nothing more seen; the
score is the mean cumulative IoU over all 20 days. Six fires x seeds 0-4
x two arms, `SMC_ASSIM_UNTIL=10 SMC_MAX_DAYS=20`:

- `nca_none`: parameters learned, state never corrected
  (`SMC_STATE_CORRECTION=none`), which is what the paper's model does;
- `nca_rebuilt`: the default forecast mode, so through day 10 each day
  starts from the last observed perimeter.

PyTorchFire protocol (Xia and Cheng 2025): parameters fitted to the same
daily masks the run is scored on, free-running from ignition, one score
per run that is the mean IoU over the days. `evolve` mode with
`SMC_FIT_DAYS = SMC_MAX_DAYS`: Bear 9 days (2020-08-20 to 08-28), Pier 19
days (2017-08-30 to 09-17), seeds 0-4.

No-model rows beside them: the Circle handed each day's observed area,
and the last perimeter the forecaster was allowed to see (yesterday's on
days 1-10, day 10's after that).

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the reports on disk.

Usage: python exp_r8_e62.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp62_published_protocols.json (+ _summary.json)
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp62_published_protocols.json"
VARIANTS = (("committed", None), ("prefire", "prefire_lf2016"))
FIT_UNTIL, HORIZON = 10, 20
NCA_ARMS = (("nca_none", r5.LEGACY_ENV), ("nca_rebuilt", r5.REBUILT_ENV))
PTF_DAYS = {"Bear_2020": 9, "Pier_2017": 19}
NOT_PREFIRE = {"Chimney_2016"}
NCA_ID, PTF_ID = "zhenirovskyy2026-event-mean", "pytorchfire2025-calibrated"


def jobs():
    out = []
    for tag, variant in VARIANTS:
        out += [(fire, f"{arm}_{tag}_seed{seed}",
                 {**env, "SMC_ASSIM_UNTIL": str(FIT_UNTIL), "SMC_MAX_DAYS": str(HORIZON), "SMC_SEED": str(seed)},
                 32, "assim", variant)
                for fire in c.FIRES for arm, env in NCA_ARMS for seed in range(5)]
        out += [(fire, f"ptf_{tag}_seed{seed}",
                 {**r5.LEGACY_ENV, "SMC_FIT_DAYS": str(days), "SMC_MAX_DAYS": str(days), "SMC_SEED": str(seed)},
                 32, "evolve", variant)
                for fire, days in PTF_DAYS.items() for seed in range(5)]
    return out


def name(fire, tag="committed"):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + \
        (" (not pre-fire)" if tag == "prefire" and fire in NOT_PREFIRE else "")


def stats(vals):
    return statistics.mean(vals), (statistics.stdev(vals) if len(vals) > 1 else 0.0)


def report(fire, label):
    return json.loads((c.EXP / OUT.replace(".json", "") / f"{fire}_{label}.json").read_text())


def last_seen(fire, variant, days):
    """IoU of the last perimeter the forecaster was allowed to see against
    each scored day: yesterday's through day FIT_UNTIL, day FIT_UNTIL's
    after. Day 1's "yesterday" is the ignition."""
    truth = json.loads((c.scenario_root(variant) / fire / "truth.json").read_text())
    arrival, at = np.array(truth["arrival_hours"]), truth["observed_at"]

    def mask(k):
        return (arrival >= 0) & (arrival <= at[k])

    out = []
    for day in range(1, days + 1):
        seen, now = mask(min(day - 1, FIT_UNTIL)), mask(day)
        out.append(float((seen & now).sum() / (seen | now).sum()))
    return out


def mean(vals, lo, hi):
    """Mean over days lo..hi (1-based, inclusive), or None if there are none."""
    part = vals[lo - 1:hi]
    return statistics.mean(part) if part else None


SPANS = (("all", 1, HORIZON), ("fitted", 1, FIT_UNTIL), ("forecast", FIT_UNTIL + 1, HORIZON),
         ("first72h", FIT_UNTIL + 1, FIT_UNTIL + 3))


def summarise():
    out = {"nca": {}, "ptf": {}}
    for tag, variant in VARIANTS:
        for fire in c.FIRES:
            block = {}
            for arm, env in NCA_ARMS:
                reps = [report(fire, f"{arm}_{tag}_seed{seed}") for seed in range(5)]
                assert all(r["state_correction"] == env["SMC_STATE_CORRECTION"] for r in reps), (fire, arm)
                series = [[s["consensus_iou"] for s in r["scores"]] for r in reps]
                days = len(series[0])
                block[arm] = {span: list(stats([mean(s, lo, hi) for s in series]))
                              if mean(series[0], lo, hi) is not None else [None, None] for span, lo, hi in SPANS}
                circle = [s["radial_iou"] for s in reps[0]["scores"]]
                block["days"] = days
                block["circle"] = {span: mean(circle, lo, hi) for span, lo, hi in SPANS}
            seen = last_seen(fire, variant, block["days"])
            block["last_seen"] = {span: mean(seen, lo, hi) for span, lo, hi in SPANS}
            out["nca"][f"{fire}@{tag}"] = block
        for fire, days in PTF_DAYS.items():
            reps = [report(fire, f"ptf_{tag}_seed{seed}") for seed in range(5)]
            assert all(len(r["scores"]) == days and r["fit"]["fit_days"] == days for r in reps), fire
            out["ptf"][f"{fire}@{tag}"] = {
                "days": days,
                "consensus": list(stats([r["mean_consensus_iou"] for r in reps])),
                "member": list(stats([r["mean_member_iou"] for r in reps])),
                "fit": list(stats([r["fit"]["best_fit_iou"] for r in reps])),
                "best_seed_consensus": max(r["mean_consensus_iou"] for r in reps),
                "circle": reps[0]["mean_radial_iou"],
            }
    return out


def fmt(pair):
    return "n/a" if pair[0] is None else f"{pair[0]:.3f} ± {pair[1]:.3f}"


def num(v):
    return "n/a" if v is None else f"{v:.3f}"


def print_tables(summary):
    rows = {r["id"]: r for r in json.loads((c.VAL / "external_benchmarks.json").read_text())["rows"]}
    nca, ptf = rows[NCA_ID]["values"], rows[PTF_ID]["values"]
    seventy_two = rows["zhenirovskyy2026-72h"]["values"]
    titles = {"committed": "the committed layers (LANDFIRE 2022, mapped after the fires; the paper's inputs)",
              "prefire": "pre-fire fuels (LANDFIRE 2016)"}
    for tag, _ in VARIANTS:
        print(f"\nNeural-CA protocol on {titles[tag]}: mean cumulative IoU, ours mean ± sd over five seeds\n")
        print("| Fire | Days | Neural CA, published (days 1-20) | Ours, parameters learned days 1-10 (days 1-20) "
              "| Ours, rebuilt daily through day 10 (days 1-20) | Circle, handed each day's area (days 1-20) "
              "| Last perimeter seen (days 1-20) | Ours, parameters only (days 11-20) | Ours, rebuilt (days 11-20) "
              "| Circle (days 11-20) | Day-10 perimeter, unchanged (days 11-20) |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            b = summary["nca"][f"{fire}@{tag}"]
            print(f"| {name(fire, tag)} | {b['days']} | {nca.get(fire, '—')} | {fmt(b['nca_none']['all'])} "
                  f"| {fmt(b['nca_rebuilt']['all'])} | {num(b['circle']['all'])} | {num(b['last_seen']['all'])} "
                  f"| {fmt(b['nca_none']['forecast'])} | {fmt(b['nca_rebuilt']['forecast'])} "
                  f"| {num(b['circle']['forecast'])} | {num(b['last_seen']['forecast'])} |")
        print(f"\nThe first 72 h after the learning window (days 11-13), {titles[tag]}\n")
        print("| Fire | Neural CA, published | Ours, parameters only | Ours, rebuilt | Day-10 perimeter, unchanged |")
        print("|---|---|---|---|---|")
        for fire in c.FIRES:
            b = summary["nca"][f"{fire}@{tag}"]
            print(f"| {name(fire, tag)} | {seventy_two.get(fire, 'not claimed')} | {fmt(b['nca_none']['first72h'])} "
                  f"| {fmt(b['nca_rebuilt']['first72h'])} | {num(b['last_seen']['first72h'])} |")
    print("\nPyTorchFire protocol: parameters fitted to the days they are scored on; mean IoU over those days\n")
    print("| Fire | Days | Layers | PyTorchFire, best calibrated run (published) "
          "| Ours, consensus, mean ± sd over five fits | Ours, best of five fits | Ours, mean single member "
          "| Circle, handed each day's area |")
    print("|---|---|---|---|---|---|---|---|")
    for fire in PTF_DAYS:
        for tag, _ in VARIANTS:
            b = summary["ptf"][f"{fire}@{tag}"]
            print(f"| {name(fire)} | {b['days']} | {tag} | {ptf[fire]} | {fmt(b['consensus'])} "
                  f"| {b['best_seed_consensus']:.3f} | {fmt(b['member'])} | {b['circle']:.3f} |")
    committed = lambda arm, span: {f: summary["nca"][f"{f}@committed"][arm][span][0] for f in c.FIRES}  # noqa: E731
    print("\n" + c.published_block([
        ("Ours under the neural-CA protocol: parameters learned on days 1-10, days 1-20 scored (committed layers)",
         committed("nca_none", "all")),
        ("Ours, same protocol, rebuilt daily through day 10", committed("nca_rebuilt", "all")),
        ("Last perimeter seen, same protocol (no model)",
         {f: summary["nca"][f"{f}@committed"]["last_seen"]["all"] for f in c.FIRES}),
        ("Ours under PyTorchFire's protocol: fitted in-sample, mean over its days (committed layers)",
         {f: summary["ptf"][f"{f}@committed"]["consensus"][0] for f in PTF_DAYS}),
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
            batch["protocols"] = summary
            (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(batch, indent=1))
        print_tables(summary)
