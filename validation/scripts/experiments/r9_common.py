#!/usr/bin/env python
"""Shared pieces for the Round 9 experiments (E63 on), pre-registered in
`validation/TEST_PLAN.md` from v3.0.

Round 9 judges forecasters one, two and three observations ahead, on
everything that burned since the forecast was issued (`lead.rs`). A
forecaster here is a list of **windows** per lead: one forecast scored at
one lead, as the binary writes it (`obs_growth`, `fc_growth`, the
tolerant counts, `cumulative_iou`, ...). Scores are pooled over windows:
sum the counts, then divide.

The model's windows are E61's reports (`exp61_lead_time/`, the rebuilt
forecast mode, five seeds). The no-model forecasters' windows come from
`wildfire_smc ... nulls` with `SMC_LEAD` set (the `forecast_rings` block).
"""
import json
import math
import statistics

import r6_common as _r6
import r8_common as c

VARIANT = "prefire_lf2016"
LEADS = (1, 2, 3)
NOT_PREFIRE = {"Chimney_2016"}
GATE = 0.05
E61_DIR = c.EXP / "exp61_lead_time"


def old_clock_only():
    """For the Round 9 scripts written before E77 that move the weather or the FEDS times themselves (E67's 34 h,
    as an argument or a constant). The pack is on the satellite's clock now (`scripts/restamp_pack.py`), where
    that would move them twice, so such a script stops unless it is reading the pack as it was
    (`CELLA_PACK_CLOCK=v2`, the copy under `data/clock_v2`). The scripts that hand the shift to the binary as a
    knob need no call: the binary refuses the knob on a re-stamped scenario."""
    sc = json.loads((c.scenario_root(VARIANT) / c.FIRES[0] / "scenario.json").read_text())
    if sc["format_version"] != 2:
        raise SystemExit("this script applies E67's time shift itself, and the pack is now on the real clock "
                         "(format 3, E77). Run it with CELLA_PACK_CLOCK=v2 to read the pack as it was.")


def name(fire):
    return fire.split("_")[0] + ("*" if fire in c.HOLDOUT else "") + (" (not pre-fire)" if fire in NOT_PREFIRE else "")


def _ratio(num, den):
    return num / den if den > 0 else None


def pool(windows):
    """Pooled scores of one forecaster at one lead (as `lead.rs::summarise`),
    plus the pooled growth ratio: all the fire it forecast over all that burned."""
    tot = lambda k: sum(w[k] for w in windows)  # noqa: E731
    obs, fc, hit = tot("obs_growth"), tot("fc_growth"), tot("hit")
    p, r = _ratio(tot("fc_near_target"), fc), _ratio(tot("target_near_fc"), obs)
    if p is None or r is None:
        f1 = None
    else:
        f1 = 2 * p * r / (p + r) if p + r > 0 else 0.0
    logs = [abs(math.log(w["fc_growth"] / w["obs_growth"])) for w in windows
            if w["fc_growth"] > 0 and w["obs_growth"] > 0]
    return {
        "windows": len(windows), "f1": f1, "precision": p, "recall": r,
        "iou": _ratio(hit, obs + fc - hit), "growth_ratio": _ratio(fc, obs),
        "abs_log_growth": statistics.mean(logs) if logs else None, "log_windows": len(logs),
        "cum_iou": statistics.mean(w["cumulative_iou"] for w in windows) if windows else None,
    }


def with_history(windows):
    """The forecasts issued from an observed perimeter after the ignition:
    the ones a forecaster that carries the fire's own growth forward has
    something to carry."""
    return [w for w in windows if w["issued_hours"] > 0]


def model_windows(fire, arm="consensus"):
    """E61's windows for the model: `{lead: [windows of seed 0, ..., seed 4]}`."""
    out = {lead: [] for lead in LEADS}
    for seed in range(5):
        rep = json.loads((E61_DIR / f"{fire}_lead3_seed{seed}.json").read_text())
        assert rep["state_correction"] == "fresh" and rep["seed_rim"] == "recent", fire
        for a in rep["lead"]["arms"]:
            if a["arm"] == arm:
                out[a["lead"]].append(a["windows"])
    return out


def over_seeds(per_seed_windows, keep=lambda ws: ws):
    """Pool each seed's windows, then mean and sd of every score over seeds."""
    pooled = [pool(keep(ws)) for ws in per_seed_windows]
    out = {}
    for k in pooled[0]:
        vals = [p[k] for p in pooled if p[k] is not None]
        out[k] = (statistics.mean(vals), statistics.stdev(vals) if len(vals) > 1 else 0.0) if vals else (None, None)
    return out


def run_rings(out_dir, fire, env):
    """One `nulls` run with a `forecast_rings` block. Returns the report and
    `{(arm, lead): windows}`."""
    rep = _r6.run_nulls(out_dir, fire, env=env, argv_prefix=c.NICE_PREFIX, scenario_root=c.scenario_root(VARIANT))
    return rep, ring_windows(rep)


def ring_windows(rep):
    block = rep["forecast_rings"]
    for a in block["arms"]:
        # The binary's own pooled score is the one this module recomputes.
        mine = pool(a["windows"])["f1"]
        assert (mine is None and a["pooled_f1_tol"] is None) or abs(mine - a["pooled_f1_tol"]) < 1e-12, a["arm"]
    return {(a["arm"], a["lead"]): a["windows"] for a in block["arms"]}


def check_against_e61(fire, rings, arms=("ring", "rim", "persistence")):
    """The observed-area rings and "no growth" are E61's, window for window."""
    rep = json.loads((E61_DIR / f"{fire}_lead3_seed0.json").read_text())
    e61 = {(a["arm"], a["lead"]): a["windows"] for a in rep["lead"]["arms"]}
    for arm in arms:
        for lead in LEADS:
            assert rings[(arm, lead)] == e61[(arm, lead)], f"{fire} {arm} lead {lead} is not E61's"


def num(v, signed=False):
    if v is None:
        return "n/a"
    return f"{v:+.3f}" if signed else f"{v:.3f}"


def pm(pair):
    return "n/a" if pair[0] is None else f"{pair[0]:.3f} ± {pair[1]:.3f}"


def gate_row(diffs):
    """`diffs`: `{fire: forecaster minus reference}` on the pre-fire fires."""
    above = [f.split("_")[0] for f, d in diffs.items() if d > GATE]
    below = [f.split("_")[0] for f, d in diffs.items() if d < -GATE]
    return above, below, len(above) >= 3 and not below
