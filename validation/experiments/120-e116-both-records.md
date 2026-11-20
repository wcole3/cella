# E116 — the flown edge forecast from both records at once · POSITIVE (gate passes; all five predictions held) — a table that reads the flown perimeter, what it did yesterday, and whether the satellite outline already holds the cell gains +0.107 over "no growth" on 29 unseen fires, against +0.085 for the best table reading the flown record alone (above it on 23 of 29, median +0.012). The two records are complements

_Round 9 (2026-11-20) · no model · tables counted on 52 FEDS fires of 2016–2019 with filed perimeters (732 forecasts), scored on 29 FEDS fires of 2020–2021 with infrared flights and at least 5 forecasts (573 forecasts; Magstadt and co-authors 2026) · runner `exp_r9_e116.py` · results `exp116_both_records.json` and its `.log` · pre-registered TEST_PLAN v3.55 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E113 found that tonight's satellite outline says as
much about tomorrow night's flown perimeter as tonight's flown
perimeter does. A fire team has both. Put in one table they add:
a cell just outside the flown edge is two and a half times as
likely to be inside it tomorrow if the satellite outline already
covers it, and five times as likely a kilometre out. The combined
table is the best forecast of the flown edge we have, and it has no
spread model in it.

**Question.** Do the two records add up?

**Result.** One domain and target (E113's): the cells the flights
do not hold at night N; burned if they hold them at N+1. Brier
skill over "no growth", per fire: median (quartiles).

| What the forecaster reads | Skill | Above zero | Against the flown state's best (b) |
|---|---|---|---|
| (a) Flown: distance from the flown mask | +0.049 (+0.020 to +0.087) | 25 of 29 | |
| (b) Flown, by yesterday's share | +0.085 (+0.045 to +0.130) | 26 of 29 | |
| (d) FEDS: signed distance from its edge | +0.074 (+0.007 to +0.117) | 22 of 29 | |
| Both: flown distance × FEDS holds the cell | +0.068 (+0.022 to +0.102) | 24 of 29 | −0.029, above on 7 |
| Both × yesterday's share | **+0.107** (+0.047 to +0.139) | 25 of 29 | **+0.012** (+0.003 to +0.031), above on 23 |

The gate: both × yesterday's above (b) by the standing gate (median
+0.01 on 60 % of fires). +0.012 on 79 %. **Passes.**

Over the plain flown distance table (a): both +0.012 (above on 19
of 29); both × yesterday's +0.055 (24 of 29).

The table, as counted on the 2016–2019 fires: the share of cells
taken into the filed record the next night.

| Cells from the filed edge | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| FEDS does not hold the cell | 0.055 | 0.039 | 0.032 | 0.021 |
| FEDS holds it | 0.136 | 0.107 | 0.102 | 0.106 |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | "Both" above (a) on 60 % of fires, median +0.01 or more | held: 66 %, +0.012 |
| 2 | The gate passes | held: +0.012, 79 % |
| 3 | Both × yesterday's has the highest median skill of the five | held: +0.107 |
| 4 | "Both" is not above (d) at the median | held: −0.006, above on 13 of 29 |
| 5 | Both × yesterday's above "no growth" on at least 24 of 29 fires | held: 25 |

In sample (43 fires of 2016–2019; in the plan before the test fires
were read): (a) +0.058, (b) +0.074, both × yesterday's +0.085, over
(b) +0.017 on 35 of 43.

**Why.**

- *They know different things.* Yesterday's share says how deep the
  flown edge moves in a day on this fire. FEDS's outline says in
  which direction: where FEDS holds ground beyond the flown edge,
  the chance stays near 10 % out to a kilometre; where it does not,
  it falls from 5.5 % to 2 %. Depth and direction multiply, which
  is why "both" without yesterday's share is below (b) and with it
  is above.
- *Why is a yes or no from FEDS below FEDS's signed distance?* The
  depth inside FEDS's outline carries more (E113: 7 % at the rim to
  18 % deep inside). A table by flown distance and FEDS depth
  together was not run; it is the obvious next refinement, with
  the bins getting thin.

**Questions this raises, and what would answer them.**

1. *The mark for a model that assimilates both.* +0.107 is now the
   no-model number on this target. E114 (running) gives the spread
   model the flown perimeter only. If the model does not beat (b)
   there, the next model experiment is not a better spread rule but
   the satellite detections as a second observation.
2. *Is it the hull or the heat?* FEDS's outline is a hull around
   detections. The raw VIIRS detections of the last pass (points,
   not a hull) may say the same with less overshoot, or less. FEDS
   files carry new pixels per step; a table keyed on distance to
   the nearest new detection would say. No model.
3. *Does it carry to the direction problem on FEDS itself?* E85:
   which stretch of FEDS's edge runs is most of the error and
   nothing in the perimeters says it. Turned round: do the flights
   say where FEDS will run? They lag, so probably not; but the
   filed record's *shape* (where it is far behind FEDS) might mark
   the active front. Cheap to test on the same fires.

**What this means.**

- For anyone forecasting the mapped perimeter: use the satellite
  outline as a predictor, not as the truth and not as noise.
- For this campaign: on the flown record the bar a model has to
  clear is higher than the one we had been using, and it was raised
  without a model.
- FEDS's early edge, which made it a poor judge of place (E108 to
  E110), is exactly what makes it a good input.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). We hold no
published forecast of an infrared-flight perimeter from satellite
detections to compare with. Scaduto, Chen and Jin 2020 measured the
agreement the other way (interpolated detections against flights:
61 % of pixels on the same day, 86 % within one); Liu and
co-authors 2024 (GOFER; relayed, not re-read) area change r 0.86.
The published spread models in the file are scored on a satellite
record. Ours: +0.107 Brier skill over "no growth" for the flown
edge one night ahead, from two records and no model.

**Disclosures.** As E113: skill over "no growth" is unstable on
fires that barely grow; tables from filed perimeters of mixed
methods scored on infrared flights; three consecutive flown nights
select busy stretches; one reading of FEDS; the table printed is
from the training fires. The in-sample numbers were read before
the plan was written and are in it. Run while E114's model batch
was running on two other cores. One run.

**Provenance.** Run at `be12f75`; 15 seconds.
