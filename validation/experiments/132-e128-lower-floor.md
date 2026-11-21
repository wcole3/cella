# E128 — a lower floor again on the spread probability's prior · POSITIVE (gate passes at three leads of three; two predictions of six failed) — with the floor of a member's spread probability at 0.002 instead of 0.02 the model's map as issued gains +0.050, +0.080, +0.079 on 44 unseen FEDS fires (above on 41 to 44), the table reading the map does not lose, and the ensemble's total forecast moves closer to the truth. A settings change; no library change

_Round 9 (2026-11-21) · 470 scan runs (47 training fires × two arms × five seeds), 220 on the fires of 2020–2021, 25 on the pack at 120 m · no library change (prior files `priors/p0_floor_0005.json`, `priors/p0_floor_0002.json`) · runner `exp_r9_e128.py` · results `exp128_p0_floor_*_scores.json` · plan TEST_PLAN v3.65, v3.66 · ticket DS-063_

**In short.** Each simulated fire has a spread probability that the
filter is allowed to choose within a range. At the end of a fire
half of the simulated fires were sitting at the bottom of that
range: they wanted to spread more slowly than they were allowed
to. With the bottom of the range ten times lower, the model's
forecast map improves on every training fire and on 41 to 44 of 44
fires it had not seen, and it no longer forecasts growth in quiet
periods at twice the rate that happens. Nothing in the library
changes; it is one number in a settings file.

**Question.** Does the model's map improve when the spread
probability's prior reaches lower?

**What was found first** (no model run). In the standing runs 0.32
of a fire's final members are within a tenth of the floor (0.02)
and 0.47 within a quarter, on the training fires; 0.35 and 0.51 on
the fires of 2020–2021. The ensemble's total forecast was right
(1.07 to 1.24 of the truth) while its median forecast in a quiet
window was 40 to 110 cells.

**Design.** `f005`: floor 0.005. `f002`: floor 0.002. Ceiling 0.6,
log-uniform, everything else E94's settings. The scan promotes the
arm with the larger mean change in the map as issued. Gate (E123's):
on the fires of 2020–2021 the map as issued gains +0.02 at the
median and is above the standing runs on 60 % of fires at two leads
or more, and the model table is no more than 0.003 lower at any
lead.

**Result.** Arm minus the standing runs, fire by fire: median,
fires above; \* clears the bar.

| Sample | Arm | Read as | 1 day | 2 days | 3 days |
|---|---|---|---|---|---|
| Scan, 47 training fires | f005 | map as issued | +0.0455, 47 of 47 \* | +0.0481, 47 of 47 \* | +0.0414, 46 of 47 \* |
| Scan | f002 | map as issued | +0.0627, 47 of 47 \* | +0.0632, 47 of 47 \* | +0.0573, 47 of 47 \* |
| Scan | f005 | model table | −0.0000, 22 of 45 | −0.0004, 17 of 42 | +0.0002, 22 of 40 |
| Scan | f002 | model table | −0.0000, 20 of 45 | −0.0001, 21 of 42 | +0.0009, 25 of 40 |
| **Fires of 2020–2021** | **f002** (promoted) | **map as issued** | **+0.0500**, 44 of 44 \* | **+0.0796**, 43 of 44 \* | **+0.0793**, 41 of 44 \* |
| Fires of 2020–2021 | f002 | model table | +0.0002, 22 of 39 | +0.0005, 23 of 38 | +0.0026, 25 of 37 |

**The gate:** the map as issued clears the bar at three leads of
three and the model table is not lower at any. **Passes.**

Levels on the fires of 2020–2021, median over fires, and the amount
(all windows pooled):

| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Sum of expected growth / sum of true growth | Median expected growth in a quiet window, cells | Expected count against true gain (rank correlation) |
|---|---|---|---|---|---|---|
| Standing | −0.165, −0.300, −0.295 | 0.434, 0.333, 0.273 | 0.386, 0.381, 0.409 | 1.08, 1.24, 1.18 | 40, 76, 104 | +0.649, +0.637, +0.619 |
| Floor 0.002 | −0.101, −0.189, −0.194 | 0.461, 0.367, 0.310 | 0.406, 0.423, 0.461 | 0.96, 1.10, 1.06 | 19, 41, 57 | +0.654, +0.648, +0.624 |

Where the final members sit:

| Runs | Sample | Median p0 | Within a tenth of the floor | Within a quarter | Fires with over half within a quarter |
|---|---|---|---|---|---|
| Standing (0.02) | scan | 0.026 | 0.32 | 0.47 | 22 of 47 |
| f005 | scan | 0.008 | 0.23 | 0.34 | 11 of 47 |
| f002 | scan | 0.004 | 0.18 | 0.27 | 7 of 47 |
| Standing | 2020–2021 | 0.025 | 0.35 | 0.51 | 24 of 44 |
| f002 | 2020–2021 | 0.004 | 0.18 | 0.27 | 2 of 44 |

**The pack, 120 m (five fires; not a gate).** Floor 0.002 against
the standing runs: the map as issued +0.062, +0.043, +0.035 (above
on five fires of five at every lead); the model table +0.0004,
+0.0001, +0.0002 (three or four of five). Levels: the map as issued
+0.057, +0.124, +0.196 standing, +0.100, +0.183, +0.246 with the
lower floor; burned cells given exactly zero 0.165, 0.082, 0.053 to
0.189, 0.109, 0.082. The pack agrees with the FEDS fires here,
which it did not for the daily shock (E124, E129).

**Predictions, scored.** Written before the runs.

| # | Prediction | Outcome |
|---|---|---|
| 1 | In the scan the share of final members within a quarter of the floor is under 0.30 in both arms | **failed** for `f005` (0.34); 0.27 for `f002` |
| 2 | The map as issued rises at every lead in the scan for `f005` | held: 46–47 fires of 47 |
| 3 | `f002` is within 0.01 of `f005` at every lead | **failed**: ahead by 0.015 to 0.017 |
| 4 | The model table moves by less than 0.003 either way at every lead on the test fires | held: +0.0002, +0.0005, +0.0026 |
| 5 | The share of burned cells given exactly zero rises | held: 0.43, 0.33, 0.27 to 0.46, 0.37, 0.31 |
| 6 | The gate passes | held |

**Why.**

- *Why it works.* Half of all windows are quiet. A member at the
  old floor still gave a lit cell about one chance in five a day
  of lighting each neighbour, so a quiet fire's forecast kept
  growing. With a lower floor the members that fit a quiet fire
  can be quiet: the median forecast in a quiet window halves and
  the forecast in a growing window barely moves (median 343
  against 384 cells at one day; the truth is 290).
- *Why this is not E90's under-forecasting.* E90 lowered the floor
  before members were weighed on the amount, and the gain was
  less fire everywhere (growth ratio 0.54). Here members are
  weighed on the amount (E92): the total goes from 1.08 to 1.24 of
  the truth to 0.96 to 1.10, towards one, not through it.
- *Why prediction 3 failed.* I took 0.005 to be low enough. A
  quarter of the members are still within a quarter of a floor of
  0.002: the members of a quiet fire want a rate near zero, and a
  log-uniform prior always has a floor. The containment genes,
  which can switch a member off, do not do this job alone.
- *Why the zeros rise.* Quieter members reach less far. This is
  the cost, and it is the error the daily shock and the weather
  rate act on.

**Questions this raises, and what would answer them.**

1. *Is there a floor below which it stops?* 0.0005 and a point
   mass at zero (a member that does not spread until reweighed),
   on the training fires.
2. *Does it add to the weather rate and the shock?* Both of those
   were run on the 0.02 floor. The shock acts on the same error
   from the other side (it lets a member be quiet on a day); the
   three together is one arm.
3. *Is the floor the reason the model over-forecasts flown fires?*
   The second record's 76 fires.

**What this means for the model.** Proposed to the operator: the
standing prior's floor moves from 0.02 to 0.002 (the default gene
list in the example; no change to `cella_lib/src`). The standing
runs would be rerun on it before anything else is compared against
them.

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
fires, −0.17 to −0.30 standing, −0.10 to −0.19 with the lower
floor; a table reading the map, +0.004 to +0.006 over a distance
table either way.

**Disclosures.** The floor shares on the fires of 2020–2021 were
read before the plan was written (members' genes, not scores). The
amount columns were computed after scoring. The scan's fires are
the ones the standing settings were chosen on. Binary `f598e05`
(the speculative switches present and off). The reach pilot named
in v3.65 was not run (v3.66 dropped it for E129).

**Provenance.** Scan 470 runs in 43 min, test fires 220 in 24 min,
two workers. Pre-registration `f598e05`; the pack run `84da7fb`.
