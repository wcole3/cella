# E110 — the second truth on the test-year fires, from infrared flights alone · ANSWERED (two predictions of six failed) — E108's two findings hold on other fires against another source: a night's growth correlates +0.80 by rank within a fire and the same big nights are shared 71 % of the time; a cell is reached on the same night for 39 % of cells and two or more nights earlier by FEDS for 25 %. The failures both say the flights sit a few hours before FEDS's night step: FEDS read 12 hours earlier overlaps them slightly better

_Round 9 (2026-11-20) · no model, no forecast, nothing chosen · 37 FEDS fires of 2020–2021 (the test years) with a matched incident in the published set of infrared-flight perimeters (Magstadt and co-authors 2026, 737 incidents; times in UTC), on the fire's 125 m grid · FEDS read at the night step of the same night; band 2 cells, as E109 left them · data `build_feds_fires_flights.py` · runner `exp_r9_e110.py` · results `exp110_flights.json` and its `.log` · pre-registered TEST_PLAN v3.50 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E108 and E109 compared FEDS with the perimeters filed
for fires of 2016–2019: a record of mixed methods whose times had to
be guessed as local. The fires our forecasts are tested on are of
2020–2021. For those years there is a cleaner record, the infrared
flights alone with their times in UTC. On 37 of our 46 test-year
fires it says the same two things. The amount agrees, a little
better than before. The cell does not, by about the same margin.
North Complex, the fire Bear is part of, is among the best-agreeing
fires on both counts.

**Question.** Are E108's findings about FEDS, or about the archive
it was compared with?

**The data.**

| | Fires |
|---|---|
| Sampled FEDS fires of 2020–2021 | 46 |
| with an incident in the flight set (3+ nights, area within a factor 2) | 39 |
| flights stay on the fire's grid (2 % rule) | 37 |
| with at least 8 pairs of consecutive flight nights | 25 |

Seven fires have no match: four have no flight near them, three are
FEDS objects that do not correspond to one incident.

**Result**, beside E108 and E109 at the same step of FEDS (the night
step of the same night):

| Measure | E110: flights, 2020–2021, 37 fires | E108/E109: filed, 2016–2019, reporting half / choosing half |
|---|---|---|
| Other record's area over FEDS's, median night | 0.83 (0.74 to 0.92) | 0.82 / 0.80 |
| Overlap of the final burned areas | 0.80 (0.73 to 0.84) | 0.77 / 0.79 |
| Rank correlation of a night's growth | **+0.80** (+0.66 to +0.88), 25 fires | +0.75 / +0.73 |
| Agree on grew or not | 83 %, kappa 0.61 | 81 % / 78 % |
| FEDS's big nights big in the other record | 118 of 166, 71 % | 72 % / 64 % |
| Cells on the same night | **39 %** of 443,829 | 42 % / 34 % |
| Cells within one night | 74 % | 74 % / 73 % |
| FEDS earlier by two nights or more | **25 %** | 24 % / 25 % |
| FEDS later by two nights or more | 1 % | 1 % / 1 % |
| Overlap on growing nights, FEDS as it is | 0.716 | 0.709 / 0.713 |
| the same, FEDS shrunk by 2 cells (250 m) | 0.771 | 0.727 / 0.750 |
| Shrunk: area ratio; cells on the same night; FEDS early | 0.91; 45 %; 19 % | 0.92; 49 % / 39 %; 17 % / 18 % |

Overlap on growing nights by how FEDS is read (median of 36 fires):

| FEDS | Overlap | | FEDS | Overlap |
|---|---|---|---|---|
| 12 hours later | 0.688 | | shrunk by 1 cell | 0.745 |
| as it is | 0.716 | | shrunk by 2 cells | 0.771 |
| 12 hours earlier | **0.742** | | shrunk by 3 cells | **0.776** |
| a day earlier | 0.729 | | shrunk by 4 cells | 0.750 |
| a day and a half earlier | 0.631 | | shrunk by 5 cells | 0.694 |
| two days earlier | 0.608 | | shrunk by 6 cells | 0.648 |

Growth correlation by the step of FEDS read for a flight night: the
afternoon before +0.81, the same night +0.80, the afternoon after
+0.76, a night earlier +0.75, a night later +0.68.

Three fires of 25 have a growth correlation under 0.5. North Complex
(55 flight nights, 47 pairs): correlation +0.85, grew-or-not 89 %,
same night 49 %, FEDS two nights early 10 %, overlap 0.84.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Growth rank correlation 0.65 to 0.80 | held: +0.796 |
| 2 | Grew-or-not 75 to 85 %; big nights shared 60 to 75 % | held: 83 %; 71 % |
| 3 | Area ratio 0.77 to 0.87; same night 30 to 45 %; FEDS early 20 to 30 %, late at most 3 % | held: 0.83; 39 %; 25 %; 1 % |
| 4 | No shift above none by more than 0.01; a day earlier lower by at least 0.02 | **failed**: 12 hours earlier is +0.026 above none (above it on 27 fires of 36), a day earlier +0.013 |
| 5 | Best band 1 to 3 cells; 2 cells +0.01 to +0.05 at the median fire; same night up 4 to 9 points and under 55 % | held: 3 cells; +0.044; +6 points to 45 % |
| 6 | The same night's step has the highest growth correlation of the five | **failed**: the afternoon before, by 0.012 |

**Why the two failures.**

- *A flight is flown in the evening, before FEDS's night step.* The
  set's times are in UTC and cluster at 02 to 06 UTC, 19:00 to 23:00
  local. FEDS's night step is near 01:30 local, its afternoon step
  near 13:30. A flight lies between the two, nearer the night step
  in time, and FEDS's afternoon outline is the smaller one. Because
  FEDS runs ahead of the flown edge, the smaller outline fits
  better. This is E109's finding seen from the time side, not a
  late stamp: reading FEDS still earlier (a day and a half) loses
  0.09.
- *It did not show on the filed record* (E109: no shift helped),
  whose stored times are looser. With true times a half-day's shift
  and a 250 m band are each worth about the same (0.742 and 0.771
  against 0.716) and do not add (both together: 0.772).

**What replicated, and what it settles.**

- *The amount.* Two records made in unlike ways, on two disjoint
  sets of fires, agree on which nights a fire grew: +0.73 to +0.80
  by rank, the same big nights two times in three or better. The
  amount results of E98 to E107 were scored on these same test
  fires: what they forecast is the fire's.
- *The cell.* On both sets FEDS reaches a quarter of cells two or
  more nights before the other record, is almost never late, and is
  a fifth larger. Mixed methods and loose times in the filed archive
  were not the cause.
- *Bear.* North Complex agrees with the flights better than most
  fires. Whatever makes FEDS-fire class tables fail on the pack's
  Bear (E104 to E107), it is not that FEDS misdates this fire's
  growth. The pack's Bear is a 12 by 9 km part of the complex with
  masks from another product; that part has not been compared.

**Questions this raises, and what would answer them.**

1. *What does a forecast score against the flights?* Now possible on
   the test fires themselves: 25 fires with enough flight nights,
   scenario variants with the flown truth, the amount-weighted model
   at five seeds, the E100 pipeline. The registered question would
   be whether the order of the forecasters (distance table, the
   model's table, the no-model mean) is the same under both truths.
   Proposed; needs model runs.
2. *Where along the edge is FEDS ahead?* (E109, question 1.) Still
   open, and now with 37 more fires.
3. *The pack's Bear against the flights.* The flown perimeters of
   North Complex cut to the pack's Bear box, against the pack's own
   masks: is the pack's record of Bear's days the fire's? No model.
   Cheap; next.

**What this means.**

- A second, independent truth now exists for 37 of the 46 test-year
  fires and 52 of the 60 earlier ones.
- "How much" is safe to build on. "Which cells, tomorrow" is not,
  until it is scored against the flights.
- FEDS as a truth is early by roughly a 250 m band or half a day,
  everywhere we have looked.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). Scaduto, Chen
and Jin 2020, interpolated MODIS and VIIRS detections against the
same kind of infrared flights on 42 fires: daily area R² 0.70, 61 %
of pixels on the same day and a further 25 % within one, kappa 0.55.
The GOFER product (Liu and co-authors 2024, as relayed by our
survey): area change against infrared flights r = 0.86. Ours, FEDS
against flights on 37 fires: growth rank correlation +0.80; same
night 39 %, within one night 74 %.

**Disclosures.** Seen before the plan: the build's log (counts and
final areas). The match of a FEDS fire to an incident is by place,
dates and area. Local time is solar time from the fire's longitude.
The set's authors set missing flight times to 21:00 local. Two
fires are dropped by the 2 % rule (flights reaching outside the
grid), as the plan said. E108's column uses the same step of FEDS
as here, which was not E108's registered step; its registered
figures are in its own write-up. One run.

**Provenance.** Run at `cad353e`; 17 seconds. Flight set: Mendeley
Data 95rj5d379g version 2, `NIROPS_2020_2024_R1_R6.zip`, downloaded
2026-11-20 to `data/nirops/`.
