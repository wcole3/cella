# E131 — the prior's floor at 0.0005 on unseen fires · POSITIVE (gate passes at three leads of three; four predictions of four held) — with the floor of a member's spread probability at 0.0005 the model's map as issued gains +0.065, +0.098, +0.102 over the standing runs on 44 unseen FEDS fires (above on 42 to 44), +0.011 to +0.015 over the floor at 0.002 on 34 to 39 of them, with the total forecast at 0.91 to 1.05 of the truth and the table reading the map unchanged. A settings change; no library change

_Round 9 (2026-11-21) · 220 runs on the fires of 2020–2021 · no library change (prior file `priors/p0_floor_00005.json`) · runner `exp_r9_e131.py` · results `exp131_p0_floor_test_scores.json` · plan TEST_PLAN v3.68 · ticket DS-063_

**In short.** E128 and E130 lowered the smallest spread probability
a simulated fire may choose, first tenfold and then fourfold again,
and the model's forecast map improved each time on the training
fires. Here the lowest value is tested on fires it was not chosen
on. It passes, and it is better than the first lowering on about
four fires in five. This is the floor we propose as the default.

**Question.** Does the floor at 0.0005 hold on unseen fires, and is
it better there than 0.002?

**Result, the fires of 2020–2021.** Arm minus the standing runs,
fire by fire: median, fires above; \* clears the bar.

| Floor | Read as | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| 0.002 (E128) | map as issued | +0.0500, 44 of 44 \* | +0.0796, 43 of 44 \* | +0.0793, 41 of 44 \* |
| **0.0005** | **map as issued** | **+0.0645**, 42 of 44 \* | **+0.0975**, 44 of 44 \* | **+0.1015**, 42 of 44 \* |
| 0.002 | model table | +0.0002, 22 of 39 | +0.0005, 23 of 38 | +0.0026, 25 of 37 |
| 0.0005 | model table | +0.0001, 21 of 39 | +0.0004, 22 of 38 | +0.0008, 22 of 37 |
| 0.0005 minus 0.002 | map as issued | +0.0107, 39 of 44 | +0.0151, 35 of 44 | +0.0135, 34 of 44 |
| 0.0005 minus 0.002 | model table | −0.0005, 15 of 39 | −0.0005, 17 of 38 | −0.0001, 17 of 37 |

**The gate** (E128's): the map as issued clears the bar at three
leads of three and the model table is not lower at any.
**Passes.**

| Floor | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Final members within a quarter of the floor | Sum of expected growth / sum of true growth | Median expected growth in a quiet window, cells |
|---|---|---|---|---|---|---|
| 0.02 (standing) | −0.165, −0.300, −0.295 | 0.434, 0.333, 0.273 | 0.386, 0.381, 0.409 | 0.51 | 1.08, 1.24, 1.18 | 40, 76, 104 |
| 0.002 | −0.101, −0.189, −0.194 | 0.461, 0.367, 0.310 | 0.406, 0.423, 0.461 | 0.27 | 0.96, 1.10, 1.06 | 19, 41, 57 |
| 0.0005 | −0.081, −0.170, −0.163 | 0.467, 0.386, 0.324 | 0.406, 0.442, 0.476 | 0.18 | 0.91, 1.05, 1.02 | 16, 33, 46 |

**Predictions, scored.** Written before the run.

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | held |
| 2 | The map as issued is above 0.002 fire by fire on at least 60 % of fires at every lead | held: 39, 35, 34 of 44 |
| 3 | The total forecast is between 0.88 and 1.10 of the truth at every lead | held: 0.91, 1.05, 1.02 |
| 4 | The share of burned cells given exactly zero is above 0.002's at every lead | held: by 0.006 to 0.019 |

**Why.** As in E128 and E130: members of a quiet fire wanted a
rate below the floor. The step over 0.002 is smaller here (+0.011
to +0.015) than on the training fires (+0.027): the gain is
flattening on unseen fires, and 0.18 of final members are still
within a quarter of the floor. The model's map is still below "no
growth" at the median (−0.08 to −0.17). The floor is one of the
map's errors; the daily shock (E124, E129) and the weather rate
(E122, E125) act on others and were measured on the 0.02 floor.

**Questions this raises, and what would answer them.**

1. *What do the weather rate and the shock add on this floor?*
   The standing runs rerun at 0.0005, then each switch on top. The
   shock lets a member be quiet for a day; the floor lets it be
   quiet for good; they may overlap.
2. *Does the pack agree at 0.0005?* It did at 0.002 (E128); 25
   runs.
3. *The end of the series:* a point mass at zero in the prior.

**What this means for the model.** Proposed to the operator: the
default floor of `model.p0` in the example's gene list moves from
0.02 to 0.0005, and the standing runs are rerun on it. No change
to `cella_lib/src`.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
simulator in the file reports a probability score of its own map
(ELMFIRE, Cell2Fire: perimeter overlap on single fires; the pack's
PyTorchFire: Jaccard 0.408 to 0.525; the neural automaton of
Zhenirovskyy and co-authors 2026: 20-day mean IoU 0.52 to 0.74 on
the pack's masks). Learned next-day models report ranking scores
(Next Day Wildfire Spread: PR-AUC 28.4 against persistence 11.5;
WildfireSpreadTS: best average precision 0.372). Ours here: Brier
skill of the model's own map against "no growth" on 44 unseen
fires, −0.17 to −0.30 with the floor at 0.02, −0.08 to −0.17 at
0.0005.

**Disclosures.** The pack was not run at this floor. Tables come
from E130's scan runs. The same 44 fires have served as the test
sample for E128 and for the round's other gates. The amount columns
and the paired comparison on the table were computed after scoring.
Binary `165c46c` (the speculative switches reverted).

**Provenance.** 220 runs in 23 min, two workers. Pre-registration
`165c46c`.
