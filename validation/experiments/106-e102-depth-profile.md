# E102 — is the spread model's addition its depth profile? · ANSWERED (the gate passes: mostly the profile) — a table that reads only the mean of the model's probability in each distance row recovers 96 to 117 % of the model's whole addition on four pack fires of five. And a table with no model in it, reading how much of the same row burned the day before, matches the model's table at one observation ahead on the pack and on unseen fires; the model pulls ahead by three

_Round 9 (2026-11-20) · no model run: E96's forecasts and stored reports (E88 and E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m; E76 and E94 at 30 m), both filters, seeds 0–4 · tables counted on the 47 pre-fire FEDS fires of 2017–2019, split by yesterday · runner `exp_r9_e102.py` · results `exp102_profile.json`, `exp102_profile.log` · pre-registered TEST_PLAN v3.41 · ticket DS-053 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Three experiments had said what the model's addition
to a distance table is not: not the order of cells at one distance
(E96), not the class of the day's total (E100), not its expected
count (E101). This one measures what was left. For each forecast and
each distance row, the table is told only the row's mean probability:
how much of that row the model expects to burn, nothing about which
cells. On the pack at 120 m with amount weights, three observations
ahead, that table gains +0.028, +0.026, +0.070 and +0.026 on Bear,
Brattain, Buck and Pier, where the whole probability gains +0.028,
+0.022, +0.073 and +0.024. On Ferguson the model's small addition is
place and the profile carries none of it. The same at 30 m and in
both halves of each fire's forecasts. So the model's addition on the
pack is its depth profile: how far, on this day, it expects the fire
to go.

The second result was registered as a side arm. A table with no
model, split by the share of the same distance row that burned over
the day before, gains a median +0.028 on the pack at one observation
ahead against the model's +0.023, and is ahead of the model's whole
table on three fires of five at 120 m and four of five at 30 m. At
three ahead the model is ahead (+0.024 against +0.017; all five fires
at 30 m). On 44 unseen FEDS fires the two are level at one day
(+0.0074 and +0.0068; each ahead on 22 fires) and the model is ahead
at three (+0.0064 against +0.0028). The depth profile the model
supplies is, a day out, the one the fire already drew.

**Question.** Is what the model adds to a distance table its depth
profile?

**Result.** Gain over the distance table, amount weights, tables
from 47 FEDS fires. "Profile" is distance × the row's mean
probability (six classes); "where" is distance × rank (E96);
"yesterday's share" is distance × the share of the same row that
burned over the day before (five classes; no model).

The pack at 120 m (primary), three observations ahead:

| Fire | Where | The model's profile | Profile and where | The whole probability | Profile's share of the whole | Profile, even-, odd-numbered forecasts | Yesterday's share (no model) |
|---|---|---|---|---|---|---|---|
| Bear | −0.007 | +0.028 | +0.027 | +0.028 | 97 % | +0.020, +0.036 | **+0.034** |
| Brattain | +0.003 | +0.026 | +0.022 | +0.022 | 117 % | +0.029, +0.023 | +0.008 |
| Buck | −0.006 | +0.070 | +0.065 | +0.073 | 96 % | +0.068, +0.072 | **+0.075** |
| Ferguson* | +0.005 | +0.000 | +0.005 | +0.007 | 5 % | −0.001, +0.002 | +0.003 |
| Pier* | +0.006 | +0.026 | +0.027 | +0.024 | 109 % | +0.027, +0.024 | +0.017 |
| Median | +0.003 | +0.026 | +0.027 | +0.024 | | | +0.017 |

The no-model profile against the model's whole table, by lead (pack
medians of five; fires where yesterday's share is the higher):

| Grain | Lead | The whole probability | Yesterday's share | Yesterday's share ahead on |
|---|---|---|---|---|
| 120 m | 1 | +0.023 | +0.028 | 3 (Bear, Buck, Pier) |
| 120 m | 2 | +0.023 | +0.023 | 2 |
| 120 m | 3 | +0.024 | +0.017 | 2 (Bear, Buck) |
| 30 m | 1 | +0.031 | +0.034 | 4 (all but Ferguson) |
| 30 m | 2 | +0.025 | +0.028 | 3 |
| 30 m | 3 | +0.022 | +0.021 | 0 |

The 44 FEDS fires of 2020–2021, amount weights, median (quartiles),
fires above the distance table:

| Lead | Where | The model's profile | Profile and where | The whole probability | Yesterday's share (no model) | Yesterday's share above the whole on |
|---|---|---|---|---|---|---|
| 1 | +0.0028 (+0.0003 to +0.0040), 34 | +0.0059 (−0.0003 to +0.0107), 32 | +0.0053 (+0.0004 to +0.0121), 33 | +0.0068 (+0.0012 to +0.0152), 34 | +0.0074 (−0.0027 to +0.0187), 30 | 22 |
| 2 | +0.0028 (+0.0002 to +0.0057), 34 | +0.0044 (−0.0025 to +0.0122), 31 | +0.0060 (+0.0018 to +0.0120), 34 | +0.0070 (+0.0023 to +0.0141), 34 | +0.0044 (−0.0081 to +0.0196), 28 | 18 |
| 3 | +0.0032 (−0.0005 to +0.0080), 33 | +0.0041 (−0.0021 to +0.0123), 29 | +0.0061 (+0.0001 to +0.0106), 33 | +0.0064 (+0.0002 to +0.0138), 33 | +0.0028 (−0.0086 to +0.0183), 26 | 16 |

With the default filter the model's profile is at or below zero on
the pack (Bear −0.018, Buck −0.007 at three ahead) and +0.002 to
+0.003 on the 44. What amount weights bought on the pack (E94) is the
profile.

**The gate, the pack at 120 m, amount weights, three ahead.** Asked:
the model's profile gains at least half of what the whole table
gains on at least four of five fires. Got: four (Bear, Brattain,
Buck, Pier; 96 to 117 %). **Passes: mostly the profile.** The second
samples fixed in the plan agree: at 30 m the same four (105 to
158 %), Ferguson 16 %; in each fire's even- and odd-numbered
forecasts the profile's gain has the same sign and size on those four
(table above).

**The standing gate for the no-model profile, test fires, three
ahead.** Above the distance table on 59 % of 44 fires (asked 60 %),
median +0.0028 (asked +0.01). **Fails.**

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes: at least half on Bear, Brattain, Buck and Pier; under half on Ferguson | held |
| 2 | Profile and where together are within 0.003 of the whole on at least four of five pack fires at three ahead | **failed**: three (Buck is 0.008 below the whole, Pier 0.0035 above) |
| 3 | On the 44 with amount weights the model's profile gains a median +0.001 to +0.004 at every lead | **failed**, high: +0.0059, +0.0044, +0.0041 |
| 4 | Yesterday's share gains more at the median than the model's whole table on the test fires at one day, and fails the standing gate at three | held: +0.0074 against +0.0068 (fire by fire, 22 of 44 each way); fails at three |
| 5 | On the pack at three ahead yesterday's share is below the model's profile on at least three of five fires | **failed** at 120 m: two (Brattain, Pier). At 30 m it holds: four |

**What the profile is, and why yesterday's works.**

- A fire's day has a depth. On a quiet day nothing burns beyond a few
  hundred metres of the edge; on a running day a share of every row
  out to kilometres burns. The distance table knows only the average
  day of its kind (grew yesterday, or not). The row mean tells it
  which kind of day the model expects, row by row.
- The amount-weighted filter is fitted each day to how much burned.
  Members that reached about as far as the fire did survive, so its
  profile for tomorrow is close to the reach of the fire yesterday.
  A table told yesterday's reach directly gets the same thing without
  the model. That is the reading of the one-day result; it was not
  tested by taking the model's profile and yesterday's apart.
- The model's lead grows with the horizon. Yesterday's share
  describes one day and is asked about three; the model rolls its
  members forward three days. Whether a no-model profile of the right
  length (the share that burned over the last three days, from the
  edge as it was three days ago) closes that is not tested here.
- On unseen fires yesterday's share has wide quartiles (−0.009 to
  +0.018 at three days): it helps a lot on some fires and hurts on
  others, where the model's table is steadier (+0.000 to +0.014).
- The split is not exact. Profile and where together fall 0.008 short
  of the whole on Buck: the six classes of the row mean lose some of
  the level the eleven probability columns hold.

**This reorders the earlier results.**

- E76's "the model knows something about place" was amount (E96), and
  the amount is the depth profile, and a day ahead the depth profile
  is yesterday's. On the pack at one observation ahead a table with
  no model matches the model's table.
- E100's "the model is ahead on the fires that run, where it beats a
  table told the true class" has its mechanism: a class of the total
  cannot say where along the distance axis the burning is; a row-wise
  profile can. Bear, where the fitted class forecast scored −0.047
  (on the nine of its forecasts with weather on file), gains +0.034
  from yesterday's share over all of them.
- E97's yesterday's-class table gained +0.0090, +0.0037, +0.0025 on
  the 44 at one, two, three days (E83's forecasts and distances).
  Yesterday's share by row gains +0.0074, +0.0044, +0.0028 here:
  about the same information on those fires, by a different key. On the pack the row-wise form is the one that was missing.

**Questions this raises, and what would answer them.**

1. *Does a no-model profile of the right length hold at three days?*
   The share of each row that burned over the last L days, from the
   edge as it was L days ago, for a forecast L days ahead. The
   reports hold it (the forecast of lead L issued L observations
   before). E103, registered next, with the model's whole table as
   the thing to match on the pack.
2. *Does the model's profile add anything to yesterday's?* A table
   keyed on both. If not, the model's remaining unique contribution
   on the pack is +0.003 of place, as on the hundred fires. Second
   arm of E103.
3. *Can the profile and the fitted amount forecast be one
   forecaster?* E100's class forecast picks among true-class tables;
   those tables could be keyed on yesterday's share as well. On
   unseen fires the class forecast gains +0.011 to +0.013 and
   yesterday's share +0.003 to +0.007; whether they add is open.
4. *Ferguson* is the fire where the model's small addition is place
   (E96: 80 %; here the profile is 5 %). One fire; nothing proposed.

**What this means.**

- The spread model under the amount-weighted filter is, to a table,
  a forecaster of the day's depth profile with +0.003 of place. That
  is the whole of its addition on the pack.
- A day ahead, the fire's own last day supplies the same profile.
  The model earns its place at two and three days, on the pack and on
  unseen fires.
- A no-model forecaster for the pack's kind of fire should carry the
  profile by row, not a class of the total.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
model we hold scores a forecast's reach by distance apart from its
placement. The nearest are distance nulls, which give every cell at a
distance the same value: FireGraphNet's ring-distance null (PR-AUC
0.037 against the network's 0.071 on held-out fires at 12 hours) is a
fixed profile, the same on every day; the Next Day Wildfire Spread
persistence baseline (PR-AUC 11.5 against the network's 28.4) is a
profile of zero depth. Neither is given the previous day's reach.
Ours, pack median Brier-skill gain over a fixed distance table at one
observation ahead: the spread model's probability +0.023; the
previous day's reach by row, with no model, +0.028.

**Disclosures.** Seen before the plan: where the class edges fall on
the training fires (`--edges`); the tables in sample on their own 47
fires (`--check`: where +0.002 to +0.003, profile +0.001 to +0.004,
profile and where +0.004 to +0.006, the whole +0.003 to +0.004,
yesterday's share +0.007, +0.005, +0.002). The edges were fixed
before either and not varied. The row mean is computed from ten-wide
probability columns at their midpoints. Yesterday's share is read
from the report of the forecast issued one observation earlier; it
uses only what had burned by the issuing time. The comparison of
yesterday's share with the model's whole table was registered as
predictions (4) and (5), not as a gate; its lead-by-lead table above
is the registered arm read at every lead and grain. The explanation
of why yesterday's share works (the filter's profile is yesterday's
reach) is a reading, not a test. Five pack fires.

**Provenance.** Scored at `79bfdbe`; 69 seconds. Stored reports of
E76, E88, E92 (confirmation), E94 and E95, each with its binary
recorded.
