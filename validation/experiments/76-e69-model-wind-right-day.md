# E69 — the model with its wind on the right day · NEGATIVE — it makes no difference: with each day's wind moved to the day it belongs to, the model's score changes by at most 0.009 on any fire at any lead; the model barely answers to this wind on either clock

_Round 9 (2026-11-19) · 32 members, seeds 0–4, the default forecast mode (`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`) with `SMC_LEAD=3` and `SMC_WIND_SHIFT_DAYS=1` · six fires, `prefire_lf2016` variant · 30 runs, compared seed for seed with E66's 30 · runner `exp_r9_e69.py` (`--table` rebuilds every table) · results `exp69_model_wind_realigned.json`, raw reports in `exp69_model_wind_realigned/` · pre-registered TEST_PLAN v3.7 · ticket DS-035 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E67 found that every model run since Round 1 had been
given each day's wind a day and a half early. This is the default
forecast mode run again with the wind moved one day later and nothing
else changed. The largest change in tolerant F1 on any fire at any
lead is +0.009 (Brattain, three days); the mean over six fires is
0.000 at one day and +0.003 at three. Strict and cumulative IoU move
as little. The filter's learned wind-strength gene shifts by at most
0.04. So the handicap the model was carrying is measured, and it is
nothing: this model, with this wind (a daily vector mean of 1–4 m/s
over the fire's whole box), does not turn wind into shape on either
clock. That also means the comparisons of the model with the rings in
E59, E61, E63 and E66, which the clock audit had marked unclear,
stand as they were.

**Question.** How much was the wrong day's wind costing the model?

**What we ran.** E66's 30 runs again with `SMC_WIND_SHIFT_DAYS=1`:
each daily wind entry of the scenario takes the next day's speed and
direction. The runner checked that every forecaster no wind enters
(the rings, "no growth") equals E66's on all 30 runs.

**Result, tolerant F1 of the model's own forecast.**

| Fire | Lead | Old clock | Wind one day later | Change | Rim ring on yesterday's growth |
|---|---|---|---|---|---|
| Bear | 1 | 0.741 ± 0.003 | 0.741 ± 0.004 | -0.000 | 0.823 |
| Bear | 2 | 0.648 ± 0.010 | 0.648 ± 0.012 | +0.000 | 0.787 |
| Bear | 3 | 0.617 ± 0.022 | 0.617 ± 0.028 | -0.000 | 0.756 |
| Brattain | 1 | 0.637 ± 0.001 | 0.639 ± 0.002 | +0.003 | 0.627 |
| Brattain | 2 | 0.550 ± 0.002 | 0.556 ± 0.003 | +0.006 | 0.552 |
| Brattain | 3 | 0.517 ± 0.004 | 0.525 ± 0.004 | +0.009 | 0.498 |
| Buck | 1 | 0.740 ± 0.010 | 0.734 ± 0.011 | -0.006 | 0.742 |
| Buck | 2 | 0.726 ± 0.012 | 0.728 ± 0.017 | +0.002 | 0.753 |
| Buck | 3 | 0.703 ± 0.020 | 0.707 ± 0.025 | +0.004 | 0.727 |
| Chimney (not pre-fire) | 1 | 0.691 ± 0.004 | 0.692 ± 0.003 | +0.001 | 0.634 |
| Chimney (not pre-fire) | 2 | 0.619 ± 0.004 | 0.621 ± 0.004 | +0.002 | 0.548 |
| Chimney (not pre-fire) | 3 | 0.585 ± 0.007 | 0.589 ± 0.008 | +0.004 | 0.511 |
| Ferguson* | 1 | 0.756 ± 0.002 | 0.757 ± 0.003 | +0.001 | 0.755 |
| Ferguson* | 2 | 0.696 ± 0.003 | 0.696 ± 0.004 | +0.000 | 0.692 |
| Ferguson* | 3 | 0.679 ± 0.003 | 0.680 ± 0.006 | +0.001 | 0.657 |
| Pier* | 1 | 0.782 ± 0.003 | 0.783 ± 0.002 | +0.001 | 0.755 |
| Pier* | 2 | 0.728 ± 0.002 | 0.728 ± 0.001 | +0.000 | 0.710 |
| Pier* | 3 | 0.693 ± 0.007 | 0.692 ± 0.006 | -0.001 | 0.680 |

| Lead | Above the old clock by more than 0.05 | Below by more than 0.05 | Passes | Mean change, six fires | Above the rim ring by more than 0.05 | Below it by more than 0.05 |
|---|---|---|---|---|---|---|
| 1 | none | none | no | -0.000 | none | Bear |
| 2 | none | none | no | +0.002 | none | Bear |
| 3 | none | none | no | +0.003 | none | Bear |

**Cumulative IoU.**

| Fire | Lead | Old clock | Wind one day later | Change | Rim ring on yesterday's growth |
|---|---|---|---|---|---|
| Bear | 1 | 0.836 ± 0.003 | 0.837 ± 0.003 | +0.000 | 0.895 |
| Bear | 2 | 0.760 ± 0.008 | 0.760 ± 0.008 | +0.001 | 0.836 |
| Bear | 3 | 0.712 ± 0.017 | 0.711 ± 0.019 | -0.000 | 0.793 |
| Brattain | 1 | 0.866 ± 0.001 | 0.866 ± 0.002 | +0.000 | 0.864 |
| Brattain | 2 | 0.805 ± 0.001 | 0.807 ± 0.003 | +0.002 | 0.807 |
| Brattain | 3 | 0.770 ± 0.001 | 0.774 ± 0.003 | +0.004 | 0.759 |
| Buck | 1 | 0.869 ± 0.002 | 0.869 ± 0.003 | +0.001 | 0.931 |
| Buck | 2 | 0.811 ± 0.006 | 0.814 ± 0.009 | +0.004 | 0.892 |
| Buck | 3 | 0.782 ± 0.011 | 0.788 ± 0.017 | +0.006 | 0.856 |
| Chimney (not pre-fire) | 1 | 0.855 ± 0.003 | 0.856 ± 0.002 | +0.000 | 0.847 |
| Chimney (not pre-fire) | 2 | 0.777 ± 0.005 | 0.778 ± 0.004 | +0.001 | 0.749 |
| Chimney (not pre-fire) | 3 | 0.718 ± 0.005 | 0.719 ± 0.004 | +0.001 | 0.669 |
| Ferguson* | 1 | 0.882 ± 0.001 | 0.882 ± 0.002 | +0.000 | 0.893 |
| Ferguson* | 2 | 0.833 ± 0.003 | 0.833 ± 0.003 | -0.000 | 0.845 |
| Ferguson* | 3 | 0.804 ± 0.004 | 0.804 ± 0.005 | -0.000 | 0.806 |
| Pier* | 1 | 0.922 ± 0.002 | 0.921 ± 0.002 | -0.000 | 0.943 |
| Pier* | 2 | 0.888 ± 0.003 | 0.887 ± 0.003 | -0.001 | 0.907 |
| Pier* | 3 | 0.868 ± 0.006 | 0.867 ± 0.006 | -0.001 | 0.880 |

**The model's map cut at yesterday's growth** (E66's repair), tolerant
F1:

| Fire | Lead | Old clock | Wind one day later | Change | Rim ring on yesterday's growth |
|---|---|---|---|---|---|
| Bear | 1 | 0.748 ± 0.004 | 0.746 ± 0.003 | -0.002 | 0.823 |
| Bear | 2 | 0.686 ± 0.003 | 0.687 ± 0.003 | +0.001 | 0.787 |
| Bear | 3 | 0.673 ± 0.006 | 0.673 ± 0.007 | +0.000 | 0.756 |
| Brattain | 1 | 0.638 ± 0.001 | 0.640 ± 0.001 | +0.003 | 0.627 |
| Brattain | 2 | 0.543 ± 0.002 | 0.547 ± 0.001 | +0.004 | 0.552 |
| Brattain | 3 | 0.483 ± 0.001 | 0.489 ± 0.003 | +0.006 | 0.498 |
| Buck | 1 | 0.715 ± 0.007 | 0.716 ± 0.004 | +0.001 | 0.742 |
| Buck | 2 | 0.706 ± 0.004 | 0.708 ± 0.007 | +0.002 | 0.753 |
| Buck | 3 | 0.691 ± 0.004 | 0.691 ± 0.003 | +0.000 | 0.727 |
| Chimney (not pre-fire) | 1 | 0.675 ± 0.002 | 0.674 ± 0.003 | -0.001 | 0.634 |
| Chimney (not pre-fire) | 2 | 0.602 ± 0.004 | 0.601 ± 0.004 | -0.001 | 0.548 |
| Chimney (not pre-fire) | 3 | 0.566 ± 0.005 | 0.566 ± 0.006 | -0.000 | 0.511 |
| Ferguson* | 1 | 0.750 ± 0.001 | 0.750 ± 0.001 | +0.000 | 0.755 |
| Ferguson* | 2 | 0.698 ± 0.001 | 0.698 ± 0.002 | +0.000 | 0.692 |
| Ferguson* | 3 | 0.675 ± 0.001 | 0.675 ± 0.001 | +0.000 | 0.657 |
| Pier* | 1 | 0.747 ± 0.001 | 0.747 ± 0.000 | -0.000 | 0.755 |
| Pier* | 2 | 0.682 ± 0.003 | 0.681 ± 0.003 | -0.001 | 0.710 |
| Pier* | 3 | 0.641 ± 0.003 | 0.644 ± 0.003 | +0.002 | 0.680 |

**The wind-strength gene.**

| Fire | Old clock | Wind one day later |
|---|---|---|
| Bear | 0.801 | 0.779 |
| Brattain | 0.765 | 0.749 |
| Buck | 0.831 | 0.840 |
| Chimney (not pre-fire) | 0.763 | 0.807 |
| Ferguson* | 0.738 | 0.764 |
| Pier* | 0.803 | 0.793 |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails at every lead; at one day the change is within 0.03 on at least five of six fires | held (within 0.006 on all six) |
| 2 | The mean change over six fires is positive at three days | held (+0.003) |
| 3 | The learned wind-strength gene within 0.05 of its old-clock value on all six | held (largest change +0.044, Chimney) |

**Questions this raises, and what would answer them.**

1. *Is it the model or the wind?* Both point the same way. E68 put
   the right day's wind on a ring, where its effect on shape is
   direct, and it moved the score by 0.003. Here the model's wind law
   has even less to work with: a box-mean daily vector, mostly under
   4 m/s, on a kernel E19 measured as changing front speed by 5–10 %.
   A stronger input (the hourly 3 km wind over the burning hours) was
   the candidate, and E68's hourly rung did no better than its daily
   one. *Not followed up.*
2. *Do Rounds 1–7 need re-running on the right clock?* The clock
   audit lists 40 conclusions about wind or weather learned on the
   wrong day. E68 and this run re-tested the two that the current
   recommendation rests on (wind does not place fire; the model
   against the rings) and neither moved. The others compare wind
   sources, wind laws or a wind-rotation gene against each other
   (Rounds 2, 3, 6, 7). They remain formally open; the size of the
   effect seen here says re-running them would be re-measuring
   something near zero. *Operator's call (DS-036).*

**What this means.**

- The model-against-ring results of this round and the last stand:
  the model's wrong-day wind was not a handicap.
- `SMC_WIND_SHIFT_DAYS=1` is the correct setting and costs nothing,
  so later model runs should name it; no reported number depends on
  the choice by more than 0.01.
- Wind is closed as a lever for *place* on these six fires with the
  inputs we hold, on the ladder (E68) and in the model (here).

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Ours, old clock, one day ahead (E66) | Ours, wind one day later, one day ahead | Rim ring on yesterday's growth, one day ahead (no model) | Ours, wind one day later, three days ahead | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.836 | 0.837 | 0.895 | 0.711 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.866 | 0.864 | 0.774 | 0.69 | — |
| Buck | 0.869 | 0.869 | 0.931 | 0.788 | 0.61 | — |
| Chimney | 0.855 | 0.856 | 0.847 | 0.719 | 0.66 | — |
| Ferguson* | 0.882 | 0.882 | 0.893 | 0.804 | 0.52 | — |
| Pier* | 0.922 | 0.921 | 0.943 | 0.867 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

How to read it. One- and three-day forecasts from an observed
perimeter, against a 20-day mean with ten days forecast (neural CA)
and an in-sample fit (PyTorchFire); E62 scores ours their way.

**Disclosures.** Brattain, seed 0, was run before the predictions
were written and showed changes of +0.001 to +0.010, which is why
prediction 1 expected a null. E68's results were not known when the
plan was written. A one-day shift is the nearest whole day to the
34 h offset; the scenario's wind is daily, so nothing finer was
possible without changing the wind source.

**Provenance.** `binary_git 019e42f` on all 30 reports, clean tree at
batch start; 30 runs, 2 workers, 4,694 s.
