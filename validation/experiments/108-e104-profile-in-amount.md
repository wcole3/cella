# E104 — the depth profile inside the fitted amount forecast · ANSWERED (nothing promoted) — keyed into the class tables, yesterday's share by distance row adds +0.000 to the fitted amount forecast at three days out of fold, and as a row-wise multiplier makes it worse. The two no-model forecasts are each best on a different kind of fire: the class forecast on FEDS fires and on Brattain and Buck, yesterday's share on Bear, Ferguson and Pier

_Round 9 (2026-11-20) · no model run: E100's pipeline on the amount-weighted model's stored reports (E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m), seeds 0–4 · tables and class fits from the 47 pre-fire FEDS fires of 2017–2019 (4,905 forecasts) · runner `exp_r9_e104.py` · results `exp104_scan.json`, `exp104_profile_amount.json` and their `.log` · pre-registered TEST_PLAN v3.43 · ticket DS-055 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Two forecasts with no spread model in them had each
won somewhere. The fitted forecast of the class of the day's advance
(E100) is the best on unseen FEDS fires and fails on Bear. The table
keyed on how much of each distance row burned yesterday (E102) is
good on Bear and weak on unseen fires. This tried to make one of
them: the class tables keyed on yesterday's share as well (joint),
and the amount forecast multiplied row by row by what yesterday's
share adds to the distance table (product). Inside the training
fires, out of fold, the joint form gains +0.0010, +0.0002 and −0.0000
over the amount forecast at one, two and three days and the product
form loses 0.004 to 0.008. The rule asked +0.003. Nothing went to the
pack or the test fires. The two forecasts read there as registered
show the split plainly: at three observations ahead yesterday's share
is 0.093 ahead of the class forecast on Bear and 0.012 on Pier; the
class forecast is ahead by 0.015 on Brattain, 0.019 on Buck, and by a
median 0.011 on 37 unseen fires.

**Question.** Does yesterday's share by row add to the fitted amount
forecast?

**The scan** (five-fold by fire inside the 47 training fires; gain
over the amount forecast, median (quartiles), fires above):

| Days ahead | Fires | Joint | Product | Rank under the joint form, over rank under the amount forecast |
|---|---|---|---|---|
| 1 | 45 | +0.0010 (−0.0013 to +0.0031), 26 | −0.0041 (−0.0198 to +0.0039), 16 | +0.0011, 25 |
| 2 | 42 | +0.0002 (−0.0016 to +0.0025), 22 | −0.0083 (−0.0189 to +0.0024), 12 | +0.0003, 22 |
| 3 | 40 | −0.0000 (−0.0010 to +0.0021), 19 | −0.0076 (−0.0130 to +0.0031), 13 | +0.0002, 22 |

**The promotion rule.** Asked at three ahead: a median of at least
+0.003 over the amount forecast on at least 60 % of fires. Best: the
joint form, −0.0000 on 19 of 40. **Neither promoted; gates (a) and
(b) were not run.**

**The two no-model forecasts as registered.** Gain over the distance
table, three observations ahead.

The pack at 120 m (forecasts from the fourth observation with weather
on file):

| Fire | Forecasts | The model's table | Amount forecast (E100) | Yesterday's share (E102's table) | Yesterday's share, even-, odd-numbered forecasts | True class |
|---|---|---|---|---|---|---|
| Bear | 9 | +0.033 | −0.047 | **+0.046** | +0.044, +0.048 | +0.009 |
| Brattain | 16 | +0.016 | **+0.022** | +0.007 | +0.006, +0.008 | +0.057 |
| Buck | 24 | +0.101 | **+0.119** | +0.100 | +0.091, +0.110 | +0.306 |
| Ferguson* | 24 | **+0.004** | −0.007 | −0.002 | −0.002, −0.002 | −0.001 |
| Pier* | 25 | **+0.033** | +0.016 | +0.028 | +0.026, +0.030 | +0.057 |
| Median | | +0.033 | +0.016 | +0.028 | | +0.057 |

Pack medians at one and two ahead: the model's table +0.028 and
+0.034; the amount forecast +0.022 and +0.020; yesterday's share
+0.042 and +0.036. Yesterday's share is within 0.005 of the model's
table or above it on five fires of five at one and two ahead and on
three at three (Bear, Buck, Pier). The amount forecast is on two at
every lead (E100).

The FEDS fires of 2020–2021, median (quartiles), fires above the
distance table:

| Days ahead | Fires | The model's table | Amount forecast (E100) | Yesterday's share | Yesterday's share above the amount forecast on | Rank under the amount forecast (E100) |
|---|---|---|---|---|---|---|
| 1 | 39 | +0.0058, 29 | +0.0110 (+0.0031 to +0.0287), 30 | +0.0054 (−0.0019 to +0.0240), 26 | 15 | +0.0138, 31 |
| 2 | 38 | +0.0038, 25 | +0.0126 (−0.0008 to +0.0399), 28 | +0.0049 (−0.0072 to +0.0241), 26 | 14 | +0.0156, 29 |
| 3 | 37 | +0.0018, 20 | +0.0130 (+0.0008 to +0.0410), 29 | +0.0025 (−0.0095 to +0.0222), 20 | 12 | +0.0150, 31 |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Neither form meets the bar; the joint form's gain over the amount forecast is within 0.002 of zero at every lead and the product form's is below zero at three | held |
| 2 | On the pack at three ahead yesterday's share is above the amount forecast on Bear by at least 0.05, and within 0.005 of the model's table or above it on at least three of five | held: 0.093; three (Bear, Buck, Pier) |
| 3 | On the test fires yesterday's share gains less at the median than the amount forecast at every lead | held: +0.005, +0.005, +0.003 against +0.011, +0.013, +0.013 |

**Why the joint form adds nothing.**

- *Given the class, the profile is known.* In sample, where the trees
  have nearly the true class, the joint form added +0.0004. A day's
  class already fixes how the burning falls with distance on FEDS
  fires; yesterday's share is a rough guess at the class, and the
  fit has better ones (three days of gains, the weather).
- *The product form counts the same thing twice.* Both factors rise
  on a day after a run. Multiplying them overshoots.
- *The split on the pack is not about the key.* On Bear the true
  class is worth +0.009 and yesterday's share +0.046: FEDS-fire class
  tables do not describe Bear's days even when the class is right,
  while a row's share yesterday describes the same row today. On
  Buck the true class is worth +0.31 and yesterday's share +0.10:
  there the class is what matters and most of it is not forecast.
  These are two different shortfalls. One table does not mend both.

**Questions this raises, and what would answer them.**

1. *Would a plain average of the two forecasts do?* A mean of two
   probability forecasts never scores below the mean of their two
   scores, and gains when their errors differ. It has no table to
   overfit. On the pack the two are far apart on Bear, so the mean
   is not obviously close to the better one. E105, registered next:
   the equal-weight mean, against the amount forecast on unseen
   fires and against the model's table on the pack.
2. *Why do class tables from FEDS fires fail on Bear even with the
   right class?* Bear's advance per edge cell is modest (at most 7
   edge depths in three days). If its burning reaches far on a few
   stretches of a long edge, advance over the whole edge is the
   wrong size for it; that is a guess. A class of the moving edge's advance
   (cells gained over the cells on the stretch that moved) is the
   candidate; E75 found the moving edge the better origin for
   distance. Not yet proposed as a run.
3. *The amount on Buck*: +0.31 for the true class against +0.12
   forecast. The largest gap between forecast and ceiling on any pack
   fire. Buck stalls for days and then moves; the weather bound
   (E99) is the test of whether weather says when, and needs the
   forecast fetch (operator).

**What this means.**

- E100's forecaster is not improved by the row-wise profile on the
  fires it is good on.
- A forecaster with no model that matches the model's table on the
  pack at one and two days exists (yesterday's share: five of five)
  and is a different one from the best on unseen fires.
- The best issuable forecast on unseen fires stays the amount
  forecast with the model's rank (+0.014 to +0.016).

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
habit nearest this result is that one learned forecaster is fitted
and scored across all fires at once: WildfireSpreadTS's 12-fold
cross-validation over years reports fold-to-fold spreads (0.08 to
0.13 in average precision) as large as the gaps between its models
(0.29 to 0.37), which is the same observation from the other side:
which forecaster is best depends on which fires are held out. We
hold no published comparison of two no-model forecasters that splits
by kind of fire. Ours at three days: the class forecast ahead of
yesterday's share on 25 of 37 unseen FEDS fires and two of five pack
fires.

**Disclosures.** Seen before the plan: the pipeline in sample on the
47 training fires (`--check`), where the joint form added +0.0002 to
+0.0009 and the product form lost 0.003 to 0.004; nothing out of
fold. The reads on the pack and test fires are the registered arms
left when nothing is promoted; the combined forms were not scored
there. E100's runner gained one output field (the day before's cells
and burned cells by row) for this experiment; E100's arms reproduce
to the digit. The first printing of the result table failed on a
formatting error after the scores were written; the table was rebuilt
from the stored scores with `--table`. Bear has 9 forecasts at three
ahead here, against all of its forecasts in E102 (where yesterday's
share gained +0.034). "Above the amount forecast on 25 of 37" counts
the amount forecast ahead; yesterday's share is ahead on 12.

**Provenance.** Scan and scoring at `1318ea9`; 41 and 29 seconds.
Reports from binaries recorded in E92's confirmation and E95
(`c392d87`).
