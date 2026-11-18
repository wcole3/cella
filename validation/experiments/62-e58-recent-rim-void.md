# E58 — re-light only the rim that moved · VOID — the two arms are the same run: the engine never rebuilt a member's grid, so the new switch had nothing to act on. The code's own description of re-seeding, and ours in E53 and E57, was wrong

_Round 8 (2026-11-17/18) · recommended ensemble, 32 members, seeds 0–4, two arms (`sc_all`, `sc_recent`), all six fires, `prefire_lf2016` variant · runner `exp_r8_e58.py` (`--table` rebuilds the tables) · results `exp58_recent_rim.json` · pre-registered TEST_PLAN v2.9 · ticket DS-030 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E57 found that new fire starts beside the previous day's
new fire, and I wrote that the model, when re-seeded from an observed
perimeter, sets the whole rim burning. E58 was meant to test the fix:
light only the rim that moved. The two arms came out identical to the
last digit on all 30 pairs of runs. That is not a result about fire; the
switch did nothing. The reason is that the ensemble never rebuilt
anybody's grid. Every member, immigrants included, starts each window
as a copy of a parent's already-burned grid with the observation
painted over it. A cell seen in an earlier observation is already
burned there, so it is never on the "rim" and there was no old rim to
leave unlit. The experiment is void. What it uncovered matters more
than what it was for: the arm we have been calling "the model started
from yesterday's perimeter" was not that.

**What was run.** As pre-registered: `SMC_STATE_CORRECTION=all` with
and without `SMC_SEED_RIM=recent`, five seeds, six fires, 60 runs.

**What came out.** Every score of `sc_recent` equals `sc_all` exactly,
per seed. The one usable column is `sc_all` itself, now on the pre-fire
fuel map (E53 had it on the committed map):

| Fire | Lagged barrier ring | Lagged active ring | `sc_all`, tolerant F1 on new fire | `sc_all`, growth IoU | `sc_all`, cumulative IoU | Lagged persistence, cumulative IoU |
|---|---|---|---|---|---|---|
| Bear | 0.811 | 0.869 | 0.337 ± 0.016 | 0.074 ± 0.004 | 0.649 ± 0.012 | 0.902 |
| Brattain | 0.556 | 0.663 | 0.132 ± 0.023 | 0.045 ± 0.008 | 0.620 ± 0.033 | 0.889 |
| Buck | 0.621 | 0.856 | 0.483 ± 0.026 | 0.080 ± 0.007 | 0.736 ± 0.018 | 0.957 |
| Chimney (not pre-fire) | 0.531 | 0.696 | 0.405 ± 0.021 | 0.151 ± 0.009 | 0.750 ± 0.017 | 0.882 |
| Ferguson* | 0.627 | 0.782 | 0.432 ± 0.028 | 0.134 ± 0.012 | 0.792 ± 0.016 | 0.919 |
| Pier* | 0.624 | 0.809 | 0.239 ± 0.022 | 0.054 ± 0.006 | 0.701 ± 0.024 | 0.953 |

**Why the arms are identical.** Found by printing what the re-seeding
saw on Chimney: on every call, every rim cell was "new".

1. In the ensemble's resampling step each child's grid is a clone of a
   resampled parent's grid. That holds for immigrants too. The grid has
   been stepped; it is not the scenario's starting grid.
2. The wildfire driver then paints the observation on top. A cell the
   observation covers becomes burning if it is *still fuel in that
   grid* and has an unobserved fuel neighbour, and burned otherwise.
   Cells the observation does not cover are left alone.
3. So a cell covered by an earlier observation was painted then, is not
   fuel now, and cannot be rim now. The rim that gets lit under `all`
   was always only the newly observed cells the member had not reached
   by itself. The switch asked for exactly that and changed nothing.

The comment on the driver's re-seeding function said the grid arrives
"never stepped", "exactly the scenario's original fuel/inert layout".
It does not, under any setting. I took the comment's word in E53 and
E57 and did not check it against the engine.

**What `sc_all` actually does**, which is not what E40b, E53 or E57
said:

- Whatever a member burned *outside* the observed perimeter stays
  burned, and stays burning if it was burning. Nothing clears it. Over
  two or three weeks a member carries all its past over-prediction.
- A cell on the true edge that the member had already burned is set to
  burned, not burning. Where the member was right about the edge, its
  fire is put out. It carries on from the places where it was wrong:
  the newly observed cells it had missed, and its own fire outside the
  perimeter.

That is why `sc_all`'s cumulative IoU is 0.62–0.79 where "yesterday's
map, unchanged" scores 0.88–0.96, and it is a large part of why its
new-fire scores are a quarter to three quarters of a plain ring's.

**Corrections to earlier write-ups** (notes added in each file):

- E53 described `sc_all` as "each resampled member is rebuilt from the
  observed perimeter. This arm sees what the lagged Circle sees." It
  sees more than that and worse: its own accumulated error. E53's
  comparison of `sc_all` with the lagged Circle stands as numbers, but
  not as "the model, given the same start as the lagged Circle".
- E57 said the re-seeding "sets the whole rim burning: the model is
  handed the plain ring's assumption". Wrong. The conclusion it was
  used for (the model does not use which flank is alive) is not
  established by that argument and is what E59 tests properly.
- E40 and E40b ("state correction") tested painting, not rebuilding.
  Their verdicts are about that.

**Against the predictions.** None of the four can be scored: the arms
do not differ. Prediction (1), that `sc_recent` would beat `sc_all` on
four fires, rested on a mechanism that was not there.

**What changes in the code.**

- New setting `SMC_STATE_CORRECTION=fresh` (`StateCorrection::Fresh`):
  the child's grid is first put back, cell for cell, to the grid the
  ensemble was built from, and then seeded from the observation. A true
  rebuild. `all` and `immigrants` are unchanged, so earlier runs
  reproduce.
- `SMC_SEED_RIM=recent` stays; it is meaningful only with `fresh`, and
  the docs now say so.
- The wrong comments are corrected in the driver, the engine and the
  example.

**Next: E59** (TEST_PLAN v2.10), the experiment E58 was meant to be:
rebuild from yesterday's perimeter with the whole rim lit, and with
only the rim that moved lit, beside `sc_all` and the lagged rings.

**Verdict.** Void as a test of its question. Finding: no arm of the
model has ever been started cleanly from yesterday's observed
perimeter.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, observation painted on the member's own grid (`sc_all`; one day ahead) | Lagged persistence (no model, predicts no growth) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|
| Bear | 0.649 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.620 | 0.889 | 0.69 | — |
| Buck | 0.736 | 0.957 | 0.61 | — |
| Chimney | 0.750 | 0.882 | 0.66 | — |
| Ferguson* | 0.792 | 0.919 | 0.52 | — |
| Pier* | 0.701 | 0.953 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet,
held-out fires, new growth only, 12 h: PR-AUC 0.071 against a
ring-distance null's 0.037.

**Provenance.** `binary_git dd15d6b` on all 60 reports, clean tree; 51
minutes at 2 workers. Raw reports in
`results/experiments/exp58_recent_rim/`.
