#!/usr/bin/env python
"""E63 (Round 9, DS-032): the rings as forecasters, on an area forecast.
TEST_PLAN v3.0.

Every ring scored so far was handed the observed area, so the only true
forecast on the board has been the model's. Here the plain ring and the
rim ring grow to an area forecast made from the fire's own growth before
the forecast was issued, and are scored one, two and three observations
ahead exactly as E61 scored the model.

Deterministic, no ensemble: `wildfire_smc ... nulls` with `SMC_LEAD=3` on
the six fires of the `prefire_lf2016` variant. Area sources (`lead.rs`):

- `observed`: the observed area at the scored time (the ceiling E61 printed);
- `yesterday`: the growth rate of the last window, carried forward;
- `mean2`: the mean rate of the last two windows;
- `damped`: yesterday's rate, each day ahead 0.85 times the day before
  (0.85 fitted on the four calibration fires' area series alone).

A forecast issued at the ignition has no rate to carry and forecasts no
growth. The model beside them is E61's (rebuilt forecast mode, five
seeds), read from its reports on disk.

Before any table is printed the runner checks that the observed-area
rings and "no growth" equal E61's, window for window.

`--table` rebuilds the tables from the reports on disk.

Usage: python exp_r9_e63.py [--dry-run] [--table]
Writes: results/experiments/exp63_ring_forecaster.json (raw reports under exp63_ring_forecaster/)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r7_common as r7  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

OUT = "exp63_ring_forecaster.json"
ENV = {"SMC_LEAD": "3", "SMC_AREA_DAMPING": "0.85"}
SOURCES = ("yesterday", "mean2", "damped")
PRIMARY = "rim_yesterday"
SUBSETS = (("all", lambda ws: ws), ("with_history", r9.with_history))


def run():
    r7.check_binary_git()
    out_dir = c.EXP / OUT.replace(".json", "")
    for fire in c.FIRES:
        r9.run_rings(out_dir, fire, ENV)
    return summarise()


def summarise():
    out_dir = c.EXP / OUT.replace(".json", "")
    out = {}
    for fire in c.FIRES:
        rep = json.loads((out_dir / f"{fire}_nulls.json").read_text())
        assert rep["forecast_rings"]["area_damping"] == float(ENV["SMC_AREA_DAMPING"]), fire
        rings = r9.ring_windows(rep)
        r9.check_against_e61(fire, rings)
        model = r9.model_windows(fire)
        block = {"binary_git": rep["binary_git"]}
        for subset, keep in SUBSETS:
            for lead in r9.LEADS:
                cell = {arm: r9.pool(keep(ws)) for (arm, ld), ws in rings.items() if ld == lead}
                cell["model"] = r9.over_seeds(model[lead], keep)
                block[f"{subset}@{lead}"] = cell
        out[fire] = block
    (c.EXP / OUT).write_text(json.dumps(out, indent=1))
    print("The observed-area rings and \"no growth\" equal E61's, window for window (six fires, three leads)")
    return out


def tables(s):
    for subset, title in (("all", "every forecast (the gate)"),
                          ("with_history", "forecasts issued after the first observed perimeter only")):
        print(f"\nTolerant F1 on fire since the forecast was issued, {title}: pooled over forecasts; "
              "model mean ± sd over five seeds (E61)\n")
        print("| Fire | Lead | Forecasts | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth "
              "| Rim ring, mean of two days | Rim ring, damped | Rim ring, handed the observed area "
              "| Rim ring (yesterday) − model |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for fire in c.FIRES:
            for lead in r9.LEADS:
                x = s[fire][f"{subset}@{lead}"]
                f1 = lambda arm: x[arm]["f1"]  # noqa: E731
                print(f"| {r9.name(fire)} | {lead} | {x['rim']['windows']} | {r9.pm(x['model']['f1'])} "
                      f"| {r9.num(f1('ring_yesterday'))} | {r9.num(f1('rim_yesterday'))} | {r9.num(f1('rim_mean2'))} "
                      f"| {r9.num(f1('rim_damped'))} | {r9.num(f1('rim'))} "
                      f"| {r9.num(f1(PRIMARY) - x['model']['f1'][0], True)} |")
        print(f"\nThe gate, {title}: rim ring on yesterday's growth against the model, tolerant F1, pre-fire fires "
              f"(Chimney not counted): above by more than {r9.GATE} on at least three of five, below by "
              f"{r9.GATE} on none\n")
        print("| Lead | Above the model by more than 0.05 | Below it by more than 0.05 | Passes |")
        print("|---|---|---|---|")
        for lead in r9.LEADS:
            diffs = {f: s[f][f"{subset}@{lead}"][PRIMARY]["f1"] - s[f][f"{subset}@{lead}"]["model"]["f1"][0]
                     for f in c.FIRES if f not in r9.NOT_PREFIRE}
            above, below, ok = r9.gate_row(diffs)
            print(f"| {lead} | {', '.join(above) or 'none'} | {', '.join(below) or 'none'} "
                  f"| {'yes' if ok else 'no'} |")
    print("\nHow much: forecast growth over observed growth summed over forecasts (1 = the right amount), and the "
          "mean over forecasts of |ln(forecast growth / observed growth)| (0.69 = a factor of two). Forecasts "
          "issued after the first observed perimeter\n")
    print("| Fire | Lead | Model, sum ratio | Yesterday | Mean of two | Damped | Model, mean abs ln | Yesterday "
          "| Mean of two | Damped |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][f"with_history@{lead}"]
            cells = [r9.num(x["model"][k][0]) if a == "model" else r9.num(x[f"rim_{a}"][k])
                     for k in ("growth_ratio", "abs_log_growth") for a in ("model", *SOURCES)]
            print(f"| {r9.name(fire)} | {lead} | " + " | ".join(cells) + " |")
    print("\nWhat the tolerant score is made of, every forecast: precision (new fire forecast that is within 375 m "
          "of real new fire) and recall (real new fire within 375 m of forecast new fire)\n")
    print("| Fire | Lead | Model precision | Model recall | Rim ring (yesterday) precision | recall "
          "| Rim ring (observed area) precision | recall |")
    print("|---|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][f"all@{lead}"]
            print(f"| {r9.name(fire)} | {lead} | {r9.num(x['model']['precision'][0])} "
                  f"| {r9.num(x['model']['recall'][0])} | {r9.num(x[PRIMARY]['precision'])} "
                  f"| {r9.num(x[PRIMARY]['recall'])} | {r9.num(x['rim']['precision'])} | {r9.num(x['rim']['recall'])} |")
    print("\nStrict IoU on fire since the forecast was issued, every forecast (no tolerance; pooled over forecasts; "
          "added after the run, from the same reports)\n")
    print("| Fire | Lead | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth "
          "| Rim ring, handed the observed area | Rim ring (yesterday) − model |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][f"all@{lead}"]
            print(f"| {r9.name(fire)} | {lead} | {r9.pm(x['model']['iou'])} | {r9.num(x['ring_yesterday']['iou'])} "
                  f"| {r9.num(x[PRIMARY]['iou'])} | {r9.num(x['rim']['iou'])} "
                  f"| {r9.num(x[PRIMARY]['iou'] - x['model']['iou'][0], True)} |")
    print("\nCumulative IoU (whole burned mask; mean over every forecast)\n")
    print("| Fire | Lead | No growth since the forecast | Model | Plain ring, yesterday's growth "
          "| Rim ring, yesterday's growth | Rim ring, handed the observed area |")
    print("|---|---|---|---|---|---|---|")
    for fire in c.FIRES:
        for lead in r9.LEADS:
            x = s[fire][f"all@{lead}"]
            print(f"| {r9.name(fire)} | {lead} | {r9.num(x['persistence']['cum_iou'])} | {r9.pm(x['model']['cum_iou'])} "
                  f"| {r9.num(x['ring_yesterday']['cum_iou'])} | {r9.num(x[PRIMARY]['cum_iou'])} "
                  f"| {r9.num(x['rim']['cum_iou'])} |")
    cum = lambda arm, lead: {f: (s[f][f"all@{lead}"][arm]["cum_iou"][0] if arm == "model"  # noqa: E731
                                 else s[f][f"all@{lead}"][arm]["cum_iou"]) for f in c.FIRES}
    print("\n" + c.published_block([
        ("Ours, rebuilt from the last perimeter, one day ahead (E61)", cum("model", 1)),
        ("Rim ring on yesterday's growth, one day ahead (no model)", cum(PRIMARY, 1)),
        ("Ours, three days ahead (E61)", cum("model", 3)),
        ("Rim ring on yesterday's growth, three days ahead (no model)", cum(PRIMARY, 3)),
        ("No growth for three days (no model)", cum("persistence", 3)),
    ]))


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--table", action="store_true", help="rebuild the tables from the reports on disk; launch nothing")
    args = p.parse_args()
    if args.dry_run:
        print(f"[dry-run] nulls mode with {ENV} on {len(c.FIRES)} fires, variant {r9.VARIANT}")
    else:
        tables(summarise() if args.table else run())
