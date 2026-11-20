# E96 — where, or how much? · ANSWERED (the gate fails: mostly how much) — a table that reads only the rank of the model's probability within a forecast and a distance row gains +0.003 over distance on the pack and +0.003 on the hundred fires. The model's knowledge of which cells burn is the same small thing on both; the pack's extra +0.02 is its forecast of the amount

_Round 9 (2026-11-20) · no model run: the stored reports of E88 and E92's confirmation (FEDS fires at 125 m), E95 (the pack at 120 m), E76 and E94 (the pack at 30 m), both filters, seeds 0–4 · tables counted on the 47 pre-fire FEDS fires of 2017–2019, split by yesterday · runner `exp_r9_e96.py` · results `exp96_rank_table.json`, `exp96_rank_table.log` · pre-registered TEST_PLAN v3.35 · ticket DS-048 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The model's map adds +0.02 to a distance table on the
pack and +0.006 on unseen FEDS fires, and two experiments had failed
to say why they differ. This one splits the addition. Within one
forecast and one distance row, each cell is given only its rank: the
share of the row's cells the model rates lower. Ranks say which cells
the model prefers at that distance and nothing about how much it
expects to burn. A table reading distance and rank gains, at three
observations ahead with amount weights, a median +0.003 on the pack
at 120 m, −0.001 at 30 m, and +0.003 on the 44 unseen FEDS fires
(above zero on 33). The whole probability gains +0.024, +0.022 and
+0.006. So the model knows where about equally, and slightly, on both
sets of fires. What it has on the pack and not on the hundred is a
good forecast of how much. The verdict is the same at 30 m, with
tables counted on four pack fires in place of 47 FEDS fires, and in
both halves of each fire's forecasts.

**Question.** Is what the model adds to a distance table knowledge
of where, or of how much?

**Result.** Gain over the distance table; each cell default filter /
amount weights. "Where" is distance × rank (five classes: nothing
rated lower; up to 0.5; to 0.8; to 0.95; above). "Where and how much"
is distance × the probability itself.

The pack at 120 m, tables from 47 FEDS fires (primary), three ahead:

| Fire | Where | Where and how much | Share that is where (amount weights) | Where, even-, odd-numbered forecasts (amount weights) |
|---|---|---|---|---|
| Bear | −0.015 / −0.007 | −0.021 / +0.028 | none | −0.008, −0.005 |
| Brattain | +0.001 / +0.003 | +0.016 / +0.022 | 13 % | +0.005, +0.000 |
| Buck | −0.014 / −0.006 | +0.000 / +0.073 | none | −0.005, −0.007 |
| Ferguson* | +0.006 / +0.005 | +0.009 / +0.007 | 80 % | +0.006, +0.005 |
| Pier* | −0.001 / +0.006 | +0.012 / +0.024 | 26 % | +0.007, +0.005 |
| Median, three ahead | −0.001 / +0.003 | +0.009 / +0.024 | | |
| Median, one ahead | +0.001 / +0.002 | +0.007 / +0.023 | | |

The second samples fixed in the plan, amount weights, three ahead:

| Fire | Share that is where: 120 m, 47-fire tables | 30 m, 47-fire tables | 120 m, four-fire tables |
|---|---|---|---|
| Bear | none (−0.007 of +0.028) | none (−0.002 of +0.041) | none (−0.010 of +0.027) |
| Brattain | 13 % | none (−0.001 of +0.015) | none (−0.005 of +0.045) |
| Buck | none (−0.006 of +0.073) | none (−0.006 of +0.098) | none (−0.010 of +0.088) |
| Ferguson* | 80 % | 55 % | 43 % |
| Pier* | 26 % | 5 % | 5 % |
| At least half | one of five | one of five | none of five |

The 44 FEDS fires of 2020–2021, tables from the 47:

| Filter | Lead | Where: median (quartiles) | Fires above zero | Where and how much: median (quartiles) | Fires above zero |
|---|---|---|---|---|---|
| Default | 1 | +0.0024 (+0.0008 to +0.0051) | 34 | +0.0039 (+0.0013 to +0.0103) | 35 |
| | 2 | +0.0033 (+0.0011 to +0.0057) | 36 | +0.0081 (+0.0019 to +0.0123) | 37 |
| | 3 | +0.0038 (−0.0004 to +0.0076) | 32 | +0.0076 (+0.0015 to +0.0155) | 36 |
| Amount weights | 1 | +0.0028 (+0.0003 to +0.0040) | 34 | +0.0068 (+0.0012 to +0.0152) | 34 |
| | 2 | +0.0028 (+0.0002 to +0.0057) | 34 | +0.0070 (+0.0023 to +0.0141) | 34 |
| | 3 | +0.0032 (−0.0005 to +0.0080) | 33 | +0.0064 (+0.0002 to +0.0138) | 33 |

**The gate, the pack at 120 m, amount weights, three ahead, 47-fire
tables.** Asked: where is at least half of where-and-how-much on at
least four of five fires. Got: one (Ferguson). **Fails: mostly how
much.** The same verdict at 30 m (one) and with four-fire tables
(none), so under the plan's rule it is reported as settled for these
five fires.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails: where is under half on at least two fires | held: on four |
| 2 | On Buck where is under a quarter of the whole | held: below zero |
| 3 | On the 44 unseen fires with amount weights the median where is +0.001 to +0.004 at every lead and above zero on at least 60 % | held: +0.0028, +0.0028, +0.0032; 34, 34 and 33 of 44 |
| 4 | On the pack at 120 m the default filter's where is within 0.005 of the amount-weighted one on at least four of five | **failed**: two (Brattain, Ferguson). On Bear, Buck and Pier the default's is lower by 0.007 to 0.008 and at or below zero |

**What the two halves are.**

- *Where* is strict: the order of cells at one distance in one
  forecast. It is the part that cannot come from knowing the amount.
  It is positive and small on both sets of fires: about half of the
  model's whole addition on the hundred fires, a tenth on the pack.
- *How much* is everything else in the probability: how much fire
  the forecast expects that day, how deep it expects it to go, and
  how sure it is. Those are not separated here. A confident "this
  side" and a large expected amount both raise a cell's probability
  and leave its rank alone.
- On Bear and Buck the ranks make the table worse. The order the
  model gives there, read by a table that learned on other fires
  what a rank is worth, is misleading; its amount is what helps.

**This reorders the earlier results.**

- E76's "the model knows something about place that distance does
  not" (+0.03 on the pack) was mostly amount. E94's first look said
  so and was not written into the findings because it failed on the
  hundred fires. This result is consistent with both: the model's
  expected count is a poor forecast on those fires and a good one on
  the pack.
- E90 to E93 found the table-read gain on the hundred fires stuck at
  +0.002 to +0.008 through five designs of the ensemble. About half
  of that is where (+0.003), the same as on the pack. The model's
  knowledge of place is a constant of the model.
- The gap between the pack and the hundred fires (E95's open
  question) is a gap in how well the filter forecasts the amount:
  +0.02 on the pack, +0.003 on the hundred.

**Questions this raises, and what would answer them.**

1. *If the pack's gain is an amount forecast, does a forecast of the
   amount that needs no model do as well?* The table is split only
   by whether the fire grew yesterday. Splitting it by how much
   (yesterday's mean advance of the edge, in classes) is the
   no-model form. On the hundred fires knowing the true amount is
   worth +0.07 to +0.10 (E94), so there is room, and nothing tried
   there has added more than +0.008. E97, registered next, on the
   hundred fires with the standing gate; then the same table on the
   pack against the model.
2. *Why is the filter's amount good on the pack and poor on FEDS
   fires?* Buck and Pier lose it when rebuilt from FEDS perimeters
   (E95). Daily growth from smoothed perimeters is noisier than from
   the pack's masks ([92-two-truths.md](92-two-truths.md)), and a
   filter fitted to yesterday's noisy growth forecasts noise. E97's
   table, which uses the same yesterday, will show whether yesterday
   is any guide on those fires.
3. *Is direction inside the model worth more work?* Sector-wise
   weights (DS-017) aimed at where. With where worth +0.003 on both
   sets and unmoved by five ensemble designs, that run is not
   proposed.

**What this means.**

- The spread model, as an ensemble under this filter, is a forecaster
  of amount with a little knowledge of place. Its geometry (fuel,
  slope, wind on a grid) buys +0.003.
- The lever with room is the amount: +0.07 to +0.10 to a perfect
  one on the hundred fires.
- The recommendation to make amount weights the default stands, and
  for a clearer reason: the amount is what this model contributes.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
model we hold separates what its forecast knows about place from
what it knows about amount. The nearest are nulls that fix one of
them: FireGraphNet's ring-distance null (PR-AUC 0.037 against the
network's 0.071 on held-out fires) fixes place to distance and lets
the network differ in both; the Next Day Wildfire Spread paper's
network given only the previous fire mask reaches a recall above the
full network's, consistent with most of its skill being where the
fire already is. Neither scores against a reference that knows the day's
amount. Ours: of +0.024 Brier skill the model adds to a 47-fire
distance table on the pack, +0.003 is place.

**Disclosures.** Seen before the plan: the rank binning on a toy row
and the three tables in sample on their own 47 fires. The rank
classes and their edges were fixed before any scoring and not
varied. Class 0 holds the cells with nothing rated lower, which in
most rows is the cells the model gives zero; a row the model does not
reach at all is one class, so "how far the model reaches" is counted
under how much. The settled verdict is for five pack fires.

**Provenance.** Stored reports of E76, E88, E92 (confirmation), E94
(binary `82eafbb`) and E95 (`c392d87`), each with its binary recorded;
scoring at `b8cebb4`, 54 seconds.
