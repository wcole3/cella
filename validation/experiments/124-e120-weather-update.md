# E120 — FEDS's weather lesson applied to the second record's own fit · NEGATIVE (gate fails on both arms; all four predictions held) — multiply the second record's own class forecast by the FEDS-taught fits' update for the window's weather and it gains +0.0001, +0.0012, +0.0007 on 21 to 24 flown fires (above on half of them); with the GFS forecast +0.0003, +0.0007, +0.0022. The weather a FEDS-taught fit knows (E119) adds nothing measurable to the forecaster that already reads the flown record's own history

_Round 9 (2026-11-20) · no model run · E119's pairs, the second record's side: tables and own fit from 38 fires of 2017–2019 (filed perimeters), scored on 34 fires of 2020–2021 (flights; 21 to 24 with a score); the update's fits from the 47 FEDS training fires · second sample: five-fold by fire inside the fires of 2017–2019 · runner `exp_r9_e120.py` · results `exp120_weather_update.json`, `exp120_weather_update_scan.json` · plan TEST_PLAN v3.60 · ticket DS-062_

**In short.** E119 found two forecasters for the perimeters flown
by aircraft: one taught on those perimeters, which knows their
habits and nothing about weather, and one taught on the satellite
record, which knows weather and reads the flown record's habits
badly. The first was the better. Here we give the first one the
second one's weather knowledge, as a correction to its odds. It
does not get better.

**Question.** Can the second record's own forecaster be given the
weather?

**Result.** Class probabilities: the second record's own fit times
the FEDS-taught ratio (window weather over night-before weather),
nothing fitted or tuned on the second record's weather. Gain of the
mean with yesterday's share over the own mean with night-before
weather: median (quartiles), fires above zero.

| Sample | Arm | 1 day | 2 days | 3 days | Leads clearing the bar |
|---|---|---|---|---|---|
| Fires of 2020–2021 (flights) | own weather (a bound) | +0.0001 (−0.0033 to +0.0039), 12 of 24 | +0.0012 (−0.0011 to +0.0070), 13 of 22 | +0.0007 (−0.0014 to +0.0108), 12 of 21 | 0 |
| | GFS forecast | +0.0003 (−0.0026 to +0.0036), 14 of 24 | +0.0007 (−0.0023 to +0.0060), 12 of 22 | +0.0022 (−0.0011 to +0.0097), 12 of 21 | 0 |
| Fires of 2017–2019 (filed), five-fold | own weather | +0.0013 (−0.0024 to +0.0041), 16 of 26 | +0.0037 (−0.0002 to +0.0059), 14 of 21 \* | +0.0028 (−0.0001 to +0.0069), 13 of 18 | 1 |
| | GFS forecast | +0.0022 (−0.0014 to +0.0039), 15 of 26 | +0.0012 (−0.0007 to +0.0028), 12 of 21 | +0.0022 (+0.0007 to +0.0043), 15 of 18 | 0 |

The reference (the own mean with night-before weather) over the
distance table: +0.024, +0.029, +0.023 on the flown fires; +0.014,
+0.017, +0.018 in the scan.

**The gate** (an arm clears +0.003 on 60 % of fires at two leads or
more, the flown fires): no lead, either arm. **Fails.**

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The own-weather update's median gain is above zero at every lead in both samples | held: +0.0001 to +0.0037 |
| 2 | Its gate fails, clearing at no more than one lead | held: none (it misses on the median as well as on the share of fires) |
| 3 | The GFS update is within 0.002 of the own-weather update at every lead on the test fires | held: 0.0002, 0.0005, 0.0015 apart |
| 4 | The own-weather update gains less than the same FEDS fits' worth on FEDS (+0.0016, +0.0038, +0.0042) at two leads or more | held: all three |

**Why.**

- *The worth E119 found lives inside the carried fit.* A
  FEDS-taught fit reads the flown record's history with FEDS's
  weights and is 0.003 to 0.007 behind the own fit; inside that
  handicapped fit weather buys back +0.002 to +0.005. The own fit
  starts +0.010 higher over the distance table, and from there the
  same weather buys +0.001.
- *What the own fit may already hold.* Candidates, none tested: the
  flown record's history terms (the last three windows' growth)
  carry the spell of weather, because flights are ordered when a
  fire is running; or the ratio's assumption fails (weather acting
  on the class odds the same way whatever the history says).
- *Filed against flown.* The scan is a little better (+0.001 to
  +0.004, one lead clearing) than the flown fires (+0.000 to
  +0.001). Same direction as E119's scan against its test pairs.
  The fires differ in years as well as in record.

**Questions this raises, and what would answer them.**

1. *Does the flown record's history hold the weather?* Regress the
   window's own weather on the history terms the fit reads, in each
   record, for the paired nights: if history explains more of the
   weather in the second record than in FEDS, that is the reason.
   Stored inputs; minutes.
2. *Where weather does pay on FEDS, is it the nights no aircraft
   flew?* E119 said no for the worth inside a FEDS fit (the paired
   nights carry it). Still open for the best forecaster of each
   record: FEDS's own best on the paired nights against all nights.
3. *A direct teacher.* Flights teaching a fit (five-fold inside
   2020–2021, declared as reading the test years) remains the only
   way to give the flown record its own weather lesson.

**Update, question 1 (the same day; `diag_r9_e120_history.py`, not
registered, both samples).** No. Out of fold by fire, the seven
history terms add nothing to what the night-before weather already
says about the window's weather beyond the night before's, in either
record: R² for humidity at two days 0.41 without history, 0.42 with
the second record's, 0.42 with FEDS's on the flown fires (0.24,
0.24, 0.25 on the filed ones); the same within 0.03 for vapour
pressure deficit, wind and temperature at one and two days, and
lower with history at three days on the filed fires. The flown
record's history does not hold the weather. That candidate is out;
the ratio's assumption and the fires that get flown remain.

**What this means.**

- For perimeters flown by aircraft, the three experiments end
  here: the best no-model forecaster we have does not improve with
  the window's own weather or with a GFS forecast (≤ +0.002 at the
  median, half the fires above). E115's control was right about
  the forecaster and wrong about the reason; E119 gave the reason.
- For the satellite record the result of E115 stands: a GFS
  forecast is worth +0.004 to +0.008 over night-before weather with
  the fitting method equal.
- What a spread model has to beat on the flown record is therefore
  a forecaster with no weather in it: yesterday's share and the
  record's own history (+0.023 to +0.029 over a distance table).
  The model's table there is +0.014 to +0.018 (E114).

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Published
learned models are taught and marked on one record and report
weather as a help on it: Next Day Wildfire Spread (network PR-AUC
28.4, persistence 11.5, satellite active fire), WildfireSpreadTS
(best average precision 0.372; adding all weather features to
vegetation alone lowers it to 0.321). None is marked on perimeters
made another way. Ours: weather is worth +0.008 to +0.013 (perfect)
and +0.004 to +0.008 (GFS) on the satellite record, and +0.000 to
+0.002 for the best forecaster of flown perimeters on 21 to 24
fires.

**Disclosures.** Seen before the plan: all of E119, and the size of
the update (in the plan). The scan was read before the test fires,
as registered. One form of combination, fixed in advance, no
tuning; a weight on the ratio was not tried. The update's fits see
FEDS's history in training and the second record's at the forecast.
18 to 26 fires a cell.

**Provenance.** No model run; seconds. Pre-registration `3f61f62`.
