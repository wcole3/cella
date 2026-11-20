# E105 — the plain mean of the two no-model forecasts · MIXED (gate (a) passes, gate (b) fails) — the equal-weight mean of the fitted amount forecast and yesterday's share by row is a safe replacement for the amount forecast on unseen fires (+0.0175 at three days, above the table on 30 of 37; fire by fire level with it) and matches the model's table on the pack at one and two observations ahead (five and four fires of five), not at three (two)

_Round 9 (2026-11-20) · no model run: E104's pipeline on the amount-weighted model's stored reports (E92's confirmation on FEDS fires at 125 m; E95 on the pack at 120 m), seeds 0–4 · tables and class fits from the 47 pre-fire FEDS fires of 2017–2019 (4,905 forecasts) · runner `exp_r9_e105.py` · results `exp105_mean.json`, `exp105_mean.log` · pre-registered TEST_PLAN v3.44 · ticket DS-056 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E104 left two forecasts with no spread model in them,
each best on a different kind of fire, and no table that joins them.
The plainest way to join two probability forecasts is to average
them. The mean has no parameter and nothing to fit. On 37 to 39
unseen FEDS fires it gains a median +0.011, +0.013 and +0.018 over
the distance table at one, two and three days, where the amount
forecast gains +0.011, +0.013 and +0.013, and it is above the table
on more fires than either forecast alone at every lead (31, 31, 30).
Fire by fire it is level with the amount forecast (ahead on 20, 20
and 18). On the pack it is within 0.005 of the model's table or
above it on five fires at one observation ahead and four at two. At
three it is on two: on Bear, where the amount forecast is at −0.047
and yesterday's share at +0.046, the mean lands at +0.008 against the
model's +0.033. All four predictions held.

**Question.** Does a plain mean of the two no-model forecasts hold
on both kinds of fire?

**Result.** Gain over the distance table. The mean is, cell by cell,
half the amount forecast (E100) plus half yesterday's share (E102).

The pack at 120 m (in brackets, even- and odd-numbered forecasts for
the mean):

| Fire | Lead | The model's table | Amount forecast | Yesterday's share | Mean of the two |
|---|---|---|---|---|---|
| Bear | 1 | +0.032 | −0.004 | +0.060 | +0.035 (+0.044, +0.027) |
| Bear | 3 | +0.033 | −0.047 | +0.046 | +0.008 (+0.011, +0.003) |
| Brattain | 1 | +0.017 | +0.024 | +0.014 | +0.020 (+0.027, +0.014) |
| Brattain | 3 | +0.016 | +0.022 | +0.007 | +0.017 (+0.013, +0.022) |
| Buck | 1 | +0.068 | +0.165 | +0.111 | +0.151 (+0.160, +0.144) |
| Buck | 3 | +0.101 | +0.119 | +0.100 | +0.120 (+0.128, +0.113) |
| Ferguson* | 1 | +0.007 | −0.000 | +0.005 | +0.005 (+0.004, +0.005) |
| Ferguson* | 3 | +0.004 | −0.007 | −0.002 | −0.002 (−0.003, −0.002) |
| Pier* | 1 | +0.028 | +0.022 | +0.042 | +0.037 (+0.028, +0.050) |
| Pier* | 3 | +0.033 | +0.016 | +0.028 | +0.026 (+0.027, +0.024) |
| Median | 1 | +0.028 | +0.022 | +0.042 | +0.035 |
| Median | 2 | +0.034 | +0.020 | +0.036 | +0.032 |
| Median | 3 | +0.033 | +0.016 | +0.028 | +0.017 |

Pack fires (of five) within 0.005 of the model's table or above it:

| Lead | Amount forecast | Yesterday's share | Mean of the two |
|---|---|---|---|
| 1 | 2 | 5 | 5 |
| 2 | 2 | 5 | 4 (not Ferguson) |
| 3 | 2 | 3 | 2 (Brattain, Buck) |

The FEDS fires of 2020–2021, median (quartiles), fires above the
distance table:

| Days ahead | Fires | The model's table | Amount forecast | Yesterday's share | Mean of the two | Mean over the amount forecast, fire by fire | Rank under the amount forecast (E100) | Rank under the mean |
|---|---|---|---|---|---|---|---|---|
| 1 | 39 | +0.0058, 29 | +0.0110 (+0.0031 to +0.0287), 30 | +0.0054 (−0.0019 to +0.0240), 26 | +0.0114 (+0.0052 to +0.0319), 31 | +0.0005, 20 | +0.0138 (+0.0019 to +0.0319), 31 | +0.0118 (+0.0053 to +0.0321), 32 |
| 2 | 38 | +0.0038, 25 | +0.0126 (−0.0008 to +0.0399), 28 | +0.0049 (−0.0072 to +0.0241), 26 | +0.0133 (+0.0029 to +0.0364), 31 | +0.0010, 20 | +0.0156 (+0.0033 to +0.0440), 29 | +0.0139 (+0.0045 to +0.0351), 31 |
| 3 | 37 | +0.0018, 20 | +0.0130 (+0.0008 to +0.0410), 29 | +0.0025 (−0.0095 to +0.0222), 20 | +0.0175 (+0.0022 to +0.0366), 30 | −0.0007, 18 | +0.0150 (+0.0042 to +0.0399), 31 | +0.0179 (+0.0047 to +0.0387), 31 |

**Gate (a), the test fires, three ahead.** Asked: the mean's median
gain no more than 0.003 below the amount forecast's, and above the
table on at least 60 % of fires. Got: +0.0175 against +0.0130; 30 of
37 (81 %). **Passes.**

**Gate (b), the pack at 120 m, three ahead.** Asked: within 0.005 of
the model's table or above it on at least four of five fires. Got:
two (Brattain, Buck); Bear is 0.025 below, Pier 0.007, Ferguson
0.006. **Fails.** Not both: no single no-model forecast holds on both
kinds of fire at three days.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate (a) passes | held |
| 2 | Gate (b) fails: more than 0.005 below the model on Bear and on at least one of Ferguson and Pier | held: all three |
| 3 | On the test fires the mean is above the distance table on more fires than either forecast alone at every lead | held: 31, 31, 30 against 30, 28, 29 and 26, 26, 20 |
| 4 | On Bear at three ahead the mean gains +0.005 to +0.03 | held: +0.008 |

**Why the mean is safe and not better.**

- *It trims the bad end.* On unseen fires the amount forecast's lower
  quartile at two days is −0.001 and the mean's +0.003; at one day
  +0.003 and +0.005. Where one forecast is confidently wrong the
  other halves it.
- *It gives up the good end.* The upper quartile falls a little
  (+0.041 to +0.037 at three days). Fire by fire the mean is ahead of
  the amount forecast on half the fires at every lead.
- *The higher median at three days (+0.0175 against +0.0130) is not
  a gain fire by fire* (−0.0007 at the median of the differences, 18
  of 37). It is read as "no worse", which is what gate (a) asked.
- *On Bear half of a bad forecast is still bad.* At three days the
  amount forecast costs 0.047 and yesterday's share earns 0.046; the
  mean keeps +0.008, a little more than the average of the two.
  Yesterday's share at full weight is what Bear needs, and nothing
  issued the night before says a fire is Bear's kind.

**Questions this raises, and what would answer them.**

1. *Can the kind of fire be told in advance?* A weight on
   yesterday's share that depends on the fire (its size, how long its
   edge is against its area, how many days it has run) would be the
   learned form of this mean. With five pack fires and FEDS fires
   that mostly favour the amount forecast there is little to learn
   the weight from: on unseen fires yesterday's share is the better
   of the two on 12 of 37 at three days. A scan inside the training
   fires of a weight that grows with the fire's edge length is the
   cheap first look.
2. *Three days on the pack.* The model's table leads every no-model
   forecast there on at least two fires (E103, E104, here). What it
   holds that they do not is the weather of the window. The weather
   bound (E99) in this pipeline on the pack would say how much of the
   gap that is; whether it can be issued needs the forecast fetch
   (operator, DS-044).
3. *Is the mean the forecast to carry on unseen fires?* With the
   model's rank it reaches +0.012, +0.014, +0.018, against E100's
   +0.014, +0.016, +0.015, and fire by fire the two are level (19, 20
   and 19 of 39, 38 and 37). Either. The mean needs no more data than
   E100's and is steadier at the low end.

**What this means.**

- A forecast with no model, no parameter beyond E100's fit and
  E102's table, is level with the best issuable forecast on unseen
  fires and matches the model's table on the pack a day out.
- At three days on the pack the model still leads, on Bear by the
  most.
- The spread model's standing after E96 to E105: +0.001 to +0.003 of
  place on every set of fires; a depth profile that yesterday's
  record supplies a day out; and a lead at three days on running
  fires that no table has matched.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). Averaging
forecasters is not reported by the benchmarks we hold; each scores
single models. The nearest published figures are the spreads between
single models on one benchmark: Next Day Wildfire Spread's network,
random forest and logistic regression at PR-AUC 28.4, 22.5 and 19.8
(persistence 11.5), and WildfireSpreadTS's five models at 0.29 to
0.37 average precision (persistence 0.19). Ours at three days on 37
unseen fires, Brier-skill gain over a distance table at +0.131: the
spread model's table +0.002, the fitted amount forecast +0.013,
yesterday's share +0.003, their mean +0.018.

**Disclosures.** Seen before the plan: the mean five-fold inside the
47 training fires (`--check`: +0.011, +0.008, +0.010 against the
amount forecast's +0.009, +0.005, +0.008; fire by fire +0.002,
+0.002, +0.000). Known before scoring, from E104: both forecasts on
the pack and the test fires, and so, by the convexity of the score, a
floor for the mean on each pack fire; the plan lists the floors.
Predictions (2) and (4) were made with those floors in hand.
E104's runner gained a switch for the two mean arms; with it off
E104's results are unchanged. Equal weights were fixed before
anything was run and no other weight was tried. Bear has 9 forecasts
at three ahead.

**Provenance.** Scored at `bd6f6c5`; 29 seconds. Reports from
binaries recorded in E92's confirmation and E95 (`c392d87`).
