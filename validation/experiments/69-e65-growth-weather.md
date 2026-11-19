# E65 — does fire weather say which days grow more than yesterday? · NEGATIVE — no: the change in box-mean weather does not predict the change in growth on these six fires; the signs are a coin toss and the best fit is 5–8 % better than "same as yesterday" where the gate asked for 10 %

_Round 9 (2026-11-18) · no model, no masks: burned-area series and `weather.json` (hourly HRRR analyses, gridMET daily) · six fires, 140 pairs of consecutive windows · runner `exp_r9_e65.py` · results `exp65_growth_weather.json` · figure `figures_r9.py` · pre-registered TEST_PLAN v3.2 · ticket DS-014 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** "The same growth as yesterday" misses a day's growth by a
factor of 1.7–2.2 (E63). The obvious thing to add is the weather: a
windier, hotter, drier day should grow more than the day before. On
these six fires it does not show. Across 140 pairs of consecutive
windows, no weather change has a rank correlation with the change in
growth larger than 0.17, five of the eight have the wrong sign, and a
regression on all eight, fitted on four fires and tested on the other
two, is 8 % and 5 % better than "same as yesterday" where the gate
asked for 10 %. Most of that small gain is not weather: "fires slow
down a little each day" alone gets 5 % and 3 %. Looked at as levels
instead of changes, the indices contradict each other from fire to
fire: on Bear and Ferguson the highest-ERC fifth of days carried 0–1 %
of the growth.

**Question.** Does the change in the weather from one window to the
next predict the change in growth?

**What we ran.** One row per pair of consecutive observation windows
in which the fire grew in both. Target: ln(growth rate of the later
window / growth rate of the earlier). Predictors: the later window's
weather minus the earlier's, all from the mean over the fire's box.

| Name | What it is |
|---|---|
| wind | ln mean 10 m wind speed over the window |
| gust | ln max gust |
| vpd | max hourly vapour pressure deficit (kPa, from 2 m temperature and humidity) |
| rh | min relative humidity (%) |
| hdw | ln max hourly wind speed × VPD, a surface stand-in for the Hot-Dry-Windy index |
| fm1 | mean 1-hour dead fuel moisture (%) |
| erc | gridMET energy release component |
| fm100 | gridMET 100-hour fuel moisture |

The weather of the window being forecast is the analysis: a perfect
weather forecast, which a real forecaster would not have. Forecasters,
fitted on training fires only: "same as yesterday" (no change);
"drift" (the training fires' mean change); "momentum" (the previous
change); each predictor alone; a ridge regression on all eight.

**Result, the correlations.** Rank correlation of each weather change
with the change in growth.

| Predictor | Pooled | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|---|
| wind | -0.12 | +0.43 | -0.37 | -0.22 | -0.43 | -0.25 | +0.18 |
| gust | -0.17 | -0.08 | -0.20 | -0.15 | +0.30 | -0.26 | -0.22 |
| vpd | +0.02 | +0.08 | +0.49 | -0.19 | -0.02 | -0.08 | -0.04 |
| rh | +0.02 | -0.04 | -0.56 | +0.33 | +0.06 | -0.05 | +0.03 |
| hdw | -0.11 | +0.02 | -0.02 | -0.10 | +0.12 | -0.47 | -0.14 |
| fm1 | -0.09 | -0.19 | -0.49 | +0.10 | -0.04 | -0.01 | -0.10 |
| erc | +0.01 | +0.05 | +0.30 | -0.08 | -0.26 | +0.04 | +0.05 |
| fm100 | +0.06 | -0.05 | -0.36 | +0.08 | +0.35 | -0.10 | +0.07 |

![Change in growth against change in the wind × VPD index, six fires](figures/e65-growth-vs-weather.svg)

Pooled, nothing is above 0.17 in size. Expected signs: more wind, gust,
VPD, HDW and ERC with more growth; more humidity and fuel moisture
with less. Three of eight have that sign pooled (vpd, fm1, erc), all
three under 0.10. The one strong per-fire figure, Ferguson's −0.47 on
the wind × VPD index, has the wrong sign.

**Result, the gate.** Fitted on Bear, Brattain, Buck and Chimney,
tested on Ferguson and Pier. Mean |ln(forecast growth / observed
growth)|, one window ahead; 0.69 is a factor of two.

| Forecaster | Ferguson* (28 rows) | Pier* (29 rows) |
|---|---|---|
| same as yesterday | 0.543 | 0.639 |
| drift | 0.514 | 0.618 |
| momentum | 0.519 | 0.610 |
| wind | 0.505 | 0.633 |
| gust | 0.503 | 0.613 |
| vpd | 0.512 | 0.616 |
| rh | 0.510 | 0.608 |
| hdw | 0.494 | 0.609 |
| fm1 | 0.517 | 0.620 |
| erc | 0.512 | 0.626 |
| fm100 | 0.510 | 0.612 |
| ridge | 0.500 | 0.609 |

| Fire | Same as yesterday | Drift | Ridge | Ridge against same as yesterday | Passes |
|---|---|---|---|---|---|
| Ferguson* | 0.543 | 0.514 | 0.500 | -7.9% | no |
| Pier* | 0.639 | 0.618 | 0.609 | -4.6% | no |

The gate fails on both fires. The inner cross-validation chose the
heaviest penalty offered (100), which shrinks every weather
coefficient toward zero: the ridge is "drift" with a faint weather
term.

**Leave one fire out, all six** (descriptive):

| Forecaster | Bear (21 rows) | Brattain (20 rows) | Buck (28 rows) | Chimney (not pre-fire) (14 rows) | Ferguson* (28 rows) | Pier* (29 rows) |
|---|---|---|---|---|---|---|
| same as yesterday | 0.519 | 0.719 | 0.773 | 0.601 | 0.543 | 0.639 |
| drift | 0.510 | 0.719 | 0.779 | 0.618 | 0.516 | 0.619 |
| momentum | 0.489 | 0.733 | 0.766 | 0.586 | 0.517 | 0.612 |
| wind | 0.600 | 0.695 | 0.773 | 0.603 | 0.509 | 0.634 |
| gust | 0.515 | 0.698 | 0.765 | 0.630 | 0.502 | 0.614 |
| vpd | 0.511 | 0.762 | 0.798 | 0.619 | 0.514 | 0.617 |
| rh | 0.532 | 0.773 | 0.818 | 0.617 | 0.513 | 0.610 |
| hdw | 0.507 | 0.715 | 0.779 | 0.618 | 0.498 | 0.606 |
| fm1 | 0.515 | 0.722 | 0.859 | 0.630 | 0.520 | 0.621 |
| erc | 0.512 | 0.707 | 0.791 | 0.647 | 0.513 | 0.627 |
| fm100 | 0.510 | 0.711 | 0.793 | 0.665 | 0.512 | 0.614 |
| ridge | 0.553 | 0.725 | 0.809 | 0.657 | 0.500 | 0.609 |

On the four calibration fires, each left out in turn, the ridge is
*worse* than "same as yesterday" on all four.

**Added after the run: levels instead of changes.** Within each fire,
rank correlation of a window's growth with the weather level in that
window:

| Predictor | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| wind | -0.50 | -0.14 | -0.28 | -0.51 | -0.25 | +0.10 |
| gust | -0.37 | -0.22 | -0.15 | +0.38 | -0.19 | -0.32 |
| vpd | -0.54 | +0.64 | -0.01 | +0.35 | -0.28 | +0.57 |
| rh | +0.51 | -0.80 | +0.35 | -0.22 | +0.56 | +0.02 |
| hdw | -0.70 | +0.29 | +0.05 | +0.40 | -0.25 | +0.42 |
| fm1 | +0.50 | -0.76 | +0.03 | -0.40 | +0.61 | -0.20 |
| erc | -0.77 | +0.77 | -0.09 | +0.25 | -0.56 | +0.65 |
| fm100 | +0.71 | -0.75 | +0.21 | -0.04 | +0.52 | -0.48 |

The correlations are large and they point opposite ways. On Brattain
and Pier growth goes with hot, dry, high-ERC days (ERC +0.77, +0.65).
On Bear and Ferguson it goes with the cooler, damper, low-ERC days
(−0.77, −0.56). What these pick up is each fire's own course against
the season it burned in: a fire that grows early and is then held has
its growth wherever the first weeks' weather happened to be.

Share of each fire's growth in the fifth of its windows with the
highest value of each index (0.20 is what an index that knows nothing
gets):

| Index | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| wind | 0.10 | 0.13 | 0.19 | 0.09 | 0.13 | 0.28 |
| gust | 0.04 | 0.06 | 0.21 | 0.42 | 0.16 | 0.16 |
| vpd | 0.00 | 0.47 | 0.09 | 0.22 | 0.16 | 0.60 |
| rh | 0.06 | 0.48 | 0.07 | 0.11 | 0.10 | 0.34 |
| hdw | 0.00 | 0.18 | 0.30 | 0.14 | 0.20 | 0.59 |
| fm1 | 0.09 | 0.51 | 0.20 | 0.16 | 0.04 | 0.54 |
| erc | 0.00 | 0.18 | 0.08 | 0.14 | 0.01 | 0.59 |
| fm100 | 0.00 | 0.18 | 0.20 | 0.14 | 0.01 | 0.60 |
| the fifth of windows that grew most | 0.46 | 0.62 | 0.61 | 0.51 | 0.40 | 0.61 |

The top fifth of windows by growth carry 40–62 % of each fire, so
there are growth days to find. On Pier the dryness and fuel-moisture
indices find them (0.54–0.60). On Bear and Ferguson every index does
no better than chance (0.00–0.20), most far worse.

How growth follows itself:

| Fire | Windows | Growth against the window before | Change against the change before |
|---|---|---|---|
| Bear | 22 | +0.84 | -0.21 |
| Brattain | 21 | +0.93 | -0.27 |
| Buck | 29 | +0.67 | -0.28 |
| Chimney (not pre-fire) | 15 | +0.54 | -0.23 |
| Ferguson* | 29 | +0.59 | -0.05 |
| Pier* | 30 | +0.91 | -0.04 |

Growth ranks with the day before at 0.54–0.93. A change is weakly
followed by the opposite change (−0.04 to −0.28).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails | held (−7.9 % and −4.6 % against −10 %) |
| 2 | No predictor's pooled rank correlation above 0.3 in size | held (largest 0.17) |
| 3 | "Drift" better than "same as yesterday" on both holdout fires, by less than 10 % | held (5.3 %, 3.3 %) |
| 4 | Expected signs on at least six of eight predictors pooled | **failed**: three of eight |

**Questions this raises, and what would answer them.**

1. *Why would growth not follow the weather at all?* Three candidates.
   (a) The weather is a box mean; the fire answers to the wind at its
   head. E56 already tried per-cell hourly wind for placing fire and it
   did not help either. (b) The growth series is the difference of two
   perimeters mapped at uneven times of day; a few hours' error in one
   perimeter moves growth from one window to the next, which would
   show as a change followed by the opposite change. The table above
   shows that pattern weakly (−0.04 to −0.28; pure timing noise would
   give about −0.5), so it is part of it and not all. (c) What sets a
   day's growth on a large fire that is being fought is where the line
   holds, not the weather. Nothing in our data records that.
   *Follow-up:* the 12-hourly satellite perimeters with their own
   timestamps (DS-011) answer (b); only a larger set of fires (DS-018)
   can separate (a) from (c).
2. *Is six fires simply too few?* The literature's result (HDW and ERC
   pick growth days with AUC about 0.72) comes from tens of thousands
   of fire-days and is about *which fires and days grow at all*, not
   about day-to-day changes within one large fire. This run cannot
   test that claim; it says only that the effect, if present within
   these fires, is too small to use here. *Follow-up:* DS-018.
3. *Does the model's own gate-on-weather idea (E29) still make sense?*
   Not on this evidence: gating spread on ERC percentile would have
   switched Bear and Ferguson off on their biggest days. Not built.

**What this means.**

- No weather-based area source goes into the rings. "The same growth
  as yesterday" stays the amount forecaster; a drift term would buy
  3–5 %.
- Step 2 of DS-014 (gate or scale the model's spread by an index) is
  not built: its gate was this experiment.
- The amount of growth is, on these fires, predicted by the fire's own
  recent growth and by nothing else we hold. That makes the *place*
  the better use of effort (E64 and after), and timestamps on the
  perimeters (DS-011) the next thing to try for the amount.

**Published results beside ours.** This experiment scores an area
forecast, not a burned mask, so no row of
`validation/external_benchmarks.json` is on the same metric. Context,
different fires and a different question: across 82,551 fire-days HDW
was reported as the best single predictor of growth days overall and
ERC for forest (AUC 0.72; doi 10.1029/2025EF007652, read through an
extraction tool, not verified against the full text); FSim simulates
spread only on days above the 80th percentile of ERC (Finney et al.
2011). On our six fires the top fifth of days by ERC carried 0 %, 18 %,
8 %, 14 %, 1 % and 59 % of the growth.

**Disclosures.** The feature table was printed for each fire before
the plan was written, without growth beside it. The three "added after
the run" tables and the figure were made after the gate was scored.
Forecast-window weather is the analysis. Chimney is in the training
set; its fuel map plays no part here (no masks, no fuel).

**Provenance.** Scripts at `48a796c` plus the post-hoc tables (this
commit); no binary; under a second of compute.
