#!/usr/bin/env python
"""E95 (Round 9, DS-048): is it the grain? TEST_PLAN v3.34.

E94: on the pack at 30 m a table reading distance x the amount-weighted
model's probability gains +0.013 to +0.22 over distance alone. E92: the
same filter on FEDS perimeters at 125 m adds +0.006. Fires, truth, wind
and grain all differ. This changes the grain alone: the pack's pre-fire
scenarios coarsened two-, four- and eight-fold (60, 120 and 240 m), the
model run on each with the default filter and with amount weights, and
the same leave-one-fire-out tables counted at every grain.

Coarsening, per k x k block (as `diag_r9_e88_pack_coarse.py`, which made
the 120 m set): fuel class = the block's most common class; elevation =
mean; a cell has burned by an observation when at least half its
sub-cells have; ticks a day 50 / k, so one cell per tick is still 1.5 km
a day. Truth and model are coarsened together.

Runs: five pre-fire fires x seeds 0-4 x two filters x three grains =
150, `SMC_LEAD=3`, default forecast mode named, 32 members. The 30 m
column is E76's (default filter) and E94's (amount weights) reports.

Scores per fire, lead, filter and grain: the gain of a table reading
distance x the model's probability over distance alone, tables counted
on the other four pre-fire fires of the same filter and grain (a bin
with under 200 cells takes its distance row's value, as E76 and E88;
beside it, the same with the threshold scaled to the same ground area);
the raw map's Brier skill over "no growth"; the consensus mask's
tolerant F1 (375 m) and growth over observed.

Usage: python exp_r9_e95.py [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp95_grain/ , exp95_grain.json
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e76 as e76  # noqa: E402
import exp_r9_e94 as e94  # noqa: E402
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp95_grain.json"
FIRES = [f for f in c.FIRES if f not in r9.NOT_PREFIRE]
GRAINS = {30: (1, r9.VARIANT), 60: (2, "pack60"), 120: (4, "pack120"), 240: (8, "pack240")}
ENVS = {"default": {**r5.REBUILT_ENV, "SMC_LEAD": "3"}, "amount": e94.ENV}
AT_30 = {"default": c.EXP / "exp76_model_vs_table", "amount": c.EXP / "exp94_pack_amount"}
GATE_GRAIN, GATE_SHARE = 120, 0.5


def coarsen(fire, k, variant):
    """The pack's scenario for `fire` in k x k blocks, written under scenario_variants/<variant>/ (kept if there)."""
    src, dst = c.VARIANTS / r9.VARIANT / fire, c.VARIANTS / variant / fire
    if (dst / "scenario.json").exists():
        return
    sc = json.loads((src / "scenario.json").read_text())
    cfg = json.loads((src / "config.json").read_text())
    truth = json.loads((src / "truth.json").read_text())
    h, w = cfg["height"], cfg["width"]
    hh, ww = h // k, w // k
    blocks = lambda a: a[:hh * k, :ww * k].reshape(hh, k, ww, k).swapaxes(1, 2).reshape(hh, ww, k * k)  # noqa: E731
    arr = blocks(np.array(truth["arrival_hours"]).reshape(h, w))
    arr = np.where(arr < 0, np.inf, arr)
    half = np.sort(arr, axis=2)[:, :, k * k // 2 - 1]            # the time by which half the block has burned
    half = np.where(np.isfinite(half), half, -1.0)
    names = blocks(np.array(cfg["initial"], dtype=object).reshape(h, w))
    fuel = np.array([[Counter(x for x in names[i, j] if x != "Burning").most_common(1)[0][0]
                      if any(x != "Burning" for x in names[i, j]) else "Burning" for j in range(ww)]
                     for i in range(hh)], dtype=object)
    fuel[half == 0.0] = "Burning"
    elev = blocks(np.array(cfg["model"]["wildfire"]["env"]["elevation"]).reshape(h, w)).mean(2)
    cfg.update(width=ww, height=hh, initial=fuel.ravel().tolist())
    cfg["model"]["wildfire"]["params"]["cell_size"] = sc["grid"]["cell_size_m"] * k
    cfg["model"]["wildfire"]["env"]["elevation"] = elev.ravel().tolist()
    sc["grid"].update(width=ww, height=hh, cell_size_m=sc["grid"]["cell_size_m"] * k)
    sc["steps_per_hour"] = sc["steps_per_hour"] / k
    sc["provenance"]["variant"]["coarsened"] = f"{k}x{k} blocks by exp_r9_e95.py"
    truth["arrival_hours"] = half.ravel().tolist()
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "scenario.json").write_text(json.dumps(sc, indent=1))
    (dst / "config.json").write_text(json.dumps(cfg))
    (dst / "truth.json").write_text(json.dumps(truth))


def jobs():
    return [(fire, f"g{grain}_{arm}_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", variant)
            for grain, (k, variant) in GRAINS.items() if k > 1
            for arm, env in ENVS.items() for fire in FIRES for seed in range(5)]


def report(grain, arm, fire, seed):
    if grain == 30:
        return AT_30[arm] / f"{fire}_lead3_seed{seed}.json"
    return c.EXP / OUT.replace(".json", "") / f"{fire}_g{grain}_{arm}_seed{seed}.json"


def load(grain, arm, fire, seed):
    """Per lead: (cells, burned) by distance row and probability column, the raw map's squared error, the cells
    that burned and the consensus mask's pooled windows, over the forecasts read by the scenario's last
    observation (E76's Bear ran past it)."""
    rep = json.loads(report(grain, arm, fire, seed).read_text())
    assert rep["scenario_format"] == 3 and rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent"
    assert rep.get("weight_on", "overlap") == ("amount" if arm == "amount" else "overlap"), (grain, arm, fire)
    variant = GRAINS[grain][1]
    end = json.loads((c.scenario_root(variant) / fire / "truth.json").read_text())["observed_at"][-1] + 1e-6
    out = {}
    for lead in r9.LEADS:
        ps = [p for p in rep["lead"]["probability"] if p["lead"] == lead and p["hours"] <= end]
        ws = [w for a in rep["lead"]["arms"] if a["arm"] == "consensus" and a["lead"] == lead
              for w in a["windows"] if w["hours"] <= end]
        out[lead] = {"hist": (sum(np.array(p["hist_cells"], float) for p in ps),
                              sum(np.array(p["hist_burned"], float) for p in ps)),
                     "sse": sum(p["sse"] for p in ps), "burned": sum(p["burned"] for p in ps), "mask": r9.pool(ws)}
    return out


def table_scores(data, fire, lead, min_cells):
    """Skill of the distance table and of distance x probability on `fire`, tables from the other four fires (all
    seeds); mean over seeds."""
    share = lambda b, n: np.where(n > 0, b / np.maximum(n, 1), 0.0)  # noqa: E731
    others = [d[lead]["hist"] for g in FIRES if g != fire for d in data[g]]
    cells, burned = sum(h[0] for h in others), sum(h[1] for h in others)
    by_dist = share(burned.sum(1), cells.sum(1))[:, None] * np.ones_like(cells)
    both = np.where(cells >= min_cells, share(burned, cells), by_dist)
    mine = [d[lead]["hist"] for d in data[fire]]
    return (statistics.mean(1 - e76.hist_sse(n, b, by_dist) / b.sum() for n, b in mine),
            statistics.mean(1 - e76.hist_sse(n, b, both) / b.sum() for n, b in mine))


def summarise():
    res = {}
    for grain, (k, _) in GRAINS.items():
        for arm in ENVS:
            data = {f: [load(grain, arm, f, s) for s in range(5)] for f in FIRES}
            for f in FIRES:
                for lead in r9.LEADS:
                    d = [x[lead] for x in data[f]]
                    dist, both = table_scores(data, f, lead, e76.MIN_CELLS)
                    _, both_area = table_scores(data, f, lead, max(e76.MIN_CELLS // (k * k), 12))
                    res[f"{grain}|{arm}|{f}|{lead}"] = {
                        "distance": dist, "both": both, "gain": both - dist, "gain_area": both_area - dist,
                        "raw": statistics.mean(1 - x["sse"] / x["burned"] for x in d),
                        "f1": statistics.mean(x["mask"]["f1"] for x in d),
                        "growth_ratio": statistics.mean(x["mask"]["growth_ratio"] for x in d)}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    for key, title, fmt in (
            ("gain", "Gain of distance x the model's probability over distance (four-fire tables, 200-cell bins)",
             "{:+.3f}"),
            ("gain_area", "The same, bins of the same ground area (200 cells at 30 m; 50, 12 and 12 coarser)", "{:+.3f}"),
            ("distance", "Brier skill of the four-fire distance table (the same for both filters)", "{:+.3f}"),
            ("raw", "Brier skill of the raw map over \"no growth\"", "{:+.3f}"),
            ("f1", "Tolerant F1 (375 m) of the consensus mask", "{:.3f}"),
            ("growth_ratio", "Forecast growth of the consensus mask / observed", "{:.2f}")):
        print(f"\n{title}: default filter / amount weights\n")
        print("| Fire | Lead | " + " | ".join(f"{g} m" for g in GRAINS) + " |")
        print("|---|---|" + "---|" * len(GRAINS))
        for f in FIRES:
            for lead in r9.LEADS:
                cell = lambda g: (fmt.format(res[f"{g}|default|{f}|{lead}"][key]) if key == "distance" else  # noqa: E731
                                  " / ".join(fmt.format(res[f"{g}|{arm}|{f}|{lead}"][key]) for arm in ENVS))
                print(f"| {r9.name(f)} | {lead} | " + " | ".join(cell(g) for g in GRAINS) + " |")
        if key in ("gain", "gain_area"):
            for lead in r9.LEADS:
                print(f"| median of five | {lead} | " + " | ".join(
                    " / ".join(f"{statistics.median(res[f'{g}|{arm}|{f}|{lead}'][key] for f in FIRES):+.3f}"
                               for arm in ENVS) for g in GRAINS) + " |")
    lead = 3
    fell = [f for f in FIRES if res[f"{GATE_GRAIN}|amount|{f}|{lead}"]["gain"]
            < GATE_SHARE * res[f"30|amount|{f}|{lead}"]["gain"]]
    print(f"\nThe gate, three observations ahead, amount weights: the gain at {GATE_GRAIN} m is below half the gain "
          f"at 30 m on at least four of five fires ({len(fell)}: {', '.join(r9.name(f) for f in fell) or 'none'}) -> "
          f"{'passes: the grain accounts for at least half' if len(fell) >= 4 else 'fails: the gain survives the grain'}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    for grain, (k, variant) in GRAINS.items():
        if k > 1:
            for fire in FIRES:
                coarsen(fire, k, variant)
    if args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            c.run_all(jobs(), OUT, workers=args.workers)
        tables(summarise())
