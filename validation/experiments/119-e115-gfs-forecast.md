# E115 — the archived GFS forecast in place of the window's own weather · POSITIVE on FEDS (gate passes; four predictions of six failed) — a forecast issued with the operational GFS run that was on hand keeps about three quarters of what the window's own weather is worth at three days on 37 unseen FEDS fires (+0.0077 of +0.0094 over the no-weather forecast, above on 24 fires), and more than half at two days. A control added after scoring holds the fitting method equal: the weather's worth on FEDS holds or grows (own weather +0.008 to +0.013, GFS +0.004 to +0.008), and on the flown record it is zero, own weather and GFS alike

_Round 9 (2026-11-20) · no model run · weather: NCAR GDEX d084001 (GFS 0.25°), the 00 UTC run of the day of issue, box mean per fire, 106 fires (`fetch_feds_fires_forecast_subset.py`) · E106's pipeline, tables and fits from the 47 pre-fire FEDS fires of 2017–2019 (4895 forecasts), scored on the 44 FEDS fires of 2020–2021 (3969 forecasts; 37 to 39 fires with a score), the pack at 120 m, and the second record (E114's runs; 38 fires of 2017–2019, 34 of 2020–2021) · runner `exp_r9_e115.py`, control `diag_r9_e115_fitter.py` · results `exp115_gfs_scan.json`, `exp115_gfs.json`, `diag115_fitter.json` · plan TEST_PLAN v3.56 · ticket DS-044_

**In short.** Our best forecaster without a spread model reads the
weather of the night before. E106 showed that if it were handed the
weather of the days it is forecasting it would do better, but that is
weather nobody has in advance. Here it gets what a forecaster really
had: the national weather model's run from four hours before. On the
satellite record that forecast is worth most of what perfect weather
is worth at two and three days. Checking the result turned up a flaw
in how we had been measuring "what weather is worth" (two different
fitting methods on the two sides); with the flaw removed the answer
on the satellite record gets stronger, and on the perimeters drawn
from aircraft and by fire teams weather turns out to be worth
nothing at all.

**Question.** How much of the weather bound does a real forecast
keep?

**The inputs** (training fires, read before the plan). Correlation
of the window's mean with the window's own gridMET weather:

| Term | Night before (what the forecaster has now) | GFS, raw | GFS, anomaly |
|---|---|---|---|
| Vapour pressure deficit | 0.82 | 0.94 | 0.96 |
| Wind speed | 0.49 | 0.68 | 0.76 |
| Minimum humidity | 0.67 | 0.88 | 0.91 |
| Maximum temperature | 0.83 | 0.96 | 0.97 |
| Rain | 0.29 | 0.64 | 0.65 |

Three forms of a forecast-fed fit: **raw** (GFS values, fit trained
on them), **anomaly** (the night before's gridMET value plus GFS's
change, fit trained on that), **bound-fit** (the anomaly inputs
through the fit trained on the window's own weather).

**The scan** (five-fold by fire inside the 47 training fires; three
days; gain of each form's mean with yesterday's share over the mean
without weather):

| Form | Median gain | Fires above | Clears +0.003 on 60 % |
|---|---|---|---|
| raw | +0.0058 | 29 of 40 | yes |
| anomaly | +0.0043 | 31 of 40 | yes |
| bound-fit | **+0.0060** | 26 of 40 | yes |
| the window's own weather (bound) | +0.0070 | 29 of 40 | |

All three clear the bar. The rule takes the highest median:
bound-fit, by 0.0002.

**Result, the FEDS fires of 2020–2021.** Gain over the mean without
weather: median over fires, fires above zero.

| Days ahead | Fires | raw | anomaly | bound-fit (promoted) | own weather (bound) |
|---|---|---|---|---|---|
| 1 | 39 | +0.0042, 23 | +0.0037, 23 | −0.0023, 18 | +0.0060, 31 |
| 2 | 38 | +0.0062, 27 | +0.0055, 26 | +0.0061, 29 | +0.0090, 31 |
| 3 | 37 | +0.0072, 23 | +0.0072, 25 | **+0.0077, 24** | +0.0094, 26 |

Share of the bound's median gain kept (5th to 95th percentile over
resampled fires):

| Days ahead | raw | anomaly | bound-fit |
|---|---|---|---|
| 1 | 70 % (−29 to 90) | 61 % (−63 to 94) | −39 % (−163 to 32) |
| 2 | 70 % (24 to 107) | 62 % (40 to 101) | 68 % (45 to 97) |
| 3 | 77 % (−5 to 103) | 76 % (24 to 112) | 81 % (5 to 104) |

**The gate** (three days: the promoted form above the mean without
weather on 60 % of fires, median at least +0.003): 65 % of 37 fires,
median +0.0077. **Passes.**

Over the distance table at three days the mean goes from +0.017
without weather to +0.024 with the GFS forecast; the bound is
+0.031.

**The control (added after scoring; not registered).** While
checking this run against E106 we found that leaving ten of 4905
training forecasts out (days the archive lacks) moves the
no-weather amount forecast by a median 0.004 per test fire (its
mean with yesterday's share by 0.002), and the own-weather mean by
0.0002. The two are fitted differently, as
registered since E100: the no-weather fit is boosted trees averaged
with base rates, every weather fit is logistic. So "weather over no
weather" has compared two fitting methods as well as two sets of
inputs. The control puts the night before's weather through the same
logistic fit and measures every weather arm against that. Two
samples of each record.

Gain over the night-before logistic fit, median, fires above:

| Sample | Days | Fires | Trees over logistic, no weather | GFS raw | GFS anomaly | GFS bound-fit | Own weather |
|---|---|---|---|---|---|---|---|
| FEDS 2020–2021 | 1 | 39 | +0.0014, 21 | +0.0015, 26 | +0.0036, 27 | +0.0013, 22 | +0.0076, 31 |
| | 2 | 38 | +0.0003, 21 | +0.0060, 29 | +0.0073, 30 | +0.0058, 30 | +0.0133, 32 |
| | 3 | 37 | +0.0009, 21 | +0.0040, 27 | +0.0080, 29 | +0.0070, 28 | +0.0090, 30 |
| FEDS 2017–2019, five-fold | 1 | 45 | +0.0002, 23 | +0.0024, 29 | +0.0020, 29 | +0.0009, 27 | +0.0047, 33 |
| | 2 | 42 | +0.0021, 26 | +0.0048, 32 | +0.0045, 33 | +0.0047, 31 | +0.0076, 36 |
| | 3 | 40 | +0.0025, 23 | +0.0075, 31 | +0.0082, 33 | +0.0074, 32 | +0.0095, 34 |
| Second record 2020–2021 (flights) | 1 | 24 | −0.0016, 10 | −0.0005, 9 | +0.0002, 14 | −0.0005, 9 | +0.0005, 13 |
| | 2 | 22 | −0.0047, 5 | +0.0006, 13 | +0.0014, 13 | +0.0005, 12 | +0.0003, 12 |
| | 3 | 21 | −0.0059, 5 | +0.0017, 14 | +0.0014, 15 | −0.0005, 10 | −0.0005, 8 |
| Second record 2017–2019 (filed), five-fold | 1 | 26 | −0.0015, 10 | −0.0014, 7 | +0.0017, 15 | +0.0006, 15 | +0.0007, 16 |
| | 2 | 21 | −0.0010, 9 | −0.0017, 7 | −0.0002, 10 | +0.0010, 11 | +0.0011, 12 |
| | 3 | 18 | −0.0013, 7 | −0.0027, 5 | −0.0006, 8 | +0.0002, 9 | −0.0009, 8 |

(The trees column is the registered no-weather mean against the
logistic one; its count is fires where the trees are ahead.)

- *On FEDS the weather's worth is real, and at one and two days
  larger than E106 said.* With the fitting method equal, the window's own weather is worth
  +0.008, +0.013, +0.009 on unseen fires (30 to 32 fires of 37 to
  39) and the GFS anomaly form +0.004, +0.007, +0.008: about half
  the bound at one and two days and nine tenths at three, in both
  samples (training fires out of fold: 43 %, 59 %, 86 %).
- *On the second record weather is worth nothing.* Own weather
  +0.0005, +0.0003, −0.0005 on the flown fires and +0.0007, +0.0011,
  −0.0009 on the filed ones; no arm's median is +0.002 above its
  reference in either sample. What the registered table shows there
  (below) is the logistic fit beating the trees on a sample a fifth
  the size, not weather.

**The second record as registered** (gain over the mean without
weather; median, fires above):

| Days ahead | Fires | raw | anomaly | bound-fit | own weather |
|---|---|---|---|---|---|
| 1 | 24 | +0.0000, 12 | +0.0020, 15 | +0.0019, 16 | +0.0022, 14 |
| 2 | 22 | +0.0050, 16 | +0.0079, 18 | +0.0048, 15 | +0.0057, 19 |
| 3 | 21 | +0.0064, 15 | +0.0090, 14 | +0.0033, 15 | +0.0021, 13 |

The forecast forms are above "the bound" on 11 to 14 fires of 21 at
three days: it is not a bound here. The control explains the table:
the logistic fit with night-before weather alone is +0.0016,
+0.0047, +0.0059 over the trees on these fires.

**The pack at 120 m** (reported, not a gate: E118). Gain over the
distance table at three days; forecasts with a window longer than
three days (gaps between the pack's observations: 0, 6, 8, 0, 9 of
them) have no GFS values and are dropped from every column, so the
model's column is not E106's.

| Fire | The model's table | Mean, no weather | Mean, GFS (bound-fit) | Mean, own weather |
|---|---|---|---|---|
| Bear | +0.033 | +0.014 | +0.010 | +0.005 |
| Brattain | +0.016 | +0.019 | +0.028 | +0.028 |
| Buck | +0.075 | +0.100 | +0.058 | +0.072 |
| Ferguson\* | +0.004 | −0.001 | −0.003 | −0.000 |
| Pier\* | +0.033 | +0.026 | +0.036 | +0.031 |

Within 0.005 of the model's table or above it with the GFS forecast:
two fires (Brattain, Pier). With own weather on these forecasts:
four.

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The scan promotes the anomaly form at +0.003 to +0.005 | **failed**: the anomaly form is at +0.0043, and the rule promotes bound-fit (+0.0060) |
| 2 | The gate passes; the anomaly form keeps 50 % to 85 % of the bound at three days | held: passes; 76 % (the promoted form 81 %) |
| 3 | Anomaly at or above raw at every lead; bound-fit the lowest at three days | **failed**: fire by fire anomaly is above raw by +0.0005, +0.0002, +0.0001 (21, 20, 19 fires: level); bound-fit is the highest at three days |
| 4 | At one day the anomaly form is within 0.002 of the bound | **failed**: +0.0037 against +0.0060 |
| 5 | On the second record at three days the bound is above the mean on 60 % of fires and the anomaly form's median gain is positive | held as written (13 of 21; +0.0090), and for a reason the prediction did not have in mind: the fitting method, not the weather (the control) |
| 6 | On the pack the promoted form is within 0.005 of the model's table on three or four fires, Bear not among them | **failed**: two (Brattain, Pier) |

**Why.**

- *The forecast is good where the bound is made.* GFS holds the
  window's vapour pressure deficit, temperature and humidity at 0.9
  or better; the night before's values hold them at 0.7 to 0.8. Wind
  and rain it holds at 0.65 to 0.76 (night before: 0.3 to 0.5).
- *Why more is kept at three days than at one.* A three-day window
  mean is a statement about the spell of weather, which the model
  forecasts well; a one-day window turns on that day's wind and
  rain, which it forecasts least well and a box mean of a few 0.25°
  nodes smooths further. Not tested here.
- *Bound-fit at one day.* The fit trained on perfect weather trusts
  its inputs; at one day it is below the no-weather mean on the test
  fires (−0.0023, 18 of 39) and level with it inside the training
  fires (+0.0002). The scan promoted on three days only. A fit
  trained on forecast inputs (raw, anomaly) is positive at every
  lead. For use at every lead the anomaly form is the safer one; the
  registered answer at three days stands.
- *Why nothing on the second record?* Three candidates. (a) Sample:
  about 340 training forecasts per lead against 1600. (b) Timing: a
  filed or flown perimeter is dated to a night, and the growth
  between two of them need not be the growth of the day whose
  weather is read. (c) The weather signal in FEDS is partly about
  *seeing* fire: FEDS grows where the satellite detects heat, a
  humid, cloudy or rainy day hides it, and the same day's growth is
  recorded later. Weather would then forecast when FEDS records
  growth better than when the fire grows.

**Questions this raises, and what would answer them.**

1. *Is the weather's worth on FEDS partly detection?* Forecast the
   flown record's growth with the weather fit trained on FEDS (the
   large sample), on the fires and nights both records have. If the
   FEDS-trained weather fit gains over its night-before twin on the
   flown truth, (a) was the reason and weather is real; if it gains
   on FEDS and not on the flights for the same fires and nights, it
   is (b) or (c). Then: does FEDS's recorded growth lag the flown
   growth after humid or cloudy days? No model run; E114's runs and
   these inputs. Proposed as E119.
2. *The no-weather reference.* The boosted-tree fit moves by 0.004
   per fire when ten training forecasts in 4905 are left out, and on
   the second record it loses to a logistic fit on the same inputs.
   On FEDS the trees are ahead by +0.0002 to +0.0025.
   Should the carried forecaster's amount fit be logistic? A
   registered comparison on the standing gates would settle it;
   every gate since E104 that set a logistic arm against the mean
   (E106 (a), this one) should then be re-read.
3. *Which term loses the one-day share?* The anomaly form with
   wind, then rain, replaced by the window's own, inside the
   training fires. If wind: HRRR at 3 km for 2020–2021 is the
   product to fetch.

**What this means.**

- On the satellite record a real, archived, operational forecast
  delivers most of the weather bound at two and three days. The
  no-model forecaster with GFS weather is the reference to beat
  there: +0.024 over a distance table at three days, against +0.002
  to +0.006 for a table reading the spread model.
- E106's "weather is worth +0.005 to +0.009" was understated at one
  and two days by the fitting-method difference (+0.008 and +0.013
  with it removed) and was never checked on a second record. On the flown and filed perimeters we have no
  evidence that weather, perfect or forecast, improves a forecast
  of where the edge will be.
- The pack: with the forecast in place of own weather the no-model
  mean matches the model's table on two fires of five, not four.
  After E118 this is a statement about interpolated masks.

**Update (E119, the same day).** The second bullet above is
withdrawn in that form. On the same fires and nights a fit taught by
FEDS finds weather worth as much marked on flown or filed perimeters
as on FEDS (+0.002 to +0.005); the control here used a fit taught by
the second record, which learns no weather on either truth. See
[E119](123-e119-weather-record.md).

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
models we hold that use weather are given it as analysed or
observed: Next Day Wildfire Spread's inputs are the day's gridded
weather (network PR-AUC 28.4, random forest 22.5, logistic
regression 19.8, persistence 11.5). WildfireSpreadTS adds GFS
forecast fields to gridMET and reports that adding all features to
vegetation alone lowers its best model from 0.372 to 0.321 average
precision; its target is next-day satellite detections. None
reports the same model with analysed and with forecast weather, and
none is scored on perimeters made another way. Ours, 37 unseen
fires, three days, gain over a distance table: night-before weather
+0.017, the GFS forecast +0.024, the window's own weather +0.031;
on 21 fires with flown perimeters, with the fitting method held
equal, own weather −0.0005 and the forecast +0.0014 over
night-before weather.

**Disclosures.** Read before the plan: coverage and the input
correlations on the training fires (in the plan); nothing scored.
Two requests came back from the archive as completed and empty
(Ferguson; test fire 2021_62490); the fetch client had counted them
as downloaded, was corrected, and both were fetched again before
scoring. Every fire has a file; ten training forecasts and no test
forecast lack a GFS value (runs the archive does not hold) and are
dropped, which is why the bound here (+0.0060, +0.0090, +0.0094)
is not E106's to the digit (+0.0046, +0.0095, +0.0092): the
pipeline reproduces E106 exactly on the full 4905. Added after the
plan and before scoring: the resampled interval for the share kept
(the ticket's criterion) and the drop of pack windows longer than
three days. Added after scoring, not registered: the fitter
control, read on two samples per record (rule 10). erc and fm100
are persisted in every forecast form. gridMET for the night before
is taken as available at issue, as since E100. The operational GFS
changed in 2019 and 2021; the raw form's fit crosses both. The
second record's samples are small (18 to 26 fires).

**Provenance.** No model run. Scan 2 min 24 s, scoring 1 min 33 s,
control 4 min 42 s. Pre-registration `9cd7cc8`.
