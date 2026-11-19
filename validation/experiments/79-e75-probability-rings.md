# E75 — forecasts as probability maps · POSITIVE — a forecast that says how likely each cell is to burn, read off a table of "share burned by distance from the edge that moved", beats doing nothing on 31 of 37 unseen fires (median Brier skill +0.12); the same ring forced to commit to a 0/1 map loses on all 37

_Round 9 (2026-11-19) · no model: per-cell burn probabilities from distance tables learned on the 56 FEDS fires of 2016–2019, scored on the 37 fires of 2020–2021 with at least five scored days (1,261 days, quiet days included) · runner `exp_r9_e75.py` (`--table` rebuilds the tables) · results `exp75_probability_rings.json` · pre-registered TEST_PLAN v3.12 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E74 ended on an uncomfortable fact: one day ahead, on a
hundred fires, nothing beats "the fire does nothing" on the overlap
of burned masks, not even a ring told the true amount, because a mask
must commit to cells and no forecaster here places half of them
right. This experiment changes what a forecast is. Instead of a mask,
a probability for each cell: of all the cells that sat 250 m outside
the edge that moved, on fires of earlier years, 29 % had burned by the
next night; so a cell 250 m outside today's moving edge gets 0.29.
Scored by the Brier score, with "no growth" as the forecast that
gives every unburned cell zero, that table has skill above zero on 29
fires of 37 with a median of +0.09. Split into two tables by whether
the fire grew the day before, 32 of 37 and +0.13. Split by the
weather fit's call, 31 of 37 and +0.12: the pre-registered gate (80 %
of fires, median 0.05) passes. It is the first forecast in this
campaign to beat persistence out of sample on a proper score, and
there is no model in it. Committing the same information to a 0/1
ring loses on every fire, with a median skill of −0.46.

**Question.** Scored as a probability per cell, does a ring-shaped
forecast beat "no growth"?

**What we ran.** The days and fires of E74. A forecast is a table
learned from the training fires: the share of cells at each distance
(125 m steps to 5 km; nothing beyond) from a starting line that had
burned by the next night pass.

| Table | Starting line, and how it is split |
|---|---|
| Whole perimeter | distance from the whole issuing perimeter |
| Edge that moved | distance from the edge that burned in the last day |
| by yesterday | that, as two tables: after a day the fire grew, and after a day it did not |
| by the weather fit (primary) | that, as two tables: days E73's classifier calls growth, and days it does not |

Score: the sum over cells outside the issuing perimeter of
(probability − outcome)², over a fire's days. Skill is one minus that
over "no growth"'s sum, which is simply the number of cells that
burned. Above zero beats doing nothing.

**Result.**

| Forecast | Median skill (quartiles) | Fires with skill above zero | Worst fire | Best fire |
|---|---|---|---|---|
| Rim ring on yesterday's growth, as a 0/1 map | -0.457 (-0.670 to -0.359) | 0 of 37 | -24.676 | -0.143 |
| Distance from the whole perimeter | +0.035 (+0.000 to +0.060) | 28 of 37 | -5.392 | +0.096 |
| Distance from the edge that moved | +0.093 (+0.038 to +0.150) | 29 of 37 | -9.397 | +0.252 |
| Edge that moved, by whether the fire grew yesterday | +0.130 (+0.066 to +0.162) | 32 of 37 | -3.046 | +0.273 |
| Edge that moved, by the weather fit's call | +0.122 (+0.052 to +0.163) | 31 of 37 | -3.992 | +0.258 |

| Comparison | First ahead | Second ahead | Median difference |
|---|---|---|---|
| Distance from the edge that moved against distance from the whole perimeter | 25 | 12 | +0.0738 |
| Edge that moved, by whether the fire grew yesterday against distance from the edge that moved | 28 | 9 | +0.0182 |
| Edge that moved, by the weather fit's call against edge that moved, by whether the fire grew yesterday | 19 | 18 | +0.0021 |
| Edge that moved, by the weather fit's call against distance from the edge that moved | 27 | 10 | +0.0197 |

The gate (skill above zero on 80 % of fires, median at least 0.05,
for the weather-called table): 31 of 37, +0.122, passes.

The fires with large negative skill are fires that hardly grew over
their scored days: the denominator is the number of cells that burned,
and a table that puts 0.4 on the first ring every day against almost
no burning loses badly in relative terms. Six of 37 are below zero
for the primary table.

**The tables themselves.** Share of cells that burn by the next night
pass, by distance from the edge that moved:

| Distance | All days | After a day with growth | After a day without | Weather fit calls growth | calls none |
|---|---|---|---|---|---|
| 125 m | 0.395 | 0.459 | 0.108 | 0.503 | 0.055 |
| 250 m | 0.286 | 0.337 | 0.076 | 0.374 | 0.022 |
| 375 m | 0.223 | 0.265 | 0.056 | 0.295 | 0.011 |
| 500 m | 0.169 | 0.204 | 0.040 | 0.227 | 0.005 |
| 750 m | 0.110 | 0.134 | 0.024 | 0.149 | 0.002 |
| 1000 m | 0.078 | 0.096 | 0.016 | 0.107 | 0.001 |
| 1500 m | 0.041 | 0.052 | 0.008 | 0.058 | 0.000 |
| 2000 m | 0.024 | 0.030 | 0.006 | 0.034 | 0.000 |
| 3000 m | 0.010 | 0.013 | 0.003 | 0.015 | 0.000 |
| 4000 m | 0.006 | 0.007 | 0.002 | 0.009 | 0.000 |
| 5000 m | 0.003 | 0.004 | 0.002 | 0.005 | 0.000 |

Half the cells 125 m outside a moving edge burn by the next night on
a day the weather fit calls growth; one in twenty on a day it calls
quiet. At a kilometre it is one in ten; at five kilometres, one in
two hundred. That curve is the fire's "depth" stated as odds, which
is as much as E71 said could be known about it.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | held (31 of 37, median +0.122) |
| 2 | The edge-that-moved table beats the whole-perimeter table on at least 70 % of fires | **failed**, narrowly: 25 of 37 (68 %); median gain +0.074 |
| 3 | Splitting by the weather fit beats splitting by "yesterday" on more than half | held in the letter: 19 against 18, median +0.002. A tie |
| 4 | The rim ring on yesterday's growth as a 0/1 map has skill below zero on at least 80 % of fires | held (all 37) |
| 5 | Median skill of the best table under 0.15 | held (+0.130) |

**Questions this raises, and what would answer them.**

1. *Why does the weather split only tie "did it grow yesterday"?*
   Two reasons, one of them my shortcut. The classifier's calls on the
   training days are in-sample, so its "calls none" table is too
   confident (0.055 at 125 m against 0.108 for "after a day without
   growth") and pays for it on test days it gets wrong. And E73
   already showed weather adds little beyond yesterday's growth.
   *Follow-up:* cross-fitted calls, and the classifier's probability
   used as a continuous weight instead of a yes/no.
2. *How much better can a table get?* The split by yesterday adds
   0.02 to 0.04 of skill; the edge that moved adds 0.07 over the
   whole perimeter. Further splits are cheap to try out of sample
   (days since the last detection; the size of yesterday's growth in
   three bands; direction relative to yesterday's growth) and each is
   a statement about fire behaviour that can be read off the table.
   *Follow-up:* a small set of such tables, fitted on 2016–2019,
   compared on 2020–2021.
3. *Where does the model stand on this score?* It already writes a
   burn-probability map, and Round 5 scored its Brier against the
   Circle's. *Follow-up:* the six campaign fires, model's probability
   map against this table (learned from the hundred fires, which
   exclude the six), same Brier skill against "no growth". That is
   the fairest test of the model so far: it no longer has to commit
   to a threshold, and neither does its opponent.
4. *Is one day special?* E74's arithmetic said masks can beat
   persistence at three days. The same tables at two and three days
   would say how the odds spread with lead.

**What this means.**

- There is now a forecaster that beats persistence out of sample: a
  distance table from the edge that moved, split by whether the fire
  grew yesterday. It took no model, no fuel, no terrain and (so far)
  no real help from weather.
- The form of the forecast was the obstacle in E72 and E74, not the
  information. A mask throws away the forecaster's uncertainty and is
  then punished for it.
- This table is the row to set beside any model's probability map
  from here on. A model that cannot beat a lookup table by distance
  has not learned where fire goes.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`). The one
published result we hold that is scored on new fire with a
probability-ranking metric is FireGraphNet's: PR-AUC 0.071 on
held-out fires at 12 hours against 0.037 for a ring-distance null,
that is, a learned model about doubling a distance rule on a low
base. Our table *is* a distance rule, calibrated; we have not
computed PR-AUC for it, so the two cannot be put in one column. The
published whole-mask figures (neural CA 0.52–0.74 over 20 days,
PyTorchFire 0.41–0.53 in sample) carry no persistence row; on this
set persistence alone scores 0.955 at one day (E74).

**Disclosures.** The training counts were printed before the plan was
written; no probability or score was. The weather classifier's calls
on training days are in-sample (stated in the plan as a known
weakness). Distances are straight-line on a 125 m grid with no
barriers. Fires in the set were selected for having grown to 50 km²,
so the tables' odds are those of fires that turned out large.

**Provenance.** Scripts at `8da294a`; scikit-learn 1.7.2; no binary;
about 30 s.
