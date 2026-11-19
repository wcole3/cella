# E76 — the model's probability map against a distance table · MIXED, and the first sign of something — as issued, the model's map loses to a lookup table on every pre-fire fire at every lead (it is badly over-confident); but its probability adds to distance on every fire, lead and seed once a table reads it (gate 2 fails at one and two days, passes at three)

_Round 9 (2026-11-19) · 30 model runs (six fires × seeds 0–4, default forecast mode named, 32 members, `prefire_lf2016` on the re-stamped pack, `SMC_LEAD=3`) · tables counted on the hundred FEDS fires (none a campaign fire) and on five campaign fires at a time · runner `exp_r9_e76.py`, after-the-run checks `diag_r9_e76_by_seed.py` · results `exp76_model_vs_table/`, `exp76_model_vs_table.json`, `exp76_tables.txt` · pre-registered TEST_PLAN v3.15 · ticket DS-039 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The lookup table of E75 (how often cells at each
distance from a moving edge burned on other fires) and the model's
ensemble map were scored the same way on the campaign's six fires:
as probabilities, against "the fire does nothing". As issued, the
model loses. One day ahead its map has skill below zero on four
fires (−1.53 on Buck, −0.80 on Bear) where the table, counted on a
hundred other fires, is above zero on five. The reason is plain in
the counts: of the cells the model gives 90 to 100 %, 44 % burn. It
forecasts 1.1 to 4.2 times the growth that happens. That is gate 1,
and it fails at every lead.

The second question was whether the model's map knows anything about
*place* that distance does not. It does. A table that reads both the
distance and the model's probability (counted on the other five
fires) beats the distance table on all six fires at all three leads,
in every one of five seeds, and in each half of every fire's
forecasts: by +0.008 to +0.068 at one day. The pre-registered bar
(more than 0.02 on three of five pre-fire fires) is cleared at three
days and missed at one and two. Inside one forecast, at one
distance, the cells the model rates above a half burn about 1.5 times
as often as those it rates below. After a round in which nothing
taken from the perimeters added more than 0.006 on a hundred fires,
this is the first input that says something about which side burns.
It is small, it is six fires, and it is only visible once the
model's over-confidence is taken out.

**Question.** Does the model's burn-probability map beat a table of
distances, and does it know anything about place that distance does
not?

**What we ran.** Every forecast (issued at an observation; read one,
two and three observations on) is a number per cell outside the
issuing perimeter. Score: the sum of (probability − outcome)²; skill
is one minus that over "no growth"'s, pooled over a fire's forecasts
at a lead; for the model, the mean over seeds.

| Forecast | What it is |
|---|---|
| The model's map | share of the 32 members with the cell burned |
| Table, split by yesterday (primary) | share burned by distance from the edge that moved and by lead, counted on all hundred FEDS fires, in two tables by whether the fire grew the day before |
| Table, pooled | the same, one table |
| The model's consensus; the rim ring | 0/1 maps from the same reports |

For the second question the binary counts, for every forecast, the
cells by distance from the live rim (125 m steps) and by the model's
probability (zero, then tenths), and how many of each burned. From
those counts, for each fire, four tables are made from the *other
five* fires (all seeds) and scored on it.

**Result, gate 1: the model's map as issued.** Brier skill against
"no growth", one observation ahead:

| Forecast | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| The model's probability map | −0.799 ± 0.059 | +0.002 ± 0.027 | −1.534 ± 0.126 | +0.137 ± 0.023 | −0.074 ± 0.022 | −0.378 ± 0.060 |
| Table, split by yesterday (primary) | +0.122 | +0.254 | −0.041 | +0.244 | +0.279 | +0.214 |
| Table, pooled | +0.137 | +0.232 | −0.041 | +0.233 | +0.271 | +0.229 |
| The model's consensus, as a 0/1 map | −1.217 | −0.200 | −2.263 | −0.063 | −0.313 | −0.726 |
| Rim ring on yesterday's growth, as a 0/1 map | −0.046 | −0.145 | −0.330 | −0.106 | −0.042 | −0.109 |
| Growth the model's map expects / observed | 2.99 | 1.15 | 4.16 | 1.07 | 1.54 | 2.13 |

Two and three observations ahead:

| Forecast | Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|---|
| The model's probability map | 2 | −0.740 | −0.041 | −1.160 | +0.146 | +0.054 | −0.193 |
| Table, split by yesterday | 2 | +0.168 | +0.245 | −0.010 | +0.250 | +0.324 | +0.284 |
| The model's probability map | 3 | −0.604 | −0.010 | −0.921 | +0.184 | +0.176 | −0.052 |
| Table, split by yesterday | 3 | +0.188 | +0.231 | +0.016 | +0.247 | +0.344 | +0.310 |

Gate 1 (the model more than 0.02 above the primary table on three of
five pre-fire fires): the table is more than 0.02 above the model on
all five, at every lead.

The table itself travelled well: counted at 125 m on a hundred other
fires and read at 30 m here, it is above zero on five of six at one
day and on all six at three. Buck is the fire it cannot do.

Why the model loses, in one table. One observation ahead, all six
fires and seeds: of the cells outside the perimeter that the model
gave each probability, the share that burned.

| Model's probability | Cells | Share that burned |
|---|---|---|
| 0 | 504,710,323 | 0.003 |
| 0.0 to 0.1 | 6,338,911 | 0.057 |
| 0.2 to 0.3 | 1,671,753 | 0.128 |
| 0.4 to 0.5 | 1,254,253 | 0.184 |
| 0.6 to 0.7 | 803,737 | 0.238 |
| 0.8 to 0.9 | 1,068,210 | 0.313 |
| 0.9 to 1.0 | 4,372,085 | 0.443 |

The share that burns rises with the model's probability at every
step, so the map *ranks* cells. It is the numbers that are wrong:
"nine in ten" means "four in ten". Its largest group of cells after
the zeros is the one it is surest of, and most of those do not burn.

**Result, gate 2: does the model's probability add to distance?**
Tables counted on the other five fires, one observation ahead:

| Table | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| Distance | +0.171 | +0.216 | −0.083 | +0.227 | +0.286 | +0.243 |
| The model's probability, recalibrated | +0.142 | +0.216 | −0.031 | +0.252 | +0.255 | +0.222 |
| Distance × reached by the model at all | +0.175 | +0.212 | −0.080 | +0.231 | +0.287 | +0.242 |
| Distance × the model's probability | +0.209 | +0.231 | −0.016 | +0.255 | +0.293 | +0.260 |

The gain of the last row over the first, with its spread over the
five seeds and over the two halves of each fire's forecasts (the two
right-hand columns were made after the run):

| Fire | Lead | Gain, mean over seeds | Lowest seed | Highest seed | Even-numbered forecasts | Odd-numbered |
|---|---|---|---|---|---|---|
| Bear | 1 | +0.038 | +0.031 | +0.046 | +0.040 | +0.035 |
| Bear | 3 | +0.043 | +0.021 | +0.076 | +0.056 | +0.028 |
| Brattain | 1 | +0.015 | +0.013 | +0.019 | +0.011 | +0.019 |
| Brattain | 3 | +0.027 | +0.022 | +0.031 | +0.027 | +0.026 |
| Buck | 1 | +0.068 | +0.050 | +0.076 | +0.045 | +0.098 |
| Buck | 3 | +0.151 | +0.104 | +0.182 | +0.131 | +0.175 |
| Chimney (not pre-fire) | 1 | +0.028 | +0.023 | +0.032 | +0.020 | +0.040 |
| Chimney (not pre-fire) | 3 | +0.040 | +0.031 | +0.047 | +0.041 | +0.038 |
| Ferguson* | 1 | +0.008 | +0.006 | +0.009 | +0.011 | +0.004 |
| Ferguson* | 3 | +0.012 | +0.007 | +0.017 | +0.014 | +0.009 |
| Pier* | 1 | +0.016 | +0.012 | +0.022 | +0.022 | +0.009 |
| Pier* | 3 | +0.013 | +0.005 | +0.018 | +0.017 | +0.008 |

Gate 2 (more than 0.02 above distance alone on three of five
pre-fire fires, more than 0.02 below on none): two of five at one day
(Bear, Buck), two at two days, three at three days (Bear, Brattain,
Buck). It fails at one and two days and passes at three. Under the
gate, the gain is above zero in all 90 fire-lead-seed cells (the
lowest is +0.003).

Three things in the first table:

- *Recalibrated, the model alone is about a distance table.* Taking
  out its over-confidence brings it from −1.5 … +0.1 to −0.03 …
  +0.26: level with distance on Brattain, ahead on Buck and Chimney,
  behind on Bear, Ferguson and Pier.
- *"Reached at all" is worth nothing.* I expected the model's gain to
  be its knowledge of what cannot burn. Whether the model gives a
  cell any probability adds 0.000 to 0.004 to distance. What adds is
  the grade: how many members burn the cell.
- *The gain is largest where the table is weakest* (Buck, Bear) and
  smallest where the table is already at +0.29 (Ferguson).

**Is it direction? (after the run, not pre-registered.)** A table by
distance and model probability could gain from the model knowing how
*much* the fire grows that day, not where. Within one forecast and
one distance row, the odds that a cell burns, the model's
higher-rated cells against its lower-rated (Mantel–Haenszel over
forecast × distance strata to 5 km, all seeds):

| Fire | Lead | Probability over a half against under | Any probability against none |
|---|---|---|---|
| Bear | 1 / 2 / 3 | 1.44 / 1.61 / 1.57 | 1.67 / 1.52 / 0.86 |
| Brattain | 1 / 2 / 3 | 1.48 / 0.96 / 0.80 | 0.83 / 0.75 / 0.61 |
| Buck | 1 / 2 / 3 | 1.55 / 1.85 / 1.89 | 1.69 / 1.84 / 2.23 |
| Chimney (not pre-fire) | 1 / 2 / 3 | 2.59 / 4.19 / 5.42 | 4.63 / 7.21 / 11.01 |
| Ferguson* | 1 / 2 / 3 | 1.61 / 1.70 / 1.84 | 1.79 / 1.94 / 1.92 |
| Pier* | 1 / 2 / 3 | 1.46 / 1.24 / 0.98 | 1.16 / 1.10 / 1.19 |

One day ahead, on all five pre-fire fires, a cell the model rates
above a half is about 1.5 times as likely to burn as a cell at the
same distance in the same forecast that it rates below. That is
knowledge of which side. It lasts to three days on Bear, Buck and
Ferguson and is gone by then on Brattain and Pier. Chimney's far
larger ratios are the fire whose fuel map was drawn after it burned:
what a scar in the inputs buys.

**How far from the ceiling (after the run, not pre-registered; the
measure of E85, from the binary's counts).** One observation ahead:

| Fire | The model's map | Hundred-fire table | Distance × model probability (five-fire) | A direction-blind forecast with the true amount | … and the true depth |
|---|---|---|---|---|---|
| Bear | −0.799 | +0.129 | +0.209 | +0.205 | +0.324 |
| Brattain | +0.002 | +0.254 | +0.231 | +0.313 | +0.350 |
| Buck | −1.534 | −0.031 | −0.016 | +0.192 | +0.290 |
| Chimney (not pre-fire) | +0.137 | +0.245 | +0.255 | +0.292 | +0.356 |
| Ferguson* | −0.074 | +0.280 | +0.293 | +0.284 | +0.345 |
| Pier* | −0.378 | +0.217 | +0.260 | +0.249 | +0.324 |

On Bear, Ferguson and Pier the table that reads the model's
probability is level with a direction-blind forecast that was told
the day's true growth. Everything on these fires is still below
+0.36, the most a forecast can score without knowing which side
burns.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate 1 fails at every lead | held |
| 2 | The primary table has skill above zero on at least four of six at one ahead | held: five |
| 3 | The model's map is below zero on at least four of six at one ahead, and expects more than 1.5 times the growth on at least four | held: four and four |
| 4 | The model's map beats its own consensus as a 0/1 map on all six at every lead | held |
| 5 | The table's lead over the model is wider at three ahead than at one | **failed**: median 0.47 at one, 0.30 at three; the model's map improves with the lead |
| 6 | Recalibrated on the other five, the model's probability is above zero on at least five of six at one ahead | held: five (Buck −0.031) |
| 7 | Gate 2 passes at one ahead | **failed**: two of five over 0.02 (all five above zero) |
| 8 | Nearly all of the model's addition is "reached at all" | **failed**, reversed: "reached at all" adds nothing; the graded probability adds everything |

**Questions this raises, and what would answer them.**

1. *Is it the model's dynamics, or just the fuel map it reads?* The
   model knows the ground (fuel classes, what cannot burn, slope) and
   it burns forward from the lit edge. A learner given the ground and
   no fire model, on the hundred fires, is running now (E87). If the
   ground alone gives a gain like the model's, the model is an
   expensive way to read a fuel map. If it does not, the spreading
   itself knows something.
2. *Does a calibrated model map beat the table on fires that had no
   part in the calibration?* Here the table by distance and model
   probability was counted on five campaign fires and scored on the
   sixth. Six fires chosen by someone else are a thin base (E78).
   The model has never been run on the hundred. The ground layers for
   them were fetched today; with FEDS perimeters and gridMET wind
   they are enough to build scenarios. That is the test that would
   make this result solid or dissolve it. Ticket DS-045.
3. *Why is the model so over-confident, and can it be fixed at the
   source?* It expects 1.1 to 4.2 times the growth (E63 said the
   same of its masks), and its members agree with each other far
   more than the fire agrees with them (cells at 0.9 to 1.0 burn
   44 % of the time). The filter's weights (`beta`), the shared
   state every member is rebuilt from, and the 20 % immigrants are
   the levers. A sweep scored on Brier skill, not IoU, has never been
   made. Ticket DS-046.
4. *Why does the model's map improve with the lead while its masks
   did not (E61)?* The spread of the ensemble grows with the lead,
   which is what a probability score wants and a 0/1 consensus
   throws away. Covered by DS-046's sweep.

**What this means.**

- As a forecast to hand to someone, the model's map is worse than a
  lookup table, by a wide margin, on every pre-fire fire. That has
  not changed.
- As an *input* to a forecast, the model's map carries information a
  distance table lacks: small (+0.01 to +0.07 of skill at one day),
  consistent (every fire, lead and seed), and about which side burns
  (odds ratio about 1.5 inside a forecast at a fixed distance). This
  is the first positive evidence for the model in the campaign that
  is measured against the best no-model forecast, not against the
  Circle.
- It would have stayed invisible on any mask score, and on the Brier
  score of the raw map. It took scoring the map as a probability
  *and* letting a table re-read it.
- The default forecast mode is unchanged. What changes is what the
  model is for: a column of the table, not a rival to it, until it is
  calibrated at the source.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). PROPAGATOR, the
published cellular automaton that issues an ensemble burn
probability, is scored by cutting that probability at 0.5 and
comparing the mask with the final perimeter (Sørensen coefficient);
no published CA we hold is scored as a probability or against
persistence. FireGraphNet, scored on new growth only, reports a
PR-AUC 1.9 times a ring-distance null's on held-out fires (0.071
against 0.037) and 1.6 times out of state. Ours is a different score,
so no common column: on Brier skill, reading the model's probability
lifts a distance table from a median +0.22 to +0.24 over the six
fires at one day. The two published whole-mask figures on these same
fires (neural CA 0.52–0.74 mean IoU over 20 days; PyTorchFire
0.41–0.53 in sample) say nothing about calibration.

**Disclosures.** Before the plan was written: the hundred-fire
tables' cell counts, and one 8-member run on Bear whose console line
(whole-grid means) was seen; no squared error, skill or histogram
cell was read. The five-fire tables for the pre-fire fires include
Chimney, whose fuel layer is post-fire. The two halves of the design
measure distance differently (straight-line to the edge that moved
in the runner; chamfer distance to the edge that moved and touches
burnable ground in the binary); at one day the hundred-fire table
read at the binary's distances scores within 0.01 of the runner's on
every fire.
The seed and odd/even columns, the within-forecast odds ratios and
the ceiling table were made after the run (rule 10: the reading "the
gain is above zero everywhere" was not the gate, so it was checked
on seeds and on halves before being written). The ceiling columns
use the outcome and are not forecasts. The reliability table omits
alternate rows for length; all eleven are in `exp76_tables.txt`.

**Provenance.** Binary `cac2b1f` (clean HEAD at batch start; the
`lead.probability` block was added at `d0dd27a` and checked in E77 to
change no other field); 30 runs, 2 workers, 81 minutes; scripts at
`71be940` for the tables, `e29afe4` for the checks; hundred-fire
tables from `exp76_distance_tables.json` (3,444 fire-days per lead).
