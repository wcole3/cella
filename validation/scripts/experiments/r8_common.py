#!/usr/bin/env python
"""Shared runner for the Round 8 experiments (E51 on), pre-registered in
`validation/TEST_PLAN.md` v2.0, section 9.

Round 8 changes the *inputs* (fuel map, weather), not only `SMC_*` knobs,
so a job names the scenario directory it runs on. Everything else is
Round 7's (`r7_common`, imported, not copied): the same shared-machine
rules (2 workers, `nice -n 10`, load gate), the same refusal to run a
dirty or stale binary, the same per-fire mean/sd summariser and verdict
wording.

A job is `(fire, label, env, members, mode, variant)`. `variant` is
`None` for the committed scenarios (`validation/data/scenarios`) or the
name of a directory under `validation/data/scenario_variants/`.
"""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import r5_common as _r5
import r7_common as _r7
from r5_common import BIN, EXP, FIRES, HOLDOUT, VAL
from r7_common import NICE_PREFIX, arg_parser, fire_stats, summary_table, verdict

__all__ = [
    "BIN", "EXP", "FIRES", "HOLDOUT", "VAL", "SCENARIOS", "VARIANTS", "NICE_PREFIX",
    "arg_parser", "fire_stats", "summary_table", "verdict",
    "scenario_root", "dry_run", "run_all",
]

SCENARIOS = VAL / "data" / "scenarios"
VARIANTS = VAL / "data" / "scenario_variants"


def scenario_root(variant):
    """The directory holding `<fire>/` for a job's `variant`."""
    return SCENARIOS if variant is None else VARIANTS / variant


def dry_run(jobs, out_json):
    """Print every job's env and argv; launch nothing."""
    out_dir = EXP / out_json.replace(".json", "")
    print(f"[dry-run] {len(jobs)} job(s) -> {out_json} (raw reports under {out_dir})")
    for fire, label, env, members, mode, variant in jobs:
        env_str = " ".join(f"{k}={v}" for k, v in {**_r5.BASE_ENV, **env}.items())
        argv = [*NICE_PREFIX, str(BIN), str(scenario_root(variant) / fire), str(members), mode,
                str(out_dir / f"{fire}_{label}.json")]
        print(f"  {fire:14s} {label:24s} mode={mode:6s} members={members:3d} variant={variant}")
        print(f"    env: {env_str}")
        print(f"    cmd: {' '.join(argv)}")


def _run(out_dir, job):
    fire, label, env, members, mode, variant = job
    row = _r5.run(out_dir, fire, label, env, members, mode,
                  argv_prefix=NICE_PREFIX, scenario_root=scenario_root(variant))
    row["variant"] = variant or "committed"
    return row


def run_all(jobs, out_json, workers=2, load_gate=8.0, gate_sleep=600):
    """Round 7's `run_all` with a scenario directory per job: load gate,
    then the binary_git / dirty-tree check, then the batch. Writes the
    rows to `out_json` and a `..._summary.json` beside it."""
    out_dir = EXP / out_json.replace(".json", "")
    load_start = _r7.wait_for_load(load_gate, gate_sleep)
    _r7.check_binary_git()
    print(f"[r8] batch start: {len(jobs)} job(s), workers={workers}, load(1m)={load_start:.2f}", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(lambda j: _run(out_dir, j), jobs))
    wall_s = time.time() - t0
    load_end = _r7.load_1min()
    (EXP / out_json).write_text(json.dumps(rows, indent=1))
    summary = {
        "out_json": out_json, "n_jobs": len(jobs), "workers": workers, "wall_s": round(wall_s, 1),
        "load_1min_start": load_start, "load_1min_end": load_end,
        "binary_git": rows[0]["binary_git"] if rows else "unknown",
    }
    (EXP / out_json.replace(".json", "_summary.json")).write_text(json.dumps(summary, indent=1))
    print(f"[r8] batch done: {len(jobs)} job(s), {wall_s:.1f}s, load(1m) {load_start:.2f} -> {load_end:.2f}",
          flush=True)
    return rows, summary
