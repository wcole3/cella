# E98 — a forecast of the amount, mixed into the table · NEGATIVE for what can be issued (nothing promoted), positive for the upper bound — inside the training fires no forecaster of tomorrow's amount built from the fire's history and the night before's weather lifts the table by +0.01 (best: +0.009 at one day, +0.004 at three). Given the window's own weather the same forecasters gain +0.015 to +0.02 at every lead on three fires in four: the first addition to clear the bar, and not one that can be issued without a weather forecast

_Round 9 (2026-11-20) · no model run: 56 FEDS training fires of 2016–2019, 5,595 forecasts (every night pass from a fire's fourth day with gridMET weather on file; one to three days ahead), five-fold by fire · the 44 test fires were not scored (promotion rule) · runner `exp_r9_e98.py --scan` · results `exp98_scan.json`, `exp98_scan.log` · pre-registered TEST_PLAN v3.37 · ticket DS-050 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E97 put a number on the amount: a distance table told
the true class of a fire's advance gains +0.08. This tries to
forecast that class. A forecaster gives each of five classes (no
growth, then four of advance) a probability, and a cell's probability
is the mixture of the five true-class tables. Scanned out of fold
inside the training fires, by a rule fixed beforehand: nothing that
could be issued the night before reaches +0.01 at three days or at
one, so nothing went to the test fires. The best issuable arm
(boosted trees on history and the night before's weather, averaged
half and half with plain class frequencies) gains +0.009 at one day
on 34 of 48 fires and +0.002 at three. Fed the weather of the window
itself (gridMET, an analysis: a perfect forecast), the same fits gain
+0.015 to +0.021 at every lead on 36 to 39 of 48 fires. Weather's
worth to this table is real and is in the day itself, not the day
before.

**Question.** Can the class of tomorrow's advance be forecast well
enough to pay?

**Result.** Median gain in Brier skill over the grew-or-not table
(quartiles; fires ahead of 48), five-fold by fire inside the training
fires.

| Class forecast | One day | Two days | Three days |
|---|---|---|---|
| E97's table on yesterday's class | +0.0021 (32) | +0.0029 (31) | +0.0032 (30) |
| Class frequencies by grew or not | +0.0054 (29) | +0.0038 (30) | +0.0033 (32) |
| Trees: history | −0.0142 (17) | −0.0138 (14) | −0.0185 (15) |
| Trees: history + the night before's weather | −0.0034 (18) | −0.0133 (18) | −0.0201 (12) |
| Trees, half: history | +0.0056 (30) | +0.0033 (26) | +0.0023 (27) |
| Trees, half: history + the night before's weather | +0.0087 (34) | +0.0057 (31) | +0.0023 (25) |
| Logistic: history | +0.0012 (27) | +0.0007 (26) | +0.0010 (25) |
| Logistic: history + the night before's weather | +0.0051 (28) | +0.0014 (25) | +0.0037 (28) |
| *Not issuable:* trees: history + the window's own weather | +0.0034 (27) | −0.0021 (23) | +0.0063 (29) |
| *Not issuable:* trees, half: + the window's own weather | **+0.0147 (37)** | **+0.0142 (38)** | **+0.0205 (39)** |
| *Not issuable:* logistic: + the window's own weather | **+0.0152 (36)** | **+0.0152 (37)** | **+0.0152 (36)** |
| The true class (a ceiling) | +0.0658 (47) | +0.0730 (47) | +0.0811 (47) |

Bold: at least +0.01 and ahead on at least 60 % of fires. (Full rows
with quartiles: `exp98_scan.log`.)

**The promotion rule.** The best issuable arm at three days is the
logistic fit with the night before's weather, +0.0037 on 28 of 48:
under the bar. At one day, the halved trees with the night before's
weather, +0.0087 on 34 of 48: ahead often enough, short by 0.0013 on
size. Nothing promoted; the test fires were not scored.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | No issuable arm meets the bar at three days | held |
| 2 | The logistic fit with the night before's weather gains between −0.005 and +0.008 at one day | held: +0.0051 |
| 3 | The logistic fit with the window's own weather is above the one with the night before's at every lead | held: +0.015 against +0.005, +0.001, +0.004 |
| 4 | The halved trees are within 0.006 of the frequencies by grew or not at every lead | held (largest difference 0.0033) |

**What the rows say.**

- *A confident amount forecast is punished.* The trees as fitted are
  worse than no forecast at all (−0.014 to −0.020), with the same
  predictors that gain when their probabilities are halved toward
  the base rates. The mixture rewards a hedged class forecast. This
  is E90's lesson about the model's map, on a different forecaster.
- *History alone adds nothing over grew-or-not* (+0.001 to +0.006):
  three days of growth, age and size say no more than whether the
  fire grew yesterday.
- *Yesterday's weather adds a little at one day and nothing after*
  (+0.003 over history at one day in the halved trees, zero at
  three).
- *The day's own weather is worth +0.015 to +0.02*, a fifth to a
  quarter of the ceiling, at every lead. That is the same shape as
  E80 on fire-days (the gain is in the day's fast weather and a
  day-old reading keeps none to half), now measured on the forecast
  we would issue.

**Questions this raises, and what would answer them.**

1. *Does the upper bound hold on the test fires?* The rule kept the
   test fires out of this scan. Whether +0.015 to +0.02 is there on
   the fires of 2020–2021 decides whether a real weather forecast is
   worth fetching. E99, registered next, scores only the
   window's-own-weather arms there.
2. *What does a real day-ahead forecast keep?* The archive route
   exists (`scripts/fetch_feds_fires_forecast.py`, GFS 0.25° from
   NCAR GDEX; three fires fetched in the pilot). The whole set is
   about 24,000 requests to a server that stopped answering three
   times during the pilot: more than a day at two connections. A
   cut-down fetch for the 44 test fires at the day-ahead lead only is
   about 4,000 requests. That is load on someone else's server and
   hours of wall time, so it is put to the operator, not started
   (DS-044; its close request should be declined if this goes ahead).
3. *Is there anything else known the night before?* The fire's own
   activity through the last day: FEDS records new fire pixels every
   twelve hours, so how much of yesterday's growth came overnight is
   on file and unused. E99 scans it inside the training fires under
   this experiment's rule.

**What this means.**

- For the first time on the hundred fires something clears +0.01,
  and it is weather, read as the amount and hedged. It needs
  tomorrow's weather.
- From what is on file the night before, the amount cannot be
  forecast beyond grew-or-not by more than +0.009 at one day.
- E80's question (what a real forecast keeps) is now worth its
  fetch: the stake is +0.015 to +0.02 against additions that have all
  been under +0.01.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
next-day models we hold that use weather are given the day's own
weather as analysed, as this upper bound is: the Next Day Wildfire
Spread network takes GRIDMET's daily weather (wind speed and
direction among it), and its paper reports that a network given only
the previous fire mask reaches a higher recall than the one given
every feature (PR-AUC 22.9 against 28.4). No published model we hold
reports the gain from weather separately for an analysis and for a
forecast. Ours:
+0.015 to +0.02 Brier skill with the analysis, inside the training
fires; the night before's weather, +0.003 at one day.

**Disclosures.** The first form of the runner (trees only) was run
out of fold on the training fires before the plan and its numbers
are in the plan; the logistic and halved arms were added after
seeing that the trees hurt. The halving weight (one half) and the
logistic's regularisation were fixed before the scan and not varied.
The upper-bound arms meeting the bar is a registered arm's result on
out-of-fold training fires, not a test-fire result. The forecast set
is smaller than E97's (from a fire's fourth day, weather on file:
48 fires scored), so its grew-or-not reference and E97's-table rows
differ from E97's.

**Provenance.** Scan at `a4bd208`; 77 seconds.
