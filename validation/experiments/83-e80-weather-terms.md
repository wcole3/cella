# E80 — what the weather-aware fit uses · FINDING (the gate fails) — the weather's gain fades fast with the weather's age: a day old it keeps between none and half (−8 % on the test fires, 50 % on a second sample), three days old none; the five fast terms alone do at least as well as all fourteen; every "perfect weather forecast" result in this round is therefore an upper bound

> **Read with the second sample (added the same day, after the run).**
> The first version of this write-up said yesterday's weather keeps
> *none* of the gain and the seasonal terms add *nothing*, from the
> test fires alone. The same ten fits scored on the training fires
> out of fold (the last section) agree on the direction and not on
> the size: there, one-day-old weather keeps half the gain and the
> slow terms alone keep nearly all of it. What both samples support
> is stated in "What this means"; the summary below has been
> corrected to match.

_Round 9 (2026-11-19) · no model: E73's fit of "does the fire grow tomorrow" with ten sets of weather terms, fitted on 1,865 days of 56 FEDS fires of 2016–2019, scored on the 1,279 days of the 44 fires of 2020–2021 · runner `exp_r9_e80.py` · results `exp80_weather_terms.json` · pre-registered TEST_PLAN v3.18 · ticket DS-043 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E73 found that the day's weather makes a
will-it-grow-tomorrow forecast a little better, and gave the fit the
weather of the very day being forecast, which no forecaster has. I
expected that not to matter much: weather today looks like weather
yesterday, so yesterday's should carry most of the gain. It carries
at most half. On the test fires one-day-old weather leaves the fit
level with using no weather at all (Brier 0.1507 against 0.1498); on
a second sample (the training fires, out of fold) it keeps half the
gain; on both, three-day-old weather keeps none. What helps most is
the day's own fast weather: vapour pressure deficit, wind, humidity,
temperature and rain alone do at least as well as all fourteen terms
on both samples, and the day-to-day *changes* carry more than the
levels on both. Adding the slow seasonal terms (ERC, 100-hour fuel
moisture) to the fast ones gains nothing. So most of the gain is
news: what tomorrow's weather does that today's did not. A
forecaster can have that part only through a weather forecast, and
how much survives a real one is not measured here.

**Question.** Which weather terms carry the gain, and how fresh must
they be?

**What we ran.** One fit per row below, each E73's boosted trees with
the fire's history (its last three days of growth, age, area) always
in. Gain is the history-only fit's Brier score minus the fit's;
share is of the full weather fit's gain; intervals are 5–95 % over
2,000 resamples of fires.

**Result.**

| Fit: history plus | Weather terms | Brier score | AUC | Gain (5–95 %) | Share of the full gain (5–95 %) |
|---|---|---|---|---|---|
| nothing (history only) | 0 | 0.1498 | 0.864 | | |
| All weather: levels and changes, the day itself (E73) | 14 | 0.1374 | 0.894 | +0.0124 (+0.0029 to +0.0217) | 100 % |
| Levels only | 7 | 0.1446 | 0.886 | +0.0052 (−0.0071 to +0.0170) | 42 % (−122 % to 109 %) |
| Day-to-day changes only | 7 | 0.1404 | 0.888 | +0.0094 (−0.0012 to +0.0184) | 76 % (−14 % to 150 %) |
| Slow terms only (ERC, 100-hour fuel moisture) | 4 | 0.1423 | 0.885 | +0.0075 (−0.0038 to +0.0178) | 61 % (−55 % to 113 %) |
| Fast terms only (VPD, wind, humidity, temperature, rain) | 10 | 0.1329 | 0.897 | +0.0169 (+0.0069 to +0.0258) | 137 % (90 % to 262 %) |
| Slow terms, levels only | 2 | 0.1578 | 0.861 | −0.0081 (−0.0205 to +0.0023) | −65 % (−420 % to 23 %) |
| All weather, one day old | 14 | 0.1507 | 0.875 | −0.0010 (−0.0084 to +0.0063) | −8 % (−129 % to 63 %) |
| All weather, two days old | 14 | 0.1546 | 0.868 | −0.0049 (−0.0152 to +0.0046) | −39 % (−263 % to 38 %) |
| All weather, three days old | 14 | 0.1584 | 0.860 | −0.0087 (−0.0168 to −0.0010) | −70 % (−296 % to 1 %) |

Share of resamples in which the first has the lower Brier score:

| Comparison | Share |
|---|---|
| fast terms over slow terms | 99 % |
| the day itself over one day old | 98 % |
| one day old over history only | 40 % |
| levels over changes | 30 % |

The gate asked for one-day-old weather to keep at least 60 % of the
gain and to beat the history-only fit clearly. It keeps −8 % and
beats history in 40 % of resamples. It fails.

Reading the table:

- *Freshness.* On these fires the gain is gone at one day and
  negative at three (interval −0.0168 to −0.0010). The second sample,
  below, puts one day at half the gain and three days at none.
- *Fast against slow.* The five fast terms alone are the best fit on
  the table, ahead of the slow terms alone in 99 % of resamples and
  ahead of all fourteen together. Adding ERC and fuel moisture to the
  fast terms costs 0.0045. Two slow levels alone are worse than
  history.
- *Levels against changes.* Changes alone keep 76 % and levels alone
  42 %; changes are ahead in 70 % of resamples. Not decisive, and the
  opposite of what I predicted.
- The share intervals are wide because the full gain itself is small
  and its own interval nearly reaches zero; the Brier gains and the
  pairwise shares are the firmer numbers.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes: most of what the fit uses is known the evening before | **failed**: one-day-old weather keeps −8 % |
| 2 | Levels alone keep at least 80 % of the gain, changes alone at most 40 % | **failed**, reversed: 42 % and 76 % |
| 3 | The fast terms alone beat the slow terms alone in at least 70 % of resamples | held: 99 % |
| 4 | Three-day-old weather keeps at least 30 %, and the share falls with age | **failed**: −70 %; it does fall with age |
| 5 | The slow terms' levels alone keep under 30 % | held: −65 % |

**Why I was wrong about persistence (a reading, not a result).**
Weather is persistent, and
that is the point: the part of tomorrow's weather that yesterday's
already tells you is the part the fire's own history already
contains. A fire that grew yesterday under yesterday's weather has
recorded that weather in its growth. What the history cannot hold is
the change: the day the wind gets up or the air dries out. The fit's
gain is that change, which is why "day-to-day changes only" does
better than "levels only", and why a level that is a day old is worth
nothing.

**Questions this raises, and what would answer them.**

1. *How much of the gain survives a real weather forecast?* The gain
   needs tomorrow's fast weather. A day-ahead forecast of
   temperature and humidity is usually good; of wind, less so. Test:
   the fast-terms fit with a real archived day-ahead forecast in
   place of the analysis (HRRR's archive holds each run's forecast
   hours beside its analysis; how far back and how far ahead is for
   the fetch to confirm, and the fetch for the hundred fires is the
   HRRR task DS-018 still lists). Score: the share of the gain kept.
   This is the number that says whether weather belongs in an
   operational forecaster at all. Ticket DS-044.
2. *Is "fast terms only" really better than all fourteen?* It is the
   best of ten fits compared on the same test fires, so its lead over
   the full fit (0.0045) is flattered by the choosing. The safe
   statement is that the slow terms add nothing. A check that costs
   nothing: the same ten fits scored on the training fires out of
   fold (as E79 did). Folded into DS-044.
3. *Does the same hold for the amount?* E73's second gate (how much
   more or less than yesterday) failed with all fourteen terms.
   With the fast changes alone and the target also a change, it may
   do better. Not ticketed: E74 showed the amount cannot beat
   persistence on the map until placement improves.

**What this means.**

- Every weather result in this round that used the day's own weather
  (E73's +0.030 AUC, E74's gated ring, E75's weather-split table) is
  an upper bound on what a forecaster could have. With no weather
  forecast and yesterday's weather instead, between none and half of
  it is left; with weather three days old, none (both samples).
- The fast terms alone are at least as good as all fourteen (both
  samples), and changes carry more than levels (both samples). The
  slow terms *in place of* the fast ones are a different matter: they
  keep 61 % of the gain on the test fires and 93 % on the second
  sample. Their day-to-day changes move with the day's weather too,
  so this does not say the season matters; their two levels alone,
  which is the season, are the worst weather fit on both.
- For the campaign's model this cuts the other way from E68 and E69
  (wind on the right day changes nothing for *where*): for *whether*,
  the day's weather is the only weather that matters, and it has to
  be the right day's. The clock fix (E67, E77) was necessary for
  anything of this kind to show.

**Published results beside ours.** Different fires, target and
scores; context only (`validation/external_benchmarks.json`). The two
next-day benchmarks we hold feed their networks weather as it was on
the day or as forecast: Next Day Wildfire Spread uses gridMET daily
values (the same analysis we use), WildfireSpreadTS adds GFS
forecasts beside gridMET. Neither reports how its score changes with
the age of the weather. WildfireSpreadTS's own table has its best
network at AP 0.372 on vegetation features only and 0.321 with all
features, weather included: there too, adding weather did not raise
the score.

**The second sample (after the run, not pre-registered;
`diag_r9_e80_out_of_fold.py`).** Ten fits compared on one test set,
with a full gain whose own interval nearly reaches zero, invite
over-reading. The same ten fits on the 56 training fires (1,865
days), each fire forecast by fits that had not seen it (five folds by
fire):

| Fit: history plus | Brier score | AUC | Gain | Share of the full gain | Share on the test fires (above) |
|---|---|---|---|---|---|
| nothing (history only) | 0.1670 | 0.840 | | | |
| All weather, the day itself | 0.1503 | 0.880 | +0.0167 | 100 % | 100 % |
| Levels only | 0.1529 | 0.873 | +0.0141 | 85 % | 42 % |
| Day-to-day changes only | 0.1471 | 0.880 | +0.0199 | 119 % | 76 % |
| Slow terms only | 0.1515 | 0.877 | +0.0155 | 93 % | 61 % |
| Fast terms only | 0.1479 | 0.878 | +0.0191 | 114 % | 137 % |
| Slow terms, levels only | 0.1610 | 0.855 | +0.0060 | 36 % | −65 % |
| All weather, one day old | 0.1586 | 0.867 | +0.0084 | 50 % | −8 % |
| All weather, two days old | 0.1654 | 0.849 | +0.0016 | 10 % | −39 % |
| All weather, three days old | 0.1681 | 0.846 | −0.0011 | −6 % | −70 % |

Agreed by both samples: the gain falls with the weather's age and is
gone by three days; fast terms alone are no worse than all fourteen;
changes beat levels; the slow levels alone are the weakest weather
fit. Not agreed: how much is left at one day (half, or none), and how
well the slow terms stand in for the fast ones. The pre-registered
gate (60 % kept at one day) fails on both.

**Disclosures.** Only row counts were printed before the plan was
written. The first version of this write-up drew its conclusions from
the test fires alone and was corrected after the second sample. Ten fits are compared on one test set; the pairwise
resample shares are not corrected for that. "Fast" and "slow" were
fixed in the plan. The intervals resample fires, with their days kept
together.

**Provenance.** Scripts at `d4aff4f`; scikit-learn 1.7.2, seed 0; no
binary; about two minutes.
