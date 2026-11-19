# E71 — what says how deep each stretch of the lit rim runs? · NEGATIVE — nothing we hold says it well: a learned model on eleven features reaches a rank correlation of 0.21 and 0.10 on the holdout fires against a gate of 0.30; the best single clue is how far that stretch ran yesterday (0.13–0.24 on five fires); slope ahead and the right day's wind are at zero or below

_Round 9 (2026-11-19) · no model, no ring: a count per 300 m stretch of lit rim from masks, elevation, LANDFIRE 2016 layers and HRRR read 34 h later · six fires, `prefire_lf2016` variant, 9,901 stretches in 114 windows · runner `exp_r9_e71.py` · results `exp71_rim_depth.json` · pre-registered TEST_PLAN v3.8 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** After E64, E68 and E70 the one loss left in "where" is
depth: the lit edge keeps burning nearly everywhere, but some
stretches of it run a hundred metres and others two kilometres, and
an even ring cannot tell which. This experiment asks directly, stretch
by stretch, whether anything known when a forecast is issued ranks
the stretches by how deep they will run: the slope ahead, the wind
against the stretch's facing, the fuel and canopy ahead, how far the
stretch ran yesterday, where it sits on the fire. Within a day,
nothing ranks them well. The best single clue is yesterday's own run
(rank correlation 0.13 to 0.24 on five fires, negative on Buck).
Boosted trees on all eleven features, fitted on four fires, reach
0.21 on Ferguson and 0.10 on Pier; the gate was 0.30. Slope ahead,
which I expected to help, is at zero on three fires and *negative* on
Bear and Chimney. The wind along the stretch's facing is at zero or
below on five.

**Question.** Does anything we hold when a forecast is issued say
where along the lit rim the deep runs will be?

**What we ran.** A **stretch** is the lit rim (the edge that burned in
the last window) inside one 300 m block, with at least five rim cells.
Its **depth** is the 90th percentile of the distance from the lit rim
of the next window's new cells nearest to it (0 if there are none).
Only ranks within a window are used, for depth and for every feature:
the question is where along the rim, not how much. "Ahead" means 450 m
along the outward normal.

| Feature | What it is |
|---|---|
| slope | rise ahead, uphill positive |
| wind | how much the right day's wind (HRRR, +34 h) blows along the outward normal, times ln(1 + speed) |
| advance | how far the fire ran to reach the stretch in the last window (E64's "yesterday's speed") |
| canopy | canopy cover ahead |
| nonburn, grass, shrub, timber | share of each fuel group ahead (LANDFIRE 2016) |
| burned | share of ground ahead already burned (a pocket in the perimeter) |
| head | distance from the ignition's centroid over the fire's equivalent radius |
| rimlen | lit rim cells in the stretch |

Forecasters, fitted on training fires only: each feature alone with
its sign fitted, and boosted trees on all of them and on all but
`advance`. Stretches and windows: Bear 792 in 14, Brattain 1049 in 11, Buck 1004 in 26, Chimney (not pre-fire) 1112 in 15, Ferguson* 3968 in 26, Pier* 1976 in 22.

**Result, the gate.** Rank correlation of forecast with depth within
each window, pooled over a fire's windows. In brackets: the share of
each window's deepest quarter of stretches found in the forecast's top
quarter (0.25 is chance).

| Forecaster | Ferguson* | Pier* |
|---|---|---|
| slope | +0.01 (0.26) | +0.02 (0.29) |
| wind | -0.11 (0.20) | -0.05 (0.22) |
| advance | +0.24 (0.39) | +0.13 (0.34) |
| canopy | +0.11 (0.26) | +0.06 (0.26) |
| nonburn | +0.12 (0.75) | +0.07 (0.89) |
| grass | -0.06 (0.23) | -0.08 (0.23) |
| shrub | -0.08 (0.22) | -0.06 (0.23) |
| timber | +0.11 (0.26) | +0.08 (0.29) |
| burned | +0.03 (0.34) | +0.02 (0.32) |
| head | +0.03 (0.29) | +0.01 (0.27) |
| rimlen | +0.13 (0.34) | +0.05 (0.33) |
| boosted trees, all | +0.21 (0.36) | +0.10 (0.34) |
| boosted trees, without advance | +0.15 (0.33) | +0.08 (0.30) |

| Fire | Yesterday's speed alone | Boosted trees, all | Passes |
|---|---|---|---|
| Ferguson* | +0.24 | +0.21 | no |
| Pier* | +0.13 | +0.10 | no |

**Leave one fire out, all six** (descriptive):

| Forecaster | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| slope | -0.16 (0.17) | +0.09 (0.34) | -0.06 (0.21) | -0.21 (0.21) | +0.01 (0.26) | +0.02 (0.29) |
| wind | -0.08 (0.20) | +0.04 (0.27) | -0.01 (0.25) | -0.12 (0.21) | -0.11 (0.20) | +0.05 (0.23) |
| advance | +0.17 (0.31) | +0.22 (0.38) | -0.06 (0.26) | +0.20 (0.31) | +0.24 (0.39) | +0.13 (0.34) |
| canopy | -0.04 (0.24) | +0.19 (0.28) | +0.02 (0.25) | -0.07 (0.23) | +0.11 (0.26) | +0.06 (0.26) |
| nonburn | +0.15 (0.76) | -0.14 (0.21) | +0.09 (0.65) | +0.25 (0.77) | +0.12 (0.75) | +0.07 (0.89) |
| grass | -0.05 (0.54) | +0.16 (0.25) | +0.02 (0.38) | -0.14 (0.17) | +0.06 (0.28) | +0.08 (0.32) |
| shrub | -0.08 (0.73) | +0.09 (0.35) | +0.04 (0.42) | -0.08 (0.22) | +0.08 (0.36) | +0.06 (0.42) |
| timber | +0.02 (0.45) | +0.11 (0.26) | +0.05 (0.30) | -0.09 (0.22) | +0.11 (0.26) | +0.08 (0.29) |
| burned | +0.02 (0.35) | +0.26 (0.31) | -0.00 (0.41) | +0.06 (0.33) | +0.03 (0.34) | +0.02 (0.32) |
| head | +0.06 (0.30) | +0.07 (0.30) | -0.09 (0.23) | +0.17 (0.37) | +0.03 (0.29) | +0.01 (0.27) |
| rimlen | +0.19 (0.39) | +0.02 (0.29) | -0.03 (0.27) | +0.05 (0.29) | +0.13 (0.34) | +0.05 (0.33) |
| boosted trees, all | +0.16 (0.33) | +0.08 (0.27) | +0.07 (0.28) | +0.18 (0.32) | +0.23 (0.39) | +0.18 (0.37) |
| boosted trees, without advance | +0.10 (0.28) | +0.07 (0.24) | +0.04 (0.24) | +0.15 (0.31) | +0.20 (0.35) | +0.14 (0.34) |

A caution on the bracketed figures for `nonburn`, `grass` and `shrub`:
those features are zero on most stretches, the ranks tie, and a tie at
the top quarter's threshold counts every tied stretch as "called". The
0.65–0.89 there is that artefact, not skill. The rank correlations are
not affected.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on at least one holdout fire | held (both: 0.21, 0.10) |
| 2 | Yesterday's speed alone below 0.15 on at least four of six | **failed**: below on two (Buck −0.06, Pier 0.13); 0.17–0.24 on the other four |
| 3 | Slope ahead positive on at least four of six | **failed**: three, none above 0.09; Bear −0.16, Chimney −0.21 |
| 4 | Distance from the ignition positive on at least four of six | held (five), none above 0.17 |
| 5 | The wind term below 0.15 on at least four of six | held (all six; five at zero or below) |

**Questions this raises, and what would answer them.**

1. *Yesterday's run is the best clue here, yet E64 found that using it
   as a speed makes the ring worse. Both?* Yes. A rank correlation of
   0.2 means the stretch that ran furthest yesterday is slightly more
   likely than average to run far today. E64's shape bet nearly all
   the day's growth on it. The square-root version, a gentler bet, was
   level with the even ring and a hair ahead on strict IoU at one day.
   The information is real and small; an even ring loses little by
   ignoring it.
2. *Why would fire run less far uphill?* On Bear and Chimney the
   stretches facing uphill ran shallower. One reading: by the time a
   stretch faces a steep rise it is at the foot of ground the fire has
   not managed to climb for a reason (rock, thin fuel, a ridge road
   used as a line). Another: the 450 m look-ahead crosses ridgelines
   and reads the far side. E60's slope rung had the same split
   (helped two fires, hurt Bear). *Not followed up:* a per-fire slope
   strength, which was the open item, would be fitting a sign that
   differs by fire.
3. *Is the target too noisy to predict?* Depth per 300 m stretch,
   assigned by nearest rim cell in a straight line, is rough: a run
   that fans out is credited to the stretches beside its origin. A
   coarser unit (1 km) or a smoother target would raise every
   correlation somewhat. It would not change which features carry
   signal. Not followed up.
4. *Is it predictable at all from data like ours?* Six fires cannot
   say. What they do say is that static layers at 30 m, box weather at
   3 km and the fire's own shape rank the stretches barely better than
   chance. *Follow-up:* a larger set of fires on a correct clock, from
   the FEDS archive (DS-018), where the same count can be made a
   hundred times over, and where 12-hourly steps separate the
   afternoon run from the night.

**What this means.**

- No learned per-stretch speed goes onto the ring: the gate for
  building it failed.
- Slope with a per-fire strength comes off the open list: its sign is
  not stable across fires, at the stretch level or on the ladder.
- On these six fires, at one day, the forecaster is "the edge that
  moved, evenly, the same amount as yesterday". Every refinement
  tried in this round (finer history, wind on either clock, satellite
  heat, the model's shape, learned depth) fails to improve on it.
  The next step is more fires, not more features.

**Published results beside ours.** No burned mask is scored here, so
no row of `validation/external_benchmarks.json` is on the same metric.
Context: FireGraphNet (held-out fires, new growth at 12 h) reports
PR-AUC 0.071 against a ring-distance null's 0.037: a learned model
roughly doubling a distance null on a very low base, on a far larger
training set than ours.

**Disclosures.** Bear's feature summary was printed before the plan
was written, with no depth computed. No feature-to-depth relation was
seen on any fire before the predictions. The boosted trees use
library defaults and one seed; nothing was tuned. Chimney is among the
training fires and its fuel map is not pre-fire; the fuel features
carry little weight anywhere, so this is unlikely to matter and I
have not tested it.

**Provenance.** Scripts at `0309a66`; scikit-learn 1.7.2; no binary;
19 s.
