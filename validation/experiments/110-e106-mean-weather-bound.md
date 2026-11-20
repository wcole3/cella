# E106 — the weather bound for the mean of the two no-model forecasts · ANSWERED (both gates pass) — given the window's own weather, the mean of the amount forecast and yesterday's share gains +0.023, +0.029 and +0.032 on unseen fires where the issuable mean gains +0.011, +0.013 and +0.018, and it matches the model's table on the pack at three days on every fire but Bear. The model's three-day lead on four pack fires is the weather; on Bear it is not

_Round 9 (2026-11-20) · no model run: E105's pipeline on the amount-weighted model's stored reports (E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m), seeds 0–4 · tables and class fits from the 47 pre-fire FEDS fires of 2017–2019 (4,905 forecasts) · the window's weather is gridMET, an analysis: an upper bound · runner `exp_r9_e106.py` · results `exp106_mean_weather.json`, `exp106_mean_weather.log` · pre-registered TEST_PLAN v3.45 · ticket DS-057 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The spread model is handed the wind of the days it
forecasts. The no-model mean (E105) was handed the weather of the
night before. Here the amount half of the mean is given the window's
own weather as recorded afterwards, which no forecast can beat. Two
things follow. On 37 to 39 unseen FEDS fires the mean then gains
+0.023, +0.029 and +0.032 over the distance table at one, two and
three days, against +0.011, +0.013 and +0.018 without; fire by fire
+0.005, +0.010 and +0.009 more, on 28 to 31 fires. That is the most a
weather forecast could add to the forecaster now carried. And on the
pack at three observations ahead the mean with weather is within
0.005 of the model's table or above it on Brattain, Buck, Ferguson
and Pier (ahead by 0.012 on Brattain and 0.048 on Buck). On Bear it
is at +0.005 against the model's +0.033: weather does not close Bear.

**Questions.** (a) What is the window's weather worth to the
forecaster now carried? (b) Given it, does the mean match the model
on the pack at three days?

**Result.** Gain over the distance table. "Own weather" arms are
upper bounds.

The pack at 120 m, three observations ahead (in brackets even- and
odd-numbered forecasts):

| Fire | Forecasts | The model's table | Mean of the two (E105) | Amount forecast, own weather | Mean, own weather |
|---|---|---|---|---|---|
| Bear | 9 | +0.033 | +0.008 | −0.055 | +0.005 (+0.013, −0.005) |
| Brattain | 16 | +0.016 | +0.017 | +0.043 | +0.028 (+0.031, +0.025) |
| Buck | 24 | +0.101 | +0.120 | +0.139 | +0.149 (+0.141, +0.157) |
| Ferguson* | 24 | +0.004 | −0.002 | −0.000 | −0.000 (−0.001, +0.001) |
| Pier* | 25 | +0.033 | +0.026 | +0.027 | +0.031 (+0.021, +0.044) |
| Median | | +0.033 | +0.017 | +0.027 | +0.028 |

Pack fires (of five) within 0.005 of the model's table or above it:

| Lead | Mean of the two (E105) | Yesterday's share | Amount forecast, own weather | Mean, own weather |
|---|---|---|---|---|
| 1 | 5 | 5 | 3 | 5 |
| 2 | 4 (not Ferguson) | 5 | 2 | 4 (not Bear) |
| 3 | 2 | 3 | 3 | 4 (not Bear) |

The FEDS fires of 2020–2021, median (quartiles), fires above the
distance table:

| Days ahead | Fires | The model's table | Mean of the two (E105) | Amount forecast, own weather | Mean, own weather | Mean, own weather over the mean, fire by fire |
|---|---|---|---|---|---|---|
| 1 | 39 | +0.0058, 29 | +0.0114 (+0.0052 to +0.0319), 31 | +0.0255 (+0.0043 to +0.0549), 31 | +0.0229 (+0.0081 to +0.0421), 32 | +0.0046 (+0.0007 to +0.0174), 31 |
| 2 | 38 | +0.0038, 25 | +0.0133 (+0.0029 to +0.0364), 31 | +0.0271 (+0.0116 to +0.0595), 32 | +0.0289 (+0.0116 to +0.0553), 32 | +0.0095 (+0.0007 to +0.0236), 31 |
| 3 | 37 | +0.0018, 20 | +0.0175 (+0.0022 to +0.0366), 30 | +0.0212 (+0.0117 to +0.0662), 30 | +0.0315 (+0.0102 to +0.0444), 32 | +0.0092 (+0.0030 to +0.0233), 28 |

**Gate (a), the test fires, three ahead.** Asked: the mean with own
weather above the mean on at least 60 % of fires, median at least
+0.003. Got: 28 of 37 (76 %), +0.0092. **Passes.**

**Gate (b), the pack at 120 m, three ahead.** Asked: within 0.005 of
the model's table or above it on at least four of five fires. Got:
four (Brattain, Buck, Ferguson, Pier); Bear is 0.028 below.
**Passes.**

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate (a) passes, with a median gain of +0.004 to +0.009 | the gate passes; the gain is +0.0092, 0.0002 above the range |
| 2 | Gate (b) passes with four: every fire but Bear | held |
| 3 | On Bear at three ahead the mean with own weather is not above the mean with the night before's (+0.008) | held: +0.005 |
| 4 | On the test fires the mean with own weather is within 0.003 of the amount forecast with own weather fire by fire at every lead, and above the table on more fires | **half**: within 0.003 at every lead (−0.0012, −0.0021, −0.0006); on more fires at one and three days (32 and 32 against 31 and 30), the same number at two |

**What the weather is worth.**

- *To the carried forecaster on unseen fires:* at most +0.005 at one
  day and +0.009 to +0.010 at two and three, fire by fire. The bound
  is for a perfect forecast; a real one keeps a share of it that we
  have not measured.
- *It is steadier in the mean than alone.* The amount forecast with
  own weather has lower quartiles of +0.004 to +0.012; the mean's are
  +0.008 to +0.012 and it is ahead of the table on as many fires or
  more. Fire by fire the two are level.
- *On the pack at three days it is the model's lead, on four fires.*
  Without weather the mean is within reach of the model on two; with
  it on four, and well ahead on Brattain and Buck. The model has the
  window's wind and these tables did not.

**Bear is a different problem.** Every forecast with the class form
in it loses on Bear, with or without weather (−0.047, −0.055), and
dilutes yesterday's share when averaged with it (+0.046 alone, +0.008
and +0.005 in the means). The true class is worth +0.009 there
(E100). So on Bear the class tables are wrong, not the class
forecast, and no weather mends that. What works on Bear with no model
is yesterday's share at full weight; what would say "use full weight
here" the night before is not known. Bear has 9 forecasts at three
ahead in this pipeline; the halves of the mean with weather disagree
in sign (+0.013, −0.005).

**Questions this raises, and what would answer them.**

1. *What does a real forecast keep of the bound?* The stake is now
   sized for the forecaster carried: up to +0.009 at two and three
   days on unseen fires, and the three-day match with the model on
   the pack. The GFS fetch (DS-044) is the test and is the operator's
   decision.
2. *Why are FEDS-fire class tables wrong for Bear?* Candidates: Bear
   is far larger than the training fires, so "advance per edge cell"
   means something else on it; its growth is on a few stretches of a
   long edge. A check that needs no new data: the true-class ceiling
   on the largest FEDS test fires against the smallest. If the
   ceiling falls with size, the class needs a size term or a
   different denominator (the moving edge). *Added after E107:* the
   size candidate is wrong. Every forecast of Bear scored here is of
   a fire below the training fires' median area ([E107](111-e107-switch.md)).
3. *Can the weight on yesterday's share be chosen by fire?* Same
   check, read the other way: if yesterday's share beats the class
   forecast on the largest unseen fires, size is the switch.

**What this means.**

- With the window's weather known, a forecast with no spread model
  matches or beats the model's table on four pack fires of five at
  three days, and gains +0.03 on unseen fires where the model's table
  gains +0.002 to +0.006.
- The spread model's remaining lead over every table is Bear at two
  and three days.
- The case for fetching real weather forecasts is stronger than
  after E99: the bound is larger in this forecaster (+0.032 against
  +0.018 at three days) and it is what separates the tables from the
  model on the pack.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
models we hold that use weather are given it as analysed or observed,
as the bound here is: Next Day Wildfire Spread's inputs are the day's
gridded weather (network PR-AUC 28.4, random forest 22.5, logistic
regression 19.8, persistence 11.5); WildfireSpreadTS adds GFS
forecast fields to gridMET and reports that adding all features to
vegetation alone lowers its best model from 0.372 to 0.321 average
precision. None reports the same model with analysed and with
forecast weather. Ours on 37 unseen fires at three days, gain over a
distance table: night-before weather +0.018, the window's own weather
+0.032.

**Disclosures.** Seen before the plan: the arms five-fold inside the
47 training fires (`--check`: the mean with own weather +0.015,
+0.014, +0.016; +0.005, +0.004, +0.006 over the mean). Known before
scoring: every other arm on the pack and the test fires, and so by
the convexity of the score a floor for the new mean on each pack
fire; the plan lists the floors, and predictions (2) and (3) were
made with them in hand. Gate (b) at the floors already held on three
fires and left Pier at the margin; Pier came in 0.002 below the
model. E104's runner gained a switch for the two own-weather arms;
with it off earlier results are unchanged. The class fit with own
weather is logistic (E99's and E100's bound arm) and the night-before
one is trees averaged with base rates, as registered in those
experiments; the two were not re-fitted in a common form.

**Provenance.** Scored at `bfe7436`; 29 seconds. Reports from
binaries recorded in E92's confirmation and E95 (`c392d87`).
