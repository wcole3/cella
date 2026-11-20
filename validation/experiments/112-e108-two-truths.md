# E108 — two truths for the same fires · ANSWERED (four predictions of seven failed) — perimeters filed by fire teams, mostly from night infrared flights, agree with FEDS on which nights a fire grew (rank correlation +0.63 in the reporting half, +0.74 in the other; the same big nights 72 % and 63 % of the time) and disagree on where the edge was on a given night: a cell reaches FEDS's perimeter on the same night as the filed one for 31 % of cells, and two or more nights earlier for 29 %

_Round 9 (2026-11-20) · no model, no forecast · 52 FEDS fires of 2016–2019 with a matched incident in NIFC's Historic Perimeters (the GeoMAC archive), both records on the fire's 125 m grid · the reading of a filed date chosen on the 26 odd-numbered fires, everything reported on the 26 even-numbered ones · data `survey_nifc_perimeters.py`, `fetch_feds_fires_perimeters.py` · runner `exp_r9_e108.py` · results `exp108_two_truths.json` and its `.log` · pre-registered TEST_PLAN v3.48 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Everything so far was scored against records made from
satellite fire detections. FEDS is one. The six-fire pack turned out
to be another: its daily masks are MODIS and VIIRS detections
interpolated to perimeters (Cheng et al. 2022), not an independent
survey. For the fires of 2016–2019 there is a record made another
way: the perimeter the fire team filed each day, most often drawn
from an infrared flight that night. All 60 of our sampled fires of
those years have one; 52 match cleanly. The two records agree on the
amount: nights that are big in one are mostly big in the other. They
do not agree on the cell: FEDS's perimeter is about a quarter larger
at any time and gets to a cell first, by two nights or more for
three cells in ten.

**Questions.** Is the day-to-day growth our amount forecasts are
scored on the fire's, or the record's? How far does a cell-by-cell
score depend on which record is the truth?

**The data.**

| | Fires |
|---|---|
| Sampled FEDS fires of 2016–2019 | 60 |
| with filed perimeters inside the fire's span | 60 |
| largest filed area within a factor 2 of FEDS's, at least 3 mapped days | 55 |
| filed records stay on the fire's grid (the rule added before the run) | 52 |
| with at least 8 pairs of consecutive mapped nights | 38 |

3,339 records touch the 60 fires' boxes; 55 % are marked as infrared.
Four of the six pack fires are among the 52 (Chimney, Pier, Buck,
Ferguson). Bear and Brattain are fires of 2020, which this archive
does not hold.

**How a filed date is read.** A record belongs to the night its
stored time falls in (noon to noon; 79 % of records are stamped
between 20:00 and 03:00). FEDS has two steps a day, a night one
(about 01:30 local) and an afternoon one. Median within-fire rank
correlation of night-to-night growth, by the FEDS step read for
night N:

| FEDS step read for night N | Choosing half (21 fires) | Reporting half (17 fires) |
|---|---|---|
| night step of N+1 (the same night; expected) | +0.73 | **+0.75** |
| afternoon step of N (12 hours earlier) | +0.68 | +0.69 |
| afternoon step of N+1 (12 hours later) | **+0.74** | +0.63 |
| night step of N (a day earlier) | +0.65 | +0.64 |
| night step of N+2 (a day later) | +0.51 | +0.45 |

The choosing half picked the afternoon step of N+1, by 0.017. In the
other half the expected step is ahead of it by 0.12. The two cannot
be told apart on 21 fires; a day later is clearly worse. All
registered numbers below use the chosen step; the expected step's
are given beside them and are not the registered ones.

**Result** (26 fires each half; 452 pairs of consecutive nights in
the reporting half, 448 in the choosing half).

| Measure | Reporting half (registered) | Choosing half | Expected step, reporting / choosing |
|---|---|---|---|
| M1 filed area over FEDS area, median night | 0.79 (0.74 to 0.91) | 0.80 (0.75 to 0.85) | 0.82 / 0.80 |
| M1 overlap of the two final burned areas | 0.77 (0.68 to 0.83) | 0.79 (0.76 to 0.83) | the same |
| M2 rank correlation of a night's growth | +0.63 (+0.56 to +0.79), 17 fires | +0.74 (+0.60 to +0.80), 21 | +0.75 / +0.73 |
| M3 agree on grew or not (50 cells) | 78 %, kappa 0.46 | 78 %, kappa 0.54 | 81 % / 78 % |
| M4 FEDS's big nights that are big in the filed record | 78 of 108, 72 % | 73 of 116, 63 % | 72 % / 64 % |
| M5 cells on the same night | 31 % of 258,013 | 20 % of 192,581 | 42 % / 34 % |
| M5 cells within one night | 70 % | 67 % | 74 % / 73 % |
| M5 FEDS earlier by two nights or more | 29 % | 32 % | 24 % / 25 % |
| M5 FEDS later by two nights or more | 1 % | 1 % | 1 % / 1 % |
| M6 infrared-to-infrared pairs, correlation | +0.76 (12 fires) | +0.61 (12) | +0.84 / +0.67 |
| M6 minus all pairs, same fires | +0.02 | −0.13 | +0.05 / −0.04 |

The four pack fires (chosen step; expected step in brackets):

| Fire | Pairs | Growth correlation | Agree on grew or not | Cells same night | FEDS earlier by 2+ nights |
|---|---|---|---|---|---|
| Chimney | 19 | +0.97 (+0.97) | 89 % | 53 % (65 %) | 7 % (5 %) |
| Ferguson | 33 | +0.80 (+0.84) | 91 % | 17 % (27 %) | 43 % (38 %) |
| Pier | 14 | +0.62 (+0.45) | 79 % | 21 % (28 %) | 47 % (42 %) |
| Buck | 21 | +0.42 (+0.33) | 62 % (52 %) | 11 % (22 %) | 56 % (46 %) |

**Predictions, scored** (on the reporting half).

| # | Prediction | Outcome |
|---|---|---|
| 1 | The chosen step is the night step of N+1; the afternoon steps are within 0.10 of it; a day off is lower by at least 0.10 | **failed**: the afternoon step of N+1 was chosen, by 0.017; in the reporting half the night step of N+1 is 0.12 ahead of it. A day earlier is 0.09 lower in the choosing half, a day later 0.23 |
| 2 | Median growth correlation between 0.5 and 0.8 | held: +0.63 (+0.74 in the choosing half) |
| 3 | The two agree on grew-or-not on 75 to 90 % of pairs | held: 78 % |
| 4 | 50 to 70 % of FEDS's big nights are big in the filed record | **failed**, by two points: 72 % (63 % in the choosing half) |
| 5 | 50 to 65 % of cells on the same night, 80 to 90 % within one | **failed**: 31 % and 70 % |
| 6 | Final overlap at least 0.75; filed area 0.80 to 0.95 of FEDS's | **half**: 0.77; 0.79 |
| 7 | Infrared-to-infrared pairs correlate higher than all pairs by at least 0.05 | **failed**: +0.02 (−0.13 in the choosing half) |

**Why the amount agrees and the cell does not.**

- *The amount is a property of the night.* Both records see that a
  fire ran. Which nights are in a fire's top quarter is the same in
  both about two times in three.
- *FEDS's edge is ahead of the mapped one.* Its area is a quarter
  larger at the same time and it is almost never late (1 % of
  cells). A perimeter drawn around 375 m detections reaches past the
  edge an infrared image shows. On a fire that advances 100 to 200 m
  a day, a few hundred metres is two or three nights. That is a
  reading, not a measurement: a record stamped when it was filed,
  not when it was flown, would look the same. E109 (below) tells the
  two apart.
- *Not the hand-drawn records.* Keeping only nights mapped by
  infrared changes the correlation by +0.02 and −0.13 in the two
  halves. The mix of methods is not what limits agreement.
- *Buck is the fire the two records disagree on most.* Correlation
  +0.42, grew-or-not 62 %, more than half its cells two nights early
  in FEDS. Buck is also where a forecast that knew FEDS's true class
  of each day would gain the most (+0.31, E104) and where the
  forecast gets the least of it. Part of that ceiling may be FEDS's
  timing and not the fire's. One fire; a guess until it is scored
  against the other record.

**Questions this raises, and what would answer them.**

1. *Is FEDS's lead a matter of space or of the filing time?* For the
   cells FEDS reaches two or more nights early, the distance to the
   filed perimeter of the same night: within about 400 m says the
   hull; farther says timing. And FEDS's burned area shrunk by one,
   two and three cells: if the same-night share rises to the 61 %
   Scaduto et al. found, the lead is spatial. E109, no model, same
   two halves.
2. *How much of the amount forecast's miss is the record's?* A
   second record's night-to-night growth correlates +0.63 to +0.75
   with FEDS's. E101's amount signals correlate +0.62 to +0.65 with
   FEDS's three-day gain on unseen fires. These are not like for
   like (one night against three days, other fires), but they are
   close enough to ask whether the forecast is already near what the
   record allows. The test is to score the same forecasts on the
   same fires against both records: scenario variants with the filed
   truth, model runs on them, the E100 pipeline. About 38 fires with
   enough nights; five seeds. Not run; compute comparable to E92's
   confirmation.
3. *The test fires are of 2020–2021 and this archive stops in 2019.*
   The published set of infrared-flight perimeters for 2020–2024
   (Magstadt et al. 2026, 737 incidents) and NIFC's operational
   archive cover them. A survey like this one, on those sources, is
   the next data step.
4. *A cell-by-cell score has a floor.* If a quarter to a third of
   cells are two nights apart between two records of the same fire,
   a one-observation-ahead Brier score against either is partly a
   score of the record. Scoring windows of three observations, or
   cells more than a few hundred metres from the edge, would be less
   exposed. E109's distance figure says how many cells.

**What this means.**

- The pack is a second sample of fires, not a second kind of truth.
  Agreement between FEDS and the pack was never an independent
  check.
- Results about *how much* a fire grows (E98 to E107) rest on
  something two unlike records share.
- Results about *which cells* burn in a short window rest on one
  record's edge, which runs ahead of the mapped one. They need a
  second scoring before more is built on them.
- An independent truth exists for 52 of our fires at no cost, and
  for the rest in two other public sources.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). Scaduto, Chen
and Jin 2020 compared daily perimeters interpolated from MODIS and
VIIRS detections (the method behind the six-fire pack) with infrared
flight perimeters on 42 Northern California fires of 2017–2018:
daily area R² 0.70 ± 0.31, 0.83 over a two-day window; 61 % of
pixels dated to the same day and a further 25 % within one; kappa
0.55. Liu et al. 2024 (GOFER, hourly perimeters from GOES) report a
correlation of 0.86 for area change against infrared flights on
large California fires, as relayed by our literature survey (not
re-read). Ours, FEDS against filed perimeters on 26 fires: growth
rank correlation +0.63, same night 31 %, within one night 70 %. Our
same-night share is half Scaduto's; their product is fitted inside
a known final perimeter and FEDS's hull is not.

**Disclosures.** Seen before the plan: the survey's counts and
areas, the hour-of-day histogram of the filed times, and the final
areas of four fires. After the fetch's log and before the run, a
rule was added to the plan (records reaching outside the fire's grid
by more than 2 %: three fires dropped, one of them a wrong
incident). The match of a FEDS fire to an incident is by place,
dates and area. Five fires failed the area rule, three of them FEDS
objects larger than any one incident (complexes). The archive does
not state the time zone of its stored times; they are read as local
because four records in five fall between 20:00 and 03:00. The
runner was run once. The expected step's figures are given for
reading, not as the registered result. Halves: fires in key order,
odd-numbered choose. One fire has no pair of consecutive nights
inside FEDS's span.

**Provenance.** Run at `9341fd8`; 4 seconds. Shapes fetched 2026-11-20
from NIFC Open Data (`Historic_Geomac_Perimeters_2016` to `_2018`,
`Historic_GeoMAC_Perimeters_2019`), 475 MB of responses kept under
`data/feds_fires/cache/nifc_perimeters/`.
