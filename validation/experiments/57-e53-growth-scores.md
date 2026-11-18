# E53 — growth scores for the recommended configuration · FINDING — judged on new fire only, the model is under the lagged Circle everywhere, by more than half, even when re-seeded from yesterday's perimeter

_Round 8 (2026-11-17) · recommended ensemble, 32 members, seeds 0–4, two arms (`base`, `sc_all`), all six fires, committed scenarios · runner `exp_r8_e53.py` (`--table` rebuilds the tables) · results `exp53_growth_scores.json` · pre-registered TEST_PLAN v2.2 · ticket DS-009 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Cumulative IoU is mostly land that burned days ago, so it
rewards any forecast that keeps the old fire and says little about where
the new fire goes. This run scores only the cells that burned during
each window. On that footing the recommended ensemble overlaps the new
fire by 1–8 %. An evenly grown ring around yesterday's observed
perimeter (the lagged Circle) overlaps it by 17–28 %. Handing the model
yesterday's perimeter (`sc_all`) lifts it clearly on three fires and not
at all on the other three, and it stays under the lagged Circle on every
fire and every score. The model has shown no skill at placing new fire.

**Question.** Judged only on where the new fire goes, how does the
recommended ensemble compare with the Circle (same information: the
ignition, plus the true area) and, once re-seeded from yesterday's
observed perimeter, with the lagged Circle (same information:
yesterday's perimeter, plus the true area)?

**What we ran.** Bernoulli rule, 32 members, β 10, σ 0.2, immigrants
0.2, containment only, `assim` mode, seeds 0–4, six fires, the committed
(2022) scenarios, two arms:

- `base`: the recommended configuration. E33 itself, with the new
  `growth` block in each report.
- `sc_all`: the same with `SMC_STATE_CORRECTION=all`. After every
  observation each resampled member is rebuilt from the observed
  perimeter (E40b). This arm sees what the lagged Circle sees.

  > **Correction, 2026-11-18 ([E58](62-e58-recent-rim-void.md)).** That
  > description is wrong. Under `all` a member's grid is not rebuilt:
  > the observation is painted onto a copy of a parent's already-burned
  > grid. Whatever the member burned outside the observed perimeter
  > stays, and edge cells it had already burned are put out. So `sc_all`
  > is not "the model given the lagged Circle's start". The numbers
  > below stand; the reading "the model cannot place new fire even from
  > yesterday's perimeter" is not established by them. E59 runs a true
  > rebuild.

60 runs, one batch, 2 workers, 50 minutes. The committed map is used so
`base` is E33 with scores added; E52 carries the same scores on pre-fire
fuels and they differ little (its growth table).

**How growth is scored.** Target: cells observed burned at the end of a
window that were not burned at its start. Forecast growth: for a seeded
forecaster (`sc_all`, lagged Circle), its forecast minus yesterday's
observation; for a free-running one (`base`, Circle), its forecast minus
its own previous forecast. Each is that forecaster's own "new fire", so
the fairest comparison is each arm with its matching null: `base` with
the Circle, `sc_all` with the lagged Circle. All scores are pooled over windows, so big growth
days count for more. Tolerant F1 allows 375 m, the satellite product's
stated accuracy.

**Result.** Consensus: mean ± sd over five seeds. The nulls are
deterministic.

Growth IoU

| Fire | Circle | `base` | Lagged Circle | `sc_all` | `sc_all` as share of lagged Circle |
|---|---|---|---|---|---|
| Bear | 0.064 | 0.044 ± 0.006 | 0.278 | 0.085 ± 0.007 | 31 % |
| Brattain | 0.056 | 0.075 ± 0.002 | 0.246 | 0.055 ± 0.017 | 22 % |
| Buck | 0.081 | 0.079 ± 0.011 | 0.169 | 0.087 ± 0.007 | 51 % |
| Chimney | 0.047 | 0.028 ± 0.002 | 0.209 | 0.125 ± 0.014 | 60 % |
| Ferguson* | 0.035 | 0.012 ± 0.002 | 0.228 | 0.128 ± 0.007 | 56 % |
| Pier* | 0.060 | 0.058 ± 0.002 | 0.205 | 0.057 ± 0.005 | 28 % |

Tolerant F1 (within 375 m)

| Fire | Circle | `base` | Lagged Circle | `sc_all` |
|---|---|---|---|---|
| Bear | 0.422 | 0.366 ± 0.050 | 0.806 | 0.366 ± 0.023 |
| Brattain | 0.224 | 0.264 ± 0.010 | 0.560 | 0.161 ± 0.046 |
| Buck | 0.447 | 0.372 ± 0.030 | 0.617 | 0.494 ± 0.019 |
| Chimney | 0.161 | 0.121 ± 0.011 | 0.520 | 0.345 ± 0.033 |
| Ferguson* | 0.161 | 0.077 ± 0.012 | 0.609 | 0.417 ± 0.016 |
| Pier* | 0.304 | 0.299 ± 0.019 | 0.615 | 0.261 ± 0.019 |

Recall within a step (observed new fire the forecast burned in that
window or a neighbouring one)

| Fire | Circle | `base` | Lagged Circle | `sc_all` |
|---|---|---|---|---|
| Bear | 0.317 | 0.227 ± 0.023 | 0.442 | 0.619 ± 0.024 |
| Brattain | 0.373 | 0.383 ± 0.046 | 0.396 | 0.410 ± 0.007 |
| Buck | 0.277 | 0.258 ± 0.012 | 0.304 | 0.665 ± 0.017 |
| Chimney | 0.176 | 0.230 ± 0.048 | 0.357 | 0.485 ± 0.026 |
| Ferguson* | 0.161 | 0.081 ± 0.008 | 0.375 | 0.595 ± 0.013 |
| Pier* | 0.287 | 0.291 ± 0.018 | 0.353 | 0.720 ± 0.021 |

Mean |ln area ratio| (0 = right area; 0.2 ≈ 20 % off; the nulls are
handed the area and score 0)

| Fire | `base` | `sc_all` |
|---|---|---|
| Bear | 0.327 ± 0.109 | 0.291 ± 0.020 |
| Brattain | 0.249 ± 0.031 | 0.317 ± 0.084 |
| Buck | 0.201 ± 0.143 | 0.233 ± 0.027 |
| Chimney | 0.365 ± 0.053 | 0.249 ± 0.035 |
| Ferguson* | 0.446 ± 0.066 | 0.217 ± 0.015 |
| Pier* | 0.182 ± 0.048 | 0.342 ± 0.035 |

Cumulative IoU, for scale

| Fire | Circle | `base` | Lagged Circle | Lagged persistence | `sc_all` |
|---|---|---|---|---|---|
| Bear | 0.541 | 0.479 ± 0.015 | 0.912 | 0.902 | 0.698 ± 0.013 |
| Brattain | 0.450 | 0.416 ± 0.004 | 0.900 | 0.889 | 0.658 ± 0.057 |
| Buck | 0.670 | 0.590 ± 0.039 | 0.944 | 0.957 | 0.768 ± 0.018 |
| Chimney | 0.372 | 0.434 ± 0.012 | 0.867 | 0.882 | 0.707 ± 0.027 |
| Ferguson* | 0.373 | 0.344 ± 0.007 | 0.915 | 0.919 | 0.783 ± 0.012 |
| Pier* | 0.559 | 0.535 ± 0.003 | 0.946 | 0.953 | 0.693 ± 0.023 |

**Prediction vs result, clause by clause** (TEST_PLAN v2.2).

| Clause | Result |
|---|---|
| (1) `base` below the lagged Circle on growth IoU on all six, by more than half | **held**: 5–47 % of the lagged Circle |
| (1) the same on tolerant F1 | below on all six; **"by more than half" failed on Buck** (0.372 against 0.617, 60 %) |
| (2) `base` below the Circle on growth IoU on at least four of six | held as written (five). Bear, Chimney and Ferguson are well beyond 2 sd; Pier is below by 0.002 (1.1 sd); Buck is a tie; Brattain is above (+0.019) |
| (3) `sc_all` lifts growth IoU over `base` beyond 2 sd on at least four fires | **failed**: three (Bear, Chimney, Ferguson). Buck and Pier tie; Brattain falls |
| (3) `sc_all` does not reach the lagged Circle on any fire | **held**: 22–60 % of it |
| (4) mean \|ln area ratio\| worse than 0.2 on at least four fires | held: five (`base`; Pier 0.182 is the exception, Buck 0.201 only just) |

**What it means.**

- The pre-registered fork is settled. `sc_all` reaches the lagged Circle
  on tolerant F1 on no fire (best: Buck, 0.494 against 0.617), so the
  branch that would have moved active-front assimilation (DS-015) ahead
  does not apply. The work goes to the "where" inputs: the area-matched
  ladder (DS-008, E54), weather (DS-010) and spread rates (DS-012).
- Told exactly where the fire was yesterday and nothing about how much
  it will grow, the model places today's new fire worse than an even
  ring handed the area. Some of that gap is area, not shape: the model's
  area is off by a factor of 1.2–1.4 a window even when re-seeded, and
  the lagged Circle is given the area. E54's area-matched consensus separates the
  two.
- Re-seeding helps where the free-running model had drifted furthest
  (Ferguson 0.012 → 0.128, Chimney 0.028 → 0.125, Bear 0.044 → 0.085)
  and does nothing on Buck and Pier. On Brattain the re-seeded model
  reaches 22 % of the lagged Circle, its lowest share, with a seed
  spread several times `base`'s; Brattain is also where E48 found the
  wind input disagreeing with the station by 83–139° on the big days.
- Recall within a step is the one score where `sc_all` passes the
  lagged Circle (0.41–0.72 against 0.30–0.44). It is recall only: the
  re-seeded ensemble burns a wide band and covers most of what burns
  within a window either side. Its precision is what the tolerant F1
  shows. It is not a win.
- Cumulative IoU hid all of this. `sc_all` scores 0.66–0.78 cumulative
  while placing 6–13 % of new fire; lagged persistence, which predicts
  no growth at all, scores 0.88–0.96.

**Consequences, as pre-registered.** From E53 on, every results table
reports pooled growth IoU and tolerant F1 beside cumulative IoU, with
the lagged Circle as the floor.

**Questions this raises.**

1. How much of the gap to the lagged Circle is area and how much is
   shape? (E54, area-matched consensus.)
2. Which single input, added to an even ring, beats the ring? (E54,
   ladder rungs in lagged form.)
3. Why does re-seeding hurt on Brattain? Wind direction is the first
   suspect (E48); the ladder's wind rung on Brattain will show whether
   the wind input points the wrong way there.

**Verdict.** Finding. On new fire only, the recommended configuration is
under the lagged Circle by more than half on every fire, free-running or
re-seeded.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol). No published model on these fires reports a growth-only
score, a persistence null or an area-matched null, so the growth tables
above have no published column. The lagged-persistence column is what
"predict no growth" scores under a one-day-ahead protocol; a published
cumulative IoU without that null beside it cannot be read as placement
skill.

| Fire | Ours, `base` (one day ahead from ignition, learning as it goes) | Ours, `sc_all` (one day ahead from yesterday's perimeter) | Lagged persistence (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|
| Bear | 0.479 | 0.698 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.416 | 0.658 | 0.889 | 0.69 | — |
| Buck | 0.590 | 0.768 | 0.957 | 0.61 | — |
| Chimney | 0.434 | 0.707 | 0.882 | 0.66 | — |
| Ferguson | 0.344 | 0.783 | 0.919 | 0.52 | — |
| Pier | 0.535 | 0.693 | 0.953 | 0.69 | 0.525 |

Context, different fires: untuned ELMFIRE and FARSITE score mean
Jaccard 0.178 and 0.176 against final burn scars over a large set of US
fires (elmfire.io validation page).

**Provenance.** `binary_git a701931` on all 60 reports, clean tree.
1-minute load 4.11 at start, 4.56 at end. Raw reports in
`results/experiments/exp53_growth_scores/`, summary in
`exp53_growth_scores_summary.json`.
