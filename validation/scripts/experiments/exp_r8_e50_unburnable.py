#!/usr/bin/env python
"""E50 (Round 8, DS-007): how much of the observed burn sits in cells the
model cannot burn?

The converter maps every FBFM40 code outside the six burnable families to
`Inactive` (never burns, blocks spread). The Circle null ignores fuel and
grows straight through those cells. This script measures, from the raw
HDF5 and the truth masks only (no model runs):

1. **Share.** Per fire, the fraction of observed burned cells that are
   unburnable, split by fuel code, on the final day and at its per-day
   maximum. Ignition (day 0) cells are excluded from the numerator: the
   converter sets them Burning whatever their fuel.
2. **Ceilings.** The IoU a perfect model would score if it burned exactly
   the observed cells it is able to burn:
   - `burnable`: every observed cell that is burnable or in the ignition;
   - `reachable`: only those connected to the ignition through burnable
     cells (8-neighbour), i.e. what spread without spotting can reach.
   IoU = kept / observed, since the kept set is a subset of the truth.
3. **Width.** For observed-burned unburnable cells, the distance to the
   nearest burnable cell. A feature narrower than the truth's 375 m
   accuracy (distance <= 187.5 m) cannot be resolved by the truth at all.
4. **Grid context.** Share of the whole grid, and of the 1 km ring around
   the final perimeter, that is unburnable.
5. **Barrier effect.** `wildfire_smc ... nulls` per fire: the Circle
   against the barrier-obeying Circle (same area, but it may not cross a
   cell the model cannot burn).
6. **Fuel-map vintage.** The fuel layer's name (`230FBFM40`) is LANDFIRE
   version 2.3.0 = LF 2022, mapped after every one of these fires burned.
   If LANDFIRE re-coded the fuels inside each burn scar, the fuel families
   change in a step at the final perimeter. Reported: each family's share
   of the cells just inside (0-300 m) and just outside (150-450 m, clear
   of the truth's 375 m blur) the final perimeter, and the mean
   `veg_factor` the model is given inside the perimeter and in the 2 km
   ring around it.

`--fuel lf2016` repeats the whole audit on the pre-fire fuel map
(LANDFIRE 2016 Remap, from `fetch_landfire.py`, and the `prefire_lf2016`
scenario variant from `make_fuel_variants.py`) instead of the pack's
LANDFIRE 2022 layer, and writes `exp50_unburnable_lf2016.json`.

Usage: validation/.venv/bin/python validation/scripts/experiments/exp_r8_e50_unburnable.py [--fuel lf2022|lf2016]
Writes: validation/results/experiments/exp50_unburnable.json
"""
import argparse
import datetime as dt
import json
from pathlib import Path

import h5py
import numpy as np
from scipy import ndimage

from r6_common import run_nulls

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
EXP_DIR = ROOT / "results" / "experiments"
# fuel source -> (output stem, scenario directory for the nulls run)
FUEL_SOURCES = {
    "lf2022": ("exp50_unburnable", None),
    "lf2016": ("exp50_unburnable_lf2016", DATA / "scenario_variants" / "prefire_lf2016"),
}

# Same families as convert_pytorchfire.FBFM40_GROUPS.
BURNABLE_RANGES = [range(101, 110), range(121, 125), range(141, 150),
                   range(161, 166), range(181, 190), range(201, 205)]
BURNABLE_CODES = sorted(c for r in BURNABLE_RANGES for c in r)
# (family, first code, last code, veg_factor) as in the converter.
FAMILIES = [("Grass", 101, 109, 1.2), ("GrassShrub", 121, 124, 1.0), ("Shrub", 141, 149, 0.9),
            ("TimberUnder", 161, 165, 0.8), ("TimberLitter", 181, 189, 0.5), ("Slash", 201, 204, 0.7)]
CODE_NAMES = {91: "urban", 92: "snow/ice", 93: "agriculture", 98: "water", 99: "barren"}
TRUTH_ACCURACY_M = 375.0
EIGHT = np.ones((3, 3), dtype=bool)


def code_name(code: int) -> str:
    return CODE_NAMES.get(code, f"code {code} (not in any burnable family)")


def fuel_vintage(codes: np.ndarray, final: np.ndarray, cell_m: float) -> dict:
    """Fuel families either side of the final perimeter (part 6)."""
    signed_m = np.where(final, -ndimage.distance_transform_edt(final),
                        ndimage.distance_transform_edt(~final)) * cell_m
    inside_band = (signed_m > -300) & (signed_m <= 0)
    outside_band = (signed_m > 150) & (signed_m <= 450)
    ring_2km = (signed_m > 0) & (signed_m <= 2000)
    veg = np.full(codes.shape, np.nan)
    shares = {}
    for name, lo, hi, factor in FAMILIES:
        m = (codes >= lo) & (codes <= hi)
        veg[m] = factor
        shares[name] = {"inside_band": float(m[inside_band].mean()),
                        "outside_band": float(m[outside_band].mean()),
                        "inside_all": float(m[final].mean()),
                        "ring_2km": float(m[ring_2km].mean())}
    biggest = max(shares, key=lambda k: abs(shares[k]["inside_band"] - shares[k]["outside_band"]))
    return {
        "family_shares": shares,
        "largest_step_family": biggest,
        "largest_step": shares[biggest]["inside_band"] - shares[biggest]["outside_band"],
        "mean_veg_factor_inside": float(np.nanmean(veg[final])),
        "mean_veg_factor_ring_2km": float(np.nanmean(veg[ring_2km])),
    }


def fuel_codes(g: h5py.Group, name: str, fuel: str) -> np.ndarray:
    """The FBFM40 code per cell from the chosen fuel map."""
    if fuel == "lf2022":
        return g["230FBFM40"][()]
    return np.load(DATA / "landfire" / name / "lf2016.npz")["FBFM40"]


def audit(g: h5py.Group, codes: np.ndarray) -> dict:
    cell_m = float(g.attrs["resolution"])
    burnable = np.isin(codes, BURNABLE_CODES)
    dates = sorted(g["fire"].keys())
    t0 = dt.datetime.fromisoformat(dates[0])
    masks = [g["fire"][d][()] > 0 for d in dates]
    # Cumulative, as the converter's arrival field makes them.
    cum = np.logical_or.accumulate(np.stack(masks), axis=0)
    ignition = cum[0]
    can_burn = burnable | ignition

    # Connected through burnable cells from the ignition (8-neighbour).
    labels, _ = ndimage.label(can_burn, structure=EIGHT)
    ign_labels = np.unique(labels[ignition])
    reachable = np.isin(labels, ign_labels[ign_labels > 0])

    per_day = []
    for d, obs in zip(dates[1:], cum[1:]):
        n = int(obs.sum())
        grown = obs & ~ignition
        n_grown = int(grown.sum())
        per_day.append({
            "hours": (dt.datetime.fromisoformat(d) - t0).total_seconds() / 3600.0,
            "obs_burned": n,
            "unburnable_share": float((grown & ~burnable).sum() / max(n_grown, 1)),
            "ceiling_burnable_iou": float((obs & can_burn).sum() / n),
            "ceiling_reachable_iou": float((obs & reachable).sum() / n),
        })

    final = cum[-1]
    grown = final & ~ignition
    blocked = grown & ~burnable
    by_code = {}
    for code in np.unique(codes[blocked]):
        by_code[code_name(int(code))] = float((blocked & (codes == code)).sum() / grown.sum())

    # Distance (m) from each observed-burned unburnable cell to the nearest
    # burnable cell: half the width of the unburnable feature it sits in.
    dist_m = ndimage.distance_transform_edt(~burnable) * cell_m
    d = dist_m[blocked]
    width = {
        "cells": int(blocked.sum()),
        "share_within_half_truth_accuracy": float((d <= TRUTH_ACCURACY_M / 2).mean()) if d.size else None,
        "share_within_truth_accuracy": float((d <= TRUTH_ACCURACY_M).mean()) if d.size else None,
        "median_m": float(np.median(d)) if d.size else None,
        "p90_m": float(np.percentile(d, 90)) if d.size else None,
        "max_m": float(d.max()) if d.size else None,
    }

    ring = ndimage.binary_dilation(final, structure=EIGHT, iterations=round(1000 / cell_m)) & ~final
    mean = lambda key: float(np.mean([p[key] for p in per_day]))
    return {
        "grid": list(codes.shape[::-1]),
        "final_obs_burned": int(final.sum()),
        "final_unburnable_share": per_day[-1]["unburnable_share"],
        "max_unburnable_share": max(p["unburnable_share"] for p in per_day),
        "final_unburnable_by_code": by_code,
        "final_ceiling_burnable_iou": per_day[-1]["ceiling_burnable_iou"],
        "mean_ceiling_burnable_iou": mean("ceiling_burnable_iou"),
        "min_ceiling_burnable_iou": min(p["ceiling_burnable_iou"] for p in per_day),
        "final_ceiling_reachable_iou": per_day[-1]["ceiling_reachable_iou"],
        "mean_ceiling_reachable_iou": mean("ceiling_reachable_iou"),
        "min_ceiling_reachable_iou": min(p["ceiling_reachable_iou"] for p in per_day),
        "unburnable_feature_half_width": width,
        "grid_unburnable_share": float((~burnable).mean()),
        "ring_1km_unburnable_share": float((ring & ~burnable).sum() / max(ring.sum(), 1)),
        "fuel_vintage": fuel_vintage(codes, final, cell_m),
        "per_day": per_day,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fuel", choices=sorted(FUEL_SOURCES), default="lf2022")
    fuel = parser.parse_args().fuel
    stem, scenario_root = FUEL_SOURCES[fuel]
    OUT = EXP_DIR / f"{stem}.json"
    report = {}
    with h5py.File(DATA / "dataset.hdf5", "r") as f:
        for name in f.keys():
            report[name] = audit(f[name], fuel_codes(f[name], name, fuel))
    for name, r in report.items():
        nulls = run_nulls(EXP_DIR / stem, name, scenario_root=scenario_root)
        delta = [s["radial_barrier_iou"] - s["radial_iou"] for s in nulls["scores"]]
        r["circle"] = {
            "binary_git": nulls["binary_git"],
            "mean_iou": nulls["mean_radial_iou"], "final_iou": nulls["final_radial_iou"],
            "barrier_mean_iou": nulls["mean_radial_barrier_iou"],
            "barrier_final_iou": nulls["final_radial_barrier_iou"],
            "barrier_minus_circle_mean": nulls["mean_radial_barrier_iou"] - nulls["mean_radial_iou"],
            "barrier_minus_circle_min": min(delta), "barrier_minus_circle_max": max(delta),
            "unreachable_burnable_cells": nulls["unreachable_burnable_cells"],
        }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1))

    pct = lambda v: f"{100 * v:5.1f}%"
    print(f"{'fire':15} {'unburnable share':>17} {'ceiling (burnable)':>22} {'ceiling (reachable)':>22} {'grid':>6} {'ring':>6}")
    print(f"{'':15} {'final':>8} {'max':>8} {'final':>7} {'mean':>7} {'min':>6} {'final':>7} {'mean':>7} {'min':>6}")
    for name, r in report.items():
        print(f"{name:15} {pct(r['final_unburnable_share']):>8} {pct(r['max_unburnable_share']):>8} "
              f"{r['final_ceiling_burnable_iou']:7.3f} {r['mean_ceiling_burnable_iou']:7.3f} {r['min_ceiling_burnable_iou']:6.3f} "
              f"{r['final_ceiling_reachable_iou']:7.3f} {r['mean_ceiling_reachable_iou']:7.3f} {r['min_ceiling_reachable_iou']:6.3f} "
              f"{pct(r['grid_unburnable_share']):>6} {pct(r['ring_1km_unburnable_share']):>6}")
    print()
    for name, r in report.items():
        codes = ", ".join(f"{k} {pct(v).strip()}" for k, v in sorted(r["final_unburnable_by_code"].items(), key=lambda kv: -kv[1]))
        w = r["unburnable_feature_half_width"]
        if w["cells"]:
            print(f"{name:15} by code: {codes}")
            print(f"{'':15} distance to nearest burnable cell: median {w['median_m']:.0f} m, p90 {w['p90_m']:.0f} m, max {w['max_m']:.0f} m; "
                  f"{pct(w['share_within_half_truth_accuracy']).strip()} within {TRUTH_ACCURACY_M / 2:.1f} m, "
                  f"{pct(w['share_within_truth_accuracy']).strip()} within {TRUTH_ACCURACY_M:.0f} m")
    print()
    print(f"{'fire':15} {'Circle':>7} {'barrier Circle':>15} {'delta':>7} {'(min':>7} {'max)':>7}   mean IoU over observations")
    for name, r in report.items():
        c = r["circle"]
        print(f"{name:15} {c['mean_iou']:7.3f} {c['barrier_mean_iou']:15.3f} {c['barrier_minus_circle_mean']:+7.3f} "
              f"{c['barrier_minus_circle_min']:+7.3f} {c['barrier_minus_circle_max']:+7.3f}")
    print()
    print(f"{'fire':15} {'mean veg_factor':>16} {'largest step in family share at the perimeter':>48}")
    print(f"{'':15} {'inside':>8} {'ring':>7}")
    for name, r in report.items():
        v = r["fuel_vintage"]
        fam = v["largest_step_family"]
        sh = v["family_shares"][fam]
        print(f"{name:15} {v['mean_veg_factor_inside']:8.3f} {v['mean_veg_factor_ring_2km']:7.3f}   "
              f"{fam}: {pct(sh['inside_band']).strip()} just inside -> {pct(sh['outside_band']).strip()} just outside")
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
