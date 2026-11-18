# E54 — the area-matched physics ladder · FINDING — the gap to the Circle is shape, not timing; slope as encoded hurts, wind is fire-specific, fuel adds nothing, and all three together are worse than any one

_Round 8 (2026-11-17) · part 1: deterministic ladder, `nulls` mode, six rungs × three forms × two fuel maps × six fires · part 2: recommended ensemble, 32 members, seeds 0–4, two arms (`e33`, `prefire`), 60 runs · runner `exp_r8_e54.py` (`--table` rebuilds every table) · results `exp54_ladder.json`, `exp54_ladder_posthoc.json`, `exp54_area_matched.json` · pre-registered TEST_PLAN v2.4; one form added post-hoc and disclosed in v2.5 · ticket DS-008 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The Circle is handed the observed area every day; the
model has to predict it. So seven rounds never showed whether the gap
between them is "how much burns" or "where". Two tests settle it. First,
the ensemble's own forecast was trimmed or padded to the observed area,
so it is scored as the Circle is: its score barely moves (−0.04 to
+0.03) and it stays under the Circle on all five fires where it was
already under. The gap is shape. Second, each of the model's spread
terms was added, alone, to a barrier-respecting Circle. Slope, as the
model encodes it, makes the forecast worse on three fires and better on
none. Wind helps a lot on Ferguson, hurts on Bear and Chimney. The
pre-fire fuel map ties or slightly hurts. All three together are worse
than the best single one on every fire. Given yesterday's true
perimeter, no term beats a plain ring by more than 0.02 on new fire on
more than one fire.

**Question.** Handed the observed area as the Circle is, does each of
the model's own spread terms — barriers, slope, fuel, wind — move a
forecaster toward the truth or away from it? And handed the observed
area, does the ensemble itself beat the Circle?

**What we ran.**

*Part 1, the ladder* (`cella_lib/examples/wildfire_smc/ladder.rs`). Six
deterministic forecasters. Each grows fire by shortest travel time and
stops at the observed area, every window, exactly as the Circle does.
They differ only in how fast fire crosses a cell:

| Rung | Spread rate |
|---|---|
| `barrier` | 1 everywhere, never onto an unburnable cell |
| `slope` | × exp(`slope_a` · slope angle), the model's own slope term (×10 up a 30° slope, ÷10 down it) |
| `fuel` | × the cell's fuel factor, the model's own six-class table |
| `slope_fuel` | both |
| `wind` | × the E41 rear-focus ellipse for the window's ERA5 wind |
| `all` | slope, fuel and wind |

Each rung in two pre-registered forms: grown from the ignition, and
lagged (re-seeded every window from the previous observed perimeter,
the lagged Circle's construction). Both fuel maps: the committed 2022
map and the pre-fire 2016 map. Tie bar: the fire's E33 sd or 0.010,
whichever is larger.

*Part 2, the ensemble handed the area.* The recommended configuration,
seeds 0–4, on the committed scenarios (`e33`) and on pre-fire fuels
(`prefire`). Each report now also scores the consensus burn-probability
map trimmed or padded to the observed area (most probable cells first).
60 runs, one batch, 49 minutes. The `e33` arm's free-running scores are
identical, run for run, to E53's `base` arm.

*Not run, on purpose:* the ticket also names Arm B. It was rejected in
Round 7 and costs about ten hours.

**A flaw found in the pre-registered ladder form, and what was done.**
TEST_PLAN v2.4 says the `barrier` rung grown from the ignition equals
the barrier-obeying Circle. It does not quite (Buck 0.639 against
0.653). The form grows from its own previous mask each window, which
restarts the travel-time clock and throws away progress across slow
steps. A third form, `continuous` (one search, paused and resumed), was
added after seeing this and is labelled post-hoc (TEST_PLAN v2.5). In
it the `barrier` rung is the barrier-obeying Circle cell for cell. The
re-run reproduced all 168 pre-registered cells exactly. Tables below
give the one-clock figure with the pre-registered figure in brackets.
Three verdicts differ between the two forms and are called
undetermined: wind on Buck and on Pier (above the barrier rung in the
pre-registered form, a tie in the other; positive in both) and
slope-plus-fuel on Brattain.

**Result, part 2: the ensemble handed the observed area.** Mean
cumulative IoU over five seeds.

| Fire | Arm | Free-running | Handed the area | Change | Circle | Handed the area − Circle |
|---|---|---|---|---|---|---|
| Bear | `e33` | 0.479 ± 0.015 | 0.481 ± 0.025 | +0.002 | 0.541 | −0.060 |
| Bear | `prefire` | 0.490 ± 0.014 | 0.509 ± 0.010 | +0.020 | 0.541 | −0.032 |
| Brattain | `e33` | 0.416 ± 0.004 | 0.419 ± 0.002 | +0.004 | 0.450 | −0.030 |
| Brattain | `prefire` | 0.411 ± 0.005 | 0.419 ± 0.004 | +0.008 | 0.450 | −0.030 |
| Buck | `e33` | 0.590 ± 0.039 | 0.604 ± 0.035 | +0.014 | 0.670 | −0.066 |
| Buck | `prefire` | 0.626 ± 0.011 | 0.646 ± 0.009 | +0.020 | 0.670 | −0.024 |
| Chimney | `e33` | 0.434 ± 0.012 | 0.434 ± 0.013 | −0.001 | 0.372 | +0.062 |
| Chimney | `prefire` (not pre-fire) | 0.438 ± 0.012 | 0.435 ± 0.010 | −0.003 | 0.372 | +0.063 |
| Ferguson* | `e33` | 0.344 ± 0.007 | 0.369 ± 0.007 | +0.025 | 0.373 | −0.004 |
| Ferguson* | `prefire` | 0.331 ± 0.009 | 0.358 ± 0.002 | +0.026 | 0.373 | −0.015 |
| Pier* | `e33` | 0.535 ± 0.003 | 0.499 ± 0.007 | −0.036 | 0.559 | −0.060 |
| Pier* | `prefire` | 0.516 ± 0.012 | 0.477 ± 0.023 | −0.039 | 0.559 | −0.082 |

On new fire only (`prefire` arm; pooled over windows):

| Fire | Growth IoU: free-running | handed the area | Circle | Lagged Circle | Tolerant F1: free-running | handed the area | Circle | Lagged Circle |
|---|---|---|---|---|---|---|---|---|
| Bear | 0.041 | 0.049 | 0.064 | 0.278 | 0.326 | 0.414 | 0.422 | 0.806 |
| Brattain | 0.072 | 0.067 | 0.056 | 0.246 | 0.258 | 0.252 | 0.224 | 0.560 |
| Buck | 0.101 | 0.072 | 0.081 | 0.169 | 0.414 | 0.421 | 0.447 | 0.617 |
| Chimney (not pre-fire) | 0.027 | 0.043 | 0.047 | 0.209 | 0.118 | 0.157 | 0.161 | 0.520 |
| Ferguson* | 0.011 | 0.037 | 0.035 | 0.228 | 0.068 | 0.154 | 0.161 | 0.609 |
| Pier* | 0.051 | 0.044 | 0.060 | 0.205 | 0.288 | 0.265 | 0.304 | 0.615 |

Handed the area, the ensemble lands on the Circle's growth scores or
just under them (Brattain is the one fire above). It is a Circle with
noise.

**Result, part 1: the ladder from the ignition.** Mean cumulative IoU,
pre-fire map. One clock, with the pre-registered restart form in
brackets. Bold: beyond the tie bar against `barrier` in both forms.

| Fire | Circle | `barrier` | `slope` | `fuel` | `slope_fuel` | `wind` | `all` | Tie bar |
|---|---|---|---|---|---|---|---|---|
| Bear | 0.541 | 0.541 (0.541) | **0.500** (0.494) | 0.541 (0.543) | **0.507** (0.500) | **0.512** (0.510) | **0.443** (0.433) | 0.015 |
| Brattain | 0.450 | 0.413 (0.415) | 0.409 (0.408) | 0.411 (0.411) | 0.406 (0.405) | 0.422 (0.424) | **0.381** (0.381) | 0.010 |
| Buck | 0.670 | 0.656 (0.641) | **0.595** (0.581) | 0.653 (0.644) | **0.609** (0.598) | 0.687 (0.689) | 0.650 (0.642) | 0.039 |
| Chimney (not pre-fire) | 0.372 | 0.395 (0.395) | 0.400 (0.400) | **0.409** (0.410) | **0.409** (0.409) | **0.321** (0.319) | **0.329** (0.329) | 0.012 |
| Ferguson* | 0.373 | 0.368 (0.368) | 0.367 (0.366) | **0.356** (0.356) | **0.357** (0.356) | **0.500** (0.501) | **0.424** (0.424) | 0.010 |
| Pier* | 0.559 | 0.560 (0.554) | **0.466** (0.462) | **0.544** (0.542) | **0.473** (0.468) | 0.569 (0.565) | **0.491** (0.488) | 0.010 |

On the 2022 map the `fuel` rung ties `barrier` on all six fires
(differences −0.006 to +0.000); the columns without fuel are within
0.01 of the table above (the two maps differ slightly in which cells
are unburnable).

**Result, part 1: the ladder given yesterday's perimeter.** Pre-fire
map, new fire only, difference from the lagged `barrier` rung. Its own
scores are in the second column (the lagged Circle's are 0.278, 0.246,
0.169, 0.209, 0.228, 0.205).

| Fire | Lagged `barrier`, growth IoU | `slope` | `fuel` | `slope_fuel` | `wind` | `all` |
|---|---|---|---|---|---|---|
| Bear | 0.283 | −0.074 | −0.000 | −0.074 | −0.016 | −0.069 |
| Brattain | 0.229 | −0.001 | −0.004 | −0.006 | −0.010 | −0.027 |
| Buck | 0.171 | −0.012 | +0.009 | −0.015 | +0.003 | −0.008 |
| Chimney (not pre-fire) | 0.216 | **+0.037** | +0.005 | **+0.041** | −0.026 | +0.009 |
| Ferguson* | 0.236 | +0.009 | −0.009 | +0.002 | +0.012 | +0.010 |
| Pier* | 0.210 | −0.014 | −0.009 | −0.020 | +0.006 | −0.019 |

The same on tolerant F1 (within 375 m):

| Fire | Lagged `barrier`, tolerant F1 | `slope` | `fuel` | `slope_fuel` | `wind` | `all` |
|---|---|---|---|---|---|---|
| Bear | 0.811 | −0.072 | +0.006 | −0.072 | −0.006 | −0.059 |
| Brattain | 0.556 | −0.001 | −0.004 | −0.007 | −0.018 | −0.035 |
| Buck | 0.621 | +0.077 | +0.103 | +0.081 | +0.038 | +0.093 |
| Chimney (not pre-fire) | 0.531 | +0.056 | +0.011 | +0.066 | −0.044 | +0.022 |
| Ferguson* | 0.627 | +0.049 | −0.006 | +0.039 | +0.025 | +0.053 |
| Pier* | 0.624 | +0.004 | −0.004 | −0.014 | +0.015 | −0.020 |

**Prediction vs result, clause by clause** (TEST_PLAN v2.4).

| Clause | Result |
|---|---|
| (1) `fuel` ties `barrier` from the ignition on at least four of six, on both maps | 2022 map: **held**, six. Pre-fire map: **failed**, three (Bear, Brattain, Buck); below on Ferguson (−0.012 in both forms) and Pier (−0.012 pre-registered form, −0.016 one clock), above on Chimney |
| (2) `slope` from the ignition below `barrier` on at least three | **held**: Bear, Buck, Pier, in both forms |
| (2) lagged, `slope` beats `barrier` on growth IoU on at least three | **failed**: Chimney only; Bear −0.074, Pier −0.014 |
| (3) `wind` above `barrier` on Ferguson and Brattain, below on Bear and Chimney | three of four: Ferguson +0.13, Bear −0.03, Chimney −0.07 held; **Brattain failed** narrowly (+0.009, bar 0.010) |
| (4) `all` beats the best single rung on at most two fires | **held**: none; `all` is 0.04–0.13 under the best single rung everywhere |
| (5) lagged, no rung beats `barrier` on growth IoU by more than 0.02 on more than two fires | **held**: `slope` on Chimney only |
| (6) area-matched consensus above free-running on all six | **failed**: Pier falls 0.036–0.039, Chimney is unchanged |
| (6) by 0.02 or more on at least three | **failed** on `e33` (Ferguson only); on `prefire` Ferguson +0.026, Bear and Buck at +0.020 and inside their seed spread |
| (6) still below the Circle on at least four of the five fires the model loses | **held**: five of five on both arms (Ferguson `e33` by 0.004, a tie) |

**Verdict per input** (pre-fire map; tie bar as above).

| Input | From the ignition | Given yesterday's perimeter (new fire) | Verdict |
|---|---|---|---|
| Barriers | ties the Circle on Bear, Ferguson, Pier and Buck; −0.037 on Brattain; +0.023 on Chimney | ties the lagged Circle on five; −0.017 on Brattain | neutral, except Brattain's rock |
| Slope | hurts on Bear, Buck, Pier (−0.04 to −0.09); ties on three | hurts on Bear and Pier, helps on Chimney, ties on three; within 375 m helps on Buck, Chimney, Ferguson and hurts on Bear | **hurts as encoded** |
| Fuel (six classes) | ties on three; hurts on Ferguson, Pier | ties everywhere on growth IoU; within 375 m helps on Buck only | no signal |
| Wind (daily ERA5, E41 ellipse) | helps on Ferguson (+0.13); hurts on Bear, Chimney; positive but undetermined on Buck, Pier; ties on Brattain | helps on Ferguson (+0.012); hurts on Bear, Brattain, Chimney (−0.010 to −0.026); ties on Buck, Pier | fire-specific; the direction is wrong on two fires |
| All together | under the best single input on all six; under `barrier` on four | under `barrier` on Bear, Brattain, Pier | **worse than its parts** |

**What it means.**

- **Shape, not timing.** This is the pre-registered conclusion for
  clause (6)'s outcome: the area-matched ensemble reaches the Circle on
  one fire of five (Ferguson, a tie, on the 2022 map only), not three. No change to the
  filter, the containment rule or the clock can close the gap, because
  giving the model the right area for free does not close it. The
  half of (6) that failed fails in the same direction: the area was
  worth even less than predicted.
- **Pier gets worse when handed the area.** Its consensus loses 0.036.
  The ensemble's most-probable cells are not where the fire is; its
  free-running score was being helped by burning a different amount.
- **The slope term is the first thing to fix.** A rung below the rung
  it is built from carries negative information as encoded, and the
  plan says that encoding is fixed before more ensemble work. The
  model's table makes fire ten times faster up a 30° slope and ten
  times slower down it. Over a day, real fire backs downhill and flanks;
  a term that all but forbids it draws the wrong shape. Within 375 m and
  given yesterday's perimeter, the same term helps on three fires and
  hurts on one, so the direction is real and the strength is wrong.
- **Wind is an input problem, fire by fire.** One daily ERA5 vector
  helps where it happens to be right (Ferguson: the wind rung alone
  scores 0.500, against the model's 0.331 and the Circle's 0.373) and
  hurts where it is not (Bear, Chimney). E41 and E46 said the same from
  the other side. Finer wind (DS-010) is the test.
- **Stacking the terms loses.** `all` is the closest thing on the
  ladder to the model's own kernel, and it is below the best single
  term on every fire and below plain barriers on four. The model
  multiplies three factors that are each partly wrong.
- **Nothing here says where tomorrow's fire goes.** Given yesterday's
  perimeter, every term is within 0.02 of a plain ring on new-fire
  overlap, except slope on Chimney. That is clause (5), and it is the
  bar the next inputs have to clear.

**Consequences, as pre-registered.**

1. Growth-day prediction (DS-014) and containment (DS-016) do not come
   first: the gap is not "how much, when".
2. The slope encoding is re-derived before any further ensemble
   experiment uses it (it goes with the spread-rate work, DS-012, where
   slope enters through a physical rate and not a probability table).
3. No single input passed clause (5), so none is "the first to build
   on". Wind at finer scale (DS-010) and per-fuel-code rates with
   moisture (DS-012) are each tested on this ladder, in lagged form,
   before they go into the model.

**Questions this raises.**

1. What slope strength, if any, makes the slope rung tie or beat
   `barrier` from the ignition while keeping its 375 m gains? The
   ladder can sweep `slope_a` in minutes, on the calibration fires
   only.
2. Does the wind rung's sign on Bear and Chimney flip with hourly or
   station wind? (E46 has station wind for some fires.)
3. Pier: why is the ensemble's probability map a worse guide than its
   own threshold? Look at the map against the truth before changing
   anything.

**Verdict.** Finding. The gap to the Circle is shape. Of the model's
spread terms, slope hurts as encoded, six-class fuel carries nothing,
daily wind is right on some fires and wrong on others, and the three
together are worse than any one.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, pre-fire fuels (one day ahead, learning as it goes) | Ours, same, handed the observed area | Circle (no model, handed the observed area) | Best single ladder rung (no model, handed the observed area) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.490 | 0.509 | 0.541 | 0.541 (`barrier`, `fuel`) | 0.74 | 0.408 |
| Brattain | 0.411 | 0.419 | 0.450 | 0.422 (`wind`) | 0.69 | — |
| Buck | 0.626 | 0.646 | 0.670 | 0.687 (`wind`) | 0.61 | — |
| Chimney | 0.438 | 0.435 | 0.372 | 0.409 (`fuel`; not pre-fire) | 0.66 | — |
| Ferguson* | 0.331 | 0.358 | 0.373 | 0.500 (`wind`) | 0.52 | — |
| Pier* | 0.516 | 0.477 | 0.559 | 0.569 (`wind`) | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test, as the ladder is), 80 Corsican fires: best
of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned
standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both.
FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071
against a ring-distance null's 0.037.

Two readings. A wind ellipse with no model behind it reaches 0.50 on
Ferguson, where the in-sample neural CA reports 0.52. And a Circle
handed the area scores 0.37–0.67 on these fires, so a published
cumulative IoU in that range, from a method fitted to the fire's own
perimeters, does not by itself show placement skill.

**Close-out (ticket DS-008, 2026-11-18).** Everything the ticket asked
for is in this file except one row: the area-matched score for Round
7's Arm B (the arrival-time spread rule with a learned wind direction),
five seeds. It was not run. Arm B was rejected in E44 before this
experiment existed, the row costs about ten hours of machine time, and
nothing decided since has turned on it: the question it would answer
(is a rejected rule's shape better or worse than the Circle's, handed
the area) was answered for the rule that is in use, here in part 2 and
again for the rebuilt model in E59 part 2. It would be worth running
only if the arrival-time rule is taken up again; the runner
(`exp_r8_e54.py`) takes it as one more arm.

**Provenance.** Ladder and ensemble: `binary_git df28fe2`, clean tree;
ensemble batch 1-minute load 1.41 at start, 5.36 at end. Post-hoc
ladder: `binary_git 364a56c`, clean tree; its two pre-registered forms
are identical to the first run on all 168 cells. Raw reports in
`results/experiments/exp54_ladder/`, `exp54_ladder_posthoc/`,
`exp54_area_matched/`; summary in `exp54_area_matched_summary.json`.
