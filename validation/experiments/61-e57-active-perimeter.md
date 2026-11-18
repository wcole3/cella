# E57 — yesterday's growth as an input · POSITIVE — a ring grown from where the fire last grew beats the plain ring on all six fires; the first "where" input to pass the ladder, and it needs no map and no weather

_Round 8 (2026-11-17) · part 1: deterministic, `nulls` mode, three active-perimeter rungs × two forms × six fires, on the `prefire_lf2016` variant; part 2: a direct count of growth direction, no forecaster · runner `exp_r8_e57.py` (`--table` rebuilds every table) · results `exp57_active_ladder.json`, `exp57_direction.json` · pre-registered TEST_PLAN v2.8 · ticket DS-029 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Slope, fuel, textbook spread rates and hourly weather all
failed the same test: none placed a day's new fire better than a plain
ring around yesterday's perimeter. All of them let the whole perimeter
spread. This experiment tried the simplest thing they leave out: a fire
keeps growing where it grew yesterday. A ring that starts from
yesterday's new fire, with no map and no weather, beats the plain ring
by 0.06 to 0.24 on every fire. A direct count says why: 81–100 % of
each day's new fire is nearest to the part of the perimeter that burned
the day before. The same count shows growth following the day's wind on
one fire of six (Ferguson) and running against it or across it on the
rest. The recommended model's ensemble sits far below this new floor,
so the next question is why it is not using something its own state
already holds.

**Question.** Does what the fire did yesterday say where it goes today?
And, counted directly: does a day's growth go the way the previous
day's went, the way the wind blew, or uphill?

**What we ran, part 1.** Three rungs added to the ladder. Each is the
plain barrier ring with one change: every cell of yesterday's fire
starts late by `alpha` times its distance, through the burn, to the
cells that burned in the window before. With `alpha` 0 it is the plain
ring. `active_half` (0.5), `active` (1: new fire is taken nearest-first
from yesterday's new fire), `active_3` (3). Fixed before the run, not
tuned. They read barriers and past perimeters only. Two forms: lagged
(yesterday's *observed* growth: the gate) and from the ignition (the
rung's own growth). Every rung E55 ran came out identical in this run.

**Result, the gate.** Lagged form, pooled tolerant F1 on new fire;
difference from the lagged `barrier`. Bar 0.05.

| Fire | `barrier` | `active_half` | `active` | `active_3` | `active`, absolute |
|---|---|---|---|---|---|
| Bear | 0.811 | +0.055 | +0.057 | +0.058 | 0.869 |
| Brattain | 0.556 | +0.098 | +0.107 | +0.109 | 0.663 |
| Buck | 0.621 | +0.232 | +0.235 | +0.237 | 0.856 |
| Chimney (not pre-fire; these rungs read no fuel map) | 0.531 | +0.157 | +0.166 | +0.168 | 0.696 |
| Ferguson* | 0.627 | +0.150 | +0.155 | +0.156 | 0.782 |
| Pier* | 0.624 | +0.181 | +0.185 | +0.186 | 0.809 |
| Pre-fire fires above / below | | 5 / 0 | 5 / 0 | 5 / 0 | |

Needed to pass: above on three of five, below on none. All three rungs
are above on all five, and on Chimney.

Exact-cell growth IoU agrees (bar 0.02):

| Fire | `barrier` | `active_half` | `active` | `active_3` |
|---|---|---|---|---|
| Bear | 0.283 | +0.045 | +0.047 | +0.048 |
| Brattain | 0.229 | +0.059 | +0.065 | +0.066 |
| Buck | 0.171 | +0.108 | +0.114 | +0.118 |
| Chimney | 0.216 | +0.114 | +0.121 | +0.123 |
| Ferguson* | 0.236 | +0.096 | +0.098 | +0.099 |
| Pier* | 0.210 | +0.113 | +0.115 | +0.115 |

For scale, the largest gain any earlier input made on this score was
+0.02 on a fire with a pre-fire map (E55, slope on Brattain) and +0.04
on Chimney.

**Result, from the ignition: this form tests nothing.** Mean
cumulative IoU differs from `barrier` by 0.000 on Bear, Brattain,
Chimney and Ferguson, −0.018 on Buck, −0.006 on Pier. The reason is in
the construction, and I should have seen it before the run: a ring's
own last growth is a band all the way round its previous mask, so
every perimeter cell is "active" and the rung is the plain ring. It
differs only where barriers stop the band from closing. The
information is in which parts of the *real* perimeter moved, and a
free-running ring has thrown that away by its second day.

**What we ran, part 2: a count.** No forecaster. For every window with
at least 200 new cells: the net direction the fire grew in, and how
that compares with the previous window's growth direction and with the
wind; and where the new fire started from.

Growth direction against each candidate. Cosine: +1 same direction, 0
at right angles, −1 opposite; weighted by the amount and one-sidedness
of the growth. In brackets: windows within 45° / windows compared.

| Fire | Windows | The previous window's growth | HRRR day wind | HRRR wind, windiest hour | ERA5 day wind |
|---|---|---|---|---|---|
| Bear | 14 | +0.17 (5/13) | −0.24 (2/14) | −0.23 (3/14) | −0.03 (3/14) |
| Brattain | 11 | +0.37 (4/10) | −0.07 (1/11) | −0.31 (1/11) | +0.36 (3/11) |
| Buck | 27 | +0.79 (17/26) | −0.17 (4/27) | −0.06 (6/27) | +0.14 (7/27) |
| Chimney | 15 | +0.59 (8/14) | +0.03 (1/15) | +0.06 (1/15) | −0.11 (1/15) |
| Ferguson* | 26 | +0.58 (14/25) | **+0.71** (15/26) | +0.55 (15/26) | +0.59 (9/26) |
| Pier* | 22 | +0.37 (14/21) | −0.02 (6/22) | +0.15 (6/22) | +0.04 (2/22) |

A direction picked at random would land within 45° on one window in
four.

Where new fire starts, and whether it is uphill. Shares of new cells,
pooled over windows, beside the same share for an equal-area ring
around the previous perimeter.

| Fire | New fire nearest to yesterday's new fire | The ring's share | New fire higher than the perimeter it is nearest to | The ring's share |
|---|---|---|---|---|
| Bear | 96 % | 77 % | 45 % | 43 % |
| Brattain | 100 % | 70 % | 43 % | 37 % |
| Buck | 81 % | 52 % | 43 % | 48 % |
| Chimney | 100 % | 56 % | 56 % | 39 % |
| Ferguson* | 97 % | 60 % | 55 % | 44 % |
| Pier* | 94 % | 60 % | 46 % | 48 % |

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | `active` passes the gate | **Held.** Above on five of five, and on Chimney |
| 2 | More is not better without limit; `active_half` lies between | **Held.** `active_3` is at most 0.002 above `active`; `active_half` lies between on all six |
| 3 | From the ignition `active` is below `barrier` on at least three | **Failed, and the form was badly designed**: it cannot differ from the plain ring (above) |
| 4 | New fire starts from yesterday's new fire at 1.5 times the ring's rate on five of six | **Failed on the number.** 1.25 to 1.77 times; at least 1.5 on four (not Bear, Brattain). The ring's own share is higher than I assumed |
| 5 | Growth direction persists (cosine over +0.3 on four of six) | **Held.** Five of six; Bear +0.17 |
| 6 | Growth does not follow the wind at day scale | **Held.** Under +0.3 on five of six for the day wind and for the windiest hour. Ferguson is the exception at +0.71 |
| 7 | Growth is not steered uphill (within five points of the ring on four of six) | **Failed.** Within five points on two. Uphill by 6–17 points on Brattain, Ferguson and Chimney; downhill by 5 on Buck |

**What it means.**

- **A "where" input has passed, and it is the fire's own recent
  history.** Almost all of a day's new fire comes off the part of the
  perimeter that moved the day before. The rest of the perimeter is
  out, held, or burned up against something. A plain ring puts 23–48 %
  of its new cells beside those flanks.
- **How strongly the active part is preferred hardly matters.** Alpha
  0.5, 1 and 3 are within 0.01 of each other. The signal is coarse and
  robust: which side.
- **This explains the last three failures.** Rothermel rates and
  hourly wind were asked to improve on a ring that is wrong about which
  flank is alive. Their effects (±0.03 on most fires) are small beside
  that error (0.06–0.24). Their verdicts stand as tests against the
  plain ring; whether they add anything *on top of* the active ring has
  not been asked.
- **At day scale these fires did not go downwind**, except Ferguson.
  On Bear, Buck and Brattain growth ran against or across the HRRR
  wind more often than with it. That is what backing and flanking
  spread, terrain, and suppression on the downwind side would produce,
  and it is why every wind rung so far has scored as a coin flip. On
  Ferguson growth does follow the wind (+0.71), and yet E56's wind
  rungs gained only 0.03 there from yesterday's perimeter: knowing the
  direction of the day's wind is worth less than knowing which flank
  is alive.
- **Slope does steer three fires** (Chimney, Ferguson, Brattain grow
  uphill 6–17 points more than a ring would) and not the other three.
  That matches E55, where Rothermel's slope term helped on Chimney and
  Brattain and hurt on Bear.
- **The recommended model is far under the new floor.** Its ensemble
  re-seeded from yesterday's observed perimeter scored 0.16–0.49
  tolerant F1 in E53 (committed fuel map); the plain lagged ring
  0.53–0.81; the active ring 0.66–0.87. The model's cells do carry
  "burning" against "burnt out", so the information is in reach. But
  when a member is rebuilt from an observed perimeter
  (`SMC_STATE_CORRECTION`), the whole rim of unburned fuel around it is
  set burning: the model is handed the plain ring's assumption.

  > **Correction, 2026-11-18 ([E58](62-e58-recent-rim-void.md)).** The
  > last sentence is wrong, and so is "rebuilt". The observation is
  > painted onto a copy of a parent's already-burned grid; cells seen
  > in an earlier observation are already burned there, so only newly
  > observed cells are lit, and the member keeps everything it burned
  > outside the perimeter. The E53 scores quoted here are of that arm,
  > not of the model started cleanly from yesterday's perimeter. No
  > such arm existed. Consequence 2 and question 1 below are rewritten
  > as E59.

**Consequences, as pre-registered.**

1. The lagged `active` ring joins the nulls as the floor for placing
   new fire from yesterday's perimeter. An input now passes the ladder
   only if it beats that ring, not the plain one.
2. Next: why the ensemble does not use this. Start with how an observed
   perimeter is turned back into burning cells (`SMC_STATE_CORRECTION`),
   and seed only the recently burned part as burning.
3. The from-ignition form of these rungs is dropped; it cannot test
   anything.

**Questions this raises.**

1. Re-seed the ensemble with yesterday's new fire as its burning cells
   and the rest burnt out. Does the model then reach the active ring?
2. On top of the active ring, do slope (three fires) or wind (Ferguson)
   add anything? The ladder can ask this directly.
3. How much is left above the active ring? Its tolerant F1 is
   0.66–0.87. A two-day history (the part that moved on both of the
   last two days) or the perimeter's containment status may add more.
4. The counts say little fire went downwind. Is that these six fires,
   daily resolution, or suppression? A check against the containment
   records (`containment.json`) would say.

**Verdict.** Positive. Yesterday's growth passes the ladder on every
fire. It is not yet in the model.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, pre-fire fuels (one day ahead, learning as it goes) | Circle (no model, handed the observed area) | Barrier ring (no model, handed the observed area, clock restarted daily) | Lagged persistence (no model, predicts no growth) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.490 | 0.541 | 0.541 | 0.902 | 0.74 | 0.408 |
| Brattain | 0.411 | 0.450 | 0.415 | 0.889 | 0.69 | — |
| Buck | 0.626 | 0.670 | 0.641 | 0.957 | 0.61 | — |
| Chimney | 0.438 | 0.372 | 0.395 | 0.882 | 0.66 | — |
| Ferguson* | 0.331 | 0.373 | 0.368 | 0.919 | 0.52 | — |
| Pier* | 0.516 | 0.559 | 0.554 | 0.953 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test), 80 Corsican fires: best of four spread
models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels,
two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet,
held-out fires, new growth only, 12 h: PR-AUC 0.071 against a
ring-distance null's 0.037.

How to read it. This experiment's result is on new fire only, from
yesterday's perimeter, and no published model on these fires reports
that score, so the cumulative table above cannot show it. The nearest
published comparison is FireGraphNet's: scored on new growth only, a
learned model reaches twice a ring-distance null. Our active ring is
1.2 to 1.7 times the plain ring on exact-cell growth IoU with no
learning at all, which suggests a good part of what such models learn
may be which flank is alive.

**Provenance.** `binary_git 7e3c00f` on all six reports, clean tree.
Raw reports in `results/experiments/exp57_active_ladder/`. The
direction count reads `truth.json`, `weather.json` and the elevation in
`config.json` of the `prefire_lf2016` variant.
