# E118 — the pack's scenarios with FEDS as the truth · POSITIVE (gate passes; one prediction of four failed) — keep the pack's fuel, wind and grid and change only the truth to FEDS's record of the same fire, and the model's addition over a distance table at three days falls from a median +0.033 to +0.001 (lower on Bear, Buck, Ferguson and Pier; not on Brattain), level with what the model adds on FEDS's own scenarios of those fires (+0.004). The model's larger addition on the pack was a property of the pack's masks

_Round 9 (2026-11-20) · model: variant `pack120_feds` (the pack's five pre-fire fires at 120 m with the truth replaced by FEDS's record read at each cell centre), seeds 0–4, 32 members, three observations ahead, amount weights: 25 runs, none failed · E105's pipeline, tables and fits from the 47 pre-fire FEDS fires of 2017–2019 · three columns per fire: the pack's truth (E95's runs), FEDS's truth on the pack's scenario (these runs), FEDS's own scenario of the fire (`feds125_t12`, the standing runs) · runner `exp_r9_e118.py` · results `exp118_pack_feds_truth/`, `exp118_pack_feds_truth_scores.json` and its `.log` · pre-registered TEST_PLAN v3.58 · ticket DS-047 · terms: [GLOSSARY.md](GLOSSARY.md) · \* holdout fires_

**In short.** Since E94 the model has looked much more useful on
the six-fire pack than on a hundred other fires, and we could not
say why: the pack's fires differ from the others in their truth,
fuel map, wind and grid all at once. This run changes one thing.
The pack's own scenarios, with the pack's masks swapped for the
satellite record of the same fires. The model's advantage goes on
four fires of five and lands where it is on the hundred fires. The
pack's masks are detections interpolated into a smooth surface
(E108); a spreading model fits a smooth surface. The pack told us
about interpolated masks.

**Question.** Is the model's larger addition on the pack the
perimeters?

**Result.** Gain over the distance table. Each cell: the pack's
truth / FEDS's truth on the pack's scenario / FEDS's own scenario.

The model's table:

| Fire | 1 day | 2 days | 3 days |
|---|---|---|---|
| Bear | +0.032 / −0.008 / +0.002 | +0.036 / −0.010 / +0.002 | +0.033 / **−0.013** / +0.002 |
| Brattain | +0.017 / +0.018 / +0.017 | +0.014 / +0.019 / +0.020 | +0.016 / **+0.026** / +0.028 |
| Buck | +0.068 / +0.005 / +0.009 | +0.106 / +0.011 / +0.015 | +0.101 / **+0.008** / +0.014 |
| Ferguson\* | +0.007 / +0.006 / +0.005 | +0.005 / +0.004 / +0.006 | +0.004 / **+0.001** / +0.004 |
| Pier\* | +0.028 / −0.007 / −0.002 | +0.034 / −0.007 / −0.003 | +0.033 / **−0.015** / −0.013 |
| median | +0.028 / +0.005 / +0.005 | +0.034 / +0.004 / +0.006 | +0.033 / **+0.001** / +0.004 |

The no-model forecasts and the distance table, three days:

| Fire | Amount forecast | Yesterday's share | Mean of the two | The model's rank under the mean | Distance table's own skill |
|---|---|---|---|---|---|
| Bear | −0.047 / +0.004 / −0.006 | +0.046 / +0.016 / +0.003 | +0.008 / +0.015 / +0.002 | +0.004 / +0.009 / +0.002 | +0.248 / +0.297 / +0.109 |
| Brattain | +0.022 / +0.029 / +0.038 | +0.007 / +0.016 / +0.016 | +0.017 / +0.025 / +0.030 | +0.018 / +0.026 / +0.031 | +0.218 / +0.213 / +0.211 |
| Buck | +0.119 / −0.022 / +0.008 | +0.100 / +0.005 / +0.023 | +0.120 / −0.002 / +0.024 | +0.120 / −0.003 / +0.024 | −0.066 / +0.174 / +0.147 |
| Ferguson\* | −0.007 / −0.008 / −0.004 | −0.002 / +0.001 / +0.003 | −0.002 / −0.001 / +0.002 | +0.001 / +0.001 / +0.003 | +0.366 / +0.324 / +0.318 |
| Pier\* | +0.016 / +0.003 / +0.019 | +0.028 / −0.005 / +0.002 | +0.026 / +0.002 / +0.014 | +0.028 / −0.001 / +0.012 | +0.305 / +0.234 / +0.238 |
| median | +0.016 / +0.003 / +0.008 | +0.028 / +0.005 / +0.003 | +0.017 / +0.002 / +0.014 | +0.018 / +0.001 / +0.012 | |

Forecasts at three days: 9, 16, 24, 24, 25 on the pack's scenario
with either truth; 50, 22, 34, 51, 46 on FEDS's own.

The two truths themselves (no model, before the plan): at the last
observation FEDS holds 1.34, 1.05, 1.17, 1.15, 1.10 times the
pack's cells; overlap 0.74, 0.82, 0.80, 0.87, 0.87; daily growth
rank correlation +0.61, +0.87, +0.69, +0.82, +0.93.

The gate, three days (the model's gain lower with FEDS's truth on
four fires of five, and within 0.01 of FEDS's own scenario on
three): lower on four (Bear, Buck, Ferguson, Pier), within 0.01 on
four (Brattain, Buck, Ferguson, Pier). **Passes.**

**Predictions, scored.** Written before any run.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The model's gain is lower with FEDS's truth on four fires of five | held: all but Brattain |
| 2 | Its median with FEDS's truth at three days is under +0.015 | held: +0.001 |
| 3 | Yesterday's share gains less with FEDS's truth at one day on four fires of five | **failed**: three (Bear +0.060 to +0.014, Buck +0.111 to −0.002, Pier +0.042 to +0.000; Brattain and Ferguson gain more) |
| 4 | With FEDS's truth the no-model mean is within 0.005 of the model's table or above it on four fires of five at three days | held: four (not Buck, 0.010 below) |

**Why.**

- *The truth carries it.* Same fuel, same wind, same grid, same
  settings; only the masks change, and on Bear and Pier the model's
  table goes from +0.033 to below the distance table. On those two
  the distance table's own skill moves in opposite directions (up
  on Bear, down on Pier), so this is not a better-fitting reference
  eating the gain.
- *Buck is partly the reference.* On the pack's truth the FEDS-fire
  distance table is worse than "no growth" on Buck (−0.066), and
  everything gains about +0.1 over it, model and no-model alike. On
  FEDS's truth it is +0.174 and nothing gains much. Buck's large
  numbers since E94 were mostly a distance table that did not fit
  the pack's Buck.
- *Brattain does not move.* Its two truths are the closest in size
  (1.05) and its gain is the same in all three columns, about
  +0.02. Whatever the model has on Brattain, it has on any record
  of it. E94's note had Brattain and Ferguson as the fires where the
  gain "stays"; Ferguson's is too small to tell (+0.004 or less
  everywhere).
- *What in the pack's masks?* They are a surface interpolated
  between detections inside a known final perimeter (Scaduto and
  co-authors 2020, per the FEDS paper). Each day's growth is then a
  band between two contours of that surface: contiguous, of even
  depth, never jumping. That is what a cellular model produces.
  FEDS's hull grows in lobes where detections appear. Yesterday's
  share falling on three fires says the same from the no-model
  side, though not on four as predicted.

**Questions this raises, and what would answer them.**

1. *Which record is right about Bear and Pier?* E111: on Bear the
   pack and FEDS match the flights equally well in overlap. The
   test of *growth shape* is the flown record: are a night's flown
   additions bands of even depth (as the pack draws them) or lobes
   (as FEDS does)? Measure: the spread of depth across the edge's
   length for a night's growth, in the pack, FEDS and the flights
   on North Complex's box. One fire with all three; Pier, Buck and
   Ferguson have the filed record.
2. *Brattain.* The one fire where the model adds on every record.
   What is different: a wind-driven run early on (Slater–Devil
   complex)? The model's gain by day against the wind speed of the
   day would say. Stored reports; no run.
3. *The ERA5-against-gridMET wind swap* is no longer the first
   thing to try: with the pack's ERA5 wind and FEDS's truth the
   model does no better than with gridMET wind on FEDS's own
   scenario (median +0.001 against +0.004).

**What this means.**

- The pack is not evidence that the model adds +0.03 where data are
  good. Its masks suit a spreading model. The campaign's reference
  for what the model adds is the FEDS fires (+0.002 to +0.006) and
  the flown fires (+0.014 to +0.018, E114).
- Round 9's question 1a ("why the model adds more on the pack than
  on the hundred") is answered for four fires of five: the
  perimeters.
- Results that used the pack as the high-quality case (E76, E94 to
  E107 on the pack) should be read as results about interpolated
  masks. Bear in particular: slow days (E111) on a smooth surface.

**Published results beside ours.** The pack's own authors and one
neural model are scored on these masks; both in sample, a different
score (`validation/external_benchmarks.json`). PyTorchFire's best
calibrated run reaches a Jaccard index of 0.408 on Bear and 0.525
on Pier; the neural cellular automaton of Zhenirovskyy and
co-authors 2026 a 20-day mean IoU of 0.74 on Bear, 0.69 on Pier and
Brattain, 0.61 on Buck, 0.52 on Ferguson. Neither is scored on a
second record of the same fires. Ours: the model's addition over a
distance table at three days is +0.033 on Bear and Pier scored on
the pack's masks and −0.013 and −0.015 scored on FEDS. Any model
fitted to the pack's masks is open to the same question.

**Disclosures.** Five fires, two of them the holdout pair; an
existence check, as every pack result. The tables are counted on
FEDS fires, so the FEDS-truth column is on home ground. FEDS at
125 m is read at 120 m cell centres; 0 to 33 % of a pack box lies
outside FEDS's own grid and is unburned there by construction. A
pack ignition cell FEDS does not hold takes the fuel of the nearest
cell that has one. The comparison of the two truths was read
before the plan and is in it. The pack-truth and own-scenario
columns are earlier runs (E95, E92), re-read through the same
pipeline. Five seeds.

**Provenance.** Binary `cc8c2eb` (clean HEAD at batch start); 25
runs in 98 seconds on two workers.
