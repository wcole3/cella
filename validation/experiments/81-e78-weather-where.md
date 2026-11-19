# E78 — where the weather signal lives · NEGATIVE — weather does not help mainly on the days a fire's history leaves open (its gain is the same on days history calls confidently); the fire-by-fire finding first reported here was overstated (see the correction)

> **Correction, same day (E79).** This write-up concluded that the
> weather helps on the *fires* whose history is a poor guide, from a
> fire-by-fire rank correlation of −0.68 between the history-only AUC
> and the weather's AUC gain. The gain is the weather-aware AUC minus
> the history-only AUC, so the two share their noise and are pushed
> apart by the arithmetic. Measured with one side from a fire's odd
> days and the other from its even days it is −0.38 on 23 fires, and
> which fit is ahead does not carry from a fire's first half to its
> second (11 fires of 23). The table of thirds below has the same
> flaw. Read the "fires, not days" conclusion as a weak tendency, not
> a finding; a forecaster built on it fails
> ([E79](82-e79-follow-the-leader.md)). The day-level result (the
> gate, predictions 1 to 3 and 5) stands. The text below is as first
> written.

_Round 9 (2026-11-19) · no model: E73's two fits (boosted trees on a fire's recent growth; the same plus the day's gridMET weather; fitted on 56 FEDS fires of 2016–2019), 1,279 days of the 44 fires of 2020–2021 sorted by what the history-only fit says · runner `exp_r9_e78.py`, after-the-run table `diag_r9_e78_by_fire.py` · results `exp78_weather_where.json` · pre-registered TEST_PLAN v3.16 · ticket DS-041 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** On 44 unseen fires the day's weather improves a
forecast of "does the fire grow tomorrow" a little (E73); on the
campaign's six fires it improves nothing (E77). The idea tested here:
weather is a tie-breaker, useful on the third of days when the fire's
own record does not settle the matter and useless otherwise. That is
not what the numbers say. The weather's gain is about the same on
days history calls "sure grow" (+0.015 Brier) as on open days
(+0.015), and half that on "sure quiet" days (+0.008); open days
carry 38 % of the gain, not the 80 % predicted. The gate fails and so
do four of five predictions. The one that held is the one that
matters: fire by fire, the weather's gain falls steeply as the
history-only fit gets better (rank correlation −0.68). On the third
of fires where history ranks the days worst, weather helps 9 of 10;
on the third where it ranks them best (AUC 0.93 and up), weather adds
nothing to the ranking and makes the probabilities worse. Pooled,
history ranks the days of the campaign's six at 0.945, inside that
top third's range. Weather is not a tie-breaker for days. It is a
second opinion for fires that do not repeat themselves.

**Question.** Does weather help only on the days a fire's history
leaves open?

**What we ran.** E73's two fits, unchanged. Each of the 1,279 test
days was put in one of three groups by the probability of growth
(0.8 km² or more) that the history-only fit gives it: sure quiet
(under 20 %), open (20 to 80 %), sure grow (over 80 %). In each
group: the Brier score of the history-only fit minus the
weather-aware fit's (above zero means the weather helped), with a
5–95 % interval from 2,000 resamples of fires.

**Result.**

| Days where history says | Days | Share that grew | Brier, history only | Gain from weather (5–95 %) | Share of the gain |
|---|---|---|---|---|---|
| sure quiet | 424 | 12 % | 0.103 | +0.0076 (−0.0014 to +0.0165) | 20 % |
| open | 414 | 50 % | 0.224 | +0.0147 (−0.0081 to +0.0338) | 38 % |
| sure grow | 441 | 86 % | 0.125 | +0.0148 (−0.0024 to +0.0343) | 41 % |
| all days | 1279 | | 0.150 | +0.0124 (+0.0029 to +0.0217) | |

The gate asked for a gain on open days whose interval excludes zero,
and none in the sure groups. No single group's interval excludes zero;
all three point the same way; only the pooled gain is clear of zero
(8 % of the history-only Brier score). The open days' gain is above
both sure groups' in 46 % of resamples: a coin toss.

How many days are open, and what the weather does there:

| Fires | Days | Sure quiet | Open | Sure grow | Gain from weather, all days | on open days |
|---|---|---|---|---|---|---|
| The 44 test fires | 1279 | 33 % | 32 % | 34 % | +0.0124 | +0.0147 |
| The campaign's six (FEDS's record) | 217 | 34 % | 25 % | 41 % | −0.0069 | −0.0322 |

On the campaign's six the weather-aware fit is worse than the
history-only one, and most on the open days.

Fire by fire (28 test fires with ten days and both outcomes), the
rank correlation of the weather's AUC gain with: the history-only AUC
−0.68; the fire's share of open days +0.37; its number of days +0.45.

**The fire-by-fire line as a table (after the run, not
pre-registered).** The same 28 fires in thirds by how well history
alone ranks their days:

| History-only AUC | Fires | Median days | Median final area, km² | Share of days that grew | Weather's AUC gain, median | Weather's Brier gain, median | Fires the weather helps (AUC) |
|---|---|---|---|---|---|---|---|
| 0.43 to 0.82 | 10 | 43 | 166 | 49 % | +0.073 | +0.0245 | 9 of 10 |
| 0.82 to 0.93 | 9 | 51 | 470 | 58 % | +0.045 | −0.0039 | 8 of 9 |
| 0.93 to 1.00 | 9 | 21 | 538 | 48 % | +0.000 | −0.0275 | 3 of 9 |

And both fits on the campaign's six, on FEDS's record:

| Fire | Days | Share that grew | Mean forecast, history | Mean forecast, history + weather | Brier, history | Brier, history + weather |
|---|---|---|---|---|---|---|
| Bear | 50 | 86 % | 79 % | 83 % | 0.081 | 0.060 |
| Brattain | 22 | 36 % | 39 % | 42 % | 0.022 | 0.062 |
| Buck | 34 | 56 % | 56 % | 50 % | 0.213 | 0.260 |
| Chimney | 14 | 86 % | 76 % | 87 % | 0.142 | 0.138 |
| Ferguson | 51 | 49 % | 49 % | 47 % | 0.025 | 0.028 |
| Pier | 46 | 30 % | 34 % | 33 % | 0.068 | 0.068 |
| All six | 217 | 56 % | 55 % | 55 % | 0.084 | 0.091 |

Neither fit is biased on the six (55 % forecast, 56 % observed). The
history-only fit is simply very good on four of them: Brier 0.02 to
0.08 on Brattain, Ferguson, Pier and Bear, against 0.150 on the test
fires. Brattain and Ferguson are a run of growth and then a stop;
"what it did yesterday" is nearly the whole answer, and the weather
term can only add noise. By Brier score the weather helps Bear
clearly and Chimney by a hair. By ranking it helps most on Buck
(+0.09 AUC, E77), the one fire of the six whose history is a poor
guide (0.74), which is the pattern of the table above; its
probabilities on Buck are worse all the same.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | **failed**: no group's interval excludes zero; the gain is not confined to open days |
| 2 | At least 80 % of the gain comes from open days | **failed**: 38 % |
| 3 | Open days' gain above both sure groups' in 90 % of resamples | **failed**: 46 % |
| 4 | Fire by fire, the gain falls as the history-only AUC rises (under −0.2) and rises with the share of open days (over +0.2) | held: −0.68 and +0.37 |
| 5 | On the campaign's six the gain on open days is above zero | **failed**: −0.032 (54 days) |

**Why the idea was wrong, and what replaces it.** I expected the
weather to act where the history fit is unsure of a *day*. It acts
where the history fit is poor on a *fire*. The two are different
because a fire's days are not independent draws: some fires run for
a week and stop, and their record predicts them; others start and
stop with the weather, and their record does not, on any day,
including the days it sounds confident about. On those fires the
"sure grow" calls are wrong often enough for the weather to fix some
of them. That is why the gain in the sure groups is as large as in
the open group.

**Questions this raises, and what would answer them.**

1. *Can a forecaster know, while the fire burns, which kind of fire
   it is on?* The table above sorts fires by a score that is only
   known afterwards. The usable version: the history-only fit's
   running error on this fire so far. Test: on the 44 test fires,
   a forecaster that takes the weather-aware fit's call when the
   history fit's Brier score over the fire's past days is above a
   cut (fixed on the training fires) and the history-only call
   otherwise. It should beat both fits on the whole set, and stop
   losing on fires like Brattain. No new data. Ticket DS-042.
2. *Is it the same on the map?* E75's probability table split by the
   weather fit's call only tied the table split by "grew yesterday".
   If the weather earns its place on the unpredictable fires only,
   the weather split should win there and lose on the others. The
   per-fire skills are on disk (`exp75_probability_rings.json`);
   needs each fire's history-only AUC beside them. Folded into
   DS-042.
3. *What makes a fire's history a poor guide?* Not size (the worst
   third has the smallest fires, median 166 km², but all are over
   50 km² by selection) and not length (the best third is the
   shortest). Wind-driven or grass fires against timber fires is a
   guess; it needs fuel and terrain for the hundred fires (DS-018's
   remaining fetch).
4. *Does this rescue E77's part A?* No. That test needed a weather
   signal on the six fires, and there is almost none to use: it
   improves the ranking on Buck and Bear and nowhere else.

**What this means.**

- The weather result of E73 is real and unevenly spread. Averaged
  over fires it is +0.030 AUC; it is +0.07 on a third of fires and
  nothing on another third.
- The campaign's six fires are poor ground for any test of a weather
  signal, and E65's and E67's small effects on them should be read
  that way. They were chosen by the pack's authors, and they are
  fires that ran and stopped.
- "Use weather when the fire has stopped following its own record" is
  a testable rule, and cheap.

**Published results beside ours.** Different fires, a different
target (next-day active-fire pixels, not whether a fire's area grows)
and different scores; context only
(`validation/external_benchmarks.json`). Both next-day benchmarks we
hold report that most of what their models know is the fire's own
last state. In Next Day Wildfire Spread a network given only the
previous fire mask reaches a PR-AUC of 22.9 % against 28.4 % for the
network with weather, terrain and vegetation, and 11.5 % for
persistence. In WildfireSpreadTS the best score (AP 0.372) uses
vegetation features only, and adding all features, weather included,
lowers the same network to 0.321; persistence is at 0.193. Neither
splits its fires by how predictable they are from their own record.

**Disclosures.** The group counts (424 / 414 / 441 test days;
74 / 54 / 89 for the six) were printed before the plan was written;
no score was. The two tables under "The fire-by-fire line as a table"
were made after the gate failed. The 20 % and 80 % cuts were fixed in
the plan and not varied. The interval is over fires, with their days
kept together.

**Provenance.** Scripts at `cac2b1f`; scikit-learn 1.7.2, seed 0; no
binary; about a minute.
