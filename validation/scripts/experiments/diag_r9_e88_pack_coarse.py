#!/usr/bin/env python
"""Before E88's result is read (not pre-registered): is it the grid?

E76 (30 m, the pack's masks): a table reading distance x the model's probability gains +0.008 to +0.068 over
distance alone at one observation ahead. E88's pilot (125 m, FEDS's perimeters, gridMET wind, the same fires):
+0.002. Three things changed at once. This changes one: the pack's own scenarios (`prefire_lf2016`, its masks,
its wind) coarsened four-fold to 120 m, the model run on them, the same leave-one-fire-out tables.

Coarsening, per 4 x 4 block: fuel class = the most common class of the block (Inactive included); elevation =
mean; a cell has burned by an observation when at least half its sixteen sub-cells have; ticks a day 50 / 4
(12.5), so one cell per tick is still 1.5 km a day. Ignition = burned at the first observation.

Usage: python diag_r9_e88_pack_coarse.py --bin PATH
"""
import argparse
import json
import os
import statistics
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp_r9_e88 as e88  # noqa: E402
import r5_common as r5  # noqa: E402
import r8_common as c  # noqa: E402
import r9_common as r9  # noqa: E402

K = 4
VARIANT = "pack120"


def coarsen(fire):
    src, dst = c.VARIANTS / r9.VARIANT / fire, c.VARIANTS / VARIANT / fire
    if (dst / "scenario.json").exists():
        return
    sc = json.loads((src / "scenario.json").read_text())
    cfg = json.loads((src / "config.json").read_text())
    truth = json.loads((src / "truth.json").read_text())
    h, w = cfg["height"], cfg["width"]
    hh, ww = h // K, w // K
    blocks = lambda a: a[:hh * K, :ww * K].reshape(hh, K, ww, K).swapaxes(1, 2).reshape(hh, ww, K * K)  # noqa: E731
    arr = blocks(np.array(truth["arrival_hours"]).reshape(h, w))
    arr = np.where(arr < 0, np.inf, arr)
    half = np.sort(arr, axis=2)[:, :, K * K // 2 - 1]            # the time by which half the block has burned
    half = np.where(np.isfinite(half), half, -1.0)
    names = blocks(np.array(cfg["initial"], dtype=object).reshape(h, w))
    fuel = np.array([[Counter(x for x in names[i, j] if x != "Burning").most_common(1)[0][0]
                      if any(x != "Burning" for x in names[i, j]) else "Burning" for j in range(ww)]
                     for i in range(hh)], dtype=object)
    fuel[half == 0.0] = "Burning"
    elev = blocks(np.array(cfg["model"]["wildfire"]["env"]["elevation"]).reshape(h, w)).mean(2)
    cfg.update(width=ww, height=hh, initial=fuel.ravel().tolist())
    cfg["model"]["wildfire"]["params"]["cell_size"] = sc["grid"]["cell_size_m"] * K
    cfg["model"]["wildfire"]["env"]["elevation"] = elev.ravel().tolist()
    sc["grid"].update(width=ww, height=hh, cell_size_m=sc["grid"]["cell_size_m"] * K)
    sc["steps_per_hour"] = sc["steps_per_hour"] / K
    sc["provenance"]["variant"]["coarsened"] = f"{K}x{K} blocks by diag_r9_e88_pack_coarse.py"
    truth["arrival_hours"] = half.ravel().tolist()
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "scenario.json").write_text(json.dumps(sc, indent=1))
    (dst / "config.json").write_text(json.dumps(cfg))
    (dst / "truth.json").write_text(json.dumps(truth))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bin", required=True)
    args = ap.parse_args()
    fires = [f for f in c.FIRES if f not in r9.NOT_PREFIRE]
    for f in fires:
        coarsen(f)
    out = c.EXP / "exp88_pack120"
    work = [(f, s, out / f"{f}_lead3_seed{s}.json") for f in fires for s in (0, 1)]

    def one(job):
        f, s, rep = job
        if rep.exists():
            return
        rep.parent.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, **r5.BASE_ENV, **e88.ENV, "SMC_SEED": str(s), "RAYON_NUM_THREADS": "2"}
        subprocess.run([*c.NICE_PREFIX, args.bin, str(c.VARIANTS / VARIANT / f), "32", "assim", str(rep)],
                       check=True, capture_output=True, env=env)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, work))
    data = {f: [e88.load(out / f"{f}_lead3_seed{s}.json", VARIANT, f) for s in (0, 1)] for f in fires}
    print("| Fire | Gain at one observation ahead, 120 m (two seeds) | Raw map's skill | Distance table's skill |")
    print("|---|---|---|---|")
    gains = []
    for f in fires:
        s = e88.score(data, [x for x in fires if x != f], [f])[f][1]
        gains.append(s["both"] - s["distance"])
        print(f"| {r9.name(f)} | {gains[-1]:+.3f} | {s['raw']:+.3f} | {s['distance']:+.3f} |")
    print(f"mean gain {statistics.mean(gains):+.4f}")
