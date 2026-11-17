# E51 — the uniform-fuel control · FINDING — the fuel map's pattern is worth nothing on five fires and 0.016 on Pier

_Round 8 (2026-11-17) · recommended ensemble, 32 members, seeds 0–4, two arms, all six fires · runner `exp_r8_e51.py` · results `exp51_uniform_fuel.json` · pre-registered TEST_PLAN v2.0 · ticket DS-028 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E50 found the fuel map is from after the fires. Before
replacing it, we asked what it has been worth: the recommended
configuration was run on the committed scenarios and again with every
fuel class given the same factor, so the map's spatial pattern is gone
and nothing else changes. On five fires the two arms tie. On Pier the
uniform arm loses 0.016 (5.3 of Pier's very small sd). Across six
rounds, the fuel map has told this model almost nothing about where
fire goes — and Pier, the one fire where it helped, is one of the two
where the post-fire map leans toward the fire's own footprint.

**Question.** What is the spatial pattern of the dataset's fuel map
worth to the recommended configuration?

**What we ran.** Bernoulli rule, 32 members, β 10, σ 0.2, immigrants
0.2, containment only, `assim` mode, seeds 0–4, six fires, two arms:

- `lf2022`: the committed scenarios (LANDFIRE 2022 fuel classes with the
  first-guess factors: grass 1.2, grass-shrub 1.0, shrub 0.9, timber
  understory 0.8, slash 0.7, timber litter 0.5).
- `uniform`: the `uniform_fuel` variant (`make_fuel_variants.py`). Every
  class gets that fire's burnable-cell mean factor (Bear 0.714, Brattain
  0.901, Buck 0.696, Chimney 0.927, Ferguson 0.826, Pier 0.881), so a
  given `p0` means the same average ignition probability. Unburnable
  cells, ignition, terrain, wind and truth are identical.

60 runs, one batch, 2 workers, 49 minutes.

**Reproduction clause.** The dataset was re-fetched and re-converted on
2026-11-17, so the `lf2022` arm is also the process-rule-1 re-run of
E33. It reproduces E33 to three decimals on every fire, mean and sd
(largest difference 0.11 sd, Brattain). The clause is met.

**Result.** Mean one-window-ahead consensus IoU over five seeds; sd is
the `lf2022` arm's own.

| Fire | `lf2022` mean ± sd | `uniform` mean ± sd | Difference | In `lf2022` sd | Verdict | Circle |
|---|---|---|---|---|---|---|
| Bear | 0.479 ± 0.015 | 0.478 ± 0.015 | −0.001 | −0.08 | tie | 0.541 |
| Brattain | 0.416 ± 0.004 | 0.412 ± 0.005 | −0.003 | −0.88 | tie | 0.450 |
| Buck | 0.590 ± 0.039 | 0.610 ± 0.023 | +0.020 | +0.50 | tie | 0.670 |
| Chimney | 0.434 ± 0.012 | 0.432 ± 0.007 | −0.002 | −0.17 | tie | 0.372 |
| Ferguson* | 0.344 ± 0.007 | 0.337 ± 0.012 | −0.006 | −0.86 | tie | 0.373 |
| Pier* | 0.535 ± 0.003 | 0.519 ± 0.008 | −0.016 | −5.32 | **beyond 2 sd (loss)** | 0.559 |

\* holdout. The Pier loss is 4.1 standard errors of the difference, so
it is not an artefact of Pier's small sd. Brier scores move by less than
0.005 on every fire and in no consistent direction.

**Prediction vs result, clause by clause** (TEST_PLAN v2.0).

| Clause | Result |
|---|---|
| `uniform` ties `lf2022` on at least four of six | **held**: five |
| loses beyond 2 sd on none | **failed**: Pier |
| Bear gains beyond 1 sd | **failed**: tie (−0.08 sd) |
| Ferguson and Chimney tie or gain | held: both tie |
| Pier and Buck tie or lose, by less than 2 sd | Buck held (tie); **Pier failed** (−5.3 sd) |
| Brattain ties | held |

**What it means.**

- By the pre-registered reading (ties or beats on five or six fires),
  the fuel map has contributed no "where" skill, and every conclusion
  that leaned on fuel class is flagged for re-test on pre-fire fuels.
  That covers the veg-factor ordering itself, the fuel-line experiments
  (E23) and spotting by fuel.
- Pier is the exception, and it fits the scar reading: Pier is where the
  2022 map leans most toward the footprint (mean factor 0.927 inside
  against 0.876 in the ring; on the 2016 map it is 0.727 against 0.830,
  the other way). If the 0.016 is the scar and not vegetation, the
  pre-fire arm (E52) should lose it. That is E52's Pier clause.
- The "lean" reading did not predict Bear. Bear has the largest lean
  against the footprint in the 2022 map (0.591 against 0.690) and
  removing it changed nothing. A 15 % difference in mean ignition
  probability between inside and ring is evidently not enough to move
  this model: the filter's learned `p0` soaks it up (final mean `p0`
  0.19 with the map, 0.25 without, on Bear).
- None of this says fuel does not matter to fire. It says six classes
  with guessed multipliers of 0.5–1.2 on a Bernoulli ignition
  probability do not carry it.

**Questions this raises.**

1. Does Pier's 0.016 survive on pre-fire fuels? (E52.)
2. Would a wider spread of factors, or per-fuel-code spread rates with
   moisture (DS-012), carry signal where these do not? E37's
   illumination varied `p0` and never the factor ordering.
3. Is the model insensitive to *any* per-cell multiplier of this size,
   including slope and wind? The area-matched ladder (DS-008) asks that
   directly.

**Verdict.** Finding. The fuel map's pattern is worth nothing to the
recommended configuration on five fires and 0.016 IoU on Pier.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, `lf2022` (one day ahead, learning as it goes) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|
| Bear | 0.479 | 0.74 | 0.408 |
| Brattain | 0.416 | 0.69 | — |
| Buck | 0.590 | 0.61 | — |
| Chimney | 0.434 | 0.66 | — |
| Ferguson | 0.344 | 0.52 | — |
| Pier | 0.535 | 0.69 | 0.525 |

Context, different fires: untuned ELMFIRE and FARSITE score mean
Jaccard 0.178 and 0.176 against final burn scars over a large set of US
fires (elmfire.io validation page). No published row reports a
persistence or area-matched null.

**Provenance.** `binary_git a1d734d` on all 60 reports, clean tree.
1-minute load 1.07 at start, 6.15 at end. Dataset re-fetched
2026-11-17; scenarios converted at `b12785f`. Raw reports in
`results/experiments/exp51_uniform_fuel/`, summary in
`exp51_uniform_fuel_summary.json`.
