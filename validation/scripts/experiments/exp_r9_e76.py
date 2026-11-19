#!/usr/bin/env python
"""E76 (Round 9, DS-039): the model's probability map against a distance
table. TEST_PLAN v3.15.

E75 found a forecast with no model in it that beats "no growth" out of
sample: a burn probability per cell, read off a table of "share burned by
distance from the edge that moved", counted on other fires. The model
writes a burn-probability map too (the share of its ensemble that has a
cell burned). This puts the two on the same footing, on the six campaign
fires, one to three observations ahead.

Forecasts, each a number per cell outside the issuing perimeter:

  model              the ensemble's burn probability (default forecast mode, named; five seeds)
  table              share burned by distance from the edge that last moved, by lead, counted on all hundred
                     FEDS fires (none of them a campaign fire); 125 m steps to 10 km, nothing beyond
  table, split       the same as two tables: after a day the fire grew (0.8 km2 or more), and after a day it did
                     not (the primary; the pooled table where there is no day before)
  no growth          zero everywhere: the reference
and as 0/1 maps, from the same reports: the model's consensus (probability at least a half), and the rim ring on
yesterday's growth.

Second question: does the model's map know anything about place that distance does not? The binary counts,
for every forecast, the cells outside the issuing perimeter by distance from the live rim (125 m steps) and by
the model's probability (zero, then tenths), and how many of each burned. From those counts, tables are made
for each fire from the other five (all seeds) and scored on it:

  distance, other five         share burned by distance
  model, recalibrated          share burned by the model's probability bin (the model's ranking, its over-confidence
                               taken out)
  distance x reached           by distance, and whether the model gives the cell any probability at all
  distance x probability       by distance and the model's probability bin (the distance row's value where the
                               other five fires have under 200 cells in a bin)

Score: over the cells outside the issuing perimeter, the sum of (probability - outcome) squared, summed over a
fire's forecasts at a lead. Skill = 1 - that sum over "no growth"'s, which is the number of cells that burned.
Above zero beats doing nothing. For the model, the mean over seeds of the per-seed skill.

The table is counted at 125 m (the hundred fires' grid) and read at 30 m (the pack's): a cell's distance to the
moving edge in metres, divided by 125 and rounded, at least 1. `--check` prints how well that carries over: the
table's probability against the share that burned, by distance, on the pack.

One batch, 30 runs at 2 workers: six fires x seeds 0-4, `prefire_lf2016`, `SMC_LEAD=3`, on the re-stamped pack.

Usage: python exp_r9_e76.py [--tables] [--check] [--dry-run] [--table] [--workers N]
Writes: results/experiments/exp76_model_vs_table/ , exp76_model_vs_table.json, exp76_distance_tables.json
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e72 as e72  # noqa: E402
import exp_r9_e73 as e73  # noqa: E402
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp76_model_vs_table.json"
TABLES = c.EXP / "exp76_distance_tables.json"
DMAX = 80                      # bins of 125 m: 10 km
BIN_M = 125.0
GROWS_KM2 = e73.GROWS * 0.125 ** 2
PRIMARY = "table_split"
MARGIN = 0.02
MIN_CELLS = 200                # a bin of a five-fire table with fewer cells falls back to its distance row
EIGHT = np.ones((3, 3), bool)


def jobs():
    env = {**r5.REBUILT_ENV, "SMC_LEAD": "3"}
    return [(fire, f"lead3_seed{seed}", {**env, "SMC_SEED": str(seed)}, 32, "assim", r9.VARIANT)
            for fire in c.FIRES for seed in range(5)]


def rim_of(base, arrival):
    """The edge of `base` that burned in the last step or window that added anything (the whole edge if that is
    all there is)."""
    edge = base & ndimage.binary_dilation(~base, EIGHT)
    last = arrival[base].max()
    return edge, last


def bins(dist_m, outside):
    return np.clip(np.rint(dist_m[outside] / BIN_M).astype(int), 1, DMAX + 1)   # DMAX + 1: beyond reach


def fire_days(f):
    """One hundred-fire raster's forecasts: for each night pass up to the last detection, the distance bin of
    every cell outside the perimeter, whether the fire grew the day before (None on the first day), and, per
    lead, which of those cells had burned by the night pass that many days on."""
    z = np.load(e72.DATA / f["file"], allow_pickle=False)
    arrival = z["arrival_step"]
    n = len(z["step_hours"])
    am = [s for s in range(n) if str(z["step_ampm"][s]) == "AM"]
    last_seen = max(s for s in range(n) if z["step_newpixels"][s] > 0)
    area = np.array([((arrival >= 0) & (arrival <= s)).sum() for s in am])
    for i, a in enumerate(am):
        if a > last_seen:
            break
        base = (arrival >= 0) & (arrival <= a)
        if not base.any():
            continue
        edge, last = rim_of(base, arrival)
        day = base & (arrival >= last - 1)                 # two 12 h steps: one day of burning
        rim = edge & day if (edge & day).any() else edge
        out = ~base
        b = bins(ndimage.distance_transform_edt(~rim) * BIN_M, out)
        grew = None if i == 0 else int(area[i] - area[i - 1] >= e73.GROWS)
        burned = {lead: ((arrival >= 0) & (arrival <= am[i + lead]))[out] for lead in r9.LEADS if i + lead < len(am)}
        yield b, grew, burned


def count_tables(fires):
    """Counts on `fires`: for each lead (days), cells and burned cells per distance bin from the edge that moved,
    pooled and split by whether the fire grew the day before. Returns (probabilities, counts, fire-days)."""
    acc = {lead: np.zeros((3, 2, DMAX + 2)) for lead in r9.LEADS}      # [pooled, no growth before, growth before]
    days = {lead: 0 for lead in r9.LEADS}
    for f in fires:
        for b, grew, burned in fire_days(f):
            for lead, y in burned.items():
                h = np.array([np.bincount(b, minlength=DMAX + 2),
                              np.bincount(b, weights=y, minlength=DMAX + 2)], float)
                acc[lead][0] += h
                if grew is not None:
                    acc[lead][1 + grew] += h
                days[lead] += 1
        print(f"{f['key']:12s}", flush=True)
    prob = {}
    for lead, v in acc.items():
        p = np.where(v[:, 0] > 0, v[:, 1] / np.maximum(v[:, 0], 1), 0.0)
        p[:, DMAX + 1] = 0.0
        prob[lead] = p
    return prob, acc, days


def build_tables():
    """The tables E76 reads: counted on all hundred fires."""
    index = json.loads((e72.DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled")]
    prob, acc, days = count_tables(fires)
    TABLES.write_text(json.dumps({"bin_m": BIN_M, "dmax": DMAX, "grows_cells": e73.GROWS, "fires": len(fires),
                                  "days": days, "cells": {str(k): v[:, 0].tolist() for k, v in acc.items()},
                                  "rows": ["pooled", "no growth the day before", "growth the day before"],
                                  "prob": {str(k): v.tolist() for k, v in prob.items()}}, indent=1))
    print(f"{len(fires)} fires; fire-days per lead: {days}")


def pack_issues(fire):
    """Every forecast the model run scores: issued at observation k, read `lead` observations on. For each, the
    table forecasts' sums and the reliability counts."""
    root = c.scenario_root(r9.VARIANT) / fire
    sc = json.loads((root / "scenario.json").read_text())
    truth = json.loads((root / "truth.json").read_text())
    w, h, cell = sc["grid"]["width"], sc["grid"]["height"], sc["grid"]["cell_size_m"]
    arrival = np.array(truth["arrival_hours"]).reshape(h, w)
    obs = truth["observed_at"]
    tab = json.loads(TABLES.read_text())
    prob = {int(k): np.array(v) for k, v in tab["prob"].items()}
    area = [((arrival >= 0) & (arrival <= t)).sum() * cell * cell / 1e6 for t in obs]
    rows = []
    for k in range(len(obs) - 1):
        base = (arrival >= 0) & (arrival <= obs[k])
        edge, last = rim_of(base, arrival)
        recent = base & (arrival == last)
        rim = edge & recent if (edge & recent).any() else edge
        out = ~base
        b = bins(ndimage.distance_transform_edt(~rim) * cell, out)
        split = 0 if k == 0 else 1 + int(area[k] - area[k - 1] >= GROWS_KM2)
        for lead in r9.LEADS:
            if k + lead >= len(obs):
                continue
            y = ((arrival >= 0) & (arrival <= obs[k + lead]))[out].astype(float)
            row = {"lead": lead, "issued_hours": obs[k], "hours": obs[k + lead], "burned": float(y.sum()),
                   "cells": int(out.sum()), "split": split}
            for name, which in (("table", 0), ("table_split", split)):
                p = prob[lead][which][b]
                row[name] = float(((p - y) ** 2).sum())
            row["by_bin"] = [np.bincount(b, minlength=DMAX + 2).tolist(),
                             np.bincount(b, weights=y, minlength=DMAX + 2).tolist()]
            rows.append(row)
    return rows


def model_windows(fire, seed):
    rep = json.loads((c.EXP / OUT.replace(".json", "") / f"{fire}_lead3_seed{seed}.json").read_text())
    assert rep["scenario_format"] == 3 and rep["wind_shift_days"] == 0, fire
    assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent", fire
    prob = {(p["issued_hours"], p["hours"]): p for p in rep["lead"]["probability"]}
    for p in prob.values():
        assert sum(map(sum, p["hist_cells"])) == p["cells"] and sum(map(sum, p["hist_burned"])) == p["burned"]
    masks = {a["arm"]: {(x["issued_hours"], x["hours"]): x for x in a_windows(rep, a["arm"])}
             for a in rep["lead"]["arms"] if a["arm"] in ("consensus", "rim_yesterday")}
    return prob, masks


def a_windows(rep, arm):
    return [x for a in rep["lead"]["arms"] if a["arm"] == arm for x in a["windows"]]


def skill(sse, burned):
    return 1 - sum(sse) / sum(burned) if sum(burned) else None


def scaled(p, n, total):
    """`p` per distance row scaled by one factor so that sum(n * p) = total, capped at 1 (bisection)."""
    if total <= 0 or (n * p).sum() <= 0:
        return np.zeros_like(p)
    lo, hi = 0.0, 1e6
    for _ in range(60):
        mid = (lo + hi) / 2
        if (n * np.minimum(mid * p, 1.0)).sum() < total:
            lo = mid
        else:
            hi = mid
    return np.minimum(hi * p, 1.0)


def ceilings(rows, prob_windows, lead):
    """Not pre-registered (added after E85): what forecasts that do not know which side burns would score on
    this fire, from the binary's counts by distance from the live rim. The hundred-fire table read at those
    distances; the same scaled, forecast by forecast, to the cells that really burned; and each forecast's true
    share burned at every distance."""
    tab = np.array(json.loads(TABLES.read_text())["prob"][str(lead)])
    sse = np.zeros(3)
    burned = 0.0
    for r in rows:
        if r["lead"] != lead:
            continue
        p = prob_windows[(r["issued_hours"], r["hours"])]
        n = np.array(p["hist_cells"], float).sum(1)
        t = np.array(p["hist_burned"], float).sum(1)
        err = lambda q: (t * (1 - q) ** 2 + (n - t) * q ** 2).sum()  # noqa: E731
        ref = tab[r["split"]]
        sse += [err(ref), err(scaled(ref, n, t.sum())), err(np.where(n > 0, t / np.maximum(n, 1), 0.0))]
        burned += t.sum()
    return dict(zip(("ceiling_table", "ceiling_amount", "ceiling_depth"), (1 - sse / burned).tolist()))


def hist_sse(cells, burned, p):
    """Sum of squared errors of giving every cell of a bin the probability `p` of that bin."""
    return float((burned * (1 - p) ** 2 + (cells - burned) * p ** 2).sum())


def five_fire_tables(hist):
    """`hist[fire][lead]` = per seed, (cells, burned) by distance row and probability column, summed over the
    fire's forecasts. For each fire, tables counted on the other five and scored on it; mean over seeds."""
    out = {f: {} for f in c.FIRES}
    for fire in c.FIRES:
        others = [g for g in c.FIRES if g != fire]
        for lead in r9.LEADS:
            cells = sum(h[0] for g in others for h in hist[g][lead])
            burned = sum(h[1] for g in others for h in hist[g][lead])
            share = lambda b, n: np.where(n > 0, b / np.maximum(n, 1), 0.0)  # noqa: E731
            by_dist = share(burned.sum(1), cells.sum(1))[:, None] * np.ones_like(cells, float)
            by_prob = share(burned.sum(0), cells.sum(0))[None, :] * np.ones_like(cells, float)
            reached_n = np.stack([cells[:, 0], cells[:, 1:].sum(1)], 1)
            reached_b = np.stack([burned[:, 0], burned[:, 1:].sum(1)], 1)
            two = np.where(reached_n >= MIN_CELLS, share(reached_b, reached_n), by_dist[:, :2])
            by_reached = np.concatenate([two[:, :1], np.repeat(two[:, 1:], cells.shape[1] - 1, 1)], 1)
            by_both = np.where(cells >= MIN_CELLS, share(burned, cells), by_dist)
            row = {}
            for name, p in (("five_distance", by_dist), ("five_model", by_prob), ("five_reached", by_reached),
                            ("five_both", by_both)):
                row[name] = statistics.mean(1 - hist_sse(n, b, p) / b.sum() for n, b in hist[fire][lead])
            out[fire][lead] = row
    return out


def summarise():
    res, hist = {}, {}
    for fire in c.FIRES:
        rows = pack_issues(fire)
        per_seed = []
        for seed in range(5):
            prob, masks = model_windows(fire, seed)
            # The model's windows are the table's, and count the same cells burned.
            assert set(prob) == {(r["issued_hours"], r["hours"]) for r in rows}, fire
            for r in rows:
                key = (r["issued_hours"], r["hours"])
                assert prob[key]["burned"] == r["burned"] and prob[key]["cells"] == r["cells"], (fire, key)
            per_seed.append((prob, masks))
        res[fire] = {}
        for lead in r9.LEADS:
            at = [r for r in rows if r["lead"] == lead]
            burned = [r["burned"] for r in at]
            keys = [(r["issued_hours"], r["hours"]) for r in at]
            out = {"forecasts": len(at), "burned_cells": sum(burned),
                   "table": skill([r["table"] for r in at], burned),
                   "table_split": skill([r["table_split"] for r in at], burned)}
            model = [skill([p[k]["sse"] for k in keys], burned) for p, _ in per_seed]
            out["model"], out["model_sd"] = statistics.mean(model), statistics.stdev(model)
            out["model_expected_over_observed"] = statistics.mean(
                sum(p[k]["expected"] for k in keys) / sum(burned) for p, _ in per_seed)
            for arm in ("consensus", "rim_yesterday"):
                out[arm] = statistics.mean(
                    skill([m[arm][k]["fc_growth"] + m[arm][k]["obs_growth"] - 2 * m[arm][k]["hit"] for k in keys],
                          burned) for _, m in per_seed)
            out.update(ceilings(rows, per_seed[0][0], lead))
            res[fire][str(lead)] = out
            hist.setdefault(fire, {})[lead] = [
                (sum(np.array(p[k]["hist_cells"], float) for k in keys),
                 sum(np.array(p[k]["hist_burned"], float) for k in keys)) for p, _ in per_seed]
            # The model's reliability: cells and burned cells by probability column, all seeds.
            out["reliability"] = [sum(h[i].sum(0) for h in hist[fire][lead]).tolist() for i in (0, 1)]
        print(f"{fire:15s} scored", flush=True)
    for fire, by_lead in five_fire_tables(hist).items():
        for lead, row in by_lead.items():
            res[fire][str(lead)].update(row)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


ROWS = (("model", "The model's probability map"), ("table_split", "Table, split by yesterday (primary)"),
        ("table", "Table, pooled"), ("consensus", "The model's consensus, as a 0/1 map"),
        ("rim_yesterday", "Rim ring on yesterday's growth, as a 0/1 map"))
FIVE = (("five_distance", "Distance"), ("five_model", "The model's probability, recalibrated"),
        ("five_reached", "Distance x reached by the model at all"),
        ("five_both", "Distance x the model's probability"))


def gate(res, a, b):
    print("| Lead | First above | Second above | Within | Gate |")
    print("|---|---|---|---|---|")
    for lead in r9.LEADS:
        d = {f: res[f][str(lead)][a] - res[f][str(lead)][b] for f in c.FIRES if f not in r9.NOT_PREFIRE}
        up, down = [f for f, v in d.items() if v > MARGIN], [f for f, v in d.items() if v < -MARGIN]
        ok = len(up) >= 3 and not down
        print(f"| {lead} | {len(up)} | {len(down)} | {len(d) - len(up) - len(down)} | {'passes' if ok else 'fails'} |")


def tables(res):
    for lead in r9.LEADS:
        print(f"\nBrier skill against \"no growth\", {lead} observation{'s' if lead > 1 else ''} ahead "
              "(above zero beats doing nothing)\n")
        print("| Forecast | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
        print("|---|" + "---|" * len(c.FIRES))
        for key, label in ROWS:
            cells = []
            for f in c.FIRES:
                v = res[f][str(lead)]
                cells.append(f"{v[key]:+.3f}" + (f" ± {v['model_sd']:.3f}" if key == "model" else ""))
            print(f"| {label} | " + " | ".join(cells) + " |")
        print("| Growth the model's map expects / observed | "
              + " | ".join(f"{res[f][str(lead)]['model_expected_over_observed']:.2f}" for f in c.FIRES) + " |")
    print(f"\nGate 1, at each lead: the model's skill is more than {MARGIN} above the primary table's on at least "
          "three of the five pre-fire fires and more than that below it on none (Chimney reported, not counted)\n")
    gate(res, "model", PRIMARY)
    for lead in r9.LEADS:
        print(f"\nTables counted on the other five fires, {lead} observation{'s' if lead > 1 else ''} ahead: Brier "
              "skill against \"no growth\"\n")
        print("| Table | " + " | ".join(r9.name(f) for f in c.FIRES) + " |")
        print("|---|" + "---|" * len(c.FIRES))
        for key, label in FIVE:
            print(f"| {label} | " + " | ".join(f"{res[f][str(lead)][key]:+.3f}" for f in c.FIRES) + " |")
    print(f"\nGate 2, at each lead: distance x the model's probability is more than {MARGIN} above distance alone "
          "(both counted on the other five fires) on at least three of the five pre-fire fires and more than that "
          "below on none\n")
    gate(res, "five_both", "five_distance")
    print("\nNot pre-registered (added after E85): what a forecast that does not know which side burns would "
          "score, from the binary's counts by distance from the live rim. Beside it the model's map\n")
    print("| Fire | Lead | The model's map | Hundred-fire table at the binary's distances | + each forecast's true "
          "amount | + its true depth |")
    print("|---|---|---|---|---|---|")
    for f in c.FIRES:
        for lead in r9.LEADS:
            v = res[f][str(lead)]
            print(f"| {r9.name(f)} | {lead} | {v['model']:+.3f} | {v['ceiling_table']:+.3f} | {v['ceiling_amount']:+.3f} "
                  f"| {v['ceiling_depth']:+.3f} |")
    print("\nThe model's map against what happened, one observation ahead, all six fires and seeds: of the cells "
          "outside the issuing perimeter given each probability, the share that burned\n")
    cells = sum(np.array(res[f]["1"]["reliability"][0]) for f in c.FIRES)
    burned = sum(np.array(res[f]["1"]["reliability"][1]) for f in c.FIRES)
    print("| Model's probability | Cells | Share that burned |")
    print("|---|---|---|")
    for k in range(len(cells)):
        label = "0" if k == 0 else f"{(k - 1) / 10:.1f} to {k / 10:.1f}"
        print(f"| {label} | {int(cells[k])} | {burned[k] / cells[k]:.3f} |" if cells[k] else f"| {label} | 0 | |")


def check():
    """How the 125 m table carries over to the 30 m pack: its probability against the share that burned."""
    tab = json.loads(TABLES.read_text())
    print("fire-days counted per lead:", tab["days"])
    for lead in r9.LEADS:
        cells = np.array(tab["cells"][str(lead)])
        print(f"lead {lead}: cells per bin, first six: {cells[0, 1:7].astype(int).tolist()}; "
              f"with/without growth the day before: {int(cells[2].sum())} / {int(cells[1].sum())}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    p.add_argument("--tables", action="store_true", help="count the distance tables on the hundred fires and stop")
    p.add_argument("--check", action="store_true", help="print the tables' counts and stop (no probability, no score)")
    args = p.parse_args()
    if args.tables:
        build_tables()
    elif args.check:
        check()
    elif args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            _, batch = c.run_all(jobs(), OUT, workers=args.workers)
        summary = summarise()
        if not args.table:
            batch["skill"] = summary
            (c.EXP / OUT.replace(".json", "_summary.json")).write_text(json.dumps(batch, indent=1))
        tables(summary)
