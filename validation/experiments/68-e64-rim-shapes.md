# E64 — how far does each part of the rim run? · NEGATIVE — what a part of the rim did yesterday does not say how far it runs next: giving each lit cell its own speed from yesterday's run costs up to 0.09 and gains nowhere, a rim of two days is worse on every fire, and the plain even advance from the one-day rim stays the best shape

_Round 9 (2026-11-18) · deterministic, no ensemble: `nulls` mode with `SMC_LEAD=3` · six fires, `prefire_lf2016` variant · 6 runs · runner `exp_r9_e64.py` (`--table` rebuilds every table) · results `exp64_rim_shapes.json`, raw reports in `exp64_rim_shapes/` · pre-registered TEST_PLAN v3.1 · ticket DS-034 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E63's rim ring moves every lit cell of the edge the same
distance, and even handed the exact area it misses 0.13–0.33 of a
perfect score. The natural repair is to let each part of the edge keep
the speed it had yesterday: the head that ran two kilometres runs far
again, the flank that crept keeps creeping. It makes the forecast
worse on all six fires at one day (by 0.01–0.08) and by 0.06–0.09 on
four fires at three. The square root of that speed changes nothing (within 0.03
everywhere). And a rim made of the last two days' edge instead of one
is worse on every fire at every lead, by 0.01–0.05. None of the three
passes the gate; the full-speed shape fails it from the wrong side.
How far a part of the fire ran yesterday is not what tells its run
today.

**Question.** Does what each part of the rim did before the forecast
say how far it will run next?

**What we ran.** E63's forecasters plus three shapes, each on the
observed area (what the shape is worth with the amount known) and on
yesterday's growth (a forecast), against the even rim ring on the same
area.

| Name | What it is |
|---|---|
| Even rim ring | fire starts from the edge that burned in the window before the forecast; every lit cell advances alike (E63) |
| Rim, yesterday's speed | each lit cell spreads at its own speed: its distance from the fire as it stood before the last window (how far the fire ran to reach it). Fire carries the speed of the cell it started from |
| Rim, speed to the power 0.5 | the same with the square root of that distance: a fourfold run yesterday is a twofold speed today |
| Rim of two windows | the lit edge is everything that burned in the last two windows, advancing evenly |

The runner checked that every E63 forecaster is unchanged, window for
window, before printing anything.

**Result, on yesterday's growth (the gate).** Tolerant F1 (375 m) on
fire since the forecast was issued, pooled over every forecast; in
brackets, the shape minus the even rim ring.

| Fire | Lead | Even rim ring | Rim of two windows | Rim, speed to the power 0.5 | Rim, yesterday's speed |
|---|---|---|---|---|---|
| Bear | 1 | 0.823 | 0.805 (-0.018) | 0.826 (+0.002) | 0.791 (-0.032) |
| Bear | 2 | 0.787 | 0.770 (-0.017) | 0.765 (-0.022) | 0.698 (-0.089) |
| Bear | 3 | 0.756 | 0.746 (-0.011) | 0.739 (-0.017) | 0.671 (-0.086) |
| Brattain | 1 | 0.627 | 0.578 (-0.050) | 0.644 (+0.017) | 0.618 (-0.010) |
| Brattain | 2 | 0.552 | 0.510 (-0.042) | 0.577 (+0.025) | 0.557 (+0.005) |
| Brattain | 3 | 0.498 | 0.465 (-0.032) | 0.521 (+0.023) | 0.506 (+0.008) |
| Buck | 1 | 0.742 | 0.727 (-0.016) | 0.720 (-0.022) | 0.686 (-0.056) |
| Buck | 2 | 0.753 | 0.739 (-0.014) | 0.732 (-0.021) | 0.686 (-0.066) |
| Buck | 3 | 0.727 | 0.718 (-0.008) | 0.710 (-0.017) | 0.652 (-0.075) |
| Chimney (not pre-fire) | 1 | 0.634 | 0.595 (-0.039) | 0.638 (+0.004) | 0.594 (-0.040) |
| Chimney (not pre-fire) | 2 | 0.548 | 0.514 (-0.034) | 0.562 (+0.014) | 0.527 (-0.021) |
| Chimney (not pre-fire) | 3 | 0.511 | 0.480 (-0.031) | 0.515 (+0.004) | 0.481 (-0.030) |
| Ferguson* | 1 | 0.755 | 0.728 (-0.027) | 0.760 (+0.005) | 0.708 (-0.047) |
| Ferguson* | 2 | 0.692 | 0.667 (-0.025) | 0.692 (-0.000) | 0.633 (-0.059) |
| Ferguson* | 3 | 0.657 | 0.635 (-0.022) | 0.655 (-0.002) | 0.597 (-0.060) |
| Pier* | 1 | 0.755 | 0.728 (-0.027) | 0.742 (-0.013) | 0.679 (-0.076) |
| Pier* | 2 | 0.710 | 0.686 (-0.025) | 0.687 (-0.023) | 0.626 (-0.085) |
| Pier* | 3 | 0.680 | 0.661 (-0.019) | 0.652 (-0.027) | 0.591 (-0.089) |

| Shape | Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |
|---|---|---|---|---|
| Rim of two windows | 1 | none | none | no |
| Rim of two windows | 2 | none | none | no |
| Rim of two windows | 3 | none | none | no |
| Rim, speed to the power 0.5 | 1 | none | none | no |
| Rim, speed to the power 0.5 | 2 | none | none | no |
| Rim, speed to the power 0.5 | 3 | none | none | no |
| Rim, yesterday's speed | 1 | none | Buck, Pier | no |
| Rim, yesterday's speed | 2 | none | Bear, Buck, Ferguson, Pier | no |
| Rim, yesterday's speed | 3 | none | Bear, Buck, Ferguson, Pier | no |

**Handed the observed area.**

| Fire | Lead | Even rim ring | Rim of two windows | Rim, speed to the power 0.5 | Rim, yesterday's speed |
|---|---|---|---|---|---|
| Bear | 1 | 0.869 | 0.851 (-0.018) | 0.868 (-0.001) | 0.828 (-0.041) |
| Bear | 2 | 0.846 | 0.830 (-0.016) | 0.819 (-0.027) | 0.757 (-0.089) |
| Bear | 3 | 0.831 | 0.818 (-0.014) | 0.807 (-0.024) | 0.751 (-0.080) |
| Brattain | 1 | 0.666 | 0.615 (-0.051) | 0.691 (+0.025) | 0.672 (+0.006) |
| Brattain | 2 | 0.621 | 0.580 (-0.041) | 0.630 (+0.009) | 0.603 (-0.017) |
| Brattain | 3 | 0.608 | 0.578 (-0.030) | 0.606 (-0.002) | 0.582 (-0.026) |
| Buck | 1 | 0.858 | 0.850 (-0.008) | 0.865 (+0.007) | 0.846 (-0.013) |
| Buck | 2 | 0.866 | 0.850 (-0.017) | 0.863 (-0.004) | 0.838 (-0.028) |
| Buck | 3 | 0.861 | 0.850 (-0.011) | 0.853 (-0.008) | 0.831 (-0.030) |
| Chimney (not pre-fire) | 1 | 0.699 | 0.655 (-0.043) | 0.696 (-0.003) | 0.655 (-0.044) |
| Chimney (not pre-fire) | 2 | 0.642 | 0.597 (-0.045) | 0.644 (+0.002) | 0.610 (-0.032) |
| Chimney (not pre-fire) | 3 | 0.600 | 0.558 (-0.042) | 0.600 (+0.000) | 0.574 (-0.025) |
| Ferguson* | 1 | 0.783 | 0.754 (-0.029) | 0.790 (+0.007) | 0.745 (-0.038) |
| Ferguson* | 2 | 0.734 | 0.707 (-0.027) | 0.739 (+0.005) | 0.683 (-0.051) |
| Ferguson* | 3 | 0.707 | 0.681 (-0.026) | 0.708 (+0.001) | 0.648 (-0.059) |
| Pier* | 1 | 0.810 | 0.785 (-0.026) | 0.799 (-0.011) | 0.738 (-0.072) |
| Pier* | 2 | 0.788 | 0.760 (-0.028) | 0.777 (-0.011) | 0.721 (-0.067) |
| Pier* | 3 | 0.771 | 0.744 (-0.027) | 0.749 (-0.023) | 0.690 (-0.081) |

The same picture with the amount known, so the loss is not an effect
of the area forecast.

**Strict IoU.** On yesterday's growth, then handed the observed area:

| Fire | Lead | Even rim ring | Rim of two windows | Rim, speed to the power 0.5 | Rim, yesterday's speed |
|---|---|---|---|---|---|
| Bear | 1 | 0.313 | 0.300 (-0.014) | 0.319 (+0.005) | 0.256 (-0.057) |
| Bear | 2 | 0.325 | 0.313 (-0.012) | 0.319 (-0.006) | 0.259 (-0.066) |
| Bear | 3 | 0.332 | 0.322 (-0.010) | 0.332 (+0.000) | 0.276 (-0.057) |
| Brattain | 1 | 0.272 | 0.240 (-0.032) | 0.283 (+0.012) | 0.258 (-0.014) |
| Brattain | 2 | 0.262 | 0.233 (-0.029) | 0.277 (+0.015) | 0.263 (+0.001) |
| Brattain | 3 | 0.244 | 0.221 (-0.023) | 0.255 (+0.011) | 0.243 (-0.001) |
| Buck | 1 | 0.210 | 0.198 (-0.013) | 0.205 (-0.005) | 0.175 (-0.036) |
| Buck | 2 | 0.244 | 0.233 (-0.011) | 0.241 (-0.003) | 0.213 (-0.032) |
| Buck | 3 | 0.245 | 0.236 (-0.009) | 0.244 (-0.001) | 0.217 (-0.028) |
| Chimney (not pre-fire) | 1 | 0.285 | 0.259 (-0.026) | 0.296 (+0.011) | 0.262 (-0.024) |
| Chimney (not pre-fire) | 2 | 0.268 | 0.243 (-0.025) | 0.283 (+0.015) | 0.257 (-0.011) |
| Chimney (not pre-fire) | 3 | 0.261 | 0.239 (-0.022) | 0.265 (+0.003) | 0.241 (-0.020) |
| Ferguson* | 1 | 0.315 | 0.296 (-0.019) | 0.333 (+0.018) | 0.275 (-0.040) |
| Ferguson* | 2 | 0.325 | 0.306 (-0.019) | 0.333 (+0.007) | 0.282 (-0.043) |
| Ferguson* | 3 | 0.334 | 0.316 (-0.019) | 0.335 (+0.001) | 0.283 (-0.051) |
| Pier* | 1 | 0.287 | 0.274 (-0.013) | 0.282 (-0.005) | 0.222 (-0.065) |
| Pier* | 2 | 0.300 | 0.286 (-0.014) | 0.293 (-0.007) | 0.244 (-0.056) |
| Pier* | 3 | 0.310 | 0.296 (-0.013) | 0.295 (-0.014) | 0.248 (-0.061) |

| Fire | Lead | Even rim ring | Rim of two windows | Rim, speed to the power 0.5 | Rim, yesterday's speed |
|---|---|---|---|---|---|
| Bear | 1 | 0.331 | 0.317 (-0.015) | 0.337 (+0.006) | 0.276 (-0.056) |
| Bear | 2 | 0.372 | 0.355 (-0.017) | 0.363 (-0.010) | 0.299 (-0.073) |
| Bear | 3 | 0.402 | 0.388 (-0.014) | 0.392 (-0.010) | 0.336 (-0.065) |
| Brattain | 1 | 0.296 | 0.263 (-0.033) | 0.317 (+0.020) | 0.292 (-0.004) |
| Brattain | 2 | 0.311 | 0.282 (-0.029) | 0.310 (-0.001) | 0.285 (-0.026) |
| Brattain | 3 | 0.322 | 0.300 (-0.022) | 0.315 (-0.007) | 0.293 (-0.029) |
| Buck | 1 | 0.290 | 0.270 (-0.020) | 0.304 (+0.014) | 0.283 (-0.007) |
| Buck | 2 | 0.333 | 0.313 (-0.020) | 0.339 (+0.007) | 0.316 (-0.017) |
| Buck | 3 | 0.355 | 0.340 (-0.015) | 0.356 (+0.001) | 0.332 (-0.023) |
| Chimney (not pre-fire) | 1 | 0.339 | 0.306 (-0.033) | 0.343 (+0.004) | 0.307 (-0.032) |
| Chimney (not pre-fire) | 2 | 0.341 | 0.306 (-0.036) | 0.345 (+0.003) | 0.314 (-0.028) |
| Chimney (not pre-fire) | 3 | 0.330 | 0.297 (-0.033) | 0.330 (+0.000) | 0.308 (-0.022) |
| Ferguson* | 1 | 0.335 | 0.313 (-0.022) | 0.361 (+0.026) | 0.305 (-0.030) |
| Ferguson* | 2 | 0.359 | 0.335 (-0.024) | 0.371 (+0.013) | 0.316 (-0.043) |
| Ferguson* | 3 | 0.376 | 0.351 (-0.025) | 0.379 (+0.002) | 0.321 (-0.055) |
| Pier* | 1 | 0.325 | 0.308 (-0.017) | 0.318 (-0.007) | 0.254 (-0.071) |
| Pier* | 2 | 0.364 | 0.344 (-0.020) | 0.360 (-0.004) | 0.302 (-0.062) |
| Pier* | 3 | 0.384 | 0.362 (-0.022) | 0.368 (-0.016) | 0.311 (-0.073) |

With no tolerance the half-power speed is a hair ahead of the even
ring at one day on five fires of six (handed the area: +0.00 to +0.03,
Pier −0.01) and level after that. That is the only trace of yesterday's
speed carrying over, and it is inside what the 375 m tolerance treats
as the same forecast.

**Where the shapes put their fire.** Share of the growth nearer the
rim that moved than the rest of the issuing edge, handed the observed
area:

| Fire | Lead | Observed fire | Even rim ring | Rim of two windows | Rim, speed to the power 0.5 | Rim, yesterday's speed |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.953 | 0.939 | 0.856 | 0.976 | 0.987 |
| Bear | 2 | 0.962 | 0.927 | 0.866 | 0.959 | 0.976 |
| Bear | 3 | 0.965 | 0.927 | 0.878 | 0.958 | 0.976 |
| Brattain | 1 | 0.997 | 0.931 | 0.804 | 0.978 | 0.989 |
| Brattain | 2 | 0.998 | 0.909 | 0.818 | 0.970 | 0.984 |
| Brattain | 3 | 0.998 | 0.907 | 0.839 | 0.968 | 0.980 |
| Buck | 1 | 0.822 | 0.905 | 0.766 | 0.955 | 0.968 |
| Buck | 2 | 0.805 | 0.856 | 0.732 | 0.900 | 0.917 |
| Buck | 3 | 0.793 | 0.823 | 0.715 | 0.867 | 0.883 |
| Chimney (not pre-fire) | 1 | 0.997 | 0.927 | 0.826 | 0.988 | 0.999 |
| Chimney (not pre-fire) | 2 | 0.994 | 0.903 | 0.804 | 0.972 | 0.989 |
| Chimney (not pre-fire) | 3 | 0.975 | 0.880 | 0.791 | 0.957 | 0.977 |
| Ferguson* | 1 | 0.974 | 0.938 | 0.851 | 0.984 | 0.996 |
| Ferguson* | 2 | 0.975 | 0.914 | 0.841 | 0.969 | 0.986 |
| Ferguson* | 3 | 0.969 | 0.896 | 0.829 | 0.955 | 0.971 |
| Pier* | 1 | 0.941 | 0.939 | 0.835 | 0.982 | 0.994 |
| Pier* | 2 | 0.940 | 0.908 | 0.825 | 0.961 | 0.978 |
| Pier* | 3 | 0.931 | 0.893 | 0.820 | 0.947 | 0.964 |

The speed shapes concentrate fire near the lit rim (96–100 % at one
day) and the two-day rim spreads it back onto edge that has stopped
(77–86 %). The real fire is at 82–100 %: as concentrated as the speed
shapes on Brattain, Chimney and Ferguson. So the speed shapes are not
wrong about *staying with the lit rim*; they are wrong about *which
part of it*.

**Predictions, scored** (written after the Bear pre-flight, which is
in TEST_PLAN v3.1):

| # | Prediction | Outcome |
|---|---|---|
| 1 | No shape passes the gate at any lead | held |
| 2 | Yesterday's speed is below the even rim ring at one day on at least four of six fires, on both areas | held (five handed the area, six on yesterday's growth) |
| 3 | The half-power speed is within 0.02 at one day on at least four fires, and below at three days on at least four | held (five; four: Bear, Buck, Ferguson by 0.002, Pier) |
| 4 | The two-day rim is within 0.03 on at least five fires at every lead, and more than 0.02 above on at most one | **half**: never above; but more than 0.03 below on Brattain and Chimney at one and two days, so within 0.03 on four, not five |

**Questions this raises, and what would answer them.**

1. *Why does yesterday's speed hurt?* The run of a head is an event,
   not a property of that piece of edge: it ran because of a wind
   shift, a slope it has now topped, or fuel it has now used. The day
   after, the fire's growth is spread along the lit rim far more
   evenly than its own run the day before. A speed shape puts nearly
   all its fire ahead of yesterday's head and starves the rest of the
   lit rim, which the real fire does not do.
2. *Why is a two-day rim worse?* Edge that did not move in the last
   window has mostly stopped for good. This is E61's "dead flanks stay
   dead", seen from the other side: one quiet day is enough to count a
   stretch of edge out.
3. *Then what is the 0.13–0.33 the even ring still misses?* Not the
   area (it is handed), not which edge is lit (the real fire's growth
   is 82–100 % nearest the lit rim), and not a persistence of speed.
   What is left: parts of the lit rim that go out overnight (the ring
   burns in front of them and is wrong), and parts that run much
   further than the rest for reasons a perimeter does not record.
   *Follow-up (E67):* count it. For every stretch of lit rim, did it
   have new fire in front of it the next day or not; how much of the
   ring's error is rim that went out against rim that out-ran the
   ring; and does anything we hold (how far it ran, slope ahead, fuel
   ahead, wind against its facing, how long that stretch has been
   alight) tell the two apart, fitted on four fires and tested on two.
4. *Is there information we do not hold that would say?* The satellite
   that drew the perimeters also records which part of the edge was
   hot at each pass. *Follow-up (DS-011, started):* the FEDS product's
   active fire line and 12-hourly perimeters on our grids.

**What this means.**

- The even rim ring on yesterday's growth stays the no-model
  forecaster. Three attempts to out-shape it with the fire's own
  history failed, one of them badly.
- The same idea does not go into the model's re-lighting.
- Persistence is spent: of the fire's own past, "which edge moved in
  the last window" and "how much it grew" carry the signal, and the
  finer detail (how fast each part, what moved the day before) does
  not.

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Even rim ring on yesterday's growth, one day ahead (no model) | Rim, yesterday's speed, same area, one day ahead (no model) | Rim of two windows, same area, one day ahead (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|
| Bear | 0.895 | 0.881 | 0.894 | 0.74 | 0.408 |
| Brattain | 0.864 | 0.860 | 0.859 | 0.69 | — |
| Buck | 0.931 | 0.926 | 0.929 | 0.61 | — |
| Chimney | 0.847 | 0.839 | 0.842 | 0.66 | — |
| Ferguson* | 0.893 | 0.888 | 0.890 | 0.52 | — |
| Pier* | 0.943 | 0.936 | 0.942 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

How to read it. All three columns are one-day forecasts from an
observed perimeter with no model; the published columns are fits or
long forecasts scored on the whole burned mask (E62 scores ours their
way).

**Disclosures.** Bear was run before the predictions were written and
they were written knowing its numbers (TEST_PLAN v3.1). The forecasters
are now grown two at a time in threads (`RAYON_NUM_THREADS=2`); the
E63 forecasters were checked unchanged on all six fires.

**Provenance.** `binary_git 2f2dbb5` on all six reports, clean tree at
batch start; 6 runs, one at a time, 959 s.
