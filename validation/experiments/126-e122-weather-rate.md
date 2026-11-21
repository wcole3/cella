# E122 — a spread rate that follows the weather, inside the model · POSITIVE (gate passes at three leads of three; two predictions of six failed, one of them that the gate would fail) — with the window's own weather multiplying each member's spread probability, a table reading the model's map gains +0.006, +0.008, +0.005 over the same table on the standing runs on 37–39 unseen FEDS fires (above on 27–29), and the model's addition over the distance table goes from +0.006, +0.004, +0.002 to +0.012 at every lead. A speculative change to the library; a bound, since the weather is the window's own

_Round 9 (2026-11-20/21) · 470 scan runs (47 training fires × two arms × five seeds), 220 on the fires of 2020–2021, 25 on the pack at 120 m · library change `cella_lib/src/wildfire/driver.rs` (commits `ee17ed2`, `cc5ee2f`; reverted after the runs) · runner `exp_r9_e122.py` · results `exp122_weather_rate*_scores.json` · plan TEST_PLAN v3.62 · ticket DS-063_

**In short.** Until now nothing in the fire-spread model's rate of
spread followed the weather: each simulated fire had a fixed rate
that only faded slowly, and the weather it was given was wind
direction and speed. We added one multiplier: on a hot, dry, windy
day every simulated fire spreads faster, on a cool wet day slower,
by an amount fitted beforehand on other fires. On fires the fit had
never seen, forecasts built on the model's map improved at one, two
and three days ahead, on about three fires in four. The model's map
is now as good an input as our best forecaster that uses no model
and no weather; it is still short of that forecaster given the same
weather. This run used the weather that actually happened, so it is
an upper bound; E125 repeats it with a real forecast.

**Question.** Does the model forecast better when its spread rate
follows the weather?

**The change.** `WildfireDriver::apply` reads a forcing key
`rate_index` (z) and a gene `rate_gain` (g) and multiplies the
member's spread probability by exp(g z). With no index the factor
is exactly 1: the changed binary reproduces three standing reports
to the last digit. z per window: a ridge regression of log(advance
+ 0.5 cells) on the day's gridMET VPD, wind speed, minimum
humidity, maximum temperature and log rain, each from its fire's
mean, on the 47 training fires (out of fold for those fires).
Coefficients per standard deviation: +0.19, +0.13, −0.00, +0.16,
−0.05. z has standard deviation 0.36.

**Result.** The model table (distance from the moving edge × the
model's probability, E105's pipeline, tables from the arm's own
training runs): arm minus standing runs, fire by fire. Median
(quartiles), fires above; \* clears the bar (+0.003 on 60 %).

| Sample | Arm | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| Scan, 47 training fires | g = 1 | +0.0028, 31 of 45 | +0.0027, 29 of 42 | +0.0030, 28 of 40 \* |
| Scan | g a gene on [0, 3] | +0.0038, 32 of 45 \* | +0.0051, 29 of 42 \* | +0.0059, 29 of 40 \* |
| **Fires of 2020–2021** | g a gene (promoted) | **+0.0061** (+0.0002 to +0.0144), 29 of 39 \* | **+0.0075** (+0.0013 to +0.0227), 29 of 38 \* | **+0.0051** (−0.0008 to +0.0274), 27 of 37 \* |
| Pack, 120 m (not a gate) | g a gene | +0.0086, 3 of 5 | +0.0091, 3 of 5 | +0.0076, 4 of 5 |

**The gate** (the promoted arm clears the bar at two leads or more
on the fires of 2020–2021): three of three. **Passes.**

Levels on the fires of 2020–2021, median gain over the distance
table:

| Forecast | 1 day | 2 days | 3 days |
|---|---|---|---|
| Model table, standing runs | +0.0058 | +0.0038 | +0.0018 |
| Model table, weather rate | +0.0119 | +0.0117 | +0.0117 |
| No-model mean (no weather) | +0.0114 | +0.0133 | +0.0175 |
| No-model mean, window's own weather (E106) | +0.0229 | +0.0289 | +0.0315 |
| Rank of the model under the no-model mean, standing | +0.0118 | +0.0139 | +0.0179 |
| The same, weather rate | +0.0119 | +0.0147 | +0.0179 |

The mechanism measure (E101's): rank correlation, within a fire, of
the model's expected count with the true gain. Standing +0.65,
+0.64, +0.62; with the weather rate +0.68, +0.68, +0.67 (scan:
+0.61, +0.59, +0.51 to +0.67, +0.70, +0.62).

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The expected count's rank correlation with the true gain rises at two leads or more in the scan, both arms | held: all three, both |
| 2 | The promoted arm's median change in the model table is above zero at every lead in the scan | held |
| 3 | The scan promotes the gene arm | held: +0.0049 against +0.0028 |
| 4 | The change is larger at three days than at one, in the scan and on the test fires | **failed** on the test fires: +0.0051 against +0.0061 (scan: +0.0059 against +0.0038) |
| 5 | The gate fails: the bar is cleared at no more than one lead | **failed**: cleared at all three |
| 6 | On the test fires the model table with the index stays below the no-model mean with the window's own weather | held: +0.012 against +0.023 to +0.032 |

**Why.**

- *Why it works.* The filter learns a rate from what the fire did;
  it could not know tomorrow is hotter. The index tells it. The
  expected count orders a fire's days better (+0.03 to +0.05 in
  rank correlation), and the table reads that as probability in
  the right rows.
- *Why I predicted failure.* I took the filter to be following the
  amount a day ahead already (E94) and the model's map to be held
  down by FEDS's truth (E118). The first is true of level and not
  of change: weather's worth is in the change from the day before
  (E80).
- *Why the gene beats g = 1, and what it is not.* Not learning: at
  a fire's end the members' gains have standard deviation 0.81
  against the prior's 0.87 (the fire means run 0.6 to 2.3). An
  ensemble whose members respond differently to the weather is
  wider on the days the weather changes. That is a candidate; g
  fixed at 1.5 would separate strength from spread.
- *Why the rank does not move.* The rank is where within a row the
  model puts fire; the weather rate changes how far, not where.

**The pack.** Not a gate (five fires, and E118: its truth is its
own). The model table gains on Brattain, Buck and Pier (+0.009 to
+0.012; Buck +0.05 to +0.08), is level on Ferguson and loses on
Bear (−0.004 to −0.014). The map as issued loses on four of five
(median −0.02 to −0.04). The index was fitted on FEDS fires' growth.

**The map as issued (not registered).** Skill of the model's own
probabilities against "no growth", arm minus standing, fire by
fire: +0.027, +0.050, +0.041 on the fires of 2020–2021 (above on
29–30 of 44); +0.010, +0.011, +0.022 in the scan (28–30 of 47).
Both samples; the level stays negative (−0.17, −0.21, −0.17).

**Questions this raises, and what would answer them.**

1. *What does a real forecast keep?* The same switch fed E115's
   anomaly form of the archived GFS run, and the night-before
   weather as the no-forecast control. Registered as E125.
2. *Strength or spread?* g fixed at 1.5 beside the gene.
3. *Why not Bear?* Its scored days are days of little growth
   (E111); a rate that rises with the weather forecasts growth that
   containment stopped. A containment term that the weather cannot
   override is the candidate.
4. *Can the no-model mean and the weather-rate model be joined?*
   The model table with weather (+0.012) and the no-model mean
   without (+0.011 to +0.018) are level and are different
   forecasts; their mean, and the mean with own weather beside
   them, is one table more.

**What this means for the library.** This is the first change to
the model itself in the campaign that passes a gate on unseen
fires. Proposed to the operator: a rate-index forcing key and gain
gene in the wildfire driver, off unless the caller supplies an
index (see the proposal in the morning report). The index itself
(which weather terms, what coefficients) stays outside the library.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Published
simulators take weather into the rate through fuel moisture and
wind in Rothermel's equations: ELMFIRE and Cell2Fire report
perimeter overlaps on single fires and no probability score; the
pack's PyTorchFire, a cellular automaton with learned wind and
slope response and no moisture term, reports Jaccard 0.408 to
0.525, and the neural automaton of Zhenirovskyy and co-authors
2026 a 20-day mean IoU of 0.52 to 0.74 on the pack's masks.
Learned next-day models take weather as input channels (Next Day
Wildfire Spread: PR-AUC 28.4 against persistence 11.5;
WildfireSpreadTS: best average precision 0.372). Ours: Brier skill
of a table reading the model's map, +0.012 over a distance table at
one to three days on 37–39 unseen fires with the weather rate,
+0.002 to +0.006 without.

**Disclosures.** A bound: the index is the window's own gridMET
day at every lead. The index's form was changed once before any
model run (a Poisson regression whose coefficients changed sign
between folds was dropped on the mechanism check). The scan read
tables five-fold by fire; the index for a training fire left its
fold out. The scan ran on binary `cc5ee2f`, the test fires and pack
on `d9cda7d`, which adds two more switches that were off (it
reproduces the standing reports). Pack fires: five, medians of
three to five values. The map-as-issued numbers and the gain's
spread were read after scoring. The library change is reverted on
the branch after the night's runs; the commits are kept in history.

**Provenance.** Scan 470 runs in 43 min, test fires 220 in 24 min,
pack 25 in 91 s, two workers. Pre-registration `c9d4237`.
