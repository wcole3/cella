# E59 — the model started cleanly from yesterday's perimeter · POSITIVE — rebuilt from yesterday's map with only the rim that moved alight, the model places new fire better than a plain ring that is handed the true area, on five fires of six; the first null it has beaten on placement

_Round 8 (2026-11-18) · recommended ensemble, 32 members, seeds 0–4, arms `fresh_whole` and `fresh_recent` (60 runs) beside E58's `sc_all`, all six fires, `prefire_lf2016` variant · runner `exp_r8_e59.py` (`--table` rebuilds the tables) · results `exp59_fresh_rebuild.json` · pre-registered TEST_PLAN v2.10 · ticket DS-030 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E58 found that the model had never actually been started
from yesterday's observed fire: the old setting painted the
observation over each member's own burn and kept all its past
mistakes. This experiment does it properly. Each day every member is
reset to the starting map, yesterday's observed fire is drawn in, and
the model forecasts one day. Lighting the whole edge of yesterday's
fire is a modest improvement on the old setting. Lighting only the part
of the edge that moved since the day before (E57's finding) is a large
one: the model's score on new fire goes from 0.13–0.48 to 0.64–0.78
within 375 m. That is above a plain ring around yesterday's fire on
five fires of six, and the ring is handed the day's true area while
the model has to work its own out. The model still sits under the ring
grown from yesterday's new fire (85–99 % of it), which is the floor
E57 set.

**Question.** (a) Rebuilt each window from yesterday's observed
perimeter and nothing else, how well does the recommended model place
a day's new fire? (b) Does lighting only the rim that moved, instead
of the whole rim, help it?

**What we ran.** The recommended configuration (Bernoulli, 32 members,
β 10, σ 0.2, immigrants 0.2, containment only) on the pre-fire fuel
map, forecasting each window one day ahead:

- `sc_all` (E58's rows): the old setting. The observation is painted
  onto a copy of a parent's burned grid.
- `fresh_whole`: `SMC_STATE_CORRECTION=fresh`. The grid is put back to
  the starting grid, yesterday's observed burn is drawn in, and the
  whole rim of it is set burning.
- `fresh_recent`: the same with `SMC_SEED_RIM=recent`. Only rim cells
  that burned since the last different observation are set burning; the
  rest of the rim is burnt out.

Members keep their learned genomes in all three. Six runs repeated
E58's `sc_all` seed 0 on the new binary: identical on all six fires.

**Result, new fire.** Pooled tolerant F1 (within 375 m), mean ± sd over
five seeds. The two rings are handed the observed area; the model is
not.

| Fire | Lagged Circle | Lagged barrier ring | Lagged active ring | `sc_all` | `fresh_whole` | `fresh_recent` | `fresh_recent` against the barrier ring | As share of the active ring |
|---|---|---|---|---|---|---|---|---|
| Bear | 0.806 | 0.811 | 0.869 | 0.337 ± 0.016 | 0.393 ± 0.005 | 0.741 ± 0.003 | −0.070 | 85 % |
| Brattain | 0.560 | 0.556 | 0.663 | 0.132 ± 0.023 | 0.275 ± 0.008 | 0.637 ± 0.001 | **+0.081** | 96 % |
| Buck | 0.617 | 0.621 | 0.856 | 0.483 ± 0.026 | 0.476 ± 0.006 | 0.740 ± 0.010 | **+0.119** | 86 % |
| Chimney (not pre-fire) | 0.520 | 0.531 | 0.696 | 0.405 ± 0.021 | 0.503 ± 0.006 | 0.691 ± 0.004 | **+0.160** | 99 % |
| Ferguson* | 0.609 | 0.627 | 0.782 | 0.432 ± 0.028 | 0.507 ± 0.003 | 0.756 ± 0.002 | **+0.129** | 97 % |
| Pier* | 0.615 | 0.624 | 0.809 | 0.239 ± 0.022 | 0.337 ± 0.006 | 0.782 ± 0.003 | **+0.158** | 97 % |

Exact-cell growth IoU:

| Fire | Lagged barrier ring | Lagged active ring | `sc_all` | `fresh_whole` | `fresh_recent` | `fresh_recent` against the barrier ring | As share of the active ring |
|---|---|---|---|---|---|---|---|
| Bear | 0.283 | 0.330 | 0.074 ± 0.004 | 0.088 ± 0.002 | 0.222 ± 0.002 | −0.061 | 67 % |
| Brattain | 0.229 | 0.294 | 0.045 ± 0.008 | 0.100 ± 0.004 | 0.270 ± 0.003 | **+0.041** | 92 % |
| Buck | 0.171 | 0.286 | 0.080 ± 0.007 | 0.078 ± 0.001 | 0.164 ± 0.003 | −0.007 | 57 % |
| Chimney (not pre-fire) | 0.216 | 0.337 | 0.151 ± 0.009 | 0.198 ± 0.004 | 0.308 ± 0.007 | **+0.092** | 91 % |
| Ferguson* | 0.236 | 0.335 | 0.134 ± 0.012 | 0.168 ± 0.001 | 0.298 ± 0.002 | **+0.062** | 89 % |
| Pier* | 0.210 | 0.324 | 0.054 ± 0.006 | 0.083 ± 0.001 | 0.261 ± 0.002 | **+0.051** | 81 % |

Step by step, tolerant F1: the clean rebuild adds 0.06–0.14 over the
old setting on five fires (Buck ties); lighting only the rim that
moved adds a further 0.19–0.45 on all six. Every one of those
differences is beyond two pooled sd.

**Result, how much.** |ln(predicted burned area / observed burned
area)| for the whole fire, lower is better; 0.1 is about 10 % off.
*Corrected 2026-11-18:* this table was headed "predicted growth /
observed growth". The column is `mean_abs_log_area_ratio`, the whole
burned area, which is mostly yesterday's fire and so is easy to get
close. The day's growth is off by far more, a typical factor of 2 to
5.5 on these runs ([E61](65-e61-lead-time.md)).

| Fire | `sc_all` | `fresh_whole` | `fresh_recent` |
|---|---|---|---|
| Bear | 0.381 ± 0.021 | 0.297 ± 0.008 | 0.126 ± 0.006 |
| Brattain | 0.371 ± 0.049 | 0.185 ± 0.005 | 0.078 ± 0.002 |
| Buck | 0.283 ± 0.027 | 0.266 ± 0.006 | 0.115 ± 0.004 |
| Chimney | 0.205 ± 0.018 | 0.137 ± 0.009 | 0.099 ± 0.006 |
| Ferguson* | 0.204 ± 0.020 | 0.155 ± 0.005 | 0.102 ± 0.004 |
| Pier* | 0.324 ± 0.034 | 0.184 ± 0.006 | 0.047 ± 0.004 |

**Result, cumulative IoU.** Shown because every earlier round used it.
It cannot see placement (E53): "yesterday's map, unchanged" beats every
forecaster on it.

| Fire | Lagged persistence | Lagged Circle | `sc_all` | `fresh_whole` | `fresh_recent` |
|---|---|---|---|---|---|
| Bear | 0.902 | 0.912 | 0.649 ± 0.012 | 0.698 ± 0.004 | 0.836 ± 0.003 |
| Brattain | 0.889 | 0.900 | 0.620 ± 0.033 | 0.760 ± 0.003 | 0.866 ± 0.001 |
| Buck | 0.957 | 0.944 | 0.736 ± 0.018 | 0.744 ± 0.004 | 0.869 ± 0.002 |
| Chimney | 0.882 | 0.867 | 0.750 ± 0.017 | 0.807 ± 0.005 | 0.855 ± 0.003 |
| Ferguson* | 0.919 | 0.915 | 0.792 ± 0.016 | 0.831 ± 0.002 | 0.882 ± 0.001 |
| Pier* | 0.953 | 0.946 | 0.701 ± 0.024 | 0.800 ± 0.003 | 0.922 ± 0.002 |

**Part 2: handed the area, is the model's shape better than the active
ring's?** (TEST_PLAN v2.11, registered after part 1 and before this
rerun.) Every report carries the consensus trimmed or padded to the
observed area. For re-seeded runs its new-fire scores were being
measured from the wrong mask (a flag; fixed in `2e19982`), so
`fresh_recent` was rerun, 30 runs. Each reproduces part 1's consensus
scores exactly; only the area-matched growth scores are new. Now both
columns on the right are handed the area.

| Fire | Lagged barrier ring | Lagged active ring | `fresh_recent`, its own area | `fresh_recent`, handed the area | Handed the area − active ring |
|---|---|---|---|---|---|
| Bear | 0.811 | 0.869 | 0.741 ± 0.003 | 0.788 ± 0.002 | −0.081 |
| Brattain | 0.556 | 0.663 | 0.637 ± 0.001 | 0.666 ± 0.002 | +0.003 |
| Buck | 0.621 | 0.856 | 0.740 ± 0.010 | 0.818 ± 0.003 | −0.037 |
| Chimney (not pre-fire) | 0.531 | 0.696 | 0.691 ± 0.004 | 0.730 ± 0.004 | +0.034 |
| Ferguson* | 0.627 | 0.782 | 0.756 ± 0.002 | 0.780 ± 0.001 | −0.003 |
| Pier* | 0.624 | 0.809 | 0.782 ± 0.003 | 0.792 ± 0.002 | −0.018 |

Tolerant F1 above. On growth IoU the differences from the active ring
are Bear −0.105, Brattain +0.009, Buck −0.068, Chimney +0.019, Ferguson
−0.028, Pier −0.057.

*Prediction (within 0.05 of the active ring on at least four of six;
above it by more than 0.05 on at most one):* **held**: within 0.05 on
five, above by more than 0.05 on none. Bear is 0.081 below.

What part 2 says: handed the area, the model draws about the same new
fire as a ring grown nearest-first from yesterday's new fire. On
Brattain, Chimney and Ferguson its deficit in part 1 was area, and
with the area it is level or a little ahead. On Bear, and on Buck and
Pier cell for cell, its shape is worse than the ring's. Nowhere does
the model's own spread rule (fuel classes, slope table, learned rates)
add placement skill beyond knowing which flank is alive. That is the
next thing to earn.

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | `fresh_whole` above `sc_all` on tolerant F1 beyond 2 sd on at least four of six | **Held.** Five; Buck ties |
| 2 | `fresh_recent` above `fresh_whole` beyond 2 sd on at least four of six | **Held.** All six, by 0.19–0.45 |
| 3 | `fresh_recent` reaches the active ring on none, and gets within 0.05 of the plain barrier ring (or above) on at most two | **Half.** Under the active ring on all six (Chimney by 0.005). But *above* the plain ring on five, not two: I under-estimated the model |
| 4 | Cumulative IoU: `fresh_whole` above `sc_all` on at least five; below lagged persistence on all six | **Held.** Five (Buck ties); below on all six |

**What it means.**

- **The model can place new fire.** Given yesterday's map and told
  which part of the edge was moving, it beats a plain ring around
  yesterday's fire on five fires of six within 375 m, and on four of
  six cell for cell (Buck ties, Bear is below). The ring has the day's
  true area; the model predicts its own, and gets the whole burned
  area within 5–13 % as a typical error (not the day's growth: see the
  correction above). No earlier configuration had beaten a
  like-for-like null on a new-fire score.
- **Two things were hiding that.** Both were in how the comparison was
  set up, not in the spread rule. First, the "start from yesterday's
  perimeter" arm never did (E58): each member dragged along every cell
  it had ever wrongly burned. Second, a fire's edge is mostly dead, and
  a model handed the whole edge as live fire burns outward from all of
  it. `fresh_whole` shows the second effect alone: clean start, whole
  rim, and it is under the plain ring on every fire.
- **Which flank is alive is worth more than everything else tested in
  this round put together.** Fuel maps, slope, Rothermel rates and
  hourly weather moved placement scores by a few hundredths. This
  moves them by 0.19 to 0.45.
- **The model is not yet better than the simplest use of the same
  information.** The ring grown from yesterday's new fire, handed the
  true area, is still ahead on every fire: by 0.005 on Chimney, 0.03 on
  Ferguson, Brattain and Pier, 0.12–0.13 on Bear and Buck. Part of that
  is area (the ring is given it). Whether the model's *shape* is better
  or worse than that ring's is the next thing to measure.
- **Bear is the fire where this helps least.** It is also where a plain
  ring already puts 77 % of its cells beside recent fire (E57), so
  there is less dead edge to exclude.
- **The filter adapted.** With only the live rim lit, the learned
  ignition probability and burn duration both settle higher (p0
  0.14–0.17 against 0.12–0.13; duration 11–13 steps against 8–10):
  fewer burning cells, each doing more.

**On the old headline.** Earlier rounds judged the model free-running
from the ignition, against the Circle, on cumulative IoU, and it lost
on five fires. That comparison stands as run and this experiment does
not change it. What changes is which question is being asked. A
one-day forecast from the latest mapped perimeter is the operational
question, and on it the model now beats the plain-ring null. On
cumulative IoU nothing beats "no change since yesterday", which is why
that score is no longer the one to read.

**Consequences, as pre-registered.**

1. `SMC_STATE_CORRECTION=fresh` with `SMC_SEED_RIM=recent` is how an
   observed perimeter is loaded into the model from here on. It is not
   yet the default in code; that waits for the user's decision.
2. The comparison with the lagged rings is now like for like, and the
   ring to beat is the active one.
3. What is left is area and the shape of a day's spread from a lit rim.

**Questions this raises.**

1. Answered in part 2: handed the area the model equals the active
   ring on five fires and is under it on Bear. What on Bear (and, cell
   for cell, Buck and Pier) makes a day of the model's spread worse
   than nearest-first?
2. Now that the right flank is burning, do wind, slope and fuel rates
   add anything? They were tested against a ring that was wrong about
   the flank. Both the ladder (rates on top of the active ring) and the
   model (the arrival kernel, Rothermel rates) can ask this again, and
   Ferguson, whose growth does follow the wind, is the place to look.
3. How far ahead does it hold? Two- and three-day forecasts from the
   last perimeter.
4. A free-running forecast cannot be reset each day. Can a member's
   own burn-out do the job, so that dead flanks stay dead without an
   observation?

**Verdict.** Positive. The recommended model, rebuilt daily from the
observed perimeter with only the moving rim alight, beats the plain
lagged ring on new-fire placement on five of six fires.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, observation painted on the member's own grid (`sc_all`; one day ahead) | Ours, rebuilt from yesterday's perimeter, whole rim lit (one day ahead) | Ours, rebuilt, only the rim that moved lit (one day ahead) | Lagged persistence (no model, predicts no growth) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.649 | 0.698 | 0.836 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.620 | 0.760 | 0.866 | 0.889 | 0.69 | — |
| Buck | 0.736 | 0.744 | 0.869 | 0.957 | 0.61 | — |
| Chimney | 0.750 | 0.807 | 0.855 | 0.882 | 0.66 | — |
| Ferguson* | 0.792 | 0.831 | 0.882 | 0.919 | 0.52 | — |
| Pier* | 0.701 | 0.800 | 0.922 | 0.953 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet,
held-out fires, new growth only, 12 h: PR-AUC 0.071 against a
ring-distance null's 0.037.

How to read it. Our three columns are one-day-ahead forecasts restarted
from each day's observed perimeter. The published columns are whole-fire
simulations from the ignition, fitted to these same perimeters. Ours
are higher, and that is the protocol, not the model: the "no change
since yesterday" column is higher still. This table should not be read
as our model beating the neural CA. The comparison that would mean
something is on new fire only, from the same starting perimeter, and no
published result on these fires reports it. FireGraphNet reports that
kind of score on other fires: a learned model at about twice a
ring-distance null. Ours is at 0.8–1.4 times the plain ring on
exact-cell growth IoU, with a ring that is handed the area.

**Provenance.** `binary_git b083415` on all 66 reports, clean tree; 57
minutes at 2 workers. Raw reports in
`results/experiments/exp59_fresh_rebuild/`. `sc_all` rows from E58
(`binary_git dd15d6b`), reproduced exactly on this binary for seed 0.
Part 2: `binary_git 2e19982`, 30 reports in
`results/experiments/exp59_shape/`, 26 minutes.
