#!/usr/bin/env python
"""End a pack scenario at the last observation its truth can be trusted to (TEST_PLAN v3.30, ticket DS-036).

"Bear 2020" in the six-fire pack is the first three weeks of the North Complex. The pack's masks stop growing
after the observation of 2 September 2020 (50.2 km2, then 0.5 km2 more in eight days) while the fire itself went
on to 87 km2 by the 8th and 262 km2 by the 10th in the same grid (E67, against FEDS). The last eight observations
score forecasts against a fire that had not stopped. The operator's decision of 2026-11-19: end Bear there.

For each scenario directory of the fire under `data/scenarios/` and `data/scenario_variants/*/`:

  truth.json     `observed_at` cut to the first KEEP entries; cells that first burn after the last kept
                 observation become -1 (never observed in the kept record)
  scenario.json  `wind` cut to the same entries; a `trimmed` note says what was dropped and why

Nothing else is touched (`weather.json`, `feds.json` and the station log run past the end and are read only up
to it). The whole record stays under `data/clock_v2/`. `convert_pytorchfire.py` applies the same cut. Running
this twice changes nothing.

Usage: python trim_pack.py [--apply]
"""
import argparse
import json
import os
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
KEEP = {"Bear_2020": 15}          # observations kept: the pack's masks of 19 August to 2 September 2020
WHY = {"Bear_2020": "the pack's masks stop growing after 2 September 2020 while the fire (the North Complex) did "
                    "not (validation E67); TEST_PLAN v3.30"}


def trim(scenario: dict, truth: dict, keep: int, why: str) -> bool:
    """Cut both in place. False if there was nothing to cut."""
    n = len(truth["observed_at"])
    if n <= keep:
        return False
    last = truth["observed_at"][keep - 1]
    truth["observed_at"] = truth["observed_at"][:keep]
    truth["arrival_hours"] = [a if a <= last else -1.0 for a in truth["arrival_hours"]]
    scenario["wind"] = scenario["wind"][:keep]
    scenario["trimmed"] = {"observations_kept": keep, "observations_dropped": n - keep, "why": why,
                           "by": "validation/scripts/trim_pack.py"}
    return True


def write(path: Path, obj, indent=None):
    tmp = path.with_suffix(path.suffix + ".trim")
    tmp.write_text(json.dumps(obj, indent=indent))
    os.replace(tmp, path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    for fire, keep in KEEP.items():
        for d in sorted([DATA / "scenarios" / fire, *(DATA / "scenario_variants").glob(f"*/{fire}")]):
            if not (d / "scenario.json").exists():
                continue
            sc, truth = json.loads((d / "scenario.json").read_text()), json.loads((d / "truth.json").read_text())
            before = len(truth["observed_at"])
            if trim(sc, truth, keep, WHY[fire]):
                if args.apply:
                    write(d / "truth.json", truth)
                    write(d / "scenario.json", sc, indent=1)
                print(f"{'trimmed' if args.apply else 'would trim'} {d.relative_to(DATA)}: {before} -> {keep} "
                      "observations")
            else:
                print(f"{d.relative_to(DATA)}: already {before} observations")
