#!/usr/bin/env python3
"""Build scenario variants that differ from the committed scenarios only
in their fuel inputs. Variants land in
`validation/data/scenario_variants/<variant>/<fire>/` in the same format
(FORMATS.md) and are gitignored like every other input.

    validation/.venv/bin/python validation/scripts/make_fuel_variants.py uniform_fuel

Variants:

- `uniform_fuel` (E51): every fuel class gets the same `veg_factor`, the
  mean of the committed factors over that fire's burnable cells. The cell
  types, the unburnable (`Inactive`) cells, the ignition, terrain, wind
  and truth are untouched, and because the mean is preserved a given `p0`
  means the same average ignition probability as before. Only the fuel
  map's *spatial pattern* is removed.
"""
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "data" / "scenarios"
VARIANTS = ROOT / "data" / "scenario_variants"


def uniform_fuel(config: dict) -> dict:
    """Set every fuel class's factor to the burnable-cell mean. Returns the
    provenance note for scenario.json."""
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
    }


BUILDERS = {"uniform_fuel": uniform_fuel}


def build(variant: str) -> None:
    edit = BUILDERS[variant]
    for src in sorted(p for p in SCENARIOS.iterdir() if p.is_dir()):
        dst = VARIANTS / variant / src.name
        dst.mkdir(parents=True, exist_ok=True)
        config = json.loads((src / "config.json").read_text())
        note = edit(config)
        scenario = json.loads((src / "scenario.json").read_text())
        scenario["provenance"]["variant"] = note
        (dst / "config.json").write_text(json.dumps(config))
        (dst / "scenario.json").write_text(json.dumps(scenario, indent=1))
        shutil.copyfile(src / "truth.json", dst / "truth.json")
        for extra in ("station_hourly.json", "containment.json"):
            if (src / extra).exists():
                shutil.copyfile(src / extra, dst / extra)
        print(f"{variant}/{src.name}: {json.dumps({k: v for k, v in note.items() if k == 'uniform_veg_factor'})}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in BUILDERS:
        sys.exit(f"usage: make_fuel_variants.py {{{'|'.join(BUILDERS)}}}")
    build(sys.argv[1])
