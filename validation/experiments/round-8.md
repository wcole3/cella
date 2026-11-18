# Round 8 — 2026-11-17: the inputs came from after the fires, a harder score, and a test bench for "where"

_Score family: five-seed forecast consensus IoU against the E33 noise
floor (E51, E52, E53, E54 part 2); pooled growth IoU and tolerant F1 on
new fire only, introduced this round (E53 on); deterministic
area-matched forecasters with a tie bar of the fire's E33 sd or 0.010
(E50 part 5, E54 part 1, E55) · base = the recommended configuration
(Bernoulli, 32 members, β 10, σ 0.2, immigrants 0.2, containment only)
· all six fires in every experiment · pre-registered TEST_PLAN v2.0–v2.12
(E50 was not pre-registered; one ladder form was added post-hoc and is
labelled, v2.5) · terms: [GLOSSARY.md](GLOSSARY.md)_

## What we knew before

Seven rounds left the recommended model under the Circle on five of six
fires. Round 7's promotion test failed. The working explanations were
all about the model: a kernel that draws round fires, a filter that
learns "how much" but not "where", a wind input that is sometimes
wrong. Nobody had asked whether the comparison itself was fair, whether
the inputs were valid, or whether the score could see placement skill
at all. A literature review before this round suggested all three
questions.

## What we ran

| # | Question | Runs | Result |
|---|---|---|---|
| [E50](54-e50-unburnable-cells.md) | Is the model handicapped by cells it cannot burn? | none (audit + nulls) | no, except Brattain; **the fuel map post-dates the fires** |
| [E51](55-e51-uniform-fuel-control.md) | What has the fuel map's pattern been worth? | 60 | nothing on five fires, 0.016 on Pier |
| [E52](56-e52-prefire-fuels.md) | Same model on a pre-fire fuel map? | 30 | ties the no-pattern control everywhere; Pier's gain was the scar |
| [E53](57-e53-growth-scores.md) | Scored on new fire only? | 60 | under a plain ring around yesterday's fire, by more than half, on all six |
| [E54](58-e54-physics-ladder.md) | Is the gap "how much" or "where"? Which input is at fault? | 60 + ladder | **where**; slope hurts, wind is fire-specific, fuel adds nothing, all three together are worse than any one |
| [E55](59-e55-rothermel-ladder.md) | Do textbook spread rates do better? | ladder | no: they do not beat a plain ring from yesterday's perimeter |
| [E56](60-e56-hourly-weather-ladder.md) | Was one wind a day hiding the answer? | ladder | no: hourly 3 km wind, gusts and fuel moisture do not beat the plain ring either; hour by hour adds nothing over the day's mean |
| [E57](61-e57-active-perimeter.md) | Does what the fire did yesterday say where it goes today? | ladder + a count | **yes**: a ring grown from yesterday's new fire beats the plain ring on all six fires; growth follows the wind on one fire of six |
| [E58](62-e58-recent-rim-void.md) | Does lighting only the rim that moved help the model? | 60 | **void**: the two arms are the same run; the engine never rebuilt a member's grid, so there was no old rim to leave unlit |
| [E59](63-e59-fresh-rebuild.md) | Started cleanly from yesterday's perimeter, can the model place new fire? | 66 | **yes**: with only the moving rim alight it beats the plain lagged ring on five of six fires; under the active ring on all six (85–99 % of it) |
| [E60](64-e60-rim-ladder.md) | From the rim that moved, do slope, wind or spread rates add anything? | ladder | no: none beats the rate-free rim ring; Buck's earlier gain was the flank; slope helps two fires and hurts one |
| [E62](66-e62-published-protocols.md) | Scored the way the two published papers score, where do we land? | 140 | below the neural CA on all six as a parameters-only model (0.34–0.58 against 0.52–0.74); above PyTorchFire on Bear, level on Pier; "the last perimeter seen" beats every one of those numbers |
| [E61](65-e61-lead-time.md) | Does the rebuilt forecast hold two and three days ahead? | 30 | no: its lead over the plain ring is gone by day three, and Bear fails the gate at every lead; the rim ring holds for three days; the model burns 1.0–3.5 times the real growth |

## What we know now

1. **The dataset's fuel, canopy and vegetation layers are LANDFIRE
   2022**, two to six years newer than the fires, and carry the burn
   scars. Pre-fire layers (LANDFIRE 2016) are now fetched and are the
   working input. Chimney 2016 has no pre-fire map and counts toward no
   fuel conclusion. New process rule: no input may post-date the event
   it predicts.
2. **The leak was worth almost nothing to this model, and a great deal
   to a model with real fuel contrast.** Our six classes with guessed
   factors tie a patternless map on either vintage. But Rothermel rates
   on Chimney's post-fire map gain 0.05–0.13 over a plain ring, and
   lose it all when every cell is given one fuel. Published models on
   this dataset read the post-fire layers.
3. **Cumulative IoU cannot see placement skill.** "Yesterday's map"
   scores 0.88–0.96 on it. On new fire only, the recommended model
   overlaps 1–8 %; a plain ring around yesterday's perimeter 17–28 %.
   Growth IoU and a 375 m-tolerant F1 are now in every report.
4. **The gap to the Circle is shape.** Handed the true area each day,
   the ensemble's score moves by −0.04 to +0.03 and it stays under the
   Circle on the same five fires. No change to the filter, the clock or
   the containment rule can close it.
5. **Each "where" input, tested alone on an area-matched ladder:**
   the model's slope table hurts (Bear, Buck, Pier); daily ERA5 wind
   helps Ferguson (+0.13) and hurts Bear and Chimney; six-class fuel is
   neutral to slightly negative; multiplied together they are worse
   than the best single one on every fire.
6. **Standard surface-fire physics does not pass the same test.**
   Rothermel rates on 40 fuel models with slope and daily wind
   (`cella_lib::wildfire::rothermel`, matching BehavePlus's own test
   values to six decimals) place new fire no better than a plain ring
   on any of the five pre-fire fires. They help where wind drove the
   fire (Ferguson) and hurt where it ran through crowns (Pier).
7. **Hourly weather does not pass either.** With 3 km HRRR wind,
   gust and fuel moisture every hour (`weather.json`, fetched for all
   six fires), no rung beats the plain ring by 0.05 tolerant F1 on more
   than one fire of five, and that fire (Buck) scores the same with no
   weather. Hourly against daily-mean wind: within 0.01 on five fires,
   −0.04 on Pier. Ferguson's wind gain is a steady drift over weeks,
   not the wind of the hour. Earlier wind results were not artefacts of
   ERA5: the same rungs on HRRR's daily mean score within 0.03.
8. **Yesterday's growth passes the ladder; it is the first input that
   does.** A barrier ring whose cells start late in proportion to
   their distance from yesterday's new fire beats the plain ring by
   0.06–0.24 tolerant F1 (0.05–0.12 growth IoU) on all six fires,
   whatever the strength of the preference. 81–100 % of a day's new
   fire is nearest to the part of the perimeter that burned the day
   before; a plain ring puts 23–48 % of its cells elsewhere. Growth
   direction persists from day to day on five fires and follows the
   day's wind on one (Ferguson).
9. **The model has never been started cleanly from yesterday's
   perimeter** (E58, void as a test). `SMC_STATE_CORRECTION=all` paints
   the observation onto a copy of a parent's already-burned grid: the
   member keeps everything it burned outside the perimeter and its fire
   is put out wherever it had the edge right. The code comment said the
   grid arrived fresh; E53 and E57 repeated it. Corrected in the code
   and in both write-ups. A true rebuild (`fresh`) now exists.
10. **Rebuilt daily with only the moving rim alight, the model places
   new fire better than the plain lagged ring** on five fires of six
   (E59): tolerant F1 0.64–0.78 against the old setting's 0.13–0.48,
   the plain ring's 0.53–0.81 and the active ring's 0.66–0.87; whole
   burned area within 5–13 % (the day's growth is off by a factor of
   2–5.5, item 12). Lighting the whole rim instead is under the
   plain ring on every fire. The model is at 85–99 % of the active
   ring, which is handed the true area. Handed the area too, the model
   is within 0.05 of the active ring on five fires and 0.08 under it on
   Bear: it equals the ring, and its own spread rule adds no placement
   skill beyond the flank.
11. **From the right starting line the rates still do not pass**
   (E60). Started from the rim that moved, no slope, wind or Rothermel
   rung is above the rate-free rim ring by 0.05 tolerant F1 on any
   pre-fire fire. Buck's gains of 0.08–0.11 in E55 and E56 fall to
   zero: the rates had been keeping fire off the dead flank. Slope is
   worth +0.04–0.05 on Brattain and Chimney and −0.03 to −0.06 on
   Bear. Wind is worth +0.016 on Ferguson and nothing elsewhere.
12. **The rebuilt model is a one-day forecaster at best, and its
   weakest part is how much it burns** (E61). Read two and three days
   after issue with no new perimeter, its tolerant F1 is more than
   0.05 above the plain ring on four, three and then two of the five
   pre-fire fires; Bear is more than 0.05 below at every lead, so the
   gate fails at all three. The rim ring, with no model, scores
   0.67–0.87 at one day and 0.60–0.86 at three and is ahead of the
   model everywhere. In the real fire 79–100 % of three days' growth
   lies nearer the rim that was moving at issue than the rest of the
   edge: dead flanks stay dead. The model burns 1.0–3.5 times the real
   growth, and "the same growth as yesterday" guesses a day's amount
   better than it does on all six fires. Handed the area at three
   days, it is within 0.05 of the rim ring on three fires, ahead on
   Chimney and Ferguson, behind on Bear and Pier.
13. **Scored their way, the published numbers and ours all sit under
   "nothing changes"** (E62). Under the neural-CA paper's protocol
   (learn days 1–10, score the mean cumulative IoU of days 1–20) our
   model with parameters learned and the fire never redrawn scores
   0.34–0.58 against the paper's 0.52–0.74: below on all six. Rebuilt
   daily through day 10 it scores 0.71–0.84. The last perimeter the
   forecaster was allowed to see scores 0.72–0.88, above the published
   number on all six fires and above our rebuilt arm on four. On days
   11–20 only Ferguson's rebuilt run beats the unchanged day-10
   perimeter. Under PyTorchFire's protocol (fit to the scored days)
   ours is 0.547 on Bear and 0.535 on Pier against 0.408 and 0.525,
   with the Circle above all four. Pre-fire and post-fire layers give
   the same picture.
14. **Unburnable cells are not the handicap**, except on Brattain,
   where an eighth of the mapped burn is bare rock. Decision: those
   cells stay unburnable, and Brattain is judged against the
   barrier-respecting Circle as well as the Circle. On that bar the
   model ties.

## Predictions: what held and what did not

Every experiment from E51 on carried written predictions. The ones
that failed, because they are where the round's own author was wrong:

- E51: expected Bear to gain from removing the fuel map, and Pier to
  lose less than 2 sd. Neither.
- E52: the "lean" reading of the fuel maps called two fires of five and
  is dropped.
- E53: expected re-seeding to lift new-fire scores on four fires; three.
- E54: expected the area-matched ensemble to gain on all six fires;
  Pier fell 0.036. Expected fuel to tie on the pre-fire map; it is
  slightly negative on both holdout fires.
- E55: expected Rothermel's fuel contrast to hurt broadly and daily
  wind to be too weak to matter. The fuel map is neutral on three
  fires, and wind moves the result by up to 0.08.
- E56: expected hour-by-hour wind to beat the day's mean on at least
  three fires; it does on none. Expected gusts to hurt on three; two.
  Expected the HRRR day wind to lose ERA5's gain on Ferguson; it keeps
  it.
- E57: the from-ignition form of the active rungs was badly designed
  (a ring's own last growth is everywhere, so the rung is the plain
  ring) and its prediction is void. Expected new fire to start from
  yesterday's at 1.5 times a ring's rate on five fires; four. Expected
  growth not to be steered uphill; it is on three fires.
- E58: all four predictions rested on a mechanism that was not there
  (see item 9). The arms were identical; nothing could be scored.
- E59: expected the rebuilt model to get near the plain ring on at most
  two fires; it is above it on five.
- E60: expected wind to help on Ferguson from the live rim (+0.016,
  under 0.02), and Rothermel to cost Pier 0.05 on every rung (it costs
  0.02–0.05).
- E61: expected lead 1 to pass the gate "as E59 found". E59 never
  applied the gate, and its own table had Bear 0.07 under the plain
  ring: an error in the prediction, not a surprise in the data.
  Expected the model's growth error to build with lead; it is as
  large on day one. Expected the model handed the area to stay within
  0.05 of the rim ring on four fires at three days; three, with
  Chimney ahead and Bear and Pier behind.

One flaw in a pre-registered method was found after its run (the
ladder's "from the ignition" form restarted its clock each window) and
handled in the open: the pre-registered form stands as run, a corrected
form is reported beside it as post-hoc, and a verdict that differs
between the two is called undetermined (three small ones).

## The rule this round adds

A new "where" input goes on the ladder before it goes into the model.
It is built in only if, starting from yesterday's observed perimeter
and handed today's area, it places new fire better than a plain
barrier-respecting ring. One input has passed: yesterday's growth
(E57). From E57 on, the ring to beat is the one grown from yesterday's
new fire (`active`, lagged), not the plain one.

From E56 the measure of "better" is the tolerant F1 on new fire (within
375 m, the truth's own accuracy): more than 0.05 above the plain ring
on at least three of the five pre-fire fires, and more than 0.05 below
it on none. Exact-cell growth IoU is reported beside it. E55's verdict
is the same under either.

## Still open after this round

In order. The default forecast mode is a baseline, not a path
(TEST_PLAN rule 9): items 1 and 2 do not use the model at all, and
anything that beats the same nulls is in scope.

1. **A real no-model forecaster** (DS-032). Every ring so far is
   handed the observed area, so the only true forecast on the board is
   the model's. Give the rim ring a forecast area (yesterday's growth,
   or the mean of the last two days) and score it at leads 1–3 beside
   the model's E61 scores. On E61's numbers this may be the best
   forecaster we have.
2. **How much the fire grows, as its own problem** (DS-014). The model
   is off by a factor of 2–5.5 a day and "the same as yesterday" by
   1.6–2.0 (E61). Yesterday's growth plus weather, fitted across fires
   and judged on Ferguson and Pier.
3. **Why the rebuilt model over-burns** (DS-033): Bear, Buck and Pier
   by 2–3.5 times one day after a clean restart (E61). Its ignition probability
   and burn time are learned against a cumulative score that cannot
   see growth.
4. **Make the model's spread rule earn something on top of the live
   flank.** Handed the area it only equals the rim ring (E59 part 2).
   At three days it is ahead on Ferguson (+0.02) and Chimney (+0.07)
   and behind on Bear and Pier (E61).
5. **How far each part of the live rim runs.** With the flank known
   and the rates ruled out (E60), this is what is left of "where".
   Two-day history and a slope-strength gene learned per fire are the
   candidates that need no new data.
6. **Crown fire on the ladder** (DS-013): Pier and Bear point to it,
   Pier more strongly after E56. Canopy bulk density and base height
   are already fetched.
7. **Pier's probability map**: handed the area, the ensemble does worse
   than its own threshold. Look before changing anything.
8. **A slope-strength sweep on the ladder**, calibration fires only.
9. **A different model family** (rule 9). The neural CA fits these
   fires better than our genes do under its own protocol (E62); a
   per-cell rate field learned from the first days, or the paper's
   public code run under our nulls (DS-019), would say whether that is
   skill at placing new fire. Not started.
10. Carried from Round 7, untouched: Ferguson's direction-versus-speed
   split, Brattain's station-wind loss, the gene-spread collapse.

Not run on purpose: the area-matched score for Round 7's Arm B (about
ten hours; Arm B was rejected).

## Tickets closed out

Three lines of work ended on a gate that failed, a fourth (DS-031)
finished with one task stopped by a gate, and the published-results
ticket (DS-021) finished. Each was stopped where its pre-registration said to stop; what was
built is kept, and what was not built is listed with what would reopen
it.

| Ticket | What it set out to do | How it ended | Kept | Not built, and why | Would reopen it |
|---|---|---|---|---|---|
| DS-008 | The area-matched physics ladder: which input says where? | Done (E54). The gap to the Circle is shape; slope hurts as encoded, wind is fire-specific, fuel adds nothing. | `ladder.rs`, area-matched scores in every report | The area-matched row for Round 7's Arm B (about ten hours): Arm B was already rejected (E44) and nothing since has turned on it | Taking up the arrival-time rule again |
| DS-010 | Hourly per-cell weather into the model | Gate failed (E56), and again from the moving rim (E60) | `fetch_weather.py`, `weather.json` for six fires, the hourly ladder rungs, the HRRR/ERA5/station inspection table | `SMC_WIND_SOURCE=hrrr` and the ensemble runs on HRRR: the weather did not place fire on the ladder, so it did not go into the model | 12-hourly perimeters (DS-011): a day may be too long for hourly wind to show |
| DS-031 | After E59: the model's shape against the active ring, rates on top of the live flank, longer lead | Done (E59 part 2, E60, E61). Handed the area the model equals the rim ring; no rate passes from the rim; the forecast's lead over the plain ring is gone by day three | The area-matched growth score for re-seeded runs, the rim rungs, `SMC_LEAD` and `lead.rs`, `SMC_ASSIM_UNTIL` | The arrival-time rule and Rothermel rates inside the rebuilt model: E60 was their gate and no rung passed | A rate rung passing from the rim; a per-fire slope strength |
| DS-021 | Published CA and non-CA results beside ours in every comparison | Done. Registry of 24 published results, a block in every write-up from E54 on, and the like-for-like run (E62) | `external_benchmarks.json`, `r8_common.published_block`, `SMC_ASSIM_UNTIL`, the reporting rule in TEST_PLAN section 4 | `make_figures.py` does not draw the published rows | A new paper on these fires; the neural CA's code run under our nulls (DS-019) |
| DS-012 | Rothermel rates per fuel model in the arrival-time rule | Gate failed three times (E55, E56, E60) | `wildfire::rothermel` (53 fuel models, checked against reference values), FBFM40 per cell, the rate rungs | Rate vectoring in the arrival-time rule, 16/32-neighbour stencils, free and ensemble runs; the shape test and step-cost benchmark that belong to them | A crown-fire rung passing on Pier and Bear (DS-013); a per-fire slope strength |

Each write-up carries its own close-out paragraph:
[E54](58-e54-physics-ladder.md), [E55](59-e55-rothermel-ladder.md),
[E56](60-e56-hourly-weather-ladder.md), [E60](64-e60-rim-ladder.md).
DS-031's lead-time task is [E61](65-e61-lead-time.md); DS-021's
like-for-like run is [E62](66-e62-published-protocols.md).

## Configuration after this round

**The default forecast mode changed (TEST_PLAN v2.13, after E59/E60).**
An `assim` run now rebuilds every resampled member from the last
observed perimeter and lights only the part of the rim that moved
(`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`). Five-seed
tolerant F1 on new fire: Bear 0.741, Brattain 0.637, Buck 0.740,
Chimney 0.691, Ferguson 0.756, Pier 0.782. Everything else in the
recommended configuration is as before: Bernoulli spread rule, 32
members, β 10, σ 0.2, immigrants 0.2, containment-only stopping.

The mode every earlier result used is still there as
`SMC_STATE_CORRECTION=none`, and every existing runner is pinned to the
mode it was written for, so its numbers reproduce. The default is the
baseline to beat, not a commitment (process rule 9): handed the area it
equals a rate-free ring from the moving rim (E59 part 2), and no slope,
wind or spread rate adds to that ring (E60).

**Its working inputs changed**: fuels from LANDFIRE 2016
(`prefire_lf2016` scenario variant) for Bear, Brattain, Buck, Ferguson
and Pier. Five-seed means on those inputs (E52/E54): Bear 0.490,
Brattain 0.411, Buck 0.626, Chimney 0.438 (not pre-fire), Ferguson
0.331, Pier 0.516. On the committed 2022 layers the E33 means are
reproduced to three decimals.

**New in every report**: a `growth` block (growth IoU, tolerant F1,
within-a-step recall, area ratio) for the consensus, the Circle and the
lagged Circle; `area_matched_iou`; in `nulls` mode the barrier-obeying
Circle and the `ladder` block.

**New code, not used by the model**: `cella_lib::wildfire::rothermel`
(spread rates for the 53 standard fuel models);
`validation/scripts/fetch_landfire.py`; `layers.json` per scenario
variant; `validation/scripts/fetch_weather.py` and `weather.json`
(hourly HRRR weather and gridMET fuel moisture per fire); the hourly
ladder rungs.

**New in every write-up**: a "Published results beside ours" block,
generated from `validation/external_benchmarks.json` (24 published
results, each with its protocol).

## Published results beside ours

Same fires, cumulative IoU; not like for like (see
`validation/external_benchmarks.json` for each row's protocol).

| Fire | Ours, pre-fire fuels (one day ahead, learning as it goes) | Ours, same, handed the observed area | Circle (no model, handed the observed area) | Rothermel rates (no model, handed the observed area) | Lagged persistence (no model, predicts no growth) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|---|
| Bear | 0.490 | 0.509 | 0.541 | 0.526 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.411 | 0.419 | 0.450 | 0.392 | 0.889 | 0.69 | — |
| Buck | 0.626 | 0.646 | 0.670 | 0.652 | 0.957 | 0.61 | — |
| Chimney | 0.438 | 0.435 | 0.372 | 0.504 (not pre-fire) | 0.882 | 0.66 | — |
| Ferguson* | 0.331 | 0.358 | 0.373 | 0.434 | 0.919 | 0.52 | — |
| Pier* | 0.516 | 0.477 | 0.559 | 0.471 | 0.953 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet,
held-out fires, new growth only, 12 h: PR-AUC 0.071 against a
ring-distance null's 0.037.

How to read it. The two published columns are fits to the same
perimeters they are scored on; ours is a forecast. PyTorchFire's
calibrated in-sample scores sit below our forecast on Bear and level
with it on Pier, and below the Circle on both. The neural CA's scores
are above everything in this table, were obtained with the post-fire
layers as network inputs, and come with no persistence or area-matched
null. No published result on these fires reports a growth-only score.

**Like for like (E62).** Our model scored under each paper's own
protocol, on the paper's layers; mean ± sd over five seeds.

| Fire | Neural CA, published (days 1–20) | Ours, same protocol, parameters only | Ours, same protocol, rebuilt daily through day 10 | Last perimeter seen, same days (no model) | PyTorchFire, published best run | Ours, PyTorchFire's protocol | Circle on PyTorchFire's days (no model, handed the area) |
|---|---|---|---|---|---|---|---|
| Bear | 0.74 | 0.469 ± 0.016 | 0.713 ± 0.055 | 0.816 | 0.408 | 0.547 ± 0.001 | 0.555 |
| Brattain | 0.69 | 0.412 ± 0.008 | 0.835 ± 0.003 | 0.827 | — | — | — |
| Buck | 0.61 | 0.582 ± 0.013 | 0.799 ± 0.017 | 0.881 | — | — | — |
| Chimney | 0.66 | 0.428 ± 0.024 | 0.821 ± 0.005 | 0.827 | — | — | — |
| Ferguson* | 0.52 | 0.336 ± 0.004 | 0.758 ± 0.003 | 0.719 | — | — | — |
| Pier* | 0.69 | 0.537 ± 0.005 | 0.821 ± 0.017 | 0.870 | 0.525 | 0.535 ± 0.007 | 0.567 |

Run the way the neural CA runs, ours is below it on every fire. A
forecaster that repeats the last perimeter it saw is above both, on
every fire against the paper and on four of six against our rebuilt
arm. On this score none of the three is shown to forecast.
