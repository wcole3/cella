#!/usr/bin/env python
"""E72 (Round 9, DS-018): the no-model forecasters on a hundred fires they
have never seen. TEST_PLAN v3.9.

Everything Round 9 concluded about forecasters with no model in them
rests on six fires. Here the same forecasters run on about a hundred
large western-US fires from the FEDS archive (2016-2021,
`scripts/fetch_feds_fires.py`), none of which any earlier experiment
touched: perimeters every 12 hours on a 125 m grid, on the real clock of
the satellite passes. No fuel map and no barriers: rings grow by
straight-line distance.

A forecast is issued at every step from that step's perimeter and
scored 2, 4 and 6 steps later (one, two and three days) on everything
that burned since, as `lead.rs` scores the six fires: tolerant F1 at
375 m (3 cells) and strict IoU on the new fire, pooled over a fire's
forecasts; cumulative IoU as a mean.

Forecasters (shape on area):
  no growth        the issuing perimeter, unchanged
  ring             grown evenly from the whole perimeter
  rim              grown evenly from the edge that burned in the last two steps (one day)
  rim12            the same, the edge of the last step only (12 hours)
on  observed       the observed area at the scored time (a ceiling, not a forecast)
    yesterday      the issuing area plus the last day's growth rate times the hours ahead

A forecast issued before the fire has two earlier steps has no day of
growth to carry; such issues are skipped for every forecaster. Issues
whose target has fewer than 50 new cells (0.8 km2) are skipped too.
When the satellite saw nothing new at the issuing step, "the edge that
burned in the last two steps" is counted back from the last step the fire
did grow at (the six-fire rim's fall-back).

Per fire: each forecaster's pooled score at each lead. Across fires:
the median, the quartiles, and how many fires one forecaster beats
another on by more than 0.05.

Usage: python exp_r9_e72.py [--limit N] [--table]
Writes: results/experiments/exp72_feds_fires.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r8_common as c  # noqa: E402

OUT = "exp72_feds_fires.json"
DATA = c.VAL / "data" / "feds_fires"
LEADS = (2, 4, 6)             # steps: one, two and three days
TOL_CELLS, MIN_TARGET = 3.0, 50
SHAPES = ("ring", "rim", "rim12")
AREAS = ("observed", "yesterday")
GATE = 0.05


def within(mask, tol):
    return ndimage.distance_transform_edt(~mask) <= tol if mask.any() else np.zeros_like(mask)


def grow(base, seed, n_new):
    """`base` plus the `n_new` cells outside it nearest to `seed` (straight line, cell centres)."""
    if n_new <= 0:
        return base.copy()
    dist = ndimage.distance_transform_edt(~seed)
    outside = np.where(base, np.inf, dist).ravel()
    n_new = min(n_new, int(np.isfinite(outside).sum()))
    out = base.ravel().copy()
    out[np.argpartition(outside, n_new - 1)[:n_new]] = True
    return out.reshape(base.shape)


def counts(base, obs, forecast):
    target, fg = obs & ~base, forecast & ~base
    near_t, near_f = within(target, TOL_CELLS), within(fg, TOL_CELLS)
    inter, union = (forecast & obs).sum(), (forecast | obs).sum()
    return {"obs": int(target.sum()), "fc": int(fg.sum()), "hit": int((fg & target).sum()),
            "fc_near": int((fg & near_t).sum()), "obs_near": int((target & near_f).sum()),
            "cum_iou": float(inter / union) if union else 1.0}


def pool(rows):
    tot = lambda k: sum(r[k] for r in rows)  # noqa: E731
    obs, fc, hit = tot("obs"), tot("fc"), tot("hit")
    p = tot("fc_near") / fc if fc else None
    r = tot("obs_near") / obs if obs else None
    f1 = None if p is None or r is None else (2 * p * r / (p + r) if p + r > 0 else 0.0)
    return {"f1": f1, "iou": hit / (obs + fc - hit) if obs + fc - hit else None, "precision": p, "recall": r,
            "growth_ratio": fc / obs if obs else None, "cum_iou": float(np.mean([x["cum_iou"] for x in rows])),
            "windows": len(rows)}


def run_fire(path, clean=False):
    """`clean` (added after the run, E72's question 1): only forecasts whose last day and whole target period had
    new detections at every step, issued when the fire is one polygon."""
    z = np.load(path, allow_pickle=False)
    arrival, hours = z["arrival_step"], z["step_hours"].astype(float)
    seen, parts = z["step_newpixels"] > 0, z["step_nparts"]
    n = len(hours)
    area = np.array([(arrival >= 0) & (arrival <= s) for s in range(n)]).reshape(n, -1).sum(1)
    eight = np.ones((3, 3), bool)
    rows = {(shape, a, lead): [] for shape in SHAPES for a in AREAS for lead in LEADS}
    rows.update({("none", "", lead): [] for lead in LEADS})
    for s in range(2, n - min(LEADS)):
        base = (arrival >= 0) & (arrival <= s)
        if not base.any():
            continue
        if clean and not (seen[s] and seen[s - 1] and parts[s] <= 1):
            continue
        edge = base & ndimage.binary_dilation(~base, eight)
        # The edge that moved: counted back from the last step the fire grew at (this one, unless the
        # satellite saw nothing new), as the six-fire rim falls back to the last cells that grew.
        last = int(arrival[base].max())
        day, half = base & (arrival >= last - 1), base & (arrival == last)
        seeds = {"ring": edge, "rim": edge & day if (edge & day).any() else edge,
                 "rim12": edge & half if (edge & half).any() else edge}
        rate = (area[s] - area[s - 2]) / (hours[s] - hours[s - 2])   # cells an hour over the last day
        for lead in LEADS:
            if s + lead >= n:
                continue
            obs = (arrival >= 0) & (arrival <= s + lead)
            if (obs & ~base).sum() < MIN_TARGET:
                continue
            if clean and not seen[s + 1:s + lead + 1].all():
                continue
            targets = {"observed": int(area[s + lead] - area[s]),
                       "yesterday": int(round(rate * (hours[s + lead] - hours[s])))}
            rows[("none", "", lead)].append(counts(base, obs, base))
            for shape in SHAPES:
                for a in AREAS:
                    rows[(shape, a, lead)].append(counts(base, obs, grow(base, seeds[shape], targets[a])))
    out = {}
    for (shape, a, lead), r in rows.items():
        if r:
            out[f"{shape}{'_' + a if a else ''}@{lead}"] = pool(r)
    return out


def run(limit, clean=False):
    index = json.loads((DATA / "index.json").read_text())
    fires = [f for f in index["fires"] if f.get("sampled") or f.get("campaign_fire")]
    res = {}
    for f in fires[:limit] if limit else fires:
        key = f["key"]
        scores = run_fire(DATA / f["file"], clean)
        res[key] = {"campaign_fire": bool(f.get("campaign_fire")), "campaign_name": f.get("campaign_name"),
                    "year": f["year"], "area_km2": f["final_km2"], "scores": scores}
        one = scores.get("rim_yesterday@2")
        print(f"{key:14s} {f['final_km2']:8.0f} km2  forecasts scored at one day: {one['windows'] if one else 0}",
              flush=True)
    (c.EXP / (OUT.replace(".json", "_clean.json") if clean else OUT)).write_text(json.dumps(res, indent=1))
    return res


def quartiles(vals):
    return np.percentile(vals, [25, 50, 75]) if len(vals) else (float("nan"),) * 3


def tables(res):
    # A fire needs at least five forecasts at one day to be counted (all have in the full run).
    enough = lambda v: v["scores"].get("rim_yesterday@2", {}).get("windows", 0) >= 5  # noqa: E731
    new = {k: v for k, v in res.items() if not v["campaign_fire"] and enough(v)}
    old = {k: v for k, v in res.items() if v["campaign_fire"] and enough(v)}
    names = [("none", "No growth")] + [(f"{s}_{a}", f"{t}, {u}") for a, u in (("yesterday", "on yesterday's growth"),
                                                                             ("observed", "handed the observed area"))
                                      for s, t in (("ring", "Plain ring"), ("rim", "Rim ring, one-day edge"),
                                                   ("rim12", "Rim ring, 12-hour edge"))]
    for key, title in (("f1", "Tolerant F1 (375 m) on fire since the forecast was issued"),
                       ("iou", "Strict IoU on fire since the forecast was issued"),
                       ("cum_iou", "Cumulative IoU")):
        print(f"\n{title}: median over {len(new)} fires no experiment has touched (lower and upper quartile in "
              "brackets), each fire's score pooled over its forecasts\n")
        print("| Forecaster | One day ahead | Two days | Three days |")
        print("|---|---|---|---|")
        for name, label in names:
            if key != "cum_iou" and name == "none":
                continue
            cells = []
            for lead in LEADS:
                vals = [v["scores"][f"{name}@{lead}"][key] for v in new.values()
                        if f"{name}@{lead}" in v["scores"] and v["scores"][f"{name}@{lead}"][key] is not None]
                q = quartiles(vals)
                cells.append(f"{q[1]:.3f} ({q[0]:.3f}–{q[2]:.3f}; {len(vals)} fires)")
            print(f"| {label} | " + " | ".join(cells) + " |")
    print(f"\nFire by fire, tolerant F1: on how many of the new fires the first forecaster is more than {GATE} above "
          "the second, within it, or more than that below\n")
    print("| Comparison | Lead | Above | Within | Below | Median difference |")
    print("|---|---|---|---|---|---|")
    pairs = [("rim_yesterday", "ring_yesterday", "Rim ring against plain ring, both on yesterday's growth (the gate)"),
             ("rim_observed", "ring_observed", "Rim ring against plain ring, both handed the observed area"),
             ("rim12_yesterday", "rim_yesterday", "12-hour edge against one-day edge, on yesterday's growth"),
             ("rim_observed", "rim_yesterday", "What not knowing the area costs the rim ring")]
    for a, b, label in pairs:
        for lead in LEADS:
            d = [v["scores"][f"{a}@{lead}"]["f1"] - v["scores"][f"{b}@{lead}"]["f1"] for v in new.values()
                 if f"{a}@{lead}" in v["scores"] and v["scores"][f"{a}@{lead}"]["f1"] is not None
                 and v["scores"][f"{b}@{lead}"]["f1"] is not None]
            d = np.array(d)
            print(f"| {label} | {lead // 2} d | {(d > GATE).sum()} | {(np.abs(d) <= GATE).sum()} | {(d < -GATE).sum()} "
                  f"| {np.median(d):+.3f} |")
    print("\nHow much: forecast growth over observed growth for \"the same as yesterday\", summed over a fire's "
          "forecasts (1 = the right amount): median and quartiles over the new fires\n")
    print("| One day ahead | Two days | Three days |")
    print("|---|---|---|")
    cells = []
    for lead in LEADS:
        vals = [v["scores"][f"rim_yesterday@{lead}"]["growth_ratio"] for v in new.values()
                if f"rim_yesterday@{lead}" in v["scores"] and v["scores"][f"rim_yesterday@{lead}"]["growth_ratio"]]
        q = quartiles(vals)
        cells.append(f"{q[1]:.2f} ({q[0]:.2f}–{q[2]:.2f})")
    print("| " + " | ".join(cells) + " |")
    if old:
        print("\nThe six campaign fires as FEDS draws them (not counted above): tolerant F1, one day ahead\n")
        print("| FEDS fire | Area, km2 | Plain ring, yesterday's growth | Rim ring, yesterday's growth "
              "| Rim ring, handed the area |")
        print("|---|---|---|---|---|")
        for k, v in old.items():
            s = v["scores"]
            cell = lambda n: f"{s[n]['f1']:.3f}" if n in s and s[n]["f1"] is not None else "n/a"  # noqa: E731
            print(f"| {v.get('campaign_name') or k} | {v['area_km2']:.0f} | {cell('ring_yesterday@2')} | {cell('rim_yesterday@2')} "
                  f"| {cell('rim_observed@2')} |")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--limit", type=int, default=0, help="only the first N fires (a check, not a result)")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the results on disk")
    p.add_argument("--clean", action="store_true",
                   help="post hoc: only forecasts with detections at every step of the last day and the target "
                        "period, issued from a single polygon")
    args = p.parse_args()
    name = OUT.replace(".json", "_clean.json") if args.clean else OUT
    tables(json.loads((c.EXP / name).read_text()) if args.table else run(args.limit, args.clean))
