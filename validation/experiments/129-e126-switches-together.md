# E126 — the three speculative switches together · MIXED (not a gate; three predictions of four failed, two of them because the result was better than predicted) — the weather rate, the relit edge and the daily shock in one run give, on 37–44 unseen FEDS fires, the map as issued +0.14, +0.15, +0.16 over the standing runs and the model table +0.010, +0.012, +0.010, more than any switch alone; the model's own map reaches "no growth" at three days (+0.009) for the first time. On the pack's five fires the same run is worse than the weather rate alone

_Round 9 (2026-11-21) · 235 scan runs (47 training fires × five seeds), 220 on the fires of 2020–2021, 25 on the pack at 120 m · library changes `ee17ed2`, `d3c5f39` (reverted after the runs) · runner `exp_r9_e126.py` · results `exp126_together_*_scores.json` · plan TEST_PLAN v3.64 · ticket DS-063_

**In short.** Three changes to the simulated fire were tried one at
a time: a spread rate that follows the weather (E122, helped the
recalibrated forecast), part of the quiet edge kept alight (E123,
did not help), and a random daily jump in each simulated fire's
rate (E124, helped the map as the model issues it). All three in
one run: on fires none of them was tuned on, both readings improve
at once, and the recalibrated forecast improves by more than with
the weather rate alone. On the campaign's own five fires the
combination is worse than the weather rate alone, as the random
jump was by itself.

**Question.** Do the three switches add, or get in each other's
way?

**Design.** One arm, `all`: E122's `gene` (window's own weather,
gain a gene on [0, 3]), E123's `b8_q10`, E124's `s10`. Read against
the standing runs and against each switch's own runs (`rate`,
`rim`, `noise`). Not a gate (v3.63, v3.64).

**Result, the fires of 2020–2021.** Arm minus the standing runs,
fire by fire: median, fires above.

| Arm | Read as | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| rate | map as issued | +0.0272, 30 of 44 | +0.0498, 30 of 44 | +0.0410, 29 of 44 |
| rim | map as issued | +0.0107, 27 of 44 | +0.0021, 24 of 44 | −0.0078, 21 of 44 |
| noise | map as issued | +0.1323, 44 of 44 | +0.1455, 44 of 44 | +0.1576, 44 of 44 |
| **all** | **map as issued** | **+0.1365**, 39 of 44 | **+0.1549**, 33 of 44 | **+0.1586**, 31 of 44 |
| rate | model table | +0.0061, 29 of 39 | +0.0075, 29 of 38 | +0.0051, 27 of 37 |
| rim | model table | +0.0004, 20 of 39 | +0.0009, 20 of 38 | +0.0012, 21 of 37 |
| noise | model table | −0.0013, 15 of 39 | +0.0002, 19 of 38 | −0.0004, 18 of 37 |
| **all** | **model table** | **+0.0105**, 27 of 39 | **+0.0124**, 27 of 38 | **+0.0105**, 27 of 37 |

`all` minus each alone, fire by fire (same fires):

| Alone | Read as | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| rate | map as issued | +0.1228, 42 of 44 | +0.1107, 36 of 44 | +0.1043, 34 of 44 |
| noise | map as issued | +0.0495, 27 of 44 | +0.0576, 26 of 44 | +0.0467, 25 of 44 |
| rate | model table | +0.0009, 21 of 39 | +0.0001, 19 of 38 | +0.0022, 21 of 37 |
| noise | model table | +0.0094, 30 of 39 | +0.0126, 29 of 38 | +0.0141, 27 of 37 |

Levels, median over fires:

| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Model table over the distance table | Expected count against true gain (rank correlation) |
|---|---|---|---|---|---|
| Standing | −0.165, −0.300, −0.295 | 0.434, 0.333, 0.273 | 0.386, 0.381, 0.409 | +0.006, +0.004, +0.002 | +0.649, +0.637, +0.619 |
| rate | −0.166, −0.208, −0.172 | 0.423, 0.326, 0.278 | 0.412, 0.429, 0.453 | +0.012, +0.012, +0.012 | +0.676, +0.684, +0.666 |
| rim | −0.151, −0.219, −0.191 | 0.383, 0.254, 0.199 | 0.401, 0.409, 0.432 | +0.006, +0.004, +0.001 | +0.575, +0.595, +0.553 |
| noise | −0.033, −0.135, −0.096 | 0.391, 0.334, 0.278 | 0.445, 0.431, 0.472 | +0.003, +0.002, +0.002 | +0.630, +0.634, +0.618 |
| **all** | **−0.031, −0.057, +0.009** | **0.319, 0.217, 0.177** | **0.478, 0.483, 0.539** | **+0.010, +0.011, +0.015** | **+0.688, +0.730, +0.723** |

**The training fires (scan).** Map as issued: `all` +0.146,
+0.135, +0.125 (37–43 of 47); against `noise` alone +0.009, +0.012,
−0.011. Model table: `all` +0.0042, +0.0062, +0.0082 (`rate`
+0.0038, +0.0051, +0.0059).

**The pack, 120 m (five fires).** Map as issued: `all` −0.019,
−0.062, −0.066 against the standing runs (above on one or two
fires). Model table: `all` −0.003, −0.002, −0.000; `rate` alone
+0.009, +0.009, +0.008; `all` minus `rate` −0.014, −0.016, −0.025
(above on none or one).

**Predictions, scored.** Written after the three scans and before
this run.

| # | Prediction | Outcome |
|---|---|---|
| 1 | In the scan the map as issued under `all` is above each switch alone at every lead | **failed** at three days against `noise` (−0.011); above elsewhere |
| 2 | The model table's change under `all` is within 0.002 of `rate` alone at every lead on the test fires | **failed**: the median changes are +0.0105, +0.0124, +0.0105 against +0.0061, +0.0075, +0.0051. Fire by fire the difference is +0.0009, +0.0001, +0.0022, above on about half |
| 3 | The share of burned cells given exactly zero is at or below `rim` alone at every lead | held: 0.32, 0.22, 0.18 against 0.38, 0.25, 0.20 |
| 4 | The map as issued is still below zero skill at the median at every lead on the test fires | **failed** at three days: +0.009 |

**Why.**

- *Why they add on FEDS fires.* They act on different errors. The
  weather rate orders a fire's days (rank correlation of the
  expected count with the true gain +0.69 to +0.73, the highest of
  any run in the campaign); the shock takes the certainty off the
  cells just outside the perimeter; the relit edge and the shock
  put some chance where there was none (zeros 0.43 to 0.32 at one
  day). With the shock on, the relit edge's own noise on the amount
  is no longer the only noise and its cost to the order is gone.
- *Why the table gains more than with the rate alone.* Read as
  medians of changes it does (+0.010 to +0.012 against +0.005 to
  +0.008); read fire by fire the two are level on half the fires
  and `all` is ahead on the rest. The gain is concentrated in
  fires where the standing table was weak. Not a clean separation;
  the two readings are both given.
- *Why the pack loses.* As in E124: the pack's map was already
  useful as issued and the shock blurs it. Here the blur costs the
  weather rate's whole gain on the table.

**Questions this raises, and what would answer them.**

1. *Which part of `all` does the table's extra gain come from?*
   The arm without the relit edge (rate + shock) and without the
   shock (rate + rim): two runs of 235 + 220.
2. *FEDS fires gain and the pack loses: the truth or the fires?*
   The shock and `all` on the second record's 76 fires (flown and
   filed truth at 125 m).
3. *Would a learnt shock size do both?* A gene for s: fires where
   the map is already calibrated would keep s small.

**What this means for the library.** The weather rate and the
shock are proposed together; the relit edge is not (E123), and
whether it earns its place inside the combination is question 1.
The pack's result is the reason the shock's default is off.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
simulator in the file reports a probability score of its own map:
ELMFIRE and Cell2Fire report perimeter overlap on single fires
(Cell2Fire F1 0.83 on Dogrib), the pack's PyTorchFire Jaccard 0.408
to 0.525, the neural automaton of Zhenirovskyy and co-authors 2026
a 20-day mean IoU of 0.52 to 0.74 on the pack's masks; learned
next-day models report ranking scores (Next Day Wildfire Spread:
PR-AUC 28.4 against persistence 11.5; WildfireSpreadTS: best
average precision 0.372). Ours here: Brier skill of the model's
own map against "no growth", −0.03, −0.06, +0.01 with the three
switches (−0.17 to −0.30 standing); of a table reading it, +0.010
to +0.015 over a distance table (+0.002 to +0.006 standing).

**Disclosures.** Not a gate. The weather rate is fed the window's
own weather (a bound; E125 feeds it a forecast). The arm contains
the relit edge, which failed its own gate after this run was
registered. Each switch's setting was picked on the training fires.
One arm; no arm leaves a switch out. Pack fires: five.

**Provenance.** Scan 235 runs, test fires 220, pack 25, two
workers, binary `00b1570`. Pre-registration `00b1570`.
