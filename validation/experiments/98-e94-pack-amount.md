# E94 — the amount-weighted model on the pack at 30 m · PASSES — on the fires and grain the model was built for, weighting members on the amount of new fire fixes the over-burn (0.9 to 1.5 times the observed, from 1.0 to 3.5), lifts the raw map above "no growth" on three of five pre-fire fires at three days, and a table reading its map gains more over distance than with the default filter on six fires of six. Why the gain rose is not settled: a first reading ("the model adds how much, not where") held on the pack and failed its second sample

_Round 9 (2026-11-20) · 30 model runs (six fires × seeds 0–4) against E76's 30 (default filter), E76's Bear forecasts cut to the same 15 observations · `prefire_lf2016` on the re-stamped pack, default forecast mode named, 32 members, `SMC_LEAD=3`, `SMC_WEIGHT=amount`, prior floor on `p0` 0.02, `SMC_BETA=3` (E92's confirmed arm, unchanged) · runner `exp_r9_e94.py`; diagnostics `diag_r9_e94_by_seed.py`, `diag_r9_e94_amount_or_place.py`, `diag_r9_e94_hundred.py` · results `exp94_pack_amount/`, `exp94_pack_amount.log`, `diag_e94_*.log` · pre-registered TEST_PLAN v3.33 · ticket DS-048 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E92 found a filter that forecasts the right amount of
new fire on 44 unseen FEDS fires at 125 m, with a probability map
still below "no growth". This runs the same filter on the pack: six
fires, 30 m masks, the grain the model was written for. It passes its
gate. The consensus mask grows 0.9 to 1.5 times the observed (the
default: 1.0 to 3.5). The raw map's Brier skill at three observations
ahead rises on four of five pre-fire fires and is above zero on three
(Bear +0.21, Ferguson +0.26, Pier +0.22; the default was above zero
on one). A table that reads distance and the model's probability
gains +0.013 to +0.22 over distance alone, more than with the default
filter on every fire at every lead, in every half of the forecasts
but one of 36. The best issued forecast on the pack is now that
table: a median +0.31 at three ahead over six fires, where distance
alone has +0.27. One fire goes the other way: Brattain, which the
default filter already forecast in the right amount, is over-burnt
by the new one (1.3 to 1.4 times) and its raw map falls.

**Question.** At the grain it was built for, with an honest amount,
what does the model know about place: does its addition to a distance
table survive, grow or shrink?

**Result.** Each cell: default filter (E76) / amount weights. Fires
marked * are the holdout; Chimney's fuel map is not pre-fire.

Brier skill of the raw map over "no growth":

| Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| 1 | −0.661 / −0.021 | +0.002 / −0.030 | −1.534 / −0.277 | +0.137 / +0.125 | −0.074 / +0.078 | −0.378 / +0.029 |
| 2 | −0.461 / +0.125 | −0.041 / −0.097 | −1.160 / −0.104 | +0.146 / +0.101 | +0.054 / +0.182 | −0.193 / +0.157 |
| 3 | −0.321 / +0.214 | −0.010 / −0.091 | −0.921 / −0.061 | +0.184 / +0.126 | +0.176 / +0.258 | −0.052 / +0.219 |

Gain of a table reading distance × the model's probability over
distance alone (tables counted on the other five fires of the same
arm):

| Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| 1 | +0.022 / +0.037 | +0.014 / +0.035 | +0.071 / +0.164 | +0.027 / +0.039 | +0.007 / +0.013 | +0.017 / +0.031 |
| 2 | +0.018 / +0.041 | +0.019 / +0.032 | +0.129 / +0.208 | +0.034 / +0.040 | +0.009 / +0.013 | +0.012 / +0.022 |
| 3 | −0.001 / +0.038 | +0.025 / +0.033 | +0.162 / +0.221 | +0.038 / +0.040 | +0.010 / +0.013 | +0.016 / +0.023 |

Brier skill of that table (the distance table alone scores +0.228,
+0.218, −0.098, +0.229, +0.287, +0.241 at one ahead and +0.305,
+0.204, −0.126, +0.235, +0.336, +0.323 at three):

| Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| 1 | +0.249 / +0.265 | +0.233 / +0.253 | −0.026 / +0.066 | +0.256 / +0.268 | +0.294 / +0.300 | +0.258 / +0.272 |
| 2 | +0.295 / +0.318 | +0.232 / +0.245 | +0.028 / +0.106 | +0.271 / +0.277 | +0.329 / +0.333 | +0.315 / +0.326 |
| 3 | +0.304 / +0.343 | +0.229 / +0.237 | +0.036 / +0.095 | +0.273 / +0.275 | +0.347 / +0.349 | +0.338 / +0.346 |

Tolerant F1 (375 m) of the consensus mask on new fire:

| Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| 1 | 0.767 / 0.808 | 0.639 / 0.639 | 0.734 / 0.778 | 0.692 / 0.672 | 0.757 / 0.759 | 0.783 / 0.783 |
| 2 | 0.698 / 0.756 | 0.556 / 0.555 | 0.728 / 0.757 | 0.621 / 0.590 | 0.696 / 0.696 | 0.728 / 0.732 |
| 3 | 0.668 / 0.737 | 0.525 / 0.516 | 0.707 / 0.717 | 0.589 / 0.558 | 0.680 / 0.665 | 0.692 / 0.686 |

Forecast growth of the consensus mask over observed:

| Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* |
|---|---|---|---|---|---|---|
| 1 | 2.33 / 1.23 | 1.09 / 1.28 | 3.53 / 1.47 | 1.01 / 1.05 | 1.43 / 1.14 | 1.94 / 1.17 |
| 2 | 2.25 / 1.02 | 1.19 / 1.42 | 3.34 / 1.29 | 1.08 / 1.13 | 1.37 / 1.04 | 1.88 / 1.05 |
| 3 | 2.14 / 0.86 | 1.13 / 1.43 | 3.07 / 1.19 | 0.97 / 1.06 | 1.21 / 0.88 | 1.71 / 0.92 |

**The gate, three observations ahead, pre-fire fires.**

| Count | Asked | Got | |
|---|---|---|---|
| Raw map's skill above the default's | at least four of five | four (not Brattain) | passes |
| Gain over distance not more than 0.005 below the default's | at least four of five | five (higher on all five) | passes |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | held |
| 2 | Consensus growth over observed at one ahead between 0.8 and 1.4 on at least four of six fires | held: five (Buck 1.47) |
| 3 | Raw map at three ahead above zero on at least two of five pre-fire fires, and below the five-fire distance table on all five | half: above zero on three; below the distance table on four. On Buck the raw map (−0.061) is above the distance table (−0.126), because the table counted on the other five fires over-forecasts a fire that hardly moves |
| 4 | Tolerant F1 at one ahead within 0.02 of the default's on at least four of six fires | **failed** as written: three (Brattain, Ferguson, Pier, all within 0.003). Bear and Buck are better by 0.04; Chimney is worse by 0.0204 |

**A reading that was not registered, and its second sample (rule
10).** The gate asked only that the gain over distance not fall. It
rose on six fires of six at every lead. Checked on samples that share
less (`diag_r9_e94_by_seed.py`): seed by seed, every amount-weighted
seed is above every default seed on 11 of 18 fire-leads, and on all
five pre-fire fires at one ahead; on the even-numbered and the
odd-numbered forecasts of each fire separately the amount-weighted
half is above the default half on 35 of 36 (the exception: Ferguson
at three ahead, even-numbered forecasts, +0.011 against +0.012). The
rise stands on the pack. The pack is six fires.

**Why did the gain rise?** Three looks, none of which settles it.

1. *The map sorts cells better.* Of the outside cells within 5 km of
   the live edge at one ahead, the default filter rates 1.7 to 3.8 %
   over 0.9, and 24 to 59 % of those burn. Amount weights rate fewer
   so highly on the four fires the default over-burnt (Bear 0.9 %
   from 2.3 %, Buck 0.5 % from 1.7 %, Pier 1.2 % from 2.8 %, Ferguson
   2.4 % from 3.8 %) and more of them burn (47, 35, 52, 55 % against
   34, 24, 39, 47 %). On Brattain and Chimney, which the default did
   not over-burn, the bands are unchanged.
2. *It does not pick the side better.* Within one forecast and one
   distance row, the odds that a cell the model rates over a half
   burns, against one it rates under, are the same in both arms: 1.4
   to 1.6 at one ahead on the pre-fire fires (default 1.43 to 1.61,
   amount weights 1.35 to 1.64).
3. *How much, or where?* (`diag_r9_e94_amount_or_place.py`.) A
   distance table scaled, forecast by forecast, to the model's own
   expected count of burned cells takes one number from the model.
   With the default filter that forecast scores as well as the table
   that reads every cell's probability, or better, on four of five
   pre-fire fires at every lead (the full map adds −0.016 to −0.003
   on Bear, Brattain and Pier and less on Buck; Ferguson −0.001 to
   +0.016). So on the
   pack, E76's "+0.03 from the model's probability" could be had from
   one number per forecast: the model's amount. With amount weights
   the full map adds to its own sum at two and three ahead on five
   fires of six, in both halves of the forecasts (+0.021 to +0.091 at
   three), but there its sum has become a worse amount forecast than
   plain distance on four fires, so that difference flatters the map.
   Against the best forecast that knows no place (distance, distance
   split by yesterday, distance scaled to yesterday's growth, or
   distance scaled to either filter's sum), the amount-weighted table
   at three ahead is ahead by +0.005 to +0.024 on four fires and
   behind on Pier (0.007) and Buck (0.11, where scaling the table to
   yesterday's growth scores +0.21).

**The second sample for look 3 does not agree**
(`diag_r9_e94_hundred.py`). The same forecasts on the model's runs on
the FEDS fires at 125 m (E88 and E92's confirmation; tables from 47
fires, scored on the 44 unseen):

| Filter | Lead | Distance (split by yesterday) | Distance, model's sum | Distance × probability | Distance, true amount (a ceiling) | Model's sum above distance on |
|---|---|---|---|---|---|---|
| Default | 1 / 2 / 3 | +0.137 / +0.153 / +0.154 | +0.110 / +0.103 / +0.076 | +0.140 / +0.158 / +0.168 | +0.202 / +0.240 / +0.250 | 12 / 8 / 7 of 44 |
| Amount weights | 1 / 2 / 3 | +0.137 / +0.153 / +0.154 | +0.100 / +0.062 / +0.019 | +0.144 / +0.158 / +0.166 | +0.202 / +0.240 / +0.250 | 7 / 5 / 2 of 44 |

On the unseen fires the model's sum is a bad amount forecast: scaling
the table to it is worse than leaving the table alone on 32 to 42 of
44 fires, with either filter. So "what the model adds is how much" is
true of six pack fires under the default filter and false of 44 FEDS
fires. It is not written into the findings. What both samples do say:
knowing the true amount is worth +0.07 to +0.10 at the median of the
44 fires and +0.02 to +0.33 on the pack's, and an amount forecast has
to be good to be worth anything; a wrong one costs more than none.

**Questions this raises, and what would answer them.**

1. *Is it the grain?* The same filter adds +0.006 to +0.007 at 125 m
   on FEDS perimeters (E92) and +0.013 to +0.22 at 30 m on the pack. Fires,
   truth, wind and grain all differ. The pack coarsened to 120 m
   changes only the grain; the default filter kept about 40 % of its
   gain there (E88's diagnostic, two seeds). E95, registered next:
   both filters on the pack at 120 m, five seeds.
2. *Why is Brattain worse?* It is the one fire the default filter
   forecast in the right amount (1.09). The prior floor and amount
   weights raise its growth to 1.28 to 1.43 and lower its raw map
   (−0.010 to −0.091 at three ahead). One fire; not pursued here. If
   E95 shows the same at 120 m it is the fire, not the grain.
3. *Why is the model's amount usable on the pack and not on the FEDS
   fires?* Candidates: twelve ticks a day at 125 m against fifty at
   30 m; gridMET's daily wind against the pack's; one ratio pooled
   over 47 fires of very different sizes. The pack at 120 m (E95)
   tests the first.
4. *Should this filter be the default?* It now has an honest amount
   on both sets of fires, masks at least as good on both (pack:
   tolerant F1 up 0.04 on two fires, level on three, down 0.02 on
   Chimney; FEDS: 0.451 against 0.443, ahead on 30 of 44), and under
   the primary score (Brier skill at three days) a better raw map on
   four of five pack fires and a level one on the FEDS fires (−0.295
   against −0.344, ahead on 22 of 44). The losses: Brattain's and
   Chimney's raw maps, Chimney's mask (0.02 to 0.03), Ferguson's mask
   at three ahead (0.015). Recommendation to the operator: make it the
   default (`SMC_WEIGHT=amount`, prior floor 0.02, `SMC_BETA=3`),
   with the present default kept as a named mode. Not changed here
   (rule 9: decided separately).

**What this means.**

- The model's over-burn on the pack was the filter's doing, not the
  spread law's: the same model, weighted on amount and allowed slower
  members, forecasts 0.9 to 1.5 times the observed growth on six
  fires.
- At 30 m on these fires the model's map is worth reading: a table
  that reads it beats distance by a median +0.036 at one ahead and
  +0.036 at three, and is the best forecast we issue on the pack.
- Whether that is knowledge of place is open. The side-picking odds
  did not move, and the one-number reading explains the default's
  gain on the pack but collapses on the hundred fires.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The two
published whole-mask figures on these same fires are a neural CA's
0.52–0.74 mean IoU over 20 days and PyTorchFire's 0.41–0.53 in
sample; ours on new fire only, one observation ahead, is a tolerant
F1 of 0.64 to 0.81 and says nothing they can be set against directly.
PROPAGATOR, the published cellular automaton that issues an ensemble
burn probability, is scored by cutting it at 0.5 against the final
perimeter; no published CA we hold reports a Brier score, a score
against "no growth", or the ratio of forecast to observed growth.
FireGraphNet, scored on new growth, reports a PR-AUC 1.9 times a
ring-distance null's on held-out fires; our nearest figure is a
different score: Brier skill of +0.31 for the table reading the
model's map against +0.27 for distance alone, median of six fires at
three ahead.

**Disclosures.** No pack run was made in this mode before the plan.
E76's Bear forecasts were cut to the 15 kept observations for the
comparison, so its numbers here differ from E76's write-up. The
five-fire tables for the pre-fire fires include Chimney. Prediction 4
failed as written although the change it guarded against (a worse
mask) happened only on Chimney. The three diagnostics were written
after the result was seen; `diag_r9_e94_by_seed.py` first printed 18
of 36 halves from a counting slip (two truth values added as one) and
was corrected to 35 of 36 before anything was written from it. The
"best forecast that knows no place" in look 3 is picked after the
fact from five, which favours it.

**Provenance.** Binary `82eafbb` (clean HEAD at batch start); 30 runs
in 72 minutes, 2 workers. Diagnostics read the stored reports only.
