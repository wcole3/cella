# E87 — does the ground ahead say which side burns? · NEGATIVE — fuel, barriers and terrain, given to the learner as facts about each cell, make it worse on unseen fires (ahead of the geometry-only trees on 10 of 44, median −0.017); no group of them helps alone

_Round 9 (2026-11-19) · no model: boosted trees on six geometry features with and without fourteen ground features (LANDFIRE 2016 Remap fuel and canopy, LANDFIRE elevation, on each fire's 125 m grid), fitted on 18.7 million sampled cells of the 47 FEDS fires of 2017–2019, scored on 15.2 million of the 44 fires of 2020–2021, one day ahead · runner `exp_r9_e87.py`; layers from `scripts/fetch_feds_fires_ground.py` (checks in `data/feds_fires/ground/report.md`) · results `exp87_ground.json` · pre-registered TEST_PLAN v3.25 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Direction is 0.72 of the error (E85) and the fire's
perimeters do not say it (E84 to E86). The ground was the one large
input left untried on the hundred fires: what there is to burn, what
cannot burn, which way is uphill. Handed to the learner as fourteen
facts about each cell, it makes the forecast worse: median skill
+0.106 against +0.143 for the same trees without it, ahead on 10
fires of 44. Each group alone (barriers, fuel, terrain) is a little
below the geometry-only trees too. The gate fails, and not on size:
the sign is wrong. Set beside E76, where the campaign's model, which
reads the same kind of layers, *did* add to distance on six fires,
this points at how the ground is used, not whether: a fact about a
cell says little; fire spreading through the cells between says
something. That is a reading across two different sets of fires, not
a result.

**Question.** Does the ground ahead say which side burns?

**What we ran.** E86's learner, cells and sampling. Base features:
E86's geometry less the heading (distance from the moving edge and
from the perimeter, yesterday's run, the share burned around the
cell at two scales, the share that is moving edge). Added:

| Group | Features |
|---|---|
| Barriers | share of the cell that cannot burn (water, rock, farmland, town); the same over the 1.1 km square; the same at five points on the line from the nearest moving-edge cell |
| Fuel | share of the cell in each of six fuel groups; canopy cover; share disturbed in the decade before |
| Terrain | slope; climb from the nearest moving-edge cell; climb over distance |

The ten fires of 2016 are left out: the only fuel version the service
holds describes 2016 and carries their scars (70 to 94 % of their
interiors are marked as fresh fire in it).

**Result.**

| Forecaster | Median skill (quartiles) | Above the geometry-only trees on | Median gain over them (quartiles) | Above the table on | Median gain over the table | Gate |
|---|---|---|---|---|---|---|
| Reference table, counted on the same 47 fires | +0.133 (+0.093 to +0.171) | | | | | |
| Trees, geometry only | +0.143 (+0.096 to +0.186) | | | 27 of 44 | +0.0121 | |
| Trees, geometry + all the ground (primary) | +0.106 (+0.070 to +0.187) | 10 of 44 | −0.0174 (−0.0370 to −0.0007) | 17 of 44 | −0.0121 | fails |
| Trees, geometry + barriers | +0.139 (+0.085 to +0.186) | 12 of 44 | −0.0032 (−0.0063 to +0.0020) | 24 of 44 | +0.0072 | |
| Trees, geometry + fuel | +0.145 (+0.089 to +0.181) | 15 of 44 | −0.0038 (−0.0104 to +0.0040) | 25 of 44 | +0.0080 | |
| Trees, geometry + terrain | +0.137 (+0.090 to +0.188) | 19 of 44 | −0.0012 (−0.0085 to +0.0026) | 24 of 44 | +0.0050 | |

The geometry-only trees, on these 47 training fires, are ahead of the
table on 27 of 44 by a median +0.012 (E86, on 56 fires with the
heading in: +0.006 on 26). That is the most any no-model forecaster
has gained on the table, and it is at the size of the gate, on one
set of fires.

**The ground used in the simplest way only (after the run, not
pre-registered; `diag_r9_e87_monotone.py`).** The three barrier
features alone, with the learner allowed only to *lower* a cell's
odds as more of the ground cannot burn:

| Trees | Median skill | Above the geometry-only trees on | Median gain (quartiles) |
|---|---|---|---|
| Geometry only | +0.143 | | |
| + barriers, any use | +0.139 | 12 of 44 | −0.0032 (−0.0063 to +0.0020) |
| + barriers, may only lower the odds | +0.138 | 22 of 44 | −0.0001 (−0.0028 to +0.0103) |

Held to the one use that makes physical sense, the barriers stop
hurting and still do not help: 22 fires each way. The harm in the
free fit was the learner; the absence of gain is the ground.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on size: the ground helps on at least 60 % of fires, by under 0.01 | half: it fails, the other way: ahead on 10 of 44, median −0.017 |
| 2 | Barriers carry at least half of what the ground gains | **failed**: there is no gain to share |
| 3 | Terrain alone gains under 0.003 | held: −0.001 |
| 4 | The trees with the ground are above the table on more than half the fires | **failed**: 17 of 44 |

**Questions this raises, and what would answer them.**

1. *Is the ground useless, or is the learner using it badly?* Forty
   seven fires are few, the ground differs between them more than
   within them, and trees given fourteen ways to tell fires apart
   will use them (E86 showed the same with whole-fire features). A
   learner held to simple, monotone uses of the ground (cannot-burn
   lowers the odds, and nothing else) would separate the two. Cheap;
   folded into DS-045.
2. *Why would the model gain from the ground where the learner does
   not?* The model does not look at a cell's fuel; it burns toward
   the cell through everything between. A cell behind a lake, or
   across a strip of grass that carries fire fast, is different in a
   way no per-cell fact holds. E76's gain is on six fires and this is
   on a hundred, so the comparison is not yet fair: it needs the
   model run on the hundred fires (the layers now exist). Ticket
   DS-045.
3. *Was the "barrier between" feature too crude?* Five points on a
   straight line. A distance measured through burnable ground only
   would be the honest version of "what lies between", and is the
   no-model half of question 2. Folded into DS-045.

**What this means.**

- On unseen fires, at 125 m and one day, static facts about the
  ground under a cell add nothing to a forecast of whether it burns,
  beyond how far it is from the moving edge.
- With E84 to E86 this closes per-cell facts as a route, from the
  perimeters or the ground. What is left is what happens *between*
  the edge and the cell, which is what a spread model computes.
- The reference row stays the table. The geometry-only trees are a
  candidate to replace it (+0.006 and +0.012 on two training sets)
  and have not earned it yet.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`).
FireGraphNet (HRRR weather among its inputs), on held-out fires: a
network on per-cell features with no message passing scores
PR-AUC 0.039 against a ring-distance null's 0.037 ("cell features
alone carry no pooled skill beyond the distance rule"); the same
features with message passing between cells score 0.071. Ours, with
boosted trees on a different score, is the same finding for the first
half. WildfireSpreadTS: its best network uses vegetation features
only (AP 0.372) and loses skill when given all features (0.321).

**Disclosures.** Sample counts were printed before the plan was
written; no fit was. Known before the plan, from the fetch's report:
over the 96 pre-fire fires the mean share that cannot burn is 0.031
inside the final perimeter and 0.079 in the ring outside. The ground
layers were fetched and checked by a delegated agent (placement:
0.13 % of burned cells fall on ground that cannot burn, median over
fires; elevation against the campaign pack's on the six shared fires
RMSE 1.5 to 3.5 m); I read its report and the files' shapes and did
not repeat its checks. Fuel in areas disturbed before 2016 is aged by
LANDFIRE to about 2019–2020; elevation is the 2020 product; slopes
from 125 m means are gentler than the ground's. The learner's
settings are scikit-learn's defaults and were not tuned.

**Provenance.** Scripts at `bda6af7`; scikit-learn 1.7.2, seed 0,
two threads; ground layers fetched 2026-11-19 (1.44 GB cached); about
twelve minutes to build the samples and six for the five fits.
