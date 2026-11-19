#!/usr/bin/env python
"""Shared runner for the Round 6 experiments. Reuses the Round 5 constants
(`BIN`, `FIRES`, `HOLDOUT`, `EXP`) from `r5_common` rather than duplicating
them, and adds `run_nulls` for `wildfire_smc`'s `nulls` mode (E41): a single
run per fire that reports persistence, the Circle and all three Ellipse
variants at once, so there is no "config" axis to loop over the way
`r5_common.run` loops over ensemble settings.
"""
import json
import os
import subprocess

from r5_common import BIN, EXP, FIRES, HOLDOUT, VAL, pack_data

__all__ = ["BIN", "EXP", "FIRES", "HOLDOUT", "VAL", "run_nulls"]


def run_nulls(out_dir, fire, env=None, argv_prefix=(), scenario_root=None):
    """One `wildfire_smc <fire> 0 nulls <out.json>` run. Returns the parsed
    report (all of persistence/Circle/Ellipse-×3, every observation) plus
    the wall time the binary itself measured.

    `argv_prefix` (default empty) is prepended to the argv verbatim --
    e.g. `["nice", "-n", "10"]` for a caller that needs the child niced
    (r7_common.check_binary_git()'s diagnostic run). No Round 6 script
    passes it, so their behaviour is exactly what it was before this
    parameter existed.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = out_dir / f"{fire}_nulls.json"
    full_env = {**os.environ, **(env or {})}
    # scenario_root: Round 8's scenario-variant directory (r8_common); None =
    # the committed scenarios, which is what every earlier caller gets.
    root = scenario_root if scenario_root is not None else pack_data() / "scenarios"
    argv = [*argv_prefix, str(BIN), str(root / fire), "0", "nulls", str(rep)]
    subprocess.run(
        argv,
        check=True,
        capture_output=True,
        env=full_env,
    )
    r = json.loads(rep.read_text())
    print(
        f"{fire:14s} nulls  {r['wall_time_secs']:5.1f}s | mean IoU "
        f"persistence {r['mean_persistence_iou']:.3f} circle {r['mean_radial_iou']:.3f} "
        f"ellipse_era5 {r['mean_ellipse_era5_iou']:.3f} era5x3 {r['mean_ellipse_era5x3_iou']:.3f} "
        f"era5_centred {r['mean_ellipse_era5_centred_iou']:.3f} (post-hoc) "
        f"station {r['mean_ellipse_station_iou']}",
        flush=True,
    )
    return r
