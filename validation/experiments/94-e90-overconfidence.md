# E90 — the model's over-confidence, with the knobs it has · POSITIVE for one knob — letting the model's spread probability go lower (prior floor 0.08 → 0.02) lifts its probability map from below "no growth" to just above it on unseen fires (median skill −0.28 → +0.02; better on 44 of 44); spreading the ensemble more makes it worse; the map is still far below the lookup table, and its masks now under-burn

_Round 9 (2026-11-19) · scan: 235 model runs (47 pre-fire FEDS fires of 2017–2019 × five settings, seed 0; the default arm is E88's) · confirmation: 480 runs (96 scenarios × seeds 0–4) with the promoted setting, against E88 on the 44 fires of 2020–2021 · `feds125_t12`, default forecast mode named, 32 members, `SMC_LEAD=3` · runner `exp_r9_e90.py`, full comparison `diag_r9_e90_confirm.py` · results `exp90_scan/`, `exp90_confirm_floor002/`, `exp90_confirm_tables.txt` · pre-registered TEST_PLAN v3.28 · ticket DS-046 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The model's probability map, taken at its word, was
worse than "the fire does nothing" on 37 of 44 unseen fires (E88).
Five existing filter settings were scanned on 47 other fires, judged
for the first time on that score instead of on overlap. Four of them
do nothing or harm: flatter weights, bigger mutations and more fresh
members each make the map *worse* (they spread the ensemble by
adding members that burn too much). One helps a great deal: letting
the spread probability `p0` go down to 0.02, where the prior stopped
at 0.08. With that, the map's median skill on the training fires
goes from −0.21 to +0.02 and is better on all 47. Promoted by the
rule fixed beforehand and run on everything with five seeds, it does
the same on the 44 unseen fires: −0.28 to +0.02, better on 44 of 44,
above "no growth" on 28 where the default was on 7. The model had
been forced to burn fast; allowed to burn slowly, it often chooses
to. Two cautions. The map is still nowhere near the lookup table
(+0.14). And the cure overshoots as a mask: the consensus now
forecasts about half the growth that happens, and its tolerant F1
falls a little.

**Question.** Can the filter's existing settings make the model's map
less wrong?

**What we ran.** One setting changed at a time from the default
(`SMC_BETA=10`, `SMC_SIGMA=0.2`, `SMC_IMMIGRANTS=0.2`, prior on `p0`
0.08 to 0.6). Score per fire: Brier skill of the map as issued over
"no growth", one observation ahead.

**Result, the scan (47 training fires, seed 0).**

| Setting | Median skill (quartiles) | Fires above zero | Above the default on | Median change | Median growth expected / observed |
|---|---|---|---|---|---|
| Default | −0.214 (−0.429 to −0.107) | 3 | | | 1.23 |
| `SMC_BETA=3` (flatter weights) | −0.272 (−0.524 to −0.176) | 3 | 1 of 47 | −0.068 | 1.41 |
| `SMC_BETA=30` (sharper) | −0.185 (−0.357 to −0.102) | 3 | 37 of 47 | +0.037 | 1.21 |
| `SMC_SIGMA=0.5` (bigger mutations) | −0.280 (−0.535 to −0.152) | 2 | 6 of 47 | −0.060 | 1.45 |
| `SMC_IMMIGRANTS=0.5` | −0.311 (−0.576 to −0.168) | 2 | 2 of 47 | −0.109 | 1.50 |
| Prior floor on `p0` 0.02 | +0.021 (−0.014 to +0.077) | 30 | 47 of 47 | +0.267 | 0.70 |

Promotion rule: the best arm, if at least 0.05 above the default's
median. The prior floor is promoted.

**Result, the confirmation (44 unseen fires, seeds 0–4).** Median
Brier skill over "no growth", fires above zero in brackets:

| Forecaster | Lead | Default prior | Floor 0.02 | Fires where the floor is higher | Median change |
|---|---|---|---|---|---|
| The model's map as issued | 1 | −0.283 (7) | +0.023 (28) | 44 of 44 | +0.264 |
| The model's map as issued | 2 | −0.331 (6) | +0.044 (25) | 44 of 44 | +0.314 |
| The model's map as issued | 3 | −0.344 (9) | +0.055 (30) | 44 of 44 | +0.335 |
| Distance table (reference) | 1 | +0.137 (42) | +0.137 (42) | | |
| Distance × the model's probability | 1 | +0.140 (42) | +0.139 (42) | 29 of 44 | +0.0010 |
| The model's probability, recalibrated | 1 | +0.121 (43) | +0.120 (43) | 19 of 44 | −0.0011 |
| Gain of distance × probability over distance | 1 / 2 / 3 | +0.0039 / +0.0081 / +0.0076 | +0.0053 / +0.0062 / +0.0060 | 29 / 20 / 16 of 44 | |

The model's consensus as a 0/1 mask, one observation ahead (median
over fires):

| Score | Default prior | Floor 0.02 | Fires where the floor is higher | Rim ring on yesterday's growth |
|---|---|---|---|---|
| Tolerant F1 (375 m) on new fire | 0.443 | 0.413 | 10 of 44 | 0.425 |
| Strict IoU on new fire | 0.154 | 0.121 | 4 of 44 | 0.167 |
| Cumulative IoU | 0.893 | 0.912 | 43 of 44 | 0.902 |
| Forecast growth / observed | 1.19 | 0.54 | 0 of 44 | 1.00 |

Reading it:

- *As a probability map the change is large and one-sided.* Every
  one of 44 fires improves, at every lead.
- *It changes what the model says, not what it knows.* Read through
  a table, the model adds the same to distance as before (+0.004 to
  +0.008); recalibrated alone it is no better. The floor fixed the
  numbers, not the ranking.
- *As a mask it swaps one fault for the other.* The consensus burned
  1.19 times the observed growth and now burns 0.54 times; cumulative
  IoU rises (less false fire) and tolerant F1 falls (more missed
  fire). On the hundred fires the default model's tolerant F1 (0.44)
  and the no-model rim ring's (0.43) are level, as they were on the
  six.
- *More spread is not the cure for over-confidence here.* The three
  settings that widen the ensemble all raise the expected growth
  (1.41 to 1.50 against 1.23) and lower the skill. The members they
  add come from a prior whose slowest fire is still too fast.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | No arm brings the median raw skill above zero | **failed**: the prior floor does, +0.021 |
| 2 | The lower prior floor is the best arm | held |
| 3 | `SMC_BETA` and `SMC_SIGMA` each move the median by less than 0.05 | **failed** for two of three: beta 3 −0.058, sigma 0.5 −0.066 (beta 30 +0.029) |
| 4 | Nothing is promoted, or only the prior floor is | held |

**Questions this raises, and what would answer them.**

1. *Is 0.02 the right floor, or just a better one?* The scan had two
   values, 0.08 and 0.02, and the growth ratio went from 1.2 to 0.7:
   the answer lies between or beside. A scan of the floor (0.03,
   0.04, 0.05) and of the other end (the ceiling of 0.6 has never
   been questioned) on the training fires, promoted on the raw skill
   with the growth ratio beside. Cheap: 20 minutes an arm. Ticket
   DS-048.
2. *Does it hold on the pack, at 30 m?* The prior is the pack's; at
   30 m and 50 ticks a day `p0` means the same speed. E76's raw map
   was at −1.5 to +0.1 there. Thirty runs. Part of DS-048.
3. *Why can the filter not find the right speed inside the prior?*
   With the floor at 0.08 the filter's members averaged `p0` 0.13 to
   0.15 on the pack (E69's logs), not at the floor. The weights
   reward overlap with the whole burned map, which a little too much
   fire barely dents. A weight on the day's growth would see it. That
   needs a small hook in the library (proposed to the operator on
   DS-046) and is the principled version of this fix.

**What this means.**

- The model's worst fault as a probability forecast, over-burn, is
  mostly a prior that could not go slow enough. One number moves its
  map from clearly worse than doing nothing to about level with it,
  on fires it never saw.
- "About level with doing nothing" is still 0.11 of skill below a
  lookup table of distances. The model is not yet a forecast to
  issue.
- A setting tuned on overlap and a setting tuned on probability pull
  opposite ways. Which score the campaign tunes to is a decision, and
  it is the same decision as which score is primary (see the
  two-records audit).
- The default forecast mode and prior are unchanged (rule 9). The
  floor is available as `SMC_PRIOR=priors/p0_floor_002.json`.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). PROPAGATOR, the
published ensemble cellular automaton, is scored by cutting its burn
probability at 0.5 against the final perimeter (Sørensen); PyTorchFire
calibrates four parameters, its spread probability among them, by
gradient descent on the overlap with the fire it is then scored on
(Jaccard 0.41 and 0.53 on Bear and Pier). No published cellular
automaton we hold is tuned or scored on a probability score, or shown
against persistence; the trade seen here between overlap and
calibration is not reported for any of them.

**Disclosures.** The scan and the promotion rule were fixed before
any run; the default arm of the scan is E88's seed 0, seen before.
The confirmation's comparison tables beyond the raw-map skill (the
table-read forecasters, the mask scores) were not in the plan and are
shown in full. These are the 125 m FEDS scenarios, on which the model
has never been calibrated; the result may not carry to the pack
(question 2). One prior floor value was tried.

**Provenance.** Binary `0165b64` (clean HEAD) for the scan and the
confirmation; scan 235 runs in 21 minutes, confirmation 480 runs in
48 minutes, 2 workers; scripts at `0165b64` and the commit that adds
this file.
