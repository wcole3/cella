# E79 — use weather when the fire stops following its own record · NEGATIVE — a forecaster that follows whichever fit has done better on the fire so far lands between the two fits and is clearly worse than always using the weather; which fit is ahead on a fire does not carry from its first half to its second (11 fires of 23); E78's fire-by-fire finding was overstated and is corrected here

_Round 9 (2026-11-19) · no model: two choosers between E73's history-only and weather-aware fits, everything chosen on 56 FEDS fires of 2016–2019 (out of fold), tested on the 44 fires of 2020–2021 (1,279 days) · runner `exp_r9_e79.py`, after-the-run check `diag_r9_e79_split_half.py` · results `exp79_follow_the_leader.json` · pre-registered TEST_PLAN v3.17 · ticket DS-042 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E78 said the weather helps on fires whose own record is
a poor guide and hurts a little where the record is a good one. If
so, a forecaster should listen to the weather only on the first kind
of fire, and should be able to tell which kind it is on from how the
two fits have done on the fire so far. It cannot. "Follow the leader"
(each day, the fit with the lower error on this fire's days so far)
scores 0.1442 on the Brier score, between the history-only fit
(0.1498) and the weather-aware fit (0.1374), and is worse than simply
always using the weather by 0.0068 (5–95 %: 0.0020 to 0.0122). The
reason turned up in a check made afterwards: the fit that is ahead in
a fire's first half is ahead in its second half on 11 fires of 23. A
fire is not a "weather fire" or a "history fire" in any way that
lasts. That check also shows E78's headline number was inflated: the
−0.68 between a fire's history-only AUC and the weather's gain shared
its noise between the two sides. Measured without sharing, it is
−0.38 on 23 fires. A tendency, not a rule.

**Question.** Can a forecaster tell, while the fire burns, whether to
listen to the weather?

**What we ran.** Two choosers between E73's two fits, each using only
the fire's days before the one being forecast:

| Forecaster | Rule |
|---|---|
| Follow the leader (primary) | the fit with the lower Brier score on this fire's days so far; in a fire's first five days, the fit that is better over the training fires |
| Switch on history | the weather-aware fit once the history-only fit's Brier score on the fire so far is above a cut; the history-only fit until then and in the first five days |

Chosen on the training fires, each forecast by fits that had not seen
it: the first-five-days default (the weather-aware fit) and the cut
(0.04, low enough that the switch is nearly always on after day
five; every higher cut scored worse).

**Result.**

| Forecaster | Brier score | AUC | Days it uses the weather-aware fit |
|---|---|---|---|
| History only | 0.1498 | 0.864 | 0 |
| History + weather | 0.1374 | 0.894 | 1279 |
| Follow the leader (primary) | 0.1442 | 0.882 | 931 |
| Switch on history's running error | 0.1367 | 0.890 | 928 |

Follow the leader against the others (5–95 % over resampled fires):

| Against | Brier difference | AUC difference |
|---|---|---|
| History only | −0.0055 (−0.0148 to +0.0049) | +0.019 (+0.004 to +0.032) |
| History + weather | +0.0068 (+0.0020 to +0.0122) | −0.012 (−0.021 to −0.005) |
| Switch on history's running error | +0.0075 (+0.0003 to +0.0163) | −0.008 (−0.020 to +0.001) |

The gate asked for follow the leader to beat the history-only fit
with the interval clear of zero and not to be above the weather-aware
fit. It does neither. The switch ties the weather-aware fit (−0.0007,
−0.0062 to +0.0041), and it does so by being the weather-aware fit on
928 of the 1,279 days (it cannot be before a fire's sixth day).

Fires on which a forecaster is more than 0.005 worse than the
history-only fit: the weather-aware fit, 19 of 44; follow the leader,
19 of 44. The chooser buys no protection.

The campaign's six, on FEDS's record (Brier score):

| Fire | Days | History only | History + weather | Follow the leader | Switch |
|---|---|---|---|---|---|
| Bear | 50 | 0.081 | 0.060 | 0.060 | 0.062 |
| Brattain | 22 | 0.022 | 0.062 | 0.031 | 0.025 |
| Buck | 34 | 0.213 | 0.260 | 0.221 | 0.294 |
| Chimney | 14 | 0.142 | 0.138 | 0.138 | 0.159 |
| Ferguson | 51 | 0.025 | 0.028 | 0.029 | 0.025 |
| Pier | 46 | 0.068 | 0.068 | 0.069 | 0.066 |
| All six | | 0.084 | 0.091 | 0.082 | 0.093 |

On these six follow the leader is the best of the four by a hair, as
E78 would have it. Six fires; on the 44 it is not.

E75's probability tables, fire by fire (36 fires): the skill of the
table split by the weather fit's call minus the table split by "grew
yesterday", against the fire's history-only AUC: rank correlation
+0.15. Predicted: under −0.2. The weather split does not do better on
the fires whose history is a poorer guide.

**Why it fails: which fit is ahead does not last (after the run, not
pre-registered).** On the 23 test fires with twenty days or more:

| Fire by fire, rank correlation of | Same days (as E78) | One side from odd days, the other from even |
|---|---|---|
| history-only AUC with the weather's AUC gain | −0.43 | −0.38 |
| history-only Brier score with the weather's Brier gain | +0.23 | +0.13 |
| the weather's AUC gain on odd days with the same on even days | | +0.21 |
| the weather's Brier gain on odd days with the same on even days | | +0.08 |

| First half of a fire's days against the second | Rank correlation |
|---|---|
| the weather's Brier gain | +0.04 |
| the history-only Brier score | +0.31 |
| history-only Brier score in the first half with the weather's Brier gain in the second | +0.08 |

The fit that is ahead in the first half is ahead in the second on 11
fires of 23.

Read together: how well history does on a fire carries over weakly
from its first half to its second (+0.31). How much the weather adds
does not carry over at all (+0.04), and does not even agree between a
fire's odd and even days (+0.08 on Brier, +0.21 on AUC). There is
nothing lasting for a chooser to learn from.

**A correction to E78.** E78 reported, fire by fire, a rank
correlation of −0.68 between the history-only AUC and the weather's
AUC gain, and built its conclusion on it ("weather is a second
opinion for fires that do not repeat themselves"). The gain is the
weather-aware AUC minus the history-only AUC. When a fire's
history-only AUC comes out low by chance, the gain comes out high by
the same chance, so the two are pushed apart by the arithmetic. With
one side taken from a fire's odd days and the other from its even
days the correlation is −0.38 on 23 fires. So:

- There is a tendency for the weather to add more where history
  ranks the days badly. It is about half the size E78 gave, and on
  23 fires it is not secure.
- It is not a property of the fire that a forecaster can use: it does
  not persist within a fire.
- E78's table of thirds (weather helps 9 of 10 fires in the worst
  third and 3 of 9 in the best) has the same flaw, since the thirds
  were cut on the same days the gain was measured on.
- What stands from E78 unchanged: the weather's gain is *not*
  concentrated in the days history leaves open, and on the campaign's
  six fires the weather-aware fit is no better than the history-only
  one.

E78's write-up carries a note pointing here.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails on its second half: follow the leader is 0.000 to 0.008 above the weather-aware fit | held: +0.0068 |
| 2 | Its first half holds: follow the leader beats the history-only fit, interval clear of zero | **failed**: −0.0055 (−0.0148 to +0.0049) |
| 3 | Follow the leader is badly worse than history on fewer fires than the weather-aware fit is | **failed**: 19 and 19 |
| 4 | On the campaign's six, pooled, follow the leader is at or below the weather-aware fit | held: 0.082 against 0.091 |
| 5 | E75 by fire: the weather split's lead falls as the history-only AUC rises (under −0.2) | **failed**: +0.15 |

**Questions this raises, and what would answer them.**

1. *What is the weather-aware fit using?* Its gain is spread over all
   kinds of day (E78) and all kinds of fire (here). Two readings: the
   day's own weather, or the slow state of the season that the same
   variables carry (ERC and 100-hour fuel moisture move over weeks).
   Test: E73's fit again with the weather's levels only, with its
   day-to-day changes only, and with the slow terms (ERC, fuel
   moisture) against the fast ones (wind, humidity, temperature,
   rain). If the levels of the slow terms carry the gain, it is a
   fire-season signal: it needs no weather forecast, and it would
   hold several days ahead. No new data. Ticket DS-043.
2. *Is the 8 % worth having on the map?* E75 split its distance table
   by the weather fit's call and tied the split by "grew yesterday".
   A table weighted by the fit's probability instead of cut at one
   half is the fair version. Waits on E76, which says whether the
   table or the model is the thing to improve.
3. *Would anything known at the start of a fire sort fires better
   than their own first week?* Fuel type and terrain for the hundred
   fires. That is the fetch DS-018 still lacks, and E76's second gate
   bears on whether it is worth making.

**What this means.**

- For "does the fire grow tomorrow", always using the weather-aware
  fit is the best of the four forecasters on unseen fires. No switch
  improves on it.
- The weather's gain is real, small (8 % of the Brier score, +0.030
  AUC) and, as far as these 44 fires can show, the same kind of small
  everywhere.
- The campaign's six fires give the weather nothing (E77, E78). That
  is six fires; it does not generalise, in either direction.
- A lesson for our own method: a correlation between X and (Y − X)
  measured on the same noisy sample is not evidence. The number in
  E78 was computed correctly; the error was in what it was taken to
  mean.

**Published results beside ours.** Different fires, a different
target (next-day active-fire pixels) and different scores; context
only (`validation/external_benchmarks.json`). The two next-day
benchmarks we hold show the same order of things: most of the skill
is in the fire's own last state, and weather adds a modest amount or
none. Next Day Wildfire Spread: PR-AUC 22.9 % for a network given
only the previous fire mask, 28.4 % with weather, terrain and
vegetation, 11.5 % for persistence. WildfireSpreadTS: AP 0.372 with
vegetation features only, 0.321 with all features, 0.193 for
persistence. Neither reports a forecaster that chooses its inputs by
fire.

**Disclosures.** What was chosen on the training fires, and their
out-of-fold scores (history 0.1670, weather 0.1503, follow the leader
0.1547, switch 0.1529), were seen before the predictions were
written; the plan says so, and prediction 1 was made from them. No
test score was seen before the run. The split-half tables were made
after the gate failed. The five-day warm-up was fixed without tuning.
E78's write-up had been committed with the stronger claim earlier
the same day.

**Provenance.** Scripts at `d5f41f4`; scikit-learn 1.7.2, seed 0;
five folds by fire for the training choices; no binary; about two
minutes.
