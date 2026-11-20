# E88 — the model on the hundred fires · the gate FAILS on size, the sign holds — on 44 fires the model was never run on, a table that reads its probability beats the distance table on 35, by a median +0.004 at one day and +0.008 at two and three (gate: 60 % of fires and +0.01); as issued its map is below the table on all 44

_Round 9 (2026-11-19) · 480 model runs: 96 scenarios (91 pre-fire FEDS fires of 2017–2021 and the five pre-fire campaign fires, 125 m grids, LANDFIRE 2016 fuel groups, gridMET daily wind, 12 ticks a day) × seeds 0–4, default forecast mode named, 32 members, `SMC_LEAD=3` · tables counted on the 47 fires of 2017–2019, scored on the 44 of 2020–2021 · scenarios `scripts/convert_feds_fires.py`; runner `exp_r9_e88.py`; before-the-run pilot and `diag_r9_e88_pack_coarse.py` · results `exp88_model_hundred/`, `exp88_model_hundred.json`, `exp88_tables.txt` · pre-registered TEST_PLAN v3.26 · ticket DS-045 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E76 found, on the campaign's six fires, that the
model's probability map knows something about place that distance
does not. Six fires chosen by someone else were a thin base, and the
model had never been run on any other fire. Now it has, on 91. The
answer has two halves. The sign holds: on 44 unseen fires of
2020–2021 a table that reads distance and the model's probability
beats the distance table on 35 at one day, 37 at two and 36 at three.
The size does not: the median gain is +0.004 at one day and +0.008
at two and three, against the +0.01 that five other additions to the
table were also asked for and also missed (E84 to E87, E89). It is
the largest of the six, and at two and three days several times the
others; it is still a rounding error on a scale where 0.72 is
unexplained. As issued, the model's map is below the lookup table on
every one of the 44 fires and below "the fire does nothing" on 37.

**Question.** Does the model's probability add to distance on fires
it was never tuned on?

**What we ran.** Scenarios built for the first time from FEDS: each
fire's 125 m grid, one observation per night pass, the fuel group of
the most common LANDFIRE 2016 code per cell, gridMET's daily wind
turned to the grid's up, 12 ticks a day (one cell per tick: the
pack's 1.5 km a day ceiling). The 2016 fires are left out (their
fuel map carries their scars). From each run's counts of cells by
distance from the live rim and by the model's probability, tables
are counted on the training fires (all seeds), each split by whether
the fire grew the day before:

| Forecaster | What it is |
|---|---|
| Distance table (reference) | share burned by distance: E83's table at the binary's distances |
| Distance × the model's probability (primary) | by distance and probability bin |
| The model's probability, recalibrated | by probability bin alone |
| The model's map as issued | no table |

**Result.** Brier skill against "no growth", 44 test fires:

| Lead | Forecaster | Median skill (quartiles) | Above the reference on | Median gain (quartiles) | Fires above zero | Gate |
|---|---|---|---|---|---|---|
| 1 | Distance table (reference) | +0.137 (+0.098 to +0.172) | | | 42 | |
| 1 | Distance × the model's probability | +0.140 (+0.098 to +0.181) | 35 of 44 | +0.0039 (+0.0013 to +0.0103) | 42 | fails |
| 1 | The model's probability, recalibrated | +0.121 (+0.086 to +0.174) | 17 of 44 | −0.0079 (−0.0246 to +0.0121) | 43 | |
| 1 | The model's map as issued | −0.283 (−0.511 to −0.065) | 0 of 44 | −0.3808 (−0.6089 to −0.2170) | 7 | |
| 2 | Distance table (reference) | +0.153 (+0.106 to +0.193) | | | 44 | |
| 2 | Distance × the model's probability | +0.158 (+0.114 to +0.196) | 37 of 44 | +0.0081 (+0.0019 to +0.0123) | 44 | |
| 2 | The model's probability, recalibrated | +0.143 (+0.107 to +0.186) | 17 of 44 | −0.0104 (−0.0208 to +0.0067) | 44 | |
| 2 | The model's map as issued | −0.331 (−0.619 to −0.132) | 0 of 44 | −0.4718 (−0.7999 to −0.2763) | 6 | |
| 3 | Distance table (reference) | +0.154 (+0.114 to +0.199) | | | 44 | |
| 3 | Distance × the model's probability | +0.168 (+0.128 to +0.207) | 36 of 44 | +0.0076 (+0.0015 to +0.0155) | 44 | |
| 3 | The model's probability, recalibrated | +0.149 (+0.115 to +0.176) | 13 of 44 | −0.0125 (−0.0257 to +0.0022) | 44 | |
| 3 | The model's map as issued | −0.344 (−0.636 to −0.045) | 0 of 44 | −0.5026 (−0.8209 to −0.2081) | 9 | |

The gain is over 0.01 on 12 fires at one day, 17 at two, 18 at three,
and under −0.01 on 1, 2 and 4; its largest value on any fire is
+0.038.

The reference built from the binary's distances scores +0.137 at one
day; E83's, from straight-line distances on 56 training fires, +0.138.

The five pre-fire campaign fires on these scenarios (tables from the
same 47 fires; not in the test set), one observation ahead:

| Fire | Distance table | Distance × the model's probability | Gain | The model's map as issued |
|---|---|---|---|---|
| Bear | +0.107 | +0.107 | −0.000 | −0.006 |
| Brattain | +0.219 | +0.238 | +0.019 | −0.050 |
| Buck | +0.181 | +0.187 | +0.006 | −0.397 |
| Ferguson* | +0.253 | +0.258 | +0.004 | −0.079 |
| Pier* | +0.139 | +0.136 | −0.002 | −0.811 |

**Beside the other additions to the table.** All on the 44 fires of
2020–2021, one day ahead, median gain over the reference and fires
ahead:

| Addition | Experiment | Median gain | Fires ahead |
|---|---|---|---|
| The weather fit's call (37 fires) | E75 | +0.0021 | 19 of 37 |
| Yesterday's run of the nearest stretch | E84 | +0.0025 | 24 |
| How surrounded the cell is | E85 | +0.0005 | 26 |
| How much moving edge is near | E85 | +0.0026 | 36 |
| Path through burnable ground | E89 | +0.0009 | 32 |
| The model's probability | E88 | +0.0039 | 35 |

(E75's row is the weather-split table against the yesterday-split
table on its 37 fires. E86 and E87 used a learner, not a table: the
geometry-only trees gained +0.006 and +0.012 on two training sets.)

**Why smaller than E76? (before the run, not pre-registered.)** E76
measured +0.008 to +0.068 at one day on the pack; here the same five
fires give −0.002 to +0.019. Three things differ: the grid (30 m
against 125 m), the truth (the pack's 30 m masks against FEDS's
perimeters, which are hulls smoothed at about a kilometre) and the
wind. One diagnostic changes the grid alone: the pack's own
scenarios coarsened four-fold to 120 m, two seeds, tables counted
leave-one-fire-out among the five.

| Fire | Gain at 30 m (E76, five seeds) | Gain at 120 m, the pack's masks and wind | Gain at 125 m, FEDS's perimeters, gridMET wind (pilot) |
|---|---|---|---|
| Bear | +0.038 | +0.002 | −0.002 |
| Brattain | +0.015 | +0.018 | +0.003 |
| Buck | +0.068 | +0.014 | +0.010 |
| Ferguson* | +0.008 | +0.008 | +0.002 |
| Pier* | +0.016 | +0.020 | −0.001 |
| Mean | +0.029 | +0.012 | +0.002 |

_Correction (2026-11-20, [E95](99-e95-grain.md)): the first two
columns are not like for like (five-fire tables with Chimney, not
split, against four-fire tables split by yesterday; two seeds at
120 m; Bear before its tail was cut). With the same tables at both
grains and five seeds the default filter's mean gain is +0.024 at
30 m and +0.017 at 120 m, and with amount weights the gain does not
fall at all. "The coarser grid costs most of Bear's and Buck's" is
right for Bear and a third for Buck._

On the pack's masks the coarser grid costs the model's addition on
Bear and Buck and nothing on the other three. Moving to FEDS's
perimeters and gridMET's wind costs most of what is left. So the
model's knowledge of place is partly at a grain finer than 125 m,
and partly about detail that a smoothed perimeter does not hold.
Five fires, two seeds, tables from four fires: an indication.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on size: the median gain is under 0.01 | held: +0.0039 |
| 2 | The gain is above zero on more than half the test fires | held: 35 of 44 |
| 3 | The model's map as issued is below the table on at least 80 % of fires and below zero on more than half | held: 44 of 44 and 37 |
| 4 | Recalibrated, the model's probability alone is below the distance table on more than half the fires | held: 27 of 44 |
| 5 | The gain is no larger at three observations ahead than at one | **failed**: +0.0076 against +0.0039 |

**Questions this raises, and what would answer them.**

1. *Is the 0.72 that is "direction" knowable at all at this grain?*
   Six additions have now been tried on the hundred fires: from the
   perimeters, the ground, the path between, the weather and the
   model. None reaches +0.01. Either the information is in something
   not yet tried (wind at the fire by the hour, the fire's state
   inside the day), or FEDS's perimeters at 125 m and a day are too
   smooth to show which side ran. The second can be measured: score
   a forecast against a truth that is the same fire's perimeter
   smoothed again, and see how much "direction" a blunter truth
   still has; and compare FEDS with the pack's masks on the five
   shared fires, cell for cell, in what they say burned each day.
   Ticket DS-047.
2. *Does the model do better at the grain it was built for?* E76 and
   the 120 m diagnostic say its addition is larger on 30 m masks. No
   30 m daily truth exists for the hundred fires; agency infrared
   perimeters do for some 2020–2021 fires (round-9 open item 1b).
   Folded into DS-047.
3. *Why does the gain grow with the lead here and in E76?* The
   ensemble's spread widens with the lead and its over-confidence
   falls; a table can then read more grades of probability. Sweeping
   the ensemble's spread at the source is DS-046.
4. *Would the model help more with a real wind?* E82's second arm
   (HRRR's burning-hours wind as the driver, on the pack) is running.

**What this means.**

- E76's result was not an accident of six fires: the model's map
  says something about place on four fires in five it has never
  seen. It is also not the lever E76 made it look: +0.004 of skill.
- On the hundred fires the lookup table of E83 is still the forecast
  to beat, and nothing beats it by a margin that matters. The model,
  as issued, is the worst forecaster on the table by a wide margin.
- The campaign now has a way to run the model on any FEDS fire in
  under a minute, with pre-fire fuels and a real clock. Every model
  change from here can be judged on 44 unseen fires instead of six
  seen ones.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). FireGraphNet
reports its network's PR-AUC at 1.9 times a ring-distance null's on
five held-out California fires and 1.6 times on five out-of-state
fires, for new growth at 12 hours. On our score a table reading our
model's probability gains 3 % on a distance table at one day (+0.004
on +0.137) and 5 % at two and three. The scores differ and theirs is
a ranking score on a 12-hour step, so this is not a like-for-like
gap; it is the only published lift over a distance rule we hold, and
ours is far smaller. No published cellular automaton we hold is
scored against a distance rule or against persistence.

**Disclosures.** Seen before the plan: the converter's summary; the
pilot (five campaign fires, two seeds, both tick settings; the rule
that picked 12 ticks was written in the runner before the pilot ran
on anything but Bear) and its result, +0.0022, from which prediction
1 was made; one whole-grid console line from Bear. The 120 m
diagnostic was run after the plan was written and before the batch
finished; it uses a build outside `target/`. The scenarios are new
and unvalidated beyond this: the model has never been calibrated at
125 m, the prior on `p0` is the pack's, and fuel class is the mode
of sixteen 30 m cells. The campaign fires are in neither the
training nor the test set. The "beside the other additions" table
gathers results from six experiments with slightly different
training sets (47 or 56 fires) and is for orientation.

**Provenance.** Binary `642edc8` (clean HEAD at batch start); 480
runs, 2 workers, 49 minutes; scripts at `c63efe6`; scenarios from
`convert_feds_fires.py` at `19cf574`, variant `feds125_t12`.
