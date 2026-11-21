# E121 — what a fit taught by filed perimeters lacks: its labels or its history · MIXED (predictions 1 and 2 held, 3 and 4 failed; the registered reading is "neither alone") — both, the label about twice the history. Swapping in FEDS's label for a window's growth gives a filed-perimeter fit +0.002 of weather's worth on either truth in both samples; swapping in FEDS's history terms gives +0.0004 to +0.0016. Neither swap alone reaches the bar on flown truth

_Round 9 (2026-11-20) · no model run · E119's pairs: 1031 on 38 fires of 2017–2019 (filed perimeters beside FEDS), 1271 on 34 fires of 2020–2021 (infrared flights beside FEDS) · four fits crossing whose history terms a training row carries with whose label · second sample: five-fold by fire inside the fires of 2017–2019 · runner `exp_r9_e121.py` · results `exp121_labels_history.json`, `exp121_labels_history_scan.json` · plan TEST_PLAN v3.61 · ticket DS-062_

**In short.** E119 found that a forecaster learns what weather does
to a fire from the satellite record and not from perimeters filed by
fire teams. A training example has two parts that differ between the
records: what the fire had done before (its history) and what it did
next (the label). We swapped each part separately. Both matter. The
label matters about twice as much: the filed record says a different
thing about how much a fire grew in a given window half the time,
and a fit shown those answers learns less about weather. But the
filed record's history terms also cost something, and fixing the
label alone does not make a fit that passes on flown perimeters.

**Question.** Which keeps a filed-perimeter fit from learning
weather: the label it is shown or the history terms beside the
weather?

**Result.** The weather's worth (mean with the window's own weather
minus the same with the night before's; both logistic): median over
fires, fires above zero; \* clears the bar (+0.003 on 60 % of fires).

Scored on the second record, fires of 2020–2021 (flights):

| Fit taught with | 1 day (24 fires) | 2 days (22) | 3 days (21) | Leads clearing |
|---|---|---|---|---|
| second record's history, second record's label | +0.0005, 13 | +0.0003, 12 | −0.0005, 8 | 0 |
| second record's history, FEDS's label | +0.0026, 13 | +0.0012, 13 | +0.0038, 12 | 0 |
| FEDS's history, second record's label | +0.0007, 14 | +0.0010, 13 | +0.0022, 13 | 0 |
| FEDS's history, FEDS's label | +0.0025, 14 | +0.0006, 13 | +0.0031, 17 \* | 1 |

Scored on FEDS, the same fires and nights:

| Fit taught with | 1 day | 2 days | 3 days | Leads clearing |
|---|---|---|---|---|
| second record's history, second record's label | +0.0006, 14 | +0.0019, 19 | +0.0023, 14 | 0 |
| second record's history, FEDS's label | +0.0036, 18 \* | +0.0022, 18 | +0.0052, 16 \* | 2 |
| FEDS's history, second record's label | +0.0013, 15 | +0.0035, 16 \* | +0.0037, 15 \* | 2 |
| FEDS's history, FEDS's label | +0.0045, 17 \* | +0.0045, 17 \* | +0.0055, 17 \* | 3 |

The two effects (half the difference of the row pairs, mean over
leads, in median worth):

| Sample, truth | FEDS's label over the second record's | FEDS's history over the second record's |
|---|---|---|
| Test pairs, second record | +0.0016 | +0.0004 |
| Test pairs, FEDS | +0.0020 | +0.0012 |
| Scan (2017–2019), second record | +0.0022 | +0.0010 |
| Scan, FEDS | +0.0025 | +0.0016 |

Scan tables: `exp121_labels_history_scan.log`. In the scan, scored
on the second record: +0.0007, +0.0011, −0.0009 (own history and
label); +0.0016, +0.0019, +0.0053 (FEDS's label); +0.0007, +0.0041,
+0.0004 (FEDS's history); +0.0029, +0.0019, +0.0055 (both).

**The registered reading.** "The label" if its effect is positive
and at least twice the history's on both truths in both samples.
It is positive in all four and twice the history's on the second
record's truth in both samples (4.0 and 2.2 times); on FEDS's truth
it is 1.7 and 1.6 times. **"Neither alone."**

**Predictions, scored.** Written before the scan.

| # | Prediction | Outcome |
|---|---|---|
| 1 | With FEDS's label a second-record-history fit is worth more than with its own at two leads or more on the second record's truth, both samples | held: three leads in both |
| 2 | With the second record's label a FEDS-history fit is worth less than with FEDS's at two leads or more, both samples | held: two leads in both (at two days it is above in both) |
| 3 | The reading is "the label" | **failed**: neither alone |
| 4 | No fit with the second record's label clears the bar at more than one lead anywhere | **failed**: FEDS's history with the second record's label clears at two leads on FEDS's truth, test pairs |

**Why.**

- *The label.* The two records put a window in the same growth
  class in 50 %, 58 %, 60 % of training pairs (the check, before the
  plan). Where the label is the filed record's, weather a day off
  from the growth it caused is what the fit sees.
- *The history.* Unexpected. The four weakest-agreeing history
  terms correlate +0.65 to +0.71 between the records, and they are
  the same quantity as the label one window earlier (what the fire
  did before issue), so they carry the same dating. A fit that
  mis-reads how active the fire was last night attributes some of
  tonight's growth wrongly.
- *The cost of the swap.* A fit given FEDS's label forecasts the
  second record worse before weather is counted: the mean with
  night-before weather is +0.015, +0.024, +0.020 over the distance
  table with FEDS's label against +0.024, +0.029, +0.023 with its
  own (test pairs). That is E119's "carried fit costs" again, and
  why E120 could not join them.

**Questions this raises, and what would answer them.**

1. *Is it dating, or what counts as growth?* The label disagrees
   half the time; E109 found no whole-record shift. Per window, the
   filed record's growth against FEDS's growth one step earlier and
   later would say whether the disagreement is a lag that varies by
   night. If it is, re-dating by the best-matching FEDS step should
   lift a filed-perimeter fit to the FEDS label's row here.
2. *Do flights teach it?* Flights are dated by the flight. Still
   the declared one-off inside 2020–2021 (E119, question 3).

**What this means.**

- The filed record is a weaker teacher of weather for two reasons
  that are one: its account of how much the fire grew in a window,
  whether as the target or as last night's activity.
- No crossing gives a fit that passes on flown truth. The practical
  result of E119 and E120 stands: on flown perimeters the best
  forecaster we have is weather-free.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The learned
models we hold are each taught on one record: Next Day Wildfire
Spread and WildfireSpreadTS on satellite active fire (network
PR-AUC 28.4 against persistence 11.5; best average precision
0.372); the pack's models on the pack's interpolated masks
(PyTorchFire Jaccard 0.408 to 0.525; the neural automaton of
Zhenirovskyy and co-authors 2026 a 20-day mean IoU of 0.52 to
0.74). None reports how its weather sensitivity changes with the
record that supplied the labels. Ours: on the same nights, FEDS's
label in place of a filed perimeter's is worth +0.0016 to +0.0025
of weather skill; FEDS's history terms +0.0004 to +0.0016.

**Disclosures.** Seen before the plan: E119 and E120 in both
samples; the check (weather terms identical between the sides;
history correlations; label agreement; the uncrossed fits equal
E119's to the last digit). The scan was read before the test pairs.
The effects are differences of medians over 18 to 26 fires; a
single lead moves them by 0.002 (the two-day column on the second
record's truth runs against the pattern in both samples). The
training side of the second record is filed perimeters only.
"History" is the first seven terms of the feature vector as built
since E100. The "cost of the swap" was read after scoring, on both
samples (scan: +0.010, +0.017, +0.010 against +0.014, +0.017,
+0.018).

**Provenance.** No model run. Check 52 s, scan and scoring about a
minute each. Pre-registration `9293bbe`.
