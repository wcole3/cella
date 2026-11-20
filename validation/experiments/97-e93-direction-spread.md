# E93 — members that disagree about direction · the gate FAILS on what matters — with a free wind rotation and a wind strong enough to shape the fire, the model's raw map is the best it has been (+0.05, +0.07, +0.09 at one, two and three days on unseen fires; above "no growth" on 32 to 37 of 44), and it tells a table nothing more about place than before (+0.005 at three days against the default's +0.008): the spread is hedging

_Round 9 (2026-11-20) · scan: 141 model runs (47 pre-fire FEDS fires of 2017–2019 × three settings, seed 0) · confirmation: 480 runs (96 scenarios × seeds 0–4), on the 44 fires of 2020–2021 against E88 (default) and E90 (prior floor 0.02) · `feds125_t12`, default forecast mode and weights, 32 members, `SMC_LEAD=3` · no code change: `SMC_WIND_ROT_GENE=180` and a prior with the wind-strength gene to 5 · runner `exp_r9_e93.py`, comparison `diag_r9_e90_confirm.py` · results `exp93_scan/`, `exp90_confirm_rot_floor_w5/`, `exp93_confirm_tables.txt` · pre-registered TEST_PLAN v3.32 · ticket DS-049 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E91 and E92 left a diagnosis: the ensemble's members
differ in how fast they burn and never in which side, so their mean
is a confident ring. The model already has a per-member wind rotation
and a wind-strength gene. With the rotation free over the whole
circle and the strength allowed to 5 (where the wind law gives about
2 downwind and 0.04 upwind), members push in different directions.
The raw map then scores +0.054, +0.071 and +0.093 at one, two and
three days on the 44 unseen fires, above "no growth" on 32, 33 and
37 of them: the first version of the model whose own odds beat doing
nothing on most fires at every lead. Two things keep that from being
the result it looks like. The model now forecasts 0.46 of the
observed growth, so part of the gain is again saying less. And the
test of whether the members' directions *know* anything fails: read
by a table, the map adds +0.0051 to distance at three days, where
the default added +0.0076 and the gate asked for +0.0126. Members
pointing different ways hedge the map. They do not find the way the
fire goes. The lookup table hedges better, at +0.15, for nothing.

**Question.** If the members push in different directions, is their
mean a better probability?

**What we ran.** Default weights (overlap of the whole map), with:
the rotation gene free over ±180°; the same with the prior floor on
the spread probability at 0.02; the same with the wind-strength gene
allowed to 5 (default 1.5).

**Result, the scan (47 training fires, seed 0, one observation
ahead).**

| Setting | Median Brier skill of the raw map (quartiles) | Fires above zero | Above the default on | Above the floor arm on | Growth the map expects / observed | Growth of the consensus mask / observed |
|---|---|---|---|---|---|---|
| Default (E88) | −0.214 (−0.429 to −0.107) | 3 | | | 1.23 | 1.10 |
| Prior floor 0.02 (E90) | +0.021 (−0.014 to +0.077) | 30 | 47 of 47 | | 0.70 | 0.45 |
| Rotation ±180° | −0.201 (−0.390 to −0.115) | 3 | 27 of 47 | 0 of 47 | 1.33 | 1.16 |
| Rotation, floor 0.02 | +0.020 (−0.025 to +0.076) | 29 | 47 of 47 | 20 of 47 | 0.72 | 0.48 |
| Rotation, floor 0.02, wind strength to 5 | +0.054 (+0.019 to +0.096) | 39 | 47 of 47 | 39 of 47 | 0.59 | 0.32 |

At the default wind strength the rotation does nothing: the wind
does not shape the fire enough for its direction to matter. With the
strength to 5 the filter uses it (members' mean strength 2.2 to 3.2
on the first fires in the log).

**Result, the confirmation (44 unseen fires, seeds 0–4).** Rotation,
floor 0.02, wind strength to 5:

| Score | Lead | Default (E88) | Floor 0.02 (E90) | Rotation + strong wind | Fires where it beats the default |
|---|---|---|---|---|---|
| Brier skill of the raw map (fires above zero) | 1 | −0.283 (7) | +0.023 (28) | +0.054 (32) | 44 of 44 |
| | 2 | −0.331 (6) | +0.044 (25) | +0.071 (33) | 44 of 44 |
| | 3 | −0.344 (9) | +0.055 (30) | +0.093 (37) | 43 of 44 |
| Gain of distance × the model's probability over distance | 1 / 2 / 3 | +0.0039 / +0.0081 / +0.0076 | +0.0053 / +0.0062 / +0.0060 | +0.0053 / +0.0077 / +0.0051 | 25 / 20 / 19 of 44 |
| The model's probability, recalibrated by a table | 3 | +0.149 | | +0.132 | 10 of 44 |
| Tolerant F1 (375 m), consensus mask | 1 | 0.443 | 0.413 | 0.388 | 10 of 44 |
| Strict IoU on new fire, consensus mask | 1 | 0.154 | 0.121 | 0.120 | 4 of 44 |
| Cumulative IoU, consensus mask | 1 | 0.893 | 0.912 | 0.914 | 43 of 44 |
| Forecast growth / observed, consensus mask | 1 | 1.19 | 0.54 | 0.46 | |

The gate, at three observations ahead:

| Count | Asked | Got | |
|---|---|---|---|
| What the map adds to distance when read by a table | at least +0.0126 (0.005 above the default) | +0.0051 | fails |
| Raw map's median skill | not below the floor arm's +0.055 | +0.093 | passes |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | At the default wind strength the rotation changes the raw map's median by less than 0.05 | held: +0.013 and −0.001 |
| 2 | With strength to 5 the raw map beats the floor arm's on at least 60 % of training fires | held: 39 of 47 |
| 3 | The gate fails on the first count: directions hedge without knowing | held |

**What every version of the ensemble tells a table.** The gain of
distance × the model's probability over distance, 44 unseen fires:

| Ensemble | One day | Two days | Three days | Raw map, three days | Growth / observed |
|---|---|---|---|---|---|
| Default (E88) | +0.0039 | +0.0081 | +0.0076 | −0.344 | 1.19 |
| Prior floor 0.02 (E90) | +0.0053 | +0.0062 | +0.0060 | +0.055 | 0.54 |
| Growth-overlap weights (E91) | +0.0033 | +0.0026 | +0.0016 | −0.629 | 1.65 |
| Amount weights (E92) | +0.0068 | +0.0070 | +0.0064 | −0.295 | 1.16 |
| Rotation + strong wind (E93) | +0.0053 | +0.0077 | +0.0051 | +0.093 | 0.46 |

The raw map swings from −0.63 to +0.09 across the five. What a table
can get from it stays between +0.002 and +0.008. How the ensemble is
weighted, how fast it may burn and which way its members point change
what the model *says*. They do not change what it *knows* about
place, which is small and fixed.

**The driver change, considered and not recommended.** DS-049 also
asked for a design in which each member lights only a random share of
the moving edge (a change to the wildfire driver in the library).
After this result the case for it is weak: it would be a second way
of making members disagree about direction at random, and E93 shows
random disagreement buys calibration that a table already gives, and
no knowledge. It is not proposed. What would be worth a driver change
is a way for members to disagree about direction *for a reason*: one
that the day's observation can confirm or refute cell by cell along
the edge (per-stretch state carried from day to day). E84 says
yesterday's run of a stretch is weak evidence of today's, so even
that has a low ceiling at this grain.

**Questions this raises, and what would answer them.**

1. *Is +0.005 all the model will ever add?* On FEDS perimeters at
   125 m, across five ensemble designs, yes. On the pack's 30 m masks
   it added +0.03 (E76), and the two-records audit says FEDS's daily
   growth is itself a blunt truth. The remaining test of the model is
   at the grain it was built for, against a truth that resolves
   sides: the pack at 30 m with the amount weights and the lower
   floor, three days ahead (DS-048), and a sharper truth for some
   2020–2021 fires (DS-047).
2. *Is the best issued forecast now a blend?* The table is at +0.154
   at three days and the table reading the default model's map at
   +0.168. That second number is the campaign's best forecast on
   unseen fires. Whether +0.014 is worth running a model for is a
   question about use, not about fire.

**What this means.**

- The model can be made to issue odds that beat "no growth" on most
  unseen fires: slow prior, free rotation, strong wind. That mode
  under-forecasts growth by half and makes worse masks. It is
  available (`SMC_WIND_ROT_GENE=180`,
  `SMC_PRIOR=priors/p0_floor_002_wind5.json`) and is not the default.
- No change to the ensemble has raised what the model knows about
  where fire goes. The work on the filter (E90 to E93) is finished
  for now: it found the amount fix (E92) and the limit.
- The forecast to beat on unseen fires is still the lookup table,
  and the best forecast is the table reading the model.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). PROPAGATOR
builds its burn probability from an ensemble whose members differ in
random spread, and is scored by cutting it at 0.5; no published
ensemble fire model we hold is scored as a probability against
persistence or a distance rule, so there is no published number for
how much of an ensemble's spread is knowledge and how much is
hedging. FireGraphNet's lift over a ring-distance null (1.9 times,
PR-AUC, 12 hours) remains the only published gain over distance we
hold; ours, table reading the model over table, is 1.09 times at
three days on Brier skill (+0.168 over +0.154).

**Disclosures.** E92's scan was seen before this was registered. The
plan had no stop rule. The "what every version tells a table"
collection gathers five confirmations run under five plans and is for
orientation; each row's own write-up has its gate. The wind strength
to 5 was chosen from the wind law's arithmetic before any run and not
varied. These are the 125 m FEDS scenarios, gridMET daily wind.

**Provenance.** No code change; scan with binary `0bd58ff`,
confirmation with binary `450365d` (each a clean HEAD at its batch
start); 141 runs in 13 minutes and 480 in 48, 2 workers.
