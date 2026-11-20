# E109 — is FEDS's lead over the filed perimeter space or time? · ANSWERED (one prediction of five failed, one half) — not time: no shift of FEDS, earlier or later, matches the filed record better than none. Partly space: FEDS shrunk by 250 m overlaps the filed area a little better (0.709 to 0.727 on growing nights; better on 19 fires of 26) and its area comes to 0.92 of FEDS's from 0.82. Most of the disagreement at the cell stays: 17 % of cells are still two or more nights early in FEDS and under half arrive on the same night

_Round 9 (2026-11-20) · no model, no forecast · E108's 52 fires, nights and halves (26 choosing, 26 reporting) · FEDS read at the night step of the same night, moved by −6 to +1 half-days and shrunk by 0 to 6 cells of 125 m · runner `exp_r9_e109.py` · results `exp109_shrink_or_shift.json` and its `.log` · pre-registered TEST_PLAN v3.49 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E108 found FEDS's burned area a quarter larger than
the one fire teams filed for the same night, and FEDS two or more
nights early at a quarter of cells. Either FEDS's outline reaches
past the mapped edge, or a filed record shows the fire as it was
some time before its stamp. The stamps are fine: moving FEDS in time
never helps and moving it a day earlier clearly hurts. Shrinking
FEDS helps a little: 250 m is the best band, on both halves. But a
band does not make the two records agree. With it the filed area is
0.92 of FEDS's and the two overlap 0.73 on a growing night; a cell
is still reached on the same night under half the time.

**Question.** Shrink FEDS, or shift it?

**Result.** Median over fires of the overlap (intersection over
union) between the filed burned area and FEDS's, averaged over each
fire's growing nights (filed area between 5 % and 95 % of its
final):

| FEDS read | Choosing half | Reporting half |
|---|---|---|
| 12 hours later | 0.699 | 0.688 |
| **as it is** | 0.713 | 0.709 |
| 12 hours earlier | 0.704 | 0.713 |
| a day earlier | 0.675 | 0.682 |
| a day and a half earlier | 0.612 | 0.640 |
| two days earlier | 0.595 | 0.618 |
| three days earlier | 0.513 | 0.541 |
| shrunk by 1 cell (125 m) | 0.739 | 0.728 |
| **shrunk by 2 cells (250 m)** | 0.750 | 0.727 |
| shrunk by 3 cells | 0.737 | 0.706 |
| shrunk by 4 cells | 0.704 | 0.670 |
| shrunk by 5 cells | 0.661 | 0.628 |
| shrunk by 6 cells | 0.626 | 0.578 |

Chosen on the choosing half: no shift; 2 cells; the best pair is the
same (no shift, 2 cells).

| | Choosing half | Reporting half |
|---|---|---|
| Shrunk by 2 cells above the best shift, fires | 21 of 26 | 19 of 26 |
| Median over fires of the difference | +0.040 | +0.038 |

E108's measures again, FEDS as it is and shrunk by 2 cells (night
step of the same night):

| Measure | Choosing half: as it is | shrunk | Reporting half: as it is | shrunk |
|---|---|---|---|---|
| Filed area over FEDS area | 0.80 | 0.92 | 0.82 | 0.92 |
| Cells on the same night | 34 % | 39 % | 42 % | 49 % |
| Cells within one night | 73 % | 78 % | 74 % | 80 % |
| FEDS earlier by two nights or more | 25 % | 18 % | 24 % | 17 % |
| FEDS later by two nights or more | 1 % | 3 % | 1 % | 3 % |
| Growth rank correlation | +0.73 | +0.71 | +0.75 | +0.73 |
| Agree on grew or not | 78 % | 78 % | 81 % | 82 % |
| FEDS's big nights big in the filed record | 64 % | 66 % | 72 % | 72 % |

**Predictions, scored** (on the reporting half unless said).

| # | Prediction | Outcome |
|---|---|---|
| 1 | The best shrink is 2, 3 or 4 cells | held: 2 |
| 2 | The best shrink is above the best shift by at least 0.03 in median overlap and on at least 60 % of fires | **half**: on 73 % of fires and by +0.038 at the median fire; the two medians differ by 0.018 (0.037 in the choosing half) |
| 3 | The best shift is none or 12 hours earlier and gains under 0.01 | held: none |
| 4 | Shrunk, cells on the same night rise by at least 10 points in each half and cells two or more nights early fall below 15 % | **failed**: +5 and +7 points; 18 % and 17 % |
| 5 | Shrunk, the growth correlation changes by less than 0.05 | held: −0.02 in both |

**Why a band is not enough.**

- *The stamps are right.* If filed records lagged the fire, FEDS
  read earlier would match them better. It matches worse from the
  first day on. On E108's open question (which step of FEDS a filed
  night matches): by overlap the same night's step is ahead of the
  afternoon after in both halves, by 0.014 and 0.021, and level with
  12 hours earlier.
- *A uniform band fits the area and not the shape.* 250 m brings the
  areas within 8 %. The overlap gains 0.02 to 0.04 and then falls:
  past two cells the band eats burned ground on the sides where
  FEDS was not ahead. FEDS's excess is not spread evenly around the
  edge.
- *Where it is, this does not say.* Candidates: the outline bridging
  bays and unburned gaps between detections; a filed record that was
  only redrawn on the flank flown that night; detections of spot
  fires beyond a mapped edge. Each puts the excess in particular
  places, which a band cannot follow. These are guesses.
- *The amount does not care.* Growth correlation, grew-or-not and
  the big nights move by 0.02 or less under the band. What E108 said
  about the amount holds for either outline.

**Questions this raises, and what would answer them.**

1. *Where along the edge is FEDS ahead?* The cells FEDS has and the
   filed record lacks, on growing nights, sorted by distance from
   the filed edge and by whether the filed edge moved there that
   night. Excess in bays between lobes says bridging; excess where
   the filed edge stood still for days and then jumped says a record
   redrawn in parts. No model; the same halves. Not yet registered.
2. *Does it change a forecast's score?* The only test is to score
   the same forecasts against both records. A shrunk FEDS is not a
   stand-in (this experiment). About 38 fires of 2016–2019 have
   enough filed nights; they are training-era fires, so tables are
   counted out of fold. Needs scenario variants with the filed truth
   and model runs at five seeds. Proposed, not run.
3. *The test fires.* Filed or flown perimeters for 2020–2021 from
   the published infrared set (Magstadt et al. 2026) or NIFC's
   operational archive, surveyed as E108's were.

**What this means.**

- There is no cheap correction of FEDS that turns it into the other
  record. A second scoring has to use the filed perimeters
  themselves.
- Two records of the same fire overlap 0.71 on a growing night as
  they are. Any overlap score of a forecast against one of them
  should be read beside that number.
- Amount results (E98 to E107) do not depend on the outline.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). Scaduto, Chen
and Jin 2020, interpolated MODIS and VIIRS detections against
infrared flight perimeters on 42 fires: 61 % of pixels on the same
day and a further 25 % within one, kappa 0.55. The GOFER product
(Liu and co-authors 2024, as relayed by our survey) reports an
overlap under 0.5 with FEDS in a fire's first 50 hours and a mean
spatial error of 0.75 km against infrared flights, from 2 km GOES
pixels. Ours: FEDS against filed perimeters, overlap 0.71 on growing
nights, 0.73 with a 250 m band; same night 42 % and 49 %.

**Disclosures.** Known before the plan: all of E108, both halves,
including which step of FEDS each half preferred; the plan says so
and tests the step again through the shifts. The band is a distance
rule on the 125 m grid (a cell stays when more than r cells from the
nearest unburned cell), which also eats the back edge and unburned
islands. Prediction 2 was worded loosely: "above by 0.03 in median
overlap" can be read as the difference of the two medians (0.018) or
the median fire's difference (+0.038); both are given and it is
scored as half. One run.

**Provenance.** Run at `2776fdc`; 16 seconds.
