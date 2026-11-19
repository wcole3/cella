# E74 — a ring that knows when not to grow · NEGATIVE — it still loses to doing nothing on the whole-mask score (2 fires of 37), and so does a ring handed the *true* growth (17 of 37): one day ahead, adding fire to the map only helps if about half the added cells are right, and an even ring places 39 %

_Round 9 (2026-11-19) · no model: rim ring with a fitted amount on the 37 FEDS fires of 2020–2021 that have at least five scored days (1,261 days), fits from the 56 fires of 2016–2019 · runner `exp_r9_e74.py` (`--table` rebuilds the tables) · results `exp74_gated_ring.json` · pre-registered TEST_PLAN v3.11 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** On the hundred-fire set "no growth" beat every ring on
the overlap of everything burned (E72), and E73 found a
weather-aware fit that says fairly well whether a fire will grow
tomorrow. The plan was to let that fit switch the ring's growth on
and off and see whether it then beats doing nothing. It does not: it
is at or above "no growth" on 2 fires of 37. The gate helps the ring
(better than always adding yesterday's growth on 30 fires of 37) and
weather helps the fit on the map (29 of 37), so the pieces work. The
ceiling is what fails: the same ring handed the *observed* growth
every day is above "no growth" on only 17 fires of 37, with a median
difference of −0.001. The amount is not what stands between a ring
and persistence on this score. The arithmetic is short. If the map so
far overlaps the truth at IoU 0.955, adding new cells raises the
overlap only when more than IoU / (1 + IoU) = 49 % of them are
right. An even ring from the edge that moved, given exactly the
right number of cells, gets 39 % of them right.

**Question.** Does a ring that grows only when the weather-aware fit
expects growth beat doing nothing on the whole mask?

**What we ran.** One-day forecasts, night pass to night pass, on the
test fires; every day up to the fire's last detection counts,
including the half on which the fire does not grow. Shape: the rim
ring throughout. Amounts:

| Name | The growth it forecasts |
|---|---|
| No growth | nothing |
| Yesterday's growth | the same as the day before (E72's forecaster) |
| Trees, history | boosted trees' median forecast from the last three days' growth, age and area |
| Trees, history + weather | the same with the day's weather and its change |
| Gated by the weather fit (primary) | yesterday's growth when E73's classifier gives at least an even chance of growth, else nothing |
| Handed the observed growth | the true amount: a ceiling |

**Result.** Median over the 37 fires, with quartiles; the fire grew
on 631 of the 1,261 days.

| Amount | Cumulative IoU | Strict IoU on new fire | Tolerant F1 on new fire | Forecast growth / observed |
|---|---|---|---|---|
| No growth | 0.955 (0.939–0.981) | — | — | — |
| Yesterday's growth | 0.945 (0.927–0.967) | 0.177 (0.153–0.220) | 0.485 (0.396–0.522) | 1.063 (1.008–1.348) |
| Trees, history | 0.949 (0.933–0.974) | 0.148 (0.131–0.166) | 0.438 (0.392–0.500) | 0.734 (0.569–0.876) |
| Trees, history + weather | 0.953 (0.935–0.974) | 0.153 (0.125–0.180) | 0.469 (0.404–0.527) | 0.602 (0.458–0.802) |
| Gated by the weather fit | 0.951 (0.927–0.969) | 0.178 (0.145–0.219) | 0.455 (0.381–0.508) | 1.013 (0.877–1.392) |
| Handed the observed growth | 0.959 (0.940–0.978) | 0.240 (0.204–0.286) | 0.568 (0.503–0.635) | 1.000 (1.000–1.000) |

| Comparison | Score | First ahead | Second ahead | Median difference |
|---|---|---|---|---|
| Gated by the weather fit against no growth | cumulative IoU | 2 | 35 | -0.0101 |
| Yesterday's growth against no growth | cumulative IoU | 0 | 37 | -0.0120 |
| Trees, history + weather against no growth | cumulative IoU | 7 | 30 | -0.0034 |
| Handed the observed growth against no growth | cumulative IoU | 17 | 20 | -0.0008 |
| Gated by the weather fit against yesterday's growth | cumulative IoU | 30 | 4 | +0.0011 |
| | tolerant F1 | 2 | 5 | +0.000 |
| Trees, history + weather against trees, history | cumulative IoU | 29 | 8 | +0.0020 |
| | tolerant F1 | 11 | 4 | +0.007 |
| Trees, history + weather against yesterday's growth | cumulative IoU | 34 | 3 | +0.0068 |
| | tolerant F1 | 12 | 11 | -0.001 |

The gate (at or above "no growth" on cumulative IoU on 60 % of fires;
tolerant F1 not more than 0.02 below "yesterday's growth"): 2 of 37,
fails.

Three things in those tables:

- Every amount forecaster loses to "no growth" on the whole mask,
  and the ordering among them is what one would hope: yesterday's
  growth worst, the gate better, the trees with weather best
  (−0.003), the truth level (−0.001).
- The trees forecast too little in total (0.60–0.73 of the real
  growth). A median forecast of a skewed quantity does that, and on
  this score too little is safer than too much.
- On the new-fire scores the order reverses: yesterday's growth and
  the gate are ahead of the trees (strict IoU 0.18 against 0.15),
  because those scores reward reaching the fire and do not punish
  cells added on quiet days as hard.

**Why the truth cannot win.** Let the issuing map overlap the next
day's truth at IoU *J*. Adding *n* cells of which a share *p* are
truly new burn raises the intersection by *pn* and the union by
*(1 − p)n*; the ratio goes up only if *p > J / (1 + J)*. At the
median *J* of 0.955 that is 0.49. The rim ring handed the observed
growth has a strict IoU on new fire of 0.24, which with the right
count means 39 % of its cells are right. So on a day the fire grows
the ring adds more wrong cells than the score forgives, and the best
it can do is break even. The six campaign fires say the same on
their own truth: there the rim ring handed the area has a strict IoU
on new fire of 0.29 to 0.34, which is 45–51 % right against a
threshold of 46–49 %, and it beat "no growth" by 0.00 to 0.03 (E63).
A forecast one day ahead beats persistence on the whole mask only by
placing more than half of its new fire on the right cells. No
forecaster in this campaign, model or ring, has done that.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails: the gated ring at or above "no growth" on fewer than 60 % of fires | held (2 of 37) |
| 2 | The gated ring above "yesterday's growth" on cumulative IoU on at least 60 % of fires | held (30 of 37) |
| 3 | Handed the observed growth, the rim ring above "no growth" on at least 70 % of fires, by a median under 0.03 | **failed**: 17 of 37, median −0.001 |
| 4 | The trees with weather above the trees on history on more than half the fires | held (29 of 37) |

The plan's reading when (3) fails: cumulative IoU on this truth is
not a usable score for one-day forecasts, and the new-fire scores are
the ones to keep. I would put it differently now that the arithmetic
is written down. The score is usable and it is strict: it says
exactly how good placement has to be before forecasting growth is
better than not forecasting it. That bar (half the new cells right)
is a clear target and nothing here is near it.

**Questions this raises, and what would answer them.**

1. *What would placing half the new cells right take?* The rim ring
   handed the area gets 39 % on this set and 45–51 % on the six
   fires. Depth along the rim is what it lacks (E71), and none of
   slope, wind, fuel, the satellite's heat or the fire's own history
   supplied it. *Follow-up:* the E71 count repeated on the hundred
   fires, where there is enough to learn from and 12-hourly steps to
   learn at; it needs terrain and fuel for the set (a data task) and
   can start with what needs none (the fire's own geometry, the
   12-hourly history, gridMET wind direction against the rim's
   facing).
2. *Is the bar lower further ahead?* At three days *J* is about 0.78
   and the threshold 0.44; the ring's placement also falls with lead.
   E72's three-day numbers (rim ring handed the area 0.807 against
   "no growth" 0.784) say the ring does clear it there. So forecasts
   beat persistence at three days and not at one, which is the
   opposite of where the model's lead over the plain ring lay (E61).
   *Follow-up:* the same threshold table by lead, from E72's results;
   no new runs.
3. *Should a forecast be a probability instead of a mask?* A
   forecaster unsure where the fire goes should say so; a Brier or
   log score would reward a wide, faint ring where IoU punishes it.
   The model already produces a probability map and Round 5 scored
   Brier. *Follow-up:* the rings as probability maps (distance decay
   from the edge that moved), scored by Brier beside persistence.

**What this means.**

- Fitting the amount better does not beat persistence on the whole
  mask. The weather fit is real (E73) and it orders the forecasters
  correctly here, but the ceiling for any ring is "no growth".
- The target for anything that wants to call itself a forecast at
  one day is now a number: more than about half of its new cells on
  ground that burns.
- The same arithmetic explains two older results: why "the last map,
  unchanged" beat both published models' numbers on these fires
  (E62), and why "no growth" beat our model on cumulative IoU on four
  fires of six (E63).

**Published results beside ours.** Different fires; context only
(`validation/external_benchmarks.json`). The published wildfire
forecasts we hold report whole-mask overlap (neural CA: 20-day mean
IoU 0.52–0.74; PyTorchFire 0.41–0.53; ELMFIRE and FARSITE untuned,
Jaccard 0.18 against final scars) and none prints a persistence row.
On this set, one day ahead, persistence scores a median 0.955. By
the arithmetic above a model has to place about half its new fire
correctly to add anything to that; the one published result we hold
that is scored on new fire alone (FireGraphNet, PR-AUC 0.071 against
a distance null's 0.037 at 12 hours) is far from it.

**Disclosures.** One test fire's forecast amounts were printed before
the plan was written, with no map score. The threshold argument was
worked out after the result, to explain prediction 3 failing; it is
algebra, checked against the tables above. Seven of the 44 test fires
have fewer than five scored days and are left out by a rule fixed
before the run. The day's own weather is used.

**Provenance.** Scripts at `0e419a1`; scikit-learn 1.7.2; no binary;
27 s.
