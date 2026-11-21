# E125 — the weather rate fed with a forecast · POSITIVE (gate passes for the forecast arm at three leads of three; three predictions of five failed, all because less was lost than predicted) — fed the archived GFS forecast on hand at issue instead of the window's own weather, the weather rate keeps its gain: a table reading the model's map gains +0.006, +0.008, +0.010 over the standing runs on 37–39 unseen FEDS fires (above on 27–30), level with the bound fire by fire. Fed only the weather of the night before issue it keeps about half and passes at two leads; its map as issued gets worse

_Round 9 (2026-11-21) · 470 scan runs (47 training fires × two arms × five seeds), 440 on the fires of 2020–2021 · library change `ee17ed2` (reverted after the runs) · runner `exp_r9_e122b.py` · results `exp125_rate_forecast*_scores.json` · plan TEST_PLAN v3.64 · ticket DS-063_

**In short.** E122 made every simulated fire spread faster on hot,
dry, windy days and found the forecasts improved, but it told the
model the weather that actually happened. Here the model is told
only what a forecaster would have had: the weather-service forecast
issued that morning. The improvement is the same size. Told nothing
but yesterday's weather, about half of it is left. The weather rate
is usable in a real forecast.

**Question.** Does E122's gain survive a forecast?

**Design.** The same switch (gain a gene on [0, 3]) and E122's
coefficients; only the index file differs.

- `own`: the window's own gridMET day (E122's runs, not rerun).
- `gfs`: the gridMET day before issue plus the change the GFS run
  on hand at issue expects for the target day (E115's anomaly
  form). The run steps a window under the one-day-ahead value; the
  lead forks under the two- and three-day ones.
- `night`: the gridMET day before issue, at every lead. No
  forecast.

Both arms went to the fires of 2020–2021 (no promotion); each is
read against E122's gate. The index is taken from the training
fires' mean, so nothing of a fire's own future enters it.

**Result.** The model table: arm minus the standing runs, fire by
fire. Median (quartiles), fires above; \* clears the bar (+0.003 on
60 %).

| Sample | Arm | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| Scan, 47 training fires | own | +0.0038, 32 of 45 \* | +0.0051, 29 of 42 \* | +0.0059, 29 of 40 \* |
| Scan | gfs | +0.0022, 26 of 45 | +0.0042, 27 of 42 \* | +0.0049, 27 of 40 \* |
| Scan | night | +0.0006, 26 of 45 | +0.0014, 27 of 42 | +0.0010, 23 of 40 |
| Fires of 2020–2021 | own (E122) | +0.0061, 29 of 39 \* | +0.0075, 29 of 38 \* | +0.0051, 27 of 37 \* |
| **Fires of 2020–2021** | **gfs** | **+0.0055** (−0.0013 to +0.0114), 28 of 39 \* | **+0.0080** (+0.0012 to +0.0162), 30 of 38 \* | **+0.0101** (−0.0008 to +0.0254), 27 of 37 \* |
| Fires of 2020–2021 | night | +0.0029 (−0.0014 to +0.0072), 27 of 39 | +0.0037 (+0.0007 to +0.0106), 30 of 38 \* | +0.0059 (+0.0003 to +0.0139), 28 of 37 \* |

**The gate** (the bar at two leads or more on the fires of
2020–2021): `gfs` three of three, **passes**. `night` two of three,
passes; the plan reads a pass by `night` alone as chance, and it is
not alone.

One arm minus another, fire by fire, the model table:

| Pair | Sample | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| gfs − own | scan | −0.0013, 18 of 45 | −0.0010, 13 of 42 | −0.0008, 18 of 40 |
| gfs − own | 2020–2021 | −0.0008, 17 of 39 | −0.0002, 18 of 38 | +0.0001, 19 of 37 |
| night − own | scan | −0.0033, 12 of 45 | −0.0039, 14 of 42 | −0.0056, 13 of 40 |
| night − own | 2020–2021 | −0.0014, 14 of 39 | −0.0029, 13 of 38 | −0.0013, 15 of 37 |
| gfs − night | scan | +0.0014, 28 of 45 | +0.0021, 24 of 42 | +0.0043, 25 of 40 |
| gfs − night | 2020–2021 | +0.0019, 24 of 39 | +0.0017, 25 of 38 | +0.0026, 25 of 37 |

Levels on the fires of 2020–2021, median gain over the distance
table:

| Forecast | 1 day | 2 days | 3 days |
|---|---|---|---|
| Model table, standing runs | +0.0058 | +0.0038 | +0.0018 |
| Model table, weather rate, own weather | +0.0119 | +0.0117 | +0.0117 |
| Model table, weather rate, GFS | +0.0130 | +0.0126 | +0.0113 |
| Model table, weather rate, night before | +0.0094 | +0.0073 | +0.0073 |
| No-model mean (no weather) | +0.0114 | +0.0133 | +0.0175 |
| No-model mean, window's own weather (E106) | +0.0229 | +0.0289 | +0.0315 |

Rank correlation, within a fire, of the model's expected count with
the true gain (2020–2021): standing +0.649, +0.637, +0.619; own
+0.676, +0.684, +0.666; gfs +0.674, +0.684, +0.655; night +0.674,
+0.646, +0.628.

**The map as issued (not registered).** Arm minus standing, fire by
fire, 2020–2021: own +0.027, +0.050, +0.041; gfs +0.026, +0.041,
+0.033 (28–30 of 44); night −0.008, −0.025, −0.040 (10–18 of 44).
Scan: own +0.010, +0.011, +0.022; gfs −0.001, +0.001, +0.003; night
−0.034, −0.041, −0.052. The night-before index makes the model's
own map worse in both samples while the table reading it gains.

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | In the scan `gfs` is above the standing runs in the model table at every lead | held: +0.0022, +0.0042, +0.0049 |
| 2 | On the test fires `gfs` keeps at least two thirds of `own`'s change at one day, and less of it at three days than at one | first half held (0.90); second **failed**: at three days its median change is twice `own`'s (+0.0101 against +0.0051; fire by fire the two are level, +0.0001) |
| 3 | `night` keeps at least half at one day and under a third at three | **failed** both ways: 0.48 at one day; at three days its median change is above `own`'s (+0.0059 against +0.0051; fire by fire −0.0013) |
| 4 | The gate passes for `gfs` | held: three leads of three |
| 5 | The gate fails for `night` | **failed**: two leads of three |

**Why.**

- *Why the forecast loses nothing.* The index is five daily
  surface terms a day to three ahead, and GFS forecasts those well:
  its index correlates +0.94, +0.91, +0.90 with the window's own.
  The filter learns the gain against the forecast it is given, so
  a small consistent error in the forecast is absorbed.
- *Why the night before keeps half.* Weather persists: its index
  correlates +0.84, +0.68, +0.57 with the window's own at one to
  three days. I predicted under a third at three days from the
  correlation; what the table reads is whether the fire's days are
  ordered, and a hot spell orders three days as well as one.
- *Why the night before hurts the map as issued and helps the
  table.* The map as issued pays for the size of the forecast, the
  table only for its order. On the day the weather turns, the
  night-before index pushes the amount the wrong way with full
  confidence; the table has learnt how far to trust it.
- *Why `gfs` is above `own` at three days in the medians.* It is
  not, fire by fire (+0.0001, 19 of 37). The medians of changes
  have quartiles from −0.001 to +0.025; the difference is inside
  them.

**Questions this raises, and what would answer them.**

1. *Does the forecast-fed rate still add to the shock?* E126 used
   the window's own weather; the same arm with `rate_gfs.json`.
2. *Is the gain the forecast or the season?* The night before
   passes at two leads. An index from the day of year alone would
   say how much is climatology.
3. *Does it hold at 50 ticks a day and on the second record?* The
   reach pilot reads the first; the 76 fires of the second record
   the other.

**What this means for the library.** The condition the plan set for
proposing the weather rate on evidence instead of a bound is met:
the switch is usable at issue. Proposed to the operator: a forcing
key `rate_index` and a gene `rate_gain` in the wildfire driver,
inert unless the caller supplies an index.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Published
simulators take forecast weather through fuel moisture and wind in
Rothermel's equations (ELMFIRE, Cell2Fire: perimeter overlap on
single fires, no probability score); the pack's PyTorchFire reports
Jaccard 0.408 to 0.525 with learned wind and slope response and no
moisture term. Learned next-day models take forecast weather as
input channels: Next Day Wildfire Spread reports PR-AUC 28.4
against persistence 11.5, WildfireSpreadTS a best average precision
of 0.372 with weather forecasts among its inputs. Ours: Brier skill
of a table reading the model's map, +0.011 to +0.013 over a
distance table at one to three days on 37–39 unseen fires with the
weather rate fed a GFS forecast; +0.002 to +0.006 without.

**Disclosures.** Two arms, two chances at the gate. The reference
arm `own` is E122's runs (binaries `cc5ee2f`, `d9cda7d`); these ran
on `00b1570`, which reproduces the standing reports with the
switches off. The GFS form fell back to the night before for 11 of
10,938 window-leads. gridMET for the day before issue is taken as
on hand at issue. Coefficients are E122's, fitted on the window's
own weather. The paired comparisons between arms and the
map-as-issued numbers were read after scoring.

**Provenance.** Scan 470 runs, test fires 440, two workers, binary
`00b1570`. Pre-registration `00b1570`.
