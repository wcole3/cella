#!/usr/bin/env python
"""E114 (Round 9, DS-060): the spread model against the second record. TEST_PLAN v3.54.

E113: a model started at FEDS's edge cannot be scored on the flown edge. Here the model is started from, and
corrected by, the second record itself: variant `second125_t12` (`convert_feds_fires_second_truth.py`), the FEDS
scenarios with only the truth changed (filed perimeters for 2017-2019, infrared flights for 2020-2021; one
observation per night with a record, on the FEDS variant's clock).

Runs: every scenario of the variant, seeds 0-4, 32 members, `SMC_LEAD=3`, the settings of the standing FEDS runs
(`exp90_confirm_amount_floor_b3`: amount weights, prior floor 0.02, sharpness 3).

Read with E105's pipeline (`exp_r9_e104.fit_score` with the mean): tables and class fits from the non-campaign
fires of 2017-2019 in this variant, scored on the non-campaign fires of 2020-2021 in it. Only forecasts on regular
days are read: the window ends exactly `lead` days after the issue, and the observation before the issue is one
day before it (yesterday's share needs it). Beside it, the standing FEDS runs of the same test fires on the same
issue nights and windows, with the standing FEDS tables.

Usage: python exp_r9_e114.py [--dry-run] [--workers N] | --check | --score | --table
Writes: results/experiments/exp114_second_truth/ (reports), exp114_second_truth.json (batch rows),
        exp114_second_truth_scores.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e92 as e92  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e104 as e104  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

VARIANT = "second125_t12"
BATCH, OUT = "exp114_second_truth.json", "exp114_second_truth_scores.json"
RUNS = c.EXP / "exp114_second_truth"
ENV = {**e88.ENV, **e92.ARMS["amount_floor_b3"]}
e104.MEAN = True
e104.ARMS = (*e104.ARMS, "mean", "rank_mean")
SHOW = ("model", "amount", "yesterday", "mean", "rank_mean")
NAME = {"model": "The model's table", "amount": "Amount forecast", "yesterday": "Yesterday's share",
        "mean": "Mean of the two", "rank_mean": "The model's rank under the mean"}
BAR_GAIN, BAR_SHARE = 0.003, 0.6                 # E104's bar, here for the model's rank over the mean, three ahead
GAIN, SHARE = 0.01, 0.6                          # the standing gate (v3.30)


def index():
    return json.loads((c.VARIANTS / VARIANT / "index.json").read_text())["fires"]


def jobs():
    return [(f["key"], f"lead3_seed{s}", {**ENV, "SMC_SEED": str(s)}, 32, "assim", VARIANT)
            for f in index() for s in e88.SEEDS]


def regular(rows, obs):
    """The forecasts whose window ends `lead` days after the issue and whose observation before is a day before."""
    at = {t: k for k, t in enumerate(obs)}
    out = []
    for x in rows:
        k = at[x["issued"]]
        if abs(obs[k + x["lead"]] - x["issued"] - 24.0 * x["lead"]) < 1e-6 and abs(obs[k] - obs[k - 1] - 24.0) < 1e-6:
            out.append(x)
    return out


def raw(key, kept):
    """Brier skill of the map as issued over "no growth", per lead, on the kept forecasts; mean of the seeds."""
    out = {}
    for lead in r9.LEADS:
        v = []
        for s in e88.SEEDS:
            ps = [p for p in json.loads((RUNS / f"{key}_lead3_seed{s}.json").read_text())["lead"]["probability"]
                  if (p["issued_hours"], p["lead"]) in kept and p["lead"] == lead]
            burned = sum(p["burned"] for p in ps)
            if len(ps) >= e100.MIN_FORECASTS and burned > 0:
                v.append(1 - sum(p["sse"] for p in ps) / burned)
        if v:
            out[str(lead)] = float(np.mean(v))
    return out


def load():
    """Per fire of the variant: its regular forecasts; and the standing FEDS forecasts of the same fire on the same
    issue nights and windows."""
    second, feds, raws = {}, {}, {}
    for f in index():
        k = f["key"]
        obs = json.loads((c.VARIANTS / VARIANT / k / "truth.json").read_text())["observed_at"]
        rows = regular(e100.forecasts(VARIANT, k, k, lambda s, k=k: RUNS / f"{k}_lead3_seed{s}.json"), obs)
        second[k] = rows
        kept = {(x["issued"], x["lead"]) for x in rows}
        raws[k] = raw(k, kept)
        shifted = {(t + f["hours_after_base_t0"], lead) for t, lead in kept}
        base = e100.forecasts(e88.VARIANT, k, k, lambda s, k=k: e100.FEDS_RUNS / f"{k}_lead3_seed{s}.json")
        feds[k] = [x for x in base if (x["issued"], x["lead"]) in shifted]
    return second, feds, raws


def run(check=False):
    fires = {f["key"]: f for f in index()}
    second, feds, raws = load()
    train = sorted(k for k, f in fires.items() if f["year"] in e88.TRAIN_YEARS and not f["campaign_name"])
    test = sorted(k for k, f in fires.items() if f["year"] in e73.TEST_YEARS and not f["campaign_name"])
    rows = lambda src, keys: [x for k in keys for x in src[k]]  # noqa: E731
    if check:                                    # five-fold by fire inside the training fires; no test fire is read
        scores = {}
        for fold in range(5):
            held = [k for i, k in enumerate(train) if i % 5 == fold]
            scores.update(e104.fit_score(rows(second, [k for k in train if k not in held]), rows(second, held)))
        return {"check": scores, "train_fires": len(train), "train_forecasts": len(rows(second, train))}
    all_feds, tr_feds, _, _ = e100.load_feds()
    res = {"second": e104.fit_score(rows(second, train), rows(second, test)),
           "feds": e104.fit_score([x for k in tr_feds for x in all_feds[k]], rows(feds, test)),
           "raw": {k: raws[k] for k in test}, "train_fires": len(train), "test_fires": len(test),
           "train_forecasts": len(rows(second, train)), "test_forecasts": len(rows(second, test)),
           "campaign": {fires[k]["campaign_name"]: {"second": len(second[k]), "feds": len(feds[k])}
                        for k in fires if fires[k]["campaign_name"]}}
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def many(scores, title, arms=SHOW, ref="distance"):
    print(f"\n{title}\n")
    print("| Days ahead | Fires | Distance table: median skill | " + " | ".join(NAME[a] for a in arms) + " |")
    print("|---|---|---|" + "---|" * len(arms))
    for lead in r9.LEADS:
        rows = [v[str(lead)]["all"] for v in scores.values() if str(lead) in v]
        cells = []
        for a in arms:
            g = np.array([r[a] - r[ref] for r in rows])
            q = np.percentile(g, [25, 50, 75])
            cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(g > 0).sum()}")
        ref_skill = np.median([r["distance"] for r in rows])
        print(f"| {lead} | {len(rows)} | {ref_skill:+.3f} | " + " | ".join(cells) + " |")


def tables(res):
    if "check" in res:
        many(res["check"], f"Five-fold by fire inside the {res['train_fires']} training fires of 2017-2019, filed "
             f"perimeters as the truth ({res['train_forecasts']} forecasts): gain over the distance table, median "
             "(quartiles), fires above")
        many(res["check"], "The same: gain over the mean of the two", ("model", "rank_mean"), ref="mean")
        return
    print(f"Tables and fits from {res['train_fires']} fires of 2017-2019 ({res['train_forecasts']} forecasts); "
          f"{res['test_fires']} test fires of 2020-2021 in the variant ({res['test_forecasts']} forecasts).")
    many(res["second"], "The second record (flights) as state and truth: gain over the distance table, median "
         "(quartiles), fires above")
    many(res["feds"], "FEDS as state and truth, the same fires, issue nights and windows (the standing runs and "
         "tables): gain over the distance table")
    many(res["second"], "The second record: gain over the mean of the two", ("model", "rank_mean"), ref="mean")
    many(res["feds"], "FEDS: gain over the mean of the two", ("model", "rank_mean"), ref="mean")
    print("\nPaired, fires scored in both: second record minus FEDS, median (quartiles), fires where the second "
          "record is above\n")
    print("| Days ahead | Fires | Distance table's skill | " + " | ".join(f"Gain of: {NAME[a]}" for a in SHOW) + " |")
    print("|---|---|---|" + "---|" * len(SHOW))
    for lead in r9.LEADS:
        ks = [k for k in res["second"] if str(lead) in res["second"][k] and str(lead) in res["feds"].get(k, {})]
        a, b = ([res[s][k][str(lead)]["all"] for k in ks] for s in ("second", "feds"))
        cells = []
        for arm in ("distance", *SHOW):
            g = (lambda r: r[arm]) if arm == "distance" else (lambda r: r[arm] - r["distance"])  # noqa: E731
            d = np.array([g(x) - g(y) for x, y in zip(a, b)])
            q = np.percentile(d, [25, 50, 75])
            cells.append(f"{q[1]:+.4f} ({q[0]:+.4f} to {q[2]:+.4f}), {(d > 0).sum()}")
        print(f"| {lead} | {len(ks)} | " + " | ".join(cells) + " |")
    print("\nThe map as issued, the second record: Brier skill over \"no growth\", median (quartiles), fires above "
          "zero")
    for lead in r9.LEADS:
        v = np.array([r[str(lead)] for r in res["raw"].values() if str(lead) in r])
        q = np.percentile(v, [25, 50, 75])
        print(f"  {lead} day(s): {q[1]:+.3f} ({q[0]:+.3f} to {q[2]:+.3f}), {(v > 0).sum()} of {len(v)}")
    rows = [v["3"]["all"] for v in res["second"].values() if "3" in v]
    d = np.array([r["rank_mean"] - r["mean"] for r in rows])
    ok = np.median(d) >= BAR_GAIN and (d > 0).mean() >= BAR_SHARE
    print(f"\nThe gate, the second record, three days ahead: the model's rank under the mean is above the mean on "
          f"{(d > 0).mean():.0%} of {len(d)} fires (asked {BAR_SHARE:.0%}), median {np.median(d):+.4f} (asked "
          f"{BAR_GAIN:+.3f}) -> {'passes: the model adds place' if ok else 'fails'}")
    print("campaign fires in the variant (not in the tables or the scores), regular forecasts:", res["campaign"])


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--check", action="store_true", help="five-fold by fire inside the training fires; no test fire")
    p.add_argument("--score", action="store_true", help="tables from the training fires, scored on the test fires")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the scores on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        c.dry_run(jobs(), BATCH)
    elif args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    elif args.check or args.score:
        tables(run(check=args.check))
    else:
        c.run_all(jobs(), BATCH, workers=args.workers)
        print("batch done; --check for the training fires, then --score")
