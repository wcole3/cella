# E97 — the amount in the table, with no model · NEGATIVE at three days (the gate fails), close at one — a table split by how much the fire advanced yesterday beats the grew-or-not table by +0.009 at one day (35 of 44 unseen fires) and +0.0025 at three (24 of 44). The same table split by the amount the fire really made gains +0.08 at every lead on 43 or 44 fires of 44: the amount is the largest lever found, and yesterday carries a tenth of it for a day

_Round 9 (2026-11-20) · no model run: 100 FEDS fires at 125 m, every night pass, one to three days ahead; tables counted on the 56 fires of 2016–2019 (2,033 night passes), scored on the 44 of 2020–2021 (E83's forecasts and split) · runner `exp_r9_e97.py` · results `exp97_amount_table.json`, `exp97_amount_table.log` · pre-registered TEST_PLAN v3.36 · ticket DS-050 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E96 found that what the spread model adds to a
distance table is mostly a forecast of the amount. This asks what a
forecast of the amount is worth with no model at all. A fire's
*advance* over a day is the cells it gained divided by the cells on
its edge: a mean depth. The table that knows only whether the fire
grew yesterday (E83, the reference) is set against one that knows
yesterday's advance in four classes. At one day the finer table is
ahead on 35 of 44 unseen fires by a median +0.009, the largest
no-model addition to the table so far and just under the +0.01 asked
of every addition. At three days, where the gate is read, it is
+0.0025 on 24 of 44 and fails. A three-day mean of the advance is no
better than grew-or-not. The ceiling is the news: a table given the
class of the advance the fire really made scores +0.08 above the
reference at one, two and three days, on 44, 43 and 44 fires. Nothing
tried on the hundred fires has been worth a tenth of that, and
direction, the other missing thing, has no known way in.

**Question.** Does a table split by how much the fire advanced
yesterday beat one split by whether it grew?

**Result.** Brier skill against "no growth" on the 44 fires of
2020–2021.

| Days ahead | Table | Median skill (quartiles) | Above the grew-or-not table on | Median gain (quartiles) | Gate |
|---|---|---|---|---|---|
| 1 | Grew or not (reference) | +0.138 (+0.097 to +0.172) | | | |
| 1 | Yesterday's advance, four classes (primary) | +0.144 (+0.098 to +0.176) | 35 of 44 | +0.0090 (+0.0003 to +0.0150) | |
| 1 | Three-day mean advance | +0.139 (+0.086 to +0.166) | 23 of 44 | +0.0008 (−0.0187 to +0.0096) | |
| 1 | The true amount's class (a ceiling) | +0.215 (+0.179 to +0.261) | 44 of 44 | +0.0804 (+0.0586 to +0.1023) | |
| 2 | Grew or not (reference) | +0.152 (+0.105 to +0.186) | | | |
| 2 | Yesterday's advance | +0.159 (+0.108 to +0.192) | 30 of 44 | +0.0037 (−0.0025 to +0.0120) | |
| 2 | Three-day mean advance | +0.148 (+0.108 to +0.185) | 19 of 44 | −0.0038 (−0.0154 to +0.0101) | |
| 2 | The true amount's class | +0.232 (+0.182 to +0.270) | 43 of 44 | +0.0741 (+0.0563 to +0.1035) | |
| 3 | Grew or not (reference) | +0.151 (+0.126 to +0.197) | | | |
| 3 | Yesterday's advance | +0.157 (+0.115 to +0.198) | 24 of 44 | +0.0025 (−0.0075 to +0.0120) | **fails** |
| 3 | Three-day mean advance | +0.159 (+0.101 to +0.205) | 18 of 44 | −0.0040 (−0.0196 to +0.0130) | |
| 3 | The true amount's class | +0.239 (+0.204 to +0.290) | 44 of 44 | +0.0832 (+0.0587 to +0.1031) | |

The classes: first day; under 50 cells gained; then the quartiles of
the training fires' growth days, cut at an advance of 0.31, 0.67 and
1.47 cells per edge cell (40, 85 and 185 m of mean depth a day).

**The gate (standing, at three days).** Asked: above the reference on
at least 60 % of test fires, median gain at least 0.01. Got: 55 %,
+0.0025. Fails. At one day: 80 %, +0.0090; the size is short by a
thousandth.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails; the median gain at three days is between −0.002 and +0.005 | held: +0.0025 |
| 2 | At one day the median gain is under +0.006 and yesterday's classes are ahead on fewer than 70 % of fires | **failed**: +0.0090, 80 %. Twice the in-sample figure seen before the plan (+0.0045) |
| 3 | The three-day mean is not above the reference at the median at any lead | held at two and three days; at one day the median gain is +0.0008 |
| 4 | The true amount's class gains at least +0.05 at the median at every lead and is ahead on at least 90 % of fires | held: +0.080, +0.074, +0.083; 44, 43, 44 of 44 |

**Beside the model.** On the same 44 fires at one day, reading the
amount-weighted model's whole map adds +0.0068 to a distance table
(E92) and its ranks alone +0.0028 (E96). The forecasts and distances
are not the same set (the model runs issue from its own live rim on
the pre-fire fires), so the columns are neighbours, not a contest:
yesterday's advance, read straight off the perimeters, is worth about
what the model's map is worth there.

**Questions this raises, and what would answer them.**

1. *Why does yesterday carry a tenth of the amount for one day and
   less after?* E73 found the same on fire-days: given growth,
   tomorrow's differs from today's by a factor of two on average, and
   weather takes 5.5 % off that. A fire's amount is not a slowly
   changing thing at this record's grain.
2. *What does forecast it?* The table here takes one class and
   commits to it. A forecaster that gives a probability for each
   class, mixed over the true-amount tables, can hedge, and can read
   more than yesterday: the last three days separately, the fire's
   age and size, and the weather. E75 tried the weather fit as a
   yes-or-no split of the table and it was worse than grew-or-not;
   the graded form has not been tried. E98, registered next.
3. *Is the pack's model worth more than this table on the pack?* On
   the pack the model's amount is worth +0.02. Whether yesterday's
   advance classes give the same there needs these tables read at the
   pack's forecasts; after E98, with whichever amount table is best.

**What this means.**

- The table of distance has two unknowns left, where and how much.
  How much is worth +0.08 of skill on unseen fires, more than half
  again on top of the table's +0.14 to +0.15. It is a single number
  per forecast.
- Persistence gives a tenth of it. The spread model gives about the
  same on these fires and several times more on the pack.
- This is the first target on the hundred fires with a measured
  ceiling that is large and a quantity that weather and fire
  behaviour are supposed to predict.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Published
next-day models are given the amount implicitly and scored on masks:
the Next Day Wildfire Spread network (PR-AUC 28.4 against
persistence's 11.5 on 1 km MODIS masks) and FireGraphNet (PR-AUC
0.071 against a ring-distance null's 0.037) predict cells; none
reports how much of its error is the day's total. Operational
growth forecasts treat the amount as the product (acres per day from
a spread model) and are not scored cell by cell. We hold no published
figure for what knowing the day's amount is worth to a spatial
forecast; ours is +0.08 Brier skill over a table at +0.14.

**Disclosures.** Seen before the plan: the runner in sample on its 56
training fires (class edges; gains of +0.0045, +0.0030, +0.0020 for
yesterday's classes, −0.002 for the three-day mean, +0.07 to +0.08
for the ceiling). The plan said the primary would fail and it was run
for the record and the ceiling. The ceiling's classes are cut at the
quartiles of the true advance over each lead's window, so it is a
ceiling for a four-class table, not for the amount: a finer cut would
score higher (E94's scaling to the exact count gave +0.07 to +0.10).
The advance divides by the whole edge, not the edge that moved.

**Provenance.** Scored at `c7c5c6c`; 13 seconds a pass.
