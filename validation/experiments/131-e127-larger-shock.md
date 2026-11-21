# E127 — a larger daily shock · SCAN ONLY (no gate; one prediction of three failed) — on the 47 training fires the model's map as issued keeps rising with the shock's size: +0.13 to +0.15 at a log standard deviation of 1.0, +0.21 to +0.28 at 1.5, +0.27 to +0.35 at 2.0, on 46 or 47 fires of 47. At 1.5 the map is level with "no growth" and the ensemble still forecasts the right total; at 2.0 it forecasts two thirds to three quarters of the growth

_Round 9 (2026-11-21) · 470 scan runs (47 training fires × two arms × five seeds) · library change `d3c5f39` (reverted after the runs) · runner `exp_r9_e127.py` · results `exp127_rate_noise_wide_scan_scores.json` · plan TEST_PLAN v3.64 · ticket DS-063_

**In short.** E124 gave each simulated fire a random daily jump in
its spread rate and the model's forecast map improved; the larger of
the two sizes tried was the better. Two larger sizes, on the
training fires only: the map keeps improving. At one and a half
times E124's size the map is, for the first time, no worse than
forecasting no growth at all, with the amount of fire still right.
At twice the size it improves further but partly by forecasting
less fire than there was.

**Question.** Where does the gain from the shock stop?

**Result.** Each arm minus the standing runs, fire by fire, on the
47 training fires (tables five-fold by fire): median, fires above.

| Shock (log sd) | Read as | 1 day | 2 days | 3 days |
|---|---|---|---|---|
| 0.5 (E124) | map as issued | +0.063, 47 of 47 | +0.054, 45 of 47 | +0.060, 45 of 47 |
| 1.0 (E124) | map as issued | +0.131, 46 of 47 | +0.142, 45 of 47 | +0.152, 45 of 47 |
| **1.5** | map as issued | **+0.212**, 47 of 47 | **+0.257**, 47 of 47 | **+0.276**, 47 of 47 |
| **2.0** | map as issued | **+0.268**, 47 of 47 | **+0.344**, 47 of 47 | **+0.352**, 46 of 47 |
| 1.5 | model table | −0.0015, 19 of 45 | +0.0010, 24 of 42 | +0.0031, 26 of 40 |
| 2.0 | model table | −0.0010, 20 of 45 | +0.0022, 23 of 42 | +0.0011, 23 of 40 |

Levels, median over fires, and the amount (all windows pooled):

| Runs | Map as issued, skill | Burned cells given exactly zero | Burn share where the map says over 0.9 | Sum of expected growth / sum of true growth | Expected count against true gain (rank correlation) |
|---|---|---|---|---|---|
| Standing | −0.196, −0.233, −0.209 | 0.452, 0.379, 0.325 | 0.350, 0.365, 0.397 | 1.10, 1.24, 1.19 | +0.610, +0.588, +0.507 |
| 1.0 | −0.074, −0.121, −0.076 | 0.401, 0.354, 0.324 | 0.396, 0.413, 0.461 | 1.07, 1.17, 1.08 | +0.623, +0.625, +0.559 |
| 1.5 | +0.013, −0.022, +0.008 | 0.388, 0.363, 0.341 | 0.411, 0.463, 0.491 | 0.96, 1.02, 0.89 | +0.620, +0.612, +0.574 |
| 2.0 | +0.072, +0.080, +0.088 | 0.400, 0.400, 0.395 | 0.412, 0.478, 0.529 | 0.76, 0.76, 0.64 | +0.620, +0.618, +0.562 |

**Predictions, scored.** Written before the runs.

| # | Prediction | Outcome |
|---|---|---|
| 1 | 1.5 is above 1.0 in the map as issued at two leads or more | held: all three |
| 2 | 2.0 is below 1.5 (at a log standard deviation of 2 the median day's factor is 0.14 and most members stall) | **failed**: 2.0 is above at every lead |
| 3 | The model table is no more than 0.003 lower than the standing runs at any lead, for either | held: lowest −0.0015 |

**Why.**

- *Why it keeps rising.* Real fire growth is long-tailed: half of
  all windows are quiet and a tenth of them hold most of the new
  cells (`diag_r9_reach.py`). A lognormal factor of mean one and a
  wide spread gives an ensemble the same shape: most members stall
  on a given day and a few run. Where the standing ensemble put
  0.9, 0.35 to 0.40 burned; at 2.0, 0.41 to 0.53.
- *Why prediction 2 failed.* I took "most members stall" for a
  fault. Against a truth in which most windows are quiet it is
  the right forecast.
- *Why 2.0 is not simply better.* Its expected growth sums to 0.64
  to 0.76 of the truth's: the cap on the spread probability cuts
  the top of the factor's distribution, so the mean falls below
  one. Part of its gain is E90's: forecasting less fire scores
  well against "no growth". The share of burned cells given
  exactly zero rises again (0.40 at every lead). At 1.5 the sum is
  0.89 to 1.02.
- *Why the table does not move.* As in E124: the shock changes how
  sure the map is, not where it puts fire.

**Questions this raises, and what would answer them.**

1. *Does 1.5 hold on unseen fires and what does it cost the pack?*
   Registered as E129.
2. *Would a shock whose size follows the weather do more?* A
   spread that widens on days the index is high: the two proposed
   switches joined.
3. *Does the cap matter at these sizes?* By arithmetic, yes. For
   a member with p0 = 0.1 the factor is cut at 10; a lognormal of
   mean one keeps 0.89 of its mean under that cut at a log
   standard deviation of 1.5 and 0.72 at 2.0 (0.98 and 0.87 for
   p0 = 0.03; 0.99 for p0 = 0.1 at 1.0), though it is over the cut
   on only 1 to 2 % of member-days. Those shares are the size of the shortfall in the
   amount column. Sub-steps for a rate above one would keep the
   mean at one; that is a library feature (see the morning
   report).

**What this means for the library.** Nothing new by itself: the
switch is E124's. It moves the setting worth recommending from 1.0
towards 1.5, pending E129.

**Published results beside ours.** Different fires and scores;
context only (`validation/external_benchmarks.json`). No published
simulator in the file reports a probability score of its own map
(ELMFIRE, Cell2Fire: perimeter overlap on single fires; the pack's
PyTorchFire: Jaccard 0.408 to 0.525; the neural automaton of
Zhenirovskyy and co-authors 2026: 20-day mean IoU 0.52 to 0.74 on
the pack's masks). Learned next-day models report ranking scores
(Next Day Wildfire Spread: PR-AUC 28.4 against persistence 11.5;
WildfireSpreadTS: best average precision 0.372). Ours here: Brier
skill of the model's own map against "no growth" on 47 training
fires, −0.20 to −0.23 standing, +0.01, −0.02, +0.01 with a shock of
1.5.

**Disclosures.** Training fires only; no gate and nothing promoted
by this entry (the runner's table prints its shared promotion line;
the plan promotes nothing). These are the fires the standing
settings were chosen on. The amount column and the reading of 2.0
as partly under-forecasting were made after scoring, on the same
sample.

**Provenance.** 470 runs, two workers, binary `00b1570`.
Pre-registration `00b1570`.
