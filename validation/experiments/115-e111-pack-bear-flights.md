# E111 — the pack's Bear against North Complex's infrared flights · ANSWERED (four predictions of five failed) — the pack's masks of Bear are no worse a record than FEDS: on the 15 days every experiment uses they overlap the flown perimeters 0.74 on growing nights against FEDS's 0.71. But on those days neither satellite record agrees with the flights on which nights the fire grew (rank correlation −0.07 and −0.21 over 7 pairs of nights), and after 2 September the pack stops at 51 km² while the flights map 236 km² in the same box

_Round 9 (2026-11-20) · one fire; no model, no forecast · the pack's Bear on its own 30 m grid (22 by 19 km), the flights of incident CA-PNF-001308 (Magstadt and co-authors 2026) laid on it, FEDS's North Complex sampled onto it · kept dates: 11 flight nights from 20 August to 2 September 2020, 7 pairs of consecutive nights; dropped dates: 8 nights to 10 September · runner `exp_r9_e111.py` · results `exp111_pack_bear_flights.json` and its `.log` · pre-registered TEST_PLAN v3.51 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Bear is the fire where forecasts built from FEDS-fire
tables fail and only "what each distance row did yesterday" works.
Its masks in the pack come from interpolated satellite detections
and had never been checked against anything. Against the infrared
flights of the same fortnight they hold up as well as FEDS does: the
same overlap, the same excess of area (the flown area is 0.78 of the
pack's and 0.74 of FEDS's), the same early edge. What neither
satellite record shares with the flights here is the night-to-night
amount. On the whole complex over 47 pairs of nights FEDS and the
flights correlate +0.85 (E110); on Bear's box in its first
fortnight, over 7 pairs, −0.21, and the pack −0.07. Seven pairs
cannot carry a correlation, so this is a caution, not a finding.

**Question.** Is the pack's record of Bear's days the fire's?

**Result.** Each record against the flights.

Kept dates (11 flight nights, 8 growing, 7 pairs of consecutive
nights):

| Record | Flown area over the record's | Overlap on growing nights (even-, odd-numbered nights) | Growth rank correlation | Agree on grew or not | Cells on the same night | Record two or more nights early |
|---|---|---|---|---|---|---|
| Pack, mask dated N (expected) | 0.78 | 0.737 (0.717, 0.757) | −0.07 | 86 % | 18 % | 31 % |
| Pack, mask dated N−1 | 0.92 | **0.777** (0.751, 0.802) | −0.07 | 86 % | 43 % | 22 % |
| Pack, mask dated N+1 | 0.67 | 0.689 (0.661, 0.717) | −0.29 | 71 % | 2 % | 80 % |
| FEDS, night step of N+1 | 0.74 | 0.712 (0.695, 0.729) | −0.21 | 86 % | 33 % | 22 % |

Burned area in the box by flight night, km²:

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Flights | 0.7 | 2.3 | 11.2 | 19.9 | 19.9 | 26.6 | 36.7 | 38.8 | 41.2 | 45.7 | 51.0 |
| Pack | 4.7 | 7.6 | 14.5 | 28.4 | 32.8 | 36.3 | 42.8 | 43.9 | 45.0 | 48.3 | 50.2 |
| FEDS | 1.7 | 7.1 | 10.3 | 28.0 | 34.7 | 37.9 | 46.8 | 49.9 | 52.1 | 62.0 | 67.4 |

Dropped dates (3 to 10 September): the flights go from 54 km² to
236 km² in the box on the night of 8 September; FEDS from 73 to
238; the pack from 50.3 to 50.7.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Of the three pack readings the mask dated N overlaps best | **failed**: the mask dated N−1, by 0.04, on even and odd nights alike |
| 2 | FEDS overlaps the flights better than the pack by at least 0.05 | **failed**: the pack is 0.025 above FEDS, on even and odd nights alike |
| 3 | Growth correlation with the flights: pack at least +0.5, FEDS at least +0.7 | **failed**: −0.07 and −0.21 (7 pairs) |
| 4 | Flown area 0.6 to 0.9 of the pack's | held: 0.78 |
| 5 | The pack's growth correlation is lower on the dropped dates | **failed** as worded (+0.31 against −0.07), and empty: the pack does not grow there at all |

**Why.**

- *The pack's masks are an early outline too.* The mask a day older
  fits the flights better than the expected one, as FEDS read half
  a day early did in E110: a satellite outline is ahead of the flown
  edge, so an earlier one fits. The pack's clock (E67, E77) is not
  put in doubt by this: with the expected mask the area ratio is
  0.78, FEDS's own figure.
- *A slow fortnight has little amount to agree on.* The flights map
  1 to 10 km² a night here; one flight shows no change at all. An
  outline that is 250 m or half a day ahead moves a night's few
  square kilometres to the night before. On the whole complex the
  big nights dominate and the records agree.
- *The dropped dates are rightly dropped.* E67 said the pack's masks
  stop while the fire did not. The flights put the number on it:
  236 km² against 51.

**Questions this raises, and what would answer them.**

1. *Why does "yesterday's share by row" work on Bear and class
   tables not?* A guess this experiment makes more specific: the
   pack's masks are an interpolated surface, so each day's burn in
   them is a band shaped like the day before's, and yesterday's row
   shares predict today's almost by construction; while the day's
   amount in a slow fortnight is mostly the record's. Test, no
   model: how alike are consecutive days' shares by distance row in
   the pack, in FEDS and in the flights, on this box and on the
   other pack fires that have a second record (Chimney, Pier, Buck,
   Ferguson)? If the pack is the most self-similar of the three,
   yesterday's share on Bear is partly reading the interpolation.
   Not yet registered.
2. *Bear re-scored on the flights.* Eleven nights is too few for the
   E100 pipeline. The whole North Complex (55 flight nights) is the
   better subject, as one of the 25 test fires of E110's question 1.

**What this means.**

- Bear's masks are not a worse record than FEDS. Nothing here says
  to throw the fire out.
- Results on Bear that turn on *which day was big* rest on 15 days
  in which three records of the fire do not agree on that. They
  should carry less weight than they have (E100 to E107 treat Bear
  as the test of a "running" fire; in these days it advances 1 to
  10 km² a night).
- The explosive run of North Complex (8 September) is outside the
  pack's Bear altogether. A "fire that runs" test needs the complex
  on FEDS or the flights, not the pack's box.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). Scaduto, Chen
and Jin 2020 scored the interpolation method behind the pack's masks
against the same kind of infrared flights on 42 fires: daily area R²
0.70 ± 0.31, rising to 0.83 over a two-day window; 61 % of pixels on
the same day. PyTorchFire's own calibrated runs on these masks reach
the values in the benchmarks file without a comparison of the masks
to another record. Ours on one of its fires: flown area 0.78 of the
pack's; overlap 0.74; cells on the same night 18 % (43 % with the
mask a day older).

**Disclosures.** One fire, 11 nights, 7 pairs: the correlations have
no weight of their own and are given because they were registered.
Checked before the plan, without flight data: the grid's orientation
(the pack's 2 September mask overlaps FEDS 0.735 with row 0 north).
The box is cut from a complex, so fire entering from outside counts
as growth. The scenario file's `origin` is the corner of the pack's
unbuffered bounds, not of the grid; the grid is the buffered box,
as `fetch_feds.py` and `fetch_landfire.py` already document and use
(their placement was checked against the pack's elevation). One
run.

**Provenance.** Run at `20145c8`; 4 seconds.
