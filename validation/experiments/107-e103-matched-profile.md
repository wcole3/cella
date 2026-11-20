# E103 — a no-model depth profile of the forecast's own length · ANSWERED (the gate fails; the hypothesis is rejected) — the share that burned over the last three days is a worse key for a three-day forecast than the share that burned yesterday, inside the training fires, on the pack and on unseen fires. Yesterday's share stays the no-model profile: within 0.005 of the model's table or above it on all five pack fires at one and two observations ahead, on three at three. The model's profile adds to it on the pack and not on unseen fires

_Round 9 (2026-11-20) · no model run: E102's forecasts, reports, class edges and scoring; both filters, seeds 0–4 · tables counted on the 47 pre-fire FEDS fires of 2017–2019, split by yesterday · scan five-fold by fire inside those 47 · runner `exp_r9_e103.py` · results `exp103_scan.json`, `exp103_matched_profile.json` and their `.log` · pre-registered TEST_PLAN v3.42 · ticket DS-054 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E102 found that a table keyed on how much of each
distance row burned the day before matches the spread model's table a
day ahead and trails it at three. The obvious repair was to give a
three-day forecast a three-day key: the share of each row that burned
over the last three days, from the edge as it was then. It is worse.
Out of fold inside the training fires it scores −0.003 at three days
where yesterday's share scores +0.002; on the pack it is below
yesterday's share on four fires of five; on 44 unseen fires −0.002
against +0.003. What the fire did most recently says more about the
next three days than what it did over a matching span. The scan
therefore promoted yesterday's share, and the gate, as the plan said
it would in that case, repeats E102's count: three pack fires of five
at three observations ahead. At one and two ahead yesterday's share
is within 0.005 of the model's table or above it on all five, at both
grains.

**Questions.** Does a no-model profile hold at three days? Does the
model's profile add to it?

**The scan** (no model; five-fold by fire inside the 47 training
fires; gain over the distance table, median (quartiles), fires
above):

| Lead | Fires | Yesterday's share | Matched share | Both together |
|---|---|---|---|---|
| 1 | 47 | +0.0050 (−0.0031 to +0.0139), 30 | the same key | the same key |
| 2 | 47 | +0.0056 (−0.0027 to +0.0116), 31 | −0.0004 (−0.0070 to +0.0089), 23 | +0.0036 (−0.0090 to +0.0103), 28 |
| 3 | 46 | +0.0017 (−0.0040 to +0.0066), 27 | −0.0028 (−0.0110 to +0.0072), 20 | −0.0044 (−0.0134 to +0.0055), 17 |

**Promoted by the rule: yesterday's share.**

**Result.** Gain over the distance table, amount weights, tables
from 47 FEDS fires.

The pack at 120 m (primary), three observations ahead:

| Fire | The model's whole table | Yesterday's share (promoted) | Matched share | Both shares | Yesterday's × the model's profile | Yesterday's × the model's rank | Yesterday's share, even-, odd-numbered forecasts |
|---|---|---|---|---|---|---|---|
| Bear | +0.028 | +0.034 | +0.030 | +0.041 | +0.035 | +0.030 | +0.031, +0.037 |
| Brattain | +0.022 | +0.008 | +0.009 | +0.008 | +0.017 | +0.008 | +0.004, +0.013 |
| Buck | +0.073 | +0.075 | +0.063 | +0.103 | +0.085 | +0.063 | +0.076, +0.073 |
| Ferguson* | +0.007 | +0.003 | −0.001 | +0.002 | +0.002 | +0.010 | +0.000, +0.006 |
| Pier* | +0.024 | +0.017 | +0.006 | +0.014 | +0.021 | +0.020 | +0.013, +0.022 |
| Median | +0.024 | +0.017 | +0.009 | +0.014 | +0.021 | +0.020 | |

Pack fires (of five) where a table is within 0.005 of the model's
whole table or above it:

| Grain | Lead | Yesterday's share | Yesterday's × the model's profile |
|---|---|---|---|
| 120 m | 1 | 5 | 5 |
| 120 m | 2 | 5 | 5 |
| 120 m | 3 | 3 (Bear, Buck, Ferguson) | 4 (not Brattain) |
| 30 m | 1 | 5 | 5 |
| 30 m | 2 | 5 | 5 |
| 30 m | 3 | 2 (Bear, Pier) | 4 (not Ferguson) |

The 44 FEDS fires of 2020–2021, amount weights, median (quartiles),
fires above the distance table:

| Lead | The model's whole table | Yesterday's share | Matched share | Both shares | Yesterday's × the model's profile | Yesterday's × the model's rank |
|---|---|---|---|---|---|---|
| 1 | +0.0068 (+0.0012 to +0.0152), 34 | +0.0074 (−0.0027 to +0.0187), 30 | the same key | the same key | +0.0070 (−0.0044 to +0.0194), 31 | +0.0088 (−0.0022 to +0.0219), 31 |
| 2 | +0.0070 (+0.0023 to +0.0141), 34 | +0.0044 (−0.0081 to +0.0196), 28 | +0.0035 (−0.0062 to +0.0104), 27 | +0.0026 (−0.0111 to +0.0148), 24 | +0.0039 (−0.0088 to +0.0194), 27 | +0.0070 (−0.0042 to +0.0187), 31 |
| 3 | +0.0064 (+0.0002 to +0.0138), 33 | +0.0028 (−0.0086 to +0.0183), 26 | −0.0021 (−0.0099 to +0.0080), 20 | −0.0013 (−0.0109 to +0.0056), 21 | +0.0003 (−0.0144 to +0.0171), 24 | +0.0042 (−0.0068 to +0.0159), 31 |

**The gate, the pack at 120 m, amount weights, three ahead.** Asked:
the promoted no-model table within 0.005 of the model's whole table
or above it on at least four of five fires. Got: three (Bear, Buck,
Ferguson); Brattain is 0.014 below, Pier 0.007. **Fails: the model is
ahead at three.** This count was known from E102 once yesterday's
share was promoted; the plan said so. At 30 m, two (Bear, Pier).

**The standing gate, test fires, three ahead** (yesterday's share):
above the distance table on 59 % of 44, median +0.0028. Fails, as in
E102.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The scan promotes both shares together; the matched share alone is the lowest at two and three ahead | **failed**: yesterday's share is promoted; both together is the lowest at three (−0.0044), the matched share at two |
| 2 | The gate fails: more than 0.005 below the model on Brattain and at least one other | held: Brattain, Pier |
| 3 | On the pack at 120 m, three ahead, the matched share is below yesterday's on at least three of five | held: four (not Brattain) |
| 4 | Yesterday's × the model's profile is above yesterday's alone by at least 0.005 on Brattain and Pier, and within 0.005 of it on Bear and Buck | **half**: Brattain +0.009 and Bear +0.001 as predicted; Pier +0.004 (short); Buck +0.010 (more than predicted) |
| 5 | On the 44, yesterday's × the model's rank gains a median +0.001 to +0.004 over yesterday's alone at every lead | **failed** at one day (+0.0008); +0.0013 and +0.0017 at two and three |

**Why the longer window is worse.**

- *A fire's last day is the best guide to its next days.* A
  three-day share mixes yesterday with two older days. On a fire that
  has just stopped it still says "deep"; on one that has just started
  to run it still says "shallow". The table split already knows
  whether the fire grew yesterday; the three-day share blurs exactly
  that.
- *Both keys together fit and do not travel.* In sample they are the
  best no-model table at two and three days (+0.008, +0.003); out of
  fold the worst at three (−0.004). On the pack they are the best
  table of all on Bear and Buck (+0.041 and +0.103 against the
  model's +0.028 and +0.073) and below yesterday's on Pier. Twenty-five
  classes per row from 47 fires is too many.
- So the model's lead at three days is not a matter of the key's
  length.

**What the model adds to yesterday's share.**

- *On the pack, its profile:* +0.004 at the median at three ahead
  (+0.009 on Brattain, +0.010 on Buck). With it the table is within
  0.005 of the model's whole table or above it on four fires of five
  at three ahead and all five at one and two, at both grains.
- *On unseen fires, not its profile:* −0.0016 at three days (above
  yesterday's alone on 11 of 44). Thirty classes per row again.
- *Its rank, a little, everywhere:* +0.001 to +0.002 on the 44
  (27 to 31 fires), the size E96 and E100 found.
- Nothing here approaches E100's fitted amount forecast with the
  model's rank on unseen fires (+0.014 to +0.016, on its own smaller
  set of forecasts).

**Questions this raises, and what would answer them.**

1. *Why is the model ahead at three days on Brattain and Pier?* Not
   the length of memory. What it has that yesterday's share lacks is
   the weather of the days ahead (wind, as recorded) and the ground.
   A no-model table split by yesterday's share and the window's own
   weather class would say whether weather is the difference; the
   fitted amount forecast already holds weather, which is the next
   question.
2. *Does the row-wise profile add to the fitted amount forecast?*
   E100's forecast mixes true-class distance tables under a class
   forecast and fails on Bear (−0.047), where yesterday's share gains
   +0.034. Class tables keyed on yesterday's share as well would put
   the two together: the class says how big a day, yesterday's share
   says where along the distance axis. E104, registered next, on the
   unseen fires with the standing gate and on the pack against the
   model.
3. *Many-class tables do not travel.* Three times now (both shares;
   each share × profile) a key with 25 to 30 classes per row has
   gained in sample or on the pack and lost on unseen fires. A fitted
   form (a curve in distance with one or two parameters per forecast)
   would use the same information with fewer numbers. Not proposed
   until E104 says whether the information adds.

**What this means.**

- The no-model depth profile is yesterday's, not a longer one.
- At one and two observations ahead the spread model's map on the
  pack is matched by it. At three the model is ahead on two or three
  fires of five, by 0.006 to 0.014.
- The model's profile is worth adding to it only on the pack's kind
  of fire.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The published
question nearest this one is how much history a forecaster should be
given. WildfireSpreadTS reports the same networks from one day and
from five days of observations: Res18 U-Net 0.341 and 0.344 average
precision on next-day active fire, a gain of 0.003 from four more
days, against fold-to-fold spreads of 0.08. We hold no published test
of a longer window of fire history at a longer lead. Ours, on 44
unseen fires at three days, gain over a distance table: yesterday's
reach +0.0028, the last three days' reach −0.0021.

**Disclosures.** The first draft of the plan had the matched share as
the gate's arm. It was seen below yesterday's share in sample on the
training fires (`--check`) before anything was registered, and the
scan with a fixed promotion rule was added then; the plan records
this. Seen before the plan: the class occupancy of the matched share
and the in-sample values of every arm on the training fires. Known
before scoring, from E102: yesterday's share on the pack and the test
fires, and so the gate's count once yesterday's share was promoted.
What is new on the pack and the test fires here is the matched
share, both shares, and the two combinations with the model. A fire's
first L forecasts use a window shorter than the lead (47 and 94 of
about 1,700 training forecasts at two and three ahead). Five pack
fires.

**Provenance.** Scan and scoring at `e9ba3be`; 84 seconds for the
scoring. Stored reports of E76, E88, E92 (confirmation), E94 and E95,
each with its binary recorded.
