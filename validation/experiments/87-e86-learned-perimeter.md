# E86 — a forecaster learned from the fires themselves, perimeters only · NEGATIVE — boosted trees given every perimeter fact at once are worse than the lookup table (ahead on 18 of 44 unseen fires, median −0.013); with the geometry alone they gain +0.006; the perimeters hold nothing more about place, in a table or in a learner

_Round 9 (2026-11-19) · no model: boosted trees on twelve per-cell features from the perimeters, fitted on 22.1 million sampled cells of the 56 FEDS fires of 2016–2019, scored on 15.2 million of the 44 fires of 2020–2021, one day ahead, against E83's table on the same cells · runner `exp_r9_e86.py` · results `exp86_learned_perimeter.json` (first, mis-scored run kept in `exp86_first_run/`) · pre-registered TEST_PLAN v3.24 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Three facts added to the distance table one at a time
had each gained almost nothing. This gave a learner all of them at
once, plus the fire's heading and its recent growth, and let it
combine them freely. It does worse than the table: median skill
+0.109 against +0.139, ahead on 18 fires of 44. Take away the
features that describe the whole fire (its growth on the last three
days, its area, its age) and the trees edge ahead of the table, by
+0.006 on 26 fires of 44: under the gate, and about what the single
facts gave. Given only what the table knows, the trees are level with
it. So the table is not the limit. The perimeters are. This is the
fifth test to say so (E64, E71, E84, E85, here) and the last one
planned; the same learner now gets fuel, barriers and terrain.

**Question.** Do all the perimeter facts together, in a learner that
can combine them, beat the table?

**What we ran.** One row per sampled cell outside the perimeter at a
night pass; target "burned by the next night pass". Features:
distance from the edge that moved and from the whole perimeter;
yesterday's run of the nearest stretch (E84); the share burned of the
1.1 km and the 4.1 km square around the cell, and the share of the
smaller that is moving edge (E85); the cosine between the direction to
the cell and the fire's heading; growth in each of the last three
days, area, age. HistGradientBoosting, defaults, seed 0. Cells are
sampled (up to 150 per 125 m distance bin per fire-day to 10 km) and
weighted by what they stand for.

**Result.**

| Forecaster | Median skill (quartiles) | Above the reference on | Median gain (quartiles) | Fires above zero | Gate |
|---|---|---|---|---|---|
| Reference table (E83), on the sampled cells | +0.139 (+0.093 to +0.167) | | | 42 | |
| Trees, every perimeter feature (primary) | +0.109 (+0.035 to +0.178) | 18 of 44 | −0.0127 (−0.0618 to +0.0235) | 35 | fails |
| Trees, what the table knows (distance, yesterday's growth) | +0.122 (+0.092 to +0.163) | 19 of 44 | −0.0025 (−0.0278 to +0.0134) | 42 | |
| Trees, all but the heading | +0.131 (+0.095 to +0.194) | 25 of 44 | +0.0079 (−0.0454 to +0.0301) | 36 | |
| Trees, the geometry only (no growth history) | +0.141 (+0.095 to +0.185) | 26 of 44 | +0.0060 (−0.0252 to +0.0197) | 42 | |

Sampling check: the table's skill on the sampled cells against its
exact skill from E83: median +0.139 against +0.138; the largest
difference on any fire is 0.016.

Reading the rows:

- *The full set loses.* Its quartiles are wide (−0.06 to +0.02): on
  some fires the trees are far worse than the table, and that is
  where the median goes.
- *The whole-fire features are the damage.* Growth history, area and
  age are the same for every cell of a fire-day. With 56 training
  fires a tree can use them to recognise fires, not to learn fire.
  Without them the trees are ahead of the table on 26 of 44.
- *The heading hurts too.* Dropping it alone moves the median gain
  from −0.013 to +0.008. A fire's heading yesterday, as a feature, is
  worse than no heading: E84 again, from another side.
- These three readings come from four fits on one set of test fires
  and are not gates. They say which way each feature pushed here; a
  second sample would be needed to size them (rule 10).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on the size of the gain: ahead on at least 60 % of fires by under 0.01 | half: it fails, and not narrowly: ahead on 18 of 44, median −0.013 |
| 2 | Trees given only what the table knows are within 0.005 of it | held: −0.0025 |
| 3 | The heading is worth under 0.003 | held in the letter: it is worth less than nothing (−0.02) |
| 4 | Without the growth history the trees are more than 0.01 below the full set | **failed**, reversed: 0.019 above |
| 5 | The table on the sampled cells is within 0.01 of its exact skill on every fire | **failed**, narrowly: 0.016 on the worst fire; the medians agree to 0.001 |

**Questions this raises, and what would answer them.**

1. *Does the ground ahead say which side burns?* The one large input
   not yet tried on the hundred fires. Pre-fire fuel groups, the
   share of each cell that cannot burn, canopy, slope and elevation
   are now on every fire's grid (fetched today; the ten fires of 2016
   carry their own scars in the only fuel version the service has and
   are left out). Test: this learner with the geometry features, with
   and without the ground, on the same cells. E87, next.
2. *Would whole-fire features help with more fires?* Fifty-six is too
   few to learn from features that take one value per fire-day. The
   FEDS record has 346 fires that meet the selection; the set can be
   widened without new method. Not ticketed until E87 says whether
   the learner is worth scaling.

**What this means.**

- From the perimeters alone, the table of E83 is as good as anything
  found: single facts add under 0.003, a learner with all of them
  adds at most 0.006 and can easily do worse.
- A learner is not automatically at least as good as a table. Handed
  features that identify the fire, it overfits 56 fires.
- The reference row stays the table.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`).
FireGraphNet's ablation on held-out fires: a network on per-cell
features with no message passing scores PR-AUC 0.039 against a
ring-distance null's 0.037, "no pooled skill beyond the distance
rule". Ours, on a different score, says the same of boosted trees on
perimeter features. Next Day Wildfire Spread: a network given only
the previous fire mask reaches PR-AUC 22.9 % against 28.4 % with all
its inputs.

**Disclosures.** The first run of this experiment scored wrongly: it
left out of the error the cells that burned beyond 10 km, which every
forecaster here gives zero. Its own sampling check caught it (the
table on the sample at +0.165 against +0.138 exact). The scoring was
fixed to do what the script's description already said, and the run
repeated. The first run's table had been seen (same order of the
rows, every skill about 0.03 higher); nothing else was changed
between the runs, and both result files are kept. Sample counts were
printed before the plan was written; no fit was.

**Provenance.** Scripts at `f8c71f3`; scikit-learn 1.7.2, seed 0,
two threads; about ten minutes to build the samples and five for the
four fits.
