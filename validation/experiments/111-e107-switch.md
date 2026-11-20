# E107 — a switch for the weight on yesterday's share · ANSWERED (nothing promoted) — no rule known the night before says when to read yesterday's share alone: by fire size or by three days of growth, every rule is worse than the plain mean on the fires it changes (−0.003 to −0.007 at three days, out of fold). And Bear, in the days it is scored, is a small fire: the size rules never fire on it

_Round 9 (2026-11-20) · no model run: E105's pipeline on the amount-weighted model's stored reports · scan five-fold by fire inside the 47 pre-fire FEDS fires of 2017–2019 · runner `exp_r9_e107.py` · results `exp107_scan.json`, `exp107_switch.json` and their `.log` · pre-registered TEST_PLAN v3.46 · ticket DS-058 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** On Bear only yesterday's share at full weight matches
the model; everywhere else the mean of the two no-model forecasts is
the safer read. A rule that could tell the two cases apart the night
before would give one forecaster for both. Five rules were scanned
inside the training fires: the fire's area above the median, the
upper quartile or the upper tenth; growth on each of the last three
days; the last two together. Where a rule is true the forecast reads
yesterday's share alone. Every rule loses to the plain mean on the
fires it changes, at every lead. Nothing was promoted and no rule was
scored on the test fires or the pack. How often each rule fires on
the pack was reported, as the plan allowed, and it settles a guess
made in E106: Bear's forecasts are all of a fire below the training
median in area, so "Bear is too large for FEDS-fire class tables" is
wrong.

**Question.** Can something known the night before say when to read
yesterday's share alone?

**The scan** (five-fold by fire inside the 47 training fires; among
the fires a rule changes, its gain over the mean of the two: median
(quartiles), fires above of fires changed):

| Days ahead | Area ≥ median | Area ≥ upper quartile | Area ≥ upper tenth | Three days of growth | Upper quartile and three days |
|---|---|---|---|---|---|
| 1 | −0.0021 (−0.0063 to +0.0014), 10 of 33 | −0.0024 (−0.0058 to −0.0010), 4 of 19 | −0.0043 (−0.0078 to +0.0004), 2 of 8 | −0.0024 (−0.0088 to +0.0016), 16 of 44 | −0.0015 (−0.0053 to −0.0005), 3 of 18 |
| 2 | −0.0055 (−0.0085 to −0.0026), 5 of 31 | −0.0056 (−0.0073 to −0.0028), 4 of 17 | −0.0068 (−0.0079 to +0.0003), 2 of 7 | −0.0025 (−0.0058 to +0.0013), 13 of 41 | −0.0052 (−0.0059 to +0.0001), 5 of 17 |
| 3 | −0.0060 (−0.0089 to −0.0032), 4 of 29 | −0.0055 (−0.0078 to −0.0026), 3 of 16 | −0.0072 (−0.0077 to +0.0009), 2 of 7 | −0.0028 (−0.0055 to +0.0023), 15 of 39 | −0.0037 (−0.0074 to −0.0007), 4 of 16 |

**The promotion rule.** Asked at three ahead: at least 10 fires
changed, a median of at least +0.003 over the mean among them, above
on at least 60 %. Best: three days of growth, −0.0028 on 15 of 39.
**None promoted; gates (a) and (b) were not run.**

**How often each rule fires on the pack** (the share of a fire's
burned cells in forecasts the rule switches, at three ahead; no
score):

| Fire | Area ≥ median | Area ≥ upper quartile | Area ≥ upper tenth | Three days of growth | Upper quartile and three days |
|---|---|---|---|---|---|
| Bear | 0 % | 0 % | 0 % | 100 % | 0 % |
| Brattain | 48 % | 11 % | 0 % | 100 % | 11 % |
| Buck | 0 % | 0 % | 0 % | 55 % | 0 % |
| Ferguson* | 100 % | 64 % | 21 % | 100 % | 64 % |
| Pier* | 86 % | 0 % | 0 % | 99 % | 0 % |

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | No rule is promoted: every rule's median gain among the fires it changes is below +0.003 at three ahead | held: all below zero |
| 2 | The area rules are below zero at the median at three ahead | held: −0.0060, −0.0055, −0.0072 |
| 3 | On the pack no rule fires on most of Bear's and Pier's forecasts while leaving most of Brattain's and Buck's alone | held: the area rules never fire on Bear; three days of growth fires on Bear, Pier and Brattain alike |

**What this rules out.**

- *Size.* On FEDS fires the larger the fire, the worse yesterday's
  share alone does against the mean (−0.006 to −0.007 above each
  threshold at three days). And Bear is not large when it is scored:
  the pack's Bear ends before its September run, and every one of its
  forecasts is of a fire under 4,800 cells of 125 m (7,500 ha).
  E106's first candidate for why the class tables fail on Bear ("far
  larger than the training fires") is wrong.
- *A recent run of growth.* It is true of 36 % of training forecasts
  and of nearly every forecast on four pack fires. It does not pick
  Bear out, and on the fires it changes the plain mean is better.
- *A weight, at all, from these two facts.* The mean's hedge is worth
  more than either rule's guess.

**What is left on Bear.** A small fire, growing on each of the days
scored, on which the distance table is already at +0.25, the true
class adds +0.009, yesterday's share by row +0.046 and the model's
table +0.033. A fire whose every day resembles its last is what
yesterday's share and the amount-weighted filter both describe well
and what a five-class table averaged over other fires does not. That
is a description, not a tested account, and it rests on 9 forecasts.

**Questions this raises, and what would answer them.**

1. *Is it steadiness?* How much a fire's share by row changes from
   one day to the next is known the night before (the day before
   last against yesterday). If yesterday's share beats the mean on
   the fires whose profile has been steady and loses on the others,
   steadiness is the switch. It is one more rule on the same 47
   fires; after five failures it would need the scan and both gates
   to be believed, and a second set of running fires to be useful.
2. *More fires like Bear.* One fire carries the whole question. The
   pack has five pre-fire fires; a second pack-quality set (daily
   masks, not perimeters) is the real remedy and is a data task for
   the operator to weigh, not an experiment on what is on disk.
3. *The fetch* (DS-044) stays the largest open stake: up to +0.009
   on unseen fires and the three-day match on four pack fires
   (E106).

**What this means.**

- The no-model forecaster to carry is the plain mean (E105), with
  the model's rank where a model run is to hand.
- Bear stays the one case where the spread model's table beats every
  issuable table at two and three days, and where yesterday's share
  alone beats the model. Nothing known the night before tells the
  two apart.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). The benchmarks
we hold score one forecaster on all fires and do not report rules
for choosing between forecasters by fire. The nearest published
evidence that the choice matters is the spread between fires and
folds: ForeFire's best-of-four spread models per fire range from
Jaccard 0.06 to 0.72 over 80 Corsican fires (mean 0.29), and
WildfireSpreadTS's fold-to-fold spread (0.08 to 0.13) is as large as
the gap between its models. Ours: five rules for switching forecaster
by fire, each −0.003 to −0.007 against not switching.

**Disclosures.** Seen before the plan: the area percentiles and the
share of training forecasts after three days of growth; no score.
Known before the scan: where yesterday's share beats the amount
forecast on the test fires (12 of 37) and the pack. With nothing
promoted, the pack and the test fires were run only to count how
often each rule fires on the pack; the rules' scores there were
discarded by the runner and not looked at. E104's runner gained a
switch for these arms; with it empty earlier results are unchanged.
Bear's size in its scored period was not checked before E106 offered
size as a candidate; that was a guess and is corrected here and by a
note in that write-up.

**Provenance.** Scan and the pack count at `34903d7`.
