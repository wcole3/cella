# E89 — distance through burnable ground · NEGATIVE on size — a distance that goes round what cannot burn beats the straight line on 32 of 44 unseen fires, by +0.0009 of skill (gate: 60 % and 0.01); barriers lengthen the path for one cell in thirteen and that is all they do

_Round 9 (2026-11-19) · no model: E83's distance table with the distance measured three ways, counted on the 47 pre-fire FEDS fires of 2017–2019, scored on the 44 fires of 2020–2021, one to three days ahead · runner `exp_r9_e89.py` (scikit-image 0.25.2 for the shortest paths) · results `exp89_through_fuel.json` · pre-registered TEST_PLAN v3.27 · ticket DS-045 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Facts about the ground under a cell add nothing to the
table (E87). The model, which spreads through the ground between the
edge and the cell, adds something on six fires (E76). The simplest
no-model thing that looks at what lies between is the length of the
shortest path that never crosses ground that cannot burn. It helps
on most fires and by almost nothing: ahead of the straight-line table
on 32 of 44 at one day, median gain +0.0009. Lakes, rock and farmland
lengthen the way to 7.5 % of the cells within 10 km of a moving edge.
The rest are exactly as far as they were.

**Question.** Does a distance that goes round what cannot burn beat a
straight line?

**What we ran.** E83's forecasts and split, on the pre-fire fires.
Three tables by distance from the edge that moved, each split by
whether the fire grew the day before:

| Table | Distance |
|---|---|
| Straight line (reference) | Euclidean |
| Grid path | the shortest path over the grid's eight directions, nothing in the way (up to 8 % longer than the straight line; the fair partner of the next) |
| Through fuel | the shortest such path that crosses no cell at least half of which cannot burn; a cell no path reaches is read from its own table by straight-line distance |

**Result.**

| Days ahead | Straight-line table: median skill (quartiles) | Grid-path table: median | Through-fuel table: median (quartiles) | Through fuel above the straight line on | Median gain (quartiles) | Above the grid path on | Median gain | Gate |
|---|---|---|---|---|---|---|---|---|
| 1 | +0.138 (+0.096 to +0.172) | +0.138 | +0.137 (+0.098 to +0.174) | 32 of 44 | +0.0009 (−0.0002 to +0.0023) | 31 of 44 | +0.0009 | fails |
| 2 | +0.152 (+0.105 to +0.188) | +0.152 | +0.153 (+0.106 to +0.195) | 28 of 44 | +0.0011 (−0.0012 to +0.0033) | 28 of 44 | +0.0009 | |
| 3 | +0.151 (+0.126 to +0.196) | +0.150 | +0.151 (+0.127 to +0.201) | 28 of 44 | +0.0011 (−0.0020 to +0.0042) | 29 of 44 | +0.0010 | |

On the training fires, of the 39.5 million cells within 10 km of a
moving edge, 7.5 % are a 125 m step or more further through fuel than
by the open grid path, and 6.5 % are cut off (mostly the cells that
cannot burn themselves).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on size | held: +0.0009 |
| 2 | Through fuel is above the open grid path on more than half the fires, by a median under 0.005 | held: 31 of 44, +0.0009 |
| 3 | The open grid path is within 0.003 of the straight line | held: the medians are equal to three places |

**Questions this raises, and what would answer them.**

1. *Does the model do better than a path length on these same fires?*
   That is E88, running: the model's probability map on the pre-fire
   FEDS fires, read by a table, against the distance table, with the
   same gate. Its pilot on five fires gave +0.002.
2. *Is LANDFIRE's "cannot burn" the barrier that matters?* Roads,
   rivers narrower than a cell, old burns and retardant lines stop
   fires and are not in a 30 m fuel map binned to 125 m. The fetch's
   disturbance layer marks old burns; a table that treats ground
   burned in the last few years as slow is the cheap next version.
   Not ticketed: wait for E88.

**What this means.**

- What lies between the edge and a cell, measured as a path length
  through burnable ground, is right in direction (73 % of fires) and
  worth a tenth of the gate.
- With E84 to E87: five no-model additions to the distance table, on
  a hundred fires, none over +0.003. The table of E83 is the
  no-model forecast.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`). The
published models that route fire through fuel (FARSITE, ELMFIRE,
Cell2Fire, the cellular automata) are scored on final or daily masks
against observed perimeters, none against a distance rule; the one
that is (FireGraphNet, PR-AUC 0.071 against a ring-distance null's
0.037 on held-out fires) gains by message passing between cells, of
which a shortest path is the crudest form.

**Disclosures.** The share of cells whose path is lengthened was
printed before the plan was written; no probability and no score
was. The first version of the pre-flight compared the through-fuel
path with the straight line and found 79 % of cells "differ", which
was the grid's eight-direction metric, not barriers; the open
grid-path table was added as the fair partner before the plan was
written. Cells with no fuel data count as passable. The 0.5 cut on
the unburnable share was fixed in the plan and not varied.

**Provenance.** Scripts at `c63efe6`; no binary; about fifteen
minutes.
