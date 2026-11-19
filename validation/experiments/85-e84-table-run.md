# E84 — yesterday's run in the probability table · NEGATIVE — telling the table how far each stretch of the edge ran the day before adds nothing out of sample (better than the "grew yesterday" split on 24 of 44 fires, median gain +0.0025; gate: 60 % and 0.01); the pattern is real in aggregate and too small to count

_Round 9 (2026-11-19) · no model: distance tables in four classes of yesterday's run, counted on the 56 FEDS fires of 2016–2019, scored on the 44 fires of 2020–2021 (E83's forecasts: every night pass, one to three days ahead) · runner `exp_r9_e84.py`, after-the-run check `diag_r9_e84_within_day.py` · results `exp84_table_run.json` · pre-registered TEST_PLAN v3.22 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The table that beats "no growth" knows how far a cell
is from the edge that moved. This gave it one more fact: how far the
nearest stretch of that edge ran the day before (not at all, a
little, some, a lot). On the training fires the fact looks worth
having: 500 m ahead of a stretch that ran over a kilometre, 28 % of
cells burn by the next night; ahead of one that ran under 375 m,
16 %. On 44 unseen fires the table that uses it scores the same as
the simpler table that only asks whether the fire grew yesterday:
ahead on 24 fires, behind on 20, median gain +0.0025 at one day and
nothing at three. The gate fails. A check afterwards on both sets of
fires shows why: inside one fire on one day, the side that ran far
yesterday burns more on 45 % of days and less on 42 to 43 %; the aggregate
pattern comes from a minority of big days. Yesterday's run tells you
the fire is running, which "grew yesterday" already said. It does not
tell you much about which side.

**Question.** Does the table do better if it knows how far each
stretch of the edge ran yesterday?

**What we ran.** E83's forecasts and split. Every cell outside the
perimeter gets its distance from the edge that moved, and the class
of yesterday's run of the nearest stretch of that edge (how far that
stretch is from the perimeter of the day before): none (under 125 m),
short (to 375 m), medium (to 1 km), long (over 1 km). One table of
burn share by distance per class and lead.

**Result.**

| Days ahead | Pooled table: median skill | Split by "grew yesterday": median | By yesterday's run: median (quartiles) | Run above split | Median gain over split (quartiles) | Fires above zero | Gate |
|---|---|---|---|---|---|---|---|
| 1 | +0.117 | +0.138 | +0.137 (+0.090 to +0.170) | 24 of 44 | +0.0025 (−0.021 to +0.011) | 43 | fails |
| 2 | +0.136 | +0.152 | +0.148 (+0.112 to +0.189) | 23 of 44 | +0.0014 (−0.025 to +0.010) | 41 | (fails) |
| 3 | +0.144 | +0.151 | +0.146 (+0.113 to +0.198) | 22 of 44 | −0.0009 (−0.032 to +0.008) | 41 | (fails) |

Against the pooled table, which knows nothing of yesterday, the run
table is ahead on 30 of 44 fires by a median 0.013: the same margin
the two-way split has (E83). Four classes of run do the work of one
yes-or-no.

The one-day table, counted on the training fires (share of cells
that burn by the next night):

| Distance from the edge that moved | Ran: none | Ran: short | Ran: medium | Ran: long |
|---|---|---|---|---|
| 125 m | 0.119 | 0.407 | 0.489 | 0.497 |
| 250 m | 0.088 | 0.281 | 0.365 | 0.401 |
| 500 m | 0.057 | 0.155 | 0.218 | 0.284 |
| 1 km | 0.031 | 0.066 | 0.099 | 0.161 |
| 2 km | 0.017 | 0.019 | 0.028 | 0.063 |
| 3 km | 0.010 | 0.008 | 0.011 | 0.029 |

**Why a table this clear adds nothing (after the run, not
pre-registered; both sets of fires).** For every fire-day with at
least 50 cells of each kind between 250 m and 1 km from the moving
edge: the share burned by the next night ahead of medium or long runs
minus the share ahead of short runs.

| Fires | Fire-days with both kinds | Far side burns more | Far side burns less | Median difference | Share burned, all such cells: far side / near side | Odds ratio within the day (Mantel-Haenszel) |
|---|---|---|---|---|---|---|
| 2016–2019 (training) | 1102 | 497 (45 %) | 462 | 0.000 | 0.222 / 0.136 | 1.51 |
| 2020–2021 (test) | 743 | 337 (45 %) | 323 | 0.000 | 0.248 / 0.122 | 1.66 |

Counted by days, it is a coin toss on both sets: the side that ran
far yesterday burns more on 45 % of days and less on 42 to 43 %.
Counted by cells, the far side does burn more (odds ratio 1.5 to 1.7
within the same fire and day, on both sets), because the days where
it does are the days with many cells. So the pattern in the table
above is real, it holds out of sample, and most of it is carried by a
minority of large days. Spread over all forecasts it is worth a
quarter of a hundredth of skill.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | **failed**: 24 of 44, median gain +0.0025 |
| 2 | The gain is smaller at three days than at one | held: −0.0009 against +0.0025 |
| 3 | The median gain at one day is under 0.05 | held |
| 4 | At 250 m and 500 m the share burned rises with the class | held: 0.088, 0.281, 0.365, 0.401 and 0.057, 0.155, 0.218, 0.284 |
| 5 | Skill above zero on at least 42 of 44 fires at every lead | **failed**: 43, 41, 41 |

**Questions this raises, and what would answer them.**

1. *Are the large days where the far side runs again recognisable
   beforehand?* If a fire that made a long run yesterday keeps its
   heading only on days of a certain kind (wind holding, the same
   fuel ahead), the clue is usable on those days. Test: the within-day
   odds ratio by the day's fast weather (E80's terms) and by the size
   of yesterday's growth. Not ticketed until E76 says whether
   anything outside the perimeters is worth adding to the table.
2. *Is this E64 and E71 again?* Yes. E64: a ring driven by each
   stretch's speed is worse. E71: the best clue to depth is
   yesterday's run, at 0.13 to 0.24. E84: as odds, on a hundred
   fires, it is worth nothing over "grew yesterday". Three forms,
   one answer: where a fire ran yesterday is weak evidence of where
   it runs today.

**What this means.**

- The reference table stays as E83 left it: distance from the edge
  that moved, split by whether the fire grew yesterday.
- From the perimeters alone, the list of things that improve
  placement is now: the moving edge (E72, E75) and nothing else.
  Speed along the edge (E64), a two-day edge (E64), active-fire
  detections (E70), depth from eleven features (E71) and yesterday's
  run as odds (here) have each failed.
- What a table lacks has to come from outside the perimeters:
  terrain, fuel, barriers, wind. E76's second gate is the first test
  of that on the six fires.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`).
FireGraphNet reports PR-AUC 0.071 for new growth at 12 hours on
held-out fires against 0.037 for a ring-distance null, and says of
its own ablation that "cell features alone carry no pooled skill
beyond the distance rule" (0.039 for a network that passes no
messages between cells). Its gain over distance came from letting
neighbouring cells inform each other, not from what is known about
each cell. Our classes of yesterday's run are a per-cell fact of that
kind, and they add nothing either. We have not computed PR-AUC for
our tables, so the two are not in one column.

**Disclosures.** The training cell counts per class were printed
before the plan was written; no probability and no score was. The
class cuts (125 m, 375 m, 1 km) were fixed in the plan and not
varied. The within-day table was made after the gate failed, on both
sets of fires. Fires in the set were selected for having grown to
50 km².

**Provenance.** Scripts at `aba6eb5`; no binary; about five minutes.
