#!/usr/bin/env python
"""E61 (Round 8, DS-031): how far ahead does the rebuilt forecast hold?
TEST_PLAN v2.14.

One batch, 30 runs at 2 workers: six fires x seeds 0-4, the default
forecast mode (`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`) on the
`prefire_lf2016` variant with `SMC_LEAD=3`. After each observation is
scored, a copy of the ensemble is stepped on through the next two
windows without seeing them, so every forecast is read one, two and
three observations after it was issued. The run itself is E59's
`fresh_recent` arm, unchanged.

Scored at each lead on everything burned since the forecast was issued,
beside two rings grown from the same perimeter and handed the observed
area (the plain ring and the ring from the rim that moved), the model
handed the observed area, and "no growth".

Before any table is printed the runner checks that lead 1 reproduces
E59's `fresh_recent` rows and E60's `barrier` and `rim` rungs.

`--dry-run` prints the jobs and launches nothing. `--table` rebuilds the
tables from the reports on disk.

Usage: python exp_r8_e61.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp61_lead_time.json (+ _summary.json)
"""
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402

OUT = "exp61_lead_time.json"
VARIANT = "prefire_lf2016"
LEADS = (1, 2, 3)
ARMS = ("consensus", "consensus_area_matched", "ring", "rim", "persistence")
NULLS = ("ring", "rim", "persistence")
NOT_PREFIRE = {"Chimney_2016"}
GATE = 0.05


def jobs():
    env = {**r5.REBUILT_ENV, "SMC_LEAD": "3"}
    return [(fire, f"lead3_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", VARIANT)
            for fire in c.FIRES for seed in range(5)]


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def stats(vals):
    vals = [v for v in vals if v is not None]
    return (statistics.mean(vals), statistics.stdev(vals) if len(vals) > 1 else 0.0) if vals else (None, None)


def reports(fire):
    out_dir = c.EXP / OUT.replace(".json", "")
    return [json.loads((out_dir / f"{fire}_lead3_seed{seed}.json").read_text()) for seed in range(5)]


def growth_amount(reps):
    """How well the amount of a day's growth is guessed, lead 1, days 2 on:
    the model's own, and "the same as yesterday's". Mean |ln ratio|; None,
    None, 0 if no day qualifies."""
    model, yesterday, days = [], None, 0
    for r in reps:
        w = next(a for a in r["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == 1)["windows"]
        obs, fc = [x["obs_growth"] for x in w], [x["fc_growth"] for x in w]
        ok = [k for k in range(1, len(w)) if obs[k] > 0 and fc[k] > 0 and obs[k - 1] > 0]
        model.append(statistics.mean(abs(math.log(fc[k] / obs[k])) for k in ok))
        yesterday, days = statistics.mean(abs(math.log(obs[k - 1] / obs[k])) for k in ok), len(ok)
    return {"model": list(stats(model)), "same_as_yesterday": yesterday, "days": days}


KEYS = ("pooled_f1_tol", "pooled_iou", "mean_cumulative_iou", "mean_abs_log_growth_ratio", "mean_abs_log_area_ratio",
        "fc_share_from_live", "obs_share_from_live", "pooled_precision_tol", "pooled_recall_tol")


def pooled_growth_ratio(cell):
    """All the fire an arm forecast since issue over all that burned, summed over its forecasts."""
    return sum(w["fc_growth"] for w in cell["windows"]) / sum(w["obs_growth"] for w in cell["windows"])


def summarise():
    out = {}
    for fire in c.FIRES:
        reps = reports(fire)
        assert all(r["state_correction"] == "fresh" and r["seed_rim"] == "recent" for r in reps), fire
        by = [{(a["arm"], a["lead"]): a for a in r["lead"]["arms"]} for r in reps]
        block = {}
        for arm in ARMS:
            for lead in LEADS:
                cells = [b[(arm, lead)] for b in by]
                if arm in NULLS:
                    # No dice in a null: every seed must agree.
                    assert all(x["windows"] == cells[0]["windows"] for x in cells), f"{fire} {arm} lead {lead}"
                block[f"{arm}@{lead}"] = {k: list(stats([x[k] for x in cells])) for k in KEYS}
                block[f"{arm}@{lead}"]["windows"] = len(cells[0]["windows"])
                block[f"{arm}@{lead}"]["pooled_growth_ratio"] = list(stats([pooled_growth_ratio(x) for x in cells]))
        block["growth_block_f1_tol"] = [next(a for a in r["growth"]["arms"] if a["arm"] == "consensus")["pooled_f1_tol"]
                                        for r in reps]
        block["growth_amount"] = growth_amount(reps)
        block["lead1_f1_tol"] = [b[("consensus", 1)]["pooled_f1_tol"] for b in by]
        out[fire] = block
    return out


def check_reproduction(summary):
    """Lead 1 against what is already on disk: E59's model, E60's rings."""
    e59 = {(r["fire"], r["seed"]): r for r in json.loads((c.EXP / "exp59_fresh_rebuild.json").read_text())
           if r["config"].startswith("fresh_recent_seed")}
    e60 = {(r["fire"], r["rung"]): r for r in json.loads((c.EXP / "exp60_rim_ladder.json").read_text())
           if r["form"] == "lagged"}
    for fire in c.FIRES:
        s = summary[fire]
        for seed in range(5):
            want = e59[(fire, seed)]["growth"]["consensus"]["pooled_f1_tol"]
            assert s["growth_block_f1_tol"][seed] == want, f"{fire} seed {seed}: growth block is not E59's"
            assert s["lead1_f1_tol"][seed] == want, f"{fire} seed {seed}: lead 1 is not E59's"
        for arm, rung in (("ring", "barrier"), ("rim", "rim")):
            got, want = s[f"{arm}@1"]["pooled_f1_tol"][0], e60[(fire, rung)]["growth_f1_tol"]
            assert abs(got - want) < 1e-12, f"{fire} {arm}: {got} is not E60's {rung} {want}"
    print("Lead 1 reproduces E59's fresh_recent (30 runs) and E60's barrier and rim rungs (six fires) exactly")


def fmt(pair, sd=True):
    if pair[0] is None:
        return "n/a"
    return f"{pair[0]:.3f} ± {pair[1]:.3f}" if sd else f"{pair[0]:.3f}"


def print_tables(summary):
    for key, title in (("pooled_f1_tol", "Tolerant F1 on fire since the forecast was issued"),
                       ("pooled_iou", "IoU on fire since the forecast was issued")):
        print(f"\n{title} (pooled over forecasts; model: mean ± sd over five seeds; "
              "rings are handed the observed area)\n")
        print("| Fire | Lead | Forecasts | Plain ring | Rim ring | Model | Model, handed the area "
              "| Model − plain ring | Model − rim ring | Handed the area − rim ring |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            s = summary[fire]
            for lead in LEADS:
                ring, rim = s[f"ring@{lead}"][key], s[f"rim@{lead}"][key]
                model, matched = s[f"consensus@{lead}"][key], s[f"consensus_area_matched@{lead}"][key]
                print(f"| {name(fire)} | {lead} | {s[f'ring@{lead}']['windows']} | {fmt(ring, False)} "
                      f"| {fmt(rim, False)} | {fmt(model)} | {fmt(matched)} | {model[0] - ring[0]:+.3f} "
                      f"| {model[0] - rim[0]:+.3f} | {matched[0] - rim[0]:+.3f} |")
    print(f"\nThe gate (tolerant F1; pre-fire fires only, Chimney not counted): model above the plain ring by more "
          f"than {GATE} on at least three of five, below it by {GATE} on none\n")
    print("| Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |")
    print("|---|---|---|---|")
    for lead in LEADS:
        f1 = lambda f, arm: summary[f][f"{arm}@{lead}"]["pooled_f1_tol"][0]  # noqa: E731
        diffs = {f: f1(f, "consensus") - f1(f, "ring") for f in c.FIRES if f not in NOT_PREFIRE}
        above = [f.split("_")[0] for f, d in diffs.items() if d > GATE]
        below = [f.split("_")[0] for f, d in diffs.items() if d < -GATE]
        print(f"| {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} "
              f"| {'yes' if len(above) >= 3 and not below else 'no'} |")
    print("\nHow much the model's fire grew against the real fire, |ln(forecast growth / observed growth)| "
          "(mean over forecasts, then mean ± sd over seeds), and |ln area ratio|\n")
    print("| Fire | Growth, lead 1 | Growth, lead 2 | Growth, lead 3 | Area, lead 1 | Area, lead 2 | Area, lead 3 |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        cells = [fmt(s[f"consensus@{lead}"][k])
                 for k in ("mean_abs_log_growth_ratio", "mean_abs_log_area_ratio") for lead in LEADS]
        print(f"| {name(fire)} | " + " | ".join(cells) + " |")
    print("\nThe model's fire since the forecast was issued over the real fire's, summed over forecasts "
          "(1 = the right amount; added after the run, from the same reports), and what that does to the "
          "tolerant score: precision (the model's new fire that is near real new fire) and recall\n")
    print("| Fire | Lead | Model growth / observed growth | Precision within 375 m | Recall within 375 m |")
    print("|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        for lead in LEADS:
            m = s[f"consensus@{lead}"]
            print(f"| {name(fire)} | {lead} | {fmt(m['pooled_growth_ratio'])} | {fmt(m['pooled_precision_tol'])} "
                  f"| {fmt(m['pooled_recall_tol'])} |")
    print("\nThe amount of one day's growth, days 2 on: mean |ln(guess / observed)| for the model and for "
          "\"the same as yesterday's growth\" (0.69 is a factor of two; added after the run)\n")
    print("| Fire | Days | Model | Same as yesterday |")
    print("|---|---|---|---|")
    for fire in c.FIRES:
        g = summary[fire]["growth_amount"]
        print(f"| {name(fire)} | {g['days']} | {fmt(g['model'])} | {g['same_as_yesterday']:.3f} |")
    print("\nShare of the growth that lies nearer the rim that moved than the rest of the issuing perimeter's edge\n")
    print("| Fire | Lead | Observed fire | Plain ring | Model |")
    print("|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        for lead in LEADS:
            print(f"| {name(fire)} | {lead} | {fmt(s[f'ring@{lead}']['obs_share_from_live'], False)} "
                  f"| {fmt(s[f'ring@{lead}']['fc_share_from_live'], False)} "
                  f"| {fmt(s[f'consensus@{lead}']['fc_share_from_live'])} |")
    print("\nCumulative IoU (whole burned mask; mean over forecasts)\n")
    print("| Fire | Lead | No growth since the forecast | Plain ring | Rim ring | Model | Model, handed the area |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        s = summary[fire]
        for lead in LEADS:
            cells = [fmt(s[f"{arm}@{lead}"]["mean_cumulative_iou"], arm.startswith("consensus"))
                     for arm in ("persistence", "ring", "rim", "consensus", "consensus_area_matched")]
            print(f"| {name(fire)} | {lead} | " + " | ".join(cells) + " |")
    cum = lambda arm, lead: {f: summary[f][f"{arm}@{lead}"]["mean_cumulative_iou"][0] for f in c.FIRES}  # noqa: E731
    print("\n" + c.published_block([
        ("Ours, rebuilt from the last perimeter, one day ahead", cum("consensus", 1)),
        ("Ours, same, two days ahead", cum("consensus", 2)),
        ("Ours, same, three days ahead", cum("consensus", 3)),
        ("Rim ring, three days ahead (no model, handed the observed area)", cum("rim", 3)),
        ("No growth for three days (no model)", cum("persistence", 3)),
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
        check_reproduction(summary)
        if not args.table:
            batch["lead"] = summary
            (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(batch, indent=1))
        print_tables(summary)
