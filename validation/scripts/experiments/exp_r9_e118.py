#!/usr/bin/env python
"""E118 (Round 9, DS-047): the pack's scenarios with FEDS as the truth. TEST_PLAN v3.58.

E94, E95: a table reading the model's probability adds more on the pack's fires (+0.033 at three days at 120 m)
than on FEDS fires (+0.002 to +0.006), and not because of the grain. The pack's scenarios and the FEDS scenarios of
the same five fires differ in truth (interpolated detections against FEDS's hull), fuel, wind and grid at once.
This changes the truth alone.

Variant `pack120_feds`: the `pack120` scenario of each pre-fire pack fire with its truth replaced by FEDS's record
of the same fire. FEDS's arrival step is read at the centre of each 120 m cell (the pack's grid is its buffered box
in EPSG:3310, row 0 north). The pack's observation k is at 10:00 UTC on a date; the FEDS step read for it is the
night pass labelled with that date (real time 9 to 11 UTC). Observations before FEDS has fire in the box, or after
FEDS's last step, are dropped and hour 0 is the first kept one. Cells burned at hour 0 are `Burning`; a pack
ignition cell FEDS does not hold takes the fuel of the nearest cell that has one. Fuel, elevation, wind, ticks:
the pack's.

Runs: five fires x seeds 0-4, 32 members, `SMC_LEAD=3`, amount weights (E94's settings, as E95's 120 m runs).

Read with E105's pipeline, tables and fits from the 47 pre-fire FEDS fires as E100 on. Three columns per fire:
the pack's truth (E95's runs), FEDS's truth on the pack's scenario (these runs), FEDS's own scenario of the fire
(`feds125_t12`, the standing runs).

Usage: python exp_r9_e118.py --build | [--dry-run] [--workers N] | --score | --table
Writes: data/scenario_variants/pack120_feds/, results/experiments/exp118_pack_feds_truth/, exp118_pack_feds_truth.json,
        exp118_pack_feds_truth_scores.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pyproj
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e73 as e73  # noqa: E402
import exp_r9_e88 as e88  # noqa: E402
import exp_r9_e94 as e94  # noqa: E402
import exp_r9_e95 as e95  # noqa: E402
import exp_r9_e100 as e100  # noqa: E402
import exp_r9_e104 as e104  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

BASE, VARIANT = "pack120", "pack120_feds"
BATCH, OUT = "exp118_pack_feds_truth.json", "exp118_pack_feds_truth_scores.json"
RUNS = c.EXP / "exp118_pack_feds_truth"
ISO = "%Y-%m-%dT%H:%M:%SZ"
e104.MEAN = True
e104.ARMS = (*e104.ARMS, "mean", "rank_mean")
SHOW = ("model", "amount", "yesterday", "mean", "rank_mean")
NAME = {"model": "model's table", "amount": "amount", "yesterday": "yesterday's", "mean": "mean of the two",
        "rank_mean": "rank under the mean"}
COLUMNS = (("pack", "the pack's truth"), ("swap", "FEDS's truth, the pack's scenario"),
           ("feds", "FEDS's own scenario"))
MARGIN, NEAR = 0.005, 0.01


def camp():
    return {f["campaign_name"]: f["key"] for f in e88.fires(e88.VARIANT) if f["campaign_name"]}


def build_one(fire, key):
    src, dst = c.VARIANTS / BASE / fire, c.VARIANTS / VARIANT / fire
    sc, cfg, truth = (json.loads((src / f"{n}.json").read_text()) for n in ("scenario", "config", "truth"))
    h, w, cell = sc["grid"]["height"], sc["grid"]["width"], sc["grid"]["cell_size_m"]
    west, south, east, north = h5py.File(e73.DATA.parent / "dataset.hdf5")[fire].attrs["buffered_bounds_in_3310"]
    k = round(cell / 30.0)                      # the 120 m grid is the 30 m one in whole blocks from the top left
    cells30 = lambda span: int(np.ceil(span / 30.0 - 1e-6))  # noqa: E731
    assert cells30(east - west) // k == w and cells30(north - south) // k == h, (
        fire, "the pack's grid is not its buffered box")       # the box is anchored at its upper left (fetch_feds.py)
    z = np.load(e73.DATA / f"{key}.npz")
    to9311 = pyproj.Transformer.from_crs("EPSG:3310", "EPSG:9311", always_xy=True).transform
    X, Y = np.meshgrid(west + (np.arange(w) + 0.5) * cell, north - (np.arange(h) + 0.5) * cell)
    x9, y9 = to9311(X, Y)
    col = np.floor((x9 - z["upper_left"][0]) / float(z["cell_m"])).astype(int)
    row = np.floor((z["upper_left"][1] - y9) / float(z["cell_m"])).astype(int)
    ok = (row >= 0) & (row < z["arrival_step"].shape[0]) & (col >= 0) & (col < z["arrival_step"].shape[1])
    step = np.full((h, w), -1, int)
    step[ok] = z["arrival_step"][row[ok], col[ok]]
    labels = [dt.datetime.fromisoformat(str(s)).timestamp() for s in z["step_label"]]
    t0 = dt.datetime.strptime(sc["t0_utc"], ISO)
    kept = []
    for t in truth["observed_at"]:
        day = dt.datetime.combine((t0 + dt.timedelta(hours=t)).date(), dt.time(0))
        if day.timestamp() > labels[-1]:
            break
        last = int(np.searchsorted(labels, day.timestamp(), side="right")) - 1
        mask = (step >= 0) & (step <= last)
        if mask.any() or kept:
            kept.append((t, mask))
    h0 = kept[0][0]
    hours = [t - h0 for t, _ in kept]
    arr = np.full((h, w), -1.0)
    for t, (_, mask) in zip(reversed(hours), reversed(kept)):
        arr[mask] = t
    pack_arr = np.array(truth["arrival_hours"]).reshape(h, w)
    names = np.array(cfg["initial"], dtype=object).reshape(h, w)
    was = names == "Burning"
    if was.any():                               # a pack ignition cell: the fuel of the nearest cell that has one
        i, j = distance_transform_edt(was, return_distances=False, return_indices=True)
        names = names[i, j]
    names[arr == 0.0] = "Burning"
    wind = [{**x, "hours": x["hours"] - h0} for x in sc["wind"] if x["hours"] >= h0 - 1e-6]
    sc["t0_utc"] = (t0 + dt.timedelta(hours=h0)).strftime(ISO)
    sc["wind"] = wind
    sc["provenance"]["truth_swap"] = {
        "what": f"truth replaced by FEDS fire {key} read at the centre of each cell; observation k uses the FEDS "
                "night pass labelled with its UTC date", "base_variant": BASE, "hours_after_base_t0": h0,
        "script": "validation/scripts/experiments/exp_r9_e118.py"}
    cfg["initial"] = names.ravel().tolist()
    cfg["model"]["wildfire"]["params"].update(wind_speed=wind[0]["speed_ms"], wind_from_deg=wind[0]["from_deg"])
    truth.update(t0_utc=sc["t0_utc"], observed_at=hours, arrival_hours=arr.ravel().tolist(), spatial_accuracy_m=375.0,
                 accuracy_note="FEDS perimeters (VIIRS 375 m, 1 km alpha hull) sampled onto the pack's 120 m grid")
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "scenario.json").write_text(json.dumps(sc, indent=1))
    (dst / "config.json").write_text(json.dumps(cfg))
    (dst / "truth.json").write_text(json.dumps(truth))
    # how the two truths compare on the kept observations (no model): areas and overlap at the last, growth per day
    end = kept[-1][0]
    a, b = (pack_arr >= 0) & (pack_arr <= end + 1e-6), arr >= 0
    area = lambda x, t: float(((x >= 0) & (x <= t + 1e-6)).sum())  # noqa: E731
    gp = np.diff([area(pack_arr, t) for t, _ in kept])
    gf = np.diff([area(arr, t - h0) for t, _ in kept])
    rho = float(np.corrcoef(np.argsort(np.argsort(gp)), np.argsort(np.argsort(gf)))[0, 1]) if len(gp) > 2 else None
    return {"fire": fire, "feds_key": key, "observations": len(hours),
            "pack_observations": len(json.loads((src / "truth.json").read_text())["observed_at"]),
            "hours_after_base_t0": h0, "ignition_cells": int((arr == 0.0).sum()),
            "final_cells": int(b.sum()), "pack_cells_at_same_time": int(a.sum()),
            "overlap_at_end": float((a & b).sum() / max((a | b).sum(), 1)), "growth_rank_correlation": rho,
            "outside_feds_grid": float(1 - ok.mean())}


def build():
    rows = [build_one(f, camp()[f]) for f in e95.FIRES]
    (c.VARIANTS / VARIANT / "index.json").write_text(json.dumps({"fires": rows}, indent=1))
    for r in rows:
        print(f"{r9.name(r['fire']):<10} {r['feds_key']}  {r['observations']} of {r['pack_observations']} "
              f"observations from hour {r['hours_after_base_t0']:.0f}; ignition {r['ignition_cells']} cells; at the "
              f"end FEDS {r['final_cells']}, the pack {r['pack_cells_at_same_time']}, overlap "
              f"{r['overlap_at_end']:.2f}; daily growth rank correlation {r['growth_rank_correlation']:+.2f}; "
              f"{r['outside_feds_grid']:.0%} of the box is outside FEDS's grid")


def jobs():
    return [(f, f"g120_amount_seed{s}", {**e94.ENV, "SMC_SEED": str(s)}, 32, "assim", VARIANT)
            for f in e95.FIRES for s in range(5)]


def score():
    data, train, _, _ = e100.load_feds()
    tr = [x for k in train for x in data[k]]
    keys = camp()
    sets = {"pack": [x for f in e95.FIRES for x in e100.forecasts(
                BASE, f, keys[f], lambda s, f=f: e95.report(120, "amount", f, s))],
            "swap": [x for f in e95.FIRES for x in e100.forecasts(
                VARIANT, f, keys[f], lambda s, f=f: RUNS / f"{f}_g120_amount_seed{s}.json")],
            "feds": [{**x, "fire": f} for f in e95.FIRES for x in data[keys[f]]]}
    res = {name: e104.fit_score(tr, rows) for name, rows in sets.items()}
    res["train_fires"], res["train_forecasts"] = len(train), len(tr)
    (c.EXP / OUT).write_text(json.dumps(res, indent=1))
    return res


def tables(res):
    print(f"Tables and fits from {res['train_fires']} FEDS fires ({res['train_forecasts']} forecasts). Gain over the "
          "distance table; per cell: " + " / ".join(label for _, label in COLUMNS))
    for arm in SHOW:
        print(f"\n{NAME[arm]}\n")
        print("| Fire | 1 day | 2 days | 3 days | Forecasts at 3 days |")
        print("|---|---|---|---|---|")
        med = {lead: {col: [] for col, _ in COLUMNS} for lead in r9.LEADS}
        for f in e95.FIRES:
            cells = []
            for lead in r9.LEADS:
                v = []
                for col, _ in COLUMNS:
                    x = res[col].get(f, {}).get(str(lead))
                    v.append(f"{x['all'][arm] - x['all']['distance']:+.3f}" if x else "-")
                    if x:
                        med[lead][col].append(x["all"][arm] - x["all"]["distance"])
                cells.append(" / ".join(v))
            n = " / ".join(str(res[col].get(f, {}).get("3", {}).get("all", {}).get("forecasts", "-"))
                           for col, _ in COLUMNS)
            print(f"| {r9.name(f)} | " + " | ".join(cells) + f" | {n} |")
        print("| median | " + " | ".join(" / ".join(f"{np.median(med[lead][col]):+.3f}" if med[lead][col] else "-"
                                                    for col, _ in COLUMNS) for lead in r9.LEADS) + " | |")
    print("\nDistance table's own skill, 3 days: " + "; ".join(
        f"{r9.name(f)} " + " / ".join(f"{res[col][f]['3']['all']['distance']:+.3f}" if "3" in res[col].get(f, {})
                                      else "-" for col, _ in COLUMNS) for f in e95.FIRES))
    g = lambda col, f, arm="model": (res[col][f]["3"]["all"][arm] - res[col][f]["3"]["all"]["distance"]  # noqa: E731
                                     if "3" in res[col].get(f, {}) else None)
    have = [f for f in e95.FIRES if g("pack", f) is not None and g("swap", f) is not None]
    lower = [f for f in have if g("swap", f) < g("pack", f)]
    near = [f for f in have if g("feds", f) is not None and abs(g("swap", f) - g("feds", f)) <= NEAR]
    print(f"\nThree days, the model's table: with FEDS's truth the gain is lower than with the pack's on {len(lower)} "
          f"of {len(have)} fires ({', '.join(r9.name(f) for f in lower) or 'none'}); within {NEAR} of FEDS's own "
          f"scenario on {len(near)} ({', '.join(r9.name(f) for f in near) or 'none'})")
    ok = len(lower) >= 4 and len(near) >= 3
    print(f"The gate (lower on four of five and within {NEAR} of FEDS's own scenario on three): "
          f"{'passes: it is the perimeters' if ok else 'fails'}")
    close = [f for f in have if res["swap"][f]["3"]["all"]["mean"] >= res["swap"][f]["3"]["all"]["model"] - MARGIN]
    print(f"With FEDS's truth the no-model mean is within {MARGIN} of the model's table or above it on {len(close)} of "
          f"{len(have)} fires at three days ({', '.join(r9.name(f) for f in close) or 'none'})")


if __name__ == "__main__":
    p = c.arg_parser(__doc__)
    p.add_argument("--build", action="store_true", help="write the variant and print how the two truths compare")
    p.add_argument("--score", action="store_true", help="read the reports with E105's pipeline")
    p.add_argument("--table", action="store_true", help="rebuild the tables from the scores on disk")
    args = p.parse_args()
    if args.build:
        build()
    elif args.dry_run:
        c.dry_run(jobs(), BATCH)
    elif args.table:
        tables(json.loads((c.EXP / OUT).read_text()))
    elif args.score:
        tables(score())
    else:
        c.run_all(jobs(), BATCH, workers=args.workers)
