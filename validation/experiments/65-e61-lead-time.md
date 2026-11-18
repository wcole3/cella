# E61 — how far ahead does the rebuilt forecast hold? · FINDING — the model's edge over a plain ring is gone by the third day, and Bear fails the gate at every lead; a ring grown from the rim that moved holds for three days; the model's main fault is how much it burns

_Round 8 (2026-11-18) · 32 members, seeds 0–4, the default forecast mode (`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`) with `SMC_LEAD=3` · six fires, `prefire_lf2016` variant · 30 runs · runner `exp_r8_e61.py` (`--table` rebuilds every table) · results `exp61_lead_time.json`, raw reports in `exp61_lead_time/` · pre-registered TEST_PLAN v2.14 · ticket DS-031 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E59 found that the model, restarted each day from the
last mapped perimeter with only the moving part of the edge alight,
places the next day's fire better than a plain ring on five fires of
six. Here every one of those forecasts is also read two and three days
after it was issued, with no new perimeter in between. The model's
lead over the plain ring shrinks each day: on the five fires with a
pre-fire map it is more than 0.05 ahead on four at one day, three at
two days and two at three days. Bear is more than 0.05 *behind* the
plain ring at every lead, so the pre-registered gate fails at all
three, including one day, which I had predicted would pass. The ring
grown from the rim that moved (no model, handed the area) barely
weakens: 0.67–0.87 at one day, 0.60–0.86 at three, and it is ahead of
the model at every fire and lead. In the real fire the flanks that
were dead when a forecast was issued stay dead for three days. What
costs the model most is the amount of fire: it burns 1.0 to 3.5 times
the real growth, and "the same growth as yesterday" guesses a day's
amount better than the model does on all six fires.

**Question.** Does the one-day result survive two and three days
without a new perimeter, and do dead flanks stay dead that long, in
the model and in the real fire?

**What we ran.** E59's `fresh_recent` runs again, 30 of them, with one
addition. After each observation is scored, and before the ensemble
learns from it, a copy of the ensemble is stepped on through the next
two days with no perimeter shown to it. So each forecast is read one,
two and three observations (days) after it was issued. The run itself
is unchanged: the runner checked that lead 1 reproduces E59's 30 rows
and E60's `barrier` and `rim` rungs exactly before printing anything.

Every forecast is scored on all the fire that burned since it was
issued. Beside the model, grown from the same perimeter:

| Row | What it is |
|---|---|
| Plain ring | a ring round the whole issuing perimeter, handed the observed area at the scored time (E54's `barrier` rung) |
| Rim ring | the same, grown only from the part of the rim that moved in the day before the forecast (E60's `rim` rung) |
| Model, handed the area | the model's forecast trimmed or padded to the observed area |
| No growth | the issuing perimeter, unchanged |

Three things to keep in mind. The rings are told how much fire there will be; the model
predicts its own. The wind a forecast runs on is the reanalysis wind
for the days being forecast, as in every earlier run, so these are
perfect-weather forecasts. Chimney's fuel map is not pre-fire, so it
is shown and not counted.

**Result, placement.** Tolerant F1 (375 m) on fire since the forecast
was issued, pooled over forecasts. Model: mean ± sd over five seeds.

| Fire | Lead | Forecasts | Plain ring | Rim ring | Model | Model, handed the area | Model − plain ring | Model − rim ring | Handed the area − rim ring |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 22 | 0.811 | 0.869 | 0.741 ± 0.003 | 0.788 ± 0.002 | -0.070 | -0.128 | -0.081 |
| Bear | 2 | 21 | 0.795 | 0.846 | 0.648 ± 0.010 | 0.754 ± 0.004 | -0.148 | -0.198 | -0.092 |
| Bear | 3 | 20 | 0.785 | 0.831 | 0.617 ± 0.022 | 0.751 ± 0.006 | -0.168 | -0.214 | -0.080 |
| Brattain | 1 | 21 | 0.556 | 0.666 | 0.637 ± 0.001 | 0.666 ± 0.002 | +0.081 | -0.029 | +0.000 |
| Brattain | 2 | 20 | 0.536 | 0.621 | 0.550 ± 0.002 | 0.610 ± 0.005 | +0.013 | -0.071 | -0.010 |
| Brattain | 3 | 19 | 0.545 | 0.608 | 0.517 ± 0.004 | 0.589 ± 0.004 | -0.028 | -0.091 | -0.019 |
| Buck | 1 | 29 | 0.621 | 0.858 | 0.740 ± 0.010 | 0.818 ± 0.003 | +0.119 | -0.119 | -0.040 |
| Buck | 2 | 28 | 0.629 | 0.866 | 0.726 ± 0.012 | 0.814 ± 0.003 | +0.097 | -0.140 | -0.052 |
| Buck | 3 | 27 | 0.658 | 0.861 | 0.703 ± 0.020 | 0.821 ± 0.006 | +0.045 | -0.158 | -0.040 |
| Chimney (not pre-fire) | 1 | 15 | 0.531 | 0.699 | 0.691 ± 0.004 | 0.730 ± 0.004 | +0.161 | -0.007 | +0.031 |
| Chimney (not pre-fire) | 2 | 14 | 0.487 | 0.642 | 0.619 ± 0.004 | 0.695 ± 0.006 | +0.132 | -0.023 | +0.053 |
| Chimney (not pre-fire) | 3 | 13 | 0.461 | 0.600 | 0.585 ± 0.007 | 0.673 ± 0.008 | +0.123 | -0.015 | +0.073 |
| Ferguson* | 1 | 29 | 0.627 | 0.783 | 0.756 ± 0.002 | 0.780 ± 0.001 | +0.129 | -0.027 | -0.004 |
| Ferguson* | 2 | 28 | 0.592 | 0.734 | 0.696 ± 0.003 | 0.739 ± 0.001 | +0.104 | -0.038 | +0.004 |
| Ferguson* | 3 | 27 | 0.572 | 0.707 | 0.679 ± 0.003 | 0.728 ± 0.001 | +0.108 | -0.028 | +0.021 |
| Pier* | 1 | 30 | 0.624 | 0.810 | 0.782 ± 0.003 | 0.792 ± 0.002 | +0.158 | -0.028 | -0.018 |
| Pier* | 2 | 29 | 0.616 | 0.788 | 0.728 ± 0.002 | 0.744 ± 0.002 | +0.112 | -0.060 | -0.044 |
| Pier* | 3 | 28 | 0.608 | 0.771 | 0.693 ± 0.007 | 0.711 ± 0.003 | +0.084 | -0.079 | -0.060 |

The model's lead over the plain ring falls with every day on Bear,
Brattain, Buck and Pier, and holds on Ferguson and Chimney. Averaged
over the five pre-fire fires the difference is +0.083 at one day,
+0.036 at two and +0.008 at three (an average I took after the run).
The rim ring is ahead of the model in all 18 cells, by 0.01–0.13 at
one day and 0.02–0.21 at three.

**Result, the gate.** As registered: more than 0.05 above the plain
ring on at least three of the five pre-fire fires, more than 0.05
below it on none.

| Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |
|---|---|---|---|
| 1 | Brattain, Buck, Ferguson, Pier | Bear | no |
| 2 | Buck, Ferguson, Pier | Bear | no |
| 3 | Ferguson, Pier | Bear | no |

On exact cells (growth IoU) the picture is the same with smaller
numbers, except that Buck ties the plain ring at every lead:

| Fire | Lead | Forecasts | Plain ring | Rim ring | Model | Model, handed the area | Model − plain ring | Model − rim ring | Handed the area − rim ring |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 22 | 0.283 | 0.331 | 0.222 ± 0.002 | 0.226 ± 0.002 | -0.061 | -0.109 | -0.106 |
| Bear | 2 | 21 | 0.327 | 0.372 | 0.237 ± 0.008 | 0.278 ± 0.004 | -0.090 | -0.135 | -0.094 |
| Bear | 3 | 20 | 0.362 | 0.402 | 0.251 ± 0.014 | 0.319 ± 0.006 | -0.111 | -0.151 | -0.082 |
| Brattain | 1 | 21 | 0.229 | 0.296 | 0.270 ± 0.003 | 0.303 ± 0.001 | +0.041 | -0.026 | +0.007 |
| Brattain | 2 | 20 | 0.255 | 0.311 | 0.258 ± 0.003 | 0.301 ± 0.003 | +0.004 | -0.053 | -0.010 |
| Brattain | 3 | 19 | 0.278 | 0.322 | 0.252 ± 0.004 | 0.303 ± 0.003 | -0.026 | -0.070 | -0.019 |
| Buck | 1 | 29 | 0.171 | 0.290 | 0.164 ± 0.003 | 0.218 ± 0.003 | -0.007 | -0.126 | -0.072 |
| Buck | 2 | 28 | 0.199 | 0.333 | 0.201 ± 0.006 | 0.258 ± 0.004 | +0.003 | -0.131 | -0.075 |
| Buck | 3 | 27 | 0.221 | 0.355 | 0.223 ± 0.011 | 0.296 ± 0.007 | +0.002 | -0.132 | -0.060 |
| Chimney (not pre-fire) | 1 | 15 | 0.216 | 0.339 | 0.308 ± 0.007 | 0.356 ± 0.004 | +0.091 | -0.032 | +0.017 |
| Chimney (not pre-fire) | 2 | 14 | 0.226 | 0.341 | 0.317 ± 0.003 | 0.379 ± 0.005 | +0.090 | -0.025 | +0.038 |
| Chimney (not pre-fire) | 3 | 13 | 0.226 | 0.330 | 0.311 ± 0.008 | 0.385 ± 0.006 | +0.085 | -0.019 | +0.055 |
| Ferguson* | 1 | 29 | 0.236 | 0.335 | 0.298 ± 0.002 | 0.306 ± 0.001 | +0.062 | -0.038 | -0.029 |
| Ferguson* | 2 | 28 | 0.252 | 0.359 | 0.321 ± 0.002 | 0.347 ± 0.001 | +0.070 | -0.037 | -0.012 |
| Ferguson* | 3 | 27 | 0.264 | 0.376 | 0.342 ± 0.002 | 0.377 ± 0.000 | +0.078 | -0.034 | +0.000 |
| Pier* | 1 | 30 | 0.210 | 0.325 | 0.261 ± 0.002 | 0.268 ± 0.002 | +0.051 | -0.064 | -0.057 |
| Pier* | 2 | 29 | 0.248 | 0.364 | 0.301 ± 0.002 | 0.299 ± 0.002 | +0.053 | -0.063 | -0.065 |
| Pier* | 3 | 28 | 0.265 | 0.384 | 0.319 ± 0.006 | 0.312 ± 0.004 | +0.054 | -0.065 | -0.072 |

**Result, how much fire.** The model's new fire over the real new
fire, summed over all forecasts, and the two halves of the tolerant
score. This table and the next were added after the run from the same
reports; nothing was gated on them.

| Fire | Lead | Model growth / observed growth | Precision within 375 m | Recall within 375 m |
|---|---|---|---|---|
| Bear | 1 | 2.500 ± 0.094 | 0.644 ± 0.004 | 0.873 ± 0.005 |
| Bear | 2 | 2.622 ± 0.167 | 0.511 ± 0.013 | 0.884 ± 0.011 |
| Bear | 3 | 2.473 ± 0.285 | 0.478 ± 0.031 | 0.872 ± 0.015 |
| Brattain | 1 | 1.099 ± 0.050 | 0.616 ± 0.009 | 0.659 ± 0.011 |
| Brattain | 2 | 1.202 ± 0.061 | 0.500 ± 0.009 | 0.612 ± 0.016 |
| Brattain | 3 | 1.149 ± 0.072 | 0.474 ± 0.010 | 0.569 ± 0.020 |
| Buck | 1 | 3.547 ± 0.116 | 0.641 ± 0.015 | 0.875 ± 0.003 |
| Buck | 2 | 3.401 ± 0.169 | 0.599 ± 0.018 | 0.924 ± 0.007 |
| Buck | 3 | 3.158 ± 0.258 | 0.567 ± 0.027 | 0.927 ± 0.013 |
| Chimney (not pre-fire) | 1 | 1.006 ± 0.056 | 0.738 ± 0.012 | 0.650 ± 0.010 |
| Chimney (not pre-fire) | 2 | 1.072 ± 0.065 | 0.627 ± 0.017 | 0.611 ± 0.013 |
| Chimney (not pre-fire) | 3 | 0.958 ± 0.075 | 0.616 ± 0.017 | 0.557 ± 0.020 |
| Ferguson* | 1 | 1.424 ± 0.038 | 0.757 ± 0.005 | 0.755 ± 0.003 |
| Ferguson* | 2 | 1.366 ± 0.055 | 0.661 ± 0.009 | 0.734 ± 0.007 |
| Ferguson* | 3 | 1.203 ± 0.075 | 0.651 ± 0.015 | 0.711 ± 0.014 |
| Pier* | 1 | 1.919 ± 0.086 | 0.745 ± 0.008 | 0.823 ± 0.007 |
| Pier* | 2 | 1.846 ± 0.103 | 0.647 ± 0.009 | 0.833 ± 0.009 |
| Pier* | 3 | 1.682 ± 0.137 | 0.611 ± 0.016 | 0.801 ± 0.014 |

On Bear, Buck and Pier the model burns two to three and a half times
the real growth. Recall holds with lead on those three (the real new
fire is still covered) while precision falls on all six: more of the
model's new fire is somewhere the real fire did not go. On Brattain
and Chimney the total is right, and both halves fall together.

A total can be right while each day is wrong. Day by day:

| Fire | Growth, lead 1 | Growth, lead 2 | Growth, lead 3 | Area, lead 1 | Area, lead 2 | Area, lead 3 |
|---|---|---|---|---|---|---|
| Bear | 1.432 ± 0.036 | 1.664 ± 0.067 | 1.674 ± 0.117 | 0.126 ± 0.006 | 0.209 ± 0.015 | 0.246 ± 0.031 |
| Brattain | 1.717 ± 0.031 | 1.759 ± 0.047 | 1.666 ± 0.064 | 0.078 ± 0.002 | 0.115 ± 0.002 | 0.144 ± 0.004 |
| Buck | 1.696 ± 0.029 | 1.481 ± 0.051 | 1.283 ± 0.069 | 0.115 ± 0.004 | 0.190 ± 0.010 | 0.228 ± 0.018 |
| Chimney (not pre-fire) | 0.704 ± 0.024 | 0.783 ± 0.019 | 0.733 ± 0.017 | 0.099 ± 0.006 | 0.177 ± 0.009 | 0.218 ± 0.012 |
| Ferguson* | 1.051 ± 0.026 | 0.925 ± 0.037 | 0.775 ± 0.029 | 0.102 ± 0.004 | 0.138 ± 0.008 | 0.138 ± 0.010 |
| Pier* | 1.248 ± 0.041 | 1.015 ± 0.047 | 0.832 ± 0.070 | 0.047 ± 0.004 | 0.072 ± 0.008 | 0.078 ± 0.013 |

The left three columns are the typical error in one forecast's growth:
1.0 is a factor of 2.7, 1.7 a factor of 5.5. It is large at every lead
and does not grow with lead (it shrinks on four fires, probably
because a three-day sum is smoother than one day). The right three are the
whole burned area, which is what E59 reported; it does grow with lead,
because three days of growth are a bigger share of the fire than one.

How good is a factor of 3 to 5? The simplest guess at today's growth
is yesterday's:

| Fire | Days | Model | Same as yesterday |
|---|---|---|---|
| Bear | 21 | 1.458 ± 0.038 | 0.486 |
| Brattain | 20 | 1.753 ± 0.031 | 0.679 |
| Buck | 28 | 1.742 ± 0.031 | 0.674 |
| Chimney (not pre-fire) | 14 | 0.706 ± 0.025 | 0.601 |
| Ferguson* | 28 | 1.023 ± 0.026 | 0.543 |
| Pier* | 29 | 1.267 ± 0.042 | 0.508 |

"The same as yesterday" is off by a factor of 1.6–2.0. The model is
worse on every fire, by a little on Chimney and by a lot on the rest.
The model's growth does rise and fall on the right days (its rank
correlation with the real growth is 0.55–0.94, about the same as
yesterday's growth has; worked out once from the same reports, not
printed by the runner), so it is the size of the swings it gets
wrong: too much on quiet days, too little on big ones.

**Result, which flank.** Of the growth since a forecast was issued,
the share that lies nearer the rim that moved than the rest of the
issuing perimeter's edge.

| Fire | Lead | Observed fire | Plain ring | Model |
|---|---|---|---|---|
| Bear | 1 | 0.953 | 0.769 | 0.874 ± 0.007 |
| Bear | 2 | 0.962 | 0.797 | 0.801 ± 0.017 |
| Bear | 3 | 0.965 | 0.819 | 0.786 ± 0.024 |
| Brattain | 1 | 0.997 | 0.693 | 0.878 ± 0.003 |
| Brattain | 2 | 0.998 | 0.735 | 0.835 ± 0.002 |
| Brattain | 3 | 0.998 | 0.772 | 0.828 ± 0.006 |
| Buck | 1 | 0.822 | 0.517 | 0.792 ± 0.009 |
| Buck | 2 | 0.805 | 0.508 | 0.779 ± 0.012 |
| Buck | 3 | 0.793 | 0.505 | 0.793 ± 0.015 |
| Chimney (not pre-fire) | 1 | 0.997 | 0.582 | 0.945 ± 0.002 |
| Chimney (not pre-fire) | 2 | 0.994 | 0.584 | 0.914 ± 0.005 |
| Chimney (not pre-fire) | 3 | 0.975 | 0.595 | 0.908 ± 0.009 |
| Ferguson* | 1 | 0.974 | 0.626 | 0.926 ± 0.002 |
| Ferguson* | 2 | 0.975 | 0.630 | 0.893 ± 0.004 |
| Ferguson* | 3 | 0.969 | 0.629 | 0.885 ± 0.007 |
| Pier* | 1 | 0.941 | 0.595 | 0.876 ± 0.004 |
| Pier* | 2 | 0.940 | 0.613 | 0.838 ± 0.007 |
| Pier* | 3 | 0.931 | 0.625 | 0.821 ± 0.015 |

In the real fire that share is 0.82–1.00 at one day and 0.79–1.00 at
three. It falls by 0.005–0.03 on four fires, is flat on Brattain and
rises on Bear: over three days almost no growth comes off the edge that
was dead when the forecast was issued. The plain ring puts 0.51–0.82
there. The model starts at 0.79–0.95 and loses 0.04–0.09 by day three
on five fires (Buck is flat): its fire works round onto flanks that
stay dead in the real one.

**Result, cumulative IoU.** Every row here is averaged over the same
forecasts, including the one issued at the ignition. E59's "lagged
persistence" column left that one out, which is why it read higher
(0.902 on Bear against 0.882 here).

| Fire | Lead | No growth since the forecast | Plain ring | Rim ring | Model | Model, handed the area |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.882 | 0.896 | 0.901 | 0.836 ± 0.003 | 0.874 ± 0.002 |
| Bear | 2 | 0.808 | 0.850 | 0.858 | 0.760 ± 0.008 | 0.833 ± 0.003 |
| Bear | 3 | 0.754 | 0.824 | 0.834 | 0.712 ± 0.017 | 0.809 ± 0.005 |
| Brattain | 1 | 0.852 | 0.866 | 0.875 | 0.866 ± 0.001 | 0.874 ± 0.001 |
| Brattain | 2 | 0.787 | 0.822 | 0.834 | 0.805 ± 0.001 | 0.828 ± 0.001 |
| Brattain | 3 | 0.745 | 0.800 | 0.813 | 0.770 ± 0.001 | 0.804 ± 0.002 |
| Buck | 1 | 0.941 | 0.933 | 0.943 | 0.869 ± 0.002 | 0.928 ± 0.003 |
| Buck | 2 | 0.905 | 0.896 | 0.916 | 0.811 ± 0.006 | 0.898 ± 0.003 |
| Buck | 3 | 0.875 | 0.869 | 0.895 | 0.782 ± 0.011 | 0.878 ± 0.002 |
| Chimney (not pre-fire) | 1 | 0.845 | 0.845 | 0.871 | 0.855 ± 0.003 | 0.875 ± 0.001 |
| Chimney (not pre-fire) | 2 | 0.748 | 0.762 | 0.801 | 0.777 ± 0.005 | 0.816 ± 0.002 |
| Chimney (not pre-fire) | 3 | 0.662 | 0.689 | 0.735 | 0.718 ± 0.005 | 0.759 ± 0.002 |
| Ferguson* | 1 | 0.888 | 0.893 | 0.905 | 0.882 ± 0.001 | 0.901 ± 0.000 |
| Ferguson* | 2 | 0.832 | 0.842 | 0.865 | 0.833 ± 0.003 | 0.861 ± 0.001 |
| Ferguson* | 3 | 0.783 | 0.802 | 0.833 | 0.804 ± 0.004 | 0.831 ± 0.001 |
| Pier* | 1 | 0.943 | 0.937 | 0.947 | 0.922 ± 0.002 | 0.940 ± 0.001 |
| Pier* | 2 | 0.904 | 0.904 | 0.921 | 0.888 ± 0.003 | 0.910 ± 0.001 |
| Pier* | 3 | 0.874 | 0.880 | 0.903 | 0.868 ± 0.006 | 0.888 ± 0.001 |

At one day "no growth" beats the model on four fires, as in every
round. At three days it no longer does on Brattain, Chimney and
Ferguson, and the rim ring beats it on all six: with more fire to
place, the cumulative score begins to tell forecasters apart.

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Lead 1 passes the gate, "as E59 found" | **Failed, and it was my error.** Above the plain ring by more than 0.05 on four of five, but Bear is 0.070 below, and the gate allows none. E59 never applied this gate; its own table already showed Bear at 0.741 against 0.811. I did not check before writing the prediction |
| 2 | Lead 3 fails: more than 0.05 above on at most two pre-fire fires | **Held.** Two (Ferguson +0.108, Pier +0.084); Buck is +0.045 |
| 3 | Rim ring above the plain ring at lead 3 on at least five of six, by less than at lead 1 on at least four | **Held.** All six, by 0.05–0.20 (0.06–0.24 at lead 1); smaller on all six |
| 4 | The model's growth error is larger at lead 3 than at lead 1 on all six | **Failed.** Larger on two (Bear, Chimney), smaller on four. The error is large from the first day and does not build |
| 5 | Handed the area, the model at lead 3 is within 0.05 of the rim ring on at least four, above it by 0.05 on none | **Failed.** Within 0.05 on three (Brattain, Buck, Ferguson). Chimney is 0.073 above; Bear and Pier are 0.080 and 0.060 below |
| 6 | The real fire's share of growth nearer the moving rim falls from lead 1 to lead 3 on at least four of six, and at lead 3 is above the plain ring's on all six | **Held, barely.** Falls on four, by 0.005–0.03; above the plain ring's on all six by 0.15–0.38 |
| 7 | The model's share falls from lead 1 to lead 3 on all six, and at lead 3 is below the real fire's on at least five | **Half.** Falls on five (Buck flat, +0.001). Below the real fire's on five (Buck level) |

**What it means.**

- **The rebuilt model is a one-day forecaster at best, and not on
  Bear.** By the third day its placement is level with a ring round
  the whole old perimeter on the fires with a pre-fire map. Under the
  gate as written it does not pass even at one day. E59's sentence
  "beats the plain ring on five fires of six" is true and stays; the
  gate's "below on none" clause is stricter and Bear trips it.
- **Knowing which flank is alive is good for three days.** The rim
  ring loses at most 0.10 of tolerant F1 from day one to day three
  (nothing on Buck) and keeps most of its margin over the plain ring. The pre-registered
  worry that flanks wake up, so that no forecaster started from the
  moving rim could place a three-day fire, is not what these six
  fires do.
- **The model's main fault is how much, not where.** At three days the
  gap to the rim ring splits into two parts. Giving the model the
  right area closes 0.05–0.13 of it on five fires (0.02 on Pier). What
  is left, shape, is −0.08 to +0.07: behind the ring on Bear, Pier and
  Buck, level on Brattain, ahead on Ferguson (+0.02) and Chimney
  (+0.07). On Chimney and Ferguson the handed-area model pulls ahead
  of the rim ring as the lead grows, the first sign of the spread
  rule adding something a ring does not have. Chimney's fuel map is
  not pre-fire, so only Ferguson's +0.02 counts, and it is small.
- **The amount is wrong in a specific way.** The model grows too much
  on quiet days and too little on big ones, and on Bear, Buck and Pier
  too much overall. A forecaster that says "the same as yesterday"
  does better. That is a low bar the model does not clear.
- **The model's fire does creep onto dead flanks**, losing 0.04–0.09
  of its live-rim share in three days where the real fire loses
  0.00–0.03. This is the smaller effect: it is the shape term above.
- **A correction to E59.** Its "how much" table was headed
  |ln(predicted growth / observed growth)| and read as "the day's
  growth within 5–13 %". The column is the whole burned area, not the
  day's growth (the runner's own label said "area ratio"; the
  write-up's did not). The whole area one day ahead is within 5–13 %.
  The day's growth is off by a typical factor of 2 to 5.5. E59's
  write-up, the round report and ANALYSIS are corrected.

**Consequences, as pre-registered.** Lead 3 fails, so the rebuilt
forecast is not shown to be usable when perimeters come every few
days. The registered reading had two branches. "It fails on area while
shape holds, so growth-day prediction (DS-014) is the lever": the
amount is the larger term, though prediction 4, which was meant to
detect it, was the wrong test (the error does not build with lead; it
is there on day one). "Shape fails, so a rule for which parts of the
edge go out is the lever (DS-015, DS-016)": true on Bear and Pier,
false on Chimney and Ferguson. Both levers are real; amount first.

**What this suggests next, none of it built.** The default forecast
mode is a baseline, not a path (TEST_PLAN rule 9), and two of these do
not use the model at all.

1. A forecaster with no model: the rim ring given a *forecast* area
   (yesterday's growth, or the mean of the last two days) instead of
   the observed one. Every ring so far has been handed the true area,
   so no row on the board is a real forecast except the model's. This
   is the fair null, and on these numbers it may be the best
   forecaster we have.
2. The amount of growth as its own problem: yesterday's growth plus
   weather (wind, humidity, the fire-weather index), fitted across
   fires and judged on Ferguson and Pier. That is DS-014 with the
   target now known.
3. In the model: why it over-burns Bear, Buck and Pier by 2–3.5 times
   one day after a clean restart. E59 found the filter settles on a
   higher ignition probability and longer burn time once only the live
   rim is lit; those are learned against a cumulative score that
   cannot see growth.

**Verdict.** Finding. The model's placement lead over a plain ring
does not last three days and fails the gate at every lead because of
Bear. The moving rim stays the right starting line for three days.
The amount of growth is the model's weakest part.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, rebuilt from the last perimeter, one day ahead | Ours, same, two days ahead | Ours, same, three days ahead | Rim ring, three days ahead (no model, handed the observed area) | No growth for three days (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|---|
| Bear | 0.836 | 0.760 | 0.712 | 0.834 | 0.754 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.805 | 0.770 | 0.813 | 0.745 | 0.69 | — |
| Buck | 0.869 | 0.811 | 0.782 | 0.895 | 0.875 | 0.61 | — |
| Chimney | 0.855 | 0.777 | 0.718 | 0.735 | 0.662 | 0.66 | — |
| Ferguson* | 0.882 | 0.833 | 0.804 | 0.833 | 0.783 | 0.52 | — |
| Pier* | 0.922 | 0.888 | 0.868 | 0.903 | 0.874 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-
out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance
null's 0.037.

How to read it. The published neural-CA figure is a mean over 20 days
of which the last ten are forecast with nothing new seen, so a
three-day lead is still the easier task; E62 scores our model under
that paper's own protocol. Note the fifth column: doing nothing for
three days scores above the published 20-day mean on all six fires.
Cumulative IoU is mostly a measure of how long ago the forecaster last
saw the fire, which is why this experiment is judged on new fire.

**Disclosures.** The pre-flight run (Brattain, seed 0) was seen before
the predictions were written; its numbers are in TEST_PLAN v2.14 and
match this run's Brattain row. Two tables (model growth over observed
growth with precision and recall; the day's amount against "the same
as yesterday") and the five-fire average were added after the run.
Forecast-day weather is the reanalysis, not a weather forecast.

**Provenance.** `binary_git fe221a6` on all 30 reports, clean tree; 30
runs, 2 workers, 4,325 s.
