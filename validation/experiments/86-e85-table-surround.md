# E85 — a cell's surroundings in the probability table · NEGATIVE, with a measure of what is left — knowing how surrounded a cell is by burned ground adds +0.0005 of skill out of sample (gate 0.01); and a forecast that knew each day's true amount and depth, but not which side burns, would reach only +0.28: seven tenths of the error is direction

_Round 9 (2026-11-19) · no model: distance tables with a class for the cell's surroundings, counted on the 56 FEDS fires of 2016–2019, scored on the 44 fires of 2020–2021 (E83's forecasts) · runner `exp_r9_e85.py`, after-the-run ceiling `diag_r9_e85_ceiling.py` · results `exp85_table_surround.json` · pre-registered TEST_PLAN v3.23 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** After E84 (what the nearest stretch of edge did
yesterday: nothing gained) this tried a different kind of fact: the
cell's surroundings. A cell in a bay of the perimeter has burned
ground on several sides, and on the training fires such cells burn
about twice as often as cells at the same distance with little burned
around them. Out of sample the table that knows this scores +0.139
against +0.138 without it: ahead on 26 fires of 44 by a median
+0.0005. The gate fails. A second version (how much moving edge is
near the cell) is ahead on 36 of 44, by +0.0026: consistent, and a
quarter of the gate. That makes three attempts to improve the table
from the perimeters alone, and three failures. So a ceiling was
computed, on both sets of fires: hand the table each day's true
amount of growth and its skill goes from +0.14 to +0.20; hand it the
true share burned at every distance as well and it reaches +0.28.
Neither of those forecasts knows which side of the fire burns. What
is left, 0.72 of the error, is direction.

**Question.** Does the table do better if it knows how surrounded a
cell is?

**What we ran.** E83's forecasts and split. Two facts per cell
outside the perimeter, in four classes each, cuts fixed beforehand:

| Fact | What it is | Classes |
|---|---|---|
| Surround (primary) | share of the 1.1 km square around the cell that has already burned | under 10 %, to 25 %, to 50 %, over 50 % |
| Rim near | share of that square that is edge that moved in the last day | none, under 3 %, to 8 %, over 8 % |

Each gives a table of burn share by distance, class, lead and whether
the fire grew the day before. Reference: E83's table.

**Result.**

| Days ahead | Table | Median skill (quartiles) | Above the reference on | Median gain (quartiles) | Gate |
|---|---|---|---|---|---|
| 1 | Distance, split by yesterday (E83) | +0.138 (+0.097 to +0.172) | | | |
| 1 | + surround | +0.139 (+0.096 to +0.172) | 26 of 44 | +0.0005 (−0.0019 to +0.0036) | fails |
| 1 | + rim near | +0.141 (+0.098 to +0.175) | 36 of 44 | +0.0026 (+0.0014 to +0.0038) | |
| 2 | Distance, split by yesterday | +0.152 (+0.105 to +0.186) | | | |
| 2 | + surround | +0.154 (+0.110 to +0.191) | 23 of 44 | +0.0006 (−0.0019 to +0.0036) | |
| 2 | + rim near | +0.153 (+0.103 to +0.189) | 33 of 44 | +0.0011 (−0.0000 to +0.0023) | |
| 3 | Distance, split by yesterday | +0.151 (+0.126 to +0.197) | | | |
| 3 | + surround | +0.153 (+0.126 to +0.198) | 25 of 44 | +0.0004 (−0.0019 to +0.0025) | |
| 3 | + rim near | +0.151 (+0.126 to +0.197) | 28 of 44 | +0.0005 (−0.0002 to +0.0014) | |

The one-day table after a day with growth, counted on the training
fires (share of cells that burn by the next night, by the share of
the surroundings already burned):

| Distance from the edge that moved | under 10 % | 10 to 25 % | 25 to 50 % | over 50 % |
|---|---|---|---|---|
| 125 m | 0.284 | 0.309 | 0.454 | 0.553 |
| 250 m | 0.215 | 0.289 | 0.363 | 0.407 |
| 500 m | 0.195 | 0.222 | 0.240 | 0.374 |
| 1 km | 0.095 | 0.097 | 0.166 | 0.249 |
| 2 km | 0.030 | 0.049 | 0.083 | 0.142 |

The pattern is as predicted and large in the odds. It moves the score
by nothing because the cells it singles out are few: within a
kilometre of the moving edge, 59 % of training cells are in the
lowest class and 1.4 % in the highest. A table earns skill by
separating many cells that burn from many that do not, and the bays
are small.

**How much is there to win, and where (after the run, not
pre-registered; both sets of fires).** Each column hands the
reference table more of the truth of the very day being forecast.
None of them knows which side of the fire burns.

| Fires | Days ahead | The table (a real forecast) | + the day's true amount | + the day's true depth | Left for direction |
|---|---|---|---|---|---|
| 2016–2019 (the table's own) | 1 | +0.143 | +0.203 | +0.286 | 0.714 |
| 2016–2019 | 2 | +0.168 | +0.251 | +0.333 | 0.667 |
| 2016–2019 | 3 | +0.169 | +0.245 | +0.344 | 0.656 |
| 2020–2021 (unseen) | 1 | +0.138 | +0.203 | +0.280 | 0.720 |
| 2020–2021 (unseen) | 2 | +0.152 | +0.238 | +0.308 | 0.692 |
| 2020–2021 (unseen) | 3 | +0.151 | +0.252 | +0.327 | 0.673 |

(Medians over fires. "True amount": the table's odds scaled, for that
fire-day, to add up to the cells that really burned. "True depth":
for that fire-day, the real share burned at each distance from the
moving edge, the same all round.)

Read across the unseen fires at one day:

- The table has +0.14.
- A perfect forecast of *how much* the fire grows tomorrow would add
  0.06. That is all the amount is worth on this score, and it is the
  most the weather work of E73 to E80 could ever buy.
- A perfect forecast of *how deep* as well would add another 0.08.
- The remaining 0.72 can only be won by knowing which stretches of
  the edge run and which do not.

The two sets of fires agree to within 0.01 at one day.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes: fire fills the bays in its own perimeter | **failed**: 26 of 44, median gain +0.0005 |
| 2 | At 250 m and 500 m the burn share rises across all four surround classes | held: 0.215, 0.289, 0.363, 0.407 and 0.195, 0.222, 0.240, 0.374 |
| 3 | Rim near also beats the reference on more than half the fires, by less than surround | half: 36 of 44, but by more than surround (+0.0026 against +0.0005) |
| 4 | Both gains are smaller at three days than at one | held, for what a gain of this size is worth |
| 5 | Surround's median gain at one day is under 0.05 | held |

**Questions this raises, and what would answer them.**

1. *Does the model know direction?* That is now the whole question,
   and E76 (running) is the first measure of it: the model's map
   against the table, and whether the model's probability adds to
   distance. On this scale, anything above about +0.3 at one day is
   direction.
2. *What could know direction?* Not the perimeters: the moving edge is
   in the table already, and its speed, its run, its surroundings and
   the satellite's active fire have each failed (E64, E70, E71, E84,
   here). What is left is outside the perimeters: the ground ahead
   (fuel, slope, barriers) and the wind. E68 says a box-mean wind
   does not point where these fires grow. That leaves the ground, on
   a hundred fires, as the one large untested input (DS-018's
   remaining fetch).
3. *Is +0.28 really the ceiling without direction?* It is the
   ceiling for forecasts that are the same all round the moving edge.
   A forecast could know that the fire's far flank is dead (the table
   already measures distance from the *moving* edge only) without
   knowing more. The number is a yardstick, not a theorem.

**What this means.**

- The reference table stands as E83 left it. Three additions (the
  weather fit's call in E75, yesterday's run in E84, the surroundings
  here) have each added under 0.003.
- On the Brier scale, with "no growth" at 0 and a perfect forecast at
  1: the table is at 0.14, everything knowable about amount and depth
  ends at 0.28, and the rest is direction.
- The work on *how much* (E65, E67, E73, E74, E78 to E80) was aimed at
  0.06 of the scale. It was worth doing to find that out. It is not
  where the score is.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`).
FireGraphNet's ablation is the nearest published statement of the
same thing: "cell features alone carry no pooled skill beyond the
distance rule" (PR-AUC 0.039 against the ring-distance null's 0.037),
while the full graph network reaches 0.071. Our surround class is the
simplest possible neighbourhood feature, a count in a square, and it
too adds nothing; whatever a graph network gains from its neighbours
is not this. We have not computed PR-AUC for our tables.

**Disclosures.** The training cell counts per class were printed
before the plan was written; no probability and no score was. The
class cuts and the 1.1 km window were fixed in the plan and not
varied. The ceiling table was made after the gate failed, on both
sets of fires; its two oracle columns use the outcome of the day
being forecast and are not forecasts. Fires in the set were selected
for having grown to 50 km².

**Provenance.** Scripts at `f0d13b1`; no binary; about six minutes
for the run, five for the ceiling.
