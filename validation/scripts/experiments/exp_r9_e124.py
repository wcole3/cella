#!/usr/bin/env python
"""E124 (Round 9, DS-063): a daily rate shock per member. TEST_PLAN v3.63.

The third speculative change to the library. In the standing runs the model's map is far too sure of itself: where
it says over nine in ten, four in ten burn; half of the cells that burn had exactly zero, most of them more than a
kilometre from the moving edge. Members of one ensemble share an edge and, after resampling, nearly a rate.

The change (`cella_lib/src/wildfire/driver.rs`): `rate_noise_sd` (s). Each day a member's spread probability is
multiplied by a lognormal factor of mean one and log standard deviation s, drawn from the member's seed and the
day. s = 0 is the standing behaviour, to the last digit.

Arms: `s05` (s = 0.5), `s10` (s = 1.0).

Usage: python exp_r9_e124.py --scan [--arm A] | --promote ARM | --pack ARM | --score SET | --table SET
Writes: results/experiments/exp124_*.json
"""
import exp_r9_e123 as e123

e123.CFG = {"stem": "exp124_rate_noise",
            "arms": {"s05": {"SMC_RATE_NOISE": "0.5"}, "s10": {"SMC_RATE_NOISE": "1.0"}}}

if __name__ == "__main__":
    e123.main(__doc__)
