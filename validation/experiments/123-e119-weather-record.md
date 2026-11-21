# E119 — the weather's worth on the same fires and nights in both records · MIXED (all five predictions held; the registered reading is "the record" on the test pairs and "the sample" in the scan, and both samples show a third thing the plan did not name) — what decides whether weather helps is the record the fit *learned from*, not the record it is scored on. A fit taught by FEDS finds the same worth in both truths (+0.002 to +0.005 on flown perimeters, +0.002 to +0.004 on FEDS, the same fires and nights); a fit taught by the filed perimeters finds none in either. FEDS's weather signal is not an artefact of what the satellite can see

_Round 9 (2026-11-20) · no model run · 1031 pairs on 38 fires of 2017–2019 (filed perimeters beside FEDS) and 1271 on 34 fires of 2020–2021 (infrared flights beside FEDS); a pair is the second record's regular forecast (E114's runs) and the standing FEDS forecast of the same fire, issue night and window · six configurations of truth and fit · second sample: five-fold by fire inside the fires of 2017–2019 · runner `exp_r9_e119.py` · results `exp119_weather_record.json`, `exp119_weather_record_scan.json` · plan TEST_PLAN v3.59 · ticket DS-062_

**In short.** E115 left an uncomfortable possibility: weather
helped our forecasts on the satellite record and not on perimeters
flown by aircraft, so perhaps weather was predicting what the
satellite could see and not what the fire did. This experiment
lines the two records up, fire for fire and night for night, and
swaps which record teaches the forecaster and which one marks it.
The uncomfortable possibility is out: a forecaster taught on the
satellite record gets the same benefit from weather whichever
record marks it. What fails is the perimeters filed by fire teams
*as a teacher*: a forecaster taught on them learns nothing about
weather, even marked on the satellite record. That is also why
E115's control found nothing.

**Question.** Is the weather's worth on FEDS the record, the size
of the training sample, or the nights scored?

**Result.** The weather's worth: the no-model mean with the
window's own weather minus the same with the night before's, both
fits logistic. Median over fires, fires above zero; \* clears the
bar (+0.003 on 60 % of fires).

The fires of 2020–2021 (the second record is flights):

| Scored on | Fit taught by | 1 day (24 fires) | 2 days (22) | 3 days (21) | Leads clearing |
|---|---|---|---|---|---|
| FEDS | FEDS, 47 fires, all forecasts | +0.0016, 17 | +0.0038, 14 \* | +0.0042, 15 \* | 2 |
| FEDS | FEDS, the training pairs | +0.0045, 17 \* | +0.0045, 17 \* | +0.0055, 17 \* | 3 |
| FEDS | second record, the training pairs | +0.0006, 14 | +0.0019, 19 | +0.0023, 14 | 0 |
| second record | second record, the training pairs | +0.0005, 13 | +0.0003, 12 | −0.0005, 8 | 0 |
| second record | FEDS, 47 fires, all forecasts | +0.0024, 16 | +0.0035, 13 | +0.0048, 12 | 0 |
| second record | FEDS, the training pairs | +0.0025, 14 | +0.0006, 13 | +0.0031, 17 \* | 1 |

The fires of 2017–2019, five-fold by fire (the second record is
filed perimeters):

| Scored on | Fit taught by | 1 day (26 fires) | 2 days (21) | 3 days (18) | Leads clearing |
|---|---|---|---|---|---|
| FEDS | FEDS, 47 fires | +0.0041, 21 \* | +0.0052, 16 \* | +0.0067, 14 \* | 3 |
| FEDS | FEDS, the training pairs | +0.0021, 19 | +0.0043, 15 \* | +0.0074, 14 \* | 2 |
| FEDS | second record | −0.0015, 9 | +0.0027, 12 | +0.0003, 9 | 0 |
| second record | second record | +0.0007, 16 | +0.0011, 12 | −0.0009, 8 | 0 |
| second record | FEDS, 47 fires | +0.0037, 16 \* | +0.0047, 15 \* | +0.0045, 13 \* | 3 |
| second record | FEDS, the training pairs | +0.0029, 16 | +0.0019, 12 | +0.0055, 12 \* | 1 |

The same fit on the two truths, fire by fire (FEDS-taught on 47
fires; its worth scored on FEDS minus scored on the second
record): −0.0002, +0.0009, +0.0013 on the test pairs (FEDS above
on 12 of 24, 12 of 22, 11 of 21) and +0.0006, +0.0004, +0.0002 in
the scan (14 of 26, 11 of 21, 10 of 18). Across fires the two
worths correlate at +0.73 and +0.89 at two and three days on the
test pairs.

**The registered readings.** Fixed before the scan: "the nights"
if the 47-fire FEDS fit clears the bar on FEDS at no more than one
lead; else "the sample" if it clears on the second record at two
or more; else "the record" if both FEDS-taught fits clear on the
second record at no more than one.

- Test pairs: clears on FEDS at two leads; on the second record at
  none (the pair-taught fit at one). **"The record."**
- Scan: clears on FEDS at three; on the second record at three.
  **"The sample."**

The two samples give two different readings by the rule, and the
tables show why the rule was the wrong shape. On the test pairs the
FEDS-taught fit misses the bar on the second record by one of its
two conditions at every lead (medians +0.0024, +0.0035, +0.0048;
above on 67 %, 59 %, 57 % of fires), with a worth equal to its
worth on FEDS. What both samples agree on is the row label "fit
taught by": every FEDS-taught row has a positive median at every
lead in both samples, and no second-record-taught row clears the
bar anywhere.

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The 47-fire FEDS fit clears the bar on FEDS at two leads or more on the paired nights | held: two (two and three days) |
| 2 | The pair-taught FEDS fit's worth is above the second record's own at every lead, and fire by fire on more than half at two days | held: +0.0045, +0.0045, +0.0055 against +0.0005, +0.0003, −0.0005; 18 of 22 |
| 3 | The 47-fire FEDS fit clears the bar on the second record at no lead; the reading is the record | held by the rule on the test pairs, and not what the scan or the medians say (above) |
| 4 | The second-record-taught fit scored on FEDS is below the pair-taught FEDS fit at every lead | held: +0.0006, +0.0019, +0.0023 against +0.0045, +0.0045, +0.0055 |
| 5 | In the scan the pair-taught FEDS fit's worth is above the second record's own at two leads or more | held: all three |

**Why.**

- *Not the nights.* On exactly the nights the second record has,
  weather is worth +0.002 to +0.007 on FEDS.
- *Not the size of the sample.* The FEDS side of the same training
  pairs (about 340 forecasts a lead) teaches a fit that clears the
  bar on FEDS at three leads and two; the second record's side of
  the same pairs teaches one that clears nowhere.
- *Not the satellite's view.* If weather forecast when FEDS
  *records* growth and not when fires grow, a FEDS-taught fit would
  lose its worth when marked on flights. It keeps it, fire by fire.
- *The teacher.* The fits here are taught the class of a window's
  growth. In the pairs of 2017–2019 the two records disagree on
  whether a window grows at all in 24 %, 15 %, 10 % of windows (the
  check, before the plan). A filed perimeter is dated by its filing,
  and growth lands in the window when it was mapped. Weather can be
  matched to growth only as well as growth is dated; a fit shown
  misdated growth has little to learn about weather. This is a
  candidate, not tested here.
- *Why E115's control found nothing.* It used the second record's
  own fit, as E114's pipeline does.

**What the carried fit costs.** A FEDS-taught fit is not the better
forecaster of the second record. Over the distance table, median,
test pairs: the second record's own fit with night-before weather
+0.024, +0.029, +0.023; the 47-fire FEDS fit with the window's own
weather +0.014, +0.022, +0.020 (fire by fire −0.007, −0.003, −0.007
against the own fit; above on 10 of 24, 10 of 22, 7 of 21). What the
own fit has learned about its record's history is worth more there
than weather. The fit that has both does not exist yet.

**Questions this raises, and what would answer them.**

1. *Can the second record's own fit be given FEDS's weather
   lesson?* One term: the FEDS-taught fit's weather part as a single
   index (its log-odds shift from night-before to window weather),
   added to the second record's own fit with one coefficient to
   learn in place of fourteen. If the mean then gains on the second
   record over its own night-before fit, weather is worth having on
   flown perimeters in practice. No model run. Proposed as E120.
2. *Is it the dating?* For the fires of 2017–2019, re-date each
   filed perimeter by the FEDS step it matches best in area, and
   teach the fit on the re-dated growth. If it then learns weather,
   the filed record's dates were the fault. E109 looked at filing
   time for the overlap of the two records, not for growth.
3. *Flights as teacher.* The flown fires are all in the test years.
   A five-fold inside 2020–2021 with flights teaching would say
   whether flights teach weather where filed perimeters do not. It
   reads test fires, so it would be a one-off, declared as such.

**What this means.**

- E115's "weather is worth nothing on the second record" is
  withdrawn in that form. Correct form: a fit taught by filed
  perimeters learns no weather; a fit taught by FEDS finds weather
  worth as much on flown and filed truth as on FEDS (+0.002 to
  +0.005); the best forecaster of the second record is still its
  own fit without weather.
- The detection worry about FEDS (weather predicting visibility) is
  not supported: the worth survives a change of judge.
- The trichotomy registered here (nights, sample, record) left out
  the possibility found. All five predictions held and the reading
  still came out mixed: the predictions were about rows, the
  finding is about a column.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
learned models we hold are each taught and marked on one record:
Next Day Wildfire Spread and WildfireSpreadTS on satellite active
fire (network PR-AUC 28.4 against persistence 11.5; best average
precision 0.372), the pack's two models on the pack's interpolated
masks (PyTorchFire Jaccard 0.408 to 0.525; the neural automaton of
Zhenirovskyy and co-authors 2026 a 20-day mean IoU of 0.52 to
0.74). None is marked on a second record of the same fires, and
none reports which record its weather sensitivity was learned from.
Ours: the same weather-reading fit, taught on FEDS, is worth
+0.0024, +0.0035, +0.0048 marked on flights and +0.0016, +0.0038,
+0.0042 marked on FEDS, on the same 21 to 24 fires and nights.

**Disclosures.** Seen before the plan: the pairs, the two records'
agreement on growth, and the second record's own configuration
(E115's control, which the scorer reproduces to the last digit).
The scan was read before the test pairs, as registered. The
fire-by-fire comparisons of one fit on two truths, the correlation
across fires and "what the carried fit costs" were computed after
scoring and are not registered; each is shown on both samples
except the correlation (scan: +0.46, +0.35 at two and three days).
The training side of the second record is filed perimeters only
and the test side flights only, so "teacher" means filed
perimeters. A fit carried across records brings its class edges;
the tables are the scored record's. 18 to 26 fires a cell. The GFS
anomaly form is in the logs: same pattern, noisier (FEDS-taught on
the second record: +0.0024, +0.0028, +0.0048 on the test pairs).

**Provenance.** No model run. Check 1 min, scan 56 s, scoring 53 s.
Pre-registration `ce12ed5`.
