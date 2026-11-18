# E62 — our model under two published protocols · FINDING — scored their way, our parameters-only model is below the neural CA on all six fires and level with PyTorchFire; "the last perimeter seen" beats both papers' numbers and ours

_Round 8 (2026-11-18) · 32 members, seeds 0–4 · six fires on the committed layers (LANDFIRE 2022, post-fire) and on `prefire_lf2016` · 140 runs · runner `exp_r8_e62.py` (`--table` rebuilds every table) · results `exp62_published_protocols.json`, raw reports in `exp62_published_protocols/` · pre-registered TEST_PLAN v2.14 · ticket DS-021 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Two papers report scores on our fires, each under its
own protocol and neither with a no-model row. We ran our model under
both. Under the neural-CA paper's protocol (learn from days 1–10,
forecast days 11–20, score the mean cumulative IoU over all 20), our
model run the way theirs runs, parameters learned and the fire never
redrawn, scores 0.34–0.58 against their 0.52–0.74: below on all six
fires, and below the Circle on five. Rebuilt daily from the mapped
perimeter through day 10 it scores 0.71–0.84, above their number on
five. But a forecaster that only repeats the last perimeter it was
allowed to see scores 0.72–0.88 on the same 20 days: above the
published number on all six fires and above our rebuilt model on
four. Under PyTorchFire's protocol (fit to the days you are scored on)
ours scores 0.547 on Bear and 0.535 on Pier against their 0.408 and
0.525, and the Circle beats all four. All five predictions held. The
plain reading: on cumulative IoU neither published number, nor ours,
is evidence of skill until it is set beside "nothing changes".

**Question.** Scored the way each paper scores, where does our model
land, and where do the no-model rows land?

**What we ran.**

(a) *Neural-CA protocol* (Zhenirovskyy et al. 2026). Their network is
fitted to days 1–10 of all six fires and then forecasts days 11–20
with frozen parameters; the score is the mean cumulative IoU over the
20 daily masks. Ours: `assim` mode with `SMC_ASSIM_UNTIL=10` and
`SMC_MAX_DAYS=20`, so the ensemble learns from the first ten
perimeters and sees nothing after. Two arms, six fires, five seeds,
two sets of layers (120 runs):

| Arm | What it does |
|---|---|
| `nca_none` | parameters learned on days 1–10; no member's fire is ever redrawn (`SMC_STATE_CORRECTION=none`). The closest we have to what their model does |
| `nca_rebuilt` | the default forecast mode: through day 10 every day starts from the last observed perimeter; from day 10 it runs free. It sees more than their model does on days 1–10, and is labelled so |

(b) *PyTorchFire protocol* (Xia and Cheng 2025). Four parameters are
calibrated per fire on the daily masks the run is then scored on, the
run is free from the ignition, and one score per run is reported, the
mean IoU over its days. Ours: `evolve` mode with the fit window equal
to the scored window, Bear 9 days and Pier 19, five fits each, two
sets of layers (20 runs).

No-model rows on the same days: the Circle handed each day's observed
area, and the last perimeter the forecaster was allowed to see
(yesterday's on days 1–10, day 10's after that).

Differences that remain. Ours learns each fire alone and on line, so
its day-k score on days 1–10 is a one-day forecast; theirs is a joint
fit scored on the days it was fitted to. Days are observation indices;
Chimney has 15. The committed layers are the ones both papers' inputs
come from and were mapped after the fires (rule 7 label: post-fire
inputs).

**Result, neural-CA protocol, the paper's layers.**

| Fire | Days | Neural CA, published (days 1-20) | Ours, parameters learned days 1-10 (days 1-20) | Ours, rebuilt daily through day 10 (days 1-20) | Circle, handed each day's area (days 1-20) | Last perimeter seen (days 1-20) | Ours, parameters only (days 11-20) | Ours, rebuilt (days 11-20) | Circle (days 11-20) | Day-10 perimeter, unchanged (days 11-20) |
|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 20 | 0.74 | 0.469 ± 0.016 | 0.713 ± 0.055 | 0.543 | 0.816 | 0.432 ± 0.027 | 0.705 ± 0.106 | 0.531 | 0.874 |
| Brattain | 20 | 0.69 | 0.412 ± 0.008 | 0.835 ± 0.003 | 0.450 | 0.827 | 0.398 ± 0.015 | 0.934 ± 0.007 | 0.435 | 0.961 |
| Buck | 20 | 0.61 | 0.582 ± 0.013 | 0.799 ± 0.017 | 0.675 | 0.881 | 0.572 ± 0.022 | 0.835 ± 0.031 | 0.730 | 0.895 |
| Chimney | 15 | 0.66 | 0.428 ± 0.024 | 0.821 ± 0.005 | 0.372 | 0.827 | 0.385 ± 0.060 | 0.870 ± 0.016 | 0.265 | 0.926 |
| Ferguson* | 20 | 0.52 | 0.336 ± 0.004 | 0.758 ± 0.003 | 0.378 | 0.719 | 0.368 ± 0.010 | 0.761 ± 0.004 | 0.403 | 0.688 |
| Pier* | 20 | 0.69 | 0.537 ± 0.005 | 0.821 ± 0.017 | 0.566 | 0.870 | 0.550 ± 0.011 | 0.850 ± 0.033 | 0.568 | 0.888 |

- `nca_none` is below the published mean on all six fires, by 0.03
  (Buck) to 0.28 (Brattain), and below the Circle on five (Chimney is
  above).
- `nca_rebuilt` is above the published mean on five (Bear is 0.03
  below, with a wide spread between seeds).
- "Last perimeter seen" is above the published mean on all six, by
  0.08–0.27, and above `nca_rebuilt` on Bear, Buck and Pier and level
  with it on Chimney; `nca_rebuilt` is ahead on Ferguson (+0.04) and
  Brattain (+0.01).
- On days 11–20, ten days with nothing new seen, the day-10 perimeter
  left unchanged scores 0.69–0.96. Neither of our arms beats it except
  `nca_rebuilt` on Ferguson (0.761 against 0.688), the one fire that
  kept growing enough for a frozen map to fall behind.

The paper's other claim on these fires is an IoU above 0.6 on each of
the three days after the fitted window, for four fires:

| Fire | Neural CA, published | Ours, parameters only | Ours, rebuilt | Day-10 perimeter, unchanged |
|---|---|---|---|---|
| Bear | > 0.6 | 0.447 ± 0.021 | 0.795 ± 0.029 | 0.937 |
| Brattain | > 0.6 | 0.399 ± 0.014 | 0.946 ± 0.002 | 0.962 |
| Buck | not claimed | 0.586 ± 0.021 | 0.861 ± 0.018 | 0.924 |
| Chimney | > 0.6 | 0.384 ± 0.060 | 0.898 ± 0.009 | 0.938 |
| Ferguson* | not claimed | 0.404 ± 0.002 | 0.855 ± 0.001 | 0.830 |
| Pier* | > 0.6 | 0.572 ± 0.010 | 0.896 ± 0.011 | 0.957 |

The day-10 perimeter, unchanged, scores 0.94–0.96 on those four fires
over those three days. Our parameters-only arm does not reach 0.6 on
any of them; our rebuilt arm does on all, and is under the unchanged
perimeter on all but Ferguson.

**Result, the same on pre-fire fuels.**

| Fire | Days | Neural CA, published (days 1-20) | Ours, parameters learned days 1-10 (days 1-20) | Ours, rebuilt daily through day 10 (days 1-20) | Circle, handed each day's area (days 1-20) | Last perimeter seen (days 1-20) | Ours, parameters only (days 11-20) | Ours, rebuilt (days 11-20) | Circle (days 11-20) | Day-10 perimeter, unchanged (days 11-20) |
|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 20 | 0.74 | 0.482 ± 0.015 | 0.703 ± 0.027 | 0.543 | 0.816 | 0.464 ± 0.025 | 0.704 ± 0.053 | 0.531 | 0.874 |
| Brattain | 20 | 0.69 | 0.410 ± 0.003 | 0.827 ± 0.003 | 0.450 | 0.827 | 0.396 ± 0.006 | 0.923 ± 0.006 | 0.435 | 0.961 |
| Buck | 20 | 0.61 | 0.629 ± 0.019 | 0.750 ± 0.029 | 0.675 | 0.881 | 0.649 ± 0.036 | 0.758 ± 0.059 | 0.730 | 0.895 |
| Chimney (not pre-fire) | 15 | 0.66 | 0.435 ± 0.015 | 0.827 ± 0.006 | 0.372 | 0.827 | 0.393 ± 0.035 | 0.884 ± 0.018 | 0.265 | 0.926 |
| Ferguson* | 20 | 0.52 | 0.325 ± 0.004 | 0.758 ± 0.004 | 0.378 | 0.719 | 0.354 ± 0.007 | 0.761 ± 0.007 | 0.403 | 0.688 |
| Pier* | 20 | 0.69 | 0.518 ± 0.011 | 0.823 ± 0.019 | 0.566 | 0.870 | 0.527 ± 0.019 | 0.842 ± 0.037 | 0.568 | 0.888 |

| Fire | Neural CA, published | Ours, parameters only | Ours, rebuilt | Day-10 perimeter, unchanged |
|---|---|---|---|---|
| Bear | > 0.6 | 0.480 ± 0.014 | 0.772 ± 0.019 | 0.937 |
| Brattain | > 0.6 | 0.396 ± 0.007 | 0.940 ± 0.004 | 0.962 |
| Buck | not claimed | 0.662 ± 0.034 | 0.812 ± 0.029 | 0.924 |
| Chimney (not pre-fire) | > 0.6 | 0.390 ± 0.041 | 0.908 ± 0.008 | 0.938 |
| Ferguson* | not claimed | 0.385 ± 0.008 | 0.860 ± 0.001 | 0.830 |
| Pier* | > 0.6 | 0.546 ± 0.017 | 0.900 ± 0.010 | 0.957 |

The picture is the same. Each arm's 20-day mean moves by less than
0.02 between the two sets of layers on every fire but Buck, where it
moves by 0.05 in opposite directions for the two arms.

**Result, PyTorchFire protocol.**

| Fire | Days | Layers | PyTorchFire, best calibrated run (published) | Ours, consensus, mean ± sd over five fits | Ours, best of five fits | Ours, mean single member | Circle, handed each day's area |
|---|---|---|---|---|---|---|---|
| Bear | 9 | committed | 0.408 | 0.547 ± 0.001 | 0.548 | 0.536 ± 0.005 | 0.555 |
| Bear | 9 | prefire | 0.408 | 0.551 ± 0.002 | 0.554 | 0.537 ± 0.007 | 0.555 |
| Pier* | 19 | committed | 0.525 | 0.535 ± 0.007 | 0.544 | 0.486 ± 0.009 | 0.567 |
| Pier* | 19 | prefire | 0.525 | 0.493 ± 0.009 | 0.503 | 0.468 ± 0.007 | 0.567 |

Fitted in-sample, ours is 0.14 above their best run on Bear and level
on Pier with the paper's layers. On pre-fire fuels Pier drops to
0.493, under their number: the post-fire map shows Pier's burn scar
(E52), and an in-sample fit can use it. The Circle is above every
cell.

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | `nca_none`, paper's layers: below the published 20-day mean on at least five of six | **Held.** All six |
| 2 | `nca_rebuilt`, paper's layers: above the published mean on at least four of six | **Held.** Five; Bear is 0.03 below |
| 3 | On days 11–20 neither arm beats the unchanged day-10 perimeter on more than one fire | **Held.** One: `nca_rebuilt` on Ferguson |
| 4 | PyTorchFire protocol, paper's layers: above the published best run on Bear by more than 0.05, within 0.05 on Pier, below the Circle on both | **Held.** +0.139, +0.010, and 0.008 and 0.032 under the Circle |
| 5 | The two sets of layers give the same picture: each arm's 20-day mean differs by less than 0.03 on at least four of the five pre-fire fires | **Held.** Four for each arm; Buck differs by 0.05 |

Bear's PyTorchFire-protocol score for seed 0 (0.547) was seen in the
pre-flight before prediction 4 was written.

**What it means.**

- **Like for like, the neural CA scores higher than our model.** Run
  as a parameters-only model under their protocol, ours is 0.03–0.28
  below their published mean on every fire, on the same layers. Two
  things favour them and this run cannot size either: their days 1–10
  are scored on the perimeters they were fitted to, where ours are
  one-day forecasts; and their days 11–20 are not published
  separately. Even so, a gap of 0.15–0.28 on five fires is large. A
  network with a parameter for every cell can learn where a fire
  goes; our handful of genes cannot.
- **Neither number shows forecasting skill.** A forecaster with no
  model, repeating the last perimeter it saw, scores above the
  published neural-CA mean on all six fires. The paper reports no
  such row. Its 72-hour claim (IoU above 0.6) is a bar the unchanged
  day-10 perimeter clears at 0.94–0.96.
- **What a daily restart buys is the restart.** `nca_rebuilt` is
  0.22–0.42 above `nca_none`, and on four fires no better than the
  perimeters it was handed. That is E53's lesson again: on cumulative
  IoU, seeing a recent map is nearly the whole score.
- **Ferguson is the exception worth keeping.** It is the one fire
  where our rebuilt model's ten-day free run (0.761) beats the frozen
  day-10 map (0.688) and the last-seen row over 20 days (0.758 against
  0.719). It is also the fire whose growth points downwind (E57).
- **PyTorchFire's in-sample fit and ours are the same kind of result:**
  a few parameters fitted to the scored days land just under a disc of
  the right size. Neither is evidence about the spread rule.
- **The fuel map's vintage barely matters to these scores** except
  where an in-sample fit can use the scar (Pier, PyTorchFire
  protocol), as E52 found.

**Consequences, as pre-registered.** These rows go into the
published-results table as the like-for-like rows it lacked (round
report, "Published results beside ours"). Predictions 1 and 2 both
held, so the registered reading applies: the gap between our rebuilt
arm and the neural CA on its own score is what a daily restart buys,
not model skill; and (3) says neither model's days 11–20 are shown to
beat doing nothing, ours by measurement and theirs for want of the
row.

**Questions this raises.**

1. Would the neural CA beat "last perimeter seen" on a growth-only
   score? Its code is public; running it under our nulls is DS-019's
   kind of test and is not started.
2. Our parameters-only model is far under theirs. Is that per-cell
   parameters (theirs can learn where, ours cannot), or the joint fit
   across fires? A per-cell rate field learned from the first ten
   days is a different model family from ours and worth a look under
   rule 9.
3. Why do Bear's `nca_rebuilt` seeds spread so widely after day 10
   (sd 0.106)?

**Verdict.** Finding. Under the neural-CA protocol our like-for-like
arm is below the published score on all six fires; under PyTorchFire's
it is above on Bear and level on Pier. A no-model row beats every one
of those numbers.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours under the neural-CA protocol: parameters learned on days 1-10, days 1-20 scored (committed layers) | Ours, same protocol, rebuilt daily through day 10 | Last perimeter seen, same protocol (no model) | Ours under PyTorchFire's protocol: fitted in-sample, mean over its days (committed layers) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.469 | 0.713 | 0.816 | 0.547 | 0.74 | 0.408 |
| Brattain | 0.412 | 0.835 | 0.827 | — | 0.69 | — |
| Buck | 0.582 | 0.799 | 0.881 | — | 0.61 | — |
| Chimney | 0.428 | 0.821 | 0.827 | — | 0.66 | — |
| Ferguson* | 0.336 | 0.758 | 0.719 | — | 0.52 | — |
| Pier* | 0.537 | 0.821 | 0.870 | 0.535 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-
out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance
null's 0.037.

How to read it. The first, second and fourth columns are now like for
like with the published columns to their right: same fires, same days,
same metric, and for the first and fourth the same kind of model use.
The third column is the row neither paper prints.

**Provenance.** `binary_git aa55736` on all 140 reports, clean tree;
140 runs, 2 workers, 12,209 s.
