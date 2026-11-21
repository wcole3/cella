# E124 — a daily rate shock per member · POSITIVE for the map as issued, with a cost on the pack (gate passes at three leads of three; two predictions of five failed) — a lognormal factor on each member's spread probability, drawn afresh each day with log standard deviation 1, raises the Brier skill of the model's own map by +0.13, +0.15, +0.16 on every one of 44 unseen FEDS fires and leaves the table that reads the map where it was; the map is still below "no growth" (−0.03, −0.14, −0.10), and on the pack's five fires the table falls by 0.007 to 0.009

_Round 9 (2026-11-20/21) · 470 scan runs (47 training fires × two arms × five seeds), 220 on the fires of 2020–2021, 25 on the pack at 120 m · library change `cella_lib/src/wildfire/driver.rs` (commit `d3c5f39`; reverted after the runs) · runner `exp_r9_e124.py` · results `exp124_rate_noise_*_scores.json` · plan TEST_PLAN v3.63 · ticket DS-063_

**In short.** The simulated fires in one forecast all spread at
nearly the rate the filter settled on, so the forecast map is far
too sure of itself: where it says "over nine in ten" four in ten
burn. We made each simulated fire's rate jump up or down at random
each day. The map as the model issues it improved on every unseen
fire, at every lead, by a large amount. It carries no new
information: a table that recalibrates the map scores the same with
or without the jumps. On the campaign's five fires, where the map
was already useful, the jumps cost the table a third of its
advantage. A setting for someone who uses the map as issued; not
for someone who recalibrates it.

**Question.** Is the model's map poor as issued because its
members agree too much about how fast the fire will go?

**The change.** `WildfireDriver::rate_noise_sd` (s): each simulated
day a member's spread probability is multiplied by exp(s n − s²/2),
n a standard normal drawn statelessly from the member's seed and
the day (mean one). s = 0 draws nothing and the binary reproduces
three standing reports to the last digit.

**Result.** The model's map as issued, Brier skill against "no
growth": arm minus the standing runs, fire by fire. Median, fires
above; \* clears the bar (+0.02 on 60 %).

| Sample | Arm | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| Scan, 47 training fires | s = 0.5 | +0.0630, 47 of 47 \* | +0.0537, 45 of 47 \* | +0.0603, 45 of 47 \* |
| Scan | s = 1.0 | +0.1314, 46 of 47 \* | +0.1419, 45 of 47 \* | +0.1524, 45 of 47 \* |
| **Fires of 2020–2021** | s = 1.0 (promoted) | **+0.1323**, 44 of 44 \* | **+0.1455**, 44 of 44 \* | **+0.1576**, 44 of 44 \* |
| Pack, 120 m (not a gate) | s = 1.0 | +0.0165, 3 of 5 | −0.0145, 1 of 5 | −0.0262, 2 of 5 |

The model table (distance × the model's probability, tables from
the arm's own training runs), same differences:

| Sample | Arm | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| Scan | s = 0.5 | −0.0004, 19 of 45 | −0.0004, 20 of 42 | −0.0004, 19 of 40 |
| Scan | s = 1.0 | −0.0002, 19 of 45 | +0.0002, 21 of 42 | +0.0010, 22 of 40 |
| **Fires of 2020–2021** | s = 1.0 | −0.0013, 15 of 39 | +0.0002, 19 of 38 | −0.0004, 18 of 37 |
| Pack (not a gate) | s = 1.0 | −0.0094, 0 of 5 | −0.0069, 1 of 5 | −0.0085, 1 of 5 |

**The gate** (the map as issued gains +0.02 on 60 % of fires at two
leads or more, and the model table is no more than 0.003 lower at
any lead): three leads of three; the table within 0.0013.
**Passes.**

Levels on the fires of 2020–2021, median over fires:

| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Expected count against true gain (rank correlation) |
|---|---|---|---|---|
| Standing | −0.165, −0.300, −0.295 | 0.434, 0.333, 0.273 | 0.386, 0.381, 0.409 | +0.649, +0.637, +0.619 |
| s = 1.0 | −0.033, −0.135, −0.096 | 0.391, 0.334, 0.278 | 0.445, 0.431, 0.472 | +0.630, +0.634, +0.618 |

For scale: the same map with its ten probability columns
recalibrated on other fires scores +0.12 to +0.16 (v3.63's
diagnostic). The shock recovers about half of the distance from the
map as issued to its recalibrated self.

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | Both arms raise the map's skill at every lead in the scan, s = 1.0 by more | held |
| 2 | The burn share where the map says over nine in ten rises with s | held: 0.35, 0.37, 0.40 to 0.36, 0.40, 0.42 to 0.40, 0.41, 0.46 (scan) |
| 3 | The expected count's rank correlation with the true gain falls with s | **failed** in the scan: it rises (+0.61, +0.59, +0.51 to +0.62, +0.63, +0.56); on the test fires it is level or lower (+0.65 to +0.63 at one day) |
| 4 | The gate passes for the promoted arm | held |
| 5 | The share of burned cells given exactly zero falls by less than 0.05 at one day | **failed** by the third digit in the scan (0.452 to 0.401); held on the test fires (0.434 to 0.391) |

**Why.**

- *Why the map gains so much.* A probability near one that is
  wrong costs a whole squared error. With every member at about
  the same rate, the cells the ensemble reaches are reached by all
  of it. A daily factor with a median of 0.6 and a long upper tail
  leaves some members short and sends a few further: the cells
  just outside the perimeter go from "certain" to "likely", and
  that is where the cells and the errors are.
- *Why the table does not move.* The table already replaces each
  probability column with the share that burned. A change that
  moves cells between columns without ordering them better is
  invisible to it. The shock is calibration, not information.
- *Why the pack loses.* On the pack the map was already above "no
  growth" (+0.06 to +0.20) and the table reading it adds +0.03
  over distance, five to ten times what it adds on FEDS fires. A
  random factor on the rate blurs an ordering that was worth
  something there (Bear −0.011 to −0.021, Buck −0.011 to −0.018,
  Pier −0.007 to −0.009, Brattain −0.006 to −0.007, Ferguson level)
  and that had little to lose on FEDS fires.
- *Why the zeros barely move.* The shock is on the rate; the reach
  of a member in a day is capped by the ticks (twelve cells).
- *Why the map is still below zero.* Where it says over nine in
  ten, 0.43 to 0.47 burn. s = 1 was the top of the range tried.

**Questions this raises, and what would answer them.**

1. *Is there more at a larger s?* Registered as E127 (s = 1.5,
   2.0, training fires).
2. *Is a random spread the right spread?* E122's gain gene spreads
   the members by how they answer the weather and raises the table
   by +0.005 to +0.008; the shock spreads them at random and
   raises the map as issued by +0.13 to +0.16. Together: E126.
3. *What would make the spread right instead of wide?* A daily
   factor whose spread is learnt (a gene for s, weighed by the
   filter on how wide the last days' errors were).
4. *Why does the pack differ?* Its truth is filed perimeters at
   120 m and its fires are large campaign fires; the pack's
   standing map is already calibrated enough to beat "no growth".
   A run of the shock on the second record's fires (flown and
   filed truth, 76 fires) would say whether it is the truth or the
   fires.

**What this means for the library.** Proposed to the operator as an
option of the driver, off by default: process noise on the rate, a
standard piece of an ensemble forecaster that the driver lacks. The
evidence is for callers that use the probability map as issued; a
caller that recalibrates gains nothing and, on the pack, loses.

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
own map against "no growth" on 44 unseen fires, −0.17 to −0.30
standing and −0.03 to −0.14 with the shock.

**Disclosures.** Two arms were scanned; the promoted one was the
top of the range. The gate was read once. The gate's table floor
(−0.003) was met on the test fires and would not have been on the
pack, which is not a gate and is five fires. Levels are medians of
levels; the result tables are medians of fire-by-fire changes. The
library change is reverted on the branch after the night's runs.

**Provenance.** Scan 470 runs in 43 min, test fires 220 in 24 min,
pack 25 in 90 s, two workers, binary `d9cda7d` (scan) and `00b1570`
(test fires, pack). Pre-registration `d9cda7d`.
