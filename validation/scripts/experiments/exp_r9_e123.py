#!/usr/bin/env python
"""E123 (Round 9, DS-063): the stalled edge relit with a small probability. TEST_PLAN v3.63.

The second speculative change to the library. Under the default seeding ("recent rim") a rebuilt member's fire is
lit only on the part of the observed edge that moved since the last observation; the rest is burnt out and can
never spread. In FEDS's record of the 47 training fires a quarter of a window's new cells are nearer that stalled
edge than the moving one, and a cell beside it burns in the next window 0.065 of the time (0.48 beside the moving
edge; `diag_r9_old_rim.py`). In the standing runs half of the cells that burn had a forecast probability of
exactly zero.

The change (`cella_lib/src/wildfire/driver.rs`): `old_rim_light` (q) and `old_rim_block` (b cells). The stalled
rim is cut into b x b blocks; each block stays lit with probability q, drawn per member. q = 0 is the standing
behaviour, to the last digit.

Arms: `b8_q10` (b = 8, q = 0.10), `b8_q25` (b = 8, q = 0.25), `b1_q05` (cell by cell, q = 0.05).

The runner is shared with E124 (`exp_r9_e124.py` sets `CFG`).

Usage: python exp_r9_e123.py --scan [--arm A] | --promote ARM | --pack ARM | --score SET | --table SET
Writes: results/experiments/exp123_*.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e122 as e122  # noqa: E402

e94, e95, e100, e104, c, r9 = e122.e94, e122.e95, e122.e100, e122.e104, e122.c, e122.r9
VARIANT, PACK = e122.VARIANT, e122.PACK
CFG = {"stem": "exp123_old_rim",
       "arms": {"b8_q10": {"SMC_OLD_RIM_LIGHT": "0.10", "SMC_OLD_RIM_BLOCK": "8"},
                "b8_q25": {"SMC_OLD_RIM_LIGHT": "0.25", "SMC_OLD_RIM_BLOCK": "8"},
                "b1_q05": {"SMC_OLD_RIM_LIGHT": "0.05", "SMC_OLD_RIM_BLOCK": "1"}}}
SETS = ("scan", "test", "pack")
RAW_GAIN, TABLE_FLOOR, BAR_SHARE, LEADS_ASKED = 0.02, -0.003, 0.6, 2


def batch(which):
    return f"{CFG['stem']}_{which}.json"


def runs(which):
    return c.EXP / batch(which).replace(".json", "")


def jobs(which, arm):
    _, train, test, _ = e122.fires()
    env = {**e94.ENV, **CFG["arms"][arm]}
    variant, keys = (PACK, e95.FIRES) if which == "pack" else (VARIANT, train if which == "scan" else test)
    return [(k, f"{arm}_seed{s}", {**env, "SMC_SEED": str(s)}, 32, "assim", variant) for k in keys for s in range(5)]


def report(which, arm, key, seed):
    """Path of a run's report; `base` is the standing runs. A set's arm falls back to the scan's runs for the
    training fires (the tables of the test and pack sets are made from them)."""
    if arm == "base":
        if which == "pack":
            return e95.report(120, "amount", key, seed)
        return e100.FEDS_RUNS / f"{key}_lead3_seed{seed}.json"
    return runs(which) / f"{key}_{arm}_seed{seed}.json"


def rows_of(which, arm, keys):
    camp = e122.fires()[3]
    if which == "pack":
        return {f: [{**x, "fire": f}
                    for x in e100.forecasts(PACK, f, camp[f], lambda s, f=f: report(which, arm, f, s))] for f in keys}
    return {k: e100.forecasts(VARIANT, k, k, lambda s, k=k: report(which, arm, k, s)) for k in keys}


def raw(which, arm, keys):
    """Per fire and lead, from the reports as issued: Brier skill of the model's own map over 'no growth', the
    share of burned cells it gave exactly zero, and the burn share of the cells it gave over 0.9."""
    out = {}
    for k in keys:
        acc = {lead: np.zeros(5) for lead in r9.LEADS}
        for s in range(5):
            for p in json.loads(Path(report(which, arm, k, s)).read_text())["lead"]["probability"]:
                n, b = np.array(p["hist_cells"], float).sum(0), np.array(p["hist_burned"], float).sum(0)
                acc[p["lead"]] += [p["sse"], p["burned"], b[0], n[-1], b[-1]]
        out[k] = {str(lead): {"skill": 1 - a[0] / a[1], "zero": a[2] / a[1], "top": a[4] / a[3] if a[3] else None}
                  for lead, a in acc.items() if a[1] > 0}
    return out


def score(which, arms):
    _, train, test, _ = e122.fires()
    keys = {"scan": train, "test": test, "pack": e95.FIRES}[which]
    res = {"set": which, "arms": {}, "raw": {}, "amount_order": {}}
    for arm in ("base", *arms):
        tr = rows_of("scan", arm, train)
        if which == "scan":
            got, te = {}, tr
            for fold in range(5):
                held = [k for i, k in enumerate(train) if i % 5 == fold]
                got.update(e104.fit_score([x for k in train if k not in held for x in tr[k]],
                                          [x for k in held for x in tr[k]]))
        else:
            te = rows_of(which, arm, keys)
            got = e104.fit_score([x for v in tr.values() for x in v], [x for v in te.values() for x in v])
        res["arms"][arm] = {f: {lead: by["all"] for lead, by in leads.items()} for f, leads in got.items()}
        res["raw"][arm] = raw(which, arm, keys)
        res["amount_order"][arm] = e122.amount_order(te)
    (c.EXP / batch(which).replace(".json", "_scores.json")).write_text(json.dumps(res, indent=1))
    return res


def paired(a, b, lead, field):
    ks = [k for k in a if str(lead) in a[k] and str(lead) in b.get(k, {})]
    return np.array([a[k][str(lead)][field] - b[k][str(lead)][field] for k in ks])


def tables(res):
    which, arms, rw = res["set"], res["arms"], res["raw"]
    label = {"scan": "The 47 training fires (tables five-fold by fire)", "test": "The fires of 2020-2021",
             "pack": "The pack's five pre-fire fires, 120 m"}[which]
    print(f"{label}.\n")
    print("Each arm minus the standing runs, fire by fire: median, fires above zero of those read; * clears the bar\n")
    print("| Arm | Read as | " + " | ".join(f"{lead} day(s)" for lead in r9.LEADS) + " |")
    print("|---|---|" + "---|" * len(r9.LEADS))
    verdict = {}
    for arm in [a for a in arms if a != "base"]:
        ok_raw = ok_table = 0
        for what, a, b, field in (("the map as issued", rw[arm], rw["base"], "skill"),
                                  ("the model table", arms[arm], arms["base"], "model"),
                                  ("rank under the no-model mean", arms[arm], arms["base"], "rank_mean")):
            cells = []
            for lead in r9.LEADS:
                g = paired(a, b, lead, field)
                med, up = np.median(g), (g > 0).sum()
                star = ""
                if field == "skill" and med >= RAW_GAIN and up / len(g) >= BAR_SHARE:
                    ok_raw, star = ok_raw + 1, " *"
                if field == "model":
                    ok_table += med >= TABLE_FLOOR
                cells.append(f"{med:+.4f}, {up} of {len(g)}{star}")
            print(f"| {arm} | {what} | " + " | ".join(cells) + " |")
        verdict[arm] = (ok_raw, ok_table)
    print("\nLevels: median over fires\n")
    print("| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | "
          "Model table over the distance table | Expected count against true gain (rank correlation) |")
    print("|---|---|---|---|---|---|")
    for arm in arms:
        med = lambda src, f: ", ".join(  # noqa: E731
            f"{np.median([f(v[str(ld)]) for v in src.values() if str(ld) in v]):+.3f}" for ld in r9.LEADS)
        cell = lambda f: med({k: {ld: x for ld, x in v.items() if x[f] is not None}  # noqa: E731
                              for k, v in rw[arm].items()}, lambda x: x[f])
        tab = med(arms[arm], lambda x: x["model"] - x["distance"])
        order = ", ".join(f"{res['amount_order'][arm][str(ld)][0]:+.3f}" for ld in r9.LEADS)
        print(f"| {'standing' if arm == 'base' else arm} | {cell('skill')} | {cell('zero')} | {cell('top')} | {tab} | "
              f"{order} |")
    if which == "scan":
        means = {arm: float(np.mean([np.median(paired(rw[arm], rw["base"], lead, "skill")) for lead in r9.LEADS]))
                 for arm in arms if arm != "base"}
        best = max(means, key=means.get)
        print("\nPromotion: mean over leads of the median change in the map as issued: "
              + ", ".join(f"{a} {v:+.4f}" for a, v in means.items())
              + f" -> {'promote ' + best if means[best] > 0 else 'nothing promoted'}")
    elif which == "test":
        for arm, (ok_raw, ok_table) in verdict.items():
            passed = ok_raw >= LEADS_ASKED and ok_table == len(r9.LEADS)
            print(f"\nThe gate ({arm}): the map as issued clears the bar at {ok_raw} of {len(r9.LEADS)} leads (asked "
                  f"{LEADS_ASKED}); the model table is no more than {-TABLE_FLOOR} lower at {ok_table} of "
                  f"{len(r9.LEADS)} (asked all) -> {'passes' if passed else 'fails'}")


def main(doc):
    p = c.arg_parser(doc)
    p.add_argument("--scan", action="store_true", help="run the arms on the training fires")
    p.add_argument("--arm", choices=list(CFG["arms"]), help="with --scan: one arm only")
    p.add_argument("--promote", choices=list(CFG["arms"]), help="run an arm on the fires of 2020-2021")
    p.add_argument("--pack", choices=list(CFG["arms"]), help="run an arm on the pack at 120 m")
    p.add_argument("--score", choices=SETS, help="score a set from the reports on disk")
    p.add_argument("--arms", default=",".join(CFG["arms"]), help="with --score: the arms to read")
    p.add_argument("--table", choices=SETS, help="rebuild a set's tables")
    args = p.parse_args()
    which = "scan" if args.scan else "test" if args.promote else "pack" if args.pack else None
    if which:
        picked = [args.arm] if args.arm else list(CFG["arms"]) if args.scan else [args.promote or args.pack]
        js = [j for arm in picked for j in jobs(which, arm)]
        c.dry_run(js, batch(which)) if args.dry_run else c.run_all(js, batch(which), workers=args.workers)
    elif args.score:
        tables(score(args.score, args.arms.split(",")))
    elif args.table:
        tables(json.loads((c.EXP / batch(args.table).replace(".json", "_scores.json")).read_text()))


if __name__ == "__main__":
    main(__doc__)
