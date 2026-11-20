# E114 — the spread model started from and scored on the second record · MIXED (gate passes; two predictions of six failed, both in the model's favour) — with the infrared-flight perimeter as its state and its judge, the model's table gains +0.014 to +0.018 over the distance table on 21–24 unseen fires (FEDS, same fires and nights: +0.003 to +0.006), and its rank adds +0.0045 to the no-model mean at three days on 21 fires of 21 (FEDS: +0.0012 on 16). The no-model mean is still ahead of the model's table, and the map as issued is still below "no growth"

_Round 9 (2026-11-20) · model: 76 scenarios of variant `second125_t12` (the FEDS scenarios with only the truth changed: filed perimeters 2017–2019, infrared flights 2020–2021), seeds 0–4, 32 members, three observations ahead, amount weights with prior floor 0.02 and sharpness 3: 380 runs, none failed · tables and fits from 38 non-campaign fires of 2017–2019 (1,033 forecasts on regular days), scored on the non-campaign fires of 2020–2021 (34 in the variant, 1,271 forecasts; 24, 22 and 21 with five forecasts at one, two and three days) · beside it the standing FEDS runs of the same fires on the same issue nights and windows · runner `exp_r9_e114.py` · results `exp114_second_truth/`, `exp114_second_truth_scores.json` and its `.log`, `exp114_second_truth_check.log` · pre-registered TEST_PLAN v3.54 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Everything this round concluded about the spread
model was scored on the satellite record. Here the model is started
from the flown perimeter, corrected by it each night, and judged by
it. Most of the picture holds: the model's map as issued is worse
than forecasting no growth; a table built from its probability
helps a little; the no-model mean of two simple forecasts is ahead
of that table. Two things are better for the model than we
predicted. Its table adds three times what it adds on FEDS. And
*where* it puts fire within a distance row, which on FEDS added
almost nothing, adds a small amount on every one of 21 fires. The
flown record is the harder one to forecast with a distance table,
and the model makes up part of that.

**Question.** Does anything we concluded about the model change when
the flown perimeter is its state and its judge?

**Result.** Gain over the distance table, per fire: median
(quartiles), fires above.

The second record (flights) as state and truth:

| Days ahead | Fires | Distance table: skill | The model's table | Amount forecast | Yesterday's share | Mean of the two | The model's rank under the mean |
|---|---|---|---|---|---|---|---|
| 1 | 24 | +0.127 | **+0.014** (+0.005 to +0.026), 19 | +0.015 (+0.008 to +0.039), 20 | +0.011 (+0.004 to +0.033), 19 | +0.019 (+0.009 to +0.036), 20 | +0.023 (+0.012 to +0.041), 21 |
| 2 | 22 | +0.159 | **+0.018** (+0.010 to +0.031), 18 | +0.018 (+0.003 to +0.053), 17 | +0.017 (−0.000 to +0.033), 16 | +0.023 (+0.007 to +0.064), 20 | +0.026 (+0.014 to +0.067), 20 |
| 3 | 21 | +0.151 | **+0.017** (+0.003 to +0.030), 17 | +0.018 (+0.010 to +0.072), 17 | +0.007 (−0.006 to +0.040), 13 | +0.023 (+0.006 to +0.083), 18 | +0.024 (+0.013 to +0.088), 19 |

FEDS as state and truth, the same fires, issue nights and windows
(the standing runs and tables):

| Days ahead | Fires | Distance table: skill | The model's table | Amount forecast | Yesterday's share | Mean of the two | The model's rank under the mean |
|---|---|---|---|---|---|---|---|
| 1 | 24 | +0.149 | +0.006 (−0.001 to +0.016), 18 | +0.013 (+0.001 to +0.040), 19 | +0.010 (+0.002 to +0.028), 18 | +0.014 (+0.004 to +0.033), 20 | +0.016 (+0.006 to +0.034), 22 |
| 2 | 22 | +0.182 | +0.005 (−0.000 to +0.013), 16 | +0.009 (−0.003 to +0.030), 15 | +0.008 (+0.000 to +0.013), 17 | +0.008 (+0.002 to +0.028), 20 | +0.013 (+0.004 to +0.027), 20 |
| 3 | 21 | +0.174 | +0.003 (−0.008 to +0.013), 12 | +0.006 (−0.004 to +0.029), 12 | +0.002 (−0.000 to +0.010), 15 | +0.010 (+0.000 to +0.025), 17 | +0.012 (+0.002 to +0.027), 17 |

Over the no-model mean of the two:

| Days ahead | Second record: the model's table | Second record: the model's rank under the mean | FEDS: the model's table | FEDS: the model's rank under the mean |
|---|---|---|---|---|
| 1 | −0.007, above on 8 of 24 | **+0.0029** (+0.0017 to +0.0050), 22 of 24 | −0.007, 9 of 24 | +0.0009, 19 of 24 |
| 2 | −0.003, 10 of 22 | **+0.0044** (+0.0032 to +0.0058), 21 of 22 | −0.003, 7 of 22 | +0.0012, 16 of 22 |
| 3 | −0.008, 7 of 21 | **+0.0045** (+0.0034 to +0.0053), 21 of 21 | −0.002, 8 of 21 | +0.0012, 16 of 21 |

Paired, per fire, second record minus FEDS: median (quartiles),
fires where the second record is above.

| Days ahead | Fires | Distance table's skill | Gain of the model's table | Gain of the mean | Gain of the model's rank under the mean |
|---|---|---|---|---|---|
| 1 | 24 | −0.013 (−0.041 to +0.022), 8 | +0.005 (−0.010 to +0.018), 15 | +0.008 (−0.003 to +0.023), 18 | +0.011 (−0.002 to +0.026), 18 |
| 2 | 22 | −0.023 (−0.082 to +0.000), 7 | +0.008 (−0.009 to +0.026), 15 | +0.006 (−0.001 to +0.044), 16 | +0.009 (+0.002 to +0.047), 17 |
| 3 | 21 | −0.029 (−0.097 to −0.008), 4 | +0.008 (−0.016 to +0.028), 14 | +0.014 (+0.002 to +0.069), 17 | +0.017 (+0.003 to +0.076), 19 |

The map as issued, second record, skill over "no growth": −0.183
at one day (above zero on 6 of 24), −0.121 at two (7 of 22), −0.067
at three (10 of 21).

The gate (three days: the model's rank under the mean above the
mean by +0.003 at the median and on 60 % of fires): +0.0045 on
100 % of 21. **Passes.** On FEDS, same fires and nights, the same
quantity is +0.0012 on 76 %: below the bar on size.

**Predictions, scored.** Written before any run.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The distance table's skill at one day is lower in the second record than in FEDS | held: −0.013 paired, lower on 16 of 24; −0.029 at three days, lower on 17 of 21 |
| 2 | The model's table gains under +0.01 at every lead, and is above the table on half the fires at one day | **failed** on size: +0.014, +0.018, +0.017 (above on 19 of 24 at one day) |
| 3 | Yesterday's share passes the standing gate at one day | held, just: +0.011 on 79 % |
| 4 | At three days the mean of the two is above the model's table at the median and on 60 % of fires | held: +0.008 on 14 of 21 |
| 5 | The gate fails | **failed**: it passes |
| 6 | The map as issued is below "no growth" on more than half the fires at one day | held: 18 of 24 |

Five-fold inside the 38 training fires (filed perimeters; read
after the batch and before the test fires): the model's table
+0.003, +0.006, −0.008 over distance; the model's rank over the
mean +0.0013 (21 of 26), +0.0026 (15 of 21), +0.0031 (10 of 18). At
three days that is over the bar on size and under it on the share
of fires. So the gate passes on the flights and would not have
passed on the filed perimeters.

**Why.**

- *The flown record is harder for a distance table.* Its skill is
  0.013 to 0.029 lower than on FEDS on the same nights. FEDS's edge
  is a hull that moves outward evenly; a flown perimeter moves where
  the fire went. A table that knows only distance fits the first
  better.
- *So anything that knows direction has more to add.* The model's
  table, the amount forecast and the mean all gain more on the
  second record than on FEDS (paired medians +0.005 to +0.014),
  though fire by fire the differences straddle zero for the model's
  table (above on 14 or 15 fires of 21 to 24).
- *Why would the model's rank help on every fire?* A gain that
  small and that uniform (+0.0034 to +0.0053 between the quartiles)
  looks like one simple thing the model knows everywhere, not skill
  at spread. The candidate: the fuel map. The model never burns
  water, rock or bare ground. FEDS's hull runs straight across them
  and counts them burned; a flown perimeter goes round them. On
  FEDS that knowledge is punished or neutral, on the flights it is
  right. Not tested here (question 1).
- *The map as issued.* Below "no growth" as on FEDS (E92: −0.165 at
  one day; here −0.183): the amount is too large and the
  probabilities too sharp whichever record corrects the model.

**Questions this raises, and what would answer them.**

1. *Is the model's place on the flown record the fuel map?* No
   model needed: on the same fires and nights, a table by distance
   and burnable-or-not (the scenario's own fuel classes), made and
   scored in the flights and in FEDS. If it gains about +0.004 in
   the flights and nothing in FEDS, the gate here was passed by the
   fuel map, and the no-model mean should simply be given it. Next
   (E117).
2. *Filed against flown.* The training-fire check (filed perimeters)
   shows less than the test fires (flights). Different fires, and a
   different kind of record. The 2017–2019 fires have no flights in
   the published set, so this cannot be separated here.
3. *The model with both records.* E116's table reading the flown
   edge and FEDS's outline gains +0.107 on a simpler target. The
   model here sees only the flown perimeter. Giving it the satellite
   detections as a second observation is a change to the example
   model, permitted, and the first model experiment this result
   argues for.

**What this means.**

- The round's main conclusions about the model survive a change of
  judge: its raw map is poor, its table adds a little, the no-model
  mean is ahead of the table on two fires in three.
- One conclusion is weakened: "the model knows almost nothing about
  place" (E96: +0.003) was scored on a record whose edge is a hull.
  On the flown record place is small but there on every fire. What
  it is made of is the next question, and the answer may be the
  fuel map and not the spread rule.
- The best issuable forecast on the flown record is the model's
  rank under the no-model mean, +0.023 to +0.026 over a distance
  table, as it was on FEDS (+0.012 to +0.016).

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
learned and cellular models we hold are each trained and scored on
one satellite record (Next Day Wildfire Spread: network PR-AUC 28.4
against persistence 11.5; WildfireSpreadTS: best average precision
0.372), and none is scored on infrared-flight perimeters. The two
record-against-record studies in the file (Scaduto, Chen and Jin
2020: 61 % of pixels on the same day; Liu and co-authors 2024,
relayed and not re-read: area change r 0.86) say how far a
satellite record is from the flights, not how a model does on
them. Ours on 21 unseen fires at three days with the flights as
state and truth: model's table +0.017 over a distance table,
no-model mean +0.023, the model's rank under it +0.024.

**Disclosures.** The tables on the second-record side come from
1,033 forecasts on filed perimeters of mixed methods; on the FEDS
side from all standing FEDS training forecasts. Only forecasts on
regular days are read (gaps in the flights thin them), so 21 to 24
of 34 test fires reach five forecasts at a lead. Flights begin
after ignition: the model starts from a large fire. The amount
fit's history terms are gains over gaps of unequal length.
Campaign fires are in the variant and in neither tables nor scores
(Pier 24, Buck 39, Ferguson 87, Bear 124 regular forecasts). The
paired differences are medians of per-fire differences with
quartiles that mostly straddle zero; only the model's rank over the
mean is one-sided. The training-fire check was read after the batch
and before the test fires, and is reported above. E116 (no model)
was run on other cores while the batch ran. Five seeds; none
failed.

**Provenance.** Binary `5e3d76d` (clean HEAD at batch start); 380
runs in 29 minutes on two workers; scored at `c995083`.
