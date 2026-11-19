# E68 — does wind place fire, read on the right day? · NEGATIVE — hardly any better than on the wrong day: the wind rungs move by +0.003 on average, only Brattain gains (+0.03 to +0.04), and none passes the gate; on four fires of six a day's growth does not point down the box-mean wind on any clock

_Round 9 (2026-11-19) · deterministic, no ensemble: `nulls` mode with `SMC_WEATHER_SHIFT_H=34`, `SMC_WIND_SHIFT_DAYS=1`, `SMC_LADDER_MOISTURE=d2l2` · six fires, `prefire_lf2016` variant · 6 runs · runner `exp_r9_e68.py` (`--table` rebuilds every table) · results `exp68_wind_realigned.json`, raw reports in `exp68_wind_realigned/` · pre-registered TEST_PLAN v3.5 · ticket DS-035 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E67 found the weather had been read a day and a half
early, and that reopened three experiments which had concluded wind
does not place fire. This is their re-run on the right day. The answer
barely moves. From the edge that moved, a ring stretched along the
right day's wind scores within 0.03 of the plain even ring on every
fire, as it did on the wrong day; the mean change from fixing the
clock is +0.004 for the daily wind and +0.003 for the hourly. Brattain
is the one fire that responds: its daily-wind ring gains 0.04 and
moves from below the even ring to just above it. No rung passes the
gate. A direct count agrees: on Ferguson growth points down the wind
on any clock, on Brattain and Pier it does a little once the clock is
right, and on Bear, Buck and Chimney it does not at all. So the old
verdict stands for a second and better reason: at one day and 30 m, a
wind averaged over the fire's box does not say where these fires go,
whichever day it is read from.

**Question.** Read on the right day, does wind place new fire better
than a rate-free ring?

**What we ran.** E60's ladder again with two knobs added for this
(`SMC_WEATHER_SHIFT_H=34`: `weather.json` read 34 h later;
`SMC_WIND_SHIFT_DAYS=1`: each daily wind entry takes the next day's
value). Lagged form: each ring is grown from yesterday's observed
perimeter to today's observed area and scored on new fire.

| Rung | What it is |
|---|---|
| `rim` | even advance from the edge that moved; reads no weather (the base) |
| Daily wind (`rim_wind`) | the same, stretched along the scenario's daily wind (the pack's ERA5) |
| Hourly wind (`rim_hwind`) | stretched hour by hour along the 3 km HRRR wind |
| Rothermel, daily wind (`rim_ros`) | textbook spread rate per fuel, slope and daily wind |
| Rothermel, hourly wind and moisture (`rim_ros_hm`) | the same with hourly wind and fuel moisture |
| `barrier`, `wind`, `hwind` | the same three from the whole perimeter |

The runner checked that every rung the shift should not touch
(geometry, slope, fuel) equals E60's exactly.

**Result, from the edge that moved (the gate).** Pooled tolerant F1 on
new fire. Each cell: the rung on the right day, its difference from
`rim`, and in brackets its value on the old clock.

| Fire | rim | Daily wind | Hourly wind | Rothermel, daily wind | Rothermel, hourly wind and moisture |
|---|---|---|---|---|---|
| Bear | 0.869 | 0.856 -0.013 (0.862) | 0.854 -0.015 (0.853) | 0.840 -0.029 (0.840) | 0.838 -0.031 (0.840) |
| Brattain | 0.666 | 0.677 +0.011 (0.636) | 0.646 -0.021 (0.614) | 0.673 +0.007 (0.668) | 0.652 -0.014 (0.643) |
| Buck | 0.858 | 0.844 -0.015 (0.854) | 0.830 -0.028 (0.833) | 0.847 -0.011 (0.848) | 0.841 -0.018 (0.841) |
| Chimney (not pre-fire) | 0.699 | 0.683 -0.016 (0.683) | 0.680 -0.018 (0.696) | 0.757 +0.058 (0.755) | 0.738 +0.040 (0.744) |
| Ferguson* | 0.783 | 0.801 +0.017 (0.799) | 0.791 +0.007 (0.790) | 0.783 -0.000 (0.783) | 0.778 -0.005 (0.775) |
| Pier* | 0.810 | 0.815 +0.005 (0.815) | 0.819 +0.009 (0.816) | 0.776 -0.034 (0.777) | 0.752 -0.058 (0.757) |

| Rung | Above `rim` by more than 0.05 | Below by more than 0.05 | Passes | Fires better than on the old clock | Mean change from the old clock |
|---|---|---|---|---|---|
| Daily wind (`rim_wind`) | none | none | no | 4 of 6 | +0.004 |
| Hourly wind (`rim_hwind`) | none | none | no | 4 of 6 | +0.003 |
| Rothermel, daily wind (`rim_ros`) | none | none | no | 3 of 6 | +0.001 |
| Rothermel, hourly wind and moisture (`rim_ros_hm`) | none | Pier | no | 2 of 6 | -0.000 |

**From the whole perimeter.**

| Fire | barrier | Daily wind | Hourly wind |
|---|---|---|---|
| Bear | 0.811 | 0.803 -0.008 (0.805) | 0.798 -0.013 (0.799) |
| Brattain | 0.556 | 0.585 +0.029 (0.538) | 0.558 +0.002 (0.515) |
| Buck | 0.621 | 0.664 +0.043 (0.659) | 0.643 +0.023 (0.652) |
| Chimney (not pre-fire) | 0.531 | 0.484 -0.046 (0.487) | 0.482 -0.049 (0.503) |
| Ferguson* | 0.627 | 0.654 +0.026 (0.652) | 0.642 +0.014 (0.642) |
| Pier* | 0.624 | 0.639 +0.015 (0.639) | 0.641 +0.016 (0.640) |

Wind helps a ring from the whole perimeter a little more (it pulls
some of the ring off the dead flanks), on either clock, and every one
of these is still far below `rim`.

**Growth IoU, from the edge that moved.**

| Fire | rim | Daily wind | Hourly wind | Rothermel, daily wind | Rothermel, hourly wind and moisture |
|---|---|---|---|---|---|
| Bear | 0.331 | 0.310 -0.022 (0.312) | 0.306 -0.026 (0.304) | 0.297 -0.035 (0.297) | 0.296 -0.036 (0.295) |
| Brattain | 0.296 | 0.305 +0.009 (0.278) | 0.282 -0.014 (0.262) | 0.291 -0.006 (0.287) | 0.278 -0.019 (0.271) |
| Buck | 0.290 | 0.278 -0.012 (0.278) | 0.268 -0.022 (0.264) | 0.258 -0.032 (0.257) | 0.254 -0.036 (0.251) |
| Chimney (not pre-fire) | 0.339 | 0.323 -0.016 (0.322) | 0.320 -0.019 (0.331) | 0.349 +0.010 (0.349) | 0.327 -0.012 (0.328) |
| Ferguson* | 0.335 | 0.346 +0.011 (0.346) | 0.342 +0.007 (0.340) | 0.313 -0.022 (0.313) | 0.306 -0.030 (0.304) |
| Pier* | 0.325 | 0.328 +0.003 (0.331) | 0.326 +0.001 (0.324) | 0.275 -0.050 (0.275) | 0.255 -0.069 (0.258) |

**Added after the run: does growth point down the wind at all?**
E57's count, repeated with the wind read later
(`diag_r9_growth_vs_wind.py`; its old-clock columns are checked equal
to E57's). Per window with at least 200 new cells, the cosine between
the net direction of new fire and the wind: 1 is straight downwind, 0
across, −1 upwind; weighted by new cells and one-sidedness; in
brackets, windows within 45 degrees.

| Fire | Windows | HRRR day wind, old clock | HRRR, +24 h | HRRR, +34 h | HRRR, +48 h | HRRR, afternoon of the burning day | Daily wind, old clock | Daily wind, next day's | Daily wind, two days on |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 14 | -0.24 (2/14) | -0.25 (1/14) | -0.09 (3/14) | -0.08 (4/14) | -0.14 (4/14) | -0.03 (3/14) | -0.21 (1/14) | +0.03 (4/14) |
| Brattain | 11 | -0.07 (1/11) | -0.11 (2/11) | +0.19 (2/11) | +0.37 (3/11) | +0.23 (3/11) | +0.36 (3/11) | +0.54 (4/11) | +0.57 (4/11) |
| Buck | 27 | -0.17 (4/27) | +0.02 (6/27) | +0.06 (6/27) | -0.00 (7/27) | +0.14 (9/27) | +0.14 (7/27) | +0.14 (11/27) | +0.19 (9/27) |
| Chimney (not pre-fire) | 15 | +0.03 (1/15) | -0.12 (2/15) | -0.12 (2/15) | -0.16 (2/15) | +0.05 (2/15) | -0.11 (1/15) | -0.13 (2/15) | -0.13 (1/14) |
| Ferguson* | 26 | +0.71 (15/26) | +0.63 (14/26) | +0.54 (14/26) | +0.52 (13/26) | +0.55 (14/26) | +0.59 (9/26) | +0.58 (9/26) | +0.53 (8/26) |
| Pier* | 22 | -0.02 (6/22) | +0.21 (7/22) | +0.22 (7/22) | +0.20 (6/22) | +0.06 (6/22) | +0.04 (2/22) | +0.18 (3/22) | +0.11 (7/22) |

Ferguson's growth follows the wind at every shift, which says its wind
is steady from day to day, not that the clock is right. Brattain and
Pier improve with the clock (Brattain from −0.07 to +0.19…+0.37 on
the hourly wind and from +0.36 to +0.54 on the daily). Bear, Buck and
Chimney are at or below zero on every clock: their fires do not move
with the wind over their box.

**And what is a ring missing?** Also added after the run, from masks
alone (`diag_r9_rim_survival.py`):

| Fire | Windows with growth | Lit rim with new fire within 375 m next day | Rest of the edge, the same | Lit rim as a share of the edge | Next day's growth within 375 m of the lit rim | within 375 m of the rest of the edge only | further than 375 m from any edge |
|---|---|---|---|---|---|---|---|
| Bear | 22 | 90% | 18% | 29% | 68% | 1% | 31% |
| Brattain | 21 | 77% | 3% | 17% | 33% | 0% | 67% |
| Buck | 29 | 83% | 22% | 14% | 69% | 4% | 26% |
| Chimney (not pre-fire) | 15 | 83% | 3% | 35% | 35% | 0% | 65% |
| Ferguson* | 29 | 91% | 8% | 33% | 52% | 0% | 47% |
| Pier* | 30 | 90% | 10% | 22% | 61% | 1% | 38% |

The lit rim rarely goes out. What the even ring cannot do is reach:
a quarter to two thirds of a day's new fire is more than 375 m past
any edge. Wind was the candidate for saying where those deep runs go.
On these fires, at this resolution, it does not.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | `rim_hwind` higher than on the old clock on at least four of six fires | held, barely (four: +0.001, +0.032, +0.001, +0.003; Buck −0.003, Chimney −0.016) |
| 2 | `rim_wind` likewise | held, barely (four of six; only Brattain by more than 0.01) |
| 3 | No rung passes the gate | held |
| 4 | `rim_hwind` at or above `rim` on at least four of six fires | **failed**: two (Ferguson, Pier), down from three on the old clock |
| 5 | From the whole perimeter `hwind` stays below `rim` on all six | held |

Predictions 1 and 2 held in the letter only. I expected the right day
to help the wind rungs visibly. It does on one fire.

**Questions this raises, and what would answer them.**

1. *The weather tracks the amount of growth once the clock is right
   (E67). Why not its direction?* A box mean can say "today is a
   windy, dry day" and still not say which way the fire runs, because
   in this terrain the wind at the fire is steered by canyons and
   ridges that a 3 km grid averages away, and because fire on a slope
   runs uphill whatever the wind. E57 found new fire lying uphill of
   the perimeter more than a ring's on three fires. *Follow-up:* slope
   on the ladder with its strength learned per fire (Round 8's open
   item, untouched by the clock: slope rungs helped Brattain and
   Chimney and hurt Bear at a fixed strength).
2. *Is the wind rung's shape the limit, not the wind?* The rungs
   stretch the ring into Anderson's ellipse for the wind speed. At box
   means of 1–4 m/s that is a mild stretch. A wind that is right in
   direction and three times too gentle would show as a small gain
   everywhere; what we see is no gain on four fires and no alignment
   on three. So not mainly.
3. *Does the model's own wind matter more than the ladder's?* E69
   (running): the default forecast mode with its wind moved a day.
4. *What about wind where the fire is, not over the box?* The hourly
   rung already uses the 3 km field per cell (E56's `ros_hm_cell` and
   this run's hourly rungs). Finer needs a downscaled wind, which E26
   tried on the old clock and found worth 0.01. *Not followed up until
   something else points at it.*

**What this means.**

- No wind goes into the no-model forecaster or the model on this
  evidence. E54's, E56's and E60's verdicts on wind now stand on the
  right clock, with Brattain noted as the fire where the daily wind
  helps slightly.
- The clock finding still matters for the *amount* (E67) and for any
  later work with weather; the knobs stay, and runners that use
  weather name their shift.
- What is left of "where" is depth along the lit rim, and neither the
  fire's history (E64) nor the wind (here) predicts it.

**Published results beside ours.** These are area-matched rings scored
on new fire, not forecasts scored on the whole burned mask, so no
published row is on the same metric
(`validation/external_benchmarks.json`); E63 and E66 carry the
like-for-like block for this round. Context: FireGraphNet reports
PR-AUC 0.071 on new growth at 12 h against a ring-distance null's
0.037 on held-out fires.

**Disclosures.** No shifted score was seen before the predictions; the
pre-flight (Bear, a separate build) checked only which rungs change.
The two "added after the run" tables are descriptive and not gated.
The daily wind is moved by whole days (24 h) and the hourly by 34 h,
so the two are not over exactly the same hours. Rothermel's moisture
scenario is fixed (D2L2), as in E60.

**Provenance.** `binary_git 019e42f` on all six reports, clean tree at
batch start; 6 runs, one at a time, 885 s.
