# E60 — slope, wind and spread rates from the rim that moved · FINDING — once the starting line is right, no rate adds placement skill on any fire with a pre-fire map; Buck's "physics signal" from earlier rounds was the flank in disguise

_Round 8 (2026-11-18) · deterministic, `nulls` mode, no ensemble · eight rim rungs, lagged form, six fires, `prefire_lf2016` variant with `layers.json` and `weather.json` · runner `exp_r8_e60.py` (`--table` rebuilds every table) · results `exp60_rim_ladder.json` · pre-registered TEST_PLAN v2.12 · ticket DS-031 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Earlier in this round slope, wind and Rothermel spread
rates were each tested by letting the whole of yesterday's fire edge
spread, and none beat a plain ring. Then E57 and E59 showed the whole
edge is the wrong place to start: most of it is dead. So we asked
again, starting only from the part of the edge that moved. The answer
is the same, and cleaner. Started from the right place, a ring with no
rates at all scores 0.67–0.87 within 375 m. No rate improves on it by
the bar (0.05) on any fire with a pre-fire map; most make it slightly
worse. Buck, where every rate had seemed to help by 0.08–0.11, now
shows nothing: those rates had been steering fire toward the live
flank by accident. Slope helps on two fires by 0.04–0.05, just under
the bar. Wind helps nowhere, including Ferguson.

**Question.** With the starting line fixed, does slope, wind or a
physical spread rate add placement skill?

**What we ran.** Eight rungs, each handed yesterday's observed
perimeter and today's area. Fire starts only from the recent rim: the
cells of yesterday's fire that burned the day before and touch unburned
ground. (That is what the model lights under `SMC_SEED_RIM=recent`.)

| Rung | Spread rate |
|---|---|
| `rim` | 1 everywhere: the base |
| `rim_slope` | the model's slope table |
| `rim_wind` | the E41 ellipse, ERA5 day wind |
| `rim_ros_fuel` | Rothermel, fuel only |
| `rim_ros_slope` | Rothermel, fuel and slope |
| `rim_ros` | Rothermel, fuel, slope and ERA5 day wind |
| `rim_hwind` | the E41 ellipse hour by hour, HRRR |
| `rim_ros_hm` | Rothermel with hourly HRRR wind and dead fuel moisture |

All 318 rung-by-form-by-fire cells of E55, E56 and E57 came out
identical in this run.

**Result, the gate.** Pooled tolerant F1 on new fire; each rate rung as
a difference from `rim`. Bar 0.05.

| Fire | Plain ring (`barrier`) | `active` (E57) | `rim` | `rim_slope` | `rim_wind` | `rim_ros_fuel` | `rim_ros_slope` | `rim_ros` | `rim_hwind` | `rim_ros_hm` |
|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 0.811 | 0.869 | 0.869 | **−0.060** | −0.007 | +0.001 | −0.028 | −0.029 | −0.016 | −0.029 |
| Brattain | 0.556 | 0.663 | 0.666 | +0.006 | −0.030 | +0.009 | +0.043 | +0.002 | **−0.052** | −0.023 |
| Buck | 0.621 | 0.856 | 0.858 | −0.011 | −0.004 | −0.003 | −0.009 | −0.010 | −0.026 | −0.017 |
| Chimney (not pre-fire) | 0.531 | 0.696 | 0.699 | +0.048 | −0.016 | +0.015 | +0.048 | **+0.057** | −0.002 | +0.046 |
| Ferguson* | 0.627 | 0.782 | 0.783 | +0.007 | +0.016 | +0.006 | −0.003 | −0.000 | +0.006 | −0.008 |
| Pier* | 0.624 | 0.809 | 0.810 | −0.012 | +0.005 | −0.016 | −0.035 | −0.033 | +0.005 | **−0.053** |
| Pre-fire fires above / below | | | | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 1 | 0 / 1 |

Needed to pass: above on three of five pre-fire fires, below on none.
No rung is above on any of the five. The one cell over the bar is on
Chimney, whose fuel map post-dates the fire.

On exact-cell growth IoU (bar 0.02) the Rothermel rungs that read slope
or wind are below `rim` on four or five of the five pre-fire fires, and
fuel alone on one; `rim_wind` ties on all five; the only cells above are `rim_ros_slope` on Brattain (+0.027) and
`rim_slope` on Chimney (+0.036).

**The same rate from two starting lines.** Tolerant F1: from the whole
perimeter minus the plain ring (E54–E56), then from the recent rim
minus `rim`.

| Fire | Slope table | ERA5 wind ellipse | Rothermel fuel | Rothermel fuel + slope | Rothermel + ERA5 wind | Hourly wind ellipse | Rothermel + hourly weather |
|---|---|---|---|---|---|---|---|
| Bear | −0.072 / −0.060 | −0.006 / −0.007 | +0.006 / +0.001 | −0.032 / −0.028 | −0.032 / −0.029 | −0.013 / −0.016 | −0.032 / −0.029 |
| Brattain | −0.001 / +0.006 | −0.018 / −0.030 | +0.006 / +0.009 | +0.039 / +0.043 | +0.003 / +0.002 | −0.041 / −0.052 | −0.020 / −0.023 |
| Buck | **+0.077 / −0.011** | +0.038 / −0.004 | **+0.093 / −0.003** | **+0.103 / −0.009** | **+0.105 / −0.010** | +0.031 / −0.026 | **+0.110 / −0.017** |
| Chimney (not pre-fire) | +0.056 / +0.048 | −0.044 / −0.016 | +0.026 / +0.015 | +0.087 / +0.048 | +0.086 / +0.057 | −0.027 / −0.002 | +0.068 / +0.046 |
| Ferguson* | +0.049 / +0.007 | +0.025 / +0.016 | +0.005 / +0.006 | +0.005 / −0.003 | +0.008 / −0.000 | +0.015 / +0.006 | −0.003 / −0.008 |
| Pier* | +0.004 / −0.012 | +0.015 / +0.005 | −0.033 / −0.016 | −0.063 / −0.035 | −0.065 / −0.033 | +0.016 / +0.005 | −0.109 / −0.053 |

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | `rim` within 0.03 of `active` on at least five of six | **Held.** Within 0.003 on all six |
| 2 | No rate rung passes the gate | **Held.** None is above on any pre-fire fire |
| 3 | Slope helps where growth runs uphill: `rim_ros_slope` above `rim` by 0.02 on at least two of Brattain, Chimney, Ferguson; not on Bear or Buck | **Held.** Brattain +0.043, Chimney +0.048; Ferguson −0.003; Bear −0.028, Buck −0.009 |
| 4 | Wind helps on Ferguson (above by 0.02) and on at most one other fire | **Failed.** +0.016 and +0.006 on Ferguson; nowhere else either |
| 5 | On Pier every Rothermel rim rung is below `rim` by more than 0.05 | **Failed on size.** All four are below, by 0.016–0.053; only the hourly one passes 0.05 |

**What it means.**

- **Beyond the flank, these inputs do not say where a day's fire
  goes.** That was true from the whole perimeter and is true from the
  rim. It no longer has the excuse that the base was wrong.
- **Buck's signal was the flank.** In E55 and E56 every physical rung
  gained 0.08–0.11 on Buck and I called it the one fire where physics
  showed something within 375 m. From the rim the same rates give
  −0.003 to −0.017. On Buck the slow fuels and the downhill side
  happened to lie along the dead flank, so the rates kept fire off it.
  It was the right answer for a reason that does not transfer.
- **The hard and the soft way of using the flank are the same
  forecaster.** `rim` and `active` agree to 0.003 on every fire.
- **Slope is a real, small, fire-specific effect.** +0.04–0.05 on
  Brattain and Chimney, where E57's count found growth running uphill;
  −0.03 to −0.06 on Bear, where it did not. A single slope rule cannot
  be right for both. The model's version of the rule is the harsher of
  the two on Bear (−0.060 against −0.028).
- **Wind is not a day-scale placement input on these fires**, at
  either resolution, from either starting line. Ferguson's growth does
  point downwind on average (E57), but a wind-shaped ring from the
  live rim gains 0.016 there.
- **Pier's Rothermel penalty halves from the rim** (−0.033 against
  −0.065) but keeps its sign: the surface model still steers fire the
  wrong way there.
- **For the model: do not add rates to the kernel.** Handed the area,
  the rebuilt model already equals `rim` (E59 part 2). E60 says the
  rates on offer would not lift a forecaster above that.

**Consequences, as pre-registered.** No rung passes, and (3) holds: the
inputs carry signal that differs from fire to fire. Per v2.12 the place
for that is the model's learned genes (a slope-strength gene that can
go to zero or change with the fire), judged on the holdout fires. Wind
does not earn a gene on this evidence. Rothermel rates stay out.

**Questions this raises.**

1. With the flank known, what is left to predict is *how far* each
   part of the live rim runs. Is that in the two-day history (a
   segment that ran yesterday runs today)? It needs no new data.
2. Would a slope-strength gene learned per fire help Brattain without
   hurting Bear? The rebuilt model already learns genes daily.
3. Crown fire is still untested (DS-013); Pier keeps pointing at it.
4. The ceiling: the rim ring scores 0.67–0.87 within 375 m. How much
   of the remainder is observation noise in a 375 m product?

**Verdict.** Finding. Started from the rim that moved, slope, wind and
Rothermel rates do not pass the ladder.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, rebuilt daily, only the rim that moved lit (one day ahead; E59) | Lagged persistence (no model, predicts no growth) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|
| Bear | 0.836 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.889 | 0.69 | — |
| Buck | 0.869 | 0.957 | 0.61 | — |
| Chimney | 0.855 | 0.882 | 0.66 | — |
| Ferguson* | 0.882 | 0.919 | 0.52 | — |
| Pier* | 0.922 | 0.953 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet,
held-out fires, new growth only, 12 h: PR-AUC 0.071 against a
ring-distance null's 0.037.

How to read it. This experiment's scores are on new fire only and have
no published counterpart on these fires; the cumulative table is
carried for continuity and reads as in E59 (the high numbers are the
one-day protocol, not the model). What E60 adds to the comparison with
physical simulators such as ELMFIRE and FARSITE is a reason for their
low untuned scores that is not about their physics: run from an
ignition or a whole perimeter, any spread model lights flanks that are
no longer burning.

**Close-out of the rates question (ticket DS-031, task 3, 2026-11-18).**
The ticket's next step after this ladder was to put the arrival-time
rule and Rothermel rates into the rebuilt model and test them against
`fresh_recent`. It was not run: this experiment was its gate and no
rung passed. The model's own slope and fuel terms are already in
`fresh_recent`, and E59 part 2 found that handed the area it equals
the rate-free ring from the moving rim. What the per-fire slope signal
here suggests instead is a slope strength learned per fire, judged on
the holdout fires; that is listed in the round report, not built.

**Provenance.** `binary_git 89b0c21` on all six reports, clean tree.
Raw reports in `results/experiments/exp60_rim_ladder/`. A first launch
on `11a9b15` was stopped on its first fire by the runner's own check:
with the hourly rungs on, growth scores were being filed under the
wrong rung names (forecast masks and arm names in different orders,
since `7e3c00f`). Fixed in `89b0c21`. E57 ran with the hourly rungs off
and E56 before the bug existed; both reproduce exactly here.
