# E70 — does the satellite's active fire say which edge runs? · NEGATIVE — no: starting the ring from the edge near active-fire detections is 0.05–0.21 worse than starting it from the edge that moved, on every fire; pruning the moving edge to the part still hot is 0.04–0.13 worse; the detections mostly mark old fire still burning, not the front

_Round 9 (2026-11-19) · deterministic, no ensemble: `nulls` mode with `SMC_LEAD=3`, `SMC_TRUTH_LAG_H=34`, `SMC_HOT_REACH_M=750` · six fires, `prefire_lf2016` variant, `feds.json` beside each · 6 runs · runner `exp_r9_e70.py` (E64's tables; `--table` rebuilds them) · results `exp70_hot_rim.json`, raw reports in `exp70_hot_rim/` · pre-registered TEST_PLAN v3.6 · ticket DS-011 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E64 left one question about the no-model forecaster:
which part of the lit edge runs? The fire's own earlier perimeters do
not say. The satellite might: the FEDS product records, at every pass,
where active fire was detected. So the ring was started from the edge
near those detections instead of from the edge that moved in the last
day. Every version is worse, on every fire, at every lead. From the
whole edge near new fire pixels or near FEDS's active fire line:
0.05–0.21 worse. From the moving edge kept only where it is still hot
at the last passes, which was the version with a real chance: 0.04–0.13
worse, where I had predicted a tie. The plan said to take a second
look at the clock and the reach before dropping the input if that
happened. The clock is right. The detections are the problem: at the
pass that belongs to a mask, between 36 % and 77 % of new fire pixels
fall on ground our masks had as burned a day or more before. Night
detections mostly show where fire is still burning out, and only a
part of the front.

**Question.** Does starting the ring from the edge near the
satellite's active-fire detections place the next day's fire better
than starting it from the edge that moved?

**What we ran.** E63's and E64's forecasters plus five shapes, each
grown evenly from a chosen part of the issuing perimeter's edge, on
the observed area and on yesterday's growth. A mask's real time is its
label plus 34 h (E67); only passes up to 3 h after that are read.

| Name | The edge fire starts from |
|---|---|
| Even rim ring | the edge that burned in the last window (E63) |
| Edge near new fire pixels, last 24 h | the whole edge within 750 m of a new fire pixel in the passes of the day before the mask's real time |
| Edge near new fire pixels, last pass | the same, the last pass only |
| Edge near the active fire line, last 24 h | the whole edge within 750 m of FEDS's active fire line |
| Moving rim still hot, last 24 h / last pass | the edge that moved, kept only where it is within 750 m of a new fire pixel |

A shape with no hot edge at an issue falls back to the edge that
moved. The runner checked that every earlier forecaster is unchanged.

**Result, on yesterday's growth (the gate).** Tolerant F1 (375 m) on
fire since the forecast was issued; in brackets, the shape minus the
even rim ring.

| Fire | Lead | Even rim ring | Edge near new fire pixels, last 24 h | Edge near new fire pixels, last pass | Edge near the active fire line, last 24 h | Moving rim still hot, last 24 h | Moving rim still hot, last pass |
|---|---|---|---|---|---|---|---|
| Bear | 1 | 0.823 | 0.692 (-0.131) | 0.660 (-0.163) | 0.730 (-0.093) | 0.750 (-0.074) | 0.718 (-0.105) |
| Bear | 2 | 0.787 | 0.676 (-0.111) | 0.633 (-0.154) | 0.710 (-0.077) | 0.725 (-0.062) | 0.683 (-0.104) |
| Bear | 3 | 0.756 | 0.653 (-0.103) | 0.609 (-0.148) | 0.686 (-0.070) | 0.693 (-0.064) | 0.646 (-0.110) |
| Brattain | 1 | 0.627 | 0.468 (-0.160) | 0.487 (-0.140) | 0.517 (-0.110) | 0.512 (-0.115) | 0.521 (-0.106) |
| Brattain | 2 | 0.552 | 0.431 (-0.121) | 0.447 (-0.104) | 0.478 (-0.073) | 0.472 (-0.080) | 0.480 (-0.072) |
| Brattain | 3 | 0.498 | 0.408 (-0.090) | 0.422 (-0.076) | 0.448 (-0.050) | 0.442 (-0.056) | 0.448 (-0.049) |
| Buck | 1 | 0.742 | 0.550 (-0.192) | 0.559 (-0.183) | 0.638 (-0.104) | 0.649 (-0.093) | 0.640 (-0.102) |
| Buck | 2 | 0.753 | 0.564 (-0.189) | 0.558 (-0.195) | 0.647 (-0.106) | 0.650 (-0.103) | 0.632 (-0.121) |
| Buck | 3 | 0.727 | 0.550 (-0.177) | 0.536 (-0.191) | 0.623 (-0.104) | 0.630 (-0.097) | 0.606 (-0.120) |
| Chimney (not pre-fire) | 1 | 0.634 | 0.482 (-0.152) | 0.521 (-0.113) | 0.522 (-0.113) | 0.539 (-0.095) | 0.551 (-0.083) |
| Chimney (not pre-fire) | 2 | 0.548 | 0.430 (-0.118) | 0.467 (-0.081) | 0.467 (-0.081) | 0.470 (-0.078) | 0.488 (-0.060) |
| Chimney (not pre-fire) | 3 | 0.511 | 0.408 (-0.103) | 0.438 (-0.072) | 0.437 (-0.074) | 0.438 (-0.073) | 0.459 (-0.052) |
| Ferguson* | 1 | 0.755 | 0.602 (-0.153) | 0.612 (-0.143) | 0.645 (-0.111) | 0.684 (-0.071) | 0.677 (-0.079) |
| Ferguson* | 2 | 0.692 | 0.564 (-0.128) | 0.573 (-0.119) | 0.603 (-0.089) | 0.637 (-0.055) | 0.631 (-0.061) |
| Ferguson* | 3 | 0.657 | 0.548 (-0.109) | 0.557 (-0.100) | 0.587 (-0.070) | 0.615 (-0.042) | 0.611 (-0.046) |
| Pier* | 1 | 0.755 | 0.566 (-0.189) | 0.550 (-0.205) | 0.571 (-0.184) | 0.640 (-0.115) | 0.628 (-0.127) |
| Pier* | 2 | 0.710 | 0.544 (-0.166) | 0.528 (-0.182) | 0.557 (-0.154) | 0.617 (-0.093) | 0.588 (-0.123) |
| Pier* | 3 | 0.680 | 0.534 (-0.146) | 0.521 (-0.159) | 0.546 (-0.134) | 0.603 (-0.077) | 0.572 (-0.107) |

| Shape | Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |
|---|---|---|---|---|
| Edge near new fire pixels, last 24 h | 1 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near new fire pixels, last 24 h | 2 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near new fire pixels, last 24 h | 3 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near new fire pixels, last pass | 1 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near new fire pixels, last pass | 2 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near new fire pixels, last pass | 3 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near the active fire line, last 24 h | 1 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near the active fire line, last 24 h | 2 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Edge near the active fire line, last 24 h | 3 | none | Bear, Buck, Ferguson, Pier | no |
| Moving rim still hot, last 24 h | 1 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Moving rim still hot, last 24 h | 2 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Moving rim still hot, last 24 h | 3 | none | Bear, Brattain, Buck, Pier | no |
| Moving rim still hot, last pass | 1 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Moving rim still hot, last pass | 2 | none | Bear, Brattain, Buck, Ferguson, Pier | no |
| Moving rim still hot, last pass | 3 | none | Bear, Buck, Pier | no |

**Handed the observed area.**

| Fire | Lead | Even rim ring | Edge near new fire pixels, last 24 h | Edge near new fire pixels, last pass | Edge near the active fire line, last 24 h | Moving rim still hot, last 24 h | Moving rim still hot, last pass |
|---|---|---|---|---|---|---|---|
| Bear | 1 | 0.869 | 0.750 (-0.119) | 0.720 (-0.149) | 0.790 (-0.079) | 0.806 (-0.063) | 0.774 (-0.095) |
| Bear | 2 | 0.846 | 0.743 (-0.103) | 0.714 (-0.132) | 0.777 (-0.069) | 0.792 (-0.054) | 0.761 (-0.085) |
| Bear | 3 | 0.831 | 0.733 (-0.099) | 0.702 (-0.129) | 0.765 (-0.067) | 0.776 (-0.055) | 0.744 (-0.088) |
| Brattain | 1 | 0.666 | 0.540 (-0.126) | 0.564 (-0.102) | 0.573 (-0.093) | 0.589 (-0.077) | 0.602 (-0.064) |
| Brattain | 2 | 0.621 | 0.533 (-0.088) | 0.547 (-0.074) | 0.553 (-0.068) | 0.567 (-0.054) | 0.575 (-0.045) |
| Brattain | 3 | 0.608 | 0.537 (-0.070) | 0.550 (-0.058) | 0.556 (-0.052) | 0.564 (-0.044) | 0.572 (-0.035) |
| Buck | 1 | 0.858 | 0.660 (-0.198) | 0.660 (-0.198) | 0.750 (-0.109) | 0.793 (-0.065) | 0.787 (-0.071) |
| Buck | 2 | 0.866 | 0.645 (-0.221) | 0.674 (-0.193) | 0.766 (-0.100) | 0.769 (-0.097) | 0.762 (-0.104) |
| Buck | 3 | 0.861 | 0.641 (-0.221) | 0.662 (-0.199) | 0.764 (-0.097) | 0.768 (-0.093) | 0.760 (-0.102) |
| Chimney (not pre-fire) | 1 | 0.699 | 0.542 (-0.156) | 0.583 (-0.116) | 0.576 (-0.123) | 0.604 (-0.095) | 0.620 (-0.079) |
| Chimney (not pre-fire) | 2 | 0.642 | 0.504 (-0.138) | 0.539 (-0.103) | 0.545 (-0.097) | 0.552 (-0.090) | 0.566 (-0.076) |
| Chimney (not pre-fire) | 3 | 0.600 | 0.453 (-0.146) | 0.489 (-0.111) | 0.504 (-0.096) | 0.494 (-0.106) | 0.518 (-0.082) |
| Ferguson* | 1 | 0.783 | 0.629 (-0.154) | 0.639 (-0.144) | 0.672 (-0.112) | 0.711 (-0.072) | 0.702 (-0.081) |
| Ferguson* | 2 | 0.734 | 0.603 (-0.131) | 0.614 (-0.120) | 0.643 (-0.091) | 0.678 (-0.057) | 0.671 (-0.063) |
| Ferguson* | 3 | 0.707 | 0.592 (-0.115) | 0.604 (-0.103) | 0.632 (-0.075) | 0.664 (-0.043) | 0.660 (-0.047) |
| Pier* | 1 | 0.810 | 0.595 (-0.215) | 0.603 (-0.207) | 0.603 (-0.207) | 0.687 (-0.123) | 0.681 (-0.129) |
| Pier* | 2 | 0.788 | 0.596 (-0.191) | 0.606 (-0.182) | 0.608 (-0.180) | 0.680 (-0.108) | 0.666 (-0.121) |
| Pier* | 3 | 0.771 | 0.587 (-0.184) | 0.612 (-0.159) | 0.605 (-0.166) | 0.664 (-0.107) | 0.665 (-0.107) |

**Where the shapes put their fire.** Share of growth nearer the edge
that moved than the rest of the issuing edge, handed the observed
area:

| Fire | Lead | Observed fire | Even rim ring | Edge near new fire pixels, last 24 h | Edge near new fire pixels, last pass | Edge near the active fire line, last 24 h | Moving rim still hot, last 24 h | Moving rim still hot, last pass |
|---|---|---|---|---|---|---|---|---|
| Bear | 1 | 0.953 | 0.939 | 0.771 | 0.784 | 0.791 | 0.941 | 0.940 |
| Bear | 2 | 0.962 | 0.927 | 0.800 | 0.811 | 0.817 | 0.929 | 0.929 |
| Bear | 3 | 0.965 | 0.927 | 0.822 | 0.831 | 0.835 | 0.927 | 0.928 |
| Brattain | 1 | 0.997 | 0.931 | 0.796 | 0.846 | 0.818 | 0.914 | 0.933 |
| Brattain | 2 | 0.998 | 0.909 | 0.816 | 0.859 | 0.832 | 0.896 | 0.920 |
| Brattain | 3 | 0.998 | 0.907 | 0.838 | 0.870 | 0.850 | 0.900 | 0.919 |
| Buck | 1 | 0.822 | 0.905 | 0.589 | 0.611 | 0.658 | 0.866 | 0.864 |
| Buck | 2 | 0.805 | 0.856 | 0.594 | 0.647 | 0.683 | 0.808 | 0.810 |
| Buck | 3 | 0.793 | 0.823 | 0.599 | 0.645 | 0.689 | 0.787 | 0.792 |
| Chimney (not pre-fire) | 1 | 0.997 | 0.927 | 0.747 | 0.821 | 0.771 | 0.905 | 0.924 |
| Chimney (not pre-fire) | 2 | 0.994 | 0.903 | 0.754 | 0.821 | 0.783 | 0.872 | 0.893 |
| Chimney (not pre-fire) | 3 | 0.975 | 0.880 | 0.741 | 0.815 | 0.771 | 0.844 | 0.877 |
| Ferguson* | 1 | 0.974 | 0.938 | 0.747 | 0.785 | 0.826 | 0.938 | 0.941 |
| Ferguson* | 2 | 0.975 | 0.914 | 0.751 | 0.789 | 0.826 | 0.916 | 0.920 |
| Ferguson* | 3 | 0.969 | 0.896 | 0.749 | 0.785 | 0.821 | 0.898 | 0.905 |
| Pier* | 1 | 0.941 | 0.939 | 0.714 | 0.732 | 0.747 | 0.922 | 0.876 |
| Pier* | 2 | 0.940 | 0.908 | 0.726 | 0.755 | 0.755 | 0.897 | 0.871 |
| Pier* | 3 | 0.931 | 0.893 | 0.734 | 0.766 | 0.765 | 0.885 | 0.868 |

**The second look (added after the run, as the plan required).** Is
34 h the right clock for the *detections*, and what do they mark? For
each candidate lag, every new fire pixel in the 12 h up to a mask's
label plus that lag, sorted by our own masks
(`diag_r9_detection_clock.py`): **old** = inside the mask before
(burned before our last window); **current** = in our last window's
growth; **ahead** = outside the mask, burns later in our truth;
**never** = outside our final mask.

| Fire | +10 h: old / current / ahead / never (pixels) | +22 h: old / current / ahead / never (pixels) | +34 h: old / current / ahead / never (pixels) | +46 h: old / current / ahead / never (pixels) | +58 h: old / current / ahead / never (pixels) |
|---|---|---|---|---|---|
| Bear | 42% / 1% / 0% / 56% (973) | 29% / 2% / 0% / 69% (2270) | 38% / 8% / 2% / 52% (890) | 20% / 5% / 2% / 74% (2665) | 24% / 9% / 8% / 60% (1035) |
| Brattain | 84% / 10% / 0% / 6% (895) | 79% / 14% / 0% / 7% (1729) | 43% / 41% / 10% / 6% (893) | 37% / 42% / 14% / 7% (1722) | 23% / 21% / 50% / 6% (855) |
| Buck | 86% / 3% / 1% / 10% (272) | 82% / 7% / 1% / 10% (802) | 62% / 22% / 3% / 12% (273) | 65% / 17% / 7% / 10% (764) | 47% / 18% / 21% / 15% (233) |
| Chimney (not pre-fire) | 81% / 13% / 1% / 6% (595) | 77% / 16% / 0% / 7% (969) | 36% / 44% / 13% / 6% (616) | 43% / 35% / 14% / 7% (975) | 14% / 26% / 53% / 7% (525) |
| Ferguson* | 91% / 4% / 0% / 5% (2662) | 89% / 7% / 0% / 5% (4271) | 69% / 21% / 5% / 5% (2669) | 68% / 21% / 6% / 5% (4269) | 49% / 22% / 24% / 5% (2606) |
| Pier* | 91% / 4% / 2% / 4% (618) | 84% / 8% / 1% / 7% (1076) | 77% / 13% / 6% / 4% (618) | 62% / 23% / 9% / 7% (1042) | 61% / 17% / 17% / 4% (565) |

Read across a row. At +10 and +22 h nearly everything is "old": those
passes are a day behind the mask. At +34 h "current" jumps (to 41–44 %
on Brattain and Chimney) and "ahead" is still small (2–13 %). At +58 h
"ahead" jumps (17–53 % on five fires; Bear 8 %): that pass sees the
next day's fire. So the
mask's real time is the pass at about +34 h, as E67 found, and E70
read the right passes. The afternoon pass at +46 h adds little that is
ahead (2–14 %): the day's run comes after it and is seen at night.
(Bear's "never" is the rest of the North Complex inside its grid.)

What the row at +34 h also says: even at the right pass, 36–77 % of
detections are on old ground. A pass sees fire that is hot when it
goes over, wherever that is. Heavy fuel behind the front burns for
days; the front itself may have laid down by 3 am. An edge chosen by
nearness to those pixels is drawn toward the fire's interior and
flanks, and a moving rim pruned by them loses the stretches that
moved in the afternoon and were quiet at the pass. The fall-back
also matters less than it might: a fire has only 273 to 2,669 such
pixels over all its passes at that lag, so many issues have few
detections near any edge.

**Predictions, scored** (written after the Ferguson pre-flight of the
three whole-edge shapes, TEST_PLAN v3.6):

| # | Prediction | Outcome |
|---|---|---|
| 1 | The three whole-edge shapes below the even rim ring at one day on at least five of six fires, on both areas | held (all six, by 0.09–0.21 on yesterday's growth) |
| 2 | No shape passes the gate at any lead | held; every shape fails it from the wrong side |
| 3 | The two pruned shapes within 0.03 of the even rim ring at one day on at least four fires | **failed**: none within 0.03; 0.07–0.13 below on all six |
| 4 | Among the whole-edge shapes the active fire line is best on at least four fires at one day | held (all six) |

I expected pruning to be harmless at worst, on the reasoning that it
only removes edge the satellite did not see burning. It removes edge
that burned in the afternoon and ran again the next day.

**Questions this raises, and what would answer them.**

1. *Would the afternoon pass do better than the night pass?* It is
   the one nearer the burning hours, and it is 12 h before the mask's
   time, so reading it is not looking ahead. The "last 24 h" shapes
   already include it and are no better than "last pass". Not
   followed up.
2. *Is fire radiative power the missing weight?* A pixel's power says
   how hard it is burning; the front should be the hottest. `feds.json`
   carries it per pixel. *Possible follow-up:* keep only the top third
   of pixels by power at the last two passes. Low expectation after
   this result; not scheduled.
3. *Is the product's 12-hourly perimeter itself a better truth for
   the rim?* A ring started from the edge that moved in the last
   *12* hours (FEDS perimeter at the mask's pass minus the one before)
   instead of our 24. This uses the product for timing, not for heat.
   *Follow-up, worth one run:* it needs the truth and FEDS on one
   clock, which E67 now gives.

**What this means.**

- Active-fire detections do not go into the no-model forecaster or
  the model's re-lighting.
- "The edge that moved in the last window" has now beaten the fire's
  own finer history (E64), the right day's wind (E68) and the
  satellite's active fire (here) as the place to start a forecast.
- The clock from E67 is confirmed by a second, independent count.

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Even rim ring on yesterday's growth, one day ahead (no model) | Moving rim still hot at the last pass, same area, one day ahead (no model) | Edge near new fire pixels, same area, one day ahead (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|
| Bear | 0.895 | 0.883 | 0.880 | 0.74 | 0.408 |
| Brattain | 0.864 | 0.860 | 0.854 | 0.69 | — |
| Buck | 0.931 | 0.927 | 0.923 | 0.61 | — |
| Chimney | 0.847 | 0.836 | 0.825 | 0.66 | — |
| Ferguson* | 0.893 | 0.888 | 0.881 | 0.52 | — |
| Pier* | 0.943 | 0.937 | 0.934 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

How to read it. All columns of ours are one-day forecasts from an
observed perimeter with no model; the published columns are fits or
long forecasts scored on the whole burned mask (E62 scores ours their
way).

**Disclosures.** Ferguson was run before the predictions were written
for the three whole-edge shapes (numbers in TEST_PLAN v3.6); the two
pruned shapes were added after that pre-flight and before any run of
them. The detection count was made after the gate was scored, because
the plan called for it on this outcome. The reach of 750 m was fixed
before the run and not varied.

**Provenance.** `binary_git 019e42f` on all six reports, clean tree at
batch start; 6 runs, one at a time, 1,047 s.
