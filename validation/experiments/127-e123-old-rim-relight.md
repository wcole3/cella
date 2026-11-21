# E123 — the stalled edge relit with a small probability · NEGATIVE (gate fails: the bar is cleared at no lead of three; one prediction of five failed) — relighting one 8 × 8-cell block in ten of the stalled edge per member lowers the share of burned cells the model gave exactly zero by 0.05 to 0.08 and moves the map as issued by +0.011, +0.002, −0.008 on 44 unseen FEDS fires; the amount it forecasts orders a fire's days worse. Not proposed for the library

_Round 9 (2026-11-20/21) · 705 scan runs (47 training fires × three arms × five seeds), 220 on the fires of 2020–2021, 25 on the pack at 120 m · library change `cella_lib/src/wildfire/driver.rs` (commit `d3c5f39`; reverted after the runs) · runner `exp_r9_e123.py` · diagnostic `diag_r9_old_rim.py` · results `exp123_old_rim_*_scores.json` · plan TEST_PLAN v3.63 · ticket DS-063_

**In short.** Each simulated fire is lit only where the real fire's
edge moved since the last observation; the rest of the edge is put
out. A quarter of the next day's growth in the record starts nearer
that quiet edge. We let each simulated fire keep a random tenth of
the quiet edge alight. Fewer burned cells were then given no chance
at all, and the forecast map as the model issues it did not get
better on unseen fires: the relit stretches mostly do not burn, and
the extra fire they add is noise on how much the model expects.

**Question.** Half of the cells that burn had a forecast
probability of exactly zero. Does keeping part of the stalled edge
alight repair the model's map?

**The change.** `WildfireDriver::old_rim_light` (q) and
`old_rim_block` (b): under recent-rim seeding the stalled rim is
cut into b × b cell blocks and each stays lit with probability q,
drawn per member from the member's seed. q = 0 draws nothing and
the binary reproduces three standing reports to the last digit.

**Result.** The model's map as issued, Brier skill against "no
growth": arm minus the standing runs, fire by fire. Median, fires
above; \* clears the bar (+0.02 on 60 %).

| Sample | Arm | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| Scan, 47 training fires | b = 8, q = 0.10 | +0.0397, 37 of 47 \* | +0.0407, 34 of 47 \* | +0.0167, 30 of 47 |
| Scan | b = 8, q = 0.25 | +0.0119, 28 of 47 | −0.0045, 21 of 47 | −0.0169, 19 of 47 |
| Scan | cell by cell, q = 0.05 | +0.0244, 32 of 47 \* | −0.0176, 20 of 47 | −0.0301, 16 of 47 |
| **Fires of 2020–2021** | b = 8, q = 0.10 (promoted) | **+0.0107**, 27 of 44 | **+0.0021**, 24 of 44 | **−0.0078**, 21 of 44 |
| Pack, 120 m (not a gate) | b = 8, q = 0.10 | −0.0085, 1 of 5 | −0.0149, 1 of 5 | −0.0176, 0 of 5 |

**The gate** (the map as issued gains +0.02 on 60 % of fires at two
leads or more, and the model table is no more than 0.003 lower at
any lead): the bar is cleared at none of three leads; the table
holds (+0.0004, +0.0009, +0.0012). **Fails.**

Levels on the fires of 2020–2021, median over fires:

| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Expected count against true gain (rank correlation) |
|---|---|---|---|---|
| Standing | −0.165, −0.300, −0.295 | 0.434, 0.333, 0.273 | 0.386, 0.381, 0.409 | +0.649, +0.637, +0.619 |
| b = 8, q = 0.10 | −0.151, −0.219, −0.191 | 0.383, 0.254, 0.199 | 0.401, 0.409, 0.432 | +0.575, +0.595, +0.553 |

(The medians of the levels move more than the median of the
fire-by-fire changes: the fires that gain most are the ones that
were lowest.)

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | Every arm lowers the share of burned cells given exactly zero at every lead in the scan | held: 0.45, 0.38, 0.33 to 0.37–0.39, 0.29–0.31, 0.25–0.27 |
| 2 | Every arm's median change in the map's skill is above zero at every lead in the scan | **failed**: q = 0.25 and the cell-by-cell arm fall at two and three days |
| 3 | The scan promotes `b8_q10` | held |
| 4 | The gate fails on size: +0.005 to +0.02 at one day on the test fires | held: +0.0107 |
| 5 | The model table changes by less than 0.003 at every lead | held |

**Why.**

- *Why the zeros fall so little.* With q = 0.10 and 32 members
  nearly every block of the stalled edge is alight in some member
  (1 − 0.9³² = 0.97), and the zeros fall by 0.05 to 0.08 where a
  quarter of new cells are nearer the stalled edge. The zeros are
  mostly not next to any edge: `diag_r9_reach.py` (after this run)
  finds 0.24 of a day's new cells on the training fires and 0.31
  on the test fires more than twelve cells from the burned area,
  which a member cannot reach in a twelve-tick day from any edge.
- *Why more relighting is worse.* A cell beside the stalled edge
  burns 0.065 of the time. Lit fire there spreads at the member's
  rate, which was learnt on the moving edge (0.48). Each relit
  block forecasts growth at seven times the rate the record shows.
- *Why the amount's order falls.* The relit blocks are drawn afresh
  each day, so a member's expected count carries a draw that has
  nothing to do with the day (rank correlation with the true gain
  −0.03 to −0.07).
- *Why the training fires said yes.* The scan's +0.04 is on the
  fires the arms were picked on; the first-day gain there is on
  37 of 47 fires and on the test fires on 27 of 44. The promoted
  arm was the best of three on those fires, and the best of three
  draws shrinks on new fires.

**The pack.** Not a gate. The map as issued and the model table are
lower on four or five fires of five at every lead (−0.009 to
−0.018; −0.001 to −0.003).

**Questions this raises, and what would answer them.**

1. *Would a relit edge with its own, lower rate do better?* The
   stalled edge spreads at a seventh of the moving edge's rate in
   the record. A per-cell rate at seeding (the library has a
   per-cell density) set to that ratio on relit cells is one run.
   Not run: the zeros it could reach are a small part of the
   zeros.
2. *Where are the zeros, then?* Past the daily reach
   (`diag_r9_reach.py`); see the pilot at 50 ticks a day in the
   morning report.

**What this means for the library.** Not proposed. The switch is
reverted with the others.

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
own map against "no growth", −0.17 to −0.30 on 44 unseen fires, and
−0.15 to −0.22 with the relit edge.

**Disclosures.** Three arms were scanned and one promoted; the gate
was read once. The levels table is medians of levels, the result
table medians of fire-by-fire changes. The reach diagnostic named
under "Why" was made after the scan and is not registered; it holds
in both samples. Pack fires: five. The library change is reverted
on the branch after the night's runs.

**Provenance.** Scan 705 runs in 66 min, test fires 220 in 24 min,
pack 25 in 92 s, two workers, binary `d9cda7d` (scan) and `00b1570`
(test fires, pack). Pre-registration `d9cda7d`.
