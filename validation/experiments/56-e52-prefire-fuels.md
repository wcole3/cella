# E52 — the recommended configuration on pre-fire fuels · FINDING — six fuel classes with guessed factors carry no "where" signal at either vintage; Pier's gain was the scar

_Round 8 (2026-11-17) · recommended ensemble, 32 members, seeds 0–4, one arm (`prefire`, the `prefire_lf2016` scenario variant), all six fires · runner `exp_r8_e52.py` · results `exp52_prefire_fuel.json` · compared against `exp51_uniform_fuel.json` (both arms) · pre-registered TEST_PLAN v2.1 · ticket DS-028 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E50 found the dataset's fuel map was made after the fires
and shows their scars. Here the same model runs on LANDFIRE's 2016 map,
made before five of the six fires. It ties the uniform-fuel control
(E51) on every fire: a map with no pattern at all does as well as the
real pre-fire one. Against the post-fire map it loses on Pier by 0.019
(3.5 standard errors), which is the 0.016 that E51 found the post-fire
map was worth there. That gain was the scar. From here the pre-fire map
is the working input, because the post-fire one is not a valid input
(TEST_PLAN section 8, rule 7), and the question of whether fuel can tell
this model where fire goes moves to per-fuel-code spread rates (DS-012).

**Question.** With fuels as mapped before the fire, do the six fuel
classes and their first-guess factors tell the model anything about
where the fire goes?

**What we ran.** Bernoulli rule, 32 members, β 10, σ 0.2, immigrants
0.2, containment only, `assim` mode, seeds 0–4, six fires, one arm:

- `prefire`: the `prefire_lf2016` variant (`make_fuel_variants.py`).
  Fuel class per cell from LANDFIRE 2016 Remap, fetched by
  `fetch_landfire.py`; the same six classes and first-guess factors as
  the committed scenarios; ignition, terrain, wind and truth unchanged.

30 runs, one batch, 2 workers, 24 minutes. Compared with E51's two arms
(`lf2022`, the committed post-fire map; `uniform`, every class given the
fire's mean factor), run earlier the same day on the same scenarios.

Chimney 2016 has no pre-fire map (LANDFIRE 2016 already includes that
fire). It is run and reported, and counted in no conclusion below.

**Result.** Mean one-window-ahead consensus IoU over five seeds. sd is
E51's `lf2022` five-seed sd, the pre-registered noise floor. SE is the
standard error of the difference between the two arms' means.

| Fire | `lf2022` | `uniform` | `prefire` | `prefire` − `uniform` (sd / SE) | `prefire` − `lf2022` (sd / SE) | Circle |
|---|---|---|---|---|---|---|
| Bear | 0.479 ± 0.015 | 0.478 ± 0.015 | 0.490 ± 0.014 | +0.012 (+0.79 / +1.3) tie | +0.010 (+0.71 / +1.2) tie | 0.541 |
| Brattain | 0.416 ± 0.004 | 0.412 ± 0.005 | 0.411 ± 0.005 | −0.001 (−0.26 / −0.3) tie | −0.004 (−1.13 / −1.6) beyond 1 sd | 0.450 |
| Buck | 0.590 ± 0.039 | 0.610 ± 0.023 | 0.626 ± 0.011 | +0.016 (+0.42 / +1.5) tie | +0.036 (+0.93 / +2.0) tie | 0.670 |
| Chimney (not pre-fire) | 0.434 ± 0.012 | 0.432 ± 0.007 | 0.438 ± 0.012 | +0.006 (+0.47 / +0.9) tie | +0.004 (+0.31 / +0.5) tie | 0.372 |
| Ferguson* | 0.344 ± 0.007 | 0.337 ± 0.012 | 0.331 ± 0.009 | −0.006 (−0.81 / −0.9) tie | −0.012 (−1.67 / −2.5) beyond 1 sd | 0.373 |
| Pier* | 0.535 ± 0.003 | 0.519 ± 0.008 | 0.516 ± 0.012 | −0.003 (−0.94 / −0.5) tie | −0.019 (−6.29 / −3.5) **beyond 2 sd** | 0.559 |

\* holdout. Brier score against `lf2022`: better on Bear (0.049 against
0.051) and Buck (0.041 against 0.047), worse on Ferguson (0.147 against
0.138) and Pier (0.113 against 0.109), within 0.001 on Brattain and
Chimney.

Growth scores (new fire only, TEST_PLAN v2.2; `lf2022` values are E53's
`base` arm, the same configuration on the committed map). The lagged
Circle is the floor: yesterday's observed perimeter grown evenly to
today's true area.

| Fire | Growth IoU, `lf2022` | Growth IoU, `prefire` | Circle | Lagged Circle | Tolerant F1, `lf2022` | Tolerant F1, `prefire` | Circle | Lagged Circle |
|---|---|---|---|---|---|---|---|---|
| Bear | 0.044 ± 0.006 | 0.041 ± 0.003 | 0.064 | 0.278 | 0.366 ± 0.050 | 0.326 ± 0.039 | 0.422 | 0.806 |
| Brattain | 0.075 ± 0.002 | 0.072 ± 0.004 | 0.056 | 0.246 | 0.264 ± 0.010 | 0.258 ± 0.019 | 0.224 | 0.560 |
| Buck | 0.079 ± 0.011 | 0.101 ± 0.007 | 0.081 | 0.169 | 0.372 ± 0.030 | 0.414 ± 0.041 | 0.447 | 0.617 |
| Chimney (not pre-fire) | 0.028 ± 0.002 | 0.027 ± 0.002 | 0.047 | 0.209 | 0.121 ± 0.011 | 0.118 ± 0.008 | 0.161 | 0.520 |
| Ferguson* | 0.012 ± 0.002 | 0.011 ± 0.002 | 0.035 | 0.228 | 0.077 ± 0.012 | 0.068 ± 0.007 | 0.161 | 0.609 |
| Pier* | 0.058 ± 0.002 | 0.051 ± 0.005 | 0.060 | 0.205 | 0.299 ± 0.019 | 0.288 ± 0.024 | 0.304 | 0.615 |

On new fire only, the map vintage moves Buck up (growth IoU +0.022,
2 sd) and Pier down (−0.007, 3.5 of its small sd) and nothing else.
Both maps leave the model far under the lagged Circle everywhere.

**Prediction vs result, clause by clause** (TEST_PLAN v2.1; five
pre-fire fires).

| Clause | Result |
|---|---|
| `prefire` within 2 sd of `uniform` on at least four of five | **held**: five of five, all within 1 sd |
| Bear gains beyond 1 sd over `lf2022` | **failed**: right direction, +0.71 sd |
| Pier loses beyond 1 sd | **held**: −6.3 sd, −3.5 SE |
| Ferguson ties | **failed**: −1.67 sd (−2.5 SE) |
| Brattain ties | **failed**, narrowly: −1.13 sd on a 0.004 difference (−1.6 SE) |
| Buck ties or gains | held: tie, +0.93 sd (+2.0 SE) |
| `prefire` beats the Circle on no fire where `lf2022` did not | held: Chimney only, as before |

**What it means.**

- By the pre-registered reading (within 2 sd of `uniform` on four or
  five fires), six classes with guessed factors are not a "where" signal
  at any vintage. E51 said the post-fire pattern was worth nothing on
  five fires; this says the pre-fire pattern is worth nothing on five of
  five.
- Pier's 0.016 from the post-fire map (E51) does not survive on the
  pre-fire map: `prefire` sits with `uniform` (0.516 and 0.519), both
  under `lf2022` (0.535). The one fire where the fuel map had helped was
  helped by a map that already knew the footprint.
- The post-fire map sits above both other arms on Brattain, Ferguson
  and Pier, by 0.004–0.019. That is what a leak would look like, but
  only Pier's is beyond 2 sd; Ferguson's is 2.5 SE against `prefire` and
  0.9 SE against `uniform`, so it is not established.
- The "lean" reading (mean factor inside the final perimeter against the
  ring outside predicts the direction of the change) is dropped, as
  pre-registered. It called Pier and Buck, missed the size on Bear here
  and Bear's direction in E51, and predicted ties on Ferguson and
  Brattain that came out as small losses.
- Buck's seed spread fell from 0.039 to 0.011. E33 traced Buck's wide
  spread to one seed that locks in "contained" early; on the 2016 map no
  seed did. One fire, not a claim about the map.
- The model still loses to the Circle on five fires on valid inputs.
  The input was not the reason.

**Consequences, as pre-registered.**

1. `prefire_lf2016` is the working fuel input for Bear, Brattain, Buck,
   Ferguson and Pier from here on. The committed 2022 scenarios stay
   only so earlier numbers can be reproduced.
2. Chimney is reported on the 2016 map and counted in no fuel
   conclusion.
3. Whether fuel can carry "where" skill is now a question for
   per-fuel-code spread rates with moisture on the 2016 map (DS-012),
   not for the factor table.
4. Results that leaned on the fuel class (the factor ordering, E23's
   fuel lines, spotting by fuel) are flagged: they were measured on a
   post-fire map and have not been re-run.

**Questions this raises.**

1. Is the model insensitive to any per-cell multiplier of this size,
   slope and wind included? E54's ladder asks that on an area-matched
   footing.
2. Does the 2022 map's small edge on Ferguson hold with more seeds? Not
   worth the runs: the map is invalid either way.

**Verdict.** Finding. On pre-fire fuels the recommended configuration
ties its own uniform-fuel control on every fire.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol). Both published models on these fires used the post-fire
layers.

| Fire | Ours, `prefire` (one day ahead, learning as it goes, pre-fire fuels) | Ours, `lf2022` (same, post-fire fuels) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|
| Bear | 0.490 | 0.479 | 0.74 | 0.408 |
| Brattain | 0.411 | 0.416 | 0.69 | — |
| Buck | 0.626 | 0.590 | 0.61 | — |
| Chimney | 0.438 (not pre-fire) | 0.434 | 0.66 | — |
| Ferguson | 0.331 | 0.344 | 0.52 | — |
| Pier | 0.516 | 0.535 | 0.69 | 0.525 |

Context, different fires: untuned ELMFIRE and FARSITE score mean
Jaccard 0.178 and 0.176 against final burn scars over a large set of US
fires (elmfire.io validation page). No published row reports a
persistence or area-matched null, or growth-only scores.

**Provenance.** `binary_git a701931` on all 30 reports, clean tree.
1-minute load 3.12 at start, 4.11 at end. LANDFIRE layers retrieved
2026-11-17 (`validation/data/landfire/<fire>/lf2016.json`). Raw reports
in `results/experiments/exp52_prefire_fuel/`, summary in
`exp52_prefire_fuel_summary.json`.
