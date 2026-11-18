#!/usr/bin/env python3
"""Build scenario variants that differ from the committed scenarios only
in their fuel inputs. Variants land in
`validation/data/scenario_variants/<variant>/<fire>/` in the same format
(FORMATS.md) and are gitignored like every other input.

    validation/.venv/bin/python validation/scripts/make_fuel_variants.py uniform_fuel
    validation/.venv/bin/python validation/scripts/make_fuel_variants.py prefire_lf2016

Variants:

- `uniform_fuel` (E51): every fuel class gets the same `veg_factor`, the
  mean of the committed factors over that fire's burnable cells. The cell
  types, the unburnable (`Inactive`) cells, the ignition, terrain, wind
  and truth are untouched, and because the mean is preserved a given `p0`
  means the same average ignition probability as before. Only the fuel
  map's *spatial pattern* is removed.
- `prefire_lf2016` (E52): each cell's fuel class is taken from LANDFIRE
  2016 Remap (`fetch_landfire.py` must have run) instead of the pack's
  LANDFIRE 2022 layer, grouped into the same six classes with the same
  factors; codes outside the six families stay unburnable. Ignition
  cells stay Burning. This is the fuel as mapped before the fire for
  the 2017-2020 fires. It is NOT pre-fire for Chimney 2016: LANDFIRE 2016
  already contains that fire's scar (its fuel-disturbance layer is set
  on 98 % of the final perimeter) and LANDFIRE no longer distributes an
  earlier fuel map. The note written to `scenario.json` says so.
  This variant also writes `layers.json` (FORMATS.md): the full fuel
  model code and the canopy cover and height per cell, which the
  spread-rate rungs of the physics ladder read (E55).
"""
import json
import shutil

import numpy as np
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "data" / "scenarios"
LANDFIRE = ROOT / "data" / "landfire"
# Same grouping as convert_pytorchfire.FBFM40_GROUPS.
FAMILIES = [("Grass", 101, 109), ("GrassShrub", 121, 124), ("Shrub", 141, 149),
            ("TimberUnder", 161, 165), ("TimberLitter", 181, 189), ("Slash", 201, 204)]
VARIANTS = ROOT / "data" / "scenario_variants"


def uniform_fuel(config: dict, fire: str) -> tuple:
    """Set every fuel class's factor to the burnable-cell mean. Returns the
    provenance note for scenario.json and the extra files to write (none)."""
    params = config["model"]["wildfire"]["params"]
    factor = {f["name"]: f["veg_factor"] for f in params["fuels"]}
    counts = Counter(name for name in config["initial"] if name in factor)
    cells = sum(counts.values())
    mean = sum(factor[name] * n for name, n in counts.items()) / cells
    for f in params["fuels"]:
        f["veg_factor"] = mean
    return {
        "name": "uniform_fuel",
        "what": "every fuel class's veg_factor set to the burnable-cell mean of the committed factors",
        "uniform_veg_factor": mean,
        "committed_veg_factors": factor,
        "burnable_cells_by_class": dict(counts),
    }, {}


def prefire_lf2016(config: dict, fire: str) -> tuple:
    """Take each cell's fuel class from LANDFIRE 2016 Remap. Also returns
    `layers.json`: the layers at full detail, row-major like `initial`."""
    layers = np.load(LANDFIRE / fire / "lf2016.npz")
    source = json.loads((LANDFIRE / fire / "lf2016.json").read_text())
    codes = layers["FBFM40"].ravel()
    names = np.full(codes.shape, "Inactive", dtype=object)
    for name, lo, hi in FAMILIES:
        names[(codes >= lo) & (codes <= hi)] = name
    old = np.array(config["initial"], dtype=object)
    assert old.shape == names.shape, f"{fire}: grid size mismatch"
    ignition = old == "Burning"
    names[ignition] = "Burning"
    config["initial"] = names.tolist()
    final_disturbed = float((layers["FDist"].ravel() > 0).mean())
    extras = {"layers.json": {
        "format_version": 1,
        "source": source["landfire_version"],
        "width": config["width"], "height": config["height"],
        "fbfm40": codes.astype(int).tolist(),
        "canopy_cover_pct": layers["CC"].ravel().astype(int).tolist(),
        "canopy_height_dm": layers["CH"].ravel().astype(int).tolist(),
        "canopy_base_height_dm": layers["CBH"].ravel().astype(int).tolist(),
    }}
    return {
        "name": "prefire_lf2016",
        "what": "fuel class per cell from LANDFIRE 2016 Remap FBFM40 instead of the pack's LANDFIRE 2022 layer",
        "landfire": source,
        "cells_changed_class": float(np.mean(names != old)),
        "unburnable_share": float(np.mean(names == "Inactive")),
        "fuel_disturbance_share_of_grid": final_disturbed,
        "prefire": fire != "Chimney_2016",
        "caveat": ("LANDFIRE 2016 already contains the 2016 Chimney scar; this is not a pre-fire map for this fire"
                   if fire == "Chimney_2016" else None),
    }, extras


BUILDERS = {"uniform_fuel": uniform_fuel, "prefire_lf2016": prefire_lf2016}


def build(variant: str) -> None:
    edit = BUILDERS[variant]
    for src in sorted(p for p in SCENARIOS.iterdir() if p.is_dir()):
        dst = VARIANTS / variant / src.name
        dst.mkdir(parents=True, exist_ok=True)
        config = json.loads((src / "config.json").read_text())
        note, extras = edit(config, src.name)
        scenario = json.loads((src / "scenario.json").read_text())
        scenario["provenance"]["variant"] = note
        (dst / "config.json").write_text(json.dumps(config))
        (dst / "scenario.json").write_text(json.dumps(scenario, indent=1))
        shutil.copyfile(src / "truth.json", dst / "truth.json")
        for name, content in extras.items():
            (dst / name).write_text(json.dumps(content))
        for extra in ("station_hourly.json", "containment.json", "weather.json"):
            if (src / extra).exists():
                shutil.copyfile(src / extra, dst / extra)
        shown = {k: v for k, v in note.items()
                 if k in ("uniform_veg_factor", "cells_changed_class", "unburnable_share", "prefire")}
        print(f"{variant}/{src.name}: {json.dumps(shown)}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in BUILDERS:
        sys.exit(f"usage: make_fuel_variants.py {{{'|'.join(BUILDERS)}}}")
    build(sys.argv[1])
