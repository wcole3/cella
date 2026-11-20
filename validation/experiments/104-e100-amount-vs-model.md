# E100 — the no-model amount forecaster against the spread model · MIXED (the gate fails on the pack; the reverse on unseen fires) — on the same forecasts and distances, a small fitted forecast of the amount beats the model's map on Buck and Brattain and loses to it on Bear, Ferguson and Pier; on 37–39 unseen FEDS fires it gains +0.011 to +0.013 where the model's map gains +0.002 to +0.006. The model's rank adds +0.001 to +0.003 on top of the amount forecast on both sets

_Round 9 (2026-11-20) · no model run: the forecasts and distance rows of the amount-weighted model's stored reports (E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m), seeds 0–4 · tables and class fits from the 47 pre-fire FEDS fires of 2017–2019 (4,905 forecasts) · scored on the pack's five pre-fire fires and on the FEDS fires of 2020–2021 · forecasts from a fire's fourth observation with gridMET weather on file · runner `exp_r9_e100.py` · results `exp100_amount_vs_model.json`, `exp100_amount_vs_model.log` · pre-registered TEST_PLAN v3.39 · ticket DS-051 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E96 said the spread model's addition to a distance
table is mostly a forecast of the amount; E97 to E99 built a forecast
of the amount with no model in it. This sets the two side by side on
identical forecasts, with every table and fit taken from 47 FEDS
fires that are in neither test set. On the pack, where the model is
at its best, the gate asked the no-model forecast to come within
0.005 of the model on four fires of five at three observations
ahead. It does on two. It beats the model clearly on Buck (+0.119
against +0.101; +0.165 against +0.068 at one ahead) and on Brattain,
and loses on Pier (by 0.017), Ferguson (0.010) and Bear (0.080). On
the unseen FEDS fires the order is the other way round at every lead:
the amount forecast +0.011, +0.013, +0.013, the model's map +0.006,
+0.004, +0.002. Putting the model's rank under the amount forecast,
each used for what it knows, adds +0.001 to +0.003 on both sets and
gives the best issuable forecast on unseen fires so far: +0.014 to
+0.016 over the table, on about eight fires in ten.

**Question.** Where the spread model is good, does a forecast of the
amount with no model in it do as well?

**Result, the pack at 120 m.** Gain over the 47-fire distance table
(split by grew or not), three observations ahead; in brackets the
even- and odd-numbered forecasts.

| Fire | Distance table | Distance × the model's probability | Amount forecast, night before (no model) | Amount forecast, own weather (a bound) | Model's rank under the night-before amount | True class (a ceiling for this form) |
|---|---|---|---|---|---|---|
| Bear | +0.248 | +0.033 (+0.034, +0.032) | −0.047 (−0.040, −0.056) | −0.055 | −0.059 | +0.009 |
| Brattain | +0.218 | +0.016 (+0.016, +0.016) | +0.022 (+0.016, +0.030) | +0.043 | +0.024 | +0.057 |
| Buck | −0.066 | +0.101 (+0.098, +0.104) | +0.119 (+0.145, +0.093) | +0.139 | +0.116 | +0.306 |
| Ferguson* | +0.366 | +0.004 (+0.004, +0.004) | −0.007 (−0.009, −0.004) | −0.000 | −0.001 | −0.001 |
| Pier* | +0.305 | +0.033 (+0.030, +0.036) | +0.016 (+0.023, +0.006) | +0.027 | +0.016 | +0.057 |
| Median, three ahead | +0.248 | +0.033 | +0.016 | +0.027 | +0.016 | +0.057 |
| Median, one ahead | +0.225 | +0.028 | +0.022 | +0.025 | +0.023 | +0.024 |

(One and two ahead per fire: `exp100_amount_vs_model.log`. At one
ahead: Buck +0.068 for the model against +0.165; Brattain +0.017
against +0.024; Pier +0.028 against +0.022; Ferguson +0.007 against
−0.000; Bear +0.032 against −0.004.)

**The gate, the pack, three ahead.** Asked: the night-before amount
forecast within 0.005 of the model's table or above it on at least
four of five fires. Got: two (Brattain, Buck). **Fails: the model is
ahead** on three.

**Result, the FEDS fires of 2020–2021**, the same tables and fits,
the same forecasts for every column. Median gain over the distance
table (quartiles), fires ahead of it.

| Days ahead | Fires | Distance table | Distance × the model's probability | Amount forecast, night before | Amount forecast, own weather (a bound) | Model's rank under the night-before amount | True class |
|---|---|---|---|---|---|---|---|
| 1 | 39 | +0.117 | +0.0058 (−0.0000 to +0.0126), 29 | +0.0110 (+0.0031 to +0.0287), 30 | +0.0255, 31 | +0.0138 (+0.0019 to +0.0319), 31 | +0.0799, 37 |
| 2 | 38 | +0.135 | +0.0038 (−0.0048 to +0.0115), 25 | +0.0126 (−0.0008 to +0.0399), 28 | +0.0271, 32 | +0.0156 (+0.0033 to +0.0440), 29 | +0.0832, 35 |
| 3 | 37 | +0.131 | +0.0018 (−0.0077 to +0.0119), 20 | +0.0130 (+0.0008 to +0.0410), 29 | +0.0212, 30 | +0.0150 (+0.0042 to +0.0399), 31 | +0.0890, 35 |

Fire by fire the amount forecast is above the model's table on 26 of
39, 24 of 38 and 24 of 37, by a median +0.006, +0.012, +0.013.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails: the model is ahead by more than 0.005 on at least two pack fires, Buck among them | half: it fails, on three fires (Bear, Ferguson, Pier). **Buck is not one**: the amount forecast is ahead there at every lead |
| 2 | With the window's own weather the amount forecast is within 0.005 of the model or above it on at least three of five pack fires | held: three (Brattain, Buck, Ferguson); Pier is short by 0.006 |
| 3 | On the unseen FEDS fires the night-before amount forecast's median gain is above the model's at every lead, and it is ahead of the distance table on at least 60 % | held: 77, 74 and 78 % |
| 4 | The model's rank under the amount forecast is not above the amount forecast alone by more than +0.003 at the median | held: +0.0026, +0.0020, +0.0006 on the pack; +0.0009, +0.0015, +0.0021 on the unseen fires |

**Reading the pack row by row.**

- *Buck and Brattain*, the two fires that stop and start: a forecast
  of the amount from the last three days and yesterday's weather
  beats the model's map, at one ahead on Buck by 0.10. These are the
  fires on which the default filter over-burnt most (Buck) or the
  amount weights over-burn (Brattain, E94). Days of no growth are
  what a class forecast with a "no growth" class is good at.
- *Bear, Ferguson, Pier*, the fires that run: the model is ahead, and
  it is ahead of the "true class" column too (Bear +0.033 against
  +0.009; Ferguson +0.004 against −0.001). Being told which of four
  classes the advance fell in, with tables shaped by FEDS fires,
  helps little on these. What the model has there is finer than a
  class: how deep today's fire goes on this fire. E96 counts that
  under how much; this experiment shows a four-class table cannot
  carry it.
- *The fit travels.* It was made on growth read from FEDS perimeters
  and read here on the pack's masks at 120 m with the same fire's
  gridMET file. It is positive on three fires of five at one ahead.
  On Bear it is wrong enough to lose 0.05 at three ahead.

**Questions this raises, and what would answer them.**

1. *What does the model read on the running fires that the class
   forecast cannot say?* A table with a finer or continuous amount (a
   depth scale per forecast, as E94's scaling, fitted not taken from
   the truth) is the no-model form. The model's expected count as a
   predictor in the class fit is the mixed form, and would say
   whether the two amounts are the same information.
2. *Is the combined forecaster the one to carry forward on unseen
   fires?* Rank under amount gains +0.014 to +0.016 on three fires in
   four and has no rival that can be issued. It needs the model run
   only for the rank. With the half-days (E99) in the class fit it
   should gain a little more; the two have not been put together.
3. *The weather forecast* (E98, E99): on these forecasts the bound is
   +0.021 to +0.027 against +0.011 to +0.013 issuable. Unchanged:
   operator's decision.

**What this means.**

- On fires it has not been fitted to day by day against good masks,
  the spread model's map is worth less than a seven-number history
  and yesterday's weather put through a hedged class forecast.
- On the pack the model is still the better amount forecaster on the
  fires that run, and the worse one on the fires that stall.
- Place and amount add. The model's ranks are worth the same +0.002
  under a good amount forecast as under none.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The comparison
made here, a spread model against a fitted forecast on the same
forecasts with the same reference, has a published relative in the
Next Day Wildfire Spread paper, where a random forest and a logistic
regression on the day's features are set beside the network (PR-AUC
22.5 and 19.8 against 28.4, persistence 11.5), all given the day's
weather as analysed. We hold no published case of a physical or
cellular spread model scored against a fitted amount forecast. Ours
on unseen fires at three days, over a table at +0.131: the spread
model's map +0.002; the fitted amount forecast +0.013; both, +0.015.

**Disclosures.** Seen before the plan: the pipeline five-fold inside
the 47 training fires (the model −0.003 to +0.002, the amount
forecast +0.005 to +0.009, the bound +0.014 to +0.018, the rank arm
+0.007, the true class +0.064 to +0.078). The class fit here has no
half-days (daily masks), so it is E98's arm, not E99's promoted one.
The forecast set is smaller than E92's and E95's (from the fourth
observation, weather on file), so the model's gains here differ from
those experiments' (+0.006 at one day against E92's +0.007; +0.033
on the pack at three against E95's +0.024 with 47-fire tables). Bear
has 9 to 11 forecasts. The "true class" column uses tables counted
on FEDS fires and is a ceiling only for a forecast of that form. The
unseen-fires result for the amount forecast is a registered arm and
prediction, not this experiment's gate.

**Provenance.** Scored at `a45a141`; 45 seconds. Reports from
binaries recorded in E92's confirmation and E95 (`c392d87`).
