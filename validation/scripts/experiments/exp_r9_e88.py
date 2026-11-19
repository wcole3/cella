#!/usr/bin/env python
"""E88 (Round 9, DS-045): the model on the hundred fires. TEST_PLAN v3.26.

E76: on the campaign's six fires a table that reads distance and the
model's probability beats the distance table on every fire, lead and
seed. E84 to E87: on the hundred FEDS fires nothing else adds to
distance, from the perimeters or the ground. The two are on different
fires. This runs the model on the pre-fire FEDS fires
(`scripts/convert_feds_fires.py`: 125 m grids, LANDFIRE 2016 fuel groups,
gridMET daily wind, night pass to night pass) and asks the question of
E84 to E87 of it, on the same test fires and with the same gate.

Runs: every pre-fire fire of 2017-2021 (the five pre-fire campaign fires
among them, under their FEDS keys), default forecast mode named (`fresh`,
`recent`), 32 members, `SMC_LEAD=3`, seeds 0-4.

From each run's `lead.probability` block (cells outside the issuing
perimeter by distance from the live rim and by the model's probability,
and how many burned), tables are counted on the fires of 2017-2019 and
scored on the fires of 2020-2021, one to three observations ahead, all by
whether the fire grew the day before the forecast:

  distance                    share burned by distance (the reference; E83's table at the binary's distances)
  distance x probability      by distance and the model's probability bin (primary; a bin with under 200
                              training cells takes the distance table's value)
  probability                 by the model's probability bin alone (the model recalibrated)
  the model's map as issued   no table

Score: Brier skill against "no growth" per test fire (fires with at least five forecasts), mean over seeds.

`--pilot` (before the plan): the five campaign fires at 12 and at 50 ticks a day, two seeds, with a binary given
by `--bin`; prints which setting the plan's rule picks.

Usage: python exp_r9_e88.py [--dry-run] [--table] [--workers N] | --pilot --bin PATH
Writes: results/experiments/exp88_model_hundred/ , exp88_model_hundred.json
"""
import json
import os
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp88_model_hundred.json"
VARIANT = "feds125_t12"            # set by the pilot's rule; see the plan
SEEDS = (0, 1, 2, 3, 4)
TRAIN_YEARS = (2017, 2018, 2019)
MIN_CELLS = 200
MIN_FORECASTS = 5
GATE_SHARE, GATE_GAIN = 0.6, 0.01
GROWS_KM2 = e73.GROWS * 0.125 ** 2
PRIORS = {"feds125_t50": Path(__file__).resolve().parent / "priors" / "feds125_t50.json"}
ENV = {**r5.REBUILT_ENV, "SMC_LEAD": "3"}


def fires(variant):
    return json.loads((c.VARIANTS / variant / "index.json").read_text())["fires"]


def env_for(variant, seed):
    env = {**ENV, "SMC_SEED": str(seed)}
    if variant in PRIORS:
        env["SMC_PRIOR"] = str(PRIORS[variant])
    return env


def jobs():
    return [(f["key"], f"lead3_seed{seed}", env_for(VARIANT, seed), 32, "assim", VARIANT)
            for f in fires(VARIANT) for seed in SEEDS]


def states(variant, key):
    """Per issuing observation hour: 0 at the first, 1 after a day without growth, 2 after a day with."""
    root = c.VARIANTS / variant / key
    truth = json.loads((root / "truth.json").read_text())
    cell = json.loads((root / "scenario.json").read_text())["grid"]["cell_size_m"]
    arrival = np.array(truth["arrival_hours"])
    obs = truth["observed_at"]
    area = [((arrival >= 0) & (arrival <= t)).sum() * cell * cell / 1e6 for t in obs]
    return {obs[k]: 0 if k == 0 else 1 + int(area[k] - area[k - 1] >= GROWS_KM2) for k in range(len(obs))}


def load(path, variant, key):
    """[lead][state] -> (cells, burned) by distance row and probability column, summed over the fire's forecasts;
    plus per lead the forecasts, the cells that burned and the raw map's squared error."""
    rep = json.loads(Path(path).read_text())
    assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent" and rep["scenario_format"] == 3, path
    st = states(variant, key)
    hist = {lead: [None, None, None] for lead in r9.LEADS}
    raw = {lead: [0, 0.0, 0.0] for lead in r9.LEADS}
    for p in rep["lead"]["probability"]:
        n, b = np.array(p["hist_cells"], float), np.array(p["hist_burned"], float)
        s = st[p["issued_hours"]]
        cur = hist[p["lead"]][s]
        hist[p["lead"]][s] = (n, b) if cur is None else (cur[0] + n, cur[1] + b)
        r = raw[p["lead"]]
        r[0] += 1
        r[1] += p["burned"]
        r[2] += p["sse"]
    return hist, raw


def sse(n, b, p):
    return float((b * (1 - p) ** 2 + (n - b) * p ** 2).sum())


def score(data, train, test):
    """`data[key]` = per seed (hist, raw). Tables from the training fires (all seeds), skills on the test fires
    (mean over seeds). Returns {key: {lead: {forecaster: skill}}}."""
    share = lambda b, n: np.where(n > 0, b / np.maximum(n, 1), 0.0)  # noqa: E731
    out = {k: {} for k in test}
    for lead in r9.LEADS:
        tabs = []
        for s in range(3):
            parts = [h[lead][s] for k in train for h, _ in data[k] if h[lead][s] is not None]
            n, b = sum(p[0] for p in parts), sum(p[1] for p in parts)
            tabs.append((n, b))
        # the first-day table pools every day, as E83
        n0, b0 = sum(t[0] for t in tabs), sum(t[1] for t in tabs)
        tabs[0] = (n0, b0)
        table = []
        for n, b in tabs:
            dist = share(b.sum(1), n.sum(1))[:, None] * np.ones_like(n)
            prob = share(b.sum(0), n.sum(0))[None, :] * np.ones_like(n)
            both = np.where(n >= MIN_CELLS, share(b, n), dist)
            table.append({"distance": dist, "probability": prob, "both": both})
        for k in test:
            per_seed = []
            for h, raw in data[k]:
                if raw[lead][0] < MIN_FORECASTS or raw[lead][1] <= 0:
                    continue
                e = {name: 0.0 for name in ("distance", "probability", "both")}
                for s in range(3):
                    if h[lead][s] is None:
                        continue
                    for name in e:
                        e[name] += sse(*h[lead][s], table[s][name])
                burned = raw[lead][1]
                per_seed.append({**{name: 1 - v / burned for name, v in e.items()}, "raw": 1 - raw[lead][2] / burned})
            if per_seed:
                out[k][lead] = {name: statistics.mean(p[name] for p in per_seed) for name in per_seed[0]}
    return out


def summarise():
    index = {f["key"]: f for f in fires(VARIANT)}
    d = c.EXP / OUT.replace(".json", "")
    data = {k: [load(d / f"{k}_lead3_seed{s}.json", VARIANT, k) for s in SEEDS] for k in index}
    train = [k for k, f in index.items() if f["year"] in TRAIN_YEARS and not f["campaign_name"]]
    test = [k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"]]
    campaign = [k for k, f in index.items() if f["campaign_name"]]
    res = {"variant": VARIANT, "train_fires": len(train), "test": score(data, train, test),
           "campaign": score(data, train, campaign), "names": {k: index[k]["campaign_name"] for k in campaign}}
    res["test"] = {k: {str(lead): v for lead, v in by.items()} for k, by in res["test"].items()}
    res["campaign"] = {k: {str(lead): v for lead, v in by.items()} for k, by in res["campaign"].items()}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


LABEL = (("distance", "Distance table (reference)"), ("both", "Distance x the model's probability (primary)"),
         ("probability", "The model's probability, recalibrated"), ("raw", "The model's map as issued"))


def tables(res):
    print(f"\nTables counted on {res['train_fires']} fires of 2017-2019, scored on the fires of 2020-2021. Brier "
          "skill against \"no growth\"\n")
    print("| Lead | Forecaster | Fires | Median skill (quartiles) | Above the reference on | Median gain (quartiles) "
          "| Fires above zero | Gate |")
    print("|---|---|---|---|---|---|---|---|")
    for lead in r9.LEADS:
        rows = [v[str(lead)] for v in res["test"].values() if str(lead) in v]
        ref = np.array([r["distance"] for r in rows])
        for name, label in LABEL:
            x = np.array([r[name] for r in rows])
            q = np.percentile(x, [25, 50, 75])
            if name == "distance":
                print(f"| {lead} | {label} | {len(x)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | | | {(x > 0).sum()} | |")
                continue
            g = np.percentile(x - ref, [25, 50, 75])
            ok = ((x - ref) > 0).mean() >= GATE_SHARE and g[1] >= GATE_GAIN
            gate = ("passes" if ok else "fails") if (name == "both" and lead == 1) else ""
            print(f"| {lead} | {label} | {len(x)} | {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}) | {((x - ref) > 0).sum()} "
                  f"of {len(x)} | {g[1]:+.4f} ({g[0]:+.4f} to {g[2]:+.4f}) | {(x > 0).sum()} | {gate} |")
    print("\nThe five pre-fire campaign fires at 125 m (tables from the same training fires; not in the test set), "
          "one observation ahead\n")
    print("| Fire | Distance table | Distance x the model's probability | Gain | The model's map as issued |")
    print("|---|---|---|---|---|")
    for k, by in res["campaign"].items():
        v = by.get("1")
        if v:
            print(f"| {res['names'][k].split('_')[0]} | {v['distance']:+.3f} | {v['both']:+.3f} "
                  f"| {v['both'] - v['distance']:+.3f} | {v['raw']:+.3f} |")


def pilot(binary):
    """Before the plan: which tick setting? The five campaign fires at 125 m, two seeds each, both settings; the
    tables counted leave-one-fire-out among the five. The rule (fixed in the plan before this was run on anything
    but Bear): the setting with the higher mean gain of distance x probability over distance at one observation
    ahead; 12 ticks a day unless 50 is ahead by more than 0.005."""
    out = c.EXP / "exp88_pilot"
    work = []
    for variant in ("feds125_t12", "feds125_t50"):
        for f in fires(variant):
            if not f["campaign_name"]:
                continue
            for seed in (0, 1):
                rep = out / variant / f"{f['key']}_lead3_seed{seed}.json"
                if not rep.exists():
                    work.append((variant, f["key"], seed, rep))

    def one(job):
        variant, key, seed, rep = job
        rep.parent.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, **r5.BASE_ENV, **env_for(variant, seed), "RAYON_NUM_THREADS": "2"}
        subprocess.run([*c.NICE_PREFIX, str(binary), str(c.VARIANTS / variant / key), "32", "assim", str(rep)],
                       check=True, capture_output=True, env=env)
        print(f"  {variant} {key} seed {seed}", flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, work))
    gains = {}
    for variant in ("feds125_t12", "feds125_t50"):
        keys = [f["key"] for f in fires(variant) if f["campaign_name"]]
        data = {k: [load(out / variant / f"{k}_lead3_seed{s}.json", variant, k) for s in (0, 1)] for k in keys}
        g = []
        for k in keys:
            s = score(data, [x for x in keys if x != k], [k])[k].get(1)
            if s:
                g.append(s["both"] - s["distance"])
        gains[variant] = statistics.mean(g)
        print(f"{variant}: mean gain at one observation ahead over {len(g)} fires {gains[variant]:+.4f} "
              f"(per fire: {', '.join(f'{x:+.3f}' for x in g)})")
    pick = "feds125_t50" if gains["feds125_t50"] > gains["feds125_t12"] + 0.005 else "feds125_t12"
    print(f"the rule picks {pick}")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    p.add_argument("--pilot", action="store_true", help="the tick-setting pilot on the campaign fires")
    p.add_argument("--bin", help="binary for --pilot")
    args = p.parse_args()
    if args.pilot:
        pilot(Path(args.bin))
    elif args.dry_run:
        c.dry_run(jobs(), OUT)
    else:
        if not args.table:
            c.run_all(jobs(), OUT, workers=args.workers)
        tables(summarise())
