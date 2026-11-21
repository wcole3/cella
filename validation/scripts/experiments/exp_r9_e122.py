#!/usr/bin/env python
"""E122 (Round 9, DS-063): a spread rate that follows the weather, inside the model. TEST_PLAN v3.62.

A speculative change to the library, made to see whether it would help and reverted after the runs (operator's
instruction of 2026-11-20). The cellular model's spread probability is a member's gene times a slow decay; nothing
in it follows the day's weather (the weather schedule carries wind alone). The no-model forecasters gain +0.005 to
+0.013 from the window's weather on FEDS fires (E106, E115), and the model's expected count orders a fire's days no
better than yesterday's growth does (E101).

The change (`cella_lib/src/wildfire/driver.rs`): a forcing key `rate_index` (z, log units) and a gene `rate_gain`
(g); the spread probability is multiplied by exp(g z). The example reads z per wind window from a file beside the
scenario (`SMC_RATE_INDEX`) and can make g a gene on [0, max] (`SMC_RATE_GAIN_MAX`); unset, g = 1.

z for a window: a ridge regression of the log of a day's advance (new area over the edge's length, in 125 m
cells, plus 0.5) on the day's gridMET VPD, wind speed, minimum humidity, maximum temperature and log rain, each
taken from its fire's mean, fitted on the 47 FEDS training fires; z is the fitted weather part, zero at the
training mean, clipped to +-1.5. For a training fire the fit leaves its fold out. The window's own weather is used
at every lead: a bound, as E106's.

Arms: `fixed` (g = 1), `gene` (g a gene on [0, 3]). Reference: the standing runs (no index).

Usage: python exp_r9_e122.py --build | --check | --scan [--arm A] | --promote ARM | --pack ARM | --score SET |
       --table SET        (SET: scan, test, pack)
Writes: data/scenario_variants/{feds125_t12,pack120}/<fire>/rate_own.json, results/experiments/exp122_*.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage, stats
from sklearn.linear_model import Ridge

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e94 as e94  # noqa: E402
import exp_r9_e115 as e115  # noqa: E402  (sets E104's mean and own-weather arms)

e73, e88, e95, e100, e104, c, r9 = e115.e73, e115.e88, e115.e95, e115.e100, e115.e104, e115.c, e115.r9
e76 = e100.e76

VARIANT, PACK = "feds125_t12", "pack120"
FILE = "rate_own.json"
TERMS = ("vpd", "vs", "rmin", "tmmx", "pr")
CLIP = 1.5
EPS, RIDGE = 0.5, 100.0                          # advance in 125 m cells; chosen in the check, on the mechanism
ARMS = {"fixed": {"SMC_RATE_INDEX": FILE}, "gene": {"SMC_RATE_INDEX": FILE, "SMC_RATE_GAIN_MAX": "3"}}
BATCH = {"scan": "exp122_weather_rate_scan.json", "test": "exp122_weather_rate.json",
         "pack": "exp122_weather_rate_pack.json"}
BAR_GAIN, BAR_SHARE, LEADS_ASKED = 0.003, 0.6, 2
SHOW = ("model", "rank_mean", "mean", "mean_perfect")


def fires():
    index = {f["key"]: f for f in e88.fires(VARIANT)}
    train = sorted(k for k, f in index.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"])
    test = sorted(k for k, f in index.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"])
    camp = {f["campaign_name"]: k for k, f in index.items() if f["campaign_name"]}
    return index, train, test, camp


def windows(variant, name, wx_key):
    """Per wind window of a scenario: the five weather terms of the gridMET day it opens in (None where the file
    has no such day), and the advance over the window in 125 m cells (None for a window with no observation at
    both ends)."""
    root = c.VARIANTS / variant / name
    sc, truth = (json.loads((root / f"{n}.json").read_text()) for n in ("scenario", "truth"))
    wx = json.loads((e73.DATA / "weather" / f"{wx_key}.json").read_text())
    day_of = {d: i for i, d in enumerate(wx["day"])}
    t0 = dt.datetime.fromisoformat(sc["t0_utc"].replace("Z", "+00:00"))
    g = sc["grid"]
    unit = g["cell_size_m"] / 125.0
    arrival = np.array(truth["arrival_hours"]).reshape(g["height"], g["width"])
    obs = {round(t, 6) for t in truth["observed_at"]}
    hours = [w["hours"] for w in sc["wind"]]
    out = []
    for j, h in enumerate(hours):
        i = day_of.get((t0 + dt.timedelta(hours=h - 7.0)).strftime("%Y-%m-%d"))   # a gridMET day opens at 07 UTC
        x = None if i is None else [float(wx[k][i]) for k in TERMS]
        if x is not None:
            x[-1] = float(np.log1p(x[-1]))
        adv = None
        if j + 1 < len(hours) and round(h, 6) in obs and round(hours[j + 1], 6) in obs:
            base = (arrival >= 0) & (arrival <= h + 1e-6)
            new = (arrival > h + 1e-6) & (arrival <= hours[j + 1] + 1e-6)
            rim = max(float((base & ndimage.binary_dilation(~base, e76.EIGHT)).sum()), 1.0) * unit
            adv = float(new.sum()) * unit ** 2 / rim
        out.append((x, adv))
    return out


def fit(rows):
    """rows: (fire, x, advance). Ridge regression of log(advance + EPS) on the standardised terms, both taken from
    their fire's mean. Returns (mean, sd, coefficients)."""
    x = np.array([r[1] for r in rows], float)
    mu, sd = x.mean(0), x.std(0)
    xs, y = (x - mu) / sd, np.log(np.array([r[2] for r in rows], float) + EPS)
    name = np.array([r[0] for r in rows])
    for n in set(name):
        m = name == n
        y[m] -= y[m].mean()
        xs[m] -= xs[m].mean(0)
    return mu, sd, Ridge(alpha=RIDGE, fit_intercept=False).fit(xs, y).coef_


def index_of(x, coef):
    mu, sd, beta = coef
    return None if x is None else float(np.clip(((np.array(x) - mu) / sd) @ beta, -CLIP, CLIP))


def build(write=True):
    index, train, test, camp = fires()
    wins = {k: windows(VARIANT, k, k) for k in index}
    rows = lambda keys: [(k, x, a) for k in keys for x, a in wins[k] if x is not None and a is not None]  # noqa: E731
    full = fit(rows(train))
    print("terms: " + ", ".join(TERMS))
    print("coefficients per standard deviation, all 47 training fires: " + ", ".join(f"{b:+.3f}" for b in full[2]))
    coef, held_z = {k: full for k in index}, {}
    for fold in range(5):
        held = [k for i, k in enumerate(train) if i % 5 == fold]
        part = fit(rows([k for k in train if k not in held]))
        print(f"  fold {fold}: " + ", ".join(f"{b:+.3f}" for b in part[2]))
        for k in held:
            coef[k] = part
            held_z[k] = [(index_of(x, part), a) for x, a in wins[k] if x is not None and a is not None]
    # the mechanism, out of fold: does z order a fire's days by their advance?
    rho, ratio = [], []
    for k, za in held_z.items():
        z, a = (np.array(v) for v in zip(*za))
        if len(z) >= 6 and a.std() > 0 and z.std() > 0:
            rho.append(stats.spearmanr(z, a)[0])
            lo, hi = a[z <= np.percentile(z, 33)], a[z >= np.percentile(z, 67)]
            if lo.mean() > 0:
                ratio.append(hi.mean() / lo.mean())
    allz = np.array([z for za in held_z.values() for z, _ in za])
    print(f"out of fold, {len(rho)} training fires with six days or more: rank correlation of z with the day's "
          f"advance, median {np.median(rho):+.2f} (above zero on {(np.array(rho) > 0).sum()}); advance on a fire's "
          f"top third of days by z over its bottom third, median {np.median(ratio):.2f}")
    print(f"z over the training fires' days: sd {allz.std():.2f}, 5th to 95th percentile "
          f"{np.percentile(allz, 5):+.2f} to {np.percentile(allz, 95):+.2f}, clipped "
          f"{(np.abs(allz) >= CLIP).mean():.1%}")
    if not write:
        return
    missing = 0
    for variant, names in ((VARIANT, {k: k for k in index}), (PACK, {f: camp[f] for f in e95.FIRES})):
        for name, key in names.items():
            ws = wins[key] if variant == VARIANT else windows(variant, name, key)
            z = [index_of(x, coef[key]) for x, _ in ws]
            missing += sum(v is None for v in z)
            z = [0.0 if v is None else round(v, 4) for v in z]
            (c.VARIANTS / variant / name / FILE).write_text(json.dumps(
                {"what": "E122: weather rate index per wind window (log units); the window's own gridMET day at "
                         "every lead", "terms": TERMS, "lead1": z, "lead2": z, "lead3": z}))
    print(f"wrote {FILE} for {len(index)} fires of {VARIANT} and {len(e95.FIRES)} of {PACK}; windows with no "
          f"weather day (index 0): {missing}")


def jobs(which, arm):
    _, train, test, _ = fires()
    env = {**e94.ENV, **ARMS[arm]}
    if which == "pack":
        return [(f, f"{arm}_seed{s}", {**env, "SMC_SEED": str(s)}, 32, "assim", PACK)
                for f in e95.FIRES for s in range(5)]
    return [(k, f"{arm}_seed{s}", {**env, "SMC_SEED": str(s)}, 32, "assim", VARIANT)
            for k in (train if which == "scan" else test) for s in range(5)]


def runs(which):
    return c.EXP / BATCH[which].replace(".json", "")


def rows_of(which, arm, keys):
    """Forecast rows of an arm's runs, by fire; the standing runs for `base`."""
    camp = fires()[3]
    if which == "pack":
        rep = (lambda f, s: e95.report(120, "amount", f, s)) if arm == "base" else (
            lambda f, s: runs("pack") / f"{f}_{arm}_seed{s}.json")
        return {f: [{**x, "fire": f} for x in e100.forecasts(PACK, f, camp[f], lambda s, f=f: rep(f, s))]
                for f in keys}
    rep = (lambda k, s: e100.FEDS_RUNS / f"{k}_lead3_seed{s}.json") if arm == "base" else (
        lambda k, s: runs(which) / f"{k}_{arm}_seed{s}.json")
    return {k: e100.forecasts(VARIANT, k, k, lambda s, k=k: rep(k, s)) for k in keys}


def amount_order(rows):
    """Per lead: median over fires of the rank correlation of the model's expected count with the true gain."""
    out = {}
    for lead in r9.LEADS:
        rho = []
        for v in rows.values():
            e, g = (np.array([x[k] for x in v if x["lead"] == lead]) for k in ("expected", "gain"))
            if len(e) >= e100.MIN_FORECASTS and e.std() > 0 and g.std() > 0:
                rho.append(stats.spearmanr(e, g)[0])
        out[str(lead)] = [float(np.median(rho)), len(rho)]
    return out


def score(which, arms):
    _, train, test, _ = fires()
    res = {"set": which, "arms": {}, "amount_order": {}}
    for arm in ("base", *arms):
        tr = rows_of("scan", arm, train)
        if which == "scan":
            got = {}
            for fold in range(5):
                held = [k for i, k in enumerate(train) if i % 5 == fold]
                got.update(e104.fit_score([x for k in train if k not in held for x in tr[k]],
                                          [x for k in held for x in tr[k]]))
            te = tr
        else:
            te = rows_of(which, arm, test if which == "test" else e95.FIRES)
            got = e104.fit_score([x for v in tr.values() for x in v], [x for v in te.values() for x in v])
        res["arms"][arm] = {f: {lead: by["all"] for lead, by in leads.items()} for f, leads in got.items()}
        res["amount_order"][arm] = amount_order(te)
        if arm != "base":
            reps = [json.loads(p.read_text()) for p in sorted(runs(which).glob(f"*_{arm}_seed*.json"))]
            gain = [m["rate_gain"]["Float"] for r in reps for m in r["final_genomes"] if "rate_gain" in m]
            res.setdefault("rate_gain", {})[arm] = [float(np.mean(gain)), float(np.std(gain))] if gain else None
    (c.EXP / BATCH[which].replace(".json", "_scores.json")).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    which, arms = res["set"], res["arms"]
    label = {"scan": "The 47 training fires, five-fold by fire", "test": "The fires of 2020-2021",
             "pack": "The pack's five pre-fire fires, 120 m"}[which]
    print(f"{label}. Skill over 'no growth'; tables and fits from each arm's own runs on the training fires.\n")
    clears = {}
    for arm in [a for a in arms if a != "base"]:
        print(f"Arm `{arm}` minus the standing runs, fire by fire: median (quartiles), fires above; * clears the bar\n")
        print("| Read as | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " |")
        print("|---|" + "---|" * len(r9.LEADS))
        for a in SHOW[:2]:
            cells = []
            for lead in r9.LEADS:
                ks = [k for k in arms[arm] if str(lead) in arms[arm][k] and str(lead) in arms["base"].get(k, {})]
                g = np.array([arms[arm][k][str(lead)][a] - arms["base"][k][str(lead)][a] for k in ks])
                q = np.percentile(g, [25, 50, 75])
                ok = q[1] >= BAR_GAIN and (g > 0).mean() >= BAR_SHARE
                if a == "model":
                    clears[arm] = clears.get(arm, 0) + ok
                cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()} of {len(g)}"
                             f"{' *' if ok else ''}")
            print(f"| {'the model table' if a == 'model' else 'rank under the no-model mean'} | "
                  + " | ".join(cells) + " |")
        print()
    print("Median gain over the distance table\n")
    print("| Runs | Read as | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " |")
    print("|---|---|" + "---|" * len(r9.LEADS))
    for arm in arms:
        for a in SHOW:
            if arm != "base" and a in ("mean", "mean_perfect"):
                continue
            med = lambda lead: np.median([v[str(lead)][a] - v[str(lead)]["distance"]  # noqa: E731
                                          for v in arms[arm].values() if str(lead) in v])
            cells = [f"{med(lead):+.4f}" for lead in r9.LEADS]
            print(f"| {'standing' if arm == 'base' else arm} | {a} | " + " | ".join(cells) + " |")
    print("\nThe model's expected count against the true gain, rank correlation within a fire, median (fires):")
    for arm, v in res["amount_order"].items():
        print(f"  {'standing' if arm == 'base' else arm}: " + ", ".join(f"{v[str(lead)][0]:+.3f} ({v[str(lead)][1]})"
                                                                         for lead in r9.LEADS))
    if res.get("rate_gain"):
        print("rate_gain over final members, mean and sd: " + ", ".join(
            f"{arm} {v[0]:.2f} +- {v[1]:.2f}" for arm, v in res["rate_gain"].items() if v))
    if which == "scan":
        means = {arm: np.mean([np.median([arms[arm][k][str(lead)]["model"] - arms["base"][k][str(lead)]["model"]
                                          for k in arms[arm] if str(lead) in arms[arm][k]
                                          and str(lead) in arms["base"].get(k, {})]) for lead in r9.LEADS])
                 for arm in arms if arm != "base"}
        best = max(means, key=means.get)
        print("\nPromotion: mean over leads of the median change in the model table: "
              + ", ".join(f"{a} {v:+.4f}" for a, v in means.items())
              + f" -> {'promote ' + best if means[best] > 0 else 'nothing promoted'}")
    elif which == "test":
        for arm, n in clears.items():
            print(f"\nThe gate ({arm}): the model table's change clears the bar at {n} of {len(r9.LEADS)} leads (asked "
                  f"{LEADS_ASKED}) -> {'passes' if n >= LEADS_ASKED else 'fails'}")


def check():
    """Before the plan: the index's mechanism (no model run), and the changed binary against the standing reports
    with the index off (it must reproduce them)."""
    build(write=False)
    import subprocess
    import tempfile
    _, train, _, _ = fires()
    worst = 0.0
    for k in train[:3]:
        old = json.loads((e100.FEDS_RUNS / f"{k}_lead3_seed0.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "rep.json"
            env = {**c._r5.BASE_ENV, **c._r5.forecast_env(e94.ENV), **e94.ENV, "SMC_SEED": "0"}
            import os
            subprocess.run([str(c.BIN), str(c.VARIANTS / VARIANT / k), "32", "assim", str(out)], check=True,
                           capture_output=True, env={**os.environ, **env})
            new = json.loads(out.read_text())
        for a, b in zip(old["lead"]["probability"], new["lead"]["probability"]):
            assert a["hist_cells"] == b["hist_cells"] and a["hist_burned"] == b["hist_burned"], k
            worst = max(worst, abs(a["sse"] - b["sse"]))
        assert old["final_genomes"] == new["final_genomes"], k
    print(f"index off: the changed binary reproduces the standing reports of {train[:3]} (largest difference in a "
          f"forecast's squared error {worst:.1e}; final genomes equal)")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--build", action="store_true", help="fit the index and write the rate files")
    p.add_argument("--check", action="store_true", help="the mechanism and the changed binary with the index off")
    p.add_argument("--scan", action="store_true", help="run the arms on the training fires")
    p.add_argument("--arm", choices=list(ARMS), help="with --scan: one arm only")
    p.add_argument("--promote", choices=list(ARMS), help="run an arm on the fires of 2020-2021")
    p.add_argument("--pack", choices=list(ARMS), help="run an arm on the pack at 120 m")
    p.add_argument("--score", choices=list(BATCH), help="score a set from the reports on disk")
    p.add_argument("--arms", default="fixed,gene", help="with --score: the arms to read")
    p.add_argument("--table", choices=list(BATCH), help="rebuild a set's tables")
    args = p.parse_args()
    if args.build:
        build()
    elif args.check:
        check()
    elif args.scan:
        js = [j for arm in ([args.arm] if args.arm else ARMS) for j in jobs("scan", arm)]
        c.dry_run(js, BATCH["scan"]) if args.dry_run else c.run_all(js, BATCH["scan"], workers=args.workers)
    elif args.promote or args.pack:
        which, arm = ("test", args.promote) if args.promote else ("pack", args.pack)
        js = jobs(which, arm)
        c.dry_run(js, BATCH[which]) if args.dry_run else c.run_all(js, BATCH[which], workers=args.workers)
    elif args.score:
        tables(score(args.score, args.arms.split(",")))
    elif args.table:
        tables(json.loads((c.EXP / BATCH[args.table].replace(".json", "_scores.json")).read_text()))
