# E63 — the rings as forecasters · FINDING — a ring with no model in it, grown from the rim that moved to "the same growth as yesterday", ties the model on three fires, beats it on Bear, and loses to it only on the fire whose fuel map carries the scar; the gate I set for it fails at every lead

_Round 9 (2026-11-18) · deterministic, no ensemble: `nulls` mode with `SMC_LEAD=3`, `SMC_AREA_DAMPING=0.85` · six fires, `prefire_lf2016` variant · 6 runs · runner `exp_r9_e63.py` (`--table` rebuilds every table) · results `exp63_ring_forecaster.json`, raw reports in `exp63_ring_forecaster/` · the model beside it is E61's 30 runs, read from disk · pre-registered TEST_PLAN v3.0 · ticket DS-032 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Every ring scored before this was handed the observed
area, which is not a forecast. Here the ring grown from the rim that
moved gets its area from the fire itself: yesterday's growth rate,
carried forward. Scored one, two and three days ahead exactly as E61
scored the model, this no-model forecaster is within 0.03 tolerant F1
of the model on Brattain, Ferguson and Pier at every lead, 0.08–0.14
ahead on Bear, level on Buck (0.08–0.10 ahead once the forecast issued
at the ignition, where a ring has nothing to carry, is set aside), and
0.06–0.07 behind on Chimney, the one fire whose fuel map was drawn
after it burned. The gate I registered (more than 0.05 ahead of the
model on three of the five pre-fire fires) fails at all three leads: I
predicted it would pass at three days and it does not. So the ring
does not replace the model's benchmark by that rule. What it does show
is that 30 ensemble runs a fire buy nothing that "the rim that moved,
the same amount as yesterday" does not give for free. On cumulative
IoU the ring is ahead of the model on four fires of six at one day,
and on Bear, Buck, Ferguson and Pier so is doing nothing at all.

**Question.** Given an area forecast made from the fire's own growth,
is a ring a better forecaster than the model?

**What we ran.** A forecast is issued at every observation from the
observed perimeter and scored at each of the next three observations
on everything that burned since it was issued (`lead.rs`, the windows
and scores of E61). Two shapes, four areas:

| Name | What it is |
|---|---|
| Plain ring | grown evenly from the whole issuing perimeter, over burnable ground |
| Rim ring | the same, fire starting only from the part of the edge that burned in the window before the forecast |
| observed area | the area at the scored time. Not a forecast: the ceiling E61 printed |
| yesterday's growth | the growth rate of the last window (cells an hour) times the hours ahead |
| mean of two days | the mean rate of the last two windows |
| damped | yesterday's rate, each day ahead 0.85 times the day before; 0.85 fitted on the four calibration fires' area series alone |

A forecast issued at the ignition has no rate to carry and forecasts
no growth; it is scored like any other. The primary forecaster, named
before the run, is the rim ring on yesterday's growth. The runner
checked that the observed-area rings and "no growth" equal E61's
window for window before printing anything.

**Result, the gate.** Tolerant F1 (375 m) on fire since the forecast
was issued, pooled over every forecast. Model: mean ± sd over five
seeds.

| Fire | Lead | Forecasts | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth | Rim ring, mean of two days | Rim ring, damped | Rim ring, handed the observed area | Rim ring (yesterday) − model |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 22 | 0.741 ± 0.003 | 0.760 | 0.823 | 0.812 | 0.817 | 0.869 | +0.082 |
| Bear | 2 | 21 | 0.648 ± 0.010 | 0.732 | 0.787 | 0.782 | 0.773 | 0.846 | +0.139 |
| Bear | 3 | 20 | 0.617 ± 0.022 | 0.710 | 0.756 | 0.754 | 0.739 | 0.831 | +0.139 |
| Brattain | 1 | 21 | 0.637 ± 0.001 | 0.509 | 0.627 | 0.612 | 0.626 | 0.666 | -0.010 |
| Brattain | 2 | 20 | 0.550 ± 0.002 | 0.459 | 0.552 | 0.534 | 0.540 | 0.621 | +0.002 |
| Brattain | 3 | 19 | 0.517 ± 0.004 | 0.428 | 0.498 | 0.482 | 0.482 | 0.608 | -0.019 |
| Buck | 1 | 29 | 0.740 ± 0.010 | 0.518 | 0.742 | 0.747 | 0.738 | 0.858 | +0.002 |
| Buck | 2 | 28 | 0.726 ± 0.012 | 0.564 | 0.753 | 0.757 | 0.752 | 0.866 | +0.026 |
| Buck | 3 | 27 | 0.703 ± 0.020 | 0.578 | 0.727 | 0.733 | 0.737 | 0.861 | +0.023 |
| Chimney (not pre-fire) | 1 | 15 | 0.691 ± 0.004 | 0.477 | 0.634 | 0.623 | 0.632 | 0.699 | -0.057 |
| Chimney (not pre-fire) | 2 | 14 | 0.619 ± 0.004 | 0.418 | 0.548 | 0.543 | 0.547 | 0.642 | -0.071 |
| Chimney (not pre-fire) | 3 | 13 | 0.585 ± 0.007 | 0.395 | 0.511 | 0.504 | 0.503 | 0.600 | -0.074 |
| Ferguson* | 1 | 29 | 0.756 ± 0.002 | 0.605 | 0.755 | 0.754 | 0.753 | 0.783 | -0.001 |
| Ferguson* | 2 | 28 | 0.696 ± 0.003 | 0.554 | 0.692 | 0.690 | 0.689 | 0.734 | -0.004 |
| Ferguson* | 3 | 27 | 0.679 ± 0.003 | 0.529 | 0.657 | 0.656 | 0.652 | 0.707 | -0.022 |
| Pier* | 1 | 30 | 0.782 ± 0.003 | 0.578 | 0.755 | 0.755 | 0.752 | 0.810 | -0.027 |
| Pier* | 2 | 29 | 0.728 ± 0.002 | 0.555 | 0.710 | 0.710 | 0.702 | 0.788 | -0.018 |
| Pier* | 3 | 28 | 0.693 ± 0.007 | 0.540 | 0.680 | 0.679 | 0.667 | 0.771 | -0.013 |

| Lead | Above the model by more than 0.05 | Below it by more than 0.05 | Passes |
|---|---|---|---|
| 1 | Bear | none | no |
| 2 | Bear | none | no |
| 3 | Bear | none | no |

The gate fails at every lead. Per fire: Bear ahead by 0.08–0.14;
Brattain, Buck, Ferguson and Pier within 0.03 either way; Chimney
behind by 0.06–0.07 (reported, not counted: its fuel map post-dates
the fire, E50).

**The same, without the forecast issued at the ignition.** A ring that
carries yesterday's growth forward has nothing to carry at the
ignition and scores zero recall there. Setting that one forecast per
fire aside for both forecasters (not the gate; printed because the
gate hides it):

| Fire | Lead | Forecasts | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth | Rim ring, mean of two days | Rim ring, damped | Rim ring, handed the observed area | Rim ring (yesterday) − model |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 21 | 0.741 ± 0.003 | 0.780 | 0.847 | 0.836 | 0.841 | 0.873 | +0.107 |
| Bear | 2 | 20 | 0.643 ± 0.010 | 0.755 | 0.813 | 0.808 | 0.800 | 0.845 | +0.170 |
| Bear | 3 | 19 | 0.606 ± 0.023 | 0.736 | 0.786 | 0.784 | 0.770 | 0.829 | +0.180 |
| Brattain | 1 | 20 | 0.643 ± 0.001 | 0.523 | 0.646 | 0.630 | 0.645 | 0.674 | +0.003 |
| Brattain | 2 | 19 | 0.553 ± 0.003 | 0.472 | 0.568 | 0.550 | 0.557 | 0.625 | +0.015 |
| Brattain | 3 | 18 | 0.511 ± 0.006 | 0.442 | 0.515 | 0.499 | 0.501 | 0.595 | +0.004 |
| Buck | 1 | 28 | 0.734 ± 0.011 | 0.569 | 0.815 | 0.820 | 0.812 | 0.864 | +0.081 |
| Buck | 2 | 27 | 0.721 ± 0.013 | 0.616 | 0.822 | 0.827 | 0.823 | 0.877 | +0.101 |
| Buck | 3 | 26 | 0.701 ± 0.020 | 0.624 | 0.784 | 0.791 | 0.799 | 0.869 | +0.083 |
| Chimney (not pre-fire) | 1 | 14 | 0.704 ± 0.004 | 0.503 | 0.675 | 0.663 | 0.674 | 0.702 | -0.029 |
| Chimney (not pre-fire) | 2 | 13 | 0.613 ± 0.003 | 0.439 | 0.577 | 0.572 | 0.578 | 0.630 | -0.036 |
| Chimney (not pre-fire) | 3 | 12 | 0.571 ± 0.007 | 0.410 | 0.532 | 0.524 | 0.526 | 0.588 | -0.040 |
| Ferguson* | 1 | 28 | 0.775 ± 0.002 | 0.625 | 0.785 | 0.783 | 0.782 | 0.805 | +0.009 |
| Ferguson* | 2 | 27 | 0.718 ± 0.003 | 0.577 | 0.725 | 0.722 | 0.723 | 0.754 | +0.007 |
| Ferguson* | 3 | 26 | 0.698 ± 0.003 | 0.549 | 0.683 | 0.682 | 0.682 | 0.720 | -0.014 |
| Pier* | 1 | 29 | 0.798 ± 0.003 | 0.602 | 0.794 | 0.794 | 0.792 | 0.820 | -0.004 |
| Pier* | 2 | 28 | 0.738 ± 0.003 | 0.581 | 0.748 | 0.748 | 0.741 | 0.796 | +0.010 |
| Pier* | 3 | 27 | 0.707 ± 0.008 | 0.576 | 0.731 | 0.730 | 0.722 | 0.792 | +0.024 |

| Lead | Above the model by more than 0.05 | Below it by more than 0.05 | Passes |
|---|---|---|---|
| 1 | Bear, Buck | none | no |
| 2 | Bear, Buck | none | no |
| 3 | Bear, Buck | none | no |

Buck moves from level to 0.08–0.10 ahead: its first day is 16 % of all
the growth scored. Two fires ahead, none behind, still short of three.

**How much.** Forecast growth over observed growth, summed over
forecasts (1 is the right amount), and the mean over forecasts of
|ln(forecast growth / observed growth)| (0.69 is a factor of two).
Forecasts issued after the first observed perimeter.

| (0.69 = a factor of two). Forecasts issued after the first observed perimeter

| Fire | Lead | Model, sum ratio | Yesterday | Mean of two | Damped | Model, mean abs ln | Yesterday | Mean of two | Damped |
|---|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 2.505 | 1.055 | 1.082 | 0.897 | 1.458 | 0.519 | 0.671 | 0.494 |
| Bear | 2 | 2.623 | 1.089 | 1.117 | 0.856 | 1.699 | 0.608 | 0.723 | 0.574 |
| Bear | 3 | 2.476 | 1.135 | 1.164 | 0.827 | 1.716 | 0.652 | 0.770 | 0.587 |
| Brattain | 1 | 1.143 | 1.061 | 1.091 | 0.901 | 1.753 | 0.721 | 0.842 | 0.708 |
| Brattain | 2 | 1.252 | 1.095 | 1.127 | 0.861 | 1.807 | 0.766 | 0.937 | 0.702 |
| Brattain | 3 | 1.205 | 1.143 | 1.175 | 0.833 | 1.710 | 0.800 | 1.108 | 0.662 |
| Buck | 1 | 3.942 | 1.243 | 1.318 | 1.045 | 1.742 | 0.773 | 0.827 | 0.757 |
| Buck | 2 | 3.680 | 1.317 | 1.450 | 1.018 | 1.512 | 0.682 | 0.804 | 0.649 |
| Buck | 3 | 3.295 | 1.462 | 1.575 | 1.026 | 1.300 | 0.770 | 0.907 | 0.750 |
| Chimney (not pre-fire) | 1 | 1.067 | 1.112 | 1.170 | 0.945 | 0.706 | 0.601 | 0.658 | 0.603 |
| Chimney (not pre-fire) | 2 | 1.111 | 1.156 | 1.216 | 0.909 | 0.816 | 0.662 | 0.782 | 0.615 |
| Chimney (not pre-fire) | 3 | 0.962 | 1.182 | 1.225 | 0.862 | 0.786 | 0.820 | 0.870 | 0.715 |
| Ferguson* | 1 | 1.515 | 1.072 | 1.108 | 0.912 | 1.023 | 0.543 | 0.616 | 0.509 |
| Ferguson* | 2 | 1.479 | 1.128 | 1.166 | 0.887 | 0.882 | 0.505 | 0.595 | 0.479 |
| Ferguson* | 3 | 1.289 | 1.170 | 1.209 | 0.853 | 0.730 | 0.582 | 0.634 | 0.562 |
| Pier* | 1 | 1.912 | 1.100 | 1.150 | 0.934 | 1.267 | 0.638 | 0.739 | 0.591 |
| Pier* | 2 | 1.844 | 1.157 | 1.209 | 0.909 | 1.029 | 0.738 | 0.806 | 0.648 |
| Pier* | 3 | 1.747 | 1.270 | 1.326 | 0.924 | 0.854 | 0.748 | 0.831 | 0.614 |

Yesterday's growth is the better guess of the amount on all six fires
at one day and on five at three (Chimney the exception, 0.82 against
0.79). Averaging two days is worse than one on every fire and lead.
Damping helps the per-forecast error a little and makes the total too
small.

**Why two forecasters with such different amounts score alike.** The
model burns too much and the ring slightly too little, and tolerant F1
pays the two back in opposite coin:

| Fire | Lead | Model precision | Model recall | Rim ring (yesterday) precision | recall | Rim ring (observed area) precision | recall |
|---|---|---|---|---|---|---|---|
| Bear | 1 | 0.644 | 0.873 | 0.899 | 0.759 | 0.931 | 0.815 |
| Bear | 2 | 0.511 | 0.884 | 0.885 | 0.709 | 0.920 | 0.783 |
| Bear | 3 | 0.478 | 0.872 | 0.835 | 0.691 | 0.893 | 0.778 |
| Brattain | 1 | 0.616 | 0.659 | 0.632 | 0.623 | 0.668 | 0.664 |
| Brattain | 2 | 0.500 | 0.612 | 0.535 | 0.569 | 0.613 | 0.628 |
| Brattain | 3 | 0.474 | 0.569 | 0.475 | 0.522 | 0.598 | 0.618 |
| Buck | 1 | 0.641 | 0.875 | 0.817 | 0.680 | 0.881 | 0.837 |
| Buck | 2 | 0.599 | 0.924 | 0.832 | 0.688 | 0.891 | 0.843 |
| Buck | 3 | 0.567 | 0.927 | 0.768 | 0.690 | 0.888 | 0.836 |
| Chimney (not pre-fire) | 1 | 0.738 | 0.650 | 0.700 | 0.580 | 0.709 | 0.689 |
| Chimney (not pre-fire) | 2 | 0.627 | 0.611 | 0.574 | 0.524 | 0.650 | 0.634 |
| Chimney (not pre-fire) | 3 | 0.616 | 0.557 | 0.515 | 0.507 | 0.601 | 0.598 |
| Ferguson* | 1 | 0.757 | 0.755 | 0.848 | 0.681 | 0.850 | 0.726 |
| Ferguson* | 2 | 0.661 | 0.734 | 0.752 | 0.641 | 0.792 | 0.684 |
| Ferguson* | 3 | 0.651 | 0.711 | 0.677 | 0.638 | 0.746 | 0.672 |
| Pier* | 1 | 0.745 | 0.823 | 0.845 | 0.683 | 0.863 | 0.764 |
| Pier* | 2 | 0.647 | 0.833 | 0.789 | 0.646 | 0.836 | 0.744 |
| Pier* | 3 | 0.611 | 0.801 | 0.729 | 0.636 | 0.815 | 0.732 |

The model's recall is higher (it burns 1.1–3.9 times the real growth,
so more of the real fire has model fire near it) and its precision
lower. On F1 these cancel on four fires. On the scores that count
over-burn directly they do not:

| Fire | Lead | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth | Rim ring, handed the observed area | Rim ring (yesterday) − model |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.222 ± 0.002 | 0.268 | 0.313 | 0.331 | +0.091 |
| Bear | 2 | 0.237 ± 0.008 | 0.291 | 0.325 | 0.372 | +0.088 |
| Bear | 3 | 0.251 ± 0.014 | 0.303 | 0.332 | 0.402 | +0.081 |
| Brattain | 1 | 0.270 ± 0.003 | 0.203 | 0.272 | 0.296 | +0.002 |
| Brattain | 2 | 0.258 ± 0.003 | 0.204 | 0.262 | 0.311 | +0.004 |
| Brattain | 3 | 0.252 ± 0.004 | 0.199 | 0.244 | 0.322 | -0.008 |
| Buck | 1 | 0.164 ± 0.003 | 0.133 | 0.210 | 0.290 | +0.046 |
| Buck | 2 | 0.201 ± 0.006 | 0.161 | 0.244 | 0.333 | +0.043 |
| Buck | 3 | 0.223 ± 0.011 | 0.172 | 0.245 | 0.355 | +0.022 |
| Chimney (not pre-fire) | 1 | 0.308 ± 0.007 | 0.187 | 0.285 | 0.339 | -0.022 |
| Chimney (not pre-fire) | 2 | 0.317 ± 0.003 | 0.181 | 0.268 | 0.341 | -0.049 |
| Chimney (not pre-fire) | 3 | 0.311 ± 0.008 | 0.183 | 0.261 | 0.330 | -0.050 |
| Ferguson* | 1 | 0.298 ± 0.002 | 0.222 | 0.315 | 0.335 | +0.017 |
| Ferguson* | 2 | 0.321 ± 0.002 | 0.230 | 0.325 | 0.359 | +0.004 |
| Ferguson* | 3 | 0.342 ± 0.002 | 0.240 | 0.334 | 0.376 | -0.007 |
| Pier* | 1 | 0.261 ± 0.002 | 0.188 | 0.287 | 0.325 | +0.026 |
| Pier* | 2 | 0.301 ± 0.002 | 0.210 | 0.300 | 0.364 | -0.001 |
| Pier* | 3 | 0.319 ± 0.006 | 0.222 | 0.310 | 0.384 | -0.009 |

| Fire | Lead | No growth since the forecast | Model | Plain ring, yesterday's growth | Rim ring, yesterday's growth | Rim ring, handed the observed area |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.882 | 0.836 ± 0.003 | 0.890 | 0.895 | 0.901 |
| Bear | 2 | 0.808 | 0.760 ± 0.008 | 0.829 | 0.836 | 0.858 |
| Bear | 3 | 0.754 | 0.712 ± 0.017 | 0.785 | 0.793 | 0.834 |
| Brattain | 1 | 0.852 | 0.866 ± 0.001 | 0.854 | 0.864 | 0.875 |
| Brattain | 2 | 0.787 | 0.805 ± 0.001 | 0.794 | 0.807 | 0.834 |
| Brattain | 3 | 0.745 | 0.770 ± 0.001 | 0.746 | 0.759 | 0.813 |
| Buck | 1 | 0.941 | 0.869 ± 0.002 | 0.923 | 0.931 | 0.943 |
| Buck | 2 | 0.905 | 0.811 ± 0.006 | 0.877 | 0.892 | 0.916 |
| Buck | 3 | 0.875 | 0.782 ± 0.011 | 0.837 | 0.856 | 0.895 |
| Chimney (not pre-fire) | 1 | 0.845 | 0.855 ± 0.003 | 0.826 | 0.847 | 0.871 |
| Chimney (not pre-fire) | 2 | 0.748 | 0.777 ± 0.005 | 0.717 | 0.749 | 0.801 |
| Chimney (not pre-fire) | 3 | 0.662 | 0.718 ± 0.005 | 0.631 | 0.669 | 0.735 |
| Ferguson* | 1 | 0.888 | 0.882 ± 0.001 | 0.882 | 0.893 | 0.905 |
| Ferguson* | 2 | 0.832 | 0.833 ± 0.003 | 0.824 | 0.845 | 0.865 |
| Ferguson* | 3 | 0.783 | 0.804 ± 0.004 | 0.778 | 0.806 | 0.833 |
| Pier* | 1 | 0.943 | 0.922 ± 0.002 | 0.934 | 0.943 | 0.947 |
| Pier* | 2 | 0.904 | 0.888 ± 0.003 | 0.892 | 0.907 | 0.921 |
| Pier* | 3 | 0.874 | 0.868 ± 0.006 | 0.860 | 0.880 | 0.903 |

On strict IoU the ring is ahead of the model on Bear and Buck, level
on Brattain, Ferguson and Pier, behind on Chimney. On cumulative IoU
at one day it is ahead on Bear (+0.06), Buck (+0.06), Ferguson (+0.01)
and Pier (+0.02), level on Brattain, behind on Chimney (−0.01); and
"no growth" alone is ahead of the model on Bear, Buck, Ferguson and
Pier.

**What the area costs, and what the shape costs.** Rim ring, tolerant
F1 at one day: handed the observed area 0.67–0.87; on yesterday's
growth 0.63–0.82. Not knowing the area costs 0.03–0.12 (Buck the
most). Starting from the whole edge instead of the rim that moved
costs 0.06–0.22 on the same forecast area. And the rim ring handed the
exact area still misses 0.13–0.33 of a perfect score. In that order,
smallest first: amount, which edge, how far each part of the edge
runs.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Bear and Buck more than 0.05 above the model at every lead | **half**: Bear yes (+0.08, +0.14, +0.14); Buck no on every forecast (+0.00, +0.03, +0.02), yes once the ignition forecast is set aside (+0.08, +0.10, +0.08) |
| 2 | Lead 1 fails the gate; Brattain, Ferguson and Pier within 0.05 | held (−0.010, −0.001, −0.027) |
| 3 | Lead 3 passes the gate | **failed**: one fire above (Bear), not three |
| 4 | Yesterday's growth a better guess of the amount than the model's on six fires at one day, at least five at three | held (six; five, Chimney the exception) |
| 5 | The area source matters little: within 0.02 on at least five fires at every lead | held (all six at every lead; largest difference 0.017) |
| 6 | Not knowing the area costs 0.02–0.10 at one day on all six | **failed** on Buck (0.116); the other five 0.028–0.065 |
| 7 | Rim ring more than 0.05 above the plain ring on the same forecast area on at least five fires | held (all six: 0.06–0.22) |

I expected the ring to pull ahead by day three because the model's
over-burn grows with lead in E61. It does not, because tolerant F1
forgives over-burn that stays within 375 m of real fire, and most of
the model's does.

**Questions this raises, and what would answer them.**

1. *Is the model anything more than a rim ring with a bias?* From
   E61's reports, no new runs (`diag_r9_overburn.py`), every one-day
   forecast after the first perimeter, five seeds:

| Fire | Forecasts | Model growth against the day's real growth (rank corr.) | Yesterday's real growth against the day's | Model growth against yesterday's real growth | Spread of ln real growth (sd) | Spread of ln model growth | Over-burn against ignition probability | against burn time | against contained fraction | Median over-burn, first half of the fire | second half | Ignition probability, range of the daily means |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 105 | +0.82 | +0.84 | +0.91 | 2.01 | 1.78 | -0.21 | -0.19 | -0.37 | 2.6x | 9.6x | 0.11–0.22 |
| Brattain | 100 | +0.89 | +0.90 | +0.95 | 2.97 | 1.66 | -0.58 | -0.18 | +0.46 | 1.2x | 20.7x | 0.13–0.29 |
| Buck | 140 | +0.64 | +0.75 | +0.82 | 1.17 | 0.70 | -0.14 | -0.11 | +0.38 | 5.7x | 4.9x | 0.10–0.20 |
| Chimney (not pre-fire) | 70 | +0.55 | +0.54 | +0.88 | 1.00 | 0.54 | +0.03 | +0.15 | n/a | 1.2x | 1.8x | 0.13–0.32 |
| Ferguson* | 140 | +0.69 | +0.59 | +0.74 | 1.98 | 0.91 | -0.16 | +0.13 | n/a | 1.7x | 2.8x | 0.11–0.32 |
| Pier* | 145 | +0.94 | +0.92 | +0.96 | 2.31 | 1.66 | +0.46 | +0.18 | +0.32 | 2.3x | 5.6x | 0.11–0.24 |

   The model's growth follows *yesterday's* real growth (rank
   correlation 0.74–0.96) more closely than it follows the day's own
   (0.55–0.94), and no more closely than yesterday's growth itself
   does. The amount it burns is set by how much rim was lit, which is
   yesterday's growth. Its learned ignition probability stays between
   0.10 and 0.32 while the median over-burn is 1.2–5.7 times in the
   first half of a fire and 1.8–20.7 times in the second: when the real
   fire slows to a hundred cells a day the model still burns a
   thousand. Nothing in the filter sees this,
   because members are weighted on the whole burned mask. *Follow-up
   (DS-033):* weight members on growth, or hand the model the ring's
   area forecast and keep only its shape.
2. *Does the model's shape add anything once its amount is fixed?* E61
   handed it the observed area: within 0.05 of the rim ring on three
   fires, behind on Bear and Pier, ahead on Chimney. The fair version
   hands both the same *forecast* area. *Follow-up:* the model's
   probability map cut at yesterday's growth, beside the rim ring on
   the same area (no new model runs if the maps are kept; otherwise 30
   runs).
3. *Why is Chimney the exception?* Its fuel map was drawn after the
   fire and carries the scar (E50, rule 7), so the model can read the
   answer off its inputs. The pre-fire test of this is not available
   for Chimney (burned in 2016, before the 2016 map). Not followed up.
4. *Is the ring's even advance its main fault?* The rim ring handed
   the exact area still loses 0.13–0.33. It moves every lit cell the
   same distance. Real fire runs kilometres on one flank and creeps on
   another. *Follow-up (E64):* each rim cell keeps the speed it had in
   the window before (how far it ran from the perimeter before that);
   and a rim made of the last two windows, for flanks that pause a day.
5. *Is "the same as yesterday" the best amount available with no
   weather?* Averaging more history is worse, damping about equal. The
   error left is a factor of 1.7–2.2 a day. *Follow-up (DS-014):* does
   fire weather (wind, vapour pressure deficit, fuel moisture) say
   which days grow more than yesterday? Six fires, about 150 fire-days,
   leave-one-fire-out.
6. *What should a ring forecast at the ignition?* Nothing, here, and it
   costs Buck 0.08. First-day growth runs from half the ignition area
   (Pier) to 24 times it (Ferguson); nothing in the perimeter says
   which. Not followed up.

**What this means.**

- The rim ring on yesterday's growth is a forecaster in its own right,
  it costs nothing, and the model does not beat it on any pre-fire
  fire at any lead by more than 0.03. By the rule registered it does
  not *replace* the plain ring as the gate, because it is not 0.05
  ahead of the model on three fires. It is printed beside every model
  run from here on, and I propose in the next plan version that a
  model has to beat it, not the plain ring, to count as placing fire.
- The model's amount is its plainest fault and tolerant F1 mostly
  hides it. Strict IoU and cumulative IoU do not. A fix to the amount
  alone should show there first.
- Among the three losses (amount, which edge, how far each part runs)
  the largest one left is the last, and it is the one nothing here
  addresses.

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Ours, rebuilt from the last perimeter, one day ahead (E61) | Rim ring on yesterday's growth, one day ahead (no model) | Ours, three days ahead (E61) | Rim ring on yesterday's growth, three days ahead (no model) | No growth for three days (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|---|
| Bear | 0.836 | 0.895 | 0.712 | 0.793 | 0.754 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.864 | 0.770 | 0.759 | 0.745 | 0.69 | — |
| Buck | 0.869 | 0.931 | 0.782 | 0.856 | 0.875 | 0.61 | — |
| Chimney | 0.855 | 0.847 | 0.718 | 0.669 | 0.662 | 0.66 | — |
| Ferguson* | 0.882 | 0.893 | 0.804 | 0.806 | 0.783 | 0.52 | — |
| Pier* | 0.922 | 0.943 | 0.868 | 0.880 | 0.874 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

How to read it. Cumulative IoU rewards having seen the fire recently:
"no growth for three days" is above both published columns on all six
fires. The ring and the model are one- and three-day forecasts from an
observed perimeter; the neural CA's figure is a 20-day mean of which
ten days are forecast with nothing new seen (E62 scores ours that
way).

**Disclosures.** Bear was run before the predictions were written, on
both layer sets; its numbers are in TEST_PLAN v3.0 and equal this
run's Bear rows. The damping of 0.85 was fitted on the calibration
fires' area series, and when I fitted it I also printed the same error
for the two holdout fires; the choice did not use them. The strict-IoU
table and the read of E61's reports were added after the run. The
model's numbers are E61's (binary `fe221a6`), not re-run. Forecast-day
weather does not enter any ring.

**Provenance.** `binary_git 92f5dc5` on all six reports, clean tree at
batch start; 6 runs, one at a time, 966 s.
