# E95 — is it the grain? · NEGATIVE (the gate fails: the gain survives) — coarsened to 120 m the pack keeps what the model adds to a distance table (median +0.030 at three ahead against +0.032 at 30 m; no fire loses half), so the grid is not why the model adds so little on the hundred fires. Read by tables counted on 47 other fires the pack's gain is still +0.02 on five fires of five

_Round 9 (2026-11-20) · 150 model runs: five pre-fire pack fires × seeds 0–4 × two filters (default; amount weights with prior floor 0.02 and `SMC_BETA=3`) × three grains (60, 120, 240 m); the 30 m column is E76's and E94's reports · default forecast mode named, 32 members, `SMC_LEAD=3` · runner `exp_r9_e95.py`; diagnostics `diag_r9_e95_same_fires.py`, `diag_r9_e95_big_table.py` · results `exp95_grain/`, `exp95_grain.log`, `diag_e95_*.log` · pre-registered TEST_PLAN v3.34 · ticket DS-048 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** A table that reads distance and the amount-weighted
model's probability beats distance alone by +0.03 on the pack at
30 m (E94) and by +0.006 on 44 unseen FEDS fires at 125 m (E92). The
grid was the obvious suspect. It is cleared: with the pack's own
masks, fuel and wind coarsened to 60, 120 and 240 m, the gain at
three observations ahead is a median +0.032, +0.022, +0.030, +0.023.
No fire loses half its gain at 120 m; two gain. The filter's honest
amount survives too (1.1 to 1.3 times the observed at 120 m). A
second worry, raised by this experiment's own follow-up, is also
cleared: the pack's gain is not an artefact of tables counted on only
four other fires. Read by tables from 47 FEDS fires, none of them a
campaign fire, the amount-weighted map still adds +0.007 to +0.078 on
all five fires at 120 m, in both halves of every fire's forecasts.
What is left of the gap is the scenario's source on two fires of four
and the fires themselves; four fires cannot say more.

**Question.** How much of what the model adds on the pack goes when
only the grain changes?

**What we ran.** Each pack scenario in k × k blocks (k = 2, 4, 8): a
block's fuel is its most common class, its elevation the mean, and it
has burned when half its sub-cells have; ticks a day 50 / k. Truth
and model are coarsened together. Tables are counted on the other
four pre-fire fires of the same filter and grain.

**Result.** Each cell: default filter / amount weights.

Gain of distance × the model's probability over distance:

| Fire | Lead | 30 m | 60 m | 120 m | 240 m |
|---|---|---|---|---|---|
| Bear | 1 | +0.019 / +0.029 | +0.005 / +0.022 | −0.000 / +0.025 | +0.001 / +0.020 |
| Bear | 3 | +0.002 / +0.032 | −0.032 / +0.016 | −0.055 / +0.017 | −0.042 / +0.001 |
| Brattain | 1 | +0.013 / +0.035 | +0.014 / +0.037 | +0.019 / +0.042 | +0.027 / +0.038 |
| Brattain | 3 | +0.027 / +0.041 | +0.028 / +0.044 | +0.036 / +0.048 | +0.041 / +0.036 |
| Buck | 1 | +0.059 / +0.137 | +0.043 / +0.119 | +0.039 / +0.107 | +0.023 / +0.070 |
| Buck | 3 | +0.135 / +0.188 | +0.113 / +0.173 | +0.106 / +0.159 | +0.052 / +0.099 |
| Ferguson* | 1 | +0.010 / +0.019 | +0.009 / +0.016 | +0.009 / +0.013 | +0.007 / +0.007 |
| Ferguson* | 3 | +0.013 / +0.017 | +0.012 / +0.014 | +0.012 / +0.012 | +0.004 / +0.005 |
| Pier* | 1 | +0.016 / +0.026 | +0.017 / +0.025 | +0.020 / +0.025 | +0.017 / +0.019 |
| Pier* | 3 | +0.014 / +0.018 | +0.018 / +0.022 | +0.028 / +0.030 | +0.028 / +0.023 |
| Median of five | 1 | +0.016 / +0.029 | +0.014 / +0.025 | +0.019 / +0.025 | +0.017 / +0.020 |
| Median of five | 2 | +0.018 / +0.033 | +0.015 / +0.023 | +0.024 / +0.027 | +0.024 / +0.021 |
| Median of five | 3 | +0.014 / +0.032 | +0.018 / +0.022 | +0.028 / +0.030 | +0.028 / +0.023 |

(Two observations ahead per fire, the distance table's own skill, and
the secondary column with bins of the same ground area are in
`exp95_grain.log`; the secondary column differs from this one by at
most 0.009 and does not change the gate.)

Brier skill of the raw map over "no growth", three ahead:

| Fire | 30 m | 60 m | 120 m | 240 m |
|---|---|---|---|---|
| Bear | −0.321 / +0.214 | −0.629 / +0.172 | −0.546 / +0.196 | −0.307 / +0.133 |
| Brattain | −0.010 / −0.091 | +0.004 / −0.070 | +0.104 / +0.022 | +0.134 / +0.012 |
| Buck | −0.921 / −0.061 | −1.031 / −0.028 | −0.819 / −0.035 | −0.586 / −0.075 |
| Ferguson* | +0.176 / +0.258 | +0.163 / +0.253 | +0.222 / +0.269 | +0.258 / +0.266 |
| Pier* | −0.052 / +0.219 | −0.060 / +0.226 | +0.066 / +0.267 | +0.167 / +0.255 |

Consensus mask, one ahead:

| Fire | Growth / observed: 30 m | 120 m | 240 m | Tolerant F1 (375 m): 30 m | 120 m | 240 m |
|---|---|---|---|---|---|---|
| Bear | 2.33 / 1.23 | 2.49 / 1.17 | 1.74 / 1.06 | 0.767 / 0.808 | 0.698 / 0.758 | 0.623 / 0.623 |
| Brattain | 1.09 / 1.28 | 1.05 / 1.22 | 0.99 / 1.17 | 0.639 / 0.639 | 0.631 / 0.630 | 0.617 / 0.613 |
| Buck | 3.53 / 1.47 | 3.08 / 1.31 | 2.08 / 1.11 | 0.734 / 0.778 | 0.670 / 0.693 | 0.537 / 0.535 |
| Ferguson* | 1.43 / 1.14 | 1.38 / 1.08 | 1.17 / 1.04 | 0.757 / 0.759 | 0.726 / 0.724 | 0.663 / 0.653 |
| Pier* | 1.94 / 1.17 | 1.79 / 1.11 | 1.33 / 0.95 | 0.783 / 0.783 | 0.756 / 0.751 | 0.637 / 0.623 |

**The gate, three observations ahead, amount weights.** Asked: the
gain at 120 m below half the gain at 30 m on at least four of five
fires. Got: none (120 m over 30 m: Bear 0.53, Brattain 1.16, Buck
0.85, Ferguson 0.71, Pier 1.61). **Fails**: the gain survives the
grain.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | **failed**: no fire of five |
| 2 | The gain falls at every step from 30 to 240 m on at least three of five fires | **failed**: two (Buck, Ferguson). Brattain and Pier rise to 120 m |
| 3 | At 120 m the amount-weighted gain is above the default's on at least four of five at one ahead and at three | held: five at one ahead; four at three (Ferguson +0.0120 against +0.0122) |
| 4 | At 120 m the amount-weighted consensus grows 0.8 to 1.5 times the observed at one ahead on at least four of five | held: five (1.08 to 1.31) |
| 5 | At 120 m Brattain's amount-weighted raw map at three ahead is below its default one | held: +0.022 against +0.104. E94's exception is the fire |

Three of the five were wrong, all the same way: I expected the model
to need a fine grid.

**What else the ladder shows** (not registered; one sample each).

- The default filter's over-burn eases as the grid coarsens (Buck
  3.5, 3.1, 2.1 times the observed at 30, 120, 240 m; Pier 1.9, 1.8,
  1.3) and its raw map improves on four fires (Bear's is level). Amount weights hold
  1.0 to 1.5 at every grain.
- At 240 m the two filters' gains meet (median +0.028 and +0.023 at
  three ahead).
- Tolerant F1 falls with the grain for both filters (0.78 to 0.62 on
  Pier). The tolerance is 375 m; a 240 m cell is most of it.
- Bear with the default filter is the one case that needs the fine
  grid: its gain is +0.002 at 30 m and −0.03 to −0.06 coarser.

**A correction to E88's diagnostic.** E88's write-up set a mean gain
of +0.029 at 30 m beside +0.012 at 120 m and read it as the default
filter keeping about 40 % of its gain when coarsened. The two numbers
came from different tables (five fires with Chimney, not split,
against four fires split by yesterday), two seeds at 120 m, and Bear
before its tail was cut. Like for like here, five seeds: the default
filter's mean gain at one ahead is +0.024 at 30 m and +0.017 at
120 m, and its median rises (+0.016 to +0.019). The coarser grid
costs the default filter its gain on Bear and a third of it on Buck,
and nothing elsewhere.

**Follow-up 1: is the pack's gain an artefact of four-fire tables?**
(`diag_r9_e95_same_fires.py`, `diag_r9_e95_big_table.py`; not
registered.) Scored with four-fire tables, the same fires in FEDS
form at 125 m gain as much under amount weights as the pack does
(Brattain +0.04, Buck +0.04 to +0.05, Ferguson +0.02 to +0.03, Pier
+0.10 to +0.14), where the 47-fire tables of E92 give +0.006 on
unseen fires. A table counted on four fires is a poor forecast of a
fifth (Pier's FEDS-form distance table scores −0.09), and a map from
a filter fitted to the fire's own growth could be repairing the table
and nothing more. So the pack's runs were read by the tables counted
on the 47 FEDS training fires (E88's and E92's runs at 125 m, split
by yesterday; no campaign fire among them):

| Fire | Gain at three ahead, pack at 120 m: default / amount weights | Even-, odd-numbered forecasts (amount weights) | Pack at 30 m | The same fire in FEDS form at 125 m |
|---|---|---|---|---|
| Bear | −0.021 / +0.028 | +0.024, +0.034 | −0.002 / +0.041 | +0.001 / +0.002 (FEDS's Bear is the whole North Complex) |
| Brattain | +0.016 / +0.022 | +0.020, +0.025 | +0.009 / +0.015 | +0.031 / +0.033 |
| Buck | +0.000 / +0.073 | +0.071, +0.075 | +0.012 / +0.098 | +0.010 / +0.017 |
| Ferguson* | +0.009 / +0.007 | +0.006, +0.008 | +0.008 / +0.008 | +0.007 / +0.007 |
| Pier* | +0.012 / +0.024 | +0.024, +0.023 | +0.006 / +0.022 | −0.000 / −0.002 |
| Median | +0.009 / +0.024 | | +0.008 / +0.022 | (four fires) +0.009 / +0.012 |

The answer is no. With a reference counted on 47 fires the
amount-weighted map adds +0.007 to +0.078 on five pack fires of five
at every lead and in both halves of each fire's forecasts (median
+0.023 to +0.024 at one, two and three ahead at 120 m). This is the stronger
form of E94's result: the tables share no fire, no truth source and
no grid with the runs they read. The default filter's gain under the
same tables is a third to a half of that (+0.007 to +0.013 at the
median) and negative on Bear.

**Follow-up 2: then why +0.006 on the hundred fires?** The last
column is the same fire, the same filter, the same tables and nearly
the same grain; only the scenario's source differs (FEDS perimeters,
gridMET's daily wind, fuel on the FEDS grid, a longer record).
Brattain and Ferguson gain the same in both forms. Buck drops from
+0.073 to +0.017 and Pier from +0.024 to −0.002. Then the four
campaign fires in FEDS form (median +0.012) sit above the 44 unseen
fires (+0.006), and among the 44 the gain does not go with a fire's
size (rank correlation +0.12 to +0.23). So: not the grain; not the
tables; on two fires of four the scenario's source; and some of it
the fires. Four fires do not support a finer split, and this
paragraph is a description of them, not a finding.

**Questions this raises, and what would answer them.**

1. *What do Buck and Pier lose in FEDS form: the perimeters or the
   wind?* The pack's 120 m scenario with its truth swapped for the
   FEDS record of the same fire, re-gridded, changes the truth alone
   (the audit of the two truths, [92-two-truths.md](92-two-truths.md),
   has the re-gridding). Two fires carry the whole difference, so the
   experiment would be an existence check, not a measurement. Queued
   under DS-047, not run now.
2. *Does the model's gain on unseen fires grow with a better
   reference for the amount?* E94's open question (how much, or
   where) is untouched by this.
3. *Can the ensemble learn which side is running?* Members weighted
   on the amount of new fire sector by sector would be rewarded for
   the right amount in the right place without E91's reward for
   burning everywhere. E84 says yesterday's side is a weak guide to
   today's; this would test it inside the filter (DS-017).

**What this means.**

- The model does not need a 30 m grid for what it adds. At 120 m, a
  sixteenth of the cells and about a hundredth of the run time, the
  amount-weighted filter gives the same gain over distance, the same
  honest amount and a raw map as good or better. Tolerant F1 is the
  one score that falls. Experiments on the pack can be run at 120 m.
- E94's result is firmer: +0.02 over a table from 47 unrelated fires.
- The hundred-fire shortfall is not explained. Half of it is not
  there for two of the four fires we can compare.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Published
cellular automata are run at 20 to 30 m (PROPAGATOR at 20 m;
PyTorchFire and the neural CA on these fires at 30 m) and none we
hold reports its scores at more than one grid size. The one
published model we hold that does is not a CA: the Next Day Wildfire
Spread network, on 1 km MODIS fire masks, whose PR-AUC goes from 28.4
to 66.3 when its labels are made eight times coarser, with
persistence going from 11.5 to 41.3. Coarser there is easier for
model and null alike. Ours is a score against a reference at the
same grain, and it is flat: +0.032 at 30 m, +0.030 at 120 m. The
whole-mask figures published on these fires (0.52–0.74 mean IoU over
20 days; 0.41–0.53 in sample) are at 30 m; our tolerant F1 on new
fire at one ahead goes from 0.64–0.81 at 30 m to 0.63–0.76 at 120 m
with the same filter.

**Disclosures.** Seen before the plan: E88's 120 m diagnostic with
the default filter (two seeds); one amount-weighted run on Buck at
each new grain to see that it ran, the 120 m run's console line of
whole-grid means read. The 240 m set is two cells to a kilometre and
its tables are thin; the same-area threshold bottoms out at 12 cells.
Truth and model were coarsened together, so the ladder cannot say
what a 30 m model scored on a coarse truth would do. The three
follow-up scripts were written after the result; the size check and
the four-fire comparison in follow-up 2 have no second sample. My
first guess at follow-up 1 (that the pack's gain was the weak table's
doing) was wrong and is recorded because it was tested.

**Provenance.** Binary `c392d87` (clean HEAD at batch start); 150
runs in 22 minutes, 2 workers (60 m: about 20 s a run; 120 m: 3 s;
240 m: under 1 s). Diagnostics read stored reports only.
