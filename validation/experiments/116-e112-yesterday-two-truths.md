# E112 — yesterday's share in a record made another way · POSITIVE (all five predictions held) — the no-model forecast "what each distance row did yesterday" works in the infrared-flight record about as it does in FEDS (median gain over a distance table +0.042 against +0.058 on 29 unseen fires), so it is something fires do. Made from FEDS and scored on the flown perimeter it gains +0.001: the satellite record's forecast is not a forecast of the flown edge

_Round 9 (2026-11-20) · no model · tables counted on 52 FEDS fires of 2016–2019 with filed perimeters (732 forecasts), scored on 29 FEDS fires of 2020–2021 with infrared flights and at least 5 forecasts (573 forecasts; Magstadt and co-authors 2026) · a forecast is three consecutive flown nights · runner `exp_r9_e112.py` · results `exp112_yesterday_two_truths.json` and its `.log` · pre-registered TEST_PLAN v3.52 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Since E102 the forecast to beat at short range has no
model in it: for each distance row outside the fire's edge, the
share of that row that burned the day before. FEDS draws its edge
as a hull around satellite detections, which could make one day
look like the next whatever the fire did. So the forecast was made
and scored twice on the same fires and nights: once in FEDS, once
in perimeters flown by infrared aircraft. It works in both, a
little less in the flights. But a forecast made from FEDS's edge
and judged by the flown edge of the next night is worth almost
nothing, and even the plain distance table loses half its skill
that way.

**Question.** Is "yesterday's share" the fire's, or the record's?

**Result.** Brier skill over "no growth", per fire: median
(quartiles). The gain is yesterday's share over the distance table.

Test fires, 2020–2021 (29 fires, 573 forecasts; the "other" record
is infrared flights; tables counted on 2016–2019):

| Made from → scored in | Distance table | Yesterday's share | Gain | Fires above zero | Standing gate |
|---|---|---|---|---|---|
| FEDS → FEDS | +0.049 (+0.010 to +0.084) | +0.091 (+0.046 to +0.132) | **+0.058** (+0.007 to +0.088) | 25 of 29 | passes |
| flights → flights | +0.049 (+0.020 to +0.087) | +0.085 (+0.045 to +0.130) | **+0.042** (−0.008 to +0.077) | 21 of 29 | passes |
| FEDS → flights | +0.027 (−0.127 to +0.090) | +0.033 (−0.105 to +0.089) | **+0.001** (−0.005 to +0.021) | 16 of 29 | fails |

Gain in the flights minus gain in FEDS, same fires: −0.007 (−0.040
to +0.021); the flights are above FEDS on 13 of 29.

In sample, 2016–2019 (43 fires, 714 forecasts; the "other" record is
filed perimeters; disclosed in the plan before the test fires were
read): +0.048 in FEDS (38 of 43), +0.026 in the filed record (34 of
43), +0.005 across (26 of 43).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | In FEDS the gain passes the standing gate (60 % of fires, median +0.01) | held: +0.058, 25 of 29 |
| 2 | In the flights the gain passes the same gate | held: +0.042, 21 of 29 |
| 3 | The gain in the flights is smaller than in FEDS: median difference below zero, flights above on fewer than half | held, weakly: −0.007, 13 of 29; the quartiles straddle zero |
| 4 | Made from FEDS and scored on the flights, the gain fails the gate | held: +0.001 |
| 5 | The distance table is worse made from FEDS and scored on the flights than within FEDS | held: +0.027 against +0.049, and the lower quartile falls to −0.127 |

**Why.**

- *Yesterday's share is the fire's.* Two instruments that disagree
  on which cells burned on which night (E110: 39 % on the same
  night) both show that the depth a fire reached yesterday says how
  deep it reaches today. The flown record gives three quarters of
  FEDS's gain at the median and the difference between them is not
  one-sided. Why would it be a little smaller in the flights? A
  guess: the flown perimeter is redrawn by hand each night and
  moves in steps, some nights not at all (E111 saw a flight with no
  change), so its day-to-day depth is noisier than a hull around
  detections. Not tested.
- *Across records the forecast has no target.* FEDS's edge is ahead
  of the flown one (E108, E110). The cells a FEDS-made forecast
  speaks about lie outside FEDS's edge; much of what the flights
  add on the next night lies inside it, where the forecast says
  nothing, and some of what the flights hold outside FEDS's edge
  they already held the night before. Which of the two it is, and
  how much, was not measured here (question 1).

**Questions this raises, and what would answer them.**

1. *What can a forecast made from the satellite record be scored on
   in the flown record?* Count, per forecast, the flown growth of
   the next night in three parts: inside FEDS's edge already (the
   forecast is silent), outside it and new in the flights (a fair
   target), outside it and already flown the night before (not
   growth). Then score the FEDS-made tables on the fair target
   alone. This fixes the target before any model run is spent on
   scoring the spread model against the flights. Next (E113).
2. *The pack.* E111 asked whether the pack's interpolated masks are
   more alike from day to day than FEDS or the flights. This run
   answers for FEDS against the flights on 29 fires and not for the
   pack: its masks are on other grids for six fires. The same three
   arms on the pack fires that have a second record (Bear in North
   Complex's flights; Buck, Chimney, Pier and Ferguson in the filed
   record) would say; five fires, an existence check.
3. *Day steps against half-days.* The standing forecast is issued
   every 12 hours from the model's reports and split by whether the
   fire grew the day before; here it is day steps and no split, and
   the gain is larger (+0.058 against +0.003 to +0.02 in E102 to
   E105). The instruments differ in more than one way, so the two
   numbers are not to be compared; whether day steps are simply the
   easier question is open.

**What this means.**

- Tables keyed on yesterday's share (E102 to E107) are not an
  artefact of how FEDS draws an edge. They can stay.
- Any score of *place* at short range against the flown record has
  to be designed first: a forecast issued from FEDS's edge is
  mostly outside the flown fire's next night. The amount carries
  across records (E108, E110); the edge does not.
- A forecaster that is to be judged by the flown perimeter needs the
  flown perimeter as its starting state, or a correction of FEDS's
  edge that E109 could not find.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). No published
work we hold scores a spread forecast in two records of the same
fire. The nearest are record-against-record: Scaduto, Chen and Jin
2020, interpolated detections against infrared flights on 42 fires,
61 % of pixels on the same day and daily area R² 0.70 ± 0.31; Liu
and co-authors 2024 (GOFER, relayed, not re-read), area change
against infrared flights r 0.86 on 28 fires. The published learned
and cellular models in the file are each scored against one record,
a satellite one. Ours here: the same no-model forecast gains +0.058
in the satellite record and +0.042 in the flown one, and +0.001
from one to the other.

**Disclosures.** Per-fire skill over "no growth" is unstable on
fires that barely grow (three test fires have gains beyond ±0.5 in
one arm or another: 2020_43381, 2021_65251, 2021_78453); the
medians and counts above do not depend on them. The tables for the
"other" record are counted on filed perimeters of mixed methods and
scored on infrared flights. Three consecutive flown nights select a
fire's busy stretches. One reading of FEDS (the night step of the
same night). The in-sample numbers were read before the plan was
written and are in it. The rank correlation across rows of
yesterday's share with the day's own (+0.94 in FEDS, +0.86 in the
flights) mostly says that burning falls off with distance; printed,
not interpreted. One run.

**Provenance.** Run at `f68c931`; 10 seconds.
