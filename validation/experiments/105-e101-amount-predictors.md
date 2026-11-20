# E101 — the model's expected count and the half-days as predictors of the amount · ANSWERED (both gates fail) — the spread model's expected count of burned cells is no better a guide to the amount than yesterday's gain, and adds nothing to a fitted amount forecast on unseen fires; the half-days add +0.0025 at three days inside the training fires, under the bar, so nothing went to the test fires. On Bear the model's gain is not carried by its count

_Round 9 (2026-11-20) · no model run: E100's pipeline on the amount-weighted model's stored reports (E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m), seeds 0–4 · tables and class fits from the 47 pre-fire FEDS fires of 2017–2019 (4,905 forecasts) · runner `exp_r9_e101.py` · results `exp101_scan.json`, `exp101_amount_predictors.json` and their `.log` · pre-registered TEST_PLAN v3.40 · ticket DS-052 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E100 left two things apart. The spread model's own
expected count of burned cells had never been a predictor in the
fitted forecast of the amount, and E99's half-days had never been in
the pipeline that reads the model's reports. Both were put in. The
model's count ranks a fire's days by how much they burn about as well
as yesterday's gain does, and a little worse on most fires. Added to
history and the night before's weather it changes the amount forecast
by −0.000 to −0.002 on 37–39 unseen FEDS fires. On the pack it helps
on Brattain and Pier (+0.010, +0.011), not on Bear, where the model's
table is +0.033 ahead of the distance table and the amount forecast
with the model's count in it is −0.048. The half-days, scanned inside
the training fires under the model's rank, add +0.0025 at three days
on 26 fires of 40: short of the +0.003 the plan asked, so no set was
promoted and E100's forecaster stands.

**Questions.** (a) Is the model's amount the same information as the
fitted amount? (b) Do the half-days add to the combined forecaster?

**Result (a).** Gain over the distance table, three observations
ahead. "Amount" is the true-class distance tables mixed under a class
forecast from the named predictors.

The pack at 120 m (primary):

| Fire | Forecasts | The model's table | Amount: night before (E100) | Amount: the model's count alone | Amount: night before + the model's count | True class (ceiling of the form) | Rank correlation with the true gain: the model's count / yesterday's gain |
|---|---|---|---|---|---|---|---|
| Bear | 9 | +0.033 | −0.047 | +0.016 | −0.048 | +0.009 | +0.05 / +0.40 |
| Brattain | 16 | +0.016 | +0.022 | +0.018 | **+0.032** | +0.057 | +0.88 / +0.86 |
| Buck | 24 | +0.101 | +0.119 | +0.094 | +0.113 | +0.306 | +0.37 / +0.49 |
| Ferguson* | 24 | +0.004 | −0.007 | −0.004 | −0.006 | −0.001 | +0.43 / +0.28 |
| Pier* | 25 | +0.033 | +0.016 | +0.019 | +0.027 | +0.057 | +0.91 / +0.84 |
| Median | | +0.033 | +0.016 | +0.018 | +0.027 | +0.057 | |

The FEDS fires of 2020–2021, median over fires (fires above zero):

| Days ahead | Fires | The model's table | Amount: night before | Amount: the model's count alone | Amount: night before + the model's count | Night + count over night alone | Rank correlation, the model's count / yesterday's gain | Fires where the model's is the higher |
|---|---|---|---|---|---|---|---|---|
| 1 | 39 | +0.0058 (29) | +0.0110 (30) | +0.0091 (26) | +0.0099 (32) | −0.0002 (19) | +0.65 / +0.74 | 9 |
| 2 | 38 | +0.0038 (25) | +0.0126 (28) | +0.0049 (24) | +0.0165 (30) | −0.0000 (19) | +0.64 / +0.68 | 7 |
| 3 | 37 | +0.0018 (20) | +0.0130 (29) | +0.0044 (22) | +0.0075 (30) | −0.0023 (17) | +0.62 / +0.65 | 14 |

The "over night alone" column is the median of each fire's
difference, not the difference of the two medians beside it.

**Gate (a), the pack at 120 m, three ahead.** Asked: the amount
forecast with the model's count within 0.005 of the better of the
model's table and the night-before amount forecast, on at least four
of five fires. Got: one (Brattain, where it is above both). Buck and
Pier miss by 0.001 (0.006 below the better); Ferguson by 0.005; Bear
by 0.076. **Fails.**

**Result (b).** The scan, five-fold by fire inside the 47 training
fires, read under the model's rank; gain over the night-before set
under rank, median (quartiles), fires above:

| Days ahead | Fires | Night + the model's count | Half-days + night | Half-days + night + the model's count |
|---|---|---|---|---|
| 1 | 45 | −0.0005 (−0.0034 to +0.0047), 21 | +0.0004 (−0.0062 to +0.0068), 25 | +0.0006 (−0.0066 to +0.0081), 24 |
| 2 | 42 | +0.0004 (−0.0050 to +0.0027), 24 | +0.0006 (−0.0045 to +0.0056), 24 | +0.0018 (−0.0051 to +0.0098), 25 |
| 3 | 40 | −0.0017 (−0.0049 to +0.0024), 14 | +0.0025 (−0.0015 to +0.0097), 26 | −0.0001 (−0.0066 to +0.0052), 19 |

**The promotion rule.** At three ahead the best candidate is the
half-days with the night before: +0.0025 on 26 of 40 (65 %). The rule
asked +0.003. **None promoted; gate (b) was not run.** No candidate
was scored on the test fires under rank.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate (a) fails; on Bear the forecast with the model's count stays more than 0.005 below the model's table | held: 0.081 below |
| 2 | On the pack, night + count is above night alone on at least three of five fires at three ahead | held, thinly: three (Brattain +0.010, Pier +0.011, Ferguson +0.0004) |
| 3 | On the test fires the median gain of night + count over night is within 0.002 of zero at every lead | **failed** at three ahead: −0.0002, −0.0000, −0.0023 |
| 4 | The model's count has the higher rank correlation on at least three of five pack fires at three ahead, and on fewer than half the test fires at every lead | held: three (Brattain, Ferguson, Pier); 9, 7 and 14 of 39, 38 and 37 |
| 5 | The scan promotes a set with the half-days; on the test fires it gains under +0.003 | **failed** at the first step: nothing was promoted |

**Why the model's count adds nothing.**

- *It is persistence with a spread around it.* Within a fire the
  model's count and yesterday's gain order the days almost alike
  (+0.62 and +0.65 with the true gain at three days on the test
  fires; +0.51 and +0.61 on the training fires). The filter is fed
  yesterday's growth, so its count carries yesterday's growth. A fit
  that already has three days of gains has little left to take from
  it.
- *Its level is loose.* On the training fires' growth windows the
  count over the true gain has quartiles 0.5 and 2.0 at one day and
  0.5 and 2.7 at three. On the pack at three days the median of that
  ratio is 0.96 to 2.4 by fire.
- *Alone it is the weakest set.* The count by itself as the class
  predictor is below the night-before set on 26 of 37 test fires at
  three days (median −0.010) and its log loss on the true class is
  higher.
- *The stated risk did not decide it.* The fit learned the count's
  worth on FEDS fires and was applied to the pack. On the pack the
  count orders the days better than yesterday on three fires by 0.02
  to 0.15, and worse on Buck by 0.12 and on Bear by 0.35. It is not a much better guide
  to the amount on the pack than on FEDS fires.

**What the model has on Bear is not its count.** Three experiments
now bound it. Its ranks within a distance row are worth nothing there
(E96: −0.007). Its count does not order Bear's days (+0.05) and does
not rescue the class forecast (−0.048). The true class itself is
worth only +0.009 on Bear and −0.001 on Ferguson with these tables,
so on those two fires a forecast of this form has no room whatever
is put in it. Yet the model's table gains +0.032 to +0.036 on Bear at
every lead, and at three ahead in both halves of its forecasts
(+0.034, +0.032). What is
left in a table read by distance and probability, once the rank
within a row and the day's total are taken out, is how the
probability falls with distance on that day: the depth profile.
That is an inference by elimination from 9 forecasts on one fire,
not a measurement.

**Questions this raises, and what would answer them.**

1. *Is the model's addition on the pack its depth profile?* A table
   read by distance and the mean of the model's probability in that
   distance row keeps the profile and drops the order of cells within
   a row. If it recovers the model's table on
   the pack and on the hundred fires, the three-way split is: place
   within a row (+0.003, E96), the day's total (nothing beyond
   history, here), the profile (the rest). E102, registered next.
2. *If it is the profile, can a profile be had with no model?*
   Yesterday's own profile (the share burned at each distance from
   yesterday's edge) is on file for every fire. That is E102's second
   arm if the first holds.
3. *Are four classes enough on the pack?* The true class is worth
   +0.31 on Buck and +0.06 on Brattain and Pier, and nothing on Bear
   and Ferguson, with tables from FEDS fires. A look after the
   scoring found no fire whose advance runs off the top class (the
   largest three-day advance on the pack is 17.7 edge depths, on
   Brattain; the training fires' top class has a 95th percentile of
   35). The classes' range is not the limit on Bear.
4. *The half-days* fell 0.0005 short inside the training fires and
   the rule was fixed first. They are not scored on the test fires
   here, and E99's thin pass (+0.01001 at three days) gets no second
   pipeline's support from this.

**What this means.**

- The model's amount, as one number, is not worth carrying into a
  fitted forecaster. On unseen fires it is yesterday's growth again.
- The best issuable forecast on unseen fires is unchanged: the
  night-before amount forecast with the model's rank (E100, +0.014 to
  +0.016).
- On the pack the model still has something a class of the total
  cannot hold. It is narrowed to how deep the day's fire goes at each
  distance.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Persistence as
the thing a model must beat is reported by the WildfireSpreadTS
benchmark, where the networks reach an average precision of 0.29 to
0.37 on next-day active fire against persistence's 0.19; that target
is the day's detections, not a cumulative burned mask, and the paper
does not score any model's expected area against the day's true
area. The one published test we hold that fixes the amount and
scores the rest is ForeFire on 80 Corsican fires, each run stopped at
the observed area: mean Jaccard 0.29 for the best of four spread
models per fire. Neither sets a simulator's own forecast of the
amount beside a persistence forecast of it. Ours, within a fire on 37
unseen fires at three days: rank correlation with the true gain
+0.62 for the spread model's expected count, +0.65 for yesterday's
gain.

**Disclosures.** Seen before the plan (`--check`, training fires
only, no fit and no score): the half-day terms line up with the
scenarios; the count-to-gain ratio's quartiles; the within-fire rank
correlations on the training fires (+0.51 to +0.61 for the count,
+0.61 to +0.65 for yesterday). E100's arms on the pack and the test
fires had been seen. The count is the mean of five runs. Bear has 9
forecasts at three ahead; its count-alone result differs by half
(+0.052 on even-numbered forecasts, −0.029 on odd). The class
occupancy on the pack (question 3) was looked at after scoring and
is not a registered result. E100's runner gained two output fields
(the expected count, the edge) for this experiment; its own results
reproduce to the digit here.

**Provenance.** Scan and scoring at `0a7461b`; 125 and 46 seconds.
Reports from binaries recorded in E92's confirmation and E95
(`c392d87`).
