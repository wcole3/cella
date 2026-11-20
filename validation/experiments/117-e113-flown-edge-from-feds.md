# E113 — a forecast of the flown edge issued from the satellite record · POSITIVE (gate passes; all five predictions held) — two thirds of what the infrared flights add on a night already lies inside FEDS's outline (median 0.66 on 29 unseen fires). A table over signed distance from FEDS's edge, free to speak inside it, forecasts the flown edge as well as the flown state's own distance table (+0.074 against +0.049; above on 20 of 29); a forecast confined to cells outside FEDS's edge gets +0.002

_Round 9 (2026-11-20) · no model · tables counted on 52 FEDS fires of 2016–2019 with filed perimeters (732 forecasts), scored on 29 FEDS fires of 2020–2021 with infrared flights and at least 5 forecasts (573 forecasts; Magstadt and co-authors 2026) · runner `exp_r9_e113.py` · results `exp113_flown_edge_from_feds.json` and its `.log` · pre-registered TEST_PLAN v3.53 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E112 found that a forecast made from FEDS and scored
on the flown perimeter was worth nothing. This run says why and
what to do about it. The satellite outline is ahead: of the ground
the aircraft add to the fire on a given night, two thirds is ground
FEDS already counts as burned. A forecast that only speaks about
cells outside FEDS's outline has been told to look in the wrong
place. Let it speak about the cells inside the outline that the
flights have not reached yet, and FEDS's state forecasts the flown
edge as well as the flown perimeter's own state does. FEDS is a
one-night lead on the flights, not a wrong map.

**Question.** What can a forecast made from FEDS say about the flown
edge?

**Result.** One domain and one target for every arm: the cells the
flights do not hold at night N; burned if they hold them at N+1.

Where the flown growth of a night lies, 29 test fires: inside
FEDS's mask at night N, median **0.66** (0.54 to 0.77); pooled over
all growth 0.53. North Complex is the low end among large fires
(0.24). Of the cells E112's cross arm counted as burned, 0.59 (0.38
to 0.77) were already flown the night before: that target was
mostly not growth.

Brier skill over "no growth", per fire: median (quartiles).

| What the forecaster reads | Skill | Above zero | Against (a), same fires |
|---|---|---|---|
| (a) Flown state: distance from the flown mask | +0.049 (+0.020 to +0.087) | 25 of 29 | |
| (b) Flown state, by yesterday's share | +0.085 (+0.045 to +0.130) | 26 of 29 | +0.042, above on 21 |
| (c) FEDS state, outside its mask only | +0.002 (−0.003 to +0.010) | 17 of 29 | −0.032, above on 3 |
| (d) FEDS state, signed distance from its edge | **+0.074** (+0.007 to +0.117) | 22 of 29 | **+0.015**, above on 20 |
| (e) (d) with FEDS's yesterday's share | +0.086 (+0.007 to +0.117) | 22 of 29 | +0.015, above on 19 |

(e) over (d): +0.006 (−0.000 to +0.018), above zero on 20 of 29.

The gate: (d) keeps at least half of (a)'s median skill and is
above zero on 60 % of fires. It keeps 150 % and is above zero on
76 %. **Passes.**

The signed table itself, as counted on the 2016–2019 fires (the
share of cells, not yet in the filed record, that the filed record
holds the next night):

| Distance from FEDS's edge, cells of 125 m | −20 | −12 | −8 | −4 | −2 | −1 | +1 | +2 | +4 | +8 | +20 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Share | 0.180 | 0.171 | 0.153 | 0.139 | 0.101 | 0.073 | 0.050 | 0.039 | 0.028 | 0.017 | 0.005 |

For comparison the flown state's own table gives 0.122, 0.083,
0.052, 0.027 at 1, 2, 4, 8 cells outside the flown mask.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | 0.4 to 0.7 of the flights' nightly growth lies inside FEDS's mask at the median fire | held: 0.66 |
| 2 | (c) is below (a) on at least three fires in four | held: 26 of 29 |
| 3 | The gate passes | held: 150 %, 76 % |
| 4 | (d) is at or above (a) on more than half the fires | held: 20 of 29 |
| 5 | FEDS's yesterday's share adds to the signed table, by under +0.01 | held: +0.006 |

In sample (43 fires of 2016–2019, filed perimeters; in the plan
before the test fires were read): 0.65 inside; (a) +0.058, (c)
+0.007, (d) +0.067, (d) above (a) on 31 of 43.

**Why.**

- *FEDS leads the flights.* E108 and E110 counted a quarter of
  cells as held by FEDS two or more nights before the flights and
  1 % later. Read as a forecast, that lead is information: a cell
  inside FEDS's outline that the aircraft have not mapped is 7 % to
  18 % likely to be mapped the next night, more the deeper it lies;
  a cell just outside FEDS's outline, 5 %. The inside rows hold
  most of the growth, so a table without them has nothing to
  score.
- *Why does the share rise with depth inside FEDS?* Not tested. A
  guess: cells deep inside FEDS's outline and still unflown sit on
  a front the aircraft are a night or more behind on, and are taken
  in one step when the perimeter is redrawn; cells at FEDS's rim
  include the hull's overshoot, ground that never burns (the flown
  area is 0.83 of FEDS's, E110).
- *Why is the signed FEDS table above the flown state's own?* The
  flown state knows where the flown edge is; FEDS knows where the
  fire has been detected since. Two different pieces of knowledge,
  and at one night ahead the second is worth at least as much. It
  is not above (b): the flown state with its own yesterday's share
  is the best per fire (+0.042 over (a) against +0.015).
- *Where it fails.* On seven fires (d) is below zero, among them
  2020_61173 (68 forecasts, −0.146) and 2021_57966 (33, −0.029)
  where (b) is clearly positive. On those the flights do not follow
  FEDS inward at the rate the table learned. Which fires, and why,
  is question 2.

**Questions this raises, and what would answer them.**

1. *The spread model against the flights.* A model started at
   FEDS's edge holds every cell inside it as burned. Scored on the
   flown edge it would say 1 where the table says 0.07 to 0.18. So
   the standing reports cannot be re-scored against the flights as
   they are. Two honest designs: (i) scenarios whose observed state
   is the flown perimeter (the model starts from, and is corrected
   by, the flights), scored on flown growth; (ii) the amount alone,
   which carries across records (E110), from the standing reports.
   (i) is model runs on about 25 fires at five seeds and a scenario
   build; proposed, not registered.
2. *The fires where the lead fails.* Is it fires with long gaps
   between detections and flights, or fires whose FEDS outline
   overshoots most (flown/FEDS area low)? Per-fire: (d) minus (a)
   against the fire's area ratio and its share of growth inside
   FEDS. 29 fires; a rank correlation with a second sample from the
   2016–2019 fires.
3. *Both states together.* If the two carry different knowledge, a
   table keyed on distance from the flown edge and on whether FEDS
   already holds the cell should beat both (a) and (d). This is the
   no-model form of "assimilate both records", and the reference
   any flown-truth model run would have to beat.

**What this means.**

- For an operational reader: the satellite outline tonight is a
  usable forecast of tomorrow night's flown perimeter, if read as
  "the flights will move into this", not as "the fire is here".
- For this campaign: place results scored on FEDS at short range
  (E85 to E107) stand as results about FEDS's edge. They do not
  transfer to the flown edge by re-scoring; the amount results do
  (E110).
- The reference for any flown-truth experiment is now set: one
  target (flown growth over cells not yet flown), and two no-model
  tables to beat, +0.085 from the flown state and +0.086 from the
  satellite state.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). Scaduto, Chen
and Jin 2020: interpolated satellite perimeters against infrared
flights, 61 % of pixels dated to the same day and a further 25 %
within one day; R² of daily area 0.70, rising to 0.83 over a
two-day window, which is the same lead seen from the other side.
Liu and co-authors 2024 (GOFER; relayed, not re-read): area change
against infrared flights r 0.86. Neither uses one record to
forecast the other. The published spread models in the file are
scored against one satellite record each. Ours: FEDS's state
forecasts the flown edge one night ahead at Brier skill +0.074 over
"no growth", the flown state's own table +0.049.

**Disclosures.** Skill over "no growth" is unstable on fires that
barely grow (2021_65251 at −3.6 to −4.2 in every arm, 2020_65422
and 2021_78453 below −0.3 in several); the medians and counts do
not depend on them. The tables are counted on filed perimeters of
mixed methods and scored on infrared flights. The signed table has
121 rows with no fallback; its deepest row is a clamp (0.038) and
holds every cell further than 5 km inside FEDS's mask. Three
consecutive flown nights select busy stretches. One reading of
FEDS. The table printed above is from the training fires. The
in-sample numbers were read before the plan was written and are in
it. One run.

**Provenance.** Run at `1b1ff16`; 15 seconds.
