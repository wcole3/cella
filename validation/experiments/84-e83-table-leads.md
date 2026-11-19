# E83 — the probability table two and three days ahead · POSITIVE — a table of burn share by distance from the edge that moved beats "no growth" on every one of 44 unseen fires at two days and at three (median Brier skill +0.15), a little more than at one day; the gate passes at both leads

_Round 9 (2026-11-19) · no model: distance tables counted on the 56 FEDS fires of 2016–2019, scored on the 44 fires of 2020–2021 (1,411 forecasts at each lead, every night pass up to a fire's last detection) · runner `exp_r9_e83.py` on E76's table code · results `exp83_table_leads.json` · pre-registered TEST_PLAN v3.21 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E75 found the first forecast in this campaign to beat
"the fire does nothing" out of sample: a probability for each cell,
read off a table of how often cells at that distance from a moving
edge burned on other fires. That was one day ahead, where doing
nothing is at its strongest. At two and three days the same kind of
table, counted for those leads, has skill above zero on all 44 unseen
fires, with a median of +0.152 and +0.151, against +0.138 at one day
(42 of 44). Fire by fire, three days is better than one on 33 of 44.
The gain from one day to two is real and small; from two to three it
is flat. Knowing whether the fire grew the day before is worth about
0.013 of skill at every lead. The table is now the row a model's
probability map is set beside at each of the three leads.

**Question.** Does the distance table beat doing nothing two and
three days out, and by more than at one?

**What we ran.** A forecast at every night pass of each fire, read
one, two and three night passes on. The forecast is a table: the
share of cells at each distance (125 m steps to 10 km; nothing
beyond) from the edge that moved in the last day that had burned by
then, counted on the training fires. Two versions: one table per
lead; and two per lead, for forecasts issued after a day the fire
grew (0.8 km² or more) and after a day it did not (primary). Score:
the sum over cells outside the issuing perimeter of (probability −
outcome)², over a fire's forecasts; skill is one minus that over "no
growth"'s.

**Result.**

| Days ahead | Fires | Table split by yesterday: median skill (quartiles) | Fires above zero | Worst fire | Pooled table: median | Fires above zero | Split above pooled | Gate |
|---|---|---|---|---|---|---|---|---|
| 1 | 44 | +0.138 (+0.097 to +0.172) | 42 | −0.052 | +0.117 | 41 | 36 | (E75's) passes |
| 2 | 44 | +0.152 (+0.105 to +0.186) | 44 | +0.027 | +0.136 | 41 | 34 | passes |
| 3 | 44 | +0.151 (+0.126 to +0.197) | 44 | +0.030 | +0.144 | 40 | 31 | passes |

Fire by fire, the split table's skill: two days minus one, median
+0.012, higher on 36 of 44; three days minus two, median +0.008,
higher on 28; three days minus one, median +0.024, higher on 33. The
split's margin over the pooled table, median over fires: 0.013, 0.014
and 0.014 at one, two and three days.

A check against E75: on the 37 fires in both, the split table's
median skill at one day is +0.130 there (forecasts from a fire's
fourth day, tables to 5 km) and +0.130 here (every night pass, tables
to 10 km).

**The tables.** Share of cells that burn, by distance from the edge
that moved:

| Distance | 1 day | 2 days | 3 days | After a day with growth: 1 / 2 / 3 days | After a day without: 1 / 2 / 3 days |
|---|---|---|---|---|---|
| 125 m | 0.398 | 0.506 | 0.555 | 0.457 / 0.573 / 0.622 | 0.114 / 0.186 / 0.234 |
| 250 m | 0.292 | 0.411 | 0.469 | 0.338 / 0.472 / 0.533 | 0.080 / 0.142 / 0.188 |
| 500 m | 0.175 | 0.286 | 0.353 | 0.207 / 0.334 / 0.407 | 0.042 / 0.087 / 0.128 |
| 1 km | 0.082 | 0.155 | 0.211 | 0.099 / 0.185 / 0.249 | 0.017 / 0.041 / 0.068 |
| 2 km | 0.027 | 0.060 | 0.091 | | |
| 3 km | 0.012 | 0.028 | 0.047 | | |
| 5 km | 0.004 | 0.011 | 0.018 | | |
| 10 km | 0.002 | 0.004 | 0.007 | | |

Read across: a cell a kilometre outside a moving edge has one chance
in twelve of burning by tomorrow night, one in six by the night
after, one in five in three days. Read down the split: after a quiet
day the odds at 125 m are a quarter of what they are after a day of
growth (0.11 against 0.46), and three eighths at three days (0.23
against 0.62). A fire that paused is not a fire that stopped (23 %
of the nearest cells burn within three days), and the table says so
in a number.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes at two and three days | held: 44 of 44 at both, medians +0.152 and +0.151 |
| 2 | The median skill rises with the lead: three above two above one | **failed**, narrowly: +0.138, +0.152, +0.151 |
| 3 | Fire by fire, three days is above one day on at least 60 % of fires | held: 33 of 44 |
| 4 | The split beats the pooled table on more than half the fires at every lead, by a smaller margin at three days than at one | half: 36, 34 and 31 of 44; the margin does not shrink (0.013, 0.014, 0.014) |
| 5 | The median skill at three days is under 0.25 | held: +0.151 |

**Questions this raises, and what would answer them.**

1. *Why does skill stop rising after two days?* Two things pull
   against each other as the lead grows. "No growth" gets worse,
   which helps any forecast. And the table's distance law gets
   flatter (at three days the odds fall from 0.56 to 0.21 over the
   first kilometre, at one day from 0.40 to 0.08), so it says less
   about *which* cells. A table can only win by knowing where, and
   distance alone knows less of that the further ahead it looks.
   Test: the skill split into its two parts (how well the table's
   total matches the growth; how well it ranks cells), by lead.
   The counts are on disk. Not ticketed: E76 answers the sharper
   version, whether anything ranks cells better than distance.
2. *I expected yesterday's growth to matter less at three days.* It
   matters the same to the score (0.013 to 0.014), though the gap in
   the odds narrows with the lead (a quarter, then three eighths).
   So "grew yesterday" is not only a one-day signal; it marks the
   state the fire is in, and that state mostly lasts three days.
   This is E73's history signal again, on the map.
3. *What does the model's map do at these leads?* E76 (running):
   the model's probability map against this kind of table, counted
   on all hundred fires, on the campaign's six.

**What this means.**

- Out of sample, a lookup table beats persistence at one, two and
  three days, on all or nearly all fires. It needs the last two
  perimeters and nothing else.
- Longer leads are not much easier than one day for a forecast that
  knows only distance: the skill is +0.14 to +0.15 throughout.
- The reference rows for any model's probability map, on unseen
  fires: +0.138, +0.152, +0.151.

**Published results beside ours.** Different fires and a different
score; context only (`validation/external_benchmarks.json`). The
published result we hold that is nearest in kind is FireGraphNet's:
PR-AUC 0.071 for new growth 12 hours ahead on held-out fires, against
0.037 for a ring-distance null. Our table is a distance rule,
calibrated, at 24 to 72 hours; we have not computed PR-AUC for it, so
the two are not in one column. The published whole-mask figures on
the campaign's own fires (neural CA 0.52–0.74 over 20 days,
PyTorchFire 0.41–0.53 in sample) carry no persistence row and no
probability score.

**Disclosures.** The training counts were printed before the plan was
written; no probability and no score was. The table code was
refactored for this run and checked to reproduce E76's tables value
for value before use. Distances are straight-line on a 125 m grid
with no barriers. Fires in the set were selected for having grown to
50 km², so the tables' odds are those of fires that turned out large.
The quiet days after a fire's last detection are not forecast from,
but a forecast issued on its last active day is read on the quiet
days that follow.

**Provenance.** Scripts at `1d407ee`; no binary; about four minutes.
