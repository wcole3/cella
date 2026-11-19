# E73 — the amount of growth, on a hundred fires · MIXED — with 3,144 fire-days the weather does say something about *whether* a fire grows tomorrow (AUC 0.894 with it, 0.864 without: the gate passes by a hair) and still too little about *how much* (5.5 % better than "same as yesterday" against a gate of 10 %); every weather term has the expected sign

_Round 9 (2026-11-19) · no model, no masks beyond areas: 100 FEDS fires, daily growth from night pass to night pass, gridMET daily weather over each fire's box · fitted on the 56 fires of 2016–2019 (1,865 fire-days), tested on the 44 of 2020–2021 (1,279) · runner `exp_r9_e73.py` · weather `scripts/fetch_feds_fires_weather.py` · results `exp73_amount_hundred_fires.json` · pre-registered TEST_PLAN v3.10 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E67 found on six fires that weather tracks day-to-day
growth once the clock is right, and too weakly to use. The open
question was whether that was the weather or the six fires. With a
hundred fires and twenty times the days, on fires the fit never saw:
the signs are all as physics says, at both scales. Hot, dry, high-ERC
days are days a fire grows at all (rank correlations +0.20 to +0.26;
rain −0.24). A rise in dryness or wind from one day to the next is a
rise in growth (+0.14 to +0.18). Used for forecasting, it helps with
the first question and not much with the second. Whether the fire
grows tomorrow: yesterday's growth alone already ranks days at AUC
0.87, and weather on top reaches 0.894, a gain of 0.031 over the
history-only model against a gate of 0.03. How much, given that it
grows: 5.5 % better than "same as yesterday" where the gate asked
10 %, and history alone gets 2 %. I predicted the opposite split on
both (the amount learnable from history, the yes/no not helped by
weather) and was wrong on both.

**Question.** With three thousand fire-days to learn from, does
weather say whether, and by how much, a fire grows tomorrow?

**What we ran.** The 100 sampled fires of E72. A fire-day runs from
the night pass that opens a local day to the night pass that closes
it, so each holds one afternoon; its growth is the area added between
them; its weather is gridMET's day over the fire's box. Days after a
fire's last detection are dropped, and a day needs three earlier
days. Fitted on the fires of 2016–2019, tested on those of 2020–2021.

| Predictors | What they are |
|---|---|
| history | growth of each of the last three days; days since the first detection; area |
| weather | the day's ERC, VPD, wind speed, minimum humidity, maximum temperature, 100-hour fuel moisture and rain, and each one's change from the day before (the day's own weather: a perfect forecast) |

Forecasters: "as yesterday"; boosted trees (library defaults) on
history; on history plus weather.

**Result A: does it grow at all** (at least 0.8 km²; it does on half
of the test days). Area under the ROC curve on the test fires: 0.5 is
no skill, 1 is perfect.

| Forecaster | AUC |
|---|---|
| as yesterday | 0.801 |
| yesterday's growth, ranked | 0.873 |
| boosted trees, history | 0.864 |
| boosted trees, history + weather | 0.894 |

Gate A (weather adds at least 0.03 to the history-only trees):
+0.031, passes. One caution I did not foresee: the simplest
forecaster, ranking days by yesterday's growth, scores 0.873, above
the history-only trees (0.864). Against that the weather's gain is
0.021. The gate as registered compares trees with trees and passes;
measured against the best no-weather row it would not.

**Result B: how much more or less than yesterday** (527 test days
that grew after a day that grew). Mean |ln(forecast / observed)|;
0.69 is a factor of two.

| on the test fires (0.69 = a factor of two)

| Forecaster | Error | Against "same as yesterday" |
|---|---|---|
| same as yesterday | 0.773 | +0.0% |
| training mean | 0.772 | -0.2% |
| boosted trees, history | 0.758 | -2.0% |
| boosted trees, history + weather | 0.731 | -5.5% |

Gate B (at least 10 % below "same as yesterday", and below the
history-only trees): −5.5 %, fails.

**What the weather terms do.** Rank correlation with each target, all
fire-days:

| Term | A: grows at all | B: change in growth |
|---|---|---|
| erc | +0.20 | -0.02 |
| vpd | +0.26 | +0.07 |
| vs | -0.01 | +0.03 |
| rmin | -0.15 | -0.06 |
| tmmx | +0.24 | +0.09 |
| fm100 | -0.20 | +0.03 |
| pr | -0.24 | -0.05 |
| change in erc | +0.07 | +0.17 |
| change in vpd | +0.07 | +0.18 |
| change in vs | -0.01 | +0.14 |
| change in rmin | -0.06 | -0.17 |
| change in tmmx | +0.06 | +0.16 |
| change in fm100 | -0.11 | -0.14 |
| change in pr | -0.03 | -0.05 |

Levels go with *whether* (a fire grows on hot, dry, rainless days);
changes go with *how much more* (growth rises when dryness and wind
rise). Wind speed as a level says nothing about whether (−0.01); its
change says something about how much (+0.14).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The trees are at least 10 % below "same as yesterday" on target B | **failed**: 5.5 % with weather, 2.0 % on history |
| 2 | Weather adds less than 3 % over history on target B | **failed**, narrowly: 3.6 % |
| 3 | Gate A fails (weather adds 0.00–0.03); history alone above 0.80 | **failed** on the gate (+0.031, passes); history 0.864 as expected |
| 4 | Signs as in E67: change in VPD and wind with more growth, change in minimum humidity with less | held (+0.18, +0.14, −0.17) |

**Questions this raises, and what would answer them.**

1. *Is "whether it grows" a question about the fire or about the
   satellite?* On this truth a day with no growth is either a fire
   that did not move or a pass that could not see it. Rain, humidity
   and cool air go with both. The weather's gain on A may be partly
   cloud. *Follow-up:* the same fit with the target "the satellite
   detected anything today" beside "the fire grew"; if weather
   predicts detection as well as it predicts growth, the gain is
   about seeing.
2. *Does a gated amount make a better forecast on the map?* The plan
   says a passing gate puts the fitted amount into the rim ring,
   scored on the whole mask against "no growth", which beat every
   ring in E72. *Next (E74):* a ring that grows only when the fit
   says the fire will, on the 44 test fires.
3. *Why is the amount so hard even with history?* The day-to-day
   change in growth has a spread of a factor of two and almost none
   of it is predictable from the last three days (2 %). A daily total
   from two satellite passes is a noisy measure of a bursty process.
   More data did not help; a better target might (growth over the
   afternoon pass to night pass only, when the run happens).

**What this means.**

- The weather signal E67 saw on six fires is real: same signs, on a
  hundred fires out of sample. It was the six fires, not the weather,
  that made E65 and E67 unable to use it.
- It is small. On the amount it is worth about 3.6 % beyond history;
  on the yes/no about 0.02–0.03 of AUC beyond yesterday's growth.
- E74 scores it where it matters, on the map.

**Published results beside ours.** No burned mask is scored, so no
row of `validation/external_benchmarks.json` is on the same metric.
Context: across 82,551 fire-days HDW and ERC were reported to separate
growth days from others with AUC about 0.72 (doi
10.1029/2025EF007652, read through an extraction tool, not verified).
Our 0.894 is not comparable: it includes yesterday's growth, which
alone gives 0.873; weather's own contribution here is of the order of
that paper's skill over chance only when history is withheld, which
we did not run.

**Disclosures.** The table was built and counted before the plan was
written, with no fit. Library defaults, one seed, nothing tuned. The
day's own weather is used: a perfect forecast. The fire set and its
weather were assembled by delegated agents to written rules; the
weather was checked against the six campaign fires' own gridMET
(identical on three, within 2 ERC units on the others).

**Provenance.** Scripts at `4f444f6`; scikit-learn 1.7.2; gridMET via
THREDDS, read 2026-11-19; no binary; under a minute.
