# E67 — the truth's day labels run 34 hours early; with the clocks lined up, fire weather does track growth · FINDING — every weather input in this project was read about a day and a half before the fire it was paired with; read 34 h later, all eight weather terms have the expected sign (two of eight before) and the wind × dryness index goes from −0.11 to +0.25 against the change in growth; the amount gate still fails

_Round 9 (2026-11-18) · part 1: an audit against the FEDS fire-tracking product (`scripts/fetch_feds.py`, `feds.json` beside each scenario; not pre-registered) · part 2: E65 again with the weather read 34 h later, pre-registered TEST_PLAN v3.4 · six fires, 130 pairs of windows · runner `exp_r9_e67.py` · results `exp67_weather_realigned.json` · tickets DS-011, DS-014 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Our truth comes from a published six-fire pack: one
burned mask per date, which our converter placed at 00:00 UTC of that
date. Checked against an independent product that keeps the real time
of every satellite pass, each mask turns out to be the fire as seen
about 10:00 UTC the *next* day: the night pass that closes the local
day. The labels are 34 hours early (44 on Buck). Nothing that only
compares masks with masks is affected. Everything that pairs a mask
with weather is: the daily wind that has driven every model run since
Round 1, the hourly weather of E56 and E60, and E65's finding that
weather does not track growth. E65 run again with the weather read
34 h later gives all eight weather terms the expected sign (two of
eight on the same rows without the shift), and the wind × dryness
index moves from −0.11 to +0.25. The relation peaks at +24 to +34 h
and is gone at +48 h, which is what a real signal with a known lag
looks like. It is still too small to forecast the *amount* of growth
by the 10 % the gate asks (7.6 % on Ferguson, 3.4 % on Pier). The
larger consequence is for *where*: three experiments concluded that
wind does not place fire, all with the wind of the wrong day.

## Part 1: the audit

**How it was found.** E64 and E65 left two open questions (which part
of the lit edge runs; when within the day), and both pointed at the
FEDS product (Chen et al. 2022; S-NPP VIIRS 375 m; perimeters,
active fire line and new fire pixels every 12 hours, with the UTC
time of each detection). It was fetched for the six fires and put on
our grids (ticket DS-011). Comparing it with our truth was meant as a
check of the new data. It turned into a check of the old.

**Per cell.** For every cell burned in both, the time FEDS first has
it inside its perimeter minus the time our truth gives it:

| Fire | Cells | Median, h | Middle half, h | Share seen later by FEDS | FEDS's first fire in the grid, h after our t0 | Area our truth has burned by then, km2 |
|---|---|---|---|---|---|---|
| Bear | 53962 | +34.8 | +21.8 to +58.2 | 92% | +10.3 | 2.1 |
| Brattain | 207216 | +33.5 | +21.5 to +44.2 | 100% | +33.1 | 13.0 |
| Buck | 47676 | +44.4 | +21.6 to +105.3 | 96% | +10.0 | 7.1 |
| Chimney (not pre-fire) | 195369 | +34.1 | +21.5 to +45.7 | 99% | +34.1 | 29.3 |
| Ferguson* | 433464 | +34.1 | +33.1 to +57.6 | 95% | +34.0 | 27.5 |
| Pier* | 136181 | +34.2 | +10.5 to +57.9 | 81% | +9.7 | 21.2 |

On five fires the median is 33.5–34.8 h. Between 81 % and 100 % of
cells are seen later by FEDS, not earlier. On Brattain, Chimney and
Ferguson our truth has 13–29 km² burned before FEDS's first detection
of the fire at all. Ferguson's recorded ignition is the evening of 13
July 2018 local time, after 04:00 UTC on the 14th; our truth has
1.1 km² burned at 00:00 UTC on the 13th and 27.5 km² a day later.

**Per mask.** Our mask for date D against the FEDS perimeter at each
12-hourly step around it, growth days only: mean IoU, with FEDS's area
over ours in brackets.

| fire | growth days | D-1 PM | D AM | D PM | D+1 AM | D+1 PM | D+2 AM |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bear_2020 | 14 | 0.561 (0.67) | 0.625 (0.79) | 0.666 (0.84) | 0.714 (0.98) | 0.738 (1.06) | 0.721 (1.24) |
| Brattain_2020 | 10 | 0.533 (0.59) | 0.581 (0.65) | 0.694 (0.77) | 0.784 (0.94) | 0.781 (1.07) | 0.713 (1.30) |
| Buck_2017 | 12 | 0.582 (0.66) | 0.647 (0.74) | 0.684 (0.79) | 0.717 (0.87) | 0.729 (0.91) | 0.729 (0.97) |
| Chimney_2016 | 12 | 0.622 (0.73) | 0.688 (0.82) | 0.727 (0.87) | 0.803 (1.03) | 0.808 (1.06) | 0.780 (1.22) |
| Ferguson_2018 | 22 | 0.684 (0.82) | 0.720 (0.87) | 0.741 (0.90) | 0.800 (1.01) | 0.807 (1.05) | 0.796 (1.17) |
| Pier_2017 | 13 | 0.661 (0.84) | 0.710 (0.92) | 0.728 (0.96) | 0.770 (1.06) | 0.768 (1.09) | 0.751 (1.20) |

Agreement and area parity both peak at the morning or afternoon step
of D+1, not at D.

**Per detection.** The satellite detections that push the FEDS
perimeter outward, by the step they fall in relative to the date our
truth gives the same cell:

| fire | detections | earlier | D-1 PM | D AM | D PM | D+1 AM | D+1 PM | D+2 AM | later | median (detection UTC - our arrival) h |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bear_2020 | 214 | 2.3% | 0.5% | 7.0% | 10.3% | 30.8% | 11.2% | 18.2% | 19.6% | +35.1 |
| Brattain_2020 | 1073 | 0.2% | 0.0% | 12.9% | 15.4% | 48.9% | 8.9% | 10.3% | 3.4% | +33.5 |
| Buck_2017 | 178 | 3.9% | 0.6% | 11.2% | 15.7% | 25.8% | 10.1% | 7.3% | 25.3% | +34.5 |
| Chimney_2016 | 748 | 0.7% | 0.1% | 14.8% | 11.8% | 42.6% | 9.1% | 13.4% | 7.5% | +33.8 |
| Ferguson_2018 | 1552 | 0.9% | 0.1% | 11.1% | 6.9% | 40.0% | 5.8% | 17.7% | 17.6% | +34.5 |
| Pier_2017 | 404 | 5.0% | 1.0% | 10.1% | 10.9% | 35.6% | 4.2% | 13.6% | 19.6% | +34.4 |

**What a label means, then.** A mask our converter stamps "00:00 UTC,
date D" is, to within the 12 h the satellite allows, the fire at about
10:00 UTC on D+1 (03:00 Pacific): everything detected through the
night pass that ends local day D. The growth between two consecutive
labels is one local burning day, from one night pass to the next. So
the weather that belongs to the window ending at label D is the
weather from about 10:00 UTC on D to 10:00 UTC on D+1, and we have
been reading 00:00 UTC on D−1 to 00:00 UTC on D.

**Also found.**

- "Bear 2020" is the North Complex in its first three weeks (grid
  centre 39.817° N, 121.089° W; the state's perimeter record there is
  NORTH COMPLEX, 318,797 acres). Our truth stops growing at 50.7 km²
  on 2 September. FEDS in the same grid keeps going: 87 km² by the 8th
  and 262 km² by the 10th, when the complex made its run. The last
  nine days of Bear's truth are a fire that had not stopped. They
  carry almost none of the scored growth, so they bend no score much,
  but "Bear ends contained" is false.
- FEDS and our truth agree on place to within one satellite pixel
  (shifting one against the other by up to 360 m gains at most 0.016
  IoU) and on final area within 5–16 % on five fires.
- FEDS marks an active fire line on 52–100 % of steps per fire. It is
  on our grids and not yet used (see "next").

FEDS, all six fires, as matched:

| fire | FEDS id(s) | steps in record | fire line non-empty | mean IoU | mean area FEDS/ours | median best shift h | mean IoU at best |
|---|---|---:|---:|---:|---:|---:|---:|
| Bear_2020 | 60198 | 46 | 100% | 0.531 | 1.19 | +22.1 | 0.667 |
| Brattain_2020 | 65185 | 46 | 52% | 0.651 | 0.79 | +26.5 | 0.788 |
| Buck_2017 | 73164 | 64 | 73% | 0.661 | 0.84 | +21.2 | 0.738 |
| Chimney_2016 | 66277 | 28 | 100% | 0.652 | 0.78 | +33.9 | 0.813 |
| Ferguson_2018 | 58351 | 56 | 93% | 0.695 | 0.85 | +33.7 | 0.803 |
| Pier_2017 | 69748 | 74 | 53% | 0.766 | 0.98 | +21.7 | 0.814 |

## Part 2: the weather question again (pre-registered)

**What we ran.** E65 exactly, with one change: the weather of window
(obs k−1, obs k] is read from (obs k−1 + 34 h, obs k + 34 h]. Shifts
of 0, 12, 24 and 48 h beside it, on the same rows. The weather record
ended at the last observation when this ran, so the last two windows
of each fire have no shifted weather and are left out everywhere.
Rows: Bear 20, Brattain 18, Buck 26, Chimney (not pre-fire) 12, Ferguson* 26, Pier* 28 (pairs of windows with weather at every shift).

**Result, the correlations.** Pooled rank correlation of each weather
change with the change in growth, by how much later the weather is
read. Expected sign in brackets.

| Predictor | +0 h | +12 h | +24 h | +34 h (the gate) | +48 h |
|---|---|---|---|---|---|
| wind (+) | -0.13 | -0.03 | +0.18 | +0.15 | -0.03 |
| gust (+) | -0.14 | -0.12 | +0.14 | +0.15 | +0.03 |
| vpd (+) | -0.01 | -0.04 | +0.08 | +0.10 | +0.00 |
| rh (−) | +0.01 | +0.00 | -0.01 | -0.02 | -0.01 |
| hdw (+) | -0.11 | -0.11 | +0.26 | +0.25 | -0.04 |
| fm1 (−) | -0.11 | -0.07 | -0.05 | -0.16 | -0.08 |
| erc (+) | +0.04 | +0.04 | +0.02 | +0.03 | +0.01 |
| fm100 (−) | +0.04 | +0.01 | -0.01 | -0.02 | -0.06 |
| expected signs, of eight | 2 | 2 | 8 | 8 | 6 |

At 0 and +12 h the signs are a coin toss, as in E65. At +24 and +34 h
all eight are as expected, and the wind terms and the wind × dryness
index are the largest (0.14–0.26), with 1-hour fuel moisture at −0.16. At +48 h it is gone again. Per fire
at +34 h:

| Predictor | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| wind | -0.04 | +0.11 | +0.38 | -0.22 | +0.29 | -0.06 |
| gust | +0.30 | +0.24 | +0.18 | -0.09 | +0.21 | -0.01 |
| vpd | +0.17 | -0.21 | +0.31 | +0.07 | +0.15 | +0.06 |
| rh | +0.14 | +0.42 | -0.28 | +0.01 | -0.13 | +0.00 |
| hdw | +0.15 | +0.06 | +0.70 | -0.06 | +0.26 | +0.18 |
| fm1 | -0.03 | +0.28 | -0.52 | -0.28 | -0.09 | -0.18 |
| erc | -0.19 | -0.21 | +0.24 | +0.03 | -0.18 | +0.08 |
| fm100 | +0.23 | +0.11 | -0.19 | +0.03 | +0.07 | +0.04 |

Buck carries the strongest relation (wind × dryness +0.70), then
Ferguson and Pier. Chimney and Brattain show little, and Brattain's
humidity terms have the wrong sign.

**Result, the gate.** Fitted on the four calibration fires, tested on
the two holdout fires: mean |ln(forecast growth / observed growth)|.

| Fire | Same as yesterday | Drift | Ridge | Ridge against same as yesterday | Passes |
|---|---|---|---|---|---|
| Ferguson* | 0.483 | 0.464 | 0.446 | -7.6% | no |
| Pier* | 0.615 | 0.599 | 0.593 | -3.4% | no |

By shift, Ferguson then Pier:

| Forecaster | +0 h | +12 h | +24 h | +34 h | +48 h |
|---|---|---|---|---|---|
| same as yesterday | 0.483 | 0.483 | 0.483 | 0.483 | 0.483 |
| drift | 0.464 | 0.464 | 0.464 | 0.464 | 0.464 |
| momentum | 0.465 | 0.465 | 0.465 | 0.465 | 0.465 |
| wind | 0.457 | 0.471 | 0.469 | 0.450 | 0.465 |
| gust | 0.459 | 0.466 | 0.464 | 0.453 | 0.461 |
| vpd | 0.471 | 0.493 | 0.472 | 0.464 | 0.472 |
| rh | 0.466 | 0.492 | 0.479 | 0.463 | 0.478 |
| hdw | 0.470 | 0.463 | 0.433 | 0.426 | 0.466 |
| fm1 | 0.469 | 0.506 | 0.504 | 0.464 | 0.468 |
| erc | 0.467 | 0.469 | 0.473 | 0.472 | 0.466 |
| fm100 | 0.462 | 0.466 | 0.468 | 0.470 | 0.469 |
| ridge | 0.461 | 0.477 | 0.475 | 0.446 | 0.475 |

| Forecaster | +0 h | +12 h | +24 h | +34 h | +48 h |
|---|---|---|---|---|---|
| same as yesterday | 0.615 | 0.615 | 0.615 | 0.615 | 0.615 |
| drift | 0.599 | 0.599 | 0.599 | 0.599 | 0.599 |
| momentum | 0.584 | 0.584 | 0.584 | 0.584 | 0.584 |
| wind | 0.609 | 0.595 | 0.624 | 0.611 | 0.595 |
| gust | 0.597 | 0.599 | 0.615 | 0.611 | 0.605 |
| vpd | 0.606 | 0.631 | 0.612 | 0.596 | 0.610 |
| rh | 0.602 | 0.644 | 0.614 | 0.599 | 0.603 |
| hdw | 0.602 | 0.598 | 0.610 | 0.607 | 0.585 |
| fm1 | 0.603 | 0.626 | 0.603 | 0.587 | 0.596 |
| erc | 0.605 | 0.605 | 0.639 | 0.629 | 0.604 |
| fm100 | 0.590 | 0.588 | 0.612 | 0.616 | 0.605 |
| ridge | 0.601 | 0.604 | 0.614 | 0.593 | 0.605 |

On Ferguson the wind × dryness index alone takes 12 % off "same as
yesterday" at +34 h (0.483 to 0.426) and the ridge 7.6 %. On Pier
nothing clears 5 %. The gate fails.

Leave one fire out at +34 h, descriptive:

| Forecaster | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| same as yesterday | 0.497 | 0.708 | 0.686 | 0.676 | 0.483 | 0.615 |
| drift | 0.492 | 0.702 | 0.690 | 0.655 | 0.466 | 0.598 |
| hdw | 0.489 | 0.772 | 0.626 | 0.674 | 0.424 | 0.605 |
| wind | 0.547 | 0.703 | 0.642 | 0.676 | 0.452 | 0.614 |
| ridge | 0.504 | 0.734 | 0.654 | 0.661 | 0.445 | 0.595 |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | At +34 h at least six of eight pooled signs as expected | held (eight; two at 0 h on the same rows) |
| 2 | Wind × dryness positive at +34 h and at least 0.15 above its 0 h value | held (+0.25 against −0.11) |
| 3 | The gate still fails | held (−7.6 %, −3.4 % against −10 %) |
| 4 | The largest wind × dryness correlation is at +24 or +34 h | held (+0.26, +0.25; −0.11, −0.11, −0.04 at 0, 12, 48 h) |

**What this changes, and what it does not.**

| Result | Depends on the clock? | Status |
|---|---|---|
| E63, E64: the rings as forecasters, the rim shapes | no (masks only) | stands |
| E50–E53: unburnable cells, fuel-map vintage, growth scores | no | stands |
| E57, E59, E61: the rim that moved; the model against the rings | the model's wind is a day and a half early; the rings are untouched | the rings stand; the model was run with a handicap of unknown size |
| E54: "wind is fire-specific" (the wind rung) | yes | **open again** |
| E56: hourly wind, gusts and moisture do not place fire | yes | **open again** |
| E60: from the rim, no rate adds anything | yes for its wind and moisture rungs; no for slope and fuel | **open again** for wind |
| E55: Rothermel rates | its wind and moisture terms yes | open again for those |
| E65: weather does not track growth | yes | **superseded** by this |
| Rounds 1–7: every model run | the daily wind, yes | relative results between arms on the same wind stand; anything about wind direction, station wind or wind rotation (Rounds 6 and 7) was learned against the wrong day |

The published models on these fires use the same pack. If they pair
its daily weather with its masks by date as we did, their wind is
misaligned the same way. I have not checked their code.

**Questions this raises, and what would answer them.**

1. *Does wind place fire, now that it is the right day's wind?* E60's
   wind rungs again, from the rim that moved, with the hourly weather
   read 34 h later and the daily wind one day later. *Next (E68).*
2. *How much was the model handicapped?* The default forecast mode
   again with the daily wind one day later, five seeds. Run only if
   E68 passes for the daily wind, or as its own test if not: the
   model's wind response is not the ladder's.
3. *Does the same weather index gate the amount better when fitted to
   a burning day instead of a calendar day?* This run already reads
   the right 24 hours. More fires (DS-018) is what the amount needs.
4. *Why Buck 44 h and not 34?* Half its cells are 22–105 h apart, the
   widest spread of the six. A fire that smoulders under smoke or
   cloud is seen late. Not followed up.

**Process.** Rule 6 of the plan had us inspect every weather input's
direction, height and averaging before comparing it with anything. It
did not ask what time the *truth* was on. Added in TEST_PLAN v3.4: the
time base of the truth is checked against an independent source before
any weather is paired with it.

**Published results beside ours.** No burned mask is scored here, so
no row of `validation/external_benchmarks.json` is on the same metric.
Context: FEDS's own validation reports per-fire IoU of 0.71–0.93
against California's agency perimeters for 2018 (Chen et al. 2022);
against our truth, at the best-matching step, it scores 0.67–0.81.

**Disclosures.** The audit was not pre-registered: it is a comparison
of two data sets with no forecaster in it, and it was run to check the
new data, not the old. The FEDS fetch and the first comparison tables
were made by a delegated agent; I re-derived the per-cell offsets from
the written files with separate code (`exp_r9_e67.py --audit`) before
relying on them, and checked the Ferguson ignition date from memory of
the incident record, not from a source fetched here. 34 h was fixed
from the audit before any weather was read at that shift. Buck is given
34 h like the others. Forecast-window weather is the analysis.

**Provenance.** Scripts at `e2d236d`; FEDS CONUS archive v1.4.1, Zenodo
record 22921773, read 2026-11-18; no binary.
