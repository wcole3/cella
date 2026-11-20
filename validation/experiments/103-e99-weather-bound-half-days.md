# E99 — the weather upper bound on unseen fires; the fire's last half-days · (a) PASSES, (b) PASSES at the bar — given the window's own weather a hedged amount forecast lifts the table by +0.023 to +0.027 on 30–31 of 37 unseen fires, about a third of what the true amount is worth. The best forecast that can be issued the night before (history, the last four half-days' growth and fire pixels, yesterday's weather) was promoted from the training fires and gains +0.0100 at three days on 26 of 37: the first issuable addition to reach +0.01, by the width of a rounding

_Round 9 (2026-11-20) · no model run: E98's forecasts, classes, tables and fits · (a) two arms fitted on the 56 FEDS fires of 2016–2019, scored on the fires of 2020–2021 (37 with at least five forecasts) · (b) scan five-fold by fire inside the training fires, one arm promoted by E98's rule and scored on the same 37 · runner `exp_r9_e99.py` · results `exp99_scan.json`, `exp99_upper_bound.json`, `exp99_promoted.json` and their logs · pre-registered TEST_PLAN v3.38 · ticket DS-050 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E98 found, inside the training fires, that a hedged
forecast of how far a fire will advance pays when it is given the
weather of the day itself and not when it is given what is on file
the night before. Both halves were taken to unseen fires. (a) The
upper bound holds and is larger there: +0.024, +0.027 and +0.023 at
one, two and three days, ahead on 31, 30 and 30 of 37 fires. That is
real, and it is a bound: gridMET is made after the fact. (b) One more
thing is on file the night before and had not been used: FEDS records
growth and new fire pixels every twelve hours. Added to history and
yesterday's weather, in trees averaged with the base rates, it was
the one issuable arm to clear the bar inside the training fires at
three days (+0.0114, 31 of 48), so the rule sent it to the test
fires. There it gains +0.0093, +0.0113 and +0.0100 at one, two and
three days on 28, 27 and 26 of 37. The standing gate asks +0.01 on
60 % at three days: it passes with nothing to spare. Every earlier
addition to the table on these fires was under +0.01; two forecasts
of the amount reach it, one of them issuable.

**Question.** (a) Does the window's own weather forecast the amount
on unseen fires? (b) Do the fire's last half-days?

**Result (a): the upper bound, on the fires of 2020–2021.**

| Days ahead | Grew-or-not table: median skill | Logistic + the window's own weather (primary): median gain (quartiles) | Fires ahead | Trees, half: median gain | Fires ahead | True class: median gain | Gate |
|---|---|---|---|---|---|---|---|
| 1 | +0.130 | +0.0242 (+0.0086 to +0.0538) | 31 of 37 | +0.0220 | 30 | +0.0794 | |
| 2 | +0.138 | +0.0268 (+0.0101 to +0.0519) | 30 of 37 | +0.0232 | 29 | +0.0847 | |
| 3 | +0.138 | +0.0227 (+0.0161 to +0.0663) | 30 of 37 | +0.0260 | 30 | +0.0912 | **passes** |

Fire by fire the logistic arm recovers a median 35 to 39 % of what
the true class is worth.

**Result (b): the scan inside the training fires** (median gain over
the grew-or-not table, five-fold by fire; fires ahead of 48).

| Class forecast | One day | Two days | Three days |
|---|---|---|---|
| Trees, half: history | +0.0056 (30) | +0.0033 (26) | +0.0023 (27) |
| Trees, half: history + the night before's weather | +0.0087 (34) | +0.0057 (31) | +0.0023 (25) |
| Trees, half: history + the half-days | +0.0069 (30) | +0.0066 (31) | +0.0055 (30) |
| Trees, half: history + the half-days + the night before's weather | +0.0094 (35) | +0.0075 (32) | **+0.0114 (31)** |
| Logistic: history | +0.0012 (27) | +0.0007 (26) | +0.0010 (25) |
| Logistic: history + the night before's weather | +0.0051 (28) | +0.0014 (25) | +0.0037 (28) |
| Logistic: history + the half-days | +0.0055 (31) | +0.0041 (26) | +0.0000 (24) |
| Logistic: history + the half-days + the night before's weather | +0.0074 (36) | +0.0009 (26) | +0.0008 (24) |

**The promoted arm on the test fires** (trees, half: history + the
half-days + the night before's weather).

| Days ahead | Median skill (reference) | Fires ahead | Median gain (quartiles) | Against +0.01 on 60 % |
|---|---|---|---|---|
| 1 | +0.135 (+0.130) | 28 of 37 | +0.0093 (+0.0013 to +0.0339) | short by 0.0007 |
| 2 | +0.147 (+0.138) | 27 of 37 | +0.0113 (−0.0026 to +0.0246) | meets |
| 3 | +0.168 (+0.138) | 26 of 37 | +0.0100 (−0.0039 to +0.0359) | **passes** (+0.01001) |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate (a) passes | held |
| 2 | The logistic arm's median gain at one day on the test fires is at least +0.008 | held: +0.0242 |
| 3 | The halved-trees arm is within 0.008 of the logistic one at every lead | held (largest difference 0.0036) |
| 4 | No arm with the half-days meets the bar at three days | **failed**: one does, +0.0114 on 31 of 48, and passes on the test fires |
| 5 | The best half-days arm at one day gains between +0.004 and +0.014 out of fold | held: +0.0094 |
| 6 | In the halved trees the half-days add to history at one day | held: +0.0069 against +0.0056 |

**How much to believe (b).** It is the best of twelve issuable arms at
the gate's lead (the eight above and the four unhalved trees), picked
on the training fires, and it cleared the bar
there by 0.0014 and on the test fires by 0.00001. The same arm is
positive on 70 to 76 % of unseen fires at every lead and its three
medians are +0.009, +0.011, +0.010, so that it helps is not in doubt;
that it is worth exactly +0.01 is. The logistic fit on the same
predictors gains nothing at three days inside the training fires, so
the gain needs the trees' interactions and their halving. Read it as
"about +0.01, on about seven fires in ten".

**Where the forecasts on unseen fires now stand** (three days;
median gain over the grew-or-not table; sets of fires and forecasts
differ between rows, so neighbours, not a ranking):

| Addition to the table | Gain | Can be issued |
|---|---|---|
| The spread model's ranks (where) (E96) | +0.003 | yes |
| Yesterday's advance class (E97) | +0.0025 | yes |
| The spread model's map (E88, E92) | +0.006 to +0.008 | yes |
| Amount forecast: history + half-days + the night before's weather (here) | +0.010 | yes |
| Amount forecast with the window's own weather (here) | +0.023 | no: needs the weather |
| The true class of the advance (E97, here) | +0.08 to +0.09 | no: a ceiling |

**Questions this raises, and what would answer them.**

1. *What does a real day-ahead forecast keep of +0.023?* The
   issuable arm already has +0.010, so the stake of a weather
   forecast is at most +0.013 on top. The GFS archive route exists
   and costs hours of requests to another institution's server
   (E98, question 2). Put to the operator with this number.
2. *Where is the other two-thirds of the amount?* Perfect weather
   gets 35 to 39 % of the true class. The rest is not in daily
   weather over the fire's box. Candidates: sub-daily wind (the
   run-day hours), suppression, and fuel reached; none is on file
   for the hundred fires.
3. *Does this beat the spread model where the model is good?* On the
   pack the amount-weighted model's map adds +0.02, mostly amount
   (E96). The pack has daily masks and its own weather; the amount
   forecaster fitted on the hundred fires could be read on the pack
   at daily steps (no half-days there). If it matches the model, the
   model's remaining contribution is its +0.003 of place.
4. *Do the two add?* The model's map and this forecaster are both
   mostly amount. A table reading the model's rank (place) under
   this amount forecast would be the first forecaster to use each
   for what it knows.

**What this means.**

- The best forecast we can issue on unseen fires three days out is
  now a distance table mixed over a hedged forecast of the amount,
  with no spread model in it: +0.168 against the table's +0.138 on
  these fires and forecasts.
- Weather matters to fire growth in this record as the amount, and
  as the day's own. On fire-days it took 5.5 % off the error in how
  much (E73); on the forecast we would issue it is the largest
  addition found.
- The amount has a ceiling of +0.09 and a way in. Direction has
  neither.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The Next Day
Wildfire Spread network is given GRIDMET's daily weather, an
analysis as our upper bound is, and reports a cell-level PR-AUC of
28.4 against persistence's 11.5; it does not report what the weather
adds by itself, and found a network given only the previous mask had
the higher recall. FireGraphNet reports 0.071 against a ring-distance
null's 0.037. We hold no published figure for a forecast issued with the
night before's information only. Ours, on unseen fires at three
days: +0.010 Brier skill from the night before, +0.023 with the
day's weather, over a table at +0.138.

**Disclosures.** The half-day predictors were added after E98's scan
was seen; no arm with them was fitted before the plan. The promoted
arm is the best of eight at one lead and its margin over the bar is
smaller than any plausible error in the median; it was scored on the
test fires once. The halving weight and all fit settings are E98's,
unvaried. The test set here is 37 fires (forecasts from a fire's
fourth day with weather on file), not E83's 44, and its reference is
+0.138 where E83's is +0.151. FEDS's 12-hour new-pixel counts depend
on overpass coverage; a cloudy pass may read as a quiet half-day.

**Provenance.** Scan, confirmation and promoted arm at `c8a1827`;
about 80 seconds each.
