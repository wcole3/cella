# E92 — weighting members on the amount of new fire · MIXED (the gate fails on one count of three) — held to the right amount wherever they put it, the members forecast the right growth (1.16 times the observed) and slightly better masks than the default on about 30 of 44 unseen fires; the probability map is still below "no growth" (−0.17 at one day, −0.30 at three), which shows E90's gain was under-forecasting, not calibration

_Round 9 (2026-11-19/20) · scan: 141 model runs (47 pre-fire FEDS fires of 2017–2019 × three settings, seed 0) · confirmation: 480 runs (96 scenarios × seeds 0–4), on the 44 fires of 2020–2021 against E88 (default) and E90 (prior floor 0.02) · `feds125_t12`, default forecast mode named, 32 members, `SMC_LEAD=3` · new: `SMC_WEIGHT=amount` in the example, on the library hook of E91 · runner `exp_r9_e92.py`, comparison `diag_r9_e90_confirm.py` · results `exp92_scan/`, `exp90_confirm_amount_floor_b3/`, `exp92_confirm_tables.txt` · pre-registered TEST_PLAN v3.31 · ticket DS-046 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E91 showed that a member cannot be weighted on where
its new fire is without rewarding fire everywhere. Here a member is
weighted only on *how much* new fire it made against how much was
observed. That works as far as it goes: on 44 unseen fires the
consensus forecasts 1.16 times the observed growth (default 1.19 with
far wider swings; E90's floor arm 0.54), its tolerant F1 is 0.451
against the default's 0.443 and better on 30 fires, and its strict
IoU on new fire, 0.171, edges past the no-model rim ring's 0.167. It
does not make the probability map honest: −0.17 at one day and −0.30
at three, where "no growth" is zero and E90's floor arm had +0.02 and
+0.06. The gate asked for the map to beat the floor arm and it fails
there. The lesson is in the pair: the floor arm beat "no growth" by
forecasting half the growth, and a model that forecasts the right
amount loses to "no growth". With placement as poor as this, a map
can be right about how much or score well, not both.

**Question.** Held to the right amount of new fire, wherever it puts
it, does the ensemble become an honest probability?

**What we ran.** `SMC_WEIGHT=amount`: a member's score is minus
|ln((its new cells + 1) / (observed new cells + 1))| since the last
observation. Zero when the counts agree; a factor of two either way
costs 0.69.

**Result, the scan (47 training fires, seed 0, one observation
ahead).**

| Setting | Median Brier skill of the raw map (quartiles) | Fires above zero | Above the default on | Above the floor arm on | Growth the map expects / observed | Growth of the consensus mask / observed |
|---|---|---|---|---|---|---|
| Default (E88) | −0.214 (−0.429 to −0.107) | 3 | | | 1.23 | 1.10 |
| Prior floor 0.02 (E90) | +0.021 (−0.014 to +0.077) | 30 | 47 of 47 | | 0.70 | 0.45 |
| Amount weights | −0.402 (−0.574 to −0.261) | 1 | 6 of 47 | 0 of 47 | 1.54 | 1.37 |
| Amount weights, prior floor 0.02 | −0.226 (−0.356 to −0.152) | 2 | 21 of 47 | 0 of 47 | 1.23 | 1.13 |
| Amount weights, floor 0.02, `SMC_BETA=3` | −0.205 (−0.307 to −0.128) | 1 | 23 of 47 | 1 of 47 | 1.22 | 1.13 |

With the default prior the amount weights cannot work: the members
they have to choose among are all too fast. With the floor at 0.02
they find the amount.

**Result, the confirmation (44 unseen fires, seeds 0–4).** Amount
weights, floor 0.02, beta 3:

| Score | Lead | Default (E88) | Floor 0.02 (E90) | Amount weights | Fires where amount weights beat the default |
|---|---|---|---|---|---|
| Brier skill of the raw map (fires above zero) | 1 | −0.283 (7) | +0.023 (28) | −0.165 (5) | 27 of 44 |
| | 2 | −0.331 (6) | +0.044 (25) | −0.300 (4) | 23 of 44 |
| | 3 | −0.344 (9) | +0.055 (30) | −0.295 (7) | 22 of 44 |
| Gain of distance × the model's probability over distance | 1 / 2 / 3 | +0.0039 / +0.0081 / +0.0076 | +0.0053 / +0.0062 / +0.0060 | +0.0068 / +0.0070 / +0.0064 | 29 / 25 / 23 of 44 |
| Tolerant F1 (375 m), consensus mask | 1 | 0.443 | 0.413 | 0.451 | 30 of 44 |
| Strict IoU on new fire, consensus mask | 1 | 0.154 | 0.121 | 0.171 | 28 of 44 |
| Cumulative IoU, consensus mask | 1 | 0.893 | 0.912 | 0.899 | 30 of 44 |
| Forecast growth / observed, consensus mask | 1 | 1.19 | 0.54 | 1.16 | |

(The no-model rim ring on yesterday's growth, same fires, one day:
tolerant F1 0.425, strict IoU 0.167, cumulative IoU 0.902.)

The gate, three counts:

| Count | Asked | Got | |
|---|---|---|---|
| Raw map at three ahead | at least +0.085 (0.03 above the floor arm) | −0.295 | fails |
| Consensus growth over observed at one ahead | 0.7 to 1.3 | 1.16 | passes |
| Tolerant F1 at one ahead | at least 0.433 | 0.451 | passes |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Amount weights with the lower floor are the best arm, with mask growth 0.8 to 1.2 of the observed on the training fires | half: the beta 3 version is marginally better; growth 1.13 |
| 2 | Its raw map beats the floor arm's on at least 60 % of training fires | **failed**: 1 of 47 |
| 3 | The gate passes on all three counts | **failed** on the first; the other two pass |
| 4 | What the map adds to distance stays between +0.002 and +0.008 at one day | held: +0.0068 |

**What the three arms say together.**

| Arm | Growth forecast / observed | Raw map against "no growth", one day |
|---|---|---|
| E91, growth-overlap weights | 1.65 | −0.50 |
| Default | 1.19 | −0.28 |
| E92, amount weights | 1.16 | −0.17 |
| E90, lower floor only | 0.54 | +0.02 |

The less the model burns, the better its map scores, and it only
crosses zero when it forecasts about half of what happens. That is
not a calibrated forecast; it is a forecast leaning toward "nothing
will happen" because nothing-will-happen is hard to beat. The
lookup table sits at +0.14 with the right amount in total, because it
spreads that amount thinly over every side. The model puts its
amount, right or wrong, in a confident ring. Its members differ in
how fast they burn and never in which side.

**Questions this raises, and what would answer them.**

1. *Can members be made to differ in direction?* The model has a
   per-member wind rotation and a wind-strength gene. Opened wide,
   members push in different directions and the filter can learn
   which. E93, registered after this scan, running. If the wind law
   is too weak a handle, the remaining way is a member-level choice
   of which stretch of edge is lit, which touches the driver and
   needs the operator's approval (DS-049).
2. *Should amount weights become the default?* On masks they are a
   small, consistent gain on unseen fires (tolerant F1 +0.008, strict
   IoU +0.017, better on about 30 of 44) with an honest amount. They
   need the lower prior floor. Under v3.30 the primary score is the
   Brier skill at three days, where they are no better than the
   default (−0.295 against −0.344, ahead on 22 of 44). Recommendation:
   use them as the base for E93's follow-ups and decide the default
   when something moves the primary score. Not changed now (rule 9).

**What this means.**

- The model's amount problem is solved in the sense that matters for
  masks: lower prior floor plus amount weights gives 1.16 times the
  observed growth out of sample, where it was 1.1 to 4.2 on the pack.
- Its probability problem is not an amount problem. It is that the
  ensemble has no way to say "one of these sides, I do not know
  which".
- E90's headline needs its caution read first: the floor arm's map
  beats "no growth" by under-forecasting.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
cellular automaton or ensemble fire model we hold is weighted or
calibrated on the amount of growth alone, or scored on both a mask
and a probability score; PROPAGATOR's ensemble is cut at 0.5 and
scored as a mask; PyTorchFire calibrates on whole-area overlap. The
trade found here, between a map that is right about how much and a
map that scores well, has no published counterpart we know of.

**Disclosures.** E91's scan was seen before this was registered and
this design follows from it. The plan had no stop rule; the
confirmation was run although the scan had already settled the first
count of the gate. The floor arm's column is E90's confirmation
(different runs, same scenarios and seeds). Strict IoU and cumulative
IoU were not in the gate and are shown in full. These are the 125 m
FEDS scenarios.

**Provenance.** Example at `a9dacb7` (`SMC_WEIGHT=amount`); scan and
confirmation with binary `a9dacb7` (clean HEAD at batch start); 141
runs in 13 minutes and 480 in about 48, 2 workers.
