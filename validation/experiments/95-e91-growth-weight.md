# E91 — weighting members on the day's growth · NEGATIVE — a filter that scores members on the overlap of their new fire with the observed new fire makes the model burn more, not less (raw-map skill −0.50 on unseen fires against the default's −0.28; 1.65 times the observed growth): with placement this poor, the member that burns everywhere overlaps best

_Round 9 (2026-11-19) · scan: 141 model runs (47 pre-fire FEDS fires of 2017–2019 × three settings, seed 0) · confirmation: 480 runs (96 scenarios × seeds 0–4) with the best growth-weighted arm, on the 44 fires of 2020–2021 against E88 (default) and E90 (prior floor 0.02) · `feds125_t12`, default forecast mode named, 32 members, `SMC_LEAD=3` · new: `Ensemble::assimilate_with` in the library (approved by the operator), `SMC_WEIGHT=growth` in the example · runner `exp_r9_e91.py`, comparison `diag_r9_e90_confirm.py` · results `exp91_scan/`, `exp90_confirm_growth_floor_b30/`, `exp91_confirm_tables.txt` · pre-registered TEST_PLAN v3.29 · ticket DS-046 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The filter has always weighted members by how well
their *whole* burned map overlaps the observed one, a score that a
little too much fire barely moves. The idea here was to weight on
what burned since the last observation, so that the filter could see
over-burn and select against it. It does the opposite. On the
training fires the growth-weighted model's raw map scores −0.60
where the default scores −0.21, and it is worse on all 47. With the
lower prior floor and a sharper filter it reaches −0.45. Confirmed on
the 44 unseen fires with five seeds: −0.50 against the default's
−0.28, forecast growth 1.65 times the observed against 1.19. The
gate fails on both counts, and three of four predictions with it. The
reason is arithmetic already met in E74. A member cannot know which
side of the fire runs. One that burns everywhere catches all of the
day's growth and scores (growth observed) / (growth it made); one
that burns the right amount in the wrong places scores far less. An
overlap score on new fire pays for burning the lot.

**Question.** Does a filter that sees over-burn stop the model
over-burning, without making it under-burn?

**What we ran.** `SMC_WEIGHT=growth`: a member's score is the IoU of
(its burned cells outside the previous observation) with (the
observed burned cells outside it); 1 for adding nothing on a day
nothing burned. It needs the filter to take a caller's score while
still recording the observation for the state correction, which the
library's `assimilate_scores` did not do; `Ensemble::assimilate_with`
does (new, unit-tested, the default path reproduces two stored
reports digit for digit).

**Result, the scan (47 training fires, seed 0, one observation
ahead).**

| Setting | Median Brier skill of the raw map (quartiles) | Fires above zero | Above the default on | Above the floor arm on | Growth the map expects / observed | Growth of the consensus mask / observed |
|---|---|---|---|---|---|---|
| Default (E88) | −0.214 (−0.429 to −0.107) | 3 | | | 1.23 | 1.10 |
| Prior floor 0.02 (E90) | +0.021 (−0.014 to +0.077) | 30 | 47 of 47 | | 0.70 | 0.45 |
| Growth weights | −0.602 (−0.915 to −0.373) | 0 | 0 of 47 | 0 of 47 | 1.99 | 1.77 |
| Growth weights, prior floor 0.02 | −0.469 (−0.612 to −0.230) | 1 | 5 of 47 | 0 of 47 | 1.73 | 1.70 |
| Growth weights, floor 0.02, `SMC_BETA=30` | −0.448 (−0.637 to −0.288) | 1 | 4 of 47 | 0 of 47 | 1.70 | 1.61 |

**Result, the confirmation (44 unseen fires, seeds 0–4).** The best
growth-weighted arm (floor 0.02, beta 30) against the default:

| Score | Lead | Default (E88) | Growth weights | Fires where growth weights are higher |
|---|---|---|---|---|
| Brier skill of the raw map (fires above zero) | 1 | −0.283 (7) | −0.504 (2) | 6 of 44 |
| | 2 | −0.331 (6) | −0.672 (1) | 6 of 44 |
| | 3 | −0.344 (9) | −0.629 (2) | 4 of 44 |
| Gain of distance × the model's probability over distance | 1 / 2 / 3 | +0.0039 / +0.0081 / +0.0076 | +0.0033 / +0.0026 / +0.0016 | 18 / 13 / 13 of 44 |
| Tolerant F1 (375 m), consensus mask | 1 | 0.443 | 0.414 | 10 of 44 |
| Cumulative IoU, consensus mask | 1 | 0.893 | 0.881 | 4 of 44 |
| Forecast growth / observed, consensus mask | 1 | 1.19 | 1.65 | 39 of 44 |

Gate: the raw map at least 0.03 above the floor arm's (+0.023) and
tolerant F1 within 0.01 of the default's (0.443). It is 0.53 below
the first and 0.029 below the second. Both fail. The growth-weighted
ensemble also tells a table *less* about place than the default
does, most of all at three days.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Growth weights with the default prior improve the raw map on at least 80 % of training fires and leave its median below zero | **failed**: worse on all 47 |
| 2 | Growth weights with the lower floor are the best arm, with mask growth between 0.7 and 1.3 of the observed | **failed**: beta 30 is marginally better; growth 1.6 to 1.7 |
| 3 | The gate passes | **failed** on both counts |
| 4 | What the map adds to distance stays between +0.002 and +0.008 at one day | held at one day (+0.0033); below it at three (+0.0016) |

**Why it burns more.** Take a day on which the fire adds 100 cells
on one side. A member that adds 100 cells spread all round the edge
catches perhaps 30 of them: IoU 30 / 170 = 0.18. A member that adds
300 cells all round catches 90: IoU 90 / 310 = 0.29. The second wins
the weight, every day. An overlap score can only favour the right
amount if the placement is good enough that extra cells cost more
than they catch, which is E74's threshold (about half the new cells
right) and the model is nowhere near it. The whole-map IoU, for all
its blindness, at least does not *pay* for over-burn.

**Questions this raises, and what would answer them.**

1. *Then hold members to the amount, not the place.* A score that
   compares only the number of new cells cannot be raised by burning
   everywhere. E92, registered after this scan and run next.
2. *Is the lower floor's gain (E90) real calibration?* Its mask
   forecasts half the observed growth. If a model with the *right*
   amount still scores below "no growth", the floor arm's skill is
   under-forecasting, not honesty. E92 answers this too.

**What this means.**

- The library hook works and stays: any member score can now drive
  the filter with the state correction intact.
- The obvious growth-aware weight is harmful. It should not be used,
  and it is a reminder that a score which looks at the right cells
  can still reward the wrong behaviour.
- The default weighting stays the default.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The ensemble
data-assimilation papers we hold for fire (Rochoux et al. 2015,
front-marker distance on a grass burn) update parameters and front
position from the distance between simulated and observed fronts,
which is a placement-and-amount measure in one; none weights members
on an overlap of new burned area, and none is scored as a
probability. PyTorchFire calibrates on the Jaccard overlap of the
whole burned area, the analogue of our default weight.

**Disclosures.** The scan's result was seen before E92 was
registered, and E92's design follows from it. The plan had no stop
rule, so the confirmation was run although the scan had already
settled the outcome. The tolerant-F1, cumulative-IoU and table-gain
rows of the confirmation were not in the plan's gate beyond tolerant
F1 and are shown in full. These are the 125 m FEDS scenarios.

**Provenance.** Library and example at `cb48a8d` (hook and
`SMC_WEIGHT=growth`); scan with binary `cb48a8d`… see reports'
`binary_git`; confirmation with binary `a9dacb7`; 141 runs in 14
minutes and 480 in 49, 2 workers.
