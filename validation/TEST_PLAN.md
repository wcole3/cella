# Wildfire Model Validation — Test Plan (v1)

**Guiding principle: the goal is the best answer, not making the model look
good.** Every rule in this plan exists to prevent us from fooling ourselves.
Where the model fails, the failure is the result — it gets reported, analyzed,
and used to decide what to build next.

This plan is *pre-registered*: metrics, baselines, calibration protocol, and
the parameter search space are fixed here **before** results are collected.
Changing them afterwards requires a new plan version with the change and its
reason logged in §9.

*Reading this for the first time, or not deep in the code?
[ANALYSIS.md](ANALYSIS.md) explains the scores, the baselines, and the
current results in plain language.*

---

## 1. What is under test

The `cella_lib` wildfire model (`WildfireModel`): Alexandridis-style
stochastic CA — per-cell ignition probability `p0 × veg_factor × density`
with exponential wind/slope modifiers, burn duration in ticks, optional
lognormal spotting. Deterministic per seed; scored as seed ensembles.

Out of scope for v1: per-cell wind fields, fuel moisture, suppression. Each
is expected to be a *cause of measured failure* — the point of v1 is to
quantify how far the model gets without them.

## 2. Data

All sources are converted to the canonical scenario format (FORMATS.md).
Truth quality is part of the record: every score table carries the truth's
own `spatial_accuracy_m`.

| Tier | Scenarios | Truth cadence | Role |
|---|---|---|---|
| T0 | Six-fire pack (Bear, Chimney, Pier, Brattain, Ferguson, Buck) | daily | primary development + calibration set |
| T1 | Dogrib 2001 | final perimeter | cross-model benchmark (Prometheus F1 0.74, Cell2Fire 0.83) |
| T2 | PT-FireSprd (Portugal, 80 fires) | ~3-hourly | held-out generalization + junction/reversal stress |
| T3 | GOFER (28 CA fires) | hourly, ±1 km edges | arrival-time / growth-rate scoring; plume + terrain stress |
| T4 | Camp Fire 2018 (NIST points) | sub-hourly | spotting endgame |

### 2.1 Weather inputs: inspect before you compare (added v1.1)

Every comparison — against an observed fire *or* against another fire
model's published score — is only as good as the weather feed behind it.
Round 2 of [experiments/](experiments/README.md) found that our wind
maths was right and our wind *input* was the problem: ERA5 daily domain
means at 0.1–3 m/s leave the wind kernel inert, and on Chimney 2016 they
point the opposite way to the gusts that actually drove the fire. A
convention slip would have looked exactly the same in the score table.
So, **before any weather-driven result is quoted**, the person running the
comparison walks this list and records the answers in
`scenario.json → provenance.weather` (see [FORMATS.md](FORMATS.md)):

1. **Direction convention.** Is the direction the bearing the wind comes
   *from* (weather-report, 0° = north, clockwise — what cella's
   `wind_from_deg` expects) or the direction it blows *toward*? Where is
   0°: north or east? Clockwise or counter-clockwise? Other simulators
   differ (PyTorchFire: toward, 0° = east, counter-clockwise; Prometheus,
   FARSITE, WindNinja: from, 0° = north, clockwise). Write down the
   conversion used.
2. **Grid orientation.** cella assumes row 0 is the northern edge. Prove
   it for each new source with an independent layer — we check the
   LANDFIRE aspect layer against the elevation gradient (cosine ≈ +0.96
   when rows run north→south, ≈ 0 when flipped). Never assume it from
   the file's bounds.
3. **Units and height.** m/s, km/h, knots or mph? 10 m wind (ERA5), 20 ft
   / 6.1 m open wind (FARSITE, US fire weather) or mid-flame wind? A 20 ft
   → mid-flame adjustment is a factor of 2–4; a knots → m/s slip is ×2.
4. **Time averaging.** Hourly values, daily means, or instantaneous
   snapshots? A daily *vector* mean of u/v cancels a wind that swings
   during the day and hides gusts entirely (Chimney: mean 1 m/s from the
   south-west; reported easterly gusts on the run days). Prefer hourly;
   if only daily means exist, say so in `simplifications` and expect the
   wind kernel to be nearly inert.
5. **Space averaging.** ERA5 cells are ~31 km; our domains are 10–30 km,
   so one domain mean is all the data offers. Canyon channelling and
   sea-breeze fronts are invisible at that scale. Record the source
   resolution next to the grid resolution.
6. **Vector mean vs speed mean.** `hypot(mean u, mean v)` is smaller than
   `mean(hypot(u, v))` whenever direction varies across the field. State
   which one the converter took.
7. **Other drivers the comparison model had.** Temperature, humidity,
   precipitation, fuel-moisture codes (FFMC/DMC/DC in Canadian streams),
   suppression records. A model that consumed them is not comparable to
   one fed wind alone; list what each side saw.
8. **Two cheap sanity experiments, run once per new source**, both in
   `scripts/experiments/`: `exp_wind_rotation.py` (a rotated schedule must
   *not* beat the unrotated one — if 90°/180°/270° wins, the convention or
   the orientation is wrong) and the growth-direction alignment in the E12
   shape diagnostic (mean |observed growth direction − wind| should sit
   well below the 90° of "no relationship" on wind-driven fires).

A weather-driven score quoted without these answers on file is a
pre-registration violation, same as reshuffling the holdout.

**Holdout rule:** calibration may use at most 4 of the 6 T0 fires. The
remaining 2 T0 fires and every higher tier are *test-only*: no parameter may
be chosen, directly or indirectly, by looking at their scores. The T0 split
is fixed now, by alphabetical order — **calibration: Bear, Brattain, Buck,
Chimney; holdout: Ferguson, Pier.** Leave-one-fire-out cross-validation
within the calibration four is encouraged; re-splitting to move a
badly-scoring fire out of the holdout is forbidden.

## 3. Metrics (fixed)

Computed by `cella_lib/examples/wildfire_validate.rs` at each observation
time of the truth, as ensemble means:

1. **IoU (Jaccard)** and **Sørensen** of burned sets — the field standard;
   comparable to published baselines.
2. **Miss rate** (observed burned the model missed) and **false rate**
   (model burned that observation didn't) — the two failure directions IoU
   folds together.
3. **Arrival-time MAE** (hours) over cells burned in both, quantized to the
   observation cadence. Primary metric for T3+ where perimeter edges are
   coarse but timing is good.
4. **Burned-area-over-time curves** (recorded in every report JSON).
5. **Growth scores** (added v2.2; `wildfire_smc`'s `growth` block,
   `cella_lib/examples/wildfire_smc/growth.rs`). Scored on the cells that
   burned *during* each window only: target = observed mask minus the
   previous observed mask; forecast growth = forecast minus what the
   forecaster already held burned when the window began (the previous
   observed mask for a forecaster re-seeded from the observation each
   window, its own previous forecast otherwise). Three families: strict
   (IoU, precision, recall); space-tolerant (a cell counts if within the
   truth's stated accuracy, 375 m here, of the other set); time-tolerant
   (one observation step either side; a re-seeded forecaster is not
   credited for being a step late, since it is handed those cells).
   Run summaries are pooled over windows (total hits over total cells),
   which weights each window by how much burned in it. The floor on
   these scores is the **lagged Circle** (yesterday's observed mask grown
   to today's observed area), not persistence, which scores zero on
   growth by construction. Area error is reported separately as
   ln(forecast area / observed area).

6. **Brier skill against "no growth"** (added v3.12 for E75; *primary
   since v3.30, operator's decision of 2026-11-19*). A forecast is a
   probability per cell (a 0/1 map is the special case). Over the cells
   outside the perimeter the forecast was issued from, the sum of
   (probability − outcome)², summed over a fire's forecasts at a lead;
   skill is one minus that over the same sum for "no growth" (which is
   the number of cells that burned). Above zero beats doing nothing; 1 is
   perfect. For a model, the mean over seeds of the per-seed skill. The
   binary writes what is needed per forecast in `lead.probability`.

**Which score is primary (v3.30).** From E91 on, a forecaster is judged
first on metric 6, and first at *three observations ahead* (growth over
three days since the forecast was issued), with one and two reported
beside. Reason, from the audit of the two satellite records of the six
fires ([experiments/92-two-truths.md](experiments/92-two-truths.md)):
one record's day of growth scored against the other's reaches a tolerant
F1 of only 0.65 to 0.75, which the model and the rim ring already
match, so one-day mask scores on these fires cannot separate
forecasters; over three days the records agree at 0.77 to 0.88. The
growth scores of metric 5 stay in every report as secondary scores. A
gap between two forecasters under 0.05 in a one-day mask score on the
six fires is not read as a difference. Gates registered before v3.30
are scored as they were registered.

**Reference rows for metric 6 (v3.30).** On the FEDS fires of 2020–2021:
the distance table of E83 (distance from the edge that moved, split by
whether the fire grew the day before), median skill +0.138, +0.152 and
+0.151 at one, two and three days. A forecaster's gate on those fires
is the one used in E84 to E89 unless its plan says otherwise: above the
reference on at least 60 % of fires with a median gain of at least 0.01.

Ensembles: minimum 3 seeds during development, 10 for reported results;
report the mean and, for reported results, the min–max across seeds. Never
report a best seed.

## 4. Baselines (fixed) — the honesty floor

Every scored run includes, on identical truth:

- **Persistence**: ignition set never grows. Floor of floors — a model below
  this is destroying information.
- **Area-matched radial**: disc grown from the ignition set (chamfer
  distance), area matched to the observed area at every observation time.
  This null has *perfect area calibration* by construction, so beating it is
  evidence of genuine spatial skill: the model knows *where*, not just *how
  much*. Both are computed inside the harness on every run — they cannot be
  forgotten or omitted.

External bars, for context, not as targets to tune toward: neural-CA IoU
> 0.6 at 72 h (same T0 data, calibrated per fire with 10-day assimilation);
Cell2Fire F1 0.83 on Dogrib. *Corrected v2.3:* the neural-CA model is
one network fitted jointly to days 1–10 of all six fires, not per fire;
the "> 0.6" holds on four of the six; and its inputs include LANDFIRE
2022 layers that post-date the fires (E50). The Cell2Fire figure has not
been re-read by us.

**Published results beside ours (added v2.3).** Every results table also
prints what other wildfire spread models report, cellular automaton or
not, wherever a published number exists. The numbers live in
`validation/external_benchmarks.json` (layout in FORMATS.md), each with
its source, its protocol and how it was verified. Rules:

- Same fire and same metric: the published value goes in the same table
  as ours, with a one-word label for how it was fitted (in-sample, held
  out, untuned).
- Different fire or metric: a separate "context" block, never the same
  column.
- Where we can, we also score our own model under the paper's protocol
  (same days, same horizon, the same fitting allowed) so that at least
  one row is like for like.
- A reference simulator we run ourselves enters as a measured row.
- A row whose `verified` field is not "full text read" is printed with
  that caveat.

## 5. Starting-point record (2026-08-14, pre-calibration)

Textbook Alexandridis defaults (p0 = 0.58, burn_duration 5, first-guess
veg_factors, no spotting), all six T0 fires, 3 seeds, final IoU:

| Fire | model | persistence | radial null | arrival MAE (h) | verdict |
|---|---|---|---|---|---|
| Bear_2020 | 0.124 | 0.042 | 0.524 | 86.6 | loses to null |
| Brattain_2020 | 0.196 | 0.007 | 0.435 | 36.2 | loses to null |
| Buck_2017 | 0.143 | 0.138 | 0.616 | 185.8 | barely beats persistence |
| Chimney_2016 | **0.282** | 0.052 | 0.262 | 19.8 | **beats the null** |
| Ferguson_2018 | 0.287 | 0.003 | 0.361 | 103.0 | loses to null |
| Pier_2017 | 0.224 | 0.144 | 0.544 | 84.4 | loses to null |

**The uncalibrated model loses to the area-matched radial null on five of
six fires** — it systematically over-burns (false rates ~0.8+), so its
spatial pattern is currently worth less than "a disc of the right size".
The one exception, Chimney 2016, was the fastest wind-driven fire in the
set: where real spread is strongly directional, even the uncalibrated wind
kernel adds spatial signal. Slow fires (Buck: 185 h arrival MAE) are where
over-spread hurts most — consistent with the missing fuel-moisture /
suppression physics (§7). A quick probe also mapped a percolation cliff on
Bear: p0 0.10 dies (5k cells), p0 0.20 over-burns (212k), the observed 56k
sits in the narrow band between — per-fire sensitivity is high, which is
itself a finding about the model family.

## 6. Calibration protocol

- **Search space (pre-registered):** p0 ∈ [0.05, 0.6]; burn_duration ∈
  {1..20}; per-class veg_factor ∈ [0.1, 2.0] (6 classes); density from
  canopy cover on/off; spotting off, or (p_spot ∈ [0, 0.05], median ∈
  [1, 30] cells, σ ∈ [0.2, 1.0]). `steps_per_hour` is a declared constant
  (50/day), not searched.
- **Objective:** mean IoU across the calibration fires' observation series
  (not final-only — final-only rewards burning everything eventually).
- **Method:** coarse grid search, then coordinate descent; 3 seeds per
  evaluation; budget 500 evaluations per campaign, logged.
- **Two calibration modes, reported separately and labeled:**
  (a) *global* — one parameter set for all calibration fires (the honest
  headline number); (b) *per-fire* — what the published CA papers do; upper
  bound, reported only alongside (a), never alone.
- Calibrated parameter sets are written to
  `validation/results/calibrations/<campaign>.json` with the search log.

## 7. Failure-mode hypotheses (pre-registered)

What we expect to break, per tier — recorded now so the analysis is a check
against predictions, not a story fitted afterwards:

- T0: over-spread on low-wind days (no fuel moisture); stalls at late-fire
  containment lines (no suppression).
- T1 Dogrib: octagonal front-shape artifacts from the 8-neighbor lattice
  under the mid-run wind shift.
- T2 junction fires (Pedrógão): under-prediction of acceleration where
  fronts merge — a memoryless per-cell CA has no mechanism for it.
- T3 Creek: night-time under-spread and mis-timed plume-driven runs —
  growth decoupled from ambient wind.
- T3 Dixie: canyon wind channeling not representable by uniform wind.
- T4 Camp: lognormal spotting kernel cannot reproduce massed ember transport
  across the canyon; urban "non-burnable" fuels stall the front where the
  real fire accelerated.

Each scored tier gets a short written comparison against these predictions
in `validation/results/analysis/`.

## 8. Process rules

1. Any model or converter change → full re-run of every previously reported
   scenario before new numbers are quoted. Reports embed the git hash.
2. All scenarios in a tier get reported, including the bad ones. No
   cherry-picking fires, seeds, days, or metrics.
3. Truth is never edited to fit; suspected truth errors are logged in the
   scenario's provenance and taken upstream.
4. Engine changes remain gated by the existing correctness suite (FNV
   snapshots, thread-equivalence, ≥99 % coverage) — validation runs are not
   a substitute for it.
5. Negative results are kept: rejected calibrations, failed hypotheses, and
   worse-than-null configurations stay in the results directory and the
   analysis notes.
6. Weather inputs are inspected before they are compared (§2.1). The
   `provenance.weather` block in `scenario.json` is filled in for every
   source, and any result quoted against another model or an observation
   names the wind convention, units, height, and averaging on both sides.
   *Added v3.4:* the time base of the truth is checked against an
   independent source before any weather is paired with it. The
   six-fire pack's masks are 34 hours later than the stamps its first
   conversion gave them (E67). *Amended v3.14:* since E77 the pack's
   files carry the real times (scenario format 3) and no runner names
   a shift; the binary refuses one on a re-stamped scenario. A number
   from before E77 is re-made from the kept copy
   (`CELLA_PACK_CLOCK=v2`). The check itself stays for every new
   truth source.
7. No input may post-date the event it is used to predict (added v2.1).
   A fuel, vegetation or canopy layer mapped after a fire carries that
   fire's scar. Every static layer's version and mapping year go in
   `scenario.json` provenance and are checked against the fire's dates;
   a result on a layer that fails the check is labelled as such wherever
   it is quoted.
8. A mechanism is checked by running it before an experiment is
   registered on it (added v2.10). What a code path does is read from
   its output on a real scenario, not from its comments or its name.
   E58 spent 60 runs on a switch that could not act, because "rebuilt
   from the observation" was taken from a comment.
9. The default forecast mode is a baseline, not a path (added v2.13).
   Every runner names the forecast mode it runs instead of leaning on
   the binary's default, so a later change of default moves no reported
   number. Earlier modes stay runnable and keep their tests. A new
   method is judged on the same scores and against the same nulls as
   the default; it does not have to be built on top of it, and a method
   that shares none of its machinery (a different model family, a
   statistical forecaster, a reference simulator) is in scope.
10. A finding that was not the registered gate is checked on a second
   sample before it is written up as a finding (added v3.19). The
   second sample is whatever does not share noise with the first: the
   training fires forecast out of fold, a fire's odd days against its
   even days, the other half of the fires. A relation between a score
   and a difference that contains the same score is never read off
   one sample. E78's fire-by-fire correlation (−0.68; −0.38 once the
   two sides stopped sharing days) and E80's "yesterday's weather
   keeps none of the gain" (half, on the training fires) were each
   written up and corrected the same day.

## 9. Plan changelog

- v3.68 (2026-11-21, after E130's scan is scored; before any run
  of this floor outside the training fires): E130's arm against
  E128's gate (ticket DS-063).

  *What E130's scan found (47 training fires):* with the floor at
  0.0005 the map as issued gains +0.083, +0.097, +0.090 (45–47 of
  47); fire by fire it is +0.027, +0.028, +0.028 above the floor
  at 0.002 (40–42 of 47), a larger step than 0.002 was above 0.005
  (+0.014 to +0.016): E130's prediction 1 failed on its size. The
  total forecast is 0.92, 1.04, 0.99 of the truth; 0.17 of final
  members are within a quarter of the floor; the model table is
  within 0.001 of the standing runs.

  **E131 — the floor at 0.0005 on unseen fires.** `f0005` on the
  fires of 2020–2021, five seeds (220 runs), read against the
  standing runs and against E128's `f002`. Tables from E130's scan
  runs. Runner `exp_r9_e131.py`. *Gate (E128's):* the map as
  issued gains at least +0.02 at the median and is above the
  standing runs on 60 % of fires at two leads of three or more,
  and the model table is no more than 0.003 lower at any lead.
  *Predictions:* (1) the gate passes; (2) the map as issued is
  above `f002` fire by fire on at least 60 % of fires at every
  lead; (3) the sum of expected growth over the sum of true growth
  is between 0.88 and 1.10 at every lead; (4) the share of burned
  cells given exactly zero is above `f002`'s at every lead. *What
  a pass with (2) and (3) held would mean:* the floor proposed as
  the default is 0.0005, not 0.002. The run starts only if it can
  before 07:10; if it is not scored by the morning report it is
  reported as not scored.

- v3.67 (2026-11-21, after E128 and E129 are scored and the
  speculative library commits are reverted; before any run with
  this prior): one more value of E128's floor, on the training
  fires only (ticket DS-063).

  *What E128 found:* the map as issued gains +0.046, +0.048, +0.041
  with the floor at 0.005 and +0.063, +0.063, +0.057 at 0.002 on
  the 47 training fires; at 0.002 the gate passes on the fires of
  2020–2021 (+0.050, +0.080, +0.079) and the pack's five fires
  agree. The share of final members within a quarter of the floor
  is 0.47, 0.34, 0.27 at 0.02, 0.005, 0.002; the ensemble's total
  forecast is 0.97 to 1.09 of the truth at 0.002. E128's
  prediction 3 (no further gain below 0.005) failed.

  **E130 — the floor at 0.0005.** One arm, `f0005`, on the 47
  training fires, five seeds (235 runs); every other setting
  E128's. A scan: no gate, nothing promoted. Runner
  `exp_r9_e130.py`, prior file `priors/p0_floor_00005.json`.
  *Predictions:* (1) the map as issued is above `f002` fire by
  fire at the median at every lead, by less than `f002` was above
  `f005` (under 0.015); (2) at least 0.15 of final members are
  still within a quarter of the floor; (3) the sum of expected
  growth over the sum of true growth stays between 0.90 and 1.10
  at every lead; (4) the share of burned cells given exactly zero
  is above `f002`'s at every lead; (5) the model table is within
  0.003 of the standing runs at every lead. *What it is for:* to
  say whether 0.002 is near the end of the gain or a point on a
  slope, before a default is proposed.

- v3.66 (2026-11-21, after E127's scan is scored and while E128
  runs; before any run of the shock at 1.5 outside the training
  fires): the gated run E127's entry left for later (ticket
  DS-063).

  *What E127's scan found (47 training fires):* the map as issued
  gains +0.212, +0.257, +0.276 with a shock of log standard
  deviation 1.5 and +0.268, +0.344, +0.352 with 2.0 (46 or 47
  fires of 47; 1.0 gave +0.131, +0.142, +0.152); the model table
  within 0.003 either way. E127's prediction 2 (2.0 below 1.5)
  failed. *Checked after scoring, same sample:* the ensemble's
  expected growth summed over all windows is 1.10, 1.24, 1.19 of
  the truth's in the standing runs, 1.07, 1.17, 1.08 at 1.0, 0.96,
  1.02, 0.89 at 1.5 and 0.76, 0.76, 0.64 at 2.0. By arithmetic the
  driver's cap of one on the spread probability keeps 0.89 of a
  mean-one lognormal's mean at 1.5 and 0.72 at 2.0 for a member
  with p0 = 0.1. 2.0's further gain is in part less fire; 1.5 is
  the candidate.

  **E129 — the shock at 1.5 on unseen fires.** *Arm:* `s15`
  (E127's), on the fires of 2020–2021 (220 runs) and the pack at
  120 m (25 runs, not a gate), read against the standing runs and
  against E124's `s10` (its runs, linked). Tables from E127's scan
  runs. Runner `exp_r9_e129.py`. *Gate (E124's):* the map as
  issued gains at least +0.02 at the median and is above the
  standing runs on 60 % of fires at two leads of three or more,
  and the model table is no more than 0.003 lower at any lead.
  *Predictions:* (1) `s15` is above `s10` in the map as issued
  fire by fire on at least 80 % of fires at every lead; (2) the
  median level of the map as issued is at or above −0.05 at every
  lead (`s10`: −0.033, −0.135, −0.096); (3) the sum of expected
  growth over the sum of true growth is between 0.85 and 1.15 at
  every lead; (4) the model table's median change from the
  standing runs is within 0.003 at every lead; (5) on the pack the
  model table loses at least as much as under `s10` (median at or
  below −0.007 at two leads or more); (6) the gate passes. *What a
  pass with (3) held would mean:* 1.5 is the setting recommended
  with the option on FEDS-like inputs; (5) held keeps the default
  off.

  *Also, not a gate:* E128's promoted arm on the pack at 120 m (25
  runs), reported beside E128's result. *Order:* E129's test
  fires, E129's pack, E128's pack; E129 starts only if it can
  before 06:25, and a run not made is reported as not made. The
  reach pilot of v3.65 is dropped for these (not run).

- v3.65 (2026-11-21, after E125 and E126 are scored and while
  E127's scan runs; before any run with either prior): one more
  experiment on the model's own settings, not on the library
  (ticket DS-063).

  *What was found first (no model run; `diag_r9_clamp.py`,
  `exp_r9_e128.py --floor`):* (a) the driver caps a member's spread
  probability at one. With E122's and E125's weather rate the
  product of a final member's p0 and exp(gain × index) reaches one
  in 0.3 to 0.5 % of member-windows and a half in 2 % (training
  and test fires, own weather and GFS): the cap is not what keeps
  the model from the days of long reach (`diag_r9_reach.py`: a
  quarter to a third of a day's new cells lie beyond twelve
  cells); the rate seldom gets near it. (b) In the standing runs a
  fire's final members sit on the floor of the p0 prior (0.02,
  E90): 0.32 are within a tenth of it and 0.47 within a quarter on
  the 47 training fires, 0.35 and 0.51 on the fires of 2020–2021;
  on 22 of 47 and 24 of 44 fires over half of the members are
  within a quarter. With the weather rate 0.27 and 0.40 (training),
  0.29 and 0.42. The earlier diagnostic had the model's median
  forecast of a window's growth two to three times the truth's
  with the totals right (1.07 to 1.24), and half of all windows
  quiet. A floor of 0.02 at twelve ticks a day is a chance of about
  one in five (1 − 0.98¹²) that a cell alight all day lights a given
  neighbour, before wind, slope and fuel.

  **E128 — a lower floor again.** *Question:* does the model's map
  improve when the spread probability's prior reaches lower?
  *Arms:* `f005`, floor 0.005, and `f002`, floor 0.002; ceiling
  0.6, log-uniform, every other gene and setting E94's (members
  weighed on the amount, which E92 added after E90 found that a
  lower floor alone under-forecasts). No switch of E122 to E124 is
  on. Runner `exp_r9_e128.py` (E123's machinery), prior files
  `priors/p0_floor_0005.json`, `priors/p0_floor_0002.json`.
  *Scan:* both arms on the 47 training fires, five seeds.
  *Promotion (fixed here):* the arm with the larger mean over
  leads of the median change in the map as issued, if above zero.
  *Gate, on the fires of 2020–2021 (E123's):* the promoted arm's
  map as issued gains at least +0.02 at the median and is above
  the standing runs on 60 % of fires, at two leads of three or
  more; and the model table is no more than 0.003 lower at any
  lead. *Predictions:* (1) in the scan the share of final members
  within a quarter of the floor is under 0.30 in both arms (the
  floor stops binding); (2) the map as issued rises at every lead
  in the scan for `f005`; (3) `f002` is within 0.01 of `f005` at
  every lead (no further gain); (4) the model table moves by less
  than 0.003 either way at every lead on the test fires (size, not
  information); (5) the share of burned cells given exactly zero
  rises (the cost: quieter members reach less far); (6) the gate
  passes. *What a pass would mean:* the standing prior's floor is
  lowered (a settings change in the example; no library change).
  *A failure with (1) held:* the members want a lower rate than
  the floor allowed and the map does not gain from it; the
  over-forecast of quiet windows is not the floor.
  *Order:* the scan, the test fires, then the reach pilot
  (`pilot_r9_reach.py`, unregistered, five campaign fires at 12 and
  50 ticks) if it can start before 06:05; a run not made is
  reported as not made. The pilot's prior at 50 ticks keeps the
  0.02 floor, which per day is four times the floor at 12; that is
  a confound known before it runs.

- v3.64 (2026-11-21, after E122 and the scans of E123 and E124,
  before any run named here): the weather rate fed with a forecast,
  the three switches together, and a larger shock (ticket DS-063).

  *What is known (training fires only for E123 and E124; their test
  runs have not started):* E122 passed its gate with the window's
  own weather (model table +0.0061, +0.0075, +0.0051 on the fires
  of 2020–2021). E123's scan promotes `b8_q10` (map as issued
  +0.040, +0.041, +0.017; the other arms fall at two and three
  days). E124's scan promotes `s10` (map as issued +0.131, +0.142,
  +0.152 on 45 to 47 of 47 fires; `s05` +0.063, +0.054, +0.060;
  model table within 0.001 either way; the expected count's rank
  correlation rises with s, against E124's prediction 3).

  **E125 — the weather rate fed with what is on hand at issue.**
  *Question:* E122's index was the window's own weather. Does the
  gain survive a forecast? *Arms* (the gain a gene on [0, 3], as
  E122's promoted arm): `gfs`, E115's anomaly form (the gridMET
  day before issue plus the change the GFS run on hand expects; the
  night before where a GFS value is missing), and `night`, the
  gridMET day before issue at every lead. The run steps a window
  under the one-day-ahead value and the lead forks under the two-
  and three-day ones. Coefficients are E122's. Reference arm:
  E122's `gene` runs (`own`), not rerun. Runner `exp_r9_e122b.py`.
  *Checked before this was written (rule 8; no model run):* the
  files are built; the own-weather index rebuilt by the same code
  equals E122's file; the GFS form fell back for 11 of 10,938
  window-leads; on the training fires its correlation with the
  window's own index is +0.94, +0.91, +0.90 at one, two, three
  days, the night before's +0.84, +0.68, +0.57.
  *Predictions:* (1) in the scan `gfs` is above the standing runs
  in the model table at every lead; (2) on the test fires `gfs`
  keeps at least two thirds of `own`'s change at one day and less
  of it at three days than at one; (3) `night` keeps at least half
  at one day and under a third at three; (4) the gate passes for
  `gfs`; (5) it fails for `night`.
  *Scan:* both arms on the 47 training fires (their tables are
  needed for the test fires either way). *No promotion:* both arms
  go to the fires of 2020–2021 and each is read against E122's
  gate (the model table's change over the standing runs at least
  +0.003 at the median and above zero on 60 % of fires, at two
  leads of three or more). Two arms are two chances; a pass by
  `night` alone would be read as chance. *What a pass by `gfs`
  would mean:* the weather rate is usable at issue, and the library
  change is proposed on that evidence instead of a bound. *A
  failure:* the switch stays a bound, proposed as an interface
  only.

  **E126 — the three switches together.** One arm, `all`: E122's
  `gene` (the window's own weather), E123's `b8_q10` and E124's
  `s10` in one run; training fires, the fires of 2020–2021, the
  pack at 120 m. Read against the standing runs and against each
  switch alone (their own runs, linked). Not a gate (v3.63).
  Runner `exp_r9_e126.py`.
  *Predictions:* (1) in the scan the map as issued under `all` is
  above each switch alone at every lead (they act on different
  errors: the amount's spread, the zeros, the day's level); (2)
  the model table's change under `all` is within 0.002 of `rate`
  alone at every lead on the test fires; (3) the share of burned
  cells given exactly zero is at or below `rim` alone at every
  lead; (4) the map as issued is still below zero skill at the
  median at every lead on the test fires.

  **E127 — a larger shock.** E124's best arm was the top of its
  range. Two more values, s = 1.5 and 2.0, on the 47 training fires
  only: no gate, and nothing is promoted to the test fires by this
  entry; a value that leads here is a candidate for a later gated
  run. Run last, 2.0 first, as time allows; an arm not run is
  reported as not run. Runner `exp_r9_e127.py`.
  *Predictions:* (1) s = 1.5 is above s = 1.0 in the map as issued
  at two leads or more; (2) s = 2.0 is below s = 1.5 (at a log
  standard deviation of 2 the median day's factor is 0.14 and most
  members stall); (3) the model table is no more than 0.003 lower
  than the standing runs at any lead for either.

  *All three:* E94's filter settings, 32 members, three days of
  lead, five seeds; with every switch off the binary reproduces
  three standing reports before a batch starts.

- v3.63 (2026-11-20, while E122's scan runs and before any model
  run with either change): two more speculative changes to the
  library, on the model's map as issued (ticket DS-063).

  *What was found first (diagnostics on the standing runs and
  FEDS's truth, no new run; `diag_r9_old_rim.py`):* on the 47
  training fires the model's map as issued has Brier skill −0.14,
  −0.14, −0.09 against "no growth" at one, two, three days; with
  its ten probability columns recalibrated, +0.12 to +0.16. Where
  it says over nine in ten, 0.39 to 0.45 burn. Of the cells that
  burn, 0.51, 0.43, 0.39 had a probability of exactly zero (0.53,
  0.47, 0.44 on the fires of 2020–2021). At one day 0.09 of those
  are within a kilometre of the moving edge and 0.67 are over two
  kilometres from it. From the truth alone: 0.02 of a window's new
  cells are unburnable in the model's fuel map; 0.24 are nearer the
  stalled edge than the moving one (0.31 and 0.23 in two halves of
  the fires); 0.23 are nearer the moving edge and over a kilometre
  from it. A cell within one cell of the stalled edge burns in the
  next window 0.065 of the time, beside the moving edge 0.48 (0.077
  and 0.44; 0.055 and 0.51 in the halves), the ratio about one in
  seven out to a kilometre. The default seeding puts the stalled
  edge out; a twelve-tick day caps a member's run at 1.5 km.

  **E123 — the stalled edge relit with a small probability.**
  *The change:* `WildfireDriver::old_rim_light` (q) and
  `old_rim_block` (b): under recent-rim seeding the stalled rim is
  cut into b × b cell blocks and each stays lit with probability q,
  drawn per member; q = 0 draws nothing. *Arms:* b = 8 with q =
  0.10 and 0.25; cell by cell with q = 0.05. Runner
  `exp_r9_e123.py`.
  *Predictions:* (1) every arm lowers the share of burned cells
  given exactly zero at every lead in the scan; (2) every arm's
  median change in the map's skill is above zero at every lead in
  the scan; (3) the scan promotes `b8_q10`; (4) the gate fails on
  the size of the gain: the promoted arm's median change is between
  +0.005 and +0.02 at one day on the test fires (a cell beside a
  relit stretch gains about 0.15 of a squared error when it burns
  and the fifteen that do not each lose a little); (5) the model
  table changes by less than 0.003 at every lead (its distance rows
  are counted from the moving edge and already separate the two).

  **E124 — a daily rate shock per member.** *The change:*
  `WildfireDriver::rate_noise_sd` (s): each day a member's spread
  probability is multiplied by a lognormal factor of mean one and
  log standard deviation s, a stateless draw from the member's seed
  and the day; s = 0 draws nothing. *Arms:* s = 0.5 and 1.0. Runner
  `exp_r9_e124.py`.
  *Predictions:* (1) both arms raise the map's skill at every lead
  in the scan, s = 1.0 by more; (2) the burn share where the map
  says over nine in ten rises with s; (3) the expected count's rank
  correlation with the true gain falls with s (the shock is noise
  on the amount); (4) the gate passes for the promoted arm; (5) the
  share of burned cells given exactly zero falls by less than 0.05
  at one day (a twelve-tick day still caps the run).

  *Both:* E94's filter settings, 32 members, three days of lead,
  five seeds; reference: the standing runs. *Checked before this
  was written (rule 8):* the diagnostics above; the changed code
  compiles and the driver's tests pass; with every switch off the
  binary must reproduce three standing reports before a batch
  starts (`exp_r9_e122.py --check`). *Scan:* every arm on the 47
  training fires. *Promotion, fixed here:* per experiment, the arm
  with the larger mean over leads of the median change in the map's
  skill as issued, fire by fire; promoted only if above zero. *The
  gate, the fires of 2020–2021:* the promoted arm's change in the
  map's skill as issued is at least +0.02 at the median and above
  zero on at least 60 % of fires at two leads of three or more, and
  the model table (E105's pipeline, tables from the arm's own
  training runs) is no more than 0.003 lower at the median at any
  lead. The pack's five fires at 120 m: reported, not a gate.
  *Then, not registered as a gate:* the promoted settings of E122
  to E124 together in one run, against each alone. *What a pass
  would mean:* the switch is proposed for the library with its
  default off. *A failure:* reported with its size; a change that
  helps the map and hurts the table is not proposed.

- v3.62 (2026-11-20, after E121, before any model run with the
  index): a spread rate that follows the weather, inside the model;
  the first speculative change to the library (ticket DS-063).

  **E122 — does the model forecast better when its spread rate
  follows the weather?** *Standing:* the operator approved
  speculative changes to `cella_lib` on 2026-11-20, to see whether
  a change would help, reverted after. The change is committed
  (the batch rule asks for a binary built from a clean commit),
  run, and reverted by a second commit; a proposal goes to the
  operator either way. *Question:* the cellular model's spread
  probability is a member's gene times a slow decay; the weather
  schedule carries wind alone. The amount is the largest lever
  found (+0.08 if known, E97), weather is worth +0.005 to +0.013 to
  the no-model mean on FEDS (E106, E115), and the model's expected
  count orders a fire's days no better than yesterday's growth
  (E101). Does a weather-following rate make the model's map a
  better input? *The change:* `wildfire/driver.rs` reads a forcing
  key `rate_index` (z) and a gene `rate_gain` (g) and multiplies the
  spread probability by exp(g z); with no index the factor is
  exactly 1. The example reads z per wind window from a file beside
  the scenario (`SMC_RATE_INDEX`) and can make g a gene
  (`SMC_RATE_GAIN_MAX`). *The index:* a ridge regression of
  log(advance + 0.5 cells) on the day's gridMET VPD, wind speed,
  minimum humidity, maximum temperature and log rain, each from its
  fire's mean, on the 47 FEDS training fires (out of fold by fire
  for those fires); z is the fitted weather part, clipped to ±1.5.
  The window's own weather at every lead: a bound, as E106's.
  *Arms:* `fixed` (g = 1) and `gene` (g on [0, 3]), E94's filter
  settings, 32 members, three days of lead, five seeds; reference:
  the standing runs. Runner `exp_r9_e122.py`. *Checked before this
  was written (rule 8), `--check` and `--build`, no model run with
  the index:* the changed binary with the index off reproduces
  three standing reports to the last digit; out of fold, z orders a
  training fire's days by their advance at a median rank
  correlation of +0.42 (above zero on 40 of 47), a fire's top third
  of days by z advancing 11 times its bottom third; z has standard
  deviation 0.36 (5th to 95th percentile −0.57 to +0.58, a factor
  of 0.57 to 1.8 at g = 1). A first index (Poisson regression) was
  dropped on this check: its coefficients changed sign between
  folds. *Scan:* both arms on the 47 training fires, read five-fold
  by fire with E105's pipeline (tables and fits from the arm's own
  runs). *Promotion, fixed here:* the arm with the larger mean over
  leads of the median change in the model table's skill against the
  standing runs, fire by fire; promoted only if that mean is above
  zero. *The gate, the fires of 2020–2021:* the promoted arm's
  change in the model table clears E104's bar (median at least
  +0.003, above zero on at least 60 % of fires) at two leads of
  three or more. The pack's five fires at 120 m: reported, not a
  gate (E118). *Also read:* the rank of the model's probability
  under the no-model mean; the within-fire rank correlation of the
  model's expected count with the true gain (E101's measure); the
  no-model mean with the window's own weather beside it.
  *Predictions, written before the scan:*
  (1) The expected count's rank correlation with the true gain is
  higher than the standing runs' at two leads or more in the scan,
  for both arms.
  (2) The promoted arm's median change in the model table is above
  zero at every lead in the scan.
  (3) The scan promotes `gene`.
  (4) The change is larger at three days than at one, in the scan
  and on the test fires.
  (5) The gate fails: the bar is cleared at no more than one lead
  (the filter already follows the amount a day ahead; FEDS's truth
  limits what the model's map adds, E118).
  (6) On the test fires the model table with the index stays below
  the no-model mean with the window's own weather at every lead.
  *What a pass would mean:* the rate index is proposed for the
  library and the GFS forecast replaces the window's own weather
  (E115's anomaly form). *A failure:* missing weather is not what
  limits the model's amount, or the table reading already recovers
  it; the change is not proposed.

- v3.61 (2026-11-20, after E120, before the scan or any score of a
  crossed fit): what a fit taught by filed perimeters lacks (ticket
  DS-062).

  **E121 — the label or the history?** *Question:* a fit taught by
  FEDS finds weather in either truth and a fit taught by the filed
  perimeters finds none (E119). The two are shown different labels
  (the class of the window's growth as each record dates it) and
  different history terms; the weather terms are identical. Which of
  the two keeps the filed-perimeter fit from learning weather?
  *Design:* no model run; E119's pairs. Four logistic fits on the
  training pairs, crossing whose history terms a row carries with
  whose label: SS (E119's second fit), SF (second record's history,
  FEDS's label), FS, FF (E119's pair-taught FEDS fit). Class edges
  from the record that gives the label. Each scored as E119 on the
  second record's side of the held pairs and on FEDS's side. The
  weather's worth as E119 (own weather over night before, both
  logistic, in the mean with yesterday's share). Runner
  `exp_r9_e121.py`. *Checked before this was written (rule 8),
  `--check`, no crossed fit scored:* the two sides' weather terms
  are equal to the last digit; their history terms correlate +0.65
  to +0.98 (the four weakest +0.65 to +0.71); the two records put a
  window in the same class in 50 %, 58 %, 60 % of the training
  pairs at one, two, three days (within one class 85 %, 93 %, 95 %);
  SS and FF equal E119's results. *Already seen:* E119 and E120,
  both samples. *Second sample:* `--scan`, five-fold by fire inside
  the 38 fires of 2017-2019. *The reading, fixed here:* per truth
  and sample, the label's effect is the mean over leads of half of
  (SF + FF − SS − FS) in median worth, the history's effect half of
  (FS + FF − SS − SF). "The label" if the label's effect is positive
  and at least twice the size of the history's on both truths in
  both samples; "the history" for the converse; otherwise "neither
  alone". *Predictions, written before the scan:*
  (1) SF's worth is above SS's at two leads or more on the second
  record's truth, in both samples.
  (2) FS's worth is below FF's at two leads or more on the second
  record's truth, in both samples.
  (3) The reading is "the label".
  (4) No fit with the second record's label clears E104's bar at
  more than one lead, on either truth, in either sample.
  *What a failure would mean:* if the history carries it, the filed
  record dates growth well enough and it is what the fit knows of
  the fire's past that crowds the weather out; re-dating filed
  perimeters (E119, question 2) would then not help.

- v3.60 (2026-11-20, after E119, before the scan or any score of an
  updated arm): FEDS's weather lesson applied to the second record's
  own fit (ticket DS-062).

  **E120 — can the second record's own forecaster be given the
  weather?** *Question:* a fit taught by FEDS finds weather worth
  +0.0024, +0.0035, +0.0048 marked on flights, a fit taught by the
  second record finds none, and the second record's own fit without
  weather is still 0.003 to 0.007 ahead of the carried fit with it
  (E119). Is there a forecaster with both? *Design:* no model run;
  E119's pairs, the second record's side. Class probabilities p ∝
  p_S(history, night-before weather) × p_F(window weather) /
  p_F(night-before weather): p_S is the second record's own logistic
  fit (E119's reference); the two p_F are logistic fits taught by
  the 47 FEDS training fires, all forecasts, their classes cut at
  the second record's class edges, evaluated on the second record's
  forecast. No parameter is fitted to the second record's weather
  and none is tuned. Mixed over the second record's tables and
  averaged with yesterday's share, as every mean since E105. Two
  arms: the ratio from the window's own weather (a bound) and from
  E115's GFS anomaly form (a forecast). Runner `exp_r9_e120.py`.
  *Checked before this was written (rule 8), `--check`, nothing
  scored:* the reference arms equal E119's scorer to the last digit;
  under the second record's edges every class is populated in the
  FEDS forecasts (the thinnest 76 of 1681 at one day); the update
  moves a median 0.09 of a forecast's probability between classes
  (90th percentile 0.20 to 0.25, largest 0.79). *Already seen:*
  E119, every configuration, both samples. *Second sample:*
  `--scan`, five-fold by fire inside the 38 fires of 2017-2019
  (filed perimeters; the FEDS fits leave the held fires out). *The
  gate, the fires of 2020-2021:* an arm's gain over the second
  record's own mean with night-before weather clears E104's bar
  (median at least +0.003, above zero on at least 60 % of fires) at
  two leads of three or more; read for each arm. *Predictions,
  written before the scan:*
  (1) The own-weather update's median gain is above zero at every
  lead in both samples.
  (2) Its gate fails: it clears the bar at no more than one lead on
  the test fires, missing on the share of fires, as the carried fit
  did in E119.
  (3) The GFS update's median gain is within 0.002 of the own-
  weather update's at every lead on the test fires.
  (4) The own-weather update's median gain is below the same FEDS
  fits' worth on FEDS for these fires and nights (+0.0016, +0.0038,
  +0.0042, E119) at two leads of three or more.
  *Stated risks:* the ratio assumes the weather acts on the class
  odds the same way whatever the history says, and that a class cut
  at the same advance means the same thing in the two records
  (FEDS's growth is a tenth larger). The FEDS fits see FEDS's
  history terms in training and the second record's at the forecast.
  18 to 26 fires a cell; prediction (2) is a guess at a margin.
  *Stop rule:* none. *What each outcome means:* the gate passing on
  the GFS arm gives the second record a forecaster that reads a real
  weather forecast and beats its own best; passing only on the own-
  weather arm says the lesson carries and the forecast loses it;
  failing with positive medians says weather is worth something
  small on flown perimeters that 21 fires cannot pin down; medians
  at zero or below say the two fits do not combine this way, and
  E119's worth lives only inside the carried fit.

- v3.59 (2026-11-20, after E115, before the scan or any score of a
  paired configuration): the weather's worth on the same fires and
  nights in both records (ticket DS-062).

  **E119 — is the weather's worth on FEDS the record, the sample, or
  the nights?** *Question:* with one fitting method, the window's
  own weather is worth +0.008 to +0.013 over the night before's on
  FEDS and nothing on the second record, in two samples of each
  (E115's control, not registered). The two sides differ in the
  record, in the training sample (about 1600 forecasts a lead
  against 340) and in the fires and nights scored. *Design:* no
  model run. A forecast is a pair: the second record's regular
  forecast (E114's runs) and the standing FEDS forecast of the same
  fire, issue night and window, both with GFS inputs: 1031 pairs on
  38 fires of 2017-2019, 1271 on 34 fires of 2020-2021. The
  weather's worth is the mean of the amount forecast and yesterday's
  share with the window's own weather minus the same with the night
  before's, both amount fits logistic; E115's anomaly form is read
  beside it. Six configurations (truth and tables / what the class
  fit is trained on): **F_full** FEDS on the test pairs / the 47
  FEDS training fires, all forecasts; **F_pair** FEDS / the FEDS
  side of the training pairs; **S_own** the second record on the
  same pairs / its side of the training pairs; **S_cross** the
  second record / the fit from the 47 FEDS fires; **S_crossp** the
  second record / the fit from the FEDS side of the training pairs;
  **F_cross** FEDS / the fit from the second record's side. A fit
  carried to the other record brings its class edges; the tables it
  is mixed over are counted on the scored record's training pairs
  classed with those edges. Runner `exp_r9_e119.py`. *Checked before
  this was written (rule 8), `--check`, no weather arm of a paired
  configuration scored:* the scorer reproduces E115's control on the
  second record to the last digit (67 fire-leads). Over a window the
  two records give the same answer to "does it grow" in 76 %, 85 %,
  90 % of the training pairs and 82 %, 89 %, 92 % of the test pairs
  (one, two, three days); where both grow the correlation of log
  growth is +0.80 to +0.90 and FEDS's growth is 1.11 to 1.15 times
  the second record's at the median. Fires with at least five pairs:
  26, 21, 18 and 24, 22, 21. *Already seen:* S_own is E115's control
  on the second record (every second-record forecast has a pair):
  +0.0005, +0.0003, -0.0005 on the test fires. FEDS on all its
  forecasts of all 37 to 39 test fires: +0.0076, +0.0133, +0.0090.
  *Second sample:* `--scan`, five-fold by fire inside the 38 fires
  of 2017-2019, every configuration (the 47-fire fit leaves the held
  fires out). *The bar, per lead:* median worth at least +0.003,
  above zero on at least 60 % of fires (E104's). *Readings, on the
  test pairs, fixed here:* **the nights** if F_full clears the bar
  at no more than one lead (the worth on FEDS lies in nights the
  second record does not have); otherwise **the sample** if S_cross
  clears it at two or more; otherwise **the record** if S_cross and
  S_crossp each clear it at no more than one; anything else is
  reported as mixed. *Predictions, written before the scan:*
  (1) F_full clears the bar at two leads or more: not the nights.
  (2) F_pair's median worth is above S_own's at every lead, and fire
  by fire it is above on more than half of the fires at two days.
  (3) S_cross clears the bar at no lead: not the sample. The reading
  is the record.
  (4) F_cross's median worth is below F_pair's at every lead.
  (5) In the scan F_pair's median worth is above S_own's at two
  leads or more.
  *Stated risks:* 18 to 26 fires a cell. A fit carried across
  records meets history predictors with another distribution (FEDS's
  growth is a tenth larger); its night-before twin is carried the
  same way, so the difference is still the weather, but a null in
  S_cross can be the carrying. F_pair trains a logistic fit of 21
  terms on about 340 forecasts a lead: it can fail for the sample
  alone, which would leave prediction (2) untested, not refuted. The
  reading "the record" does not say what in the record: timing of a
  filed or flown perimeter against the day's weather, or FEDS
  recording growth when the satellite can see the fire. *Stop rule:*
  none. *What each outcome means:* the nights: E115's control
  compared different nights, and weather is worth as little on FEDS
  where fires are flown; the second record is silent on weather
  elsewhere. The sample: weather is real on both records and the
  second record needs a fit trained on FEDS. The record: the same
  fires and nights carry a weather signal in one record and not in
  the other; the next experiment is whether FEDS's recorded growth
  lags the flown growth after humid or wet days (the ticket's third
  task).

- v3.58 (2026-11-20, after E117, before any run on the swapped
  truth): the pack's scenarios with FEDS as the truth (ticket
  DS-047).

  **E118 — is it the perimeters?** *Question:* a table reading the
  model's probability adds more on the pack's fires (+0.033 at
  three days at 120 m, E105) than on FEDS fires (+0.002 to +0.006),
  and not because of the grain (E95). The pack's scenario and the
  FEDS scenario of the same fire differ in truth, fuel, wind and
  grid at once (question 1a of round 9). The pack's masks are
  interpolated detections (E108): a smooth surface a spreading
  model may fit by construction. This changes the truth alone.
  *Data, built before this was written:* variant `pack120_feds`:
  the `pack120` scenario of each of the five pre-fire pack fires
  with its truth replaced by FEDS's record of the fire, read at the
  centre of each 120 m cell; the pack's observation at 10:00 UTC on
  a date uses the FEDS night pass labelled with that date; cells
  burned at hour 0 are the ignition. Fuel, elevation, wind and
  ticks are the pack's. *Checked before this was written (rule 8),
  the two truths only, no model:* every pack observation has a FEDS
  step (15, 22, 30, 30, 31). At the last one FEDS holds 1.34, 1.05,
  1.17, 1.15, 1.10 times the pack's cells (Bear, Brattain, Buck,
  Ferguson, Pier), overlap 0.74, 0.82, 0.80, 0.87, 0.87; daily
  growth rank correlation +0.61, +0.87, +0.69, +0.82, +0.93. *Runs:*
  five fires × seeds 0–4, 32 members, `SMC_LEAD=3`, amount weights
  (E94's settings, as E95's 120 m runs): 25 runs. *Reading:* E105's
  pipeline with tables and fits from the 47 pre-fire FEDS fires, as
  E100 on. Three columns per fire: the pack's truth (E95's runs),
  FEDS's truth on the pack's scenario (these), FEDS's own scenario
  of the fire (`feds125_t12`, the standing runs). Runner
  `exp_r9_e118.py`. *Gate ("it is the perimeters"), three days:*
  the model's table gains less over the distance table with FEDS's
  truth than with the pack's on at least four fires of five, and
  with FEDS's truth it is within 0.01 of the gain on FEDS's own
  scenario on at least three. *Predictions, written before any
  run:*
  (1) The first half of the gate holds: lower with FEDS's truth on
  four fires of five.
  (2) The median over the five fires of the model's gain with
  FEDS's truth at three days is under +0.015.
  (3) Yesterday's share gains less with FEDS's truth than with the
  pack's at one day on four fires of five (E111's guess: the
  interpolation makes consecutive days alike).
  (4) With FEDS's truth the no-model mean is within 0.005 of the
  model's table or above it on four fires of five at three days (on
  the pack's truth: two).
  *Stated risks:* five fires, two of them the holdout pair
  (Ferguson, Pier), as every pack result; an existence check. FEDS
  at 125 m sampled onto 120 m cells. The tables are counted on FEDS
  fires at 125 m, so the FEDS-truth column is on home ground and
  the pack-truth column is not: a lower gain could come from a
  better-fitting distance table and not from a worse model (the
  distance table's own skill is printed for that). *Stop rule:*
  none. *What each outcome means:* the gate passing says the
  model's larger addition on the pack was a property of the pack's
  masks; the pack then tells us about interpolated masks and the
  campaign's reference for the model is the FEDS and flown fires.
  The gain staying with FEDS's truth says it is the pack's fuel,
  wind or grid, and the FEDS scenarios are the poorer ones: then
  the wind (ERA5 hourly against gridMET daily) is the first thing
  to swap.

- v3.57 (2026-11-20, after E114, before E117 is scored on the test
  fires; v3.56 is held with E115 for the GFS experiment of DS-044):
  the fuel map as the model's place (ticket DS-060).

  **E117 — is the model's place on the flown record the fuel map?**
  *Question:* E114: with the flights as state and truth the rank of
  the model's probability within a distance row adds +0.0045 to the
  no-model mean on 21 fires of 21 (quartiles +0.0034 to +0.0053);
  on FEDS, same fires and nights, +0.0012. Small and uniform: one
  simple thing known everywhere. The candidate is the fuel map: the
  model never burns what its map calls unburnable; FEDS's hull runs
  across water and rock and a flown perimeter goes round them.
  *Design:* no model. E112's forecasts (three consecutive flown
  nights; FEDS at the night step of the same night), each record
  made and scored in itself: cells outside the record's mask at
  night N by distance row, burned if inside it at N+1. Three
  tables: distance (the reference); distance × burnable or not;
  distance × the scenario's seven fuel classes (a bin under 200
  cells falls back to the burnable split). The fuel map is the
  scenario's own (`convert_feds_fires.py`). Tables from the fires
  of 2017–2019 with a pre-fire fuel map (42, filed perimeters),
  scored on the fires of 2020–2021 with flights and 5 or more
  forecasts; Brier skill over "no growth" per fire. Also printed:
  the rank correlation over fires of the unburnable share of the
  domain with the burnable table's gain. Runner `exp_r9_e117.py`.
  *Checked before this was written (rule 8), in sample on the 42
  fires, no test fire read:* 33 fires with 5 or more forecasts;
  unburnable cells are 4.0 % of the domain at the median fire. One
  cell out, an unburnable cell is taken the next night 7.2 % of the
  time in FEDS (burnable 16.8 %) and 4.1 % in the filed record
  (burnable 14.5 %): the filed perimeter does go round more. Gain
  over distance at the median: burnable +0.0001 in FEDS (17 of 33
  above zero) and +0.0023 in the filed record (20 of 33); fuel
  class +0.0024 and +0.0061 (20 and 22 of 33; in sample a
  seven-class table is flattered). Filed minus FEDS: burnable
  +0.0006 (19 of 33). Correlation of the unburnable share with the
  burnable gain: +0.46 and +0.40. *Predictions, written before the
  test fires are read:*
  (1) In the flights the burnable table gains between 0 and +0.003
  at the median and is above zero on fewer than 80 % of fires: not
  the uniform gain E114 saw.
  (2) The fuel-class table does not clear E114's bar in the flights
  (+0.003 at the median on 60 % of fires).
  (3) The burnable table gains more in the flights than in FEDS on
  more than half the fires.
  (4) Across fires the burnable gain in the flights rises with the
  unburnable share (rank correlation +0.3 or more).
  *Stated risks:* this is not the model's rank; it is a table that
  knows what the rank could know from the fuel map, on day steps and
  whole-perimeter distance rows where E114 used the reports' rows.
  Agreement in size would support the fuel-map reading and not
  prove it. Tables from filed perimeters scored on flights. *Stop
  rule:* none. *What each outcome means:* (1) and (2) holding say
  the fuel map as a table is too small or too uneven to be what the
  model's rank added, and the rank's gain has another source (the
  spread rule's direction, or a finer distance than the rows; the
  next test would need the model's probability per cell). The
  fuel-class table clearing the bar on most fires says the model's
  place on the flown record is mostly its fuel map, and the
  no-model mean should be given the map.

- v3.56 (2026-11-20, registered after E118; the number was held for
  it since E114; before the scan or any score with forecast
  weather): the archived GFS forecast in place of the window's own
  weather (ticket DS-044).

  **E115 — what does a real weather forecast keep of the weather
  bound?** *Question:* given the window's own weather (gridMET, an
  analysis) the mean of the fitted amount forecast and yesterday's
  share gains +0.0046, +0.0095, +0.0092 over the mean without it on
  the FEDS fires of 2020-2021, fire by fire at the median, one to
  three days ahead (E106: a bound on any weather forecast). How much
  of that does the forecast that was on hand at the time keep?
  *Data, fetched before this was written:* NCAR GDEX d084001 (GFS
  0.25°), subsets by fire through the archive's batch interface, 106
  fires (`fetch_feds_fires_forecast_subset.py`;
  `data/feds_fires/forecast/<key>.json`, the fire's box mean, days
  as the gridMET file). For a forecast issued on day w (the night
  pass, 08 to 11 UTC) the window's days w, w+1, w+2 are read from
  the 00 UTC run of day w (forecast hours 9 to 30, 33 to 54, 57 to
  78), complete about four hours before the earliest issue. GFS
  gives vpd, vs, rmin, tmmx, pr; erc and fm100 stay at the night
  before's values. Two requests came back from the archive as
  completed with no file (Ferguson of the pack and test fire
  2021_62490) and are asked again: they are scored if they arrive
  and listed if not; neither is a training fire. *Design:* no model
  run. E106's pipeline, forecasts and arms (tables and fits from the
  47 pre-fire FEDS fires of 2017-2019), and three forms of the
  forecast-fed class fit: **raw** (the window's days are the GFS
  values; the fit is trained on such inputs), **anomaly** (a window
  day is the night before's gridMET value plus GFS's change from its
  own value for the night before's day, read from the shortest
  forecast hours of the runs out before the issue; the fit is
  trained on such inputs), **bound-fit** (the anomaly inputs put
  through the fit trained on the window's own weather). Each gives
  an amount forecast and its mean with yesterday's share. A forecast
  with a missing GFS value is dropped from every arm. Runner
  `exp_r9_e115.py`. *Checked before this was written (rule 8),
  `--inputs`, no table and no score:* all 47 training fires have a
  file, 4895 of 4905 forecasts every value. Correlation of the
  window mean with the window's own weather over those forecasts,
  raw / anomaly / the night before's value (what the mean without
  weather has): vpd 0.94 / 0.96 / 0.82; vs 0.68 / 0.76 / 0.49; rmin
  0.88 / 0.91 / 0.67; tmmx 0.96 / 0.97 / 0.83; pr 0.64 / 0.65 /
  0.29. Of the change from the night before, raw / anomaly: vpd 0.79
  / 0.87, vs 0.71 / 0.72, rmin 0.81 / 0.83, tmmx 0.84 / 0.90, pr
  0.62 / 0.60. Mean difference of the window mean, raw: vs -0.95
  m/s, pr +0.30 mm; anomaly: vs -0.03, pr +0.23. The three fires of
  the THREDDS pilot are reproduced value for value. Already seen:
  every arm that does not read forecast weather, on every sample
  (E100 to E106, E114). *Scan, on the training fires only:* five-
  fold by fire inside the 47; a form is promoted if its mean with
  yesterday's share is above the mean without weather on at least 60
  % of fires with a median gain of at least +0.003 at three days
  (E104's bar); of several, the one with the highest median; none is
  a result. *The gate, three days, the FEDS fires of 2020-2021:* the
  promoted form's mean clears the same bar against the mean without
  weather. With no form promoted the gate is not run and the test
  fires are still scored, all three forms, as a record. *Reported,
  not gates:* the share of the bound's median gain each form keeps,
  by lead; the pack at 120 m as E106's gate (b) (within 0.005 of the
  model's table at three days), which E118 found to be about the
  pack's masks; and the second record (E114's runs and regular
  forecasts of `second125_t12`, tables and fits from its 38 fires of
  2017-2019, scored on its 34 of 2020-2021: 1031 of 1033 and, before
  the refetch, 1187 of 1271 forecasts with inputs), where neither
  the bound nor any forecast-fed arm has been scored. *Predictions,
  written before the scan:*
  (1) The scan promotes the anomaly form, with a median gain over
  the mean of +0.003 to +0.005 at three days (the bound inside the
  training fires: +0.0060, E106's check).
  (2) The gate passes: on the test fires at three days the anomaly
  form keeps 50 % to 85 % of the bound's median gain (+0.0046 to
  +0.0078 of +0.0092).
  (3) On the test fires the anomaly form's mean is at or above the
  raw form's at the median at every lead, and the bound-fit form is
  the lowest of the three at three days.
  (4) At one day the anomaly form's median gain over the mean is
  within 0.002 of the bound's (+0.0046).
  (5) On the second record, at three days, the bound's mean is above
  the mean without weather on at least 60 % of fires, and the
  anomaly form's median gain over the mean is above zero.
  (6) On the pack at three days the promoted form's mean (the
  anomaly form's if none) is within 0.005 of the model's table on
  three or four of the fires scored, and Bear is not one of them.
  *Stated risks:* GFS on a 0.25° grid against gridMET at 4 km: a box
  mean over a few nodes, so the raw form carries a difference of
  products (wind -0.95 m/s) that only its own fit absorbs. The
  operational model changed inside the sample (2017, 2019, 2021): a
  fit on raw values of 2017-2019 is used on a later model's values;
  the anomaly form is the hedge. erc and fm100 are persisted though
  a forecaster could compute them: the forms are short of a full
  forecast. tmmx is the maximum of eight instantaneous values. The
  promotion bar asks for half of a bound of +0.0060 inside the
  training fires: prediction (1) is at the margin. The second
  record's sample is smaller and its bound unknown. *Stop rule:*
  none. *What each outcome means:* the gate passing sizes what an
  archived operational forecast is worth to the forecaster now
  carried and makes that form the no-model reference at two and
  three days; the share kept says how much room a better forecast
  (HRRR, an ensemble) has left. No form promoted, or the gate
  failing, says the bound is not reachable with GFS handled this
  way: then which term loses it (wind and rain are the two the
  forecast holds least of) is the next question, before any other
  weather product is fetched.

- v3.55 (2026-11-20, while E114's batch runs, before E116 is scored
  on the test fires; E115 is the number held for the GFS experiment
  of DS-044, not yet registered): the flown edge forecast from both
  records at once (ticket DS-060).

  **E116 — do the two records add up?** *Question:* E113: the flown
  state's own table and a table over signed distance from FEDS's
  edge forecast the next night's flown growth about equally (+0.049
  and +0.074), from different knowledge: where the flown edge is,
  and where the satellite has seen fire since. A fire team has
  both. Does one table reading both beat the best table reading
  one? It is also the no-model reference for any forecaster that
  assimilates both records. *Design:* no model. E113's forecasts,
  domain and target (three consecutive flown nights; cells the
  other record does not hold at night N; burned if it holds them at
  N+1). Arms: E113's (a) flown distance, (b) flown with yesterday's
  share, (d) FEDS signed distance; "both": rows by distance from the
  other record's mask, split by whether FEDS holds the cell at
  night N; "both × yesterday's": that by class of yesterday's share
  in the other record. A bin under 200 cells falls back to the next
  coarser table. Tables from the 52 fires of 2016–2019 (filed
  perimeters), scored on the fires of 2020–2021 with flights and 5
  or more forecasts; Brier skill over "no growth" per fire. Runner
  `exp_r9_e116.py`. *Checked before this was written (rule 8), in
  sample on the 52 fires, no test fire read:* 43 fires, 714
  forecasts. Skill at the median: (a) +0.058, (b) +0.074, (d)
  +0.067, both +0.074, both × yesterday's +0.085. Both over (a)
  +0.015 (35 of 43); both × yesterday's over (b) +0.017 (35 of 43);
  both against (d) −0.005 (18 of 43). In the table a cell one cell
  outside the filed edge is taken the next night 5.5 % of the time
  where FEDS does not hold it and 13.6 % where it does; at eight
  cells, 2.1 % and 10.6 %. *Gate:* both × yesterday's is above (b),
  the best flown-state table, by the standing gate (v3.30: median
  +0.01, 60 % of fires). *Predictions, written before the test
  fires are read:*
  (1) "Both" is above (a) on 60 % of fires with a median of +0.01
  or more.
  (2) The gate passes.
  (3) Both × yesterday's has the highest median skill of the five
  arms.
  (4) "Both" is not above (d) at the median: the depth inside
  FEDS's outline carries more than a yes or no.
  (5) Both × yesterday's is above "no growth" on at least 24 of the
  29 test fires.
  *Stated risks:* as E112 and E113 (tables from filed perimeters
  scored on flights; busy stretches; one reading of FEDS; day
  steps; fires that barely grow have unstable skill). *Stop rule:*
  none. *What each outcome means:* the gate passing says the two
  records are complements, and a forecaster of the flown edge
  should be given the satellite detections as well as the flown
  perimeter; +0.085 or so is then the no-model mark that a model
  assimilating both has to beat. The gate failing says FEDS's lead
  is already in the flown record's own yesterday.

- v3.54 (2026-11-20, after E113, before any model run on the second
  record): the spread model started from and scored on the second
  record (ticket DS-060).

  **E114 — does anything we concluded about the model change when
  the flown perimeter is its state and its judge?** *Question:*
  every model result of this round is scored on FEDS. E113: the
  model's maps cannot be re-scored on the flown edge, because the
  model holds everything inside FEDS's outline as burned and two
  thirds of a night's flown growth is in there. So the model is run
  again from the second record. *Data, built before this was
  written:* variant `second125_t12`
  (`convert_feds_fires_second_truth.py`): the `feds125_t12`
  scenarios with only the truth, the ignition cells and the first
  hour changed. One observation per night that has a record, at the
  hour of the FEDS night pass E108 reads beside it; nights without a
  record are gaps. Filed perimeters for 2017–2019 (41 fires, 906
  observations), infrared flights for 2020–2021 (35 fires, 846
  observations); 5 or more observations and E108's 2 % rule. *Runs:*
  76 scenarios, seeds 0–4, 32 members, `SMC_LEAD=3`, the settings of
  the standing FEDS runs (amount weights, prior floor 0.02,
  sharpness 3): 380 runs. *Reading:* E105's pipeline unchanged
  (distance table by state; the model's table; the fitted amount
  forecast from the night before; yesterday's share; their mean;
  the model's rank under the mean). Tables and fits from the
  non-campaign fires of 2017–2019 in the variant, scored on the
  non-campaign fires of 2020–2021 in it; a fire needs 5 forecasts at
  a lead. Only forecasts on regular days are read: the window ends
  exactly as many days after the issue as its lead, and the
  observation before the issue is one day before it. Beside it, the
  standing FEDS runs of the same test fires restricted to the same
  issue nights and windows, with the standing FEDS tables: paired
  differences per fire. The map as issued against "no growth".
  Runner `exp_r9_e114.py` (`--check`: five-fold by fire inside the
  training fires, read before the test fires and reported with
  them). *Checked before this was written (rule 8):* one run on one
  scenario with a gap (2020_52369, seed 0, to a scratch directory,
  no score read): the binary takes observations 24 and 48 hours
  apart and reports each window's hours. No model run on the
  variant has been scored. *Gate:* at three days, the model's rank
  under the mean is above the mean by +0.003 at the median and on
  60 % of the test fires (E104's bar): the model knows place that
  the no-model forecasts lack, when the flown edge is the judge.
  *Predictions, written before any run:*
  (1) The distance table's skill at one day is lower in the second
  record than in FEDS on the same fires and nights (median paired
  difference below zero).
  (2) The model's table gains under +0.01 over the distance table
  at the median at every lead (FEDS: +0.002 to +0.006), and is
  above it on at least half the fires at one day.
  (3) Yesterday's share passes the standing gate at one day (above
  the distance table on 60 % of fires, median +0.01).
  (4) At three days the mean of the two is above the model's table
  at the median and on 60 % of fires.
  (5) The gate fails.
  (6) The map as issued is below "no growth" on more than half the
  test fires at one day.
  *Stated risks:* tables from filed perimeters of mixed methods,
  scored on infrared flights. Flights begin days after ignition:
  the model starts from a large fire and the first days are not
  scored. Gaps thin the regular forecasts, so fewer fires reach 5
  at a lead than in FEDS; the amount fit's history terms are gains
  over gaps of unequal length. The FEDS side uses tables from all
  FEDS training forecasts, the second-record side from its own
  fewer ones. Five seeds. *Stop rule:* none; a run that fails is
  reported, not replaced. *Compute:* 380 runs, two workers, under an
  hour by E92's batch. *What each outcome means:* paired differences
  near zero and the gate failing say the round's conclusions about
  the model (it adds the amount, little place; the no-model mean is
  level with it on unseen fires) hold whichever record is the
  judge. The gate passing says place was hidden by FEDS's early
  edge and the place results (E85 to E107) need the second record.
  The model's table well above the mean in the second record and
  not in FEDS would say the model was being held back by the
  satellite outline it was corrected with.

- v3.53 (2026-11-20, after E112, before E113 is scored on the test
  fires): a forecast of the flown edge issued from the satellite
  record (ticket DS-060).

  **E113 — what can a forecast made from FEDS say about the flown
  edge?** *Question:* E112's cross arm (made from FEDS, scored on
  the flights) gained +0.001. It spoke only about cells outside
  FEDS's mask and counted as burned every such cell the flights
  hold the next night, growth or not. Before any model run is
  scored against the flights the target has to be fixed, and the
  satellite-state forecast given its fair chance at it. *Design:*
  no model. E112's forecasts (three consecutive flown nights; FEDS
  at the night step of the same night). One domain and one target
  for every arm: the cells the other record does not hold at night
  N, burned if it holds them at N+1. Counted first: the share of
  that growth lying inside FEDS's mask at N, and the share of
  E112's cross-arm "burned" cells the other record already held at
  N. Arms: (a) flown state, rows by distance from the other
  record's mask (E112's reference); (b) that by class of yesterday's
  share (E112's "other → other"); (c) FEDS state, outside rows only,
  "no growth" inside FEDS's mask; (d) FEDS state, rows by signed
  distance from FEDS's edge, outside 1 to 81 and inside by depth 1
  to 40 cells; (e) (d) with the outside rows by class of FEDS's
  yesterday's share. Tables counted on the 52 fires of 2016–2019
  (filed perimeters), scored on the fires of 2020–2021 with flights
  and 5 or more forecasts; Brier skill over "no growth" per fire.
  Runner `exp_r9_e113.py`. *Checked before this was written (rule
  8), in sample on the 52 fires, no test fire read:* 43 fires, 714
  forecasts. Of the filed record's nightly growth 0.65 lies inside
  FEDS's mask at the median fire (0.57 pooled); 0.46 of the cross
  arm's burned cells were already filed. Skill at the median: (a)
  +0.058, (b) +0.074, (c) +0.007, (d) +0.067, (e) +0.083; (d) is
  above (a) on 31 of 43 fires by +0.013; (e) over (d) +0.006 (28 of
  43). So in sample the signed table from FEDS forecasts the filed
  edge as well as the filed state's own distance table. *Gate:* the
  signed FEDS table (d) keeps at least half of (a)'s median skill
  and is above zero on 60 % of fires. *Predictions, written before
  the test fires are read:*
  (1) At the median test fire 0.4 to 0.7 of the flights' nightly
  growth lies inside FEDS's mask.
  (2) (c) is below (a) on at least three fires in four.
  (3) The gate passes.
  (4) (d) is at or above (a) on more than half the fires.
  (5) FEDS's yesterday's share adds to the signed table by less
  than the standing gate asks: median of (e) minus (d) above zero
  and under +0.01.
  *Stated risks:* as E112 (tables from filed perimeters scored on
  flights; busy stretches; one reading of FEDS; day steps). The
  signed table has 121 rows and no fallback for thin ones beyond
  the clamp. A cell deep inside FEDS's mask that the flights never
  hold is in the domain every night: it weighs the inside rows
  toward "never". *Stop rule:* none. *What each outcome means:* the
  gate passing says the satellite state does carry the flown edge's
  next night, as a lead (FEDS holds tonight what the flights draw
  tomorrow), and a forecast is to be scored against the flights
  over every cell not yet flown, with the forecaster free to speak
  inside FEDS's mask; a spread model started at FEDS's edge cannot
  be scored that way without a table over signed distance or a
  start from the flown perimeter. The gate failing says the two
  records' edges are too far apart for any FEDS-state forecast and
  flown-truth scoring needs flown-state scenarios.

- v3.52 (2026-11-20, after E111, before E112 is scored on the test
  fires): yesterday's share in a record made another way (ticket
  DS-060).

  **E112 — is "yesterday's share" the fire's, or the record's?**
  *Question:* the no-model forecast that leads at short range (E102
  on) reads, for each distance row outside the edge, the share of
  the same row that burned over the day before. FEDS draws its edge
  as a hull around satellite detections and the pack interpolates
  detections to daily masks; either could make one day look like the
  next whatever the fire did. E108 to E110: FEDS's edge runs ahead
  of the filed and flown perimeters, cell by cell. If the forecast
  works because of how FEDS is drawn, it will not work in the other
  record. *Design:* no model. A forecast is three consecutive nights
  N−1, N, N+1 that the other record has (E108's nights; FEDS read at
  the night step of the same night, E108's "night N+1"). In a
  record, the domain is the cells outside its mask at night N; a
  cell's row is its distance from that mask in cells of 125 m,
  rounded, 1 to 81 (the report's rows); it burned if it is inside
  the mask at night N+1; yesterday's share of a row is the same
  count from N−1 to N. Three arms: made and scored in FEDS; made and
  scored in the other record; made from FEDS and scored on the other
  record (cells outside FEDS's mask at N that the other record holds
  at N+1: what the forecast is worth to someone judged by the flown
  perimeter). Per arm two tables, counted on the fires of 2016–2019
  with filed perimeters (52 by v3.48's rule): share burned by row
  (the reference), and by row and class of yesterday's share (E102's
  classes 0, to 0.02, to 0.10, to 0.30, above; a bin under 200 cells
  falls back to the row). Scored on the fires of 2020–2021 with
  infrared flights (E110's), per fire with at least 5 forecasts:
  Brier skill over "no growth"; the gain is yesterday's share over
  the distance table. No split by whether the fire grew the day
  before (E102 had one; yesterday's share carries it). Runner
  `exp_r9_e112.py`. *Checked before this was written (rule 8), in
  sample on the 52 fires the tables are counted on, no test fire
  read:* 732 forecasts, 43 fires with 5 or more; median gain of
  yesterday's share +0.048 in FEDS (above zero on 38 of 43), +0.026
  in the filed record (34 of 43), +0.005 made from FEDS and scored
  on the filed record (26 of 43); filed minus FEDS −0.017, filed
  above FEDS on 13 of 43. The rank correlation across rows of
  yesterday's share with the day's own is +0.91 in FEDS and +0.86 in
  the filed record: both mostly say that burning falls off with
  distance, so it is printed and not gated. *Predictions, written
  before the test fires are read:*
  (1) In FEDS the gain passes the standing gate (v3.30: above zero
  on 60 % of fires, median +0.01 or more).
  (2) In the flights the gain passes the same gate.
  (3) The gain in the flights is smaller than in FEDS on the same
  fires: median difference below zero, flights above FEDS on fewer
  than half the fires.
  (4) Made from FEDS and scored on the flights, the gain fails the
  gate (median under +0.01).
  (5) The distance table's own skill is lower made from FEDS and
  scored on the flights than made and scored in FEDS, at the median.
  *Stated risks:* the tables for the other record are counted on
  filed perimeters of mixed methods and scored on infrared flights,
  another kind of record again; three consecutive flown nights pick
  a fire's busy stretches; one reading of FEDS; day steps where the
  standing forecast used half-days. *Stop rule:* none. *What each
  outcome means:* (2) holding says yesterday's share is something
  fires do, seen by two instruments. (1) holding with (2) failing
  says the standing no-model result is partly how FEDS is drawn, and
  every table keyed on it needs the second record. (4) says whether
  a forecast made from the satellite record is worth anything when
  the flown perimeter is the judge; that it fails in sample is
  expected from an edge that runs ahead (E108).

- v3.51 (2026-11-20, after E110, before E111 is run): the pack's
  Bear against North Complex's infrared flights (ticket DS-060).

  **E111 — is the pack's record of Bear's days the fire's?**
  *Question:* every forecast with FEDS-fire class tables fails on
  the pack's Bear (E104 to E107) and only yesterday's share works
  there. E110 found FEDS's North Complex among the fires that agree
  best with the flights. The pack's Bear is a 22 by 19 km box of
  that complex with masks from another product (interpolated MODIS
  and VIIRS detections). It has not been compared with anything.
  *Design:* one fire; no model, no forecast. On the pack's own 30 m
  grid: the pack's daily masks; the flights of incident
  CA-PNF-001308, a flight belonging to the night its local solar
  time falls in; FEDS's North Complex sampled onto the grid and read
  at the night step of N+1 as in E110. The pack's mask dated D
  stands for about 10:00 UTC on D+1 (E67, E77), so for flight night
  N the expected mask is the one dated N; N−1 and N+1 are read
  beside it. Two spans: the pack's kept dates (to 2 September, the
  15 observations every experiment uses) and the dropped ones (3 to
  10 September). Each record against the flights: the flights' area
  over the record's at the median night; overlap on growing nights
  (all, and even- and odd-numbered nights apart: the second sample
  one fire allows); rank correlation of a night's growth; grew or
  not (E73's 50 cells of 125 m, in 30 m cells); for cells new in
  both, the share first held on the same night and the share the
  record holds two or more nights early. Runner `exp_r9_e111.py`.
  *Checked before this was written (rule 8), FEDS and the pack
  only, no flight:* the pack's grid is its buffered box with row 0
  north (the pack's 2 September mask overlaps FEDS 0.735 that way
  and 0.356 the other way up). *Predictions, written before the
  run:*
  (1) Of the three pack readings the mask dated N has the highest
  overlap on the kept dates.
  (2) On the kept dates FEDS overlaps the flights better than the
  pack does, by at least 0.05.
  (3) On the kept dates the pack's growth correlates with the
  flights' at +0.5 or more and FEDS's at +0.7 or more.
  (4) The flights' area is 0.6 to 0.9 of the pack's at the median
  kept night.
  (5) On the dropped dates the pack's growth correlation with the
  flights is lower than on the kept dates.
  *Stated risks:* one fire, about a dozen nights a span; a box cut
  from a complex, so growth entering from outside the box counts as
  growth. *Stop rule:* none. *What each outcome means:* the pack
  agreeing with the flights about as FEDS does says Bear's days are
  the fire's and the class tables fail there for a reason in the
  fire. The pack clearly worse than FEDS (overlap lower by 0.05, or
  growth correlation under +0.5) says part of what is odd about Bear
  is the pack's masks, and Bear should be re-scored on FEDS or the
  flights before more is read from it.

- v3.50 (2026-11-20, after E109, before E110 is run): E108 and E109
  again on the test-year fires, against infrared flights alone
  (ticket DS-060).

  **E110 — does the second truth say the same on other fires, from
  another source?** *Question:* E108 and E109 used the perimeters
  filed for fires of 2016–2019, a record of mixed methods whose
  stored times had to be read as local. The test fires are of
  2020–2021. For those years there is a published set of the
  infrared flights alone with times in UTC (Magstadt and co-authors
  2026; 737 incidents, 12,706 perimeters). If E108's two findings
  (the amount agrees; the cell does not, FEDS being early) are about
  FEDS and not about that archive, they hold here. *Data, built
  before this was written:* `scripts/build_feds_fires_flights.py`
  matches each sampled FEDS fire of 2020–2021 to an incident by
  place, dates and area and lays the flights on the fire's grid: 39
  of 46 fires written, 37 with at least 8 flight nights; North
  Complex (which holds Bear) has 55. The 2 % rule of v3.48 drops two
  more by the build's log. *Design:* no model, no forecast, nothing
  chosen: FEDS is read at the night step of the same night and the
  band is 2 cells with no shift, as E109 left them. All fires
  together; E108's measures M1 to M5 with FEDS as it is and shrunk;
  E109's overlap on growing nights for every shift and every band;
  the growth correlation under each of E108's five readings.
  Runner `exp_r9_e110.py`. *Seen before this was written:* the
  build's log (counts, final areas: flown area mostly 0.8 to 0.95 of
  FEDS's). Nothing by night. *Predictions, written before the run:*
  (1) Growth rank correlation, median over fires: 0.65 to 0.80.
  (2) Grew-or-not agreement 75 to 85 %; FEDS's big nights big in the
  flights 60 to 75 % of the time.
  (3) Flown area 0.77 to 0.87 of FEDS's at the median night; cells
  on the same night 30 to 45 %; FEDS two or more nights early at 20
  to 30 % of cells and late at no more than 3 %.
  (4) No shift of FEDS is above none by more than 0.01 in median
  overlap, and a day earlier is lower by at least 0.02.
  (5) The best band is 1, 2 or 3 cells; 2 cells are above FEDS as it
  is by 0.01 to 0.05 at the median fire; with them cells on the same
  night rise by 4 to 9 points and stay under 55 %.
  (6) Of the five readings the night step of the same night has the
  highest median growth correlation.
  *Stated risks:* the match is by place, dates and area; flights
  start after ignition and skip nights; the set's authors set
  missing times to 21:00 local. Local time is taken as solar time
  from the fire's longitude. *Stop rule:* none. *What each outcome
  means:* (1) to (5) holding says E108 and E109 describe FEDS: the
  amount results of E98 to E107, scored on these same test fires,
  rest on growth that an independent record shares, and the cell
  results need the second scoring. A clearly better agreement here
  (same night above 55 %, FEDS early under 15 %) says much of E108's
  disagreement was the filed archive's mixed methods and loose
  times, and the infrared flights are the truth to score against.

- v3.49 (2026-11-20, after E108, before E109 is run): is FEDS's
  lead over the filed perimeter a matter of space or of time?
  (ticket DS-060).

  **E109 — shrink FEDS, or shift it?** *Question:* E108 found
  FEDS's burned area a quarter larger than the filed one on the same
  night, and FEDS two or more nights early at 24 to 32 % of cells.
  Two readings fit: FEDS's outline is drawn around 375 m detections
  and reaches past the mapped edge (space), or a filed record shows
  the fire as it was some time before its stamp (time). They ask for
  different repairs. *Design:* no model, no forecast; E108's 52
  fires, nights and halves. FEDS is read at the night step of N+1,
  moved by j half-day steps (j = +1, 0, −1, −2, −3, −4, −6: twelve
  hours later to three days earlier) and shrunk by r cells (a cell
  stays when its distance to the nearest unburned cell is more than
  r cells of 125 m; r = 0 to 6). Per fire, the mean over its growing
  nights (filed area between 5 % and 95 % of its final filed area)
  of the overlap (intersection over union) of the filed burned area
  and the transformed FEDS one. *Chosen on the odd-numbered fires,
  reported on the even-numbered (rule 10):* the best shift alone
  (r = 0), the best shrink alone (j = 0), and the best pair, each by
  the median over fires. *Reported:* the overlap as it is, under
  each of the three, and on how many fires the best shrink is above
  the best shift; then, under the best shrink alone, E108's M5 (the
  night a cell is reached) and M2 (growth correlation) again.
  Runner `exp_r9_e109.py`. *Why the night step of N+1 and not E108's
  chosen step:* E108's choosing half picked the afternoon after by
  0.017 and its reporting half put the night step 0.12 ahead; over
  all 38 fires the night step's median is +0.74 against +0.66. The
  shifts here include the afternoon after (j = +1), so the choice is
  tested again and not assumed. This uses both of E108's halves and
  is said here. *Known before this was written:* all of E108. A
  round figure: for a 150 km² fire with an outline two to three
  times a circle's, an excess of 27 % in area is a band 300 to 450 m
  wide. *Predictions, written before the runner exists:*
  (1) The best shrink alone is 2, 3 or 4 cells (250 to 500 m).
  (2) The best shrink is above the best shift by at least 0.03 in
  median overlap, and on at least 60 % of fires.
  (3) The best shift alone is j = 0 or −1, and gains under 0.01 over
  no shift.
  (4) Under the best shrink, cells reached on the same night rise by
  at least 10 points in each half and cells FEDS reaches two or more
  nights early fall below 15 %.
  (5) Under the best shrink, the growth correlation changes by less
  than 0.05 in each half.
  *Stated risks:* shrinking also eats the back edge and unburned
  islands, where FEDS is not ahead; a band is a crude stand-in for
  what the outline does. A filed record can be both late and inside.
  *Stop rule:* none. *What each outcome means:* the shrink winning,
  with (4) holding, says FEDS's lead is its outline: a FEDS truth
  shrunk by that band is a cheap second scoring for every fire we
  have, test fires included, before any filed record is fetched for
  them. The shift winning says the stamps are late and nothing about
  FEDS's outline needs mending. Neither helping says the two records
  differ in ways a band or a lag does not describe, and only scoring
  against the filed record itself will do.

- v3.48 (2026-11-20, before any agreement number between the two
  truths is computed): a second truth for the FEDS fires of
  2016–2019, and how far it agrees with FEDS on a fire's day-by-day
  growth (ticket DS-060).

  **Why.** Both truths in hand are made from satellite active-fire
  detections: FEDS from VIIRS 375 m; the six-fire pack from MODIS
  and VIIRS detections interpolated to daily perimeters (Cheng et
  al. 2022, after Scaduto et al. 2020; found 2026-11-20, the pack's
  own paper names MODIS only). The pack is a second sample of fires,
  not an independent record. An independent one exists for
  2016–2019: the perimeters fire teams filed day by day, most from
  night-time infrared flights (NIFC Open Data, "Historic Perimeters
  <year>", the GeoMAC archive; no login). The archive says of itself
  that a record is "not the final or official perimeter" and has no
  accuracy assessment.
  **Data, built before this was written.**
  `scripts/survey_nifc_perimeters.py` (attributes only): all 60
  sampled FEDS fires of 2016–2019 have filed perimeters inside their
  span; 55 have a largest filed area within a factor 2 of FEDS's
  final area; 46 of those have at least five days with an infrared
  record. `scripts/fetch_feds_fires_perimeters.py` lays each record
  on the fire's own 125 m grid with FEDS's rule (cell centre inside).
  **E108 — do the two truths agree on when a fire grew?**
  *Question:* the amount forecasts of E100 to E107 are scored on
  FEDS's day-to-day growth. If a record made another way puts the
  growth on other days, part of what those forecasts miss is the
  truth's own noise, and a ceiling follows. *Design:* no model, no
  forecast. Fires: every fire the fetch writes. A filed record
  belongs to the night N whose noon-to-noon window (its stored time,
  read as local) holds it; a night's filed area is the area inside
  any record up to its last record. Hours 20 to 03 hold 79 % of the
  3,339 records (91 % of the infrared ones), so the stored times are
  taken to be flight times in local time. FEDS's area "at" night N
  is read at one of five candidate steps: FEDS's night step labelled
  N+1 (the overpass near 01:30 local in the same night; the expected
  one), the afternoon step of N (twelve hours earlier), the
  afternoon step of N+1 (twelve hours later), the night step of N
  and the night step of N+2 (a day either way). Day-to-day growth is taken between
  consecutive nights that both have a record. *The reading is chosen
  on half the fires and everything is reported on the other half
  (rule 10):* fires in key order, odd-numbered ones choose the
  reading with the highest median within-fire rank correlation of
  growth (fires with at least 8 consecutive-night pairs), and the
  even-numbered ones are the report; the odd half's numbers are
  given beside them and marked. Runner `exp_r9_e108.py`.
  *Measures, at the chosen reading:*
  (M1) level: per fire the median of |ln(filed area / FEDS area)|
  over nights, and the overlap (intersection over union) of the two
  final burned areas.
  (M2) growth: within-fire rank correlation of the two nights'
  growths; median and quartiles over fires with at least 8 pairs.
  (M3) grew or not: a night grows when it gains at least 50 cells
  (`GROWS`, as in E73 on); share of pairs where the two agree, and
  Cohen's kappa pooled.
  (M4) big days: of the nights in a fire's upper quartile of growth
  by FEDS, the share that are in its upper quartile by the filed
  record (chance 25 %); fires with at least 8 pairs, pooled.
  (M5) cells: for cells burned in both, FEDS's arrival night minus
  the filed arrival night; share at zero and within one night.
  (M6) the same as M2 between nights whose last record is an
  infrared one on both ends.
  *Seen before this was written:* the survey's counts and areas; the
  hour-of-day histogram of the stored times (no FEDS value in it);
  the final areas of four fires from the fetch's log (filed 0.84 to
  0.93 of FEDS on Chimney, Pier, Buck, Ferguson). Nothing by day.
  *Predictions, written before the runner exists:*
  (1) The chosen reading is the night step of N+1. The afternoon
  steps either side are within 0.10 of it in median correlation;
  the readings a day off are lower by at least 0.10.
  (2) M2: the median within-fire correlation is between 0.5 and 0.8.
  (3) M3: the two agree on grew-or-not on 75 to 90 % of pairs.
  (4) M4: 50 to 70 % of FEDS's big days are big days in the filed
  record.
  (5) M5: 50 to 65 % of cells arrive on the same night and 80 to
  90 % within one (Scaduto et al. 2020 report 61 % and 86 % for
  interpolated detections against infrared flights on 42 fires).
  (6) M1: the final overlap has a median of at least 0.75; the
  filed area is 0.80 to 0.95 of FEDS's at the median night.
  (7) M6: infrared-to-infrared pairs correlate higher than all
  pairs by at least 0.05.
  *Stated risks:* the match of a FEDS fire to an incident is by
  place, dates and area, not by a shared identifier; a complex of
  several incidents is skipped. Hand-sketched and GPS records are
  mixed with infrared ones. A record's time is as filed. 2016–2019
  only: the test fires of 2020–2021 are not covered, so this says
  nothing yet about them. *Stop rule:* none. *What each outcome
  means:* a median correlation at or above 0.5 with M4 above half
  says the day-to-day growth the forecasts are scored on is mostly
  the fire's; the filed record can then be used as a second scoring
  truth for the training-era fires (out of fold) and the same source
  sought for 2020–2021. Below 0.5 says the two records disagree on
  which days a fire grew as much as the forecasts and FEDS do; the
  amount forecasts' ceiling on FEDS is then partly a ceiling of the
  record, and they would need scoring on windows longer than a day
  or against both truths before more is tuned on FEDS alone.
  *Amendment, after the fetch's log and before the runner was run
  (no agreement number seen):* the fetch wrote 55 fires. Its log
  shows three whose incident is not the FEDS fire or reaches well
  outside it: a record lying wholly outside the fire's grid
  (2017_66712), and records with 28 % and 5 % of their area outside
  it (2018_58589, 2018_65329). The grid is FEDS's own extent plus
  3 km, so a record outside it is not this fire. Rule, fixed here: a
  fire is used when the part of its largest record outside the grid
  is at most 2 % of the final filed area on the grid. That leaves
  52 fires; odd and even numbering is over those 52.

- v3.47 (2026-11-20, operator's decision): the amount-weighted
  filter is the default of `wildfire_smc`.

  **What changed.** With no filter knob named the binary now runs
  `SMC_WEIGHT=amount`, `SMC_BETA=3` and the spread probability's
  prior from 0.02 (it ran `overlap`, 10 and 0.08). This is the
  filter of E92's `amount_floor_b3` arm and of E94 to E107: it
  forecasts 1.05 to 1.47 times the observed growth on the pack where
  the old one forecast 1.0 to 3.5 times (E94), and the depth profile
  that a table reads from it is what the model adds (E102). The
  filter before it stays as a named mode: `SMC_WEIGHT=overlap
  SMC_BETA=10 SMC_PRIOR=scripts/experiments/priors/e25_floor_008.json`
  (`r5_common.OVERLAP_ENV`; the new one is `AMOUNT_ENV`). Known
  costs, unchanged by this: Brattain's raw map is worse under amount
  weights (E94) and Chimney was not re-examined.
  **Earlier runners are pinned.** `r5_common.forecast_env` gives a
  job each of the three knobs it does not name at its old value, as
  v2.13 did for the forecast mode, so every earlier experiment
  re-runs to the same numbers. New runners name `AMOUNT_ENV`.
  **Checked** on Brattain at 120 m, seed 0: the binary with no
  filter knob gives E95's amount-weighted report to the last digit;
  an old job through the harness gives E95's default-filter report;
  `AMOUNT_ENV` through the harness gives the amount-weighted one.
  125 unit tests of the example pass.
  **Not a commitment (rule 9).** A baseline to beat, as the forecast
  mode is. The library's own defaults are unchanged.

- v3.46 (2026-11-20, after E106, before E107's scan or any score on
  the pack or the test fires): a switch for the weight on
  yesterday's share (ticket DS-058).

  **E107 — can something known the night before say when to read
  yesterday's share alone?** *Question:* on Bear only yesterday's
  share at full weight works (+0.046 at three observations ahead;
  the mean of the two +0.008; with the window's weather +0.005).
  On unseen fires the mean is the safer forecast. *Design:* no model
  run; E105's pipeline unchanged. Rules, each known when the
  forecast is issued: the fire's area at or above the median, the
  upper quartile, the upper tenth of the training forecasts' (ln
  cells 8.48, 9.31, 9.88: 4,800, 11,000, 19,600 cells of 125 m);
  growth of at least 50 cells on each of the last three days; the
  upper quartile and three days' growth together. Where a rule is
  true the forecast reads yesterday's share alone, elsewhere the
  mean of the two. Runner `exp_r9_e107.py`. *Scan and promotion
  rule, fixed here:* five-fold by fire inside the 47 training fires;
  at three observations ahead, among rules that change at least 10
  fires, the one with the highest median gain over the mean among
  the fires it changes goes forward if that median is at least
  +0.003 and it is above the mean on at least 60 % of them;
  otherwise none, and then no rule is scored on the test fires or
  the pack: only how often each fires on each pack fire is reported.
  *Checked before this was written (rule 8), training forecasts
  only, no score:* the three area thresholds are the 50th, 75th and
  90th percentiles of ln area over the 1,588 training forecasts at
  three ahead, and 35, 21 and 9 of 47 fires have a forecast above
  them; 36 % of forecasts follow three days of growth, on 45 fires.
  Known from E104 and E105: on the test fires yesterday's share is
  ahead of the amount forecast on 12 of 37 at three days; on the
  pack, on Bear, Ferguson and Pier. *Gates, three ahead, if a rule
  is promoted:* (a) the test fires: among the fires it changes,
  above the mean on at least 60 % with a median gain of at least
  +0.003; (b) the pack at 120 m: within 0.005 of the model's table
  or above it on at least four of five fires. *Prediction, written
  before the scan:*
  (1) No rule is promoted: every rule's median gain over the mean
  among the fires it changes is below +0.003 at three ahead.
  (2) The area rules are below zero at the median at three ahead:
  size does not mark the fires where yesterday's share is the
  better forecast.
  (3) On the pack, no rule fires on most of Bear's and Pier's
  forecasts while leaving most of Brattain's and Buck's alone.
  *Stated risks:* five rules on 47 fires; a promoted rule is a
  candidate, to be believed only if both gates pass. Bear is one
  fire. *Stop rule:* none. *What each outcome means:* a rule
  passing both gates gives one no-model forecaster for both kinds of
  fire. None promoted, with (3) holding, says the switch is not in
  the fire's size or its recent run of growth, and Bear's difference
  has to be looked for in what the class tables assume (the
  denominator of the advance), not in a weight.

- v3.45 (2026-11-20, after E105, before E106 is scored on the pack
  or the test fires): the weather bound for the mean of the two
  no-model forecasts (ticket DS-057).

  **E106 — given the window's own weather, does the mean match the
  model on the pack at three days, and what is weather worth to the
  forecaster now carried?** *Question:* the mean of the fitted
  amount forecast and yesterday's share by row matches the model's
  table on the pack at one and two observations ahead and on two
  fires of five at three (E105). The model is given the window's
  wind; the mean is given the night before's weather. *Design:* no
  model run; E105's pipeline and arms, with two more: E100's bound
  arm (the logistic class fit on history and the window's own
  gridMET weather, mixed over the true-class tables), and the mean
  of that and yesterday's share. gridMET is an analysis, so both are
  upper bounds on what any weather forecast could give. Tables and
  fits from the 47 pre-fire FEDS fires of 2017-2019; scored on the
  pack's five pre-fire fires at 120 m and the FEDS fires of
  2020-2021. No scan. Runner `exp_r9_e106.py`. *Checked before this
  was written (rule 8):* `--check`, five-fold by fire inside the 47
  training fires, median gain over the distance table at one, two,
  three ahead (fires above): the mean (E105) +0.0109, +0.0077,
  +0.0097; the amount forecast with own weather +0.0182, +0.0135,
  +0.0147 (30, 29, 28 of 45, 42, 40); the mean with own weather
  +0.0151, +0.0142, +0.0156 (37, 32, 31). Fire by fire the mean
  with own weather is +0.0052, +0.0041, +0.0060 over the mean (30,
  25, 30 fires). Already seen: every other arm on the pack and the
  test fires (E100, E104, E105), among them the amount forecast with
  own weather on the pack at three ahead (Bear -0.055, Brattain
  +0.043, Buck +0.139, Ferguson -0.000, Pier +0.027) and yesterday's
  share (+0.046, +0.007, +0.100, -0.002, +0.028). By the convexity
  of the score the new mean on a pack fire is at least the average
  of those two: Bear -0.005, Brattain +0.025, Buck +0.120, Ferguson
  -0.001, Pier +0.028, against the model's +0.033, +0.016, +0.101,
  +0.004, +0.033. *Gates, three observations ahead:* (a) the test
  fires: the mean with own weather is above the mean (E105) on at
  least 60 % of fires with a median gain of at least +0.003; (b) the
  pack at 120 m: the mean with own weather is within 0.005 of the
  model's table or above it on at least four of five fires.
  *Prediction, written before scoring:*
  (1) Gate (a) passes, with a median gain of +0.004 to +0.009.
  (2) Gate (b) passes with four: every fire but Bear.
  (3) On Bear at three ahead the mean with own weather is not above
  the mean with the night before's (+0.008).
  (4) On the test fires the mean with own weather is within 0.003 of
  the amount forecast with own weather at the median, fire by fire,
  at every lead, and above the distance table on more fires.
  *Stated risks:* the bound is not a forecast: a real day-ahead
  forecast keeps an unknown share of it (the fetch, DS-044, is the
  operator's decision). Gate (b)'s floors leave Pier at the margin.
  *Stop rule:* none. *What each outcome means:* (a) passing sizes
  what a perfect weather forecast is worth to the forecaster now
  carried, and so the most the fetch could buy. (b) passing with
  Bear outstanding says the model's lead at three days on the pack
  is the window's weather on four fires and something else on Bear.
  (b) failing on fires other than Bear says the model's lead is not
  weather alone.

- v3.44 (2026-11-20, after E104, before E105 is scored on the pack
  or the test fires): the plain mean of the two no-model forecasts
  (ticket DS-056).

  **E105 — does a plain mean of the two no-model forecasts hold on
  both kinds of fire?** *Question:* the fitted amount forecast
  (E100) is best on unseen FEDS fires and on Brattain and Buck;
  yesterday's share by distance row (E102) on Bear, Ferguson and
  Pier; no table joins them (E104). *Design:* no model run; E104's
  pipeline and arms, with two more: the mean, cell by cell, of the
  amount forecast and yesterday's share; and the mean of the rank
  under the amount forecast and yesterday's share. Equal weights; no
  parameter and no scan. Tables and fits from the 47 pre-fire FEDS
  fires of 2017-2019; scored on the pack's five pre-fire fires at
  120 m and the FEDS fires of 2020-2021. Runner `exp_r9_e105.py`.
  *Checked before this was written (rule 8):* `--check`, five-fold
  by fire inside the 47 training fires, median gain over the
  distance table at one, two, three ahead (fires above): the amount
  forecast +0.0090, +0.0053, +0.0075 (29, 27, 28 of 45, 42, 40);
  yesterday's share +0.0048, +0.0030, +0.0022 (29, 25, 25); the mean
  +0.0109, +0.0077, +0.0097 (36, 33, 29); the rank under the mean
  +0.0099, +0.0090, +0.0091 (36, 32, 29) against the rank under the
  amount forecast +0.0068, +0.0069, +0.0066. Fire by fire the mean
  is +0.0018, +0.0018, +0.0004 over the amount forecast. Already
  seen, from E104: both forecasts on the pack and the test fires.
  From those and the convexity of the score, the mean's gain on a
  pack fire at three ahead is at least the mean of the two gains:
  Bear -0.001, Brattain +0.015, Buck +0.110, Ferguson -0.005, Pier
  +0.022. *Gates, three observations ahead:* (a) the test fires: the
  mean's median gain over the distance table is no more than 0.003
  below the amount forecast's and it is above the table on at least
  60 % of fires; (b) the pack at 120 m: the mean is within 0.005 of
  the model's table or above it on at least four of five fires.
  Both passing reads "one forecast with no model holds on both kinds
  of fire". *Prediction, written before scoring:*
  (1) Gate (a) passes.
  (2) Gate (b) fails: the mean stays more than 0.005 below the
  model's table on Bear and on at least one of Ferguson and Pier.
  (3) On the test fires the mean is above the distance table on more
  fires than either forecast alone at every lead.
  (4) On Bear at three ahead the mean gains between +0.005 and +0.03
  over the distance table.
  *Stated risks:* equal weights are not the best weights for either
  kind of fire. Bear has 9 forecasts at three ahead. *Stop rule:*
  none. *What each outcome means:* both gates passing gives a
  no-model forecaster to carry on both sets. (a) alone says the mean
  is a safe replacement for the amount forecast on unseen fires and
  the pack's running fires still need either the model or
  yesterday's share at full weight, which is a question of knowing
  the kind of fire in advance.

- v3.43 (2026-11-20, after E103, before E104's scan or any score on
  the pack or the test fires): the depth profile inside the fitted
  amount forecast (ticket DS-055).

  **E104 — does yesterday's share by row add to the fitted amount
  forecast?** *Question:* E100's fitted forecast of the class of a
  fire's advance, mixed over true-class distance tables, is the best
  issuable forecast on unseen fires and fails on Bear (-0.047),
  where a no-model table keyed on yesterday's share by distance row
  gains +0.034 on all of Bear's forecasts (E102). The class says how
  big a day; yesterday's share says where along the distance axis.
  *Design:* no model run; E100's pipeline unchanged (forecasts from
  a fire's fourth observation with weather on file; tables and fits
  from the 47 pre-fire FEDS fires of 2017-2019; trees on history and
  the night before's weather averaged with the base frequencies).
  Yesterday's share in E102's five classes. Arms: distance
  (reference); the model's table; the amount forecast (E100);
  yesterday's share alone (E102's table on these forecasts); *joint*
  (P(class) x the class's table by distance and yesterday's share;
  under 200 training cells, the class's distance value); *product*
  (the amount forecast times, row by row, the ratio of the
  yesterday's-share table to the distance table, clipped to 0..1);
  each of amount, joint and product under the rank of the model's
  probability; the true class. Runner `exp_r9_e104.py`. *Scan and
  promotion rule, fixed here:* five-fold by fire inside the 47
  training fires (`--scan`); at three observations ahead the form
  (joint or product) with the higher median gain over the amount
  forecast goes to the pack and the test fires if that median is at
  least +0.003 and it is above the amount forecast on at least 60 %
  of the scan's fires; otherwise neither goes, and on the pack and
  the test fires only the amount forecast, yesterday's share alone
  and the model's table are read. *Checked before this was written
  (rule 8):* `--check`, in sample on the 47 training fires (the
  instrument only; the trees are fitted to these forecasts, so the
  class forecast is close to the true class): the amount forecast
  +0.055 to +0.064 over distance, the true class +0.066 to +0.075,
  yesterday's share alone +0.003 to +0.004; over the amount
  forecast, the joint form +0.0009, +0.0002, +0.0004 at one, two,
  three ahead and the product form -0.003 to -0.004. So with the
  class nearly known, yesterday's share adds almost nothing: it may
  be a stand-in for the class. Nothing out of fold was seen.
  *Gates, three observations ahead:* (a) the test fires: the
  promoted form is above the amount forecast on at least 60 % of
  fires with a median gain of at least +0.003; (b) the pack at 120
  m: the promoted form is within 0.005 of the model's table or above
  it on at least four of five fires (E100's gate, which the amount
  forecast failed with two). *Prediction, written before the scan
  and before scoring:*
  (1) Neither form meets the bar in the scan: the joint form's
  median gain over the amount forecast is within 0.002 of zero at
  every lead and the product form's is below zero at three.
  (2) On the pack at three ahead, yesterday's share alone, on these
  forecasts, is above the amount forecast on Bear by at least 0.05
  and within 0.005 of the model's table or above it on at least
  three of five fires.
  (3) On the test fires yesterday's share alone gains less at the
  median than the amount forecast at every lead.
  *Stated risks:* the joint table has 25 classes per row and class,
  the kind of table that has not travelled (E103). Bear has 9
  forecasts at three ahead in this pipeline. *Stop rule:* none.
  *What each outcome means:* a form that passes (a) and (b) is the
  forecaster to carry forward and needs no model. If neither is
  promoted and (2) and (3) hold, the two no-model forecasts are each
  best on a different kind of fire (the class forecast on FEDS
  fires, yesterday's row-wise share on the pack's running fires) and
  what would join them is not a table product.

- v3.42 (2026-11-20, after E102, before E103's scan or any score on
  the pack or the test fires): a no-model depth profile of the
  forecast's own length (ticket DS-054).

  **E103 — does a no-model profile hold at three days, and does the
  model's profile add to it?** *Question:* a table keyed on the
  share of each distance row that burned over the day before, with
  no model, matches the model's table at one observation ahead and
  trails it at three (E102). Yesterday's share describes one day and
  was asked about three. *Design:* no model run; E102's forecasts,
  reports, class edges and scoring; tables from the 47 pre-fire FEDS
  fires of 2017-2019 split by whether the fire grew the day before.
  No-model keys: yesterday's share (E102); the matched share (for a
  forecast L observations ahead, the share of each row that burned
  over the last L observations, from the edge as it was L
  observations ago; a fire's first L forecasts use the longest
  window there is; the same five classes); both together. With the
  model: each single share x the model's profile (E102's six classes
  of the row mean), and each single share x the rank of the model's
  probability (E96). Runner `exp_r9_e103.py`. *Scan and promotion
  rule, fixed here:* the three no-model tables five-fold by fire
  inside the 47 training fires (`--scan`); the one with the highest
  median gain over the distance table at three observations ahead is
  "the no-model profile"; within 0.0005, the one with fewer classes
  (yesterday's, then matched, then both). All arms are then scored
  on the pack's five pre-fire fires at 120 m (primary) and 30 m and
  the 44 FEDS fires of 2020-2021; the gate reads the promoted one.
  *Checked before this was written (rule 8):* `--edges`, training
  fires only: the matched share is zero for 85, 77 and 70 % of cells
  at one, two, three ahead, and 47 and 94 of 1,729 and 1,682
  forecasts have a window shorter than the lead. `--check`, in
  sample on the 47 fires the tables are counted on (the instrument
  only; the no-model arms do not depend on the filter), median gain
  over distance at one, two, three ahead: yesterday's share +0.007,
  +0.005, +0.002; the matched share +0.007, +0.002, -0.001; both
  +0.007, +0.008, +0.003; the model's whole table +0.003, +0.003,
  +0.004. The first draft of this plan had the matched share as the
  only no-model key and as the gate's arm; having seen it below
  yesterday's in sample on the training fires, the scan and the
  promotion rule were added before anything else was run. Already
  seen, from E102: yesterday's share on the pack and the test fires
  (pack at 120 m, three ahead: within 0.005 of the model's whole
  table or above it on Bear, Buck and Ferguson; 0.014 below on
  Brattain, 0.007 on Pier). If the scan promotes yesterday's share
  the gate's answer is therefore known (three of five) and the
  experiment's content is its other arms. *Gate, the pack at 120 m,
  amount weights, three observations ahead (v3.30):* the promoted
  no-model table is within 0.005 of the model's whole table or above
  it on at least four of five fires. A pass reads "at three days as
  at one, the model's map on the pack is matched by a table of the
  fire's own recent reach". *Second samples:* the same count at 30
  m; even- and odd-numbered forecasts. The promoted table is also
  read against the standing gate on the test fires at three ahead.
  *Prediction, written before the scan and before scoring:*
  (1) The scan promotes yesterday's and matched together; the
  matched share alone is the lowest of the three at two and three
  ahead.
  (2) The gate fails: the promoted table is more than 0.005 below
  the model's whole table on Brattain and on at least one other
  fire.
  (3) On the pack at 120 m, three ahead, the matched share alone is
  below yesterday's share on at least three of five fires.
  (4) Yesterday's share x the model's profile is above yesterday's
  share alone by at least 0.005 on Brattain and Pier at three ahead,
  and within 0.005 of it on Bear and Buck.
  (5) On the 44 test fires yesterday's share x the model's rank
  gains a median +0.001 to +0.004 over yesterday's share alone at
  every lead.
  *Stated risks:* the scan is on FEDS fires and the gate on the
  pack; the key that is best on one may not be on the other. Five
  pack fires. *Stop rule:* none. *What each outcome means:* a pass
  says the model's map can be matched on the pack from the fire's
  own record at every lead tested. A fail with (4) holding says the
  model's contribution at two and three days is its rolled-forward
  profile, which the fire's record does not hold, and the forecast
  to carry is the no-model share with the model's profile on it.

- v3.41 (2026-11-20, after E101, before E102 is scored on the pack
  or the test fires): the model's depth profile (ticket DS-053).

  **E102 — is the spread model's addition its depth profile?**
  *Question:* of what the model's probability adds to a distance
  table, the order of cells within a distance row is +0.003 (E96)
  and the day's total, as the model's expected count, adds nothing
  to a fit that has the fire's history (E101). On Bear the model's
  table still gains +0.033. By elimination what is left is how its
  probability falls with distance on the day. *Design:* no model
  run; E96's forecasts, reports and scoring (stored reports of E88
  and E92's confirmation on FEDS fires, E95 on the pack at 120 m,
  E76 and E94 at 30 m; both filters; tables counted on the 47
  pre-fire FEDS fires of 2017-2019, split by whether the fire grew
  the day before). For one forecast and one distance row, the row's
  mean probability (histogram columns at their midpoints) in six
  classes: zero; to 0.01; to 0.03; to 0.10; to 0.30; above. Tables:
  distance (reference); distance x probability (the whole, E88);
  distance x rank (where, E96); distance x row mean (the model's
  profile); distance x row mean x rank (should recover the whole if
  nothing else is in it); and with no model, distance x the share of
  the same row that burned over the day before, from the edge as it
  then was (zero; to 0.02; to 0.10; to 0.30; above; a fire's first
  forecast reads the distance table). A bin with under 200 training
  cells takes the next coarser table's value. Scored on the pack's
  five pre-fire fires at 120 m (primary) and 30 m, and the 44 FEDS
  fires of 2020-2021. Runner `exp_r9_e102.py`. *Checked before this
  was written (rule 8):* `--edges`, the training fires only, no
  table: with the edges above the row mean is zero for 85 to 95 % of
  cells and the five classes above zero each hold 1 to 3 %;
  yesterday's share is zero for 85 %, then 9, 4, 2 and 1 %. The
  edges were not changed after. `--check`, in sample on the 47 fires
  the tables are counted on (the instrument only), median gain over
  distance with amount weights at one, two, three ahead: where
  +0.002, +0.002, +0.003; the model's profile +0.004, +0.001,
  +0.003; profile and where +0.004, +0.004, +0.006; the whole
  +0.003, +0.003, +0.004; yesterday's share +0.007, +0.005, +0.002.
  Nothing was scored on the pack or the test fires. *Gate, the pack
  at 120 m, amount weights, three observations ahead (v3.30):* the
  model's profile gains at least half of what the whole table gains
  on at least four of five fires. A pass reads "what the model adds
  on the pack is mostly its depth profile". *Second samples, fixed
  here:* the same count at 30 m; each fire's even- and odd-numbered
  forecasts. *The no-model profile* is read against the standing
  gate on the test fires at three ahead (above the distance table on
  at least 60 % of fires, median at least +0.01). *Prediction,
  written before scoring:*
  (1) The gate passes: at least half on Bear, Brattain, Buck and
  Pier; under half on Ferguson.
  (2) Profile and where together are within 0.003 of the whole on at
  least four of five pack fires at three ahead.
  (3) On the 44 test fires with amount weights the model's profile
  gains a median +0.001 to +0.004 at every lead.
  (4) Yesterday's share, with no model, gains more at the median
  than the model's whole table on the test fires at one day, and
  fails the standing gate at three.
  (5) On the pack at three ahead yesterday's share is below the
  model's profile on at least three of five fires.
  *Stated risks:* the row mean is taken from ten-wide probability
  columns, so a row with a few cells at 5 % and a row with a few at
  0.5 % read alike. The profile and the day's total are not
  independent: a deep profile is a large day. The pack verdict is
  five fires. *Stop rule:* none. *What each outcome means:* a pass
  with (2) holding closes the split of the model's addition: place
  within a row, +0.003; the profile, the rest. If (5) fails as well,
  the profile can be had from the fire's own yesterday and the model
  is not needed for it. A fail says the model's table holds
  something that is neither the order of cells in a row nor the
  row's level, and the within-row spread of its probability is the
  thing to look at.

- v3.40 (2026-11-20, after E100, before E101's scan or any score on
  the pack or the test fires): the model's expected count and the
  fire's half-days as predictors of the amount (ticket DS-052).

  **E101 — is the model's amount the same information as the fitted
  amount, and do the half-days add to the combined forecaster?**
  *Question:* E100's fitted forecast of the amount (history and the
  night before's weather) beat the model's map on unseen FEDS fires
  and lost to it on Bear, Ferguson and Pier of the pack. The model's
  own expected count of burned cells was never a predictor in that
  fit, and E99's half-days were never in this pipeline. *Design:* no
  model run; E100's pipeline unchanged (forecasts, distance rows,
  classes, true-class tables, boosted trees averaged with the base
  frequencies; tables and fits from the 47 pre-fire FEDS fires of
  2017-2019). Predictor sets of the class fit: night (E100's, the
  reference); model (ln(1 + the model's expected count of burned
  cells over the window, mean of five seeds), and that count over
  the cells on the edge); night + model; half-days + night (E99's
  nine half-day terms; FEDS fires only, the pack's daily masks have
  none); half-days + night + model. Each read two ways: mixed over
  the true-class distance tables ("amount") and over the true-class
  tables by distance and the rank of the model's probability
  ("rank"). Runner `exp_r9_e101.py`.
  (a) No scan: night, model and night + model as amount forecasts on
  the pack's five pre-fire fires at 120 m (primary) and the FEDS
  fires of 2020-2021; with them, per fire, the rank correlation of
  the true gain with the model's count and with yesterday's gain.
  (b) Scan, five-fold by fire inside the 47 training fires: night +
  model, half-days + night, half-days + night + model, read under
  rank against the night set under rank. *Promotion rule, fixed
  here:* at three observations ahead, the candidate with the highest
  median gain over the night set goes to the test fires if that
  median is at least +0.003 and it is above the night set on at
  least 60 % of the scan's fires; on a tie the set with fewer
  predictors; otherwise none goes. +0.003 is the size of the model's
  whole knowledge of place (E96): a smaller addition is not worth a
  further source of data. On the test fires only the night set and
  the promoted one are read under rank.
  *Checked before this was written (rule 8), `--check`, the 47
  training fires only, no fit and no score:* the half-day terms read
  from the FEDS files line up with the scenarios (cells burned at
  the issuing step differ by 0). The model's expected count over the
  true gain on growth windows, quartiles: 0.49 / 1.04 / 2.00 at one
  ahead, 0.52 / 1.26 / 2.68 at three. Rank correlation with the true
  gain within a fire, median over fires: the model's count +0.61,
  +0.59, +0.51 at one, two, three ahead; yesterday's gain +0.64,
  +0.65, +0.61. Already seen, from E100: the model's table and the
  night-set amount forecast on the pack and on the test fires.
  *Gate (a), the pack at 120 m, three observations ahead (v3.30):*
  the amount forecast from night + model is within 0.005 of the
  better of the model's table and the night-set amount forecast, or
  above it, on at least four of five fires. A pass reads "the
  model's amount can be carried into a fitted forecaster as one
  number". *Gate (b), the test fires, three ahead:* the promoted
  set under rank is above the night set under rank on at least 60 %
  of fires with a median gain of at least +0.003. *Prediction,
  written before the scan and before scoring:*
  (1) Gate (a) fails: on Bear the amount forecast with the model's
  count stays more than 0.005 below the model's table.
  (2) On the pack the amount forecast from night + model is above
  the one from night on at least three of five fires at three ahead.
  (3) On the test fires the median gain of night + model over night,
  as amount, is within 0.002 of zero at every lead.
  (4) The model's count has the higher rank correlation with the
  true gain on at least three of five pack fires at three ahead, and
  on fewer than half of the test fires at every lead.
  (5) The scan promotes a set with the half-days in it; on the test
  fires its median gain over the night set is above zero and under
  +0.003 at three ahead, so gate (b) fails.
  *Stated risks:* the class fit learns what the model's count is
  worth on FEDS fires, where it is no better than yesterday's gain,
  and is then applied to the pack, where the model's amount is good.
  The count is the mean of five runs, smoother than one run's. The
  test fires of (b) are the fires E99 scored its half-days on: a
  second pipeline, not a second sample of fires. *Stop rule:* none.
  *What each outcome means:* gate (a) passing says the model can be
  used as an amount predictor inside a fitted forecaster and its map
  is not needed for the amount. Failing with the fit ignoring the
  count (prediction 3 holding and the pack unchanged from E100) says
  the worth of the model's amount is particular to the fires it is
  learned on, and a forecaster for the pack's kind of fire needs the
  pack's kind of truth to learn from. Gate (b) passing makes the
  promoted set the best issuable forecast; failing leaves E100's.

- v3.39 (2026-11-20, after E99, before E100 is scored on the pack
  or the test fires): the no-model amount forecaster against the
  spread model (ticket DS-051).

  **E100 — where the spread model is good, does a forecast of the
  amount with no model in it do as well?** *Question:* the model's
  addition to a distance table is mostly amount: +0.02 on the pack,
  +0.003 on unseen FEDS fires (E96). A no-model amount forecast adds
  +0.010 from the night before on unseen FEDS fires (E99). Different
  forecasts and distances; here one pipeline. *Design:* no model
  run. The forecasts and distance rows of the model's own reports.
  Tables and class fits from the 47 pre-fire FEDS fires of 2017-2019
  (E92's amount-weighted runs); scored on the pack's five pre-fire
  fires at 120 m (E95's amount-weighted runs; primary) and on the 44
  FEDS fires of 2020-2021. Forecasts from a fire's fourth
  observation with gridMET weather on file (for a pack fire, the
  weather file of the same fire in the FEDS set). Arms: the distance
  table split by grew or not (reference); distance x the model's
  probability; the true-class tables mixed under a class forecast
  from history and the night before's weather (trees averaged with
  the base frequencies; daily masks have no half-days); the same
  under the logistic fit with the window's own weather (a bound);
  the true-class tables by distance and the rank of the model's
  probability, mixed under the night-before forecast; the true
  class. Runner `exp_r9_e100.py`. *Checked before this was written
  (rule 8):* five-fold by fire inside the 47 training fires
  (`--check`). Seen there, median gain over the distance table at
  one, two, three ahead: the model -0.003 to +0.002; the
  night-before amount forecast +0.009, +0.005, +0.008; with the
  window's own weather +0.018, +0.014, +0.015; the model's rank
  under the amount forecast +0.007 at each; the true class +0.064 to
  +0.078. Nothing was scored on the pack or the test fires. *Gate,
  the pack at 120 m, three observations ahead (v3.30):* the
  night-before amount forecast is within 0.005 of the model's table
  or above it on at least four of five fires. A pass reads "the
  amount forecast matches the model where the model is best". *
  Prediction, written before scoring:*
  (1) The gate fails: the model is ahead by more than 0.005 on at
  least two pack fires, Buck among them.
  (2) With the window's own weather the amount forecast is within
  0.005 of the model or above it on at least three of five pack
  fires.
  (3) On the 44 unseen FEDS fires the night-before amount forecast's
  median gain is above the model's at every lead, and it is ahead of
  the distance table on at least 60 % of fires.
  (4) The model's rank under the amount forecast is not above the
  amount forecast alone by more than +0.003 at the median, on the
  pack or on the 44.
  *Stated risk:* the class forecast is fitted on growth read from
  FEDS perimeters and applied to growth read from the pack's masks
  coarsened to 120 m. *Stop rule:* none. *What each outcome means:*
  a pass says the spread model's value on the pack can be had from a
  table and a small fitted forecaster, and what is left to the model
  is +0.003 of place. A fail with (3) holding says the model's
  filter reads the amount better than history and yesterday's
  weather do on fires it is fitted to day by day, and worse on
  fires rebuilt from perimeters: the thing to learn from the model
  is how its filter gets the amount on the pack.

- v3.38 (2026-11-20, after E98's scan, before E99): the weather
  upper bound on the test fires; the fire's last half-days (ticket
  DS-050).

  **E99 — (a) does the window's own weather forecast the amount on
  unseen fires; (b) do the fire's last half-days?** *Question:*
  inside the training fires E98's two arms given the window's own
  weather gained +0.015 to +0.02 over the grew-or-not table, the
  first addition to clear +0.01, and no issuable arm did. Whether a
  real weather forecast is worth fetching depends on (a). FEDS
  records growth and new fire pixels every twelve hours, on file the
  night before and unused; (b). *Design:* no model run; E98's
  forecasts, classes, tables and fits unchanged. (a) The logistic
  arm (primary) and the halved-trees arm with the window's own
  weather, fitted on the 56 training fires, scored on the 44 fires
  of 2020-2021; no other arm is scored there. (b) Two predictor
  sets added to history: the last four 12-hour steps' cells gained
  and new fire pixels and the share of yesterday's gain in its
  second half; that plus the night before's weather. Five-fold by
  fire inside the training fires, E98's promotion rule unchanged
  (the best issuable arm at three days goes to the test fires if its
  out-of-fold median gain is at least +0.01 and it is ahead on at
  least 60 % of fires; else the same at one day; else nothing).
  Runner `exp_r9_e99.py`. *Checked before this was written (rule
  8):* the half-day predictors build on one training fire (values
  seen: about 1,200 cells and 60 fire pixels per half-day, share
  0.53); E98's table re-prints unchanged after the runner was
  generalised. E98's scan was seen. No arm with the half-days was
  fitted and nothing was scored on the test fires. *Gate (a),
  standing, at three days (v3.30):* the logistic arm above the
  grew-or-not table on at least 60 % of test fires with a median
  gain of at least +0.01. *Prediction, written before the runs:*
  (1) Gate (a) passes.
  (2) The logistic arm's median gain at one day on the test fires is
  at least +0.008.
  (3) The halved-trees arm is within 0.008 of the logistic one at
  every lead on the test fires.
  (4) No arm with the half-days meets the bar at three days.
  (5) The best half-days arm at one day gains between +0.004 and
  +0.014 out of fold.
  (6) In the halved trees the half-days add to history at one day
  (above +0.0056 at the median).
  *Stop rule:* the promotion rule for (b). *What each outcome
  means:* (a) passing makes a real day-ahead forecast the next thing
  worth fetching, and the stake is its share of +0.015; failing says
  the training fires' gain was theirs. (b) a promoted arm that
  passes on the test fires is the first issuable addition over
  +0.01.

- v3.37 (2026-11-20, after E97, before the E98 scan): a forecast of
  the amount mixed into the table (ticket DS-050).

  **E98 — can the class of tomorrow's advance be forecast well
  enough to pay?** *Question:* E97: the true class of a fire's
  advance is worth +0.08 to a distance table on unseen fires;
  yesterday's class, +0.009 at one day and +0.0025 at three. A
  forecaster that gives each class a probability can hedge, and can
  read the last three days, the fire's age and size, and weather.
  *Design:* no model run. Forecasts at every night pass from a
  fire's fourth day with gridMET weather on file (E73's days), one
  to three days ahead. Classes of the advance over the window: no
  growth, then four at the training quartiles. A cell's probability
  is the mixture of the true-class tables under the class forecast.
  Class forecasters: training frequencies by grew or not; boosted
  trees (E73's, defaults); the trees averaged half and half with
  those frequencies; multinomial logistic regression on standardised
  predictors. Predictors: history; history + the night before's
  weather; history + the window's own weather (an upper bound, not
  issuable). Runner `exp_r9_e98.py`. *Scan:* five-fold by fire
  inside the 56 training fires of 2016-2019 (`--scan`). *Promotion
  rule, fixed now:* of the issuable arms (not the window's own
  weather), the one with the highest out-of-fold median gain over
  the grew-or-not table at three days goes to the 44 test fires if
  that gain is at least +0.01 and it is ahead on at least 60 % of
  the training fires. If none does, the same at one day, reported as
  a one-day result. If none does at either, nothing is scored on the
  test fires. *Checked before this was written (rule 8):* the first
  form of the runner, out of fold on the training fires. Seen there:
  the trees make the mixture worse than the reference (history
  -0.014, -0.014, -0.019 at one, two, three days; with the night
  before's weather -0.003, -0.013, -0.020; with the window's own
  +0.003, -0.002, +0.006); the frequencies by grew or not +0.005,
  +0.004, +0.003; E97's table +0.002, +0.003, +0.003; the true class
  +0.066, +0.073, +0.081. The logistic and the halved arms were
  added after seeing that and have not been run. *Prediction,
  written before the scan:*
  (1) No issuable arm meets the bar at three days.
  (2) The logistic fit with the night before's weather gains between
  -0.005 and +0.008 at one day.
  (3) The logistic fit with the window's own weather is above the
  one with the night before's at the median at every lead.
  (4) The halved trees are within 0.006 of the frequencies by grew
  or not at every lead, for history and for the night before.
  *Stop rule:* the promotion rule. *What each outcome means:* a
  promoted arm that passes on the test fires is the first addition
  to the table to clear +0.01. No promotion says the amount is not
  forecastable from these predictors at this sample size, and the
  +0.08 stays a ceiling: the remaining sources are the fire itself
  in more detail (what the pack's filter reads) and more fires.

- v3.36 (2026-11-20, after E96, before E97 is scored on the test
  fires): the amount in the table, with no model (ticket DS-050).

  **E97 — does a table split by how much the fire advanced
  yesterday beat one split by whether it grew?** *Question:* E96:
  what the spread model adds to a distance table is mostly a
  forecast of the amount, worth +0.02 on the pack and +0.003 on the
  hundred fires, where the true amount is worth +0.07 to +0.10
  (E94). The table knows the amount only as grew or not (E75, E83).
  *Design:* no model run. E83's forecasts and split (every night
  pass; one, two, three days ahead; counted on the 56 FEDS fires of
  2016-2019, scored on the fires of 2020-2021). A fire's advance
  over a day is the cells it gained over the cells on its edge at
  the start. Tables by distance from the edge that moved and:
  grew or not (E83's, the reference); yesterday's advance in four
  classes cut at the training quartiles, with first day and no
  growth kept apart (primary); the three-day mean advance in the
  same form; the true advance over the forecast's own window in the
  same form (a ceiling, not a forecast). A class and bin with under
  200 training cells takes the pooled value. Runner
  `exp_r9_e97.py`. *Checked before this was written (rule 8):* the
  runner in sample on its 56 training fires (`--check`). Seen: the
  class edges (0.31, 0.67, 1.47 cells per edge cell); in-sample
  median gain over grew-or-not of +0.0045, +0.0030, +0.0020 at one,
  two, three days for yesterday's classes (ahead on 33 to 34 of 55),
  -0.002 for the three-day mean, +0.068 to +0.078 for the true
  amount's class. Nothing was scored on the test fires. *Gate
  (standing, at three days, v3.30):* yesterday's classes above the
  reference on at least 60 % of the test fires with a median gain of
  at least 0.01. *Prediction, written before scoring:*
  (1) The gate fails: the median gain at three days is between
  -0.002 and +0.005.
  (2) At one day the median gain is under +0.006 and yesterday's
  classes are ahead on fewer than 70 % of fires.
  (3) The three-day mean is not above the reference at the median at
  any lead.
  (4) The true amount's class gains at least +0.05 at the median at
  every lead and is ahead on at least 90 % of fires.
  *Stop rule:* none; the in-sample check already says the primary
  will fail, and the test-fire score is run for the record and for
  the ceiling. *What each outcome means:* a fail with the ceiling
  intact says the amount is worth a great deal and yesterday's
  amount does not carry it: what is missing is a forecast of
  tomorrow's amount, and the candidates are the weather (E73, E80)
  and whatever the filter reads from the fire's shape on the pack
  that it cannot read from FEDS perimeters.

- v3.35 (2026-11-20, after E95, before E96 is scored): where, or
  how much (ticket DS-048).

  **E96 — is what the model adds to a distance table knowledge of
  where, or of how much?** *Question:* the amount-weighted model's
  map adds +0.02 to +0.03 to a distance table on the pack at any
  grain and with tables from 47 unrelated fires (E94, E95), and
  +0.006 on 44 unseen FEDS fires. E94's cut between place and amount
  (a table scaled to the model's expected count) did not survive its
  second sample. *Design:* no model run. Within one forecast and one
  distance row each cell gets a rank: the share of that row's cells
  the model rates strictly lower. Ranks carry which cells the model
  prefers at a distance and nothing of how much it expects to burn.
  Three tables counted on the 47 pre-fire FEDS fires of 2017-2019
  (E88's and E92's runs), split by yesterday: distance; distance x
  rank (five classes: nothing rated lower; up to 0.5; to 0.8; to
  0.95; above); distance x probability. Scored on the pack's five
  pre-fire fires at 120 m (E95's runs; primary), at 30 m (E76, E94)
  and on the 44 FEDS fires of 2020-2021, both filters; the pack also
  with tables from the other four pack fires. "Where" is distance x
  rank over distance; "where and how much" is distance x probability
  over distance. Runner `exp_r9_e96.py`. *Checked before this was
  written (rule 8):* the rank binning on a toy row; the three tables
  in sample on the 47 fires they are counted on (seen: where +0.002
  to +0.003, where and how much +0.003 to +0.004 at the median, both
  filters). Nothing was scored on the pack or on the 44. E94's three
  looks and E95's follow-ups were seen. *Gate, the pack at 120 m,
  amount weights, three observations ahead (v3.30), 47-fire tables:*
  where is at least half of where-and-how-much on at least four of
  five fires. A pass reads "mostly where"; a fail, "mostly how
  much". *Prediction, written before scoring:*
  (1) The gate fails: where is under half on at least two fires.
  (2) On Buck where is under a quarter of the whole.
  (3) On the 44 unseen fires with amount weights the median where is
  between +0.001 and +0.004 at every lead and above zero on at least
  60 % of fires.
  (4) On the pack at 120 m at three ahead the default filter's where
  is within 0.005 of the amount-weighted filter's on at least four
  of five fires: the knowledge of place is the model's, and the
  filter changes the amount.
  *Second sample (rule 10), fixed now:* the even- and odd-numbered
  forecasts of each pack fire; the 30 m runs; the four-fire tables.
  The reading is reported as settled only if the gate's verdict is
  the same at 30 m and with four-fire tables. *Stop rule:* none.
  *What each outcome means:* mostly where: the spread model's
  geometry pays, and work on direction inside it (sector weights,
  DS-017) is worth a run. Mostly how much: what pays is a forecast
  of the day's amount, which a filter fitted to the fire's recent
  growth gives, and the cheaper route is an amount forecast feeding
  the table.

- v3.34 (2026-11-20, after E94, before the E95 runs): the grain
  alone (ticket DS-048).

  **E95 — is it the grain?** *Question:* a table reading distance x
  the amount-weighted model's probability gains +0.013 to +0.22 over
  distance on the pack at 30 m (E94) and +0.006 on FEDS perimeters at
  125 m (E92). Fires, truth, wind and grain all differ. How much of
  the gain goes when only the grain changes? *Design:* the pack's
  five pre-fire scenarios coarsened two-, four- and eight-fold (60,
  120, 240 m; a block's fuel is its most common class, its elevation
  the mean, and it has burned when half its sub-cells have; ticks a
  day 50 / k; truth and model coarsened together), the model run on
  each with the default filter and with E94's amount-weighted mode,
  seeds 0-4, `SMC_LEAD=3`: 150 runs. The 30 m column is E76's and
  E94's reports. Per fire, lead, filter and grain: the gain of
  distance x probability over distance, tables counted on the other
  four pre-fire fires of the same filter and grain, a bin with under
  200 cells taking its distance row's value (as E76, E88); the raw
  map's Brier skill; the consensus mask's tolerant F1 and growth
  over observed. Runner `exp_r9_e95.py`. *Checked before this was
  written (rule 8):* the 120 m set and the default filter on it, two
  seeds, are E88's diagnostic (seen: its gain at one ahead, mean
  +0.012 against +0.03 at 30 m, and its raw map). One amount-weighted
  run was made on Buck at each of 60, 120 and 240 m to see that the
  mode runs (20 s, 3 s, 0.6 s); the 120 m run's console line of
  whole-grid means was seen, no skill, gain or histogram was read.
  E94's result and its three diagnostics were seen. *Gate, at three
  observations ahead (v3.30), amount weights:* the gain at 120 m is
  below half the gain at 30 m on at least four of five fires. A pass
  reads "the grain accounts for at least half of what the model adds
  on the pack"; a fail, "the gain survives the grain". *Prediction,
  written before the runs:*
  (1) The gate passes.
  (2) At three ahead with amount weights the gain falls at every
  step, 30 to 60 to 120 to 240 m, on at least three of five fires.
  (3) At 120 m the amount-weighted gain is above the default
  filter's on at least four of five fires at one ahead and at three
  (E94's ordering survives the grain).
  (4) At 120 m the amount-weighted consensus grows 0.8 to 1.5 times
  the observed at one ahead on at least four of five fires.
  (5) At 120 m Brattain's amount-weighted raw map at three ahead is
  below its default one (E94's exception is the fire, not the grain).
  *Secondary, reported, not gated:* the same gain with the bin
  threshold scaled to the same ground area (200 cells at 30 m, 50 at
  60 m, 12 at 120 m and at 240 m): a 200-cell bin covers sixteen
  times the ground at 120 m, so the fixed threshold alone removes
  bins. If the two columns disagree about the gate the result is
  reported as depending on the threshold. *Stop rule:* none. *What
  each outcome means:* a pass points the hundred-fire shortfall at
  the grid, and the test after it is the model on FEDS fires at a
  finer grain; a fail points at the perimeters, the wind or the
  fires (DS-047).

- v3.33 (2026-11-20, before the E94 run): the amount-weighted model
  on the pack at 30 m (ticket DS-048).

  **E94 — at the grain it was built for, with an honest amount, what
  does the model know about place?** *Question:* on FEDS perimeters
  at 125 m the model's map adds about +0.005 to a distance table
  whatever is done to its ensemble (E88, E90 to E93). On the pack's
  30 m masks it added +0.03 (E76), with the default filter, a map
  over-burning 1.1 to 4.2 times, and Bear's tail. E92's mode
  forecasts the right amount on unseen fires. Does it on the pack,
  and does the model's addition to distance survive, grow or shrink
  when the amount is honest? *Design:* six fires x seeds 0-4,
  `prefire_lf2016` on the re-stamped pack with Bear ending at 2
  September, default forecast mode named, `SMC_WEIGHT=amount`, the
  prior floor on `p0` at 0.02, `SMC_BETA=3` (E92's confirmed arm,
  unchanged), `SMC_LEAD=3`: 30 runs. Against E76's 30 runs, with
  E76's Bear forecasts cut to the same 15 observations. Per fire and
  lead: the raw map's Brier skill; the gain of a table reading
  distance x the model's probability over distance (tables from the
  other five fires of the same arm); the consensus mask's tolerant
  F1 and growth over observed. Runner `exp_r9_e94.py`. *Checked
  before this was written (rule 8):* the mode is E92's, run 480
  times on the FEDS scenarios; the dry run lists 30 jobs; the binary
  runs the trimmed Bear (15 observations). No pack run was made in
  this mode. *Gate, at three observations ahead (v3.30), pre-fire
  fires:* the raw map's skill is above the default's on at least
  four of five, and the gain over distance is not more than 0.005
  below the default's on at least four of five. *Prediction, written
  before the run:*
  (1) The gate passes.
  (2) The consensus mask's growth over observed at one ahead is
  between 0.8 and 1.4 on at least four of six fires (it was 1.0 to
  3.5 with the default filter).
  (3) The raw map's skill at three ahead is above zero on at least
  two of the five pre-fire fires and below the five-fire distance
  table on all five.
  (4) Tolerant F1 at one ahead is within 0.02 of the default's on at
  least four of six fires.
  *Stop rule:* none. *What each outcome means:* a pass makes the
  amount-weighted mode the model's best form on both sets of fires
  and the candidate for the default (rule 9: decided separately). A
  fail on the gain says the model's addition to distance on the pack
  came with its over-burn, and E76's +0.03 was not the model
  knowing where.

- v3.32 (2026-11-19, before the E93 scan, after E92's scan): members
  that disagree about direction (ticket DS-049).

  **E93 — if the members push in different directions, is their mean
  a better probability?** *Question:* no weighting of the members
  makes the raw map honest. E92's scan (seen before this was
  written): held to the right amount of new fire (consensus growth
  1.13 times the observed) the map still scores −0.21 on the training
  fires; E90's floor arm scored +0.02 by forecasting less than
  half the growth. The members differ in speed, never in side. The
  model has a per-member wind rotation gene and a wind-strength
  gene. Opened wide, do they give the ensemble the missing kind of
  spread? *Design:* scan on the 47 pre-fire FEDS fires of 2017-2019,
  seed 0, default weights: `SMC_WIND_ROT_GENE=180` with the default
  prior; with the prior floor at 0.02; and that with the wind-strength
  gene allowed to 5 (default 1.5). The arm with the highest median
  raw-map skill on the training fires is run on all 96 scenarios
  with seeds 0-4. Runner `exp_r9_e93.py`. *Checked before this was
  written (rule 8):* both knobs are documented and were run in
  Rounds 6 and 7 (E30b, E45); the wind law at 3 m/s and strength 5
  gives exp(15 x 0.045) = 2.0 downwind and exp(15 x (0.045 - 0.262))
  = 0.04 upwind from the config's `c1` and `c2`. No run was made for
  this. *Gate, on the 44 test fires at three observations ahead
  (v3.30):* what the confirmed arm's map adds to distance when read
  by a table (distance x probability over distance) is at least 0.005
  above the default's (+0.0076), and its raw map's median skill is
  not below the floor arm's (+0.055). *Prediction, written before
  the scan:*
  (1) With the default wind strength the rotation changes the raw
  map's median by less than 0.05 either way: at strength 1.5 or less
  the wind hardly shapes the fire.
  (2) With strength to 5 the raw map beats the floor arm's on at
  least 60 % of training fires.
  (3) The gate fails on the first count: members pointing different
  ways hedge the map without knowing which way is right.
  *Stop rule:* none. *What each outcome means:* a pass says direction
  can be learned by the filter from the fire itself once members are
  allowed to differ in it, and this becomes the forecast mode to
  build on. A better raw map with no more to tell a table says the
  spread is hedging, which a table does more cheaply. No change says
  the wind law is too weak a handle on direction, and a member-level
  choice of which edge is lit (a change to the driver, to be
  proposed) is the remaining way.

- v3.31 (2026-11-19, before the E92 scan, after E91's scan): weighting
  members on the amount of new fire (ticket DS-046).

  **E92 — held to the right amount of new fire, wherever it puts it,
  does the ensemble become an honest probability?** *Question:* E91's
  scan (seen before this was written) found that weighting members on
  the overlap of their new fire with the observed new fire makes the
  model burn *more* (raw-map skill −0.60 against the default's −0.21
  on the training fires; above E90's floor arm on 0 of 47): with poor
  placement the member that burns everywhere overlaps best, the same
  arithmetic as E74. A member cannot be held to where. It can be held
  to how much. *Design:* `SMC_WEIGHT=amount`: a member's score is
  minus |ln((its new cells + 1) / (observed new cells + 1))| since
  the last observation. Scan on the 47 pre-fire FEDS fires of
  2017-2019, seed 0: amount weights with the default prior; with the
  prior floor at 0.02; and that with `SMC_BETA=3`. The arm with the
  highest median raw-map skill on the training fires is run on all 96
  scenarios with seeds 0-4. Runner `exp_r9_e92.py`. *Checked by
  running before this was written (rule 8):* the example's tests pass
  (125), among them the score's own (equal counts score 0 wherever
  the cells are; burning the lot scores below zero, where the overlap
  score rises). No amount-weighted run was made. *Gate, on the 44
  test fires (v3.30: three observations ahead is primary):* the
  confirmed arm's raw-map median skill at three ahead is at least
  0.03 above the floor arm's (+0.055); the median growth of its
  consensus mask over observed at one ahead is between 0.7 and 1.3
  (default 1.19, floor arm 0.54); and its median tolerant F1 at one
  ahead is not more than 0.01 below the default's (0.443).
  *Prediction, written before the scan:*
  (1) Amount weights with the lower floor are the best arm; on the
  training fires the consensus mask's growth is 0.8 to 1.2 times the
  observed.
  (2) Its raw map beats the floor arm's on at least 60 % of training
  fires.
  (3) The gate passes on all three counts.
  (4) What the map adds to distance when read by a table stays
  between +0.002 and +0.008 at one day.
  *Stop rule:* none. *What each outcome means:* a pass is a forecast
  mode honest in amount on both kinds of score, and the base for
  later model work. A fail on the growth ratio says a 32-member
  filter cannot track the day's amount from yesterday's (E73: the
  amount is hard to forecast); a fail on the skill with the ratio
  right says the model's placement, not its amount, is what keeps its
  map below the table.

- v3.30 (2026-11-19, operator's decisions): (a) section 3 gains
  metric 6 (Brier skill against "no growth") and makes it primary,
  read first at three observations ahead; one-day mask scores become
  secondary and gaps under 0.05 on the six fires are not read as
  differences; reference rows and the standing gate on the FEDS
  fires are written down. E91, registered an hour earlier with a
  one-day gate, is scored as registered and its three-day numbers
  are reported beside. (b) Bear's truth is cut at the observation of
  2 September 2020, after which the pack's masks stop growing while
  the fire (the North Complex) did not (E67): the scenario ends
  there in every variant, the converter does the same, and the full
  record stays under `data/clock_v2/`. Bear numbers from here on are
  on 15 observations, not 23, and are not comparable with earlier
  ones window for window; the eight dropped windows carried almost
  no scored growth. (c) DS-044 (a real day-ahead weather forecast)
  is dropped: the amount is worth at most 0.06 of the Brier scale
  (E85).

- v3.29 (2026-11-19, before the E91 scan): weighting members on the
  day's growth (ticket DS-046; the library hook
  `Ensemble::assimilate_with` approved by the operator the same day).

  **E91 — does a filter that sees over-burn stop the model
  over-burning, without making it under-burn?** *Question:* E90's
  cure (a prior that can go slow) fixed the model's probability map
  and left its mask forecasting half the growth that happens. The
  filter weights members by the IoU of their whole burned map, which
  a little too much fire barely moves, so it cannot find the right
  speed by itself. Weighted on what burned since the last observation,
  can it? *Design:* `SMC_WEIGHT=growth`: a member's score is the IoU
  of what it burned beyond the previous observation with what was
  observed to burn beyond it (1 for adding nothing on a day nothing
  burned). Scan on the 47 pre-fire FEDS fires of 2017-2019, seed 0:
  growth weights with the default prior; with the prior floor at
  0.02; and that with `SMC_BETA=30`. Beside them E88's default and
  E90's floor arm. The growth-weighted arm with the highest median
  raw-map skill on the training fires is run on all 96 scenarios with
  seeds 0-4 and compared on the 44 fires of 2020-2021 with the
  default (E88) and the floor arm (E90). Runner `exp_r9_e91.py`.
  *Checked by running before this was written (rule 8):* the
  library's and the example's tests pass (322 and 124); with
  `SMC_WEIGHT` unset the binary reproduces two of E88's stored
  reports digit for digit; with `SMC_WEIGHT=growth` the same two runs
  differ and report `weight_on: growth`. No score of a growth-weighted
  run was read. *Gate, on the 44 test fires at one observation ahead:*
  the confirmed arm's raw-map median skill is at least 0.03 above the
  floor arm's (+0.023), and its consensus mask's median tolerant F1
  is not more than 0.01 below the default's (0.443). *Prediction,
  written before the scan:*
  (1) Growth weights with the default prior improve the raw map on at
  least 80 % of training fires and leave its median below zero: the
  filter can now choose slow members, and the prior still has none
  slow enough.
  (2) Growth weights with the lower floor are the best arm, and its
  mask's growth is nearer the observed than the floor arm's (0.54 on
  the test fires): between 0.7 and 1.3.
  (3) The gate passes.
  (4) What the map adds to distance when read by a table stays
  between +0.002 and +0.008 at one day: the weighting changes how
  much the model burns, not what it knows about where.
  *Stop rule:* none. *What each outcome means:* a pass gives the
  model a forecast mode that is honest in amount on both scores, and
  that mode is what later model work starts from. A fail on the
  first half says the growth score is too noisy a signal at 32
  members; on the second, that calibrated odds and good masks cannot
  be had from one ensemble.

- v3.28 (2026-11-19, before the E90 scan): the model's
  over-confidence, with the knobs it has (ticket DS-046).

  **E90 — can the filter's existing settings make the model's map
  less wrong?** *Question:* as issued, the model's probability map
  is below "the fire does nothing" on 37 of 44 unseen fires (E88):
  too much growth, held too surely. Every sweep of the filter so far
  was judged on IoU, which barely sees over-burn. *Design:* a scan
  on the 47 pre-fire FEDS fires of 2017-2019 (`feds125_t12`), seed
  0, default forecast mode named, one setting changed at a time:
  `SMC_BETA` 3 and 30 (default 10); `SMC_SIGMA` 0.5 (0.2);
  `SMC_IMMIGRANTS` 0.5 (0.2); the prior on `p0` reaching down to
  0.02 (0.08). 235 runs; the default arm is E88's seed 0. Score per
  fire: Brier skill of the raw map over "no growth" at one
  observation ahead, and expected growth over observed. *Promotion,
  fixed here:* the arm with the highest median skill on the 47
  fires, if at least 0.05 above the default's median; it then runs
  on all 96 scenarios with seeds 0-4 and is compared with E88 on the
  44 fires of 2020-2021. Runner `exp_r9_e90.py`. *Checked before
  this was written (rule 8):* the dry run lists 235 jobs; each knob
  is one the binary documents and earlier rounds have run; nothing
  was run for this. Known from E88: the default's median raw skill
  on the test fires is −0.283. Known from reading the code today:
  the filter weights members by overlap with the *whole* burned map,
  and a weight on the day's growth cannot be given from the example
  without the library's state-correction bookkeeping being skipped;
  that change is proposed to the operator and is not in this scan.
  *Prediction, written before the scan:*
  (1) No arm brings the median raw skill above zero.
  (2) The lower prior floor is the best arm: it is the only one that
  lets a slow fire be slow.
  (3) `SMC_BETA` and `SMC_SIGMA` each move the median by less than
  0.05.
  (4) Nothing is promoted, or only the prior floor is.
  *Stop rule:* none. *What each outcome means:* a promoted arm that
  holds on the test fires is a free improvement and becomes a named
  forecast mode. If nothing moves, the over-confidence is in what
  the filter is told to reward, and the case for a growth-aware
  weight (a library hook) is made.

- v3.27 (2026-11-19, before the E89 run): distance through burnable
  ground (ticket DS-045).

  **E89 — does a distance that goes round what cannot burn beat a
  straight line?** *Question:* per-cell facts about the ground add
  nothing (E87); the model, which burns through the ground between
  the edge and a cell, adds something on six fires (E76). The
  simplest no-model thing that looks at what lies between is the
  length of the shortest path that stays on burnable ground.
  *Design:* E83's forecasts on the pre-fire fires: tables counted on
  the 47 FEDS fires of 2017-2019, scored on the 44 of 2020-2021,
  every night pass, one to three days ahead, split by yesterday's
  growth. Three tables: straight-line distance from the edge that
  moved (the reference); the shortest path over the grid's eight
  directions with nothing in the way (up to 8 % longer than the
  straight line: the fair partner); and the shortest such path that
  crosses no cell at least half of which cannot burn (LANDFIRE
  2016), with cells no path reaches read from a table of their own
  by straight-line distance. Runner `exp_r9_e89.py`. *Checked by
  running before this was written (rule 8):* `--check` counts and
  stops: of 39.5 million training cells within 10 km, 7.5 % are a
  125 m step or more further through fuel than by the open grid
  path, and 6.5 % are cut off (mostly the cells that cannot burn
  themselves). No probability and no score was looked at. *Gate, at
  one day:* the through-fuel table above the straight-line reference
  on at least 60 % of test fires, with a median gain of at least
  0.01. *Prediction, written before the run:*
  (1) The gate fails on size: barriers move one cell in thirteen.
  (2) Through fuel is above the open grid path on more than half the
  fires, by a median under 0.005.
  (3) The open grid path is within 0.003 of the straight line
  (median): the metric is not the matter.
  *Stop rule:* none. *What each outcome means:* a pass says what
  lies between does matter and a path length is enough to see it,
  with no fire model. A fail, beside whatever E88 shows for the
  model on the same fires, says either that the model's spreading
  knows more than a path length, or that neither knows anything at
  this grain.

- v3.26 (2026-11-19, before the E88 run): the model on the hundred
  fires (ticket DS-045).

  **E88 — does the model's probability add to distance on fires it
  was never tuned on?** *Question:* on the campaign's six fires a
  table that reads distance and the model's probability beat the
  distance table on every fire, lead and seed (E76). On the hundred
  FEDS fires nothing else has added to distance (E84 to E87). Six
  fires chosen by someone else are a thin base, and the model had
  never been run on any other. *Design:* scenarios for the 91
  pre-fire FEDS fires of 2017-2021 and the five pre-fire campaign
  fires under their FEDS keys (`scripts/convert_feds_fires.py`:
  the fire's own 125 m grid; one observation per night pass; fuel
  class from the most common LANDFIRE 2016 FBFM40 code per cell;
  gridMET daily wind, turned to the grid's up; 12 ticks a day, one
  cell per tick, the pack's 1.5 km a day ceiling). Default forecast
  mode named, 32 members, `SMC_LEAD=3`, seeds 0-4: 480 runs. From
  each run's `lead.probability` block, tables counted on the fires
  of 2017-2019 (all seeds) and scored on the fires of 2020-2021,
  each split by whether the fire grew the day before: distance (the
  reference); distance x the model's probability (primary; under 200
  training cells in a bin falls back to distance); the probability
  alone; and the model's map as issued. Brier skill against "no
  growth" per test fire with at least five forecasts, mean over
  seeds. The campaign fires are in neither set and are reported
  beside. Runner `exp_r9_e88.py`. *Checked by running before this
  was written (rule 8), and seen:* the converter built 96 scenarios
  (median 38 thousand cells, 35 observations; no day without wind;
  mean wind 2.4 to 4.3 m/s on the campaign fires). A pilot on the
  five campaign fires, two seeds, with a build outside `target/`, at
  12 and at 50 ticks a day (the latter with the prior on `p0`
  divided by four, `priors/feds125_t50.json`), tables counted
  leave-one-fire-out among the five. The rule, written in the runner
  before the pilot ran on anything but Bear: 12 ticks unless 50 is
  ahead by more than 0.005 in the mean gain at one observation
  ahead. Result: +0.0022 at 12 ticks (per fire −0.001, +0.010,
  +0.002, −0.002, +0.003), +0.0043 at 50. The rule picks 12. So
  before this run it is already known that on the campaign fires *at
  125 m, on FEDS's record, with four fires to count on*, the model's
  addition is a fifth to a tenth of what E76 measured at 30 m on the
  pack's masks. One whole-grid console line from Bear was also seen
  (consensus IoU 0.918, lagged persistence 0.932). *Gate, at one
  observation ahead:* the gate of E84 to E87: distance x probability
  above distance on at least 60 % of the test fires, with a median
  gain of at least 0.01. *Prediction, written before the run and
  after the pilot:*
  (1) The gate fails on size: the median gain is under 0.01.
  (2) The gain is above zero on more than half the test fires.
  (3) The model's map as issued is below the distance table on at
  least 80 % of test fires and below zero on more than half.
  (4) Recalibrated, the model's probability alone is below the
  distance table on more than half the fires.
  (5) The gain is no larger at three observations ahead than at one
  (median).
  *Stop rule:* none. *What each outcome means:* a pass makes E76's
  result general, and the model becomes a column of the reference
  forecast on any fire. A fail on size with the gain mostly above
  zero says the model's knowledge of place is real and too small at
  this grain to matter, and the difference from E76 has three
  candidate causes to separate next: the 125 m grid, FEDS's smoothed
  perimeters against the pack's 30 m masks, and the wind. A gain at
  zero says E76's result belonged to the six fires or to their
  masks.

- v3.25 (2026-11-19, before the E87 run): the ground ahead, on the
  hundred fires (ticket DS-018).

  **E87 — does the ground ahead say which side burns?** *Question:*
  0.72 of the forecast error is direction (E85) and the perimeters do
  not say it, in a table or a learner (E84 to E86). Does the ground:
  what can burn, what cannot, which way is uphill? *Design:* E86's
  learner, cells and sampling. Features: E86's geometry less the
  heading (six), plus the ground from LANDFIRE 2016 Remap fuel and
  canopy and LANDFIRE elevation on each fire's grid
  (`scripts/fetch_feds_fires_ground.py`; placement and scar checks in
  `data/feds_fires/ground/report.md`): *barriers* (share of the cell
  that cannot burn; the same over the 1.1 km square; the same at
  five points on the line from the nearest moving-edge cell), *fuel*
  (share in each of six fuel groups, canopy cover, share disturbed in
  the decade before), *terrain* (slope; climb from the nearest
  moving-edge cell; climb over distance). The fuel map describes
  2016 and carries the scars of the ten fires of that year, so they
  are left out (rule 7): fitted on the 47 fires of 2017-2019, scored
  on the 44 of 2020-2021, one day ahead. Arms: geometry only;
  geometry + all the ground (primary); geometry + each group.
  Beside them the table counted on the same 47 fires. Runner
  `exp_r9_e87.py`. *Checked by running before this was written
  (rule 8):* `--check` builds the samples and stops: 18.7 million
  training cells on 1,729 fire-days; 15.2 million test cells (E86's);
  2.5 % of training cells have no fuel value (sea and the two border
  fires), which the learner takes as missing. No fit was made. Known
  from the fetch's report, seen before this was written: over the 96
  pre-fire fires the mean share that cannot burn is 0.031 inside the
  final perimeter and 0.079 in the ring 1 to 3 km outside. *Gate:*
  the trees with the ground have skill above the geometry-only trees
  on at least 60 % of the test fires, with a median gain of at least
  0.01. *Prediction, written before the run:*
  (1) The gate fails on size: the ground helps on at least 60 % of
  fires, by a median under 0.01. Ground that cannot burn is 1 % of
  the cells of a typical grid, and E71 found slope worthless on six
  fires.
  (2) Barriers carry at least half of whatever the ground gains.
  (3) Terrain alone gains under 0.003.
  (4) The trees with the ground are above the table on more than
  half the fires.
  *Stop rule:* none. *What each outcome means:* a pass is the first
  input found that says something about direction, and the reference
  becomes a forecaster that reads the ground; the campaign's model,
  which reads the same kind of layers, then has a fair opponent. A
  fail says that at 125 m and a day, with fuel maps of this class,
  neither the fire's shape nor the ground tells which side runs; what
  is left is the wind at the fire and the fire's own state inside the
  day, or the direction is not predictable at this scale.
  *Known weaknesses, accepted:* fuel in areas disturbed before 2016
  is aged by LANDFIRE to about 2019-2020; the elevation is the 2020
  product; slopes from 125 m means are gentler than the ground's.

- v3.24 (2026-11-19, before the E86 run): a forecaster learned from
  the fires themselves, perimeters only (ticket DS-018).

  **E86 — do all the perimeter facts together, in a learner that can
  combine them, beat the table?** *Question:* three facts added to
  the distance table one at a time gained under 0.003 each (E75's
  weather split, E84, E85), and E85 put 0.72 of the error down to
  direction. Before anything from outside the perimeters is brought
  in: is the table's limit the perimeters, or the table? *Design:*
  one row per sampled cell outside the perimeter at a night pass,
  target "burned by the next night pass". Twelve features, all from
  the perimeters up to the forecast: distance from the edge that
  moved and from the whole perimeter; yesterday's run of the nearest
  stretch (E84); the share burned of a 1.1 km and a 4.1 km square
  around the cell and the share of the smaller that is moving edge
  (E85); the cosine between the direction to the cell and the fire's
  heading (centre of the last day's growth against the centre of
  what had burned before); growth in each of the last three days,
  area, age. Boosted trees (HistGradientBoosting, defaults, seed 0)
  fitted on the 56 FEDS fires of 2016-2019, scored on the 44 of
  2020-2021, one day ahead, against E83's table on the same cells.
  Cells are sampled (up to 150 per 125 m distance bin per fire-day
  to 10 km, weighted by what they stand for). Three ablations: only
  what the table knows; all but the heading; geometry without growth
  history. Runner `exp_r9_e86.py`. *Checked by running before this
  was written (rule 8):* `--check` builds the samples and stops:
  22.1 million training cells standing for 47.2 million on 2,033
  fire-days; 15.2 million test cells for 36.5 million on 1,411
  fire-days. No fit was made and no score seen. *Gate:* the trees
  with every feature have skill above the reference table's on at
  least 60 % of the test fires, with a median gain of at least 0.01
  (the gate of E84 and E85). *Prediction, written before the run:*
  (1) The gate fails on the size of the gain: above the reference on
  at least 60 % of fires, by a median under 0.01.
  (2) Trees given only what the table knows are within 0.005 of it
  (median): the table loses nothing by being a table.
  (3) The heading is worth under 0.003 (median, all features against
  all but the heading).
  (4) Without the growth history the trees are more than 0.01 below
  the full set: how the fire has been growing matters more than any
  geometry.
  (5) The sampling is sound: the table's skill on the sampled cells
  is within 0.01 of its exact skill (E83) on every fire.
  *Stop rule:* none. *What each outcome means:* a pass says the
  perimeters hold more about place than a table can use, and the
  learned forecaster becomes the reference row. A fail closes the
  perimeters as a source: the same learner then gets fuel, barriers
  and terrain for the hundred fires (being fetched), and whatever it
  gains there is the ground's.

- v3.23 (2026-11-19, before the E85 run): a cell's surroundings in
  the probability table (ticket DS-018).

  **E85 — does the table do better if it knows how surrounded a cell
  is?** *Question:* facts about the nearest stretch of edge added
  nothing to the table (E84). A cell in a bay of the perimeter has
  fire on several sides; a cell off the nose of a front on one. The
  one published model we hold that beats a distance rule
  (FireGraphNet) reports that per-cell features gave it nothing and
  cells informing their neighbours did. Is how surrounded a cell is,
  read from the perimeter alone, worth having? *Design:* E83's
  forecasts and split exactly. Two facts per cell outside the
  perimeter, each in four classes with cuts fixed here: *surround*
  (primary), the share of the 1.1 km square around the cell that has
  already burned (under 10 %, to 25 %, to 50 %, over 50 %); and *rim
  near*, the share of that square that is edge that moved in the
  last day (none, under 3 %, to 8 %, over 8 %). Each gives a table
  of burn share by distance, class, lead and whether the fire grew
  the day before; a bin with under 200 training cells takes the
  value without the class. Reference: E83's table (distance, split
  by yesterday). Runner `exp_r9_e85.py`. *Checked by running before
  this was written (rule 8):* `--check` counts the training cells
  and stops: within 1 km of the moving edge the four surround
  classes hold 1.33 / 0.41 / 0.48 / 0.03 million cells and no bin
  within 5 km is under 200; the rim-near classes hold 1.07 / 0.26 /
  0.35 / 0.57 million and 109 of 160 bins within 5 km fall back
  (there is no moving edge near a far cell). No probability and no
  score was looked at. *Gate, at one day, for surround:* skill above
  the reference's on at least 60 % of fires, with a median gain of
  at least 0.01. *Prediction, written before the run:*
  (1) The gate passes: fire fills the bays in its own perimeter.
  (2) In the one-day table after a day with growth, at 250 m and at
  500 m the burn share rises across all four surround classes.
  (3) Rim near also beats the reference on more than half the fires,
  by a smaller median gain than surround.
  (4) Both gains are smaller at three days than at one.
  (5) Surround's median gain at one day is under 0.05.
  *Stop rule:* none. *What each outcome means:* a pass is the first
  gain in placement in this round that survives out of sample; the
  class joins the reference table and E76's comparison is re-read
  against it. A fail means the perimeter's shape adds nothing to
  distance either, and everything a table can still gain is outside
  the perimeters.

- v3.22 (2026-11-19, before the E84 run): yesterday's run in the
  probability table (ticket DS-018).

  **E84 — does the table do better if it knows how far each stretch
  of the edge ran yesterday?** *Question:* the table that beats "no
  growth" knows a cell's distance from the edge that moved. E71
  found the best single clue to how deep a stretch of rim runs is
  how far it ran the day before; E64 put that into a ring and made
  it worse. A table does not have to commit. Does the clue help
  there? *Design:* E83's forecasts and split exactly (tables from
  the 56 FEDS fires of 2016-2019; the 44 of 2020-2021; every night
  pass; one, two and three days ahead). Each cell outside the
  perimeter gets its distance from the edge that moved and the class
  of yesterday's run of the nearest stretch of that edge (the
  stretch's distance from the perimeter of the day before): none
  (under 125 m), short (to 375 m), medium (to 1 km), long (over
  1 km). One table of burn share by distance per class and lead; a
  bin with under 200 training cells takes the pooled value. Beside
  it E83's pooled table and its split by "grew yesterday". Runner
  `exp_r9_e84.py`. *Checked by running before this was written
  (rule 8):* `--check` counts the training cells and stops: within
  1 km of the moving edge, 0.40 / 0.98 / 0.42 / 0.45 million cells
  in the four classes; no bin of the one-day tables is under 200
  cells. No probability and no score was looked at. *Gate, at one
  day:* the run table's skill is above the split table's on at
  least 60 % of fires, with a median gain of at least 0.01.
  *Prediction, written before the run:*
  (1) The gate passes.
  (2) The gain is smaller at three days than at one.
  (3) The median gain at one day is under 0.05: E71 called the clue
  weak.
  (4) In the one-day table, at 250 m and at 500 m the share burned
  rises with the class: long above medium above short above none.
  (5) The run table has skill above zero on at least 42 of 44 fires
  at every lead.
  *Stop rule:* none. *What each outcome means:* a pass is the first
  improvement in *placement* found in this round that survives out
  of sample, and the class goes into the reference table. A fail
  says the fire's own run yesterday does not say where it runs
  today even as odds, and what a table lacks has to come from
  outside the perimeters (terrain, fuel, wind).

- v3.21 (2026-11-19, before the E83 run): the probability table two
  and three days ahead (ticket DS-018).

  **E83 — does the distance table beat doing nothing two and three
  days out, and by more?** *Question:* E75's table beat "no growth"
  on the Brier score one day ahead on most unseen fires. One day is
  where persistence is strongest (E72, E74). What does the same table
  do at two and three days? *Design:* E75's split: tables counted on
  the 56 FEDS fires of 2016-2019, scored on the fires of 2020-2021.
  A forecast at every night pass of a fire up to its last detection,
  read one, two and three night passes on. Tables by distance from
  the edge that moved (125 m steps to 10 km): pooled, and split by
  whether the fire grew the day before (primary). Skill per fire and
  lead against "no growth", fires with at least five forecasts at
  the lead. Runner `exp_r9_e83.py`, on the table code of E76
  (`exp_r9_e76.count_tables`, refactored for this and checked to
  give the E76 tables already on disk, value for value). *Checked by
  running before this was written (rule 8):* `--check` counts the
  training tables and stops: 2,033 fire-days at each lead; 0.20 to
  0.34 million cells in each of the first six bins. No probability
  and no score was looked at. *Gate, at two and at three days:*
  E75's: skill above zero on at least 80 % of the scored fires and a
  median of at least 0.05, for the split table. *Prediction, written
  before the run:*
  (1) The gate passes at both leads.
  (2) The median skill rises with the lead: three days above two
  above one.
  (3) Fire by fire, skill at three days is above skill at one on at
  least 60 % of fires.
  (4) The split by yesterday beats the pooled table on more than half
  the fires at every lead, by a smaller median margin at three days
  than at one.
  (5) The median skill at three days is under 0.25.
  *Stop rule:* none. *What each outcome means:* if the gate passes
  and skill rises with the lead, the table is the reference row at
  every lead a model is scored at, and the model has most to prove
  where the table is strongest. If skill does not rise, a table that
  knows only distance loses what it knows as fast as persistence
  does, and longer leads are no easier than one day.

- v3.20 (2026-11-19, before the E82 runs): a measured wind on the
  right clock as the model's driver (ticket DS-040).

  **E82 — does the model do better with a wind worth the name?**
  *Question:* the pack's daily wind is one vector per day, a mean
  over a 31 km box and 24 hours: 0.4 to 1.8 m/s on these fires,
  close to calm. E68 and E69 moved it to the right day and nothing
  changed. E46 (Round 7) found the airport's wind mattered on
  Ferguson, in the old forecast mode, on post-fire fuels, with the
  station log read 34 hours early. With the clock fixed, does a
  different wind help? *Design:* the default forecast mode, named,
  `prefire_lf2016` on the re-stamped pack, 32 members, seeds 0-4,
  `SMC_LEAD=3`. Three winds for the driver, one vector per window as
  before: the pack's daily wind (E76's 30 runs, not re-run); the
  nearest airport's hourly wind, vector mean over the window; and
  HRRR's hourly wind over the fire's own box, vector mean over the
  window's burning hours only (19:00 to 03:00 UTC). The last two go
  in through `SMC_WIND_SOURCE=station` and a file per fire
  (`SMC_STATION_WIND`); no change to the binary. Two batches of 30.
  Scores at one to three observations ahead against the daily-wind
  arm: tolerant F1 (375 m), strict and cumulative IoU, the Brier
  skill of the probability map over "no growth", forecast growth
  over observed, and the wind-strength gene the filter learns.
  Beside it, with no model: the Ellipse on airport wind and on the
  pack's wind, on the pack as it was and re-stamped (12 `nulls`
  runs). Runner `exp_r9_e82.py`. *Checked by running before this was
  written (rule 8):* `--check` prints the wind each arm hands the
  driver, by the binary's own arithmetic: mean speed over a fire's
  windows 0.42 to 1.82 m/s for the pack's wind, 1.04 to 4.28 for the
  airport (4.28 on Ferguson, ten times the pack's), 3.12 to 4.35 for
  HRRR's burning hours. One 8-member run on Bear from a build outside
  `target/` with the burning-hours file: the report says
  `wind_source: station`, no window fell back to the pack's wind, and
  the per-observation scores differ from the same run on the pack's
  wind in 20 of 22 rows (compared for equality only; no score was
  read). Seen earlier, in the runners' binary-check line: the Ellipse
  on airport wind on Bear, 0.496 on the old clock and 0.479
  re-stamped. *Gate, per arm and lead:* tolerant F1 more than 0.05
  above the daily-wind arm on at least three of the five pre-fire
  fires and more than 0.05 below on none. *Prediction, written
  before the runs:*
  (1) The gate fails for both arms at every lead.
  (2) Tolerant F1 moves by 0.03 or less on at least four of six fires
  at one ahead, in both arms.
  (3) The filter turns the stronger wind down: under the
  burning-hours wind the wind-strength gene is below its daily-wind
  value on at least five of six fires.
  (4) What is left over shows as over-burn: under the burning-hours
  wind the forecast growth over observed rises, and the cumulative
  IoU falls, on at least four of six at one ahead.
  (5) The Brier skill of the probability map moves by less than 0.05
  on at least four of six at one ahead, in both arms.
  (6) The largest change in tolerant F1 in the airport arm at one
  ahead is on Ferguson, where the airport's wind is ten times the
  pack's.
  (7) With no model, the Ellipse on airport wind moves by less than
  0.02 between the two clocks on at least four of six fires.
  *Stop rule:* if the airport arm changes tolerant F1 by 0.01 or less
  on every fire at every lead, the burning-hours arm still runs: it
  is the stronger and nearer wind. *What each outcome means:* a pass
  for the burning-hours wind says the model's weak input was the wind
  all along, and that wind becomes the default input for a re-test
  against the table (E76). A fail with nothing moving, a third time
  after E68 and E69, says this model does not use wind to place fire
  at these scales whatever wind it is given, and wind sources stop
  being tested. A fail with the model worse says its response to a
  real wind is miscalibrated, which the calm daily wind had been
  hiding.

- v3.19 (2026-11-19, after E78-E80): process rule 10 added (a second
  sample before an unregistered finding is written up). No metric,
  baseline or gate changes.

- v3.18 (2026-11-19, before the E80 run): what the weather-aware fit
  uses (ticket DS-043).

  **E80 — which weather terms carry the gain, and how fresh must
  they be?** *Question:* the day's weather improves "does the fire
  grow tomorrow" by 8 % of the Brier score on unseen fires (E73), the
  same kind of small on every kind of day and fire (E78, E79). E73
  gave the fit the weather of the day being forecast, which a real
  forecaster does not have. Is the gain in the day's own weather, or
  in what is already known the evening before? *Design:* E73's fit
  (boosted trees, defaults, seed 0; the fire's history always in),
  fitted on the fires of 2016-2019 and scored on the 1,279 days of
  the 44 fires of 2020-2021, with ten sets of weather terms: none;
  all fourteen (seven levels, seven day-to-day changes) for the day
  itself; levels only; changes only; the slow terms only (ERC,
  100-hour fuel moisture); the fast terms only (VPD, wind speed,
  minimum humidity, maximum temperature, rain); the slow terms'
  levels only; and all fourteen from one, two and three days
  earlier. Score: Brier score and AUC; each fit's share of the full
  weather fit's Brier gain over the history-only fit, 5-95 % from
  2,000 resamples of fires. Runner `exp_r9_e80.py`. *Checked by
  running before this was written (rule 8):* `--check` builds the
  rows and stops: 1,865 training and 1,279 test days, the same rows
  as E73 for every fire. No fit was made. *Gate:* the weather of the
  day before keeps at least 60 % of the full gain, and its own gain
  over the history-only fit is above zero (5 % end of the interval).
  *Prediction, written before the run:*
  (1) The gate passes: weather persists from one day to the next, so
  most of what the fit uses is known the evening before.
  (2) Levels alone keep at least 80 % of the gain; changes alone at
  most 40 %.
  (3) The fast terms alone beat the slow terms alone (lower Brier
  score in at least 70 % of resamples): the day matters more than the
  season.
  (4) Three-day-old weather keeps at least 30 % of the gain, and the
  share falls with age.
  (5) The slow terms' levels alone (two numbers) keep under 30 %.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the weather's gain needs no weather forecast, and every
  "perfect weather forecast" result in this round (E73, E74, E75's
  weather split) is close to what a forecaster could really have. If
  it fails, those results are upper bounds, and the gain depends on a
  forecast of tomorrow's weather whose own error we have not
  measured. If the slow terms carry the gain (prediction 3 failing),
  it is a fire-season signal and holds for days.

- v3.17 (2026-11-19, before the E79 run): a forecaster that picks
  its fit by the fire's record so far (ticket DS-042).

  **E79 — can a forecaster tell, while the fire burns, whether to
  listen to the weather?** *Question:* E78 found the weather's gain
  in "does the fire grow tomorrow" sits in fires whose history is a
  poor guide, and that on fires whose history is a good guide the
  weather-aware fit is the worse of the two. That sort used each
  fire's whole record. Does the record so far do the job? *Design:*
  two forecasters that choose each day between E73's history-only
  fit and its weather-aware fit. *Follow the leader* (primary):
  whichever has the lower Brier score on this fire's days so far; for
  a fire's first five days, the fit that is better over the training
  fires. *Switch on history:* the weather-aware fit once the
  history-only fit's Brier score on the fire so far is above a cut,
  the history-only fit until then and in the first five days.
  Everything chosen is chosen on the fires of 2016-2019, each
  training fire's days forecast by fits that did not see it (five
  folds by fire). Test: the 44 fires of 2020-2021, 1,279 days; Brier
  score and AUC; differences with a 5-95 % interval from 2,000
  resamples of fires. Beside them FEDS's record of the campaign's
  six. Second part, from results on disk: for each of E75's test
  fires, the skill of the table split by the weather fit's call minus
  the table split by "grew yesterday", against the fire's
  history-only AUC. Runner `exp_r9_e79.py`. *Checked by running
  before this was written (rule 8):* `--check` makes the training
  choices and stops. On the training fires, out of fold: history-only
  Brier 0.1670, weather-aware 0.1503, follow the leader 0.1547, the
  switch at its best cut (0.04, the second lowest tried) 0.1529; the
  warm-up default is the weather-aware fit. So on the training fires
  neither chooser beats always using the weather. On the test fires
  follow the leader uses the weather-aware fit on 931 of 1,279 days
  and the switch on 928. No test score was seen. *Gate:* follow the
  leader's Brier score is below the history-only fit's with the
  interval excluding zero, and not above the weather-aware fit's.
  *Prediction, written before the run and after the check:*
  (1) The gate fails on its second half: follow the leader lands
  between the two fits, 0.000 to 0.008 above the weather-aware fit
  (it was 0.0044 above on the training fires). A fire's first weeks
  are too few days to tell which fit is ahead.
  (2) Its first half holds: follow the leader beats the history-only
  fit, interval excluding zero.
  (3) Follow the leader is more than 0.005 worse than the
  history-only fit on fewer fires than the weather-aware fit is: it
  buys protection on fires like Brattain, at a price.
  (4) On the campaign's six, pooled, follow the leader is at or below
  the weather-aware fit's Brier score (0.091 in E78).
  (5) E75 by fire: the weather split's lead over the yesterday split
  falls as the history-only AUC rises (rank correlation under -0.2).
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  "weather when the fire stops following its own record" is a usable
  rule and goes into the tables. If follow the leader lands between
  the fits, the sort that explains the weather's gain is real and not
  knowable in time from the fire's own errors; then what marks an
  unpredictable fire has to come from something known at the start
  (fuel, terrain, season), which is the remaining fetch of DS-018.

- v3.16 (2026-11-19, before the E78 run): where the weather signal
  lives (ticket DS-041).

  **E78 — does weather help only on the days a fire's history leaves
  open?** *Question:* the day's weather adds +0.030 to the AUC of
  "does the fire grow tomorrow" on 44 unseen FEDS fires (E73) and
  +0.012 on the campaign's six, on FEDS's own clock (E77). Why the
  difference? *Design:* E73's two fits, unchanged (boosted trees on
  history; on history + weather; fitted on the fires of 2016-2019).
  Every day of the 44 test fires is sorted by what the history-only
  fit says: sure quiet (growth under 20 %), open (20 to 80 %), sure
  grow (over 80 %). In each group, the Brier score of the
  history-only fit minus the weather-aware fit's, with a 5-95 %
  interval from 2,000 resamples of fires. Then the share of open
  days on the test fires and on FEDS's record of the campaign's six,
  and, fire by fire, the weather's AUC gain against the history-only
  AUC. Runner `exp_r9_e78.py`. *Checked by running before this was
  written (rule 8):* `--check` sorts the days and stops: 1,279 test
  days fall 424 / 414 / 441 (sure quiet / open / sure grow); the six
  campaign fires' 217 days fall 74 / 54 / 89, so 25 % of their days
  are open against 32 % of the test fires'. Those counts were seen;
  no score was. *Gate:* the gain on open days is above zero (its
  interval excludes zero) and the gain in each sure group is not (its
  interval includes zero). *Prediction, written before the run:*
  (1) The gate passes.
  (2) At least 80 % of the total gain (gain times days) comes from
  the open days.
  (3) The open days' gain is above both sure groups' in at least 90 %
  of resamples.
  (4) Fire by fire, the weather's AUC gain falls as the history-only
  AUC rises (rank correlation under -0.2) and rises with the fire's
  share of open days (over +0.2).
  (5) On the campaign's six the gain on open days is above zero and
  below the test fires' (54 days: a sign, not a measurement).
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  weather is a tie-breaker: it is worth reading on the third of days
  when the fire's own record does not settle the matter, and nowhere
  else. Then a weather-aware forecaster should be scored on those
  days, E75's weather split should be a three-way split (sure quiet,
  sure grow, and the weather's call in between), and E77's part A
  failed because five days in six on those fires had nothing for the
  weather to decide. If the gain is spread evenly or sits in the sure
  groups, weather is correcting the history fit's confidence, not
  deciding open days, and the six fires' small gain needs another
  explanation.

- v3.15 (2026-11-19, before the E76 run): the model's probability
  map against a distance table (ticket DS-039).

  **E76 — does the model's burn-probability map beat a table of
  distances, and does it know anything about place that distance
  does not?** *Question:* E75's table (share burned by distance from
  the edge that moved, counted on other fires) is the first forecast
  here to beat "no growth" out of sample, and it has no model in it.
  The model writes a probability map too. On the same footing, which
  is better, and does the model's map carry information the distance
  does not? *Design:* six fires, `prefire_lf2016` on the re-stamped
  pack, default forecast mode named (`fresh`, `recent`), 32 members,
  seeds 0-4, `SMC_LEAD=3`: 30 runs. Every forecast (issued at an
  observation, read one, two and three observations on) is scored
  over the cells outside the issuing perimeter by the sum of
  (probability - outcome) squared; skill is one minus that sum over
  "no growth"'s, pooled over a fire's forecasts at a lead; for the
  model, the mean over seeds. Forecasts: the model's map; a table by
  distance and lead counted on all hundred FEDS fires (125 m steps to
  10 km), pooled and split by whether the fire grew the day before
  (the split is primary); and, as 0/1 maps, the model's consensus and
  the rim ring on yesterday's growth. Second part: the binary counts,
  per forecast, the cells outside the perimeter by distance from the
  live rim and by the model's probability (zero, then tenths), and
  how many burned. From those counts four tables are made for each
  fire from the other five and scored on it: by distance; by the
  model's probability bin (the model recalibrated); by distance and
  whether the model gives the cell any probability at all; by
  distance and the model's probability bin. Runner `exp_r9_e76.py`;
  the binary's new block is `lead.probability`.
  *Checked by running before this was written (rule 8):* `--tables`
  counted the hundred-fire tables (3,444 fire-days at each lead;
  0.38 to 0.63 million cells in each of the first six distance bins;
  118 million cells after a day with growth, 70 million after a day
  without); `--check` printed those counts and no probability. One
  model run on Bear with 8 members, from a build outside `target/`:
  63 forecasts, the same 63 the runner makes from the truth, with the
  same count of cells and of burned cells in every one, and the
  histograms summing to both. The run's usual console line was seen
  (whole-grid means of an 8-member run: consensus IoU 0.877, Brier
  0.0051 against the Circle's 0.0547). No sum of squared errors, no
  skill and no histogram cell was read.
  *Gate 1, at each lead:* the model's skill is more than 0.02 above
  the primary table's on at least three of the five pre-fire fires
  and more than 0.02 below it on none. *Gate 2, at each lead:*
  distance x the model's probability is more than 0.02 above distance
  alone (both counted on the other five fires) on at least three of
  the five pre-fire fires and more than 0.02 below on none. Chimney
  is reported and not counted.
  *Prediction, written before the run:*
  (1) Gate 1 fails at every lead.
  (2) The primary table has skill above zero on at least four of the
  six fires at one observation ahead (it did on 32 of 37 unseen fires
  in E75; here it is read at 30 m on larger fires).
  (3) The model's map has skill below zero on at least four of six at
  one ahead, and expects more than 1.5 times the observed growth on
  at least four (E63: it burns 1.1 to 3.9 times the real growth).
  (4) The model's map beats its own consensus as a 0/1 map on all six
  fires at every lead.
  (5) The table's lead over the model is wider at three observations
  ahead than at one (median over fires).
  (6) Recalibrated on the other five fires, the model's probability
  has skill above zero on at least five of six at one ahead:
  over-confidence is its first fault and a table removes it.
  (7) Gate 2 passes at one ahead: the model knows what cannot burn
  (water, rock, and the ground behind them); a straight-line distance
  does not.
  (8) Nearly all of that is "reached at all": distance x probability
  is within 0.02 of distance x reached on at least four of six at one
  ahead (E66: the model's shape adds nothing to a ring's).
  *Stop rule:* none. *What each outcome means:* gate 1 passing is the
  first result in this campaign that favours the model on a proper
  score against the best forecast with no model in it. Gate 1 failing
  and gate 2 passing with the graded probability adding something
  (prediction 8 failing) says the model holds information about place
  and wastes it by over-confidence: the work is calibration, and the
  model becomes a column of the table. Gate 2 passing only through
  "reached at all" says the model is an expensive map of barriers,
  and a distance measured through burnable ground should do as well
  for nothing. Gate 2 failing says the model's map knows nothing
  about where fire goes beyond how far it is. *Known weaknesses,
  accepted:* the hundred-fire table is counted at 125 m and read at
  30 m; the two halves measure distance differently (straight-line to
  the edge that moved in the runner; chamfer distance to the edge
  that moved and touches burnable ground in the binary); the
  five-fire tables for the pre-fire fires include Chimney, whose fuel
  layer is post-fire; five fires is a small set to count a
  two-way table on, hence the 200-cell floor.

- v3.14 (2026-11-19, after E77): the re-stamp is adopted by the rule
  fixed in v3.13 (part B passed on every check; part A neither passed
  nor contradicted). Rule 6 amended: the pack's files are on the real
  clock and runners name no shift. Scenario and truth format 3
  ([FORMATS.md](FORMATS.md)). No metric, baseline or gate changes.
  The Bear tail stays undecided (DS-036).

- v3.13 (2026-11-19, before the E77 run): re-stamping the six-fire
  pack (ticket DS-036; operator: "if restamping makes results more
  consistent we should do it").

  **E77 — does the pack on its real clock agree better with
  everything else?** *Question:* the pack's masks are the fire about
  34 hours after the times our converter gave them (E67). Since then
  three knobs have carried the correction (`SMC_WEATHER_SHIFT_H=34`,
  `SMC_WIND_SHIFT_DAYS=1`, `SMC_TRUTH_LAG_H=34`), and every file
  still says the old time. Re-stamping means: `t0` moves 34 hours on
  in every file of every scenario and variant, each window's daily
  wind becomes the next pack day's (what the knob did), the hourly
  weather, the station log and the FEDS layers are re-keyed to the
  new `t0`, and the knobs go. Should we? *Design, part A (a test
  that does not use E67's evidence):* E73's fits of "does the fire
  grow tomorrow" are fitted on all hundred FEDS fires, whose clock is
  the satellite's own, and applied to the pack's masks on the six
  fires (128 windows from the fourth on). The only thing varied is
  the gridMET day paired with a window: the day the old stamps imply
  (the day before the closing mask's date), the day the re-stamped
  clock implies (the closing mask's date), and two controls either
  side. Score: what the weather adds to the AUC of the history-only
  fit (which no offset changes); beside it the rank correlation of
  the weather-aware regressor's forecast growth with the observed.
  2,000 resamples of windows within each fire. Runner
  `exp_r9_e77.py`. *Part B (the re-stamped files):*
  `scripts/restamp_pack.py`, with the old files kept under
  `data/clock_v2/`. Checks: (B1) against FEDS, the median of
  (detection time minus our arrival time) is within 3 hours of zero
  on all six fires (it was +33.5 to +35.1); (B2) the binary on the
  re-stamped files with no knob gives, digit for digit, the scores
  it gives on the old files with the three knobs: `nulls` mode with
  the forecast rings at leads 1-3 on all six fires, and a model
  forecast (`open` mode named, one seed) on each; (B3) the old files
  with no knob give a stored pre-E67 report digit for digit; (B4)
  the binary refuses a shift knob on a re-stamped scenario and
  refuses a `weather.json` whose `t0` is not the scenario's.
  *Checked by running before this was written (rule 8):* `--check`
  builds the pack's rows and stops: 128 windows, the fire grows in 81
  (Chimney in all 12 of its own, so it has no AUC of its own). No fit
  and no score was looked at. *Gate (part A):* the re-stamped day has
  the largest gain of the five offsets and beats the old day in at
  least 90 % of resamples. *Decision rule, fixed here:* the re-stamp
  is adopted if part B passes and part A does not contradict it
  (contradiction: the old day beats the re-stamped one in at least
  90 % of resamples). Part A passing is support from a second,
  independent direction; part A neither passing nor contradicting
  leaves E67's audit as the evidence, which is enough to act on, and
  is reported as such. *Prediction, written before the run:*
  (1) The part A gate passes. E67's hourly version of this peaked at
  +24 to +34 h and was gone at 0 and +48 h.
  (2) The weather's gain at the re-stamped day is between +0.01 and
  +0.05 (it was +0.030 on the unseen FEDS fires in E73) and under
  +0.01 at the old day and at the day after.
  (3) The rank correlation is highest at the re-stamped day.
  (4) Fire by fire, the re-stamped day's gain is at or above the old
  day's on at least four of the five fires that have an AUC.
  (5) Part B passes on every check, exactly: the re-stamp is a
  relabelling and is built to change no number.
  *Stop rule:* if B2 or B3 differs in any digit, the re-stamp is not
  applied until the difference is explained. *What each outcome
  means:* adopted, the pack's files say what time it is, the three
  knobs go, rule 6 loses its sentence about naming a shift, and
  nothing reported in Round 9 with the knobs moves; numbers from
  before E67 stay as the audit (`70a-clock-audit-rounds-1-8.md`)
  marks them and can be re-made from `data/clock_v2/`. Contradicted,
  the knobs stay and E67's audit is re-opened. Not decided here:
  whether Bear's last nine days, where the truth stops and the fire
  did not, are cut.

- v3.12 (2026-11-19, before the E75 run): forecasts as probability
  maps (ticket DS-018).

  **E75 — does a forecast that admits it does not know where beat
  doing nothing?** *Question:* a burned mask has to commit to cells,
  and one day ahead a ring gets four in ten right where the overlap
  score needs five (E74). Scored as a probability per cell, does a
  ring-shaped forecast beat "no growth"? *Design:* the test fires
  and days of E74 (37 fires of 2020-2021, night pass to night pass,
  every day to the last detection). A forecast is a table learned
  from the 56 fires of 2016-2019: the share of cells at each
  distance (125 m steps to 5 km, nothing beyond) from a starting
  line that burned by the next night pass. Four tables: distance
  from the whole perimeter; from the edge that last moved; that one
  split by whether the fire grew the day before; and split by the
  call of E73's weather-aware classifier (the primary). Beside them
  as 0/1 maps: "no growth", and the rim ring on yesterday's growth.
  Score: the sum over cells outside the issuing perimeter of
  (probability - outcome) squared, over a fire's days; skill is one
  minus that sum over "no growth"'s. Runner `exp_r9_e75.py`.
  *Checked by running before this was written (rule 8):* `--check`
  builds the training counts and stops: 190-310 thousand cells in
  each of the first distance bins; the classifier calls growth on
  962 of 1,865 training days, "as yesterday" on 995. No probability
  and no score was looked at. Known weakness, accepted: the
  classifier's calls on the training days are in-sample, so the
  weather-split tables are a little too sharp for the test days.
  *Gate:* the weather-called rim table has skill above zero on at
  least 80 % of the test fires and a median skill of at least 0.05.
  *Prediction, written before the run:*
  (1) The gate passes: a calibrated table cannot do much worse than
  zero and near the rim the burn share is well above its own square.
  (2) The rim table beats the whole-perimeter table on at least
  70 % of fires (E72 in probability form).
  (3) Splitting by the weather fit's call beats splitting by
  "yesterday" on more than half the fires (E73 on the map).
  (4) The rim ring on yesterday's growth as a 0/1 map has skill
  below zero on at least 80 % of fires (E74 again).
  (5) Median skill of the best table is under 0.15: knowing the
  distance law is worth something, not much.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the campaign has a forecast that beats persistence out of sample
  on a proper score, with no model in it, and that table becomes
  the row every model's probability map is set beside (the model
  already writes one; Round 5 scored its Brier against the
  Circle's). If it fails, even calibrated uncertainty about place
  does not beat doing nothing at one day on this truth, and one day
  is too short a lead to forecast on it; the work moves to two and
  three days, where E72 says a ring handed the area clears the
  overlap threshold.

- v3.11 (2026-11-19, before the E74 run): the fitted amount, scored
  on the map (ticket DS-018).

  **E74 — a ring that knows when not to grow.** *Question:* E73's
  gate A passed, and the plan for that outcome puts the fitted
  amount into the rim ring and scores it on the whole mask against
  "no growth", which beat every ring in E72. Does a ring that grows
  only when the weather-aware fit expects growth beat doing nothing?
  *Design:* day by day on the fires of 2020-2021 that have at least
  five scored days (37 of the 44; 1,261 days), everything fitted on
  the 56 fires of 2016-2019 (E73's table and predictors). A forecast
  is issued at the night pass that opens a local day and scored at
  the night pass that closes it. Unlike E72, every day up to the
  fire's last detection counts, the days it does not grow included.
  The shape is the rim ring throughout. Amounts: nothing; yesterday's
  growth; boosted trees' median forecast of the day's growth on
  history; the same with the day's weather; **gated** (the primary,
  named now): yesterday's growth, or the mean of the last three
  days' if yesterday was nothing, when E73's classifier with weather
  gives at least an even chance of growth, else nothing; and the
  observed growth, a ceiling. Scores per fire: cumulative IoU (mean
  over days), strict IoU and tolerant F1 on new fire (pooled over
  days, so growth forecast on a day with none counts against it).
  Runner `exp_r9_e74.py`. *Checked by running before this was
  written (rule 8):* the fit and the amounts on one test fire
  (2020_43464, 17 days: the fire grew on 13, "yesterday" forecasts
  growth on 14, the gate on 12; totals 1,994, 2,482 and 2,243
  cells). No map score was computed.
  *Gate:* the gated ring is at or above "no growth" on cumulative
  IoU on at least 60 % of the fires, and its median tolerant F1 is
  not more than 0.02 below that of "yesterday's growth".
  *Prediction, written before the run:*
  (1) The gate fails on its first half: the gated ring is at or
  above "no growth" on fewer than 60 % of fires.
  (2) Gating helps where it should: the gated ring is above
  "yesterday's growth" on cumulative IoU on at least 60 % of fires.
  (3) Even handed the observed growth, the rim ring is above "no
  growth" on cumulative IoU on at least 70 % of fires but by a
  median of less than 0.03: the ceiling is low.
  (4) Weather adds on the map: the trees with weather are above the
  trees on history on cumulative IoU on more than half the fires.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  this is the first forecaster of the campaign to beat persistence
  on the whole mask out of sample, and the weather a real forecaster
  would have (not the day's own) is the next test. If it fails while
  (3) holds, the limit is not the amount but the shape: a ring with
  the right amount barely beats doing nothing, so on this truth
  placement, not growth, is what a forecaster has to get right, and
  that is the result to take back to the model. If (3) fails too,
  cumulative IoU on a 12-hourly hull is not a usable score for
  one-day forecasts and the new-fire scores are the ones to keep.

- v3.10 (2026-11-19, before the E73 run): the amount of growth, on
  a hundred fires (ticket DS-018).

  **E73 — does weather say whether and how much a fire grows, with
  three thousand fire-days to learn from?** *Question:* on six fires
  the weather tracked day-to-day growth once the clock was right and
  was too weak to beat "the same as yesterday" by 10 % (E67, 130
  pairs of days). On the hundred fires "no growth" beats every ring
  on the whole-mask score because a fire adds nothing on half its
  steps (E72). Is the amount learnable with twenty times the data?
  *Design:* the 100 sampled fires of E72. Unit: a fire-day, from the
  night pass that opens a local day to the night pass that closes it
  (FEDS "AM" steps, about 10:00 UTC), so each holds one afternoon;
  growth is the area added between the two passes; weather is
  gridMET's day over the fire's box
  (`scripts/fetch_feds_fires_weather.py`); days after the fire's
  last detection are dropped; a day needs three earlier days. Two
  targets for the day ahead. A: does the fire grow at all (at least
  50 cells, 0.8 km2)? Area under the ROC curve. B: on days that grew
  after a day that grew, ln(growth / yesterday's growth); mean
  absolute error, as E65 and E67. Predictors: *history* (ln(1 +
  growth) of each of the last three days, days since the first
  detection, ln area) and *weather* (the day's ERC, VPD, wind speed,
  minimum humidity, maximum temperature, 100-hour fuel moisture and
  rain, and each one's change from the day before; the day's own
  weather, a perfect forecast). Forecasters: "as yesterday"; boosted
  trees (scikit-learn defaults, seed 0) on history, and on history
  plus weather. Fitted on the fires of 2016-2019, tested on those of
  2020-2021; no fire is on both sides. Runner `exp_r9_e73.py`.
  *Checked by running before this was written (rule 8):* `--check`
  builds the table and stops before any fit: 100 fires, 3,144
  fire-days (1 to 109 a fire, median 27). The weather files were
  checked by their builder against the six campaign fires' gridMET
  (identical on three, within 2 ERC units on the others). No
  relation between weather and growth on these fires was looked at.
  *Gates:* A: the trees with weather have an AUC at least 0.03 above
  the trees on history alone. B: the trees with weather have an
  error at least 10 % below "same as yesterday" and below the trees
  on history alone.
  *Prediction, written before the run:*
  (1) Gate B's first half holds: with this much data the trees are
  at least 10 % below "same as yesterday" (a big day is followed by
  a smaller one; E65 saw that as a 3-5 % drift on 84 rows).
  (2) Most of that is history: the trees with weather are less than
  3 % below the trees on history alone. Gate B passes only narrowly
  if at all.
  (3) Gate A fails: weather adds between 0.00 and 0.03 to the AUC.
  History alone is above 0.80.
  (4) The signs are E67's: among the weather changes, VPD and wind
  speed go with more growth and minimum humidity with less (rank
  correlation with target B, all fire-days).
  *Stop rule:* none. *What each outcome means:* if either gate
  passes, the fitted amount becomes an area source for the rim ring
  on the hundred fires and is scored on the whole mask against "no
  growth", which is the forecaster to beat there. If both fail with
  history strong, the amount is a property of the fire's own recent
  course and daily box weather adds little at any sample size we can
  reach; the remaining lever is the detection gaps themselves
  (whether a pass saw the fire at all), which is cloud and smoke,
  not fire behaviour. If history is weak too, the 12-hourly product
  is too noisy a truth for the amount.

- v3.9 (2026-11-19, before the E72 run): the no-model forecasters on
  fires no experiment has touched (ticket DS-018).

  **E72 — do the rings hold on a hundred fires they have never
  seen?** *Question:* everything Round 9 says about forecasters with
  no model in them rests on six fires, and every choice in them (the
  edge that moved, one day of it and not two, "the same growth as
  yesterday") was made looking at those six. Do they hold out of
  sample? *Design:* about a hundred large western-US fires from the
  FEDS archive, 2016-2021, final area 50-3,000 km2, at least six
  days long, drawn by a fixed rule and a seeded sample
  (`scripts/fetch_feds_fires.py`, `index.json`); the six campaign
  fires are kept aside and reported separately. Perimeters every 12
  hours on a 125 m grid, on the real clock of the satellite passes.
  No fuel map, so no barriers: rings grow by straight-line distance.
  A forecast is issued at every step that has two earlier steps and
  scored 2, 4 and 6 steps later (one, two, three days) on everything
  that burned since, with the scores of `lead.rs`: tolerant F1 at
  375 m and strict IoU on new fire, pooled over a fire's forecasts,
  and cumulative IoU. Targets with fewer than 50 new cells (0.8 km2)
  are skipped. Forecasters: no growth; the plain ring (even, from the
  whole perimeter); the rim ring (even, from the edge that burned in
  the last two steps, one day); the same from the last step only (12
  hours); each on the observed area (a ceiling) and on "yesterday"
  (the issuing area plus the last day's growth rate times the hours
  ahead). Runner `exp_r9_e72.py`. Differences from the six-fire runs,
  all forced by the data: FEDS perimeters are 1 km alpha hulls with a
  buffer, smoother than the pack's masks; no unburnable cells; 125 m
  cells, not 30 m; the tolerance is the same 375 m. When the
  satellite saw nothing new at the issuing step the edge that moved
  is counted back from the last step the fire grew at. Known about
  the set before the run, from building it (`report.md` beside the
  data; none of it is a score): 352 fires qualify and 100 are
  sampled, stratified by year, disjoint from the six; a typical fire
  grows on 54 % of its steps, because a pass with no detection
  repeats the perimeter and the next clear pass shows several
  half-days at once (the largest single step is 30 % or more of the
  final area in 22 fires); 75 fires absorbed at least one other FEDS
  object and carry it as separate polygons from the start; every
  record ends with 7-9 unchanged half-days, which the 50-cell rule
  drops. The hull smoothing favours forecasters that grow evenly;
  it favours the plain ring and the rim ring alike.
  *Checked by running before this was written (rule 8):* the runner
  on a synthetic fire advancing two columns a step (the rim ring
  beats the plain ring, the area forecast is exact); and on the
  first three fires of the index, looking only at how many forecasts
  each yields, not at any score.
  *Gate:* at one day, the rim ring on yesterday's growth is more
  than 0.05 tolerant F1 above the plain ring on yesterday's growth
  on at least two thirds of the new fires, and more than 0.05 below
  it on fewer than one in ten.
  *Prediction, written before the run:*
  (1) The gate passes. On the six fires the margin was 0.06-0.22.
  (2) The median margin at one day is at least 0.08.
  (3) Not knowing the area costs the rim ring a median of 0.03-0.10
  tolerant F1 at one day (six fires: 0.03-0.12).
  (4) "The same growth as yesterday" over-forecasts in total: the
  median of forecast growth over observed growth is between 1.0 and
  1.3 at one day (six fires: 1.06-1.24).
  (5) The 12-hour edge is within 0.03 of the one-day edge on the
  median fire at one day: finer history did not help on six fires
  (E64) and the afternoon pass sees little new fire (E70).
  (6) Cumulative IoU: "no growth" is at or above the rim ring on
  yesterday's growth on fewer than a third of fires at one day.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the rim ring on yesterday's growth is the forecaster to beat for
  any method, on any of these fires, and the hundred-fire set
  becomes the campaign's test bed (weather and terrain for it are
  the next data task). If it fails, "the edge that moved" was a
  property of six fires or of the pack's masks, and the six-fire
  conclusions of Rounds 8 and 9 about placement are local. If (5)
  fails in favour of the 12-hour edge, sub-daily perimeters carry
  information a daily truth cannot, and the six-fire work should
  move onto FEDS's clock.

- v3.8 (2026-11-19, before the E71 run): depth along the lit rim.

  **E71 — what says how deep each stretch of the lit rim runs?**
  *Question:* what a ring from the edge that moved still misses is
  depth: 26-67 % of a day's new fire lies more than 375 m past any
  edge (E68). Yesterday's speed (E64), the box-mean wind (E68) and
  the satellite's hot pixels (E70) do not say where the deep runs
  go. Does anything we hold when a forecast is issued? *Design:* no
  model, no ring: a count per **stretch**, the lit rim inside one
  300 m block with at least five rim cells, in every window with at
  least 200 new cells and eight stretches. Target: the stretch's
  depth, the 90th percentile of the distance from the lit rim of the
  next window's new cells nearest to it (0 if none), as a rank within
  its window, so the question is where along the rim and not how
  much. Features, each a rank within the window, each known at issue
  time, "ahead" meaning 450 m along the outward normal: slope ahead;
  the right day's HRRR wind (+34 h) along the outward normal times ln
  (1 + speed); how far the fire ran to reach the stretch (E64's
  speed); canopy cover ahead; share of unburnable, grass, shrub and
  timber fuel ahead (LANDFIRE 2016); share already burned ahead;
  distance from the ignition's centroid over the fire's equivalent
  radius; lit rim cells in the stretch. Forecasters, fitted on
  training fires only: each feature alone with its sign fitted, and
  boosted trees (scikit-learn `HistGradientBoostingRegressor`,
  defaults, seed 0) on all of them and on all but yesterday's speed.
  Score: rank correlation of forecast with depth within each window,
  pooled over a fire's windows weighted by stretches; and the share
  of each window's deepest quarter of stretches in the forecast's top
  quarter. Runner `exp_r9_e71.py`. *Checked by running before this
  was written (rule 8):* `--features Bear_2020` prints the features
  per window with no depth computed (34-92 stretches a window; slope
  ahead between -80 and +65 m per 100 m; canopy 21-75 %; timber the
  dominant fuel). No relation between a feature and depth was looked
  at, on any fire. *Gate, on the holdout:* fitted on Bear, Brattain,
  Buck and Chimney, the boosted trees on all features reach a pooled
  within-window rank correlation of at least 0.30 on Ferguson and on
  Pier. Leave-one-fire-out is printed beside it and is not the gate.
  *Prediction, written before the run:*
  (1) The gate fails on at least one holdout fire.
  (2) Yesterday's speed alone is below 0.15 on at least four of six
  fires, leave-one-out (E64 seen from the stretches).
  (3) Slope ahead alone is positive (uphill runs deeper) on at least
  four of six fires.
  (4) Distance from the ignition is positive on at least four of six
  (the far side of a fire is its head).
  (5) The wind term alone is below 0.15 on at least four of six
  (E68 seen from the stretches).
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the fitted depth becomes a per-stretch speed for the ring
  (`grow_from_rim_speeds` already takes one) and is scored as a
  forecaster against the even rim ring on yesterday's growth; that
  is the first learned forecaster of the campaign (rule 9). If it
  fails with one or two features carrying most of what there is
  (slope, head), those go on the ladder alone with a strength
  learned per fire. If nothing reaches 0.15, depth along the rim is
  not predictable from static layers, box weather and the fire's own
  shape at this scale, and the remaining candidates are data we do
  not hold (wind at the fire, suppression lines, fuel moisture on
  the ground).

- v3.7 (2026-11-18, before the E69 run and before E68's results):
  the model's own wind on the right day (ticket DS-035).

  **E69 — the model with its wind on the right day.** *Question:*
  every model run so far read the scenario's daily wind about a day
  and a half early (E67). How much was that worth? *Design:* the
  default forecast mode, named explicitly, six fires x seeds 0-4,
  `prefire_lf2016`, `SMC_LEAD=3`, with `SMC_WIND_SHIFT_DAYS=1` (each
  daily wind entry takes the next day's speed and direction) and
  nothing else changed. Compared seed for seed with E66's 30 runs,
  which are the same configuration on the old clock, at leads 1-3:
  the model's own forecast, its probability map cut at yesterday's
  growth, and the rim ring on yesterday's growth beside both. Runner
  `exp_r9_e69.py`, which checks that the forecasters no wind enters
  (rings, "no growth") equal E66's on every run. *Checked by running
  before this was written (rule 8), Brattain, seed 0, on a separate
  build:* the report records the shift; the run differs from the old
  clock's; the rings do not. **Seen before the predictions were
  written:** that run's tolerant F1 at lead 1/2/3, old clock against
  shifted: model 0.637/0.547/0.511 against 0.638/0.553/0.521; cut map
  0.637/0.545/0.483 against 0.641/0.547/0.486; mean wind-strength
  gene 0.715 against 0.713; and that Brattain's daily wind is a
  vector mean of 0.8-3.7 m/s. E68 had not been run. *Gate, per lead:*
  tolerant F1 of the model's own forecast with the wind one day
  later more than 0.05 above the old clock's on at least three of
  the five pre-fire fires and more than 0.05 below on none.
  *Prediction, written before the run:*
  (1) The gate fails at every lead: at lead 1 the change is within
  0.03 on at least five of six fires.
  (2) The mean change over the six fires is positive at lead 3.
  (3) The wind-strength gene the filter learns is within 0.05 of its
  old-clock value on all six fires.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the shifted wind becomes the model's default input and Rounds
  1-7's comparisons are owed a re-run at the recommended
  configuration. If the change is within 0.03 nearly everywhere, the
  model barely answers to this wind on either clock: a daily vector
  mean of 1-4 m/s over the whole box is too weak a signal for its
  wind law to turn into shape, and the model's wind question waits
  for a stronger input (the hourly 3 km wind over the burning hours
  of the right day, which E68 tests on the ladder first). If it gets
  worse, a one-day shift is the wrong whole-day choice for a 34 h
  lag and the hourly input is the only clean test.

- v3.6 (2026-11-18, before the E70 run): the satellite's active fire
  as an input (ticket DS-011).

  **E70 — does the satellite's active fire say which edge runs?**
  *Question:* E64 left "which part of the lit edge runs" open and
  showed the fire's own earlier perimeters do not answer it. The
  FEDS product records where active fire was detected at each pass.
  Does starting the ring from the edge near those detections place
  the next day's fire better than starting it from the edge that
  moved? *Design:* deterministic, `nulls` mode, `SMC_LEAD=3`, six
  fires, `prefire_lf2016`; E63's and E64's forecasters plus five
  shapes, each on the observed area and on yesterday's growth, each
  grown evenly from a chosen part of the issuing perimeter's edge.
  The issuing mask's real time is its label plus 34 h
  (`SMC_TRUTH_LAG_H=34`, E67); only passes up to 3 h after that time
  are read, so nothing later than the mask is used. `rim_hot`: the
  whole edge within 750 m (`SMC_HOT_REACH_M`, two satellite pixels)
  of a new fire pixel in the passes of the 24 h before. `rim_hot_last`:
  the same from the last pass only (6 h). `rim_hotline`: the whole
  edge within 750 m of FEDS's active fire line, 24 h.
  `rim_live_hot` and `rim_live_hot_last`: the edge that moved in the
  last window, kept only where it is within 750 m of a new fire pixel
  (24 h / last pass). A shape with no hot edge at an issue falls back
  to the edge that moved. Runner `exp_r9_e70.py` (E64's tables),
  which checks every earlier forecaster is unchanged. *Checked by
  running before this was written (rule 8), Ferguson, on a separate
  build:* earlier forecasters unchanged window for window; unit tests
  cover the pass window, the reach and the fallback. **Seen before
  the predictions were written:** Ferguson, the three whole-edge
  shapes only, tolerant F1 at lead 1/2/3 handed the observed area:
  even rim ring 0.783/0.734/0.707, `rim_hot` 0.629/0.603/0.592,
  `rim_hot_last` 0.639/0.614/0.604, `rim_hotline` 0.672/0.643/0.632
  (and 0.60-0.65 at lead 1 on yesterday's growth against 0.755);
  their share of growth nearer the edge that moved 0.75-0.83 against
  the even ring's 0.94. The two pruned shapes were added after that
  and have not been run on any fire. *Gate, per shape and lead:*
  tolerant F1 on yesterday's growth more than 0.05 above the even
  rim ring on at least three of the five pre-fire fires and more
  than 0.05 below it on none. *Prediction, written before the run:*
  (1) The three whole-edge shapes are below the even rim ring at
  lead 1 on at least five of six fires, on both areas.
  (2) No shape passes the gate at any lead.
  (3) The two pruned shapes are within 0.03 of the even rim ring at
  lead 1 on at least four of six fires.
  (4) Among the whole-edge shapes the active fire line is the best
  on at least four fires at lead 1.
  *Stop rule:* none. *What each outcome means:* if a pruned shape
  passes, the satellite sees which part of the moving edge has gone
  out, and it becomes the no-model forecaster and the model's
  re-lighting rule. If (1) holds and the pruned shapes tie, active
  fire at the last pass adds nothing to "the edge that moved": fire
  seen at night is mostly fire burning out behind the edge, and the
  moving rim already holds what the detections know. If the pruned
  shapes are worse, the reach or the clock is wrong for this use and
  one of the two gets a second look before the input is dropped.

- v3.5 (2026-11-18, before the E68 run): wind, asked again on the
  right day.

  **E68 — does wind place fire, read on the right day?** *Question:*
  E54, E56 and E60 found no wind or weather-driven rate that places
  new fire better than a rate-free ring, and all three read the
  weather a day and a half early (E67). Read on the right day, does
  it? *Design:* E60's ladder again, deterministic, `nulls` mode, six
  fires, `prefire_lf2016`, lagged form (each ring grown from
  yesterday's observed perimeter to today's observed area, scored on
  new fire), with two new knobs: `SMC_WEATHER_SHIFT_H=34` (the rows
  of `weather.json` for a window are those 34 h later) and
  `SMC_WIND_SHIFT_DAYS=1` (each daily wind entry of the scenario
  takes the next day's speed and direction; one day is the nearest
  whole day to 34 h, and puts the afternoon of the burning day in
  the entry). `weather.json` was fetched again with 48 h more at the
  end so the last windows have weather. Rungs of interest, from the
  rim that moved: `rim_wind` (daily wind), `rim_hwind` (hourly 3 km
  wind), `rim_ros` (Rothermel, daily wind), `rim_ros_hm` (Rothermel,
  hourly wind and moisture); and from the whole perimeter `wind` and
  `hwind`. Each against the rate-free `rim`, and against its own
  value on the old clock (E60). Runner `exp_r9_e68.py`. *Checked by
  running before this was written (rule 8), Bear, on a separate
  build:* with no shift the whole ladder and growth block equal
  E60's report exactly on the lengthened `weather.json`; with the
  shifts, 33 of 61 rung forms change and they are exactly the ones
  that read wind or moisture; `barrier`, `active`, `rim`, the slope
  and fuel rungs do not move; the report records both shifts. **No
  shifted score was looked at.** Seen: all of E60 (on the old clock
  the four rim rungs are within -0.05 to +0.06 of `rim`). *Gate, per
  rung (E60's):* pooled tolerant F1 on new fire more than 0.05 above
  `rim` on at least three of the five pre-fire fires and more than
  0.05 below on none. *Prediction, written before the run:*
  (1) `rim_hwind` scores higher than on the old clock on at least
  four of six fires.
  (2) `rim_wind` likewise, on at least four of six.
  (3) No rung passes the gate: the right day's wind helps, but less
  than 0.05 on most fires against a 375 m tolerance.
  (4) `rim_hwind` is at or above `rim` on at least four of six fires
  (old clock: three).
  (5) From the whole perimeter, `hwind` stays below `rim` on all
  six: which edge is lit matters more than the wind.
  *Stop rule:* none. *What each outcome means:* if a wind rung
  passes, it becomes the shape of the no-model forecaster (on
  yesterday's growth, leads 1-3, with the weather a real forecaster
  would have being the next question), and the model is run with
  its wind moved a day (30 runs). If (1) and (2) hold and the gate
  fails, the wind's direction is real and small at one day; the
  model run with the wind moved a day is still done, once, because
  the model's response to wind is not the ladder's. If the shift
  makes no difference or hurts, wind does not place these fires at
  30 m and a day, on either clock, and E54-E60's verdicts stand for
  a second reason.

- v3.4 (2026-11-18, before the E67 run): the truth's day labels run
  early; the weather question asked again with the two lined up.

  **An audit first (not an experiment; no prediction).** The FEDS
  fire-tracking product was put on our grids (ticket DS-011,
  `scripts/fetch_feds.py`; S-NPP VIIRS, the real UTC time of every
  satellite pass). Per cell burned in both, FEDS first sees it a
  median 33.5-34.8 h after the time our truth gives it on five fires
  and 44.4 h on Buck; 81-100 % of cells are seen later by FEDS, not
  earlier. Our truth has 13-29 km2 burned on Brattain, Chimney and
  Ferguson before FEDS's first detection of those fires, and Ferguson
  burned in it a day before the fire's recorded ignition. So a mask
  our converter labels "00:00 UTC of date D" is the fire as the
  satellite saw it about 10:00 UTC on D+1: the night pass that ends
  local day D. Every weather input used so far (the pack's daily
  ERA5 wind in every model run since Round 1, the hourly HRRR of E56
  and E60, the windows of E65) was read about a day and a half before
  the growth it was paired with. Process rule 6 ("weather inputs are
  inspected before they are compared") covered direction, height and
  averaging and not the clock. Added to it now: **the time base of
  the truth is checked against an independent source before any
  weather is paired with it.**

  **E67 — does fire weather predict growth once the clocks agree?**
  *Question:* E65 found no relation and five wrong signs of eight.
  Was that the fires or the clock? *Design:* E65 exactly (same
  target, predictors, forecasters, fit, gate; runner `exp_r9_e67.py`
  calls E65's code) with one change: the weather of window (obs k-1,
  obs k] is read from (obs k-1 + 34 h, obs k + 34 h]. 34 h is the
  audit's per-cell median on five fires, fixed here before any
  weather is read at it; Buck is given the same 34 h. Shifts of 0,
  12, 24 and 48 h are printed beside it and are not the gate. Rows:
  the pairs of windows that have weather at every shift (the weather
  record ends at the last observation, so the last two windows of
  each fire drop out: 130 rows against E65's 140). *Checked by
  running before this was written (rule 8):* at a 24 h shift window
  k's weather equals unshifted window k+1's exactly (Bear); E65's
  log is reproduced to the byte at shift 0 through the changed code;
  row counts at +34 h: 20, 18, 26, 12, 26, 28. No relation between
  shifted weather and growth was looked at. *Gate:* E65's, at +34 h:
  fitted on the four calibration fires, the ridge's error on
  Ferguson and on Pier at least 10 % below "same as yesterday" and
  below "drift". *Prediction, written before the run:*
  (1) At +34 h at least six of the eight pooled rank correlations
  have the expected sign (E65: three).
  (2) The pooled correlation of the wind x VPD change with the
  growth change is positive at +34 h and at least 0.15 above its
  value at 0 h on the same rows.
  (3) The gate still fails: aligned weather helps, but not by 10 %
  on both holdout fires with 84 training rows.
  (4) Among the five shifts, the largest pooled correlation of the
  wind x VPD change is at +24 h or +34 h.
  *Stop rule:* none. *What each outcome means:* if (1) and (2) hold,
  the clock was the reason E65, and very likely E54's wind rung,
  E56 and E60, found nothing in the weather; those are run again on
  a scenario variant with the weather moved 34 h (the next
  experiment), and the model's own wind after that. If the signs
  stay a coin toss at every shift, the weather finding of E65
  stands, with the clock ruled out as its cause. If the gate passes,
  the fitted change also goes in as an area source for the rings.

- v3.3 (2026-11-18, before the E66 run): the model's shape on the
  ring's amount (ticket DS-033).

  **E66 — is the model's shape worth anything once its amount is
  fixed?** *Question:* the rebuilt model burns 1.1-3.9 times the real
  growth, and its amount follows how much rim was lit, not the day
  (E63, from E61's reports). Take the amount from "the same growth as
  yesterday" instead and keep only the model's shape: cut its
  burn-probability map at that area, most probable cells first. Is
  that a better forecaster than the model's own 0.5 threshold (gate
  A), and than the rim ring on the same area (gate B)? *Design:*
  E61's 30 runs again (six fires x seeds 0-4, the default forecast
  mode named explicitly, `prefire_lf2016`, `SMC_LEAD=3`) on a binary
  whose lead block records two more forecasters at every lead:
  `consensus_area_yesterday` (the probability map cut at the issuing
  area plus yesterday's growth rate times the hours ahead) and
  `rim_yesterday` (E63's primary, grown to the same area). The runs
  themselves are unchanged. Runner `exp_r9_e66.py`, which checks that
  every forecaster E61 recorded is unchanged seed for seed and window
  for window, and that `rim_yesterday` equals E63's. *Checked by
  running before this was written (rule 8), Brattain, seed 0:* E61's
  five forecasters and the run's mean IoU unchanged to the last
  digit; `rim_yesterday` equals E63's at all three leads; the cut map
  from the first observed perimeter adds exactly the ring's 12,808
  cells. At the ignition the cut map adds 189 cells where the ring
  adds none: the area is the same, but the most probable cells are
  not exactly the ignition's. **Seen before the predictions were
  written:** Brattain, seed 0, tolerant F1 at lead 1/2/3: model
  0.637/0.547/0.511, cut map 0.637/0.545/0.483, rim ring
  0.627/0.552/0.498; cumulative IoU 0.867/0.806/0.770,
  0.863/0.800/0.750, 0.864/0.807/0.759. Brattain is the fire whose
  amount the model gets nearly right (1.1 times); no other fire was
  seen. *Gates, per lead, tolerant F1, pre-fire fires:* A: the cut
  map more than 0.05 above the model's own forecast on at least
  three of five and more than 0.05 below on none. B: the cut map more
  than 0.05 above the rim ring on the same area on at least three of
  five and more than 0.05 below on none. *Prediction, written before
  the run:*
  (1) Gate A fails at every lead: on tolerant F1 the cut map is more
  than 0.05 above the model on Bear at most. Tolerant F1 forgives the
  over-burn the cut removes.
  (2) Where over-burn is counted the cut helps: cumulative IoU at
  lead 1 is higher for the cut map than for the model on Bear, Buck,
  Ferguson and Pier, and strict IoU on Bear and Buck.
  (3) Gate B fails at every lead: the cut map is within 0.05 of the
  rim ring on at least four of six fires at lead 1 and below it on
  Bear.
  (4) On Chimney, whose fuel map carries the scar, the cut map is
  above the rim ring at every lead.
  *Stop rule:* none. *What each outcome means:* if gate B passes, the
  spread rule places fire that geometry does not, the cut map becomes
  the forecast the model reports, and learning the amount inside the
  filter (DS-033's growth-aware weights) is worth building. If B
  fails and (2) holds, the model's shape is the rim ring's with noise
  and its amount is worse than a rule of thumb: the cut map is kept
  as the cheaper repair of the over-burn, growth-aware weights are
  not built, and work on the model waits for an input that says
  *which part* of the lit rim runs (E64, DS-011). If (2) fails, the
  probability map is not ordered the way the fire spreads and the
  0.5 threshold was hiding that.

- v3.2 (2026-11-18, before the E65 run): the amount of growth as its
  own problem (ticket DS-014, step 1).

  **E65 — does fire weather say which days grow more than
  yesterday?** *Question:* "the same growth as yesterday" guesses a
  day's growth within a factor of 1.7-2.2 and nothing simpler or more
  averaged does better (E63). Does the change in the weather from one
  window to the next predict the change in growth? *Design:* no
  model, no masks: each fire's burned-area series and its
  `weather.json` (hourly HRRR analyses over the fire's box, gridMET
  daily). One row per pair of consecutive observation windows with
  growth in both. Target y = ln(growth rate of the later window /
  growth rate of the earlier). Predictors, the later window minus the
  earlier: ln mean wind speed, ln max gust, max hourly vapour
  pressure deficit, min relative humidity, ln max hourly wind x VPD
  (a surface stand-in for Hot-Dry-Windy), mean 1-hour fuel moisture,
  gridMET ERC, gridMET 100-hour fuel moisture. The weather of the
  window being forecast is the analysis, a perfect weather forecast.
  Forecasters of y, fitted on training fires only: "same as
  yesterday" (y = 0); "drift" (the training mean of y); "momentum"
  (intercept + the previous change); each predictor alone with an
  intercept; and a ridge regression on all eight, standardised, its
  penalty chosen from {0.1, 1, 10, 100} by leave-one-fire-out inside
  the training fires. Score: mean |y - forecast| = mean |ln(forecast
  growth / observed growth)|. Runner `exp_r9_e65.py`. *Checked by
  running before this was written (rule 8):* `--features` prints each
  fire's window weather and reads no growth; all six fires have every
  weather hour of every window (Bear's first windows: mean wind 2.3-
  2.9 m/s, max VPD 3.0-3.3 kPa, ERC 85-89). No relation between
  weather and growth was looked at. *Gate, on the holdout:* fitted on
  Bear, Brattain, Buck and Chimney and tested on Ferguson and Pier,
  the ridge's error is at least 10 % below "same as yesterday" and
  below "drift" on both fires. Leave-one-fire-out over all six is
  printed beside it and is not the gate. *Prediction, written before
  the run:*
  (1) The gate fails: the ridge is not 10 % better than "same as
  yesterday" on both holdout fires.
  (2) No predictor's pooled rank correlation with y is above 0.3 in
  size.
  (3) "Drift" is better than "same as yesterday" on both holdout
  fires (fires slow down on average), by less than 10 %.
  (4) The signs, where there is one: more wind, gust, VPD and ERC go
  with more growth, more humidity and fuel moisture with less, on at
  least six of the eight predictors pooled.
  *Stop rule:* none. *What each outcome means:* if the gate passes,
  the fitted change goes in as a fifth area source for the rings and
  is scored on placed fire (step 2 of DS-014), and the larger fire
  set (DS-018) becomes worth building for it. If it fails with (4)
  holding, the weather signal is real and small against the noise of
  six fires; the daily perimeters' own timing error (a perimeter
  mapped at 22:00 one day and 02:00 the next) is the first thing to
  rule out, and DS-018 the second. If the signs are a coin toss,
  day-to-day growth on these fires is not set by box-mean weather,
  and what stops a fire (suppression, fuel breaks, the fire reaching
  old burn scars) is the place to look.

- v3.1 (2026-11-18, before the E64 run): the rim ring's shape.

  **E64 — how far does each part of the rim run?** *Question:* handed
  the exact area, the even rim ring still misses 0.13-0.33 of a
  perfect tolerant F1 (E63). It moves every lit cell the same
  distance. Does what each part of the rim did before the forecast
  say how far it will run next? *Design:* deterministic, `nulls` mode
  with `SMC_LEAD=3`, six fires, `prefire_lf2016`; E63's forecasters
  plus three shapes, each on the observed area and on yesterday's
  growth. `rim_speed`: each cell of the live rim spreads at its own
  speed, its distance (cells) from the fire as it stood before the
  last window, and fire carries the speed of the rim cell it came
  from. `rim_speed_half`: the same speed to the power 0.5. `rim2`: the
  live rim is the edge that burned in the last two windows. Runner
  `exp_r9_e64.py`, which checks every E63 forecaster is unchanged
  window for window. *Checked by running before this was written
  (rule 8), Bear:* E63's forecasters unchanged; the speed shapes put
  98-100 % of their growth nearer the live rim (the even rim ring
  93 %), so the speeds act. **Seen before the predictions were
  written:** Bear, tolerant F1 at lead 1/2/3, handed the observed
  area: even rim ring 0.869/0.846/0.831, `rim2` 0.851/0.830/0.818,
  `rim_speed_half` 0.868/0.819/0.807, `rim_speed`
  0.828/0.757/0.751; on yesterday's growth: 0.823/0.787/0.756,
  0.805/0.770/0.746, 0.826/0.765/0.739, 0.791/0.698/0.671. No other
  fire was seen. *Gate, per shape and lead:* tolerant F1 on
  yesterday's growth more than 0.05 above the even rim ring on at
  least three of the five pre-fire fires and more than 0.05 below it
  on none. *Prediction, written before the run (and after Bear):*
  (1) No shape passes the gate at any lead.
  (2) `rim_speed` is below the even rim ring at lead 1 on at least
  four of six fires, on both areas: the part of the rim that ran
  furthest yesterday does not run furthest today.
  (3) `rim_speed_half` is within 0.02 of the even rim ring at lead 1
  on at least four fires and below it at lead 3 on at least four.
  (4) `rim2` is within 0.03 of the even rim ring on at least five
  fires at every lead, and more than 0.02 above it on at most one.
  *Stop rule:* none. *What each outcome means:* if (2) holds, how far
  a part of the rim ran yesterday is not what tells its run today, and
  the 0.13-0.33 still missing is not persistence of speed; the next
  look is at what separates the cells that burned from those that did
  not at the same distance from the rim (terrain, fuel, wind, and the
  rim's own geometry), fitted across fires. If a speed shape passes,
  it replaces the even rim ring and the same idea goes into the
  model's re-lighting. If `rim2` gains on a fire, that fire's flanks
  pause for a day and come back.

- v3.0 (2026-11-18, before the E63 run): Round 9 starts. Its subject
  is the forecast itself, one to three observations ahead, and the
  first entry on the board is a forecaster with no model in it (ticket
  DS-032). Round 8 ended with the model under a ring it was only ever
  compared with after that ring had been handed the right area.

  **E63 — the rings as forecasters.** *Question:* E61's rings beat the
  model at every fire and lead, but they were handed the observed
  area and the model was not. Given an area forecast made from the
  fire's own growth, is a ring a better forecaster than the model?
  *Design:* deterministic, `nulls` mode with `SMC_LEAD=3` on the six
  fires of `prefire_lf2016`. A forecast is issued at every observation
  from the observed perimeter and scored at each of the next three
  observations, on everything that burned since it was issued, exactly
  as E61 scored the model (`lead.rs`; same windows, same tolerant F1 at
  375 m). Two shapes, the plain ring and the rim ring (grown from the
  part of the rim that moved in the window before the forecast), each
  on four areas: `observed` (the area at the scored time; E61's
  ceiling), `yesterday` (the growth rate of the last window, in cells
  an hour, times the hours ahead), `mean2` (the mean rate of the last
  two windows) and `damped` (yesterday's rate, each day ahead 0.85
  times the day before). The 0.85 was fitted on the four calibration
  fires' area series alone, on mean |ln(forecast growth / observed
  growth)| pooled over leads 1-3, before any ring was grown; no mask
  is involved in it. A forecast issued at the ignition has no rate to
  carry and forecasts no growth. The model beside them is E61's 30
  runs, read from disk, not re-run. The **primary** forecaster, named
  now, is the rim ring on `yesterday`: the simplest of the six.
  Runner `exp_r9_e63.py`, which checks that the observed-area rings
  and "no growth" equal E61's window for window. *Checked by running
  before this was written (rule 8), Bear:* the observed-area rings and
  "no growth" equal E61's windows exactly at all three leads; the
  forecast at the ignition adds no cells; unit tests cover the area
  forecast with uneven windows. **Seen before the predictions were
  written:** all of E61; Bear's tolerant F1 at lead 1/2/3 for the rim
  ring on `yesterday` 0.823/0.787/0.756, on `mean2` 0.812/0.782/0.754,
  on `damped` 0.817/0.773/0.739, the plain ring on `yesterday`
  0.760/0.732/0.710 (model, E61: 0.741/0.648/0.617; rim ring on the
  observed area 0.869/0.846/0.831); and, from the area series alone
  (no masks), the mean |ln| growth error of each area source on all
  six fires, the holdout included: `yesterday` 0.52-0.77 at lead 1,
  `mean2` and a three-window mean worse on every fire, `damped`
  better by 0.00-0.04. *Gate, per lead, on every forecast (the one
  issued at the ignition included, where the ring forecasts nothing):*
  the primary forecaster passes when its tolerant F1 is more than
  0.05 above the model's five-seed mean on at least three of the five
  pre-fire fires and more than 0.05 below it on none (Chimney
  reported, not counted). The same table restricted to forecasts
  issued after the first observed perimeter is printed beside it and
  is not the gate. *Prediction, written before the run:*
  (1) Bear and Buck, the two fires the model over-burns by 2.5 times
  or more: the primary forecaster is more than 0.05 above the model
  at every lead.
  (2) Lead 1 does not pass the gate: on Brattain, Ferguson and Pier
  the two are within 0.05 of each other.
  (3) Lead 3 passes the gate.
  (4) How much: on forecasts issued after the first perimeter, the
  mean |ln(forecast growth / observed growth)| of `yesterday` is
  smaller than the model's on all six fires at lead 1 and on at least
  five at lead 3.
  (5) The area source matters little: `mean2` and `damped` are within
  0.02 tolerant F1 of `yesterday` (rim ring) on at least five of six
  fires at every lead.
  (6) Not knowing the area costs the rim ring between 0.02 and 0.10
  tolerant F1 at lead 1 on all six fires (observed minus `yesterday`).
  (7) Shape matters more than amount: at lead 1 the rim ring on
  `yesterday` is more than 0.05 above the plain ring on `yesterday`
  on at least five of six fires.
  *Stop rule:* none. *What each outcome means:* if the gate passes at
  any lead, the rim ring on yesterday's growth replaces the plain ring
  as the forecaster every model run is judged against from here on,
  at that lead, and the model's spread rule has to earn its keep on
  top of it. If it fails everywhere, knowing the area was the whole
  of the rings' lead in E61 and the model's own amount is not its
  main fault. If (6) fails high (more than 0.10), the growth forecast
  is the lever (DS-014: fire weather; a fit across fires). If (7)
  fails, the rim is worth less once the area is wrong, and the two
  errors are not separable the way E54 assumed.

- v2.14 (2026-11-18, before the E61 and E62 runs): lead time for the
  rebuilt forecast (ticket DS-031) and one like-for-like comparison
  with published models (ticket DS-021).

  **E61 — how far ahead does the rebuilt forecast hold?** *Question:*
  E59's model places the next day's fire better than a plain ring when
  it is restarted from the last perimeter every day. Does that survive
  two and three days without a new perimeter, and do the flanks it
  starts dead stay dead that long, in the model and in the real fire?
  *Design:* six fires x seeds 0-4, the default forecast mode on the
  `prefire_lf2016` variant, `SMC_LEAD=3`. After each observation is
  scored, a copy of the ensemble as it stands (before it learns from
  that observation) is stepped through the next two windows with no
  new perimeter, so every forecast is read one, two and three
  observations after it was issued. The run itself is E59's
  `fresh_recent` arm. Each forecast is scored on everything that
  burned since it was issued (`lead.rs`): tolerant F1 (375 m) and IoU
  on that growth, cumulative IoU, and area and growth ratios. Beside
  it, grown from the same perimeter and handed the observed area at
  the scored time: the plain ring (E54's `barrier` rung) and the rim
  ring (E60's `rim` rung, started from the part of the rim that moved
  in the window before the forecast); the model handed the same area;
  and "no growth". Also counted: the share of the growth that lies
  nearer the rim that moved than the rest of the issuing perimeter's
  edge, for the real fire, the plain ring and the model. The weather a
  forecast runs on is the scenario's reanalysis wind for the days
  being forecast, as in every earlier run: a perfect-weather forecast.
  Runner `exp_r8_e61.py`, which checks that lead 1 reproduces E59's 30
  rows and E60's two rungs exactly. *Checked by running before this
  was written (rule 8), Brattain, seed 0:* the run itself is unchanged
  to the last digit; lead-1 counts equal the growth block's; the
  lead-1 rings equal E60's `barrier` and `rim` (0.556, 0.666); and the
  copy's forecasts issued at day 5 for days 6, 7 and 8 equal, to the
  last digit, a separate run that stops assimilating at day 5
  (`SMC_ASSIM_UNTIL=5`). **That pre-flight's scores were seen before
  the predictions below were written:** Brattain, seed 0, tolerant F1
  at lead 1/2/3: model 0.637/0.547/0.511, plain ring
  0.556/0.537/0.545, rim ring 0.666/0.621/0.608, model handed the area
  0.667/0.609/0.586; share of observed growth nearer the moving rim
  0.997/0.998/0.998, of the model's 0.878/0.835/0.828. No other fire
  or seed was seen. *Gate, per lead:* the model passes at a lead when
  its tolerant F1 is more than 0.05 above the plain ring's on at least
  three of the five pre-fire fires and more than 0.05 below it on
  none (Chimney reported, not counted). *Prediction, written before
  the run:*
  (1) Lead 1 passes, as E59 found (the same runs).
  (2) Lead 3 fails: the model is more than 0.05 above the plain ring
  on at most two pre-fire fires. Lead 2 is not predicted.
  (3) The rim ring stays above the plain ring at lead 3 on at least
  five of six fires, by a smaller margin than at lead 1 on at least
  four.
  (4) The model's growth error, mean |ln(forecast growth / observed
  growth)|, is larger at lead 3 than at lead 1 on all six fires.
  (5) Handed the area, the model at lead 3 is within 0.05 tolerant F1
  of the rim ring on at least four fires and above it by 0.05 on none.
  (6) In the real fire the share of growth nearer the moving rim falls
  from lead 1 to lead 3 on at least four of six fires (flanks wake
  up), and at lead 3 is still above the plain ring's share on all six.
  (7) The model's share falls from lead 1 to lead 3 on all six, and
  at lead 3 is below the real fire's on at least five.
  *Stop rule:* none. *What each outcome means:* if lead 3 passes, the
  rebuilt forecast is usable when perimeters arrive every few days
  and the next step is the 12-hourly perimeters of DS-011 for the
  opposite direction. If it fails on area (4) while (5) holds, the
  loss with lead is how much, not where, and growth-day prediction
  (DS-014) is the lever. If (5) fails, the model's own fire wraps
  round flanks that stay dead in the real fire (7), and a rule for
  which parts of the edge go out is the lever (DS-015, DS-016). If (6)
  shows flanks waking up, no forecaster started from the moving rim
  can place that fire, and the rim ring's margin (3) says how much it
  costs.

  **E62 — our model under two published protocols.** *Question:* the
  two published results on our fires come from protocols unlike ours
  (parameters fitted to the perimeters they are scored on; no null).
  Scored their way, where does our model land? *Design:* on the
  committed scenarios (LANDFIRE 2022 layers, mapped after the fires:
  the layers both papers' inputs come from; rule 7 label "post-fire
  inputs") and on `prefire_lf2016`, seeds 0-4.
  (a) Neural-CA protocol (Zhenirovskyy et al. 2026: one network
  fitted to days 1-10 of all six fires, days 11-20 forecast with
  frozen parameters, score = mean cumulative IoU over the 20 daily
  masks): `assim` mode with the new `SMC_ASSIM_UNTIL=10` and
  `SMC_MAX_DAYS=20`, two arms. `nca_none`: parameters learned on days
  1-10, state never corrected (`SMC_STATE_CORRECTION=none`), which is
  what their model does. `nca_rebuilt`: the default forecast mode, so
  through day 10 each day starts from the last observed perimeter;
  this arm sees more than their model does on days 1-10 and is
  labelled so. Days are observation indices; Chimney has 15. Differences
  that remain: ours learns each fire on its own, on line, and its
  day-k score on days 1-10 is a one-day forecast, where theirs is a
  joint fit scored on the days it was fitted to.
  (b) PyTorchFire protocol (Xia and Cheng 2025: four parameters
  calibrated per fire on the daily masks the run is then scored on,
  free-running from ignition, one score per run = the mean IoU over
  the daily iterations; best of two starts reported): `evolve` mode
  with `SMC_FIT_DAYS = SMC_MAX_DAYS`, Bear 9 days (2020-08-20 to
  08-28), Pier 19 days (2017-08-30 to 09-17, the span of the paper's
  Fig. 14). Reported: the consensus's mean IoU over those days, mean ±
  sd over five fits, and the best of the five beside it because the
  paper reports a best run.
  No-model rows on the same days: the Circle handed each day's area,
  and the last perimeter the forecaster was allowed to see
  (yesterday's on days 1-10, day 10's after that). 140 runs; runner
  `exp_r8_e62.py`. *Checked by running before this was written (rule
  8):* `SMC_ASSIM_UNTIL=5` on Brattain (above); `evolve` with
  `SMC_FIT_DAYS=SMC_MAX_DAYS=9` on Bear, committed layers, seed 0:
  runs in four minutes, scores nine days, the fit covers nine days.
  **That pre-flight's score was seen before the predictions were
  written:** mean consensus IoU 0.547 (Circle 0.555; PyTorchFire's
  published best run 0.408). *Prediction, written before the run:*
  (1) `nca_none`, committed layers: below the published neural-CA
  20-day mean on at least five of six fires.
  (2) `nca_rebuilt`, committed layers: above the published mean on at
  least four of six.
  (3) On days 11-20 neither arm beats the day-10 perimeter left
  unchanged on more than one fire.
  (4) PyTorchFire protocol, committed layers: our five-fit mean is
  above the published best run on Bear by more than 0.05, within 0.05
  of it on Pier, and below the Circle on both.
  (5) The two sets of layers give the same picture: each arm's 20-day
  mean differs by less than 0.03 between them on at least four of the
  five pre-fire fires.
  *Stop rule:* none. *What each outcome means:* these rows go into
  the published-results table as the like-for-like rows it has lacked.
  If (1) holds and (2) holds, the gap to the neural CA on its own
  score is what a daily restart buys, not model skill, and (3) says
  whether either model's days 11-20 would beat doing nothing; the
  paper reports no such row. If (4) holds, a four-parameter in-sample
  fit of a CA is not evidence of skill on these fires either way,
  since the Circle scores as well.

- v2.13 (2026-11-18): the default forecast mode changes (owner
  decision after E59/E60).

  **What changes.** An `assim` run with no state-correction knob set
  now rebuilds every resampled member from the scenario's starting grid
  and the last observed perimeter, and lights only the part of the rim
  that moved since the observation before it
  (`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`; E59's
  `fresh_recent` arm). Until now the default was no correction at all.
  The rest of the recommended configuration is unchanged (Bernoulli
  spread rule, 32 members, β 10, σ 0.2, immigrants 0.2, containment
  only), as are `open` and `evolve`, which never assimilate.

  **Why.** It is the first configuration to place new fire better than
  a plain ring drawn round yesterday's perimeter (five of six fires,
  E59), and "one day ahead from the last mapped perimeter" is the
  forecast an incident would use.

  **What it is scored against.** A rebuilt run starts each window from
  yesterday's observed fire, so its nulls are the lagged ones: lagged
  persistence and the lagged Circle on cumulative IoU, the lagged plain
  ring and the lagged `rim`/`active` ring on new fire. The Circle grown
  from ignition is not a like-for-like null for it. The headline number
  for the free-running model against the Circle (E33 and its Round 8
  re-runs) stays as run and stays labelled as the no-correction mode.

  **What does not move.** Every existing runner reproduces: one that
  named `SMC_STATE_CORRECTION` gets exactly that value with the whole
  rim, as before, and one that named nothing is pinned to
  `SMC_STATE_CORRECTION=none` by the shared launcher
  (`r5_common.forecast_env`). Reports gain two fields,
  `state_correction` and `seed_rim`, that say which mode ran. The
  default is decided in one function
  (`knobs::resolve_forecast_mode`); the library's own defaults
  (`StateCorrection::None`, whole rim) are unchanged. An unrecognised
  `SMC_STATE_CORRECTION` now stops the run instead of meaning "none".

  **Checked by running it (rule 8), Brattain, seed 0:** no knob set,
  pre-fire map: mean consensus IoU 0.867073670452843, identical to
  E59's `fresh_recent` row; launched through the runner with nothing
  named, committed map: 0.4154548649420188, identical to E53's `base`
  row; `SMC_STATE_CORRECTION=all`: 0.71961323685795, identical to E53's
  `sc_all` row.

  **Not a commitment (new process rule 9).** The rebuilt mode equals a
  rate-free ring from the moving rim when handed the area (E59 part 2),
  and no slope, wind or spread rate adds to that ring (E60). It is the
  baseline to beat, by any method.

- v2.12 (2026-11-18, before the E60 run): the "where" inputs asked
  again from the right starting line (ticket DS-031).

  **E60 — do slope, wind and spread rates place fire, started from the
  rim that moved?** *Question:* E54–E56 let the whole of yesterday's
  perimeter spread at each input's rate and scored the result against
  a plain ring. None passed. E57 and E59 showed the whole perimeter is
  the wrong starting line: most of it is dead, and a forecaster that
  does not know that is wrong by 0.06–0.24 before any rate is applied.
  With the starting line fixed, does any of those rates now add
  placement skill? *Design (deterministic, `nulls` mode):* eight rungs
  added to the ladder (`ladder.rs`), lagged form only, on the
  `prefire_lf2016` variant. Fire starts only from the recent rim: the
  cells of yesterday's observed fire that burned in the window before
  and touch unburned ground (what `SMC_SEED_RIM=recent` lights in the
  model). If that rim is walled in before the area is reached, the rest
  is grown from the whole edge of what was reached. `rim` (rate 1; the
  base), `rim_slope` (the model's slope table), `rim_wind` (the E41
  ellipse, ERA5 day wind), `rim_ros_fuel`, `rim_ros_slope`, `rim_ros`
  (Rothermel, D2L2, ERA5 day wind), `rim_hwind` (the E41 ellipse hour
  by hour, HRRR) and `rim_ros_hm` (Rothermel with hourly HRRR wind and
  dead fuel moisture). All six fires; Chimney reported, not counted for
  the fuel-reading rungs. Runner `exp_r8_e60.py`, which checks every
  rung of E55, E56 and E57 reproduces exactly. *Checked by running
  before this was written (rule 8):* Chimney: all eight rungs run, give
  eight different masks, and `rim` differs from both `active` and
  `barrier`; no score was read. *Gate:* a rate rung passes when its
  pooled tolerant F1 on new fire is more than 0.05 above `rim` on at
  least three of the five pre-fire fires and more than 0.05 below it on
  none; growth IoU beside it, bar 0.02. *Prediction, written before the
  run:*
  (1) `rim` is within 0.03 tolerant F1 of `active` on at least five of
  six: the hard and the soft way of using the flank agree.
  (2) No rate rung passes the gate.
  (3) Slope helps where E57's count said growth runs uphill:
  `rim_ros_slope` is above `rim` by more than 0.02 on at least two of
  Brattain, Chimney and Ferguson, and not above it by 0.02 on Bear or
  Buck.
  (4) Wind helps on Ferguson and hardly anywhere else: `rim_wind` or
  `rim_hwind` is above `rim` by more than 0.02 on Ferguson, and on at
  most one other fire.
  (5) On Pier every Rothermel rim rung is below `rim` by more than
  0.05, as from the whole perimeter (crown fire).
  *Stop rule:* none. *What each outcome means:* if a rung passes, that
  input goes into the rebuilt model next (the arrival kernel for wind,
  Rothermel rates for fuel and slope) and is tested there against
  `fresh_recent`. If none passes but (3) or (4) holds, the inputs carry
  fire-specific signal that a single fixed rule cannot use on all
  fires; the model's per-fire learned genes are then the place to put
  them (a slope-strength gene, a wind-strength gene), judged on the
  holdout fires. If nothing moves at all, a day's placement beyond the
  flank is not in these inputs at this resolution, and the next
  candidates are crown fire, spotting and two-day history.

- v2.11 (2026-11-18, after E59's batch, before the rerun described
  here): a scoring fix found after the fact, and one question added to
  E59 with it.

  **The fix.** Every `assim` report carries growth scores for
  `consensus_area_matched`: the consensus trimmed or padded to the
  observed area. That arm was always scored as free-running (its new
  fire measured from its own previous mask). For a run that is
  re-seeded each window that is the wrong mask, and E59's
  `fresh_recent` showed it: area-matched growth IoU 0.109 on Bear
  against 0.222 for the same forecast untrimmed. The arm is now scored
  as re-seeded whenever the consensus is. Runs without state correction
  are unaffected; E54's area-matched numbers are cumulative IoU and do
  not use this.

  **E59, part 2 — is the model's shape better than the active ring's?**
  *Design:* `fresh_recent` rerun on the fixed binary, seeds 0–4, six
  fires, 30 runs (`exp_r8_e59.py --stage shape`); the runner checks
  each run reproduces E59's consensus scores exactly, so only the
  area-matched growth scores are new. Compared with E57's lagged active
  ring, which is also handed the area. *Prediction, written before the
  rerun:* handed the area, the model's tolerant F1 is within 0.05 of
  the active ring's on at least four of six fires, and above it by more
  than 0.05 on at most one. A day's Bernoulli spread from a lit rim is
  close to a noisy ring from the same rim. *What each outcome means:*
  above the active ring on three or more fires: the model's spread
  rule (fuel classes, slope table, learned rates) adds placement skill
  beyond knowing the flank, for the first time. Within 0.05: the model
  equals the ring; its remaining deficit in E59 was area. Below on
  three or more: its shape from a lit rim is worse than nearest-first,
  and the spread rule is the next thing to change.

- v2.10 (2026-11-18, after E58 and before the E59 run; the `fresh`
  rebuild had been run only on hand-built grids in its unit tests, on
  no fire): E58 is void, and the experiment it was meant to be is
  re-registered (ticket DS-030).

  **E58 is void.** Its two arms were identical on all 30 run pairs. The
  cause is not in the fires: `SMC_STATE_CORRECTION=all` does not
  rebuild a member's grid. Each child is a clone of a resampled
  parent's stepped grid with the observation painted on top, so a cell
  seen in an earlier observation is already burned and never counts as
  rim, and `SMC_SEED_RIM=recent` had nothing to act on. v2.9's
  predictions cannot be scored. v2.9's description of the mechanism
  ("it sets the whole rim burning") was wrong, as were the same words
  in E57 and the description of `sc_all` in v2.2 and E53 ("rebuilt from
  the observed perimeter ... sees what the lagged Circle sees"). Under
  `all` a member keeps everything it burned outside the observed
  perimeter, and an edge cell it had already burned is set burned, not
  burning. Write-up: experiments/62-e58-recent-rim-void.md.

  **Process rule added.** Before an experiment is registered on a code
  path's behaviour, that behaviour is checked by running it, not read
  from its comments. One printed line on one fire would have shown this
  before 60 runs.

  **E59 — the model started cleanly from yesterday's perimeter.**
  *Question:* (a) rebuilt each window from yesterday's observed
  perimeter and nothing else, how well does the recommended model place
  a day's new fire, beside the plain lagged ring? No arm has ever
  measured this. (b) Does lighting only the rim that moved, instead of
  the whole rim, help, as it helped the ring in E57? *Change under
  test:* `SMC_STATE_CORRECTION=fresh` (`StateCorrection::Fresh`): a
  corrected child's grid is first put back, cell for cell, to the grid
  the ensemble was built from, then seeded from the observation.
  Unit-tested: the child holds the observation on the starting grid and
  nothing else, and the step counter does not move. With it,
  `SMC_SEED_RIM=recent` is meaningful (unit-tested in E58's commit).
  `all` and `immigrants` are unchanged. *Checked by running, per the
  new rule, before the batch:* Chimney, seed 0, 8 members, a scratch
  build with one print in the seeding (scores not read, only whether
  the reports differ). Under `all` a child arrives with 50,316 burning
  or burned cells outside the observed perimeter on average, and 419
  rim cells, all newly observed. Under `fresh`: none outside, 2,215
  rim cells, of which 868 (39 %) burned since the last different
  observation. The `fresh_whole` and `fresh_recent` reports differ, and
  both differ from `all`. *Design:* the recommended configuration on the `prefire_lf2016`
  variant, seeds 0–4, all six fires: `fresh_whole` (whole rim lit: the
  model's counterpart of the plain lagged ring) and `fresh_recent`
  (only the rim that moved: its counterpart of the active ring); 60
  runs. Plus six runs of `sc_all` seed 0 to check E58's rows reproduce
  exactly on the new binary; E58's 30 `sc_all` rows are the third arm.
  Runner `exp_r8_e59.py`. *Scores:* as E58. *Prediction, written before
  the run:*
  (1) `fresh_whole` is above `sc_all` on tolerant F1 beyond two pooled
  sd on at least four of six: clearing a member's accumulated burn and
  re-lighting the true edge is worth more than what the member had
  learned in its grid.
  (2) `fresh_recent` is above `fresh_whole` beyond two pooled sd on at
  least four of six.
  (3) `fresh_recent` reaches the lagged active ring on no fire, and
  comes within 0.05 of the plain lagged barrier ring (or above it) on
  at most two: the model's area is not matched to the truth and the
  rings' is.
  (4) Cumulative IoU: `fresh_whole` is above `sc_all` beyond two sd on
  at least five of six, and below lagged persistence on all six.
  *Stop rule:* none. *What each outcome
  means:* if (1) and (2) hold, `fresh` with the recent rim is how an
  observation is loaded into the model from now on, the comparison
  with the lagged rings is at last like for like, and what is left is
  area and spread from a lit rim. If (1) fails, a clean start does not
  help: the member's own grid was carrying something useful, or a day
  of the model's spread from any rim is too round and too large to
  score. If (1) holds and (2) fails, the model's burn-out already
  leaves old flanks dead within a day and the flank information adds
  nothing to it. E53's question ("can the model place new fire from
  yesterday's perimeter?") is answered by `fresh_whole` against the
  plain lagged ring, for the first time.

- v2.9 (2026-11-17, before the E58 run; the recent-rim seeding had been
  run only on hand-built grids in its unit tests, on no fire): put
  yesterday's growth into the model (ticket DS-030).

  **E58 — re-light only the rim that moved.** *Question:* E57 found
  that a ring grown from yesterday's new fire beats the plain ring on
  every fire, and that when the model is rebuilt from an observed
  perimeter (`SMC_STATE_CORRECTION`, E40) it sets the *whole* rim
  burning. If only the part of the rim that burned since the last
  different observation is re-lit and the rest is left burnt out, does
  the model place new fire better? How close does it get to the active
  ring? *Change under test:* `WildfireDriver::seed_recent_rim`
  (`SMC_SEED_RIM=recent`); the engine hands the driver the last
  observation that differed from the current one
  (`MemberDriver::seed_from_observations`). With no earlier
  observation, or when none of the rim is new, the whole rim is lit as
  before. Off by default; with it off every run is as before. *Design:*
  the recommended configuration (Bernoulli, 32 members, β 10, σ 0.2,
  immigrants 0.2, containment only) with `SMC_STATE_CORRECTION=all` on
  the `prefire_lf2016` variant, seeds 0–4, all six fires, two arms:
  `sc_all` (whole rim; E53's arm, now on the pre-fire map) and
  `sc_recent`. 60 runs, one batch, 2 workers. Runner `exp_r8_e58.py`.
  *Scores:* pooled tolerant F1 on new fire (primary) and growth IoU,
  beside the lagged Circle and E57's lagged barrier ring and lagged
  active ring; cumulative consensus IoU; |ln area ratio|. *Noise
  floor:* the two arms' own five-seed sd, pooled; a difference counts
  beyond two. *Prediction, written before the run:*
  (1) `sc_recent` is above `sc_all` on tolerant F1 beyond two pooled sd
  on at least four of six fires.
  (2) It reaches the lagged active ring on no fire, and comes within
  0.05 of the plain lagged barrier ring (or above it) on at most two:
  the model's area is not matched, and what it grows from a lit rim in
  a day is still a round bulge.
  (3) On cumulative IoU `sc_recent` is below `sc_all` beyond two sd on
  no fire.
  (4) |ln area ratio| is worse (higher beyond two sd) on at most two
  fires: fewer burning cells after each rebuild, but the filter's own
  p0 can make up for it.
  *Stop rule:* none. *What each outcome means:* if (1) holds, the
  recent rim becomes how an observed perimeter is loaded into the
  model, and the remaining gap to the active ring is the model's own
  spread and area, which is where the work goes next. If (1) fails,
  what the model is told at the rebuild is not the limit: a day of its
  spread (50 steps in every direction from every burning cell) erases
  which flank was alive, and the question moves to the kernel and the
  burn duration. Either way the free-running forecast (no rebuild) is
  untouched by this experiment; it is the next one's subject.

- v2.8 (2026-11-17, before the E57 run; the active-perimeter rungs had
  been run only on a hand-built grid in their unit test, and the
  direction count on nothing): yesterday's growth as a "where" input
  (ticket DS-029).

  **E57 — does what the fire did yesterday say where it goes today?**
  *Question:* slope, fuel, Rothermel rates and hourly weather have all
  failed the gate (E54–E56). Every one of those rungs lets the whole of
  yesterday's perimeter spread. Real fires grow from the part that is
  still active. Does a ring that starts from where the fire last grew
  beat the plain ring? And, counted directly with no forecaster: does a
  day's growth go the way the previous day's went, the way the wind
  blew, or uphill? *Design, part 1 (deterministic, `nulls` mode):*
  three rungs added to the ladder (`ladder.rs`, `grow_active`), on the
  `prefire_lf2016` variant. Each is the `barrier` rung except that every
  cell of the previous mask starts late by alpha times its chamfer
  distance, through the burn, to the cells that burned in the previous
  window (the last window that had growth; the ignition for the first):
  `active_half` (alpha 0.5), `active` (alpha 1: new fire is taken
  nearest-first from yesterday's new fire), `active_3` (alpha 3). Alpha
  0 is the `barrier` rung exactly (unit-tested). The three alphas are
  fixed here and are not tuned. Two forms: lagged (the previous window's
  *observed* growth; the gate) and from the ignition (the rung's own
  growth, clock restarted each window). The rungs read no fuel map, no
  terrain and no weather; only barriers and past perimeters. All six
  fires; Chimney counts here in the text but is kept out of the
  five-fire gate count as in E55 and E56, so the gate is the same one.
  Runner `exp_r8_e57.py`, hourly rungs switched off, with the same
  check that E55's rungs reproduce exactly. *Gate:* v2.7's (lagged
  tolerant F1 more than 0.05 above the lagged `barrier` on at least
  three of five, below on none); growth IoU beside it, bar 0.02.
  *Design, part 2 (a count, no forecaster, no gate):* for every window
  with at least 200 new cells: the net direction of growth (mean vector
  from the nearest previous-perimeter cell to each new cell) and its
  cosine with (a) the previous window's growth direction, (b) the HRRR
  day vector-mean wind, (c) the HRRR wind at the windiest hour, (d) the
  ERA5 day wind; the share of new cells whose nearest perimeter cell
  burned in the window before, beside the same share for an equal-area
  ring; the share of new cells higher than their nearest perimeter
  cell, beside the ring's. This part reads the truth and is
  descriptive: it says what any forecaster of that kind could hope
  for. *Prediction, written before either part was run:*
  (1) `active` passes the gate.
  (2) More is not better without limit: `active_3` is above `active` by
  more than 0.02 tolerant F1 on at most one fire, and `active_half`
  lies between `barrier` and `active` on at least four of six.
  (3) From the ignition `active` is below `barrier` on at least three
  of six: fed its own growth it commits to its own mistakes.
  (4) New fire starts from yesterday's new fire: the pooled share is at
  least 1.5 times the ring's on at least five of six fires.
  (5) Growth direction persists: weighted mean cosine with the previous
  window's direction above +0.3 on at least four of six.
  (6) Growth does not follow the wind at day scale: weighted mean
  cosine with the HRRR day wind below +0.3 on at least four of six, and
  the same for the windiest hour.
  (7) Growth is not steered uphill: the uphill share is within five
  points of the ring's on at least four of six.
  *Stop rule:* none. *What each outcome means:* if (1) holds, this is
  the first "where" input to pass, and it is one the model's own state
  already carries (burning against burnt-out cells). The next question
  is then why the ensemble does not use it (E53's re-seeded arm stayed
  far under the lagged Circle), starting with how observed perimeters
  are turned back into burning cells; and the lagged `active` ring
  joins the nulls as the floor for new-fire placement. If (1) fails
  while (4) and (5) hold, the information is there but nearest-first
  from it is the wrong way to use it. If (4) and (5) fail too, a day's
  growth is close to unpredictable from perimeters alone at this
  resolution, and the right next step is to measure the ceiling, not to
  add inputs. If (6) fails (growth does follow the wind), E56's rungs
  failed on the spread model, not on the input.

- v2.7 (2026-11-17, before the E56 run; the hourly rungs had been run
  only on hand-built grids in their unit tests and, for timing alone,
  once on Chimney with the scores unread): hourly weather on the ladder
  (ticket DS-010).

  **Change of gate, made before this run and for this reason.** E55's
  gate was pooled growth IoU, cell for cell. The truth is a 375 m
  product on a 30 m grid, and E53 and E55 both showed the tolerant F1
  (new fire within 375 m) moving where the exact-cell score did not
  (Buck, Brattain, Chimney). From E56 the gate for a "where" input is
  the tolerant F1 in lagged form; growth IoU is reported beside it with
  E55's bar. *Bar:* a rung beats the lagged `barrier` on a fire when
  its pooled tolerant F1 is higher by more than 0.05 (the lagged
  `barrier` scores 0.56–0.81, so 0.05 is the same relative size as
  0.02 on a growth IoU of 0.17–0.28). An input passes when it beats
  the lagged `barrier` on at least three of the five pre-fire fires and
  falls below it by more than 0.05 on none. For the record, under this
  gate E55's `ros` rung passes on one fire (Buck, +0.105), `ros_slope`
  on one (Buck), so E55's verdict is unchanged by it.

  **E56 — does weather by the hour say where fire goes?** *Question:*
  E54 and E55 gave every wind rung one ERA5 wind per day, 0.1–3 m/s, a
  vector mean in which the afternoon wind and the night wind cancel.
  With 3 km HRRR analyses every hour (wind, gust, and the fuel moisture
  that follows from temperature and humidity), does a forecaster handed
  yesterday's perimeter and today's area place new fire better than a
  plain ring? And what does each step buy: the new source, the hour-by-
  hour resolution, moisture, gusts, a wind per cell? *Inputs:*
  `weather.json` per fire (`fetch_weather.py`, FORMATS.md), inspected
  before the run (table below; section 2.1). *Design (deterministic,
  `nulls` mode, no ensemble):* seven rungs added to the ladder
  (`cella_lib/examples/wildfire_smc/hourly.rs`), on the
  `prefire_lf2016` variant, each matched to the observed area every
  window: `hday` (the E41 ellipse for the window's vector-mean HRRR
  wind: the existing `wind` rung on the new source), `hwind` (the E41
  ellipse hour by hour), `ros_hday` (Rothermel fuel, slope and the
  window's vector-mean HRRR wind: `ros` on the new source), `ros_h`
  (Rothermel with each hour's wind), `ros_hm` (and each hour's dead
  fuel moisture), `ros_hm_gust` (the hour's gust as its wind speed),
  `ros_hm_cell` (wind interpolated to the cell from the 3 km grid). The
  grid-wide wind is the direction of the vector mean over the fire's
  grid and the mean of the cell speeds. Live fuel moisture and the
  fixed-moisture rungs use D2L2, as E55. Because the rate changes on
  the hour, a step's travel time depends on when it starts; the search
  integrates across the hour boundaries and stays exact. All rates in a
  window are multiplied by the one number at which the observed area is
  reached at the window's end. Two forms: `ignition` (from the rung's
  own previous mask; the clock restarts each window, as in v2.4) and
  `lagged`; there is no one-clock form, because the scaling is per
  window. All six fires; Chimney reported, not counted. Runner
  `exp_r8_e56.py`, which first checks that every rung E55 ran is
  reproduced to the last digit. *Scores:* lagged pooled tolerant F1
  (gate) and growth IoU; mean cumulative IoU from the ignition against
  the `barrier` rung in the same form. *Known limits, stated before
  the run:* the daily masks are stamped at 00:00 UTC but the satellite
  passes they come from are not; one temperature and humidity for the
  whole grid; no sun correction on fuel moisture; no live fuel moisture
  data; 3 km winds in terrain that channels wind at 300 m.

  *Weather inspection, done before the run (section 2.1).* Direction:
  HRRR's wind components lie along its Lambert grid, 14° off true north
  here; they are turned to this grid's axes using each projection's own
  direction of north (`fetch_weather.py`). Checked against the nearest
  ISD station at the station's own position, hours with 3 m/s or more
  (`--station-check`): HRRR minus station direction, circular mean,
  Bear +9°, Brattain +13°, Buck −11°, Chimney −31°, Ferguson −12°, Pier
  +4° (mean absolute 16–43°; stations are valley airports 34–72 km
  from the fires). A sign slip in the turn would put the same 28° on
  every fire; the signs are mixed and the mean is −5°. Units m/s at
  10 m; analyses on the hour, no averaging in time. Hours with no
  analysis in the archive use the shortest forecast valid at that hour:
  Bear 0, Brattain 0, Buck 22, Chimney 111, Ferguson 39, Pier 36; none
  interpolated. Per-window table: `fetch_weather.py --table`. Medians
  over each fire's windows:

  | Fire | ERA5 wind, m/s | HRRR day vector mean | HRRR mean hourly speed | HRRR hourly max (largest) | Direction, ERA5 against HRRR day mean: median gap, share over 45° | Humidity, day's min to max | 1-hour fuel moisture, min to max |
  |---|---|---|---|---|---|---|---|
  | Bear | 0.6 | 1.1 | 2.5 | 4.4 (9.6) | 34°, 36 % | 17–49 % | 3.9–8.9 % |
  | Brattain | 2.0 | 2.5 | 3.0 | 5.3 (9.5) | 12°, 19 % | 10–40 % | 2.7–7.8 % |
  | Buck | 1.2 | 2.2 | 2.8 | 4.8 (10.0) | 26°, 21 % | 22–57 % | 4.9–10.3 % |
  | Chimney | 1.5 | 2.3 | 2.8 | 5.7 (6.7) | 8°, 0 % | 32–74 % | 6.5–13.2 % |
  | Ferguson | 0.4 | 0.7 | 3.0 | 4.6 (5.6) | 49°, 52 % | 18–35 % | 3.8–6.7 % |
  | Pier | 0.5 | 1.0 | 2.7 | 4.7 (6.5) | 64°, 63 % | 30–56 % | 5.9–10.2 % |

  The day's vector mean is a third of the mean hourly speed on Ferguson
  and Pier: most of their wind cancels over a day. The afternoon peak
  is 4–6 m/s on every fire, which the standard length-to-breadth
  relation turns into 1.3–1.8, against 1.0–1.2 for the daily winds. On
  Ferguson and Pier the two sources disagree on the day's direction by
  more than 45° on more than half the windows; E54's +0.13 for the
  ERA5 wind rung on Ferguson is therefore not a result about "wind" in
  general.

  *Prediction, written before the run, after the inspection:*
  (1) No hourly rung passes the gate. The best one beats the lagged
  `barrier` by more than 0.05 tolerant F1 on at most two of the five
  pre-fire fires.
  (2) The source alone changes little: `hday` is within 0.03 tolerant
  F1 of `wind`, and `ros_hday` of `ros`, on at least four of six fires
  each. On Ferguson `hday` is below `wind` (ERA5's direction was the
  one that helped).
  (3) Hour by hour is better than the day's mean: `ros_h` is above
  `ros_hday` by more than 0.01 tolerant F1 on at least three of six
  fires and below it by more than 0.01 on at most one.
  (4) Hourly dead fuel moisture does almost nothing to placement:
  `ros_hm` is within 0.02 of `ros_h` on at least five of six.
  (5) Gusts overdo it: `ros_hm_gust` is below `ros_hm` by more than
  0.01 on at least three of six.
  (6) A wind per cell from a 3 km grid adds little: `ros_hm_cell` is
  within 0.02 of `ros_hm` on at least five of six.
  (7) From the ignition, `ros_hm` is still below `barrier` on Bear and
  on Pier: the slope and crown problems are not weather problems.
  *Stop rule:* none. *What each outcome means:* if (1) holds, surface
  spread physics with the best free weather still does not place fire
  at day scale from yesterday's perimeter, and the remaining candidates
  for "where" are crown fire (DS-013; first written here as DS-017 in
  error), spotting, and the observation timing itself; wind stays out of the model's kernel. If a rung passes
  the gate, that rung's inputs go into the model next (DS-010's
  `SMC_WIND_SOURCE=hrrr`), and E33 is rerun on them. If (3) fails, the
  hours are not the problem with the daily wind. If (2) fails on more
  than Ferguson, earlier wind conclusions (E41, E44–E46, E54) were
  about ERA5, not about wind.

- v2.6 (2026-11-17, before the E55 run; the spread-rate code had been
  run only against BehavePlus's published test values and hand-built
  grids, on no fire): physical spread rates on the ladder (ticket
  DS-012).

  **Rule carried from E54.** A new "where" input goes on the ladder
  before it goes into the model. It is built into the kernel only if,
  given yesterday's observed perimeter, it places new fire better than
  the plain barrier ring.

  **E55 — do Rothermel spread rates per fuel model say where fire
  goes?** *Question:* E52 and E54 found six fuel classes with guessed
  factors carry nothing, and the model's slope table hurts. Do the
  standard physical rates — Rothermel's surface spread model on all 40
  Scott and Burgan fuel models, with slope and wind combined as vectors
  and the fire ellipse giving flank and backing rates — do better, on
  the same pre-fire map and the same daily wind? *Design (deterministic,
  `nulls` mode, no ensemble):* five rungs added to E54's ladder, each
  matched to the observed area every window, in the three forms of
  v2.5 (`ignition`, `lagged`, `continuous`), read from the
  `prefire_lf2016` variant's new `layers.json` (fuel model code, canopy
  cover, height and base height per cell; FORMATS.md):
  `ros_fuel` (each cell's no-wind, no-slope rate; fuel contrast alone),
  `ros_slope` (fuel and slope), `ros_wind` (fuel and wind), `ros` (fuel,
  slope and wind), and `ros_onefuel` (slope and wind with every
  burnable cell given the fire's commonest fuel model: the physics
  without the fuel map). Spread rates from
  `cella_lib/src/wildfire/rothermel.rs`. Slope and upslope direction
  from the elevation layer by central differences. Wind: the window's
  ERA5 10 m wind, divided by 1.15 to the 20 ft height, times
  BehavePlus's wind adjustment factor for the cell's fuel depth and
  canopy. Fuel moisture is not yet an input (DS-010): one fixed
  scenario for every cell and day, Scott and Burgan's D2L2 (dead 6, 7,
  8 %; live 60, 90 %); the whole ladder is repeated on D1L1 (3, 4, 5 %;
  30, 60 %) as a sensitivity run. All six fires; Chimney reported, not
  counted (no pre-fire map). Runner `exp_r8_e55.py`. *Scores:* as E54.
  Compared with E54's `barrier` rung in the same form. *Tie bar:* as
  E54. *Prediction, written before the run:*
  (1) `ros_fuel` from the ignition is below `barrier` on at least three
  of the five pre-fire fires. Surface rates differ by ten times or more
  between grass and timber litter, and these fires made their big runs
  through timber, where the surface model says fire is slowest.
  (2) `ros_slope` from the ignition is still below `barrier` on at
  least two of Bear, Buck and Pier: Rothermel's slope factor at 15–30°
  is about as strong as the model's table.
  (3) `ros_wind` ties `ros_fuel` on at least four of six: a daily-mean
  wind of about 1 m/s, reduced to midflame height, is too weak to
  matter. Ferguson's +0.13 from E54's wind rung is not reproduced
  (`ros_wind` − `ros_fuel` below +0.05 there).
  (4) `ros_onefuel` is above `ros` from the ignition on at least three
  of five: the fuel map costs more than it gives.
  (5) In lagged form, no `ros` rung beats the lagged `barrier` on
  pooled growth IoU by more than 0.02 on more than one fire.
  (6) On D1L1 at least four fifths of the rung-by-fire verdicts
  (above, tie, below `barrier`) are unchanged.
  *Stop rule:* none. *What each outcome means:* if (5) holds, surface
  spread rates on LANDFIRE fuels with one wind a day do not place fire
  at day scale. The kernel work in DS-012 (rates in the arrival rule,
  wider stencils) waits, and the next test on this ladder is weather:
  hourly wind and real fuel moisture (DS-010), then crown fire. If any
  `ros` rung beats the lagged `barrier` by more than 0.02 on three or
  more of the five pre-fire fires, physical rates carry usable signal
  and DS-012's kernel work goes ahead with that rung's terms. If (1)
  fails and `ros_fuel` ties or beats `barrier`, the fuel map is worth
  keeping at full detail even if the rest is not.

- v2.5 (2026-11-17, after E54's ladder stage, while its ensemble stage
  was running): a post-hoc form is added to the ladder, and disclosed as
  such. v2.4 says the `barrier` rung grown from the ignition is "equal to
  the barrier-obeying Circle". On the fires it is not quite: 0.639
  against 0.653 on Buck, 0.555 against 0.561 on Pier, within 0.002 on
  the other four. The cause is in the construction, not the inputs: the
  from-ignition form grows from its own previous mask window by window,
  so the travel-time clock restarts at every window and progress across
  any step slower than one window's advance is thrown away. That
  penalises slow directions (downhill, upwind, poor fuel) more than the
  rates say. The pre-registered form and its predictions stand as run.
  Added beside it, in the same report: a `continuous` form, one search
  from the ignition that pauses at each window's area and resumes
  (`ladder::Front`). In that form the `barrier` rung is the
  barrier-obeying Circle cell for cell (unit-tested; and 0.6529, 0.5411,
  0.5608 on Buck, Bear, Pier, equal to the nulls' own figure). Run as
  `exp_r8_e54.py --stage ladder_posthoc` into its own file; the stage
  checks that the two pre-registered forms reproduce the first run
  exactly. No prediction is attached. It is reported so that a rung's
  verdict can be seen not to depend on the restart: a verdict that
  differs between the two forms is called undetermined.

- v2.4 (2026-11-17, before the E54 run; the ladder code had been run
  only on hand-built grids in its unit tests, on no fire): the
  area-matched physics ladder (ticket DS-008).

  **E54 — which input carries "where"?** *Question:* handed the observed
  area as the Circle is, does each of the model's own spread terms —
  barriers, slope, fuel, wind — move a forecaster toward the truth or
  away from it? And handed the observed area, does the ensemble itself
  beat the Circle? *Design, part 1 (deterministic, `nulls` mode, no
  ensemble):* six rungs, each a shortest-travel-time forecaster matched
  to the observed area every window (`cella_lib/examples/wildfire_smc/
  ladder.rs`): `barrier` (rate 1, never onto an unburnable cell; equal
  to the barrier-obeying Circle), `slope` (× exp(slope_a · slope angle),
  the model's slope table), `fuel` (× the neighbour's `veg_factor`),
  `slope_fuel`, `wind` (× the E41 rear-focus ellipse for the window's
  ERA5 wind) and `all`. Each rung in two forms: grown from the ignition,
  and lagged (re-seeded each window from the previous observed mask).
  All six fires, on both fuel maps (committed LANDFIRE 2022 and the
  `prefire_lf2016` variant). Scores: mean cumulative IoU; pooled growth
  IoU and tolerant F1 (section 3 item 5). *Design, part 2 (ensemble):*
  the recommended configuration, seeds 0–4, all six fires, on the
  committed scenarios (`e33`) and on `prefire_lf2016` (`prefire`), 60
  runs, one batch; each report now carries `area_matched_iou`: the
  consensus probability map trimmed or padded to the observed area
  (`ladder::area_matched`). Runner `exp_r8_e54.py`. *Dropped on purpose:*
  the ticket also names Arm B; it was rejected in Round 7 and costs
  about ten hours at its 4× clock, so it is not run here. *Tie bar:*
  the ladder is deterministic; two rungs tie when they differ by less
  than the fire's E33 sd or 0.010, whichever is larger. *Prediction,
  written before the run:*
  (1) `fuel` ties `barrier` from the ignition on at least four of six
  fires, on both maps (as E51 found inside the ensemble).
  (2) `slope` from the ignition is *below* `barrier` on at least three
  of six: the model's slope term (ten times faster up a 30° slope, ten
  times slower down it) over-channels. In lagged form, on pooled growth
  IoU, `slope` beats `barrier` on at least three fires: fire does run
  uphill over a day.
  (3) `wind` from the ignition repeats E41's signs: above `barrier` on
  Ferguson and Brattain, below on Bear and Chimney.
  (4) `all` beats the best single rung on at most two fires.
  (5) In lagged form no rung beats the lagged `barrier` on pooled growth
  IoU by more than 0.02 on more than two fires: none of these inputs,
  as the model encodes them, says where tomorrow's fire goes given
  today's perimeter.
  (6) The area-matched consensus scores above the free-running consensus
  on all six fires, by 0.02 or more on at least three, and is still
  below the Circle on at least four of the five fires where the model
  loses to it. *Stop rule:* none. *What each outcome means:* a rung
  below the rung it is built from carries negative information as
  encoded, and that encoding is fixed before any more ensemble work. If
  (6) holds, the gap to the Circle is shape, not timing, and no change
  to the filter, the containment operator or the clock can close it. If
  the area-matched consensus reaches the Circle on three or more of
  those five, the gap is "how much, when", and growth-day prediction
  (DS-014) and containment (DS-016) come before spread physics. If (5)
  fails for a rung on three or more fires, that input carries usable
  "where" signal and is the first to build on.

- v2.3 (2026-11-17): published results are reported beside ours
  (section 4, "Published results beside ours"; registry
  `validation/external_benchmarks.json`; ticket DS-021). The external-bar
  sentence in section 4 is corrected against the neural-CA paper's full
  text and code. No experiment is pre-registered by this version.

- v2.2 (2026-11-17, before the E53 run): growth scores (section 3, item
  5; ticket DS-009). Cumulative IoU is mostly land that burned days ago,
  which is why "yesterday's map" beats every forecast on it (E40), and it
  treats a 375 m satellite mask as exact. From this version every
  `open`/`assim`/`evolve`/`nulls` report carries a `growth` block; no
  earlier field changes value (checked on Bear seed 0, `nulls` and
  `assim`, against reports from the previous binary).

  **E53 — growth scores for the recommended configuration.** *Question:*
  judged only on where the new fire goes, how does the recommended
  ensemble compare with the Circle (same information: the ignition, plus
  the true area) and, once it is re-seeded from yesterday's observed
  perimeter, with the lagged Circle (same information: yesterday's
  perimeter, plus the true area)? *Design:* forecast — recommended
  configuration, seeds 0–4, all six fires, committed scenarios, two
  arms: `base` (as E33) and `sc_all` (`SMC_STATE_CORRECTION=all`: every
  resampled member rebuilt from the observed perimeter, E40b). 60 runs,
  one batch, after E52's. Runner `exp_r8_e53.py`. The committed 2022
  fuel map is used so `base` is E33 itself with the new scores added;
  E52's reports carry the same block on pre-fire fuels. *Score family:*
  pooled growth IoU, pooled space-tolerant F1, pooled time-tolerant
  recall, mean |ln area ratio|; cumulative consensus IoU beside them.
  *Noise floor:* each arm's own five-seed sd. *Disclosure:* one run had
  been looked at before this was written, while checking the code (Bear,
  seed 0, `base`: pooled growth IoU 0.041 consensus, 0.064 Circle, 0.278
  lagged Circle). *Prediction:* (1) `base` consensus is below the lagged
  Circle on pooled growth IoU and tolerant F1 on all six fires, by more
  than half. (2) `base` consensus is below the Circle on pooled growth
  IoU on at least four of six. (3) `sc_all` lifts consensus growth IoU
  over `base` beyond 2 sd on at least four fires, and still does not
  reach the lagged Circle on any. (4) On mean |ln area ratio| the
  ensemble is worse than 0.2 on at least four fires: its area error is
  not small. *Stop rule:* none. *What each outcome means:* if (1) and
  (3) hold, the model has no demonstrated skill at placing new fire even
  when told yesterday's perimeter, the "where" inputs are the gap, and
  the work goes to the input ladder and spread-rate tickets (DS-008,
  DS-010, DS-012) before any filter redesign. If `sc_all` reaches or
  beats the lagged Circle on tolerant F1 on two or more fires, the
  model does add placement skill once seeded, and active-front
  assimilation (DS-015) moves ahead of the physics work. From E53 on,
  every results table reports pooled growth IoU and tolerant F1 beside
  cumulative IoU, with the lagged Circle as the floor.

- v2.1 (2026-11-17, before the E52 run; E51's batch was still running
  and none of its `uniform` rows had been read): pre-fire fuels.

  **New process rule (section 8, rule 7).** An input mapped after the
  event it is used to predict is not a valid input. Found in E50: the
  six-fire pack's fuel, canopy and vegetation layers are LANDFIRE 2022.

  **Pre-fire fuel layers.** `validation/scripts/fetch_landfire.py` pulls
  LANDFIRE 2016 Remap (version 2.0.0: fuel model, canopy cover, height,
  base height, bulk density, vegetation type, fuel disturbance) and
  LANDFIRE's yearly disturbance maps for 2015–2020 from LANDFIRE's open
  Web Coverage Service onto each fire's grid. Grid placement is recovered
  from terrain only (LANDFIRE's 2020 elevation against the pack's own, at
  nine half-cell offsets; elevation RMSE 0.9–5.2 m at the chosen offset),
  never from a fire mask. `make_fuel_variants.py prefire_lf2016` builds
  the scenario variant: fuel class per cell from the 2016 map, same six
  classes and first-guess factors, everything else unchanged. Checked
  before any model run (E50 re-run with `--fuel lf2016`): the step in
  fuel-family share at the final perimeter that marked the scar in the
  2022 map is gone on Bear, Brattain, Buck, Ferguson and Pier (Ferguson
  timber understory 40 % just inside against 36 % just outside; it was
  15 % against 47 %). **Chimney 2016 is the exception:** LANDFIRE 2016
  includes 2016 disturbances, its fuel-disturbance layer is set on 98 %
  of Chimney's final perimeter, and LANDFIRE no longer distributes any
  earlier fuel map (checked: Web Coverage Service, full-extent
  downloads, product service, ScienceBase archive). Chimney has no
  pre-fire fuel map; it is run and reported on the 2016 map but counted
  in no pre-fire conclusion. LANDFIRE's disturbance map for each fire's
  own year covers 100 % of the pack's final perimeter on all six fires
  and 5–7 % of the 2 km ring outside it on five (75 % on Bear, whose
  mapped area is part of a larger fire).

  **E52 — the recommended configuration on pre-fire fuels.** *Question:*
  with fuels as mapped before the fire, do the six fuel classes and
  their first-guess factors tell the model anything about where the
  fire goes? *Design:* forecast — recommended configuration, seeds 0–4,
  all six fires, one arm (`prefire`, the `prefire_lf2016` variant), 30
  runs, one batch, after E51's batch has finished. Runner
  `exp_r8_e52.py`. *Score family:* as E51. *Noise floor:* E51's `lf2022`
  five-seed sd per fire. *Compared with:* E51's `lf2022` arm and E51's
  `uniform` arm. *Prediction, written before the run:* the guessed
  factors carry little either way. `prefire` is within 2 sd of `uniform`
  on at least four of the five pre-fire fires. Against `lf2022` it
  follows which way each map leans (mean factor inside the final
  perimeter against the 2 km ring: 2022 map / 2016 map): Bear (0.591 vs
  0.690 / 0.756 vs 0.732, the lean reverses in the footprint's favour)
  gains beyond 1 sd; Pier (0.927 vs 0.876 / 0.727 vs 0.830, the lean
  reverses against the footprint) loses beyond 1 sd; Ferguson (0.797 vs
  0.839 / 0.707 vs 0.753) and Brattain (0.936 vs 0.951 / 0.930 vs
  0.956) tie; Buck (0.698 vs 0.676 / 0.752 vs 0.703) ties or gains.
  `prefire` beats the Circle on no fire where `lf2022` did not. *Stop
  rule:* none. *What each outcome means:* whatever the scores, the
  pre-fire map is the Round 8 working input for the five fires that have
  one, because the 2022 map is not a valid input (rule 7); the committed
  2022 scenarios stay only so earlier numbers can be reproduced. If
  `prefire` is within 2 sd of `uniform` on four or five fires, six
  classes with guessed factors are not a "where" signal at any vintage,
  and the test of whether fuel can carry one moves to per-fuel-code
  spread rates with moisture (DS-012), built on the 2016 map. If
  `prefire` beats `uniform` beyond 2 sd on three or more fires, the
  classes carry signal once the scar is removed, and the factors are
  worth calibrating. If the per-fire direction does not follow the lean
  of the maps as predicted, the "lean" reading of E50's inside/ring
  factors is wrong and is dropped.

- v2.0 (2026-11-17, before the E51 run): Round 8 opens. Two things are
  recorded here.

  **E50, not pre-registered.** The unburnable-cell audit
  (`54-e50-unburnable-cells.md`, ticket DS-007) ran before this entry
  was written. Its question and its first five measures were fixed in
  the ticket beforehand; its sixth (the fuel map's vintage) is post-hoc.
  It ran no model. It adds one null to `nulls` mode, the
  **barrier-obeying Circle** (`radial_barrier_iou`): the Circle, made to
  stay on cells the model can burn. From this version on it is reported
  beside the plain Circle wherever `nulls` mode is run; the plain Circle
  stays the headline null so earlier rounds remain comparable.

  **Round 8 runner.** `validation/scripts/experiments/r8_common.py`:
  Round 7's shared-machine and provenance rules unchanged (2 workers,
  `nice -n 10`, load gate at 8, refusal to run a dirty or stale binary,
  the same mean/sd summariser and "tie" / "beyond 1 sd" / "**beyond 2
  sd**" wording), plus a scenario directory per job, because Round 8
  changes inputs and not only `SMC_*` knobs. Input variants are built by
  `validation/scripts/make_fuel_variants.py` into
  `validation/data/scenario_variants/` and never replace the committed
  scenarios. Honest-validation rules as in v1.9: all six fires, nothing
  chosen per fire, Ferguson and Pier holdout, five-seed mean and sd,
  never the best seed, every prediction written before its run.

  **E51 — the uniform-fuel control.** *Question:* E50 found the
  dataset's fuel layers are LANDFIRE 2022, mapped after all six fires,
  with the burn scars visible in them. What is that map's spatial
  pattern worth to the recommended configuration? *Design:* forecast —
  the recommended configuration (Bernoulli, 32 members, beta 10, sigma
  0.2, immigrants 0.2, containment only), seeds 0–4, all six fires, two
  arms: `lf2022` (the committed scenarios) and `uniform` (the
  `uniform_fuel` variant: every fuel class given that fire's
  burnable-cell mean `veg_factor`, so a given `p0` means the same
  average ignition probability and only the pattern is removed;
  unburnable cells, ignition, terrain, wind and truth unchanged). 60
  runs, one batch. Runner `exp_r8_e51.py`. *Score family:*
  one-window-ahead mean consensus IoU, as E33. *Noise floor:* this
  batch's own `lf2022` five-seed sd per fire. *Reproduction clause
  (process rule 1; the dataset was re-fetched on 2026-11-17):* the
  `lf2022` arm must land within 2 E33-sd of the documented E33 mean on
  every fire (Bear 0.479 ± 0.015, Brattain 0.416 ± 0.004, Buck 0.590 ±
  0.039, Chimney 0.434 ± 0.012, Ferguson 0.344 ± 0.007, Pier 0.535 ±
  0.003); if not, the `uniform` arm is not read until the difference is
  explained. *Prediction, written before the run:* the fuel map's
  pattern is worth little. `uniform` ties `lf2022` (within 1 sd) on at
  least four of six fires and loses beyond 2 sd on none. Where E50
  measured a lower mean factor inside the final perimeter than in the
  ring around it, removing the pattern should help if anything: Bear
  (0.591 inside against 0.690) gains beyond 1 sd; Ferguson (0.797
  against 0.839) and Chimney (0.885 against 0.915) tie or gain. Where
  the map favours the footprint, Pier (0.927 against 0.876) and Buck
  (0.698 against 0.676), `uniform` ties or loses, by less than 2 sd.
  Brattain (0.936 against 0.951) ties. *Stop rule:* none. *What each
  outcome means:* if `uniform` ties or beats `lf2022` on five or six
  fires, the fuel map has contributed no "where" skill in any round, and
  every conclusion that leaned on fuel class is flagged for re-test on
  pre-fire fuels. If `uniform` loses beyond 2 sd on three or more fires,
  the map carries signal, and the pre-fire run (same ticket) decides
  whether that signal is vegetation or the leaked scar. Anything between
  is reported per fire against E50's inside/ring factors, with no
  mechanism claimed from six points.

- v1.9 (2026-09-23, before the E48 run): this section pre-registers six
  experiments, E44–E49, that ask one question — does the E30b Arm B
  configuration (arrival kernel, rear-focus wind law, 4× clock, the
  widened `arrival_x4` prior, a learned per-member `wind_rot_deg` gene
  at ±90°) deserve to replace the Bernoulli recommendation, and why does
  it work? Arm B is validated so far only as a one-seed pilot (E30b);
  none of it is a production default yet. Shared-machine rules bind
  every one of these batches: 2 workers max, `nice -n 10`, one batch at
  a time, `uptime` checked before launch (wait and re-check every 10
  minutes above a 1-minute load of 8), load reported at launch and
  finish; gate/reset/state-correction stay off; every report carries
  `binary_git`/`binary_built_utc` and the runner refuses to start a
  batch on a dirty or stale binary. Runner: `validation/scripts/
  experiments/r7_common.py` (the `ARM_B` preset, the shared `run`/
  `run_all`, the binary_git and load gates, and the per-fire mean/sd
  summariser with the delta-in-sd verdict column worded exactly as
  `48-e30b-uncapped-clock-direction-gene-pilot.md`'s tables: "tie" /
  "beyond 1 sd (gain|loss)" / "**beyond 2 sd (gain|loss)**", tie = within
  1 sd, beyond 2 sd = the bar for a claimed gain or loss) plus one
  `exp_r7_e44.py` … `exp_r7_e49.py` per experiment. **Noise floor for all
  six:** the E33 five-seed sd (Bear 0.015, Brattain 0.004, Buck 0.039,
  Chimney 0.012, Ferguson 0.007, Pier 0.003) until E44 produces Arm B's
  own five-seed sd, from which point every arrival-kernel arm (E45, E46,
  E47, E49) is judged against Arm B's own sd instead. Honest-validation
  rules apply throughout: all six fires, nothing chosen per fire;
  Ferguson and Pier holdout; every report carries persistence, Circle,
  Ellipse and lagged nulls; five-seed (or fewer, where pre-registered
  below) mean and sd reported, never the best seed; every prediction
  below is written before its run and checked clause by clause after.

  **E44 — five-seed E30b Arm B and E37b at the 4× clock (the promotion
  test).** *Question:* does the full, multi-seed Arm B configuration
  beat E33, and does it reach shapes E37/E37b's illumination said were
  previously unreachable? *Design:* forecast — `ARM_B` preset, seeds
  0–4, six fires, `assim` mode, 30 runs at 2 workers (≈10 h, one batch,
  nothing else launched alongside it); plus E37b re-run at the 4× clock
  — `map` mode (MAP-Elites illumination, 960 evaluations per fire:
  `SMC_GENERATIONS=30` × `SMC_POP=32`, identical to E37/E37b), Arm B
  preset, six fires, one batch, run only after the forecast batch.
  *Arms:* Arm B only (no Arm A re-run — E30b already scored it). *Seeds:*
  0–4 (forecast); illumination has no seed axis. *Fires:* all six.
  *Score family:* one-window-ahead consensus IoU (forecast); reachable-
  wedge coverage over growth × elongation (illumination). *Noise floor:*
  E33 five-seed sd (above). *Prediction, written before the run:*
  five-seed mean beats E33 beyond 2 sd on Brattain, Chimney, Ferguson;
  ties Bear and Pier; Buck within its own sd. *Stop rule:* if the
  five-seed mean loses to E33 beyond 1 sd on any fire, Arm B is not
  promoted — E45 and E46 still run (they explain the pilot regardless of
  whether it is promoted), E47 does not run. Runner: `exp_r7_e44.py` →
  `exp44_arm_b_5seed.json` (forecast), `exp44_e37b_4x_illuminate.json`
  (illumination). Write-up: `validation/experiments/
  50-e44-full-e30b-arm-b.md`.

  **E45 — mechanism ablations on the `wind_rot_deg` gene.** *Question:*
  does the gene work because per-member angular diversity helps the
  ensemble fit each day's actual wind, or because the filter learns one
  correct bearing? *Design:* two arms, same seeds as E44. Arm B-σ0: Arm
  B preset with `SMC_WIND_ROT_SIGMA=0` — mutation sigma 0 on
  `wind_rot_deg`, so each member keeps its birth rotation (diversity,
  no learning); `SMC_WIND_ROT_SIGMA` is a new knob (default = current
  behaviour) if the gene spec cannot already take a per-gene sigma. Arm
  B-20: Arm B preset with `SMC_WIND_ROT_GENE=20` (±20° instead of ±90° —
  learned-correction-only test). *Seeds (both branches pre-registered;
  E44's own result selects one):* seeds 0–4 **if** E44's Arm B five-seed
  sd is ≤ the E33 sd on ≥ 4 fires; **otherwise** seeds 0–2, and the
  write-up must say which branch applied. *Fires:* all six, 2 workers,
  one arm per batch. *Score family:* one-window-ahead consensus IoU,
  plus the per-window posterior spread (IQR) of `wind_rot_deg` for Arm
  B, Arm B-σ0 and Arm B-20 (new field in the `assim` report if absent).
  *Noise floor:* Arm B's own five-seed sd from E44 (E33's sd if E44 used
  the 3-seed branch and its own sd is not yet meaningful at that seed
  count). *Prediction, written before the run:* diversity wins — Arm
  B-σ0 within 1 sd of Arm B on ≥ 4 fires; Arm B-20 loses to Arm B beyond
  1 sd on Bear and Pier (Arm B's own learned medians there are ±43°).
  *Stop rule:* none — this experiment runs regardless of E44's stop
  rule; its write-up must name the mechanism in one sentence or say it
  cannot. Runner: `exp_r7_e45.py` → `exp45_wind_rot_mechanism.json`.
  Write-up: `validation/experiments/51-e45-wind-rot-mechanism.md`.

  **E46 — station hourly wind as the driver input.** *Question:* is the
  coarse ERA5 daily-mean wind the real problem, or does the gene do more
  than repair a bad input? *Design:* new knob `SMC_WIND_SOURCE=era5|
  station` (default `era5`, unchanged behaviour) — under `station` the
  driver receives the station vector mean over each window instead of
  the ERA5 daily vector, same daily cadence, falling back to ERA5 for
  any window with a station log gap (fallbacks counted in the report);
  unit test with a synthetic log of known mean. Three arms, 3 seeds
  (0–2), six fires, 2 workers, one arm per batch: (a) E33's recommended
  config (no arrival kernel) + station wind; (b) Arm B preset with
  `SMC_WIND_ROT_GENE` unset (no gene) + station wind; (c) Arm B preset
  (gene on) + station wind. *Score family:* one-window-ahead consensus
  IoU. *Noise floor:* Arm B's own sd from E44 for arms (b)/(c); E33's sd
  for arm (a). *Prediction, written before the run:* (a) ties E33
  everywhere (a round Bernoulli blob only cares about wind speed); (b)
  recovers most of the gene's gain on Ferguson and Chimney (E41: ERA5
  direction is wrong there and direction carries signal on those two);
  (c) beats (b) by less than 1 sd on ≥ 4 fires. If (c) beats (b) beyond
  2 sd on ≥ 3 fires, the gene does more than repair the input. *Stop
  rule:* none. Runner: `exp_r7_e46.py` → `exp46_station_wind_input.json`.
  Write-up: `validation/experiments/52-e46-station-wind-input.md`.

  **E47 — arrival + rear_focus + spotting genes.** *Question:* does
  spotting (E43: widens the reachable wedge under Bernoulli) still add
  reach once combined with the arrival kernel, or is it redundant with
  what the arrival kernel already reaches? *Runs only if E44 did not
  trip its stop rule.* *Design:* two batches — illumination (`map` mode,
  Arm B preset + `SMC_SPOT=1`, six fires, one batch, compared against
  E44's own E37b-at-4× table, not re-run) and forecast (Arm B preset +
  `SMC_SPOT=1`, seeds 0–2, six fires, 2 workers). *Score family:*
  reachable-wedge coverage (illumination); one-window-ahead consensus
  IoU (forecast). *Noise floor:* Arm B's own sd from E44. *Prediction,
  written before the run:* Ferguson coverage rises above Arm B alone;
  forecast IoU ties Arm B on all six (spotting adds reach the filter
  rarely needs). *Stop rule:* a forecast loss beyond 1 sd on any fire
  means the wider prior costs more than reach buys (reported, not a
  gate on anything downstream — E47 is the last experiment in this
  round). Runner: `exp_r7_e47.py` →
  `exp47_arrival_spotting_illuminate.json`,
  `exp47_arrival_spotting_forecast.json`. Write-up:
  `validation/experiments/54-e47-arrival-plus-spotting.md`.

  **E48 — why Brattain fails under arrival without the gene.**
  *Question:* E30b Arm A lost −13 sd on Brattain, the fire predicted to
  need the least help — why? *Design:* read-mostly. Re-run seed 0 on
  Brattain only, Arm A and Arm B (2 runs, 2 workers), with per-window
  diagnostics enabled via a new opt-in knob `SMC_DIAG=1` (added fields
  only; no existing field changes): consensus perimeter vs truth per
  window, learned p0 and `wind_scale` (and `wind_rot_deg` for B)
  trajectories, the ERA5 wind vector per window, the station vector
  mean per window (`station_vector_mean` already exists), and a
  head-vs-flank decomposition of the miss (cells missed downwind of the
  ignition centroid vs cross-wind). Compared against the E41 Ellipse
  null's per-window series on Brattain (not re-run). *Score family:*
  none — this is a finding, not a scored comparison. *Noise floor:* not
  applicable. *Prediction, written before the run:* ERA5 direction is
  right on the daily mean but wrong on the two or three windows that
  carry most of the burned area, and Arm B's gene diversity covers
  exactly those windows. *Stop rule:* none. Runner: `exp_r7_e48.py` →
  `exp48_brattain_arrival_diagnosis.json`. Write-up: `validation/
  experiments/49-e48-brattain-arrival-diagnosis.md`.

  **E49 — the containment operator under the 4× clock.** *Question:*
  Chimney's contained fraction fell to 0.56–0.59 under both E30b arms
  (E33: 0.94) while IoU rose — is the containment operator's period,
  growth-rate window, or per-tick rate constant failing to scale with
  `SMC_STEPS_SCALE`? *Design:* first, read the operator and
  `SMC_STEPS_SCALE` handling and write down each constant and whether it
  scales. If something does not scale that should: fix it (opt-in via
  the preset, so E44's own reports stay reproducible) and re-run
  Chimney seeds 0–4 on Arm B (5 runs, 2 workers) — the branch this
  task's skeleton (`exp_r7_e49.py`) declares. If everything scales:
  instead sweep the containment threshold on the four calibration fires
  only (Bear, Brattain, Buck, Chimney), one seed, three values, holdout
  untouched — threshold values are Task 7's own choice and are not
  pre-registered here. *Score family:* contained fraction and
  one-window-ahead consensus IoU, before/after (fix branch) or across
  threshold values (sweep branch). *Noise floor:* Arm B's own sd from
  E44 (fix branch only; the sweep branch is a calibration-fire
  comparison, not judged against the six-fire noise floor). *Prediction,
  written before the run:* the fraction is correct, not a bug — the
  fire really grows for longer under the faster clock, and the ICS-209
  lead E42 measured (13–21 days) shrinks toward the real 5–10 days.
  *Stop rule:* none. Runner: `exp_r7_e49.py` →
  `exp49_containment_4x_clock.json`. Write-up: `validation/experiments/
  53-e49-containment-under-4x-clock.md`.

- v1.8 (2026-09-11, before the E41 run): a third dummy forecaster, the
  **Ellipse null**, declared alongside persistence and the Circle. The
  Circle grows a chamfer distance field from the ignition and thresholds
  it to match the observed area each day; the Ellipse does the same with
  a wind-oriented minimum-travel-time growth (Dijkstra, cost
  `|offset| / r(θ)`, `r(θ) = b² / (a − c·cos θ)`, `a = LB(U)`, `b = 1`,
  ignition at the rear focus), so it answers a narrower question than the
  fire model itself: does wind *direction*, in the inputs this campaign
  actually has, carry any shape signal at all? Three variants, all
  pre-registered: **ellipse_era5** (the scenario's ERA5 daily wind — the
  campaign's default input), **ellipse_station** (vector mean of
  `station_hourly.json` over the window; `None` where that file is
  absent), **ellipse_era5x3** (ERA5 wind speed × 3, direction unchanged —
  a sensitivity probe, not a forecaster, following E9c's finding that
  strengthened wind is what Chimney wanted). `LB(U) =
  0.936·e^{0.2566U} + 0.461·e^{−0.1548U} − 0.397` (Anderson 1983, U at
  10 m, clamped to [1, 8]). Scored exactly as the Circle: IoU and binary
  Brier at each observation, mean and final over the series. New `nulls`
  mode in `wildfire_smc` (no ensemble members) reports all three
  variants plus persistence and the Circle for all six fires; the Circle
  and persistence continue to be computed inside `open`/`assim` mode as
  before, joined there by `ellipse_era5` only (as `ellipse_iou` /
  `brier_ellipse`) so every future ensemble table carries it too.
  **Prediction, written before the run:** ERA5 winds on these six fires
  are 0.5–0.7 m/s so `LB ≈ 1.1` — ellipse_era5 ties the Circle (inside
  the E33 sd) on all six fires. ellipse_station moves Chimney and
  Brattain by more than sd, in *some* direction (station wind is real
  but measured 40–70 km from the fire). ellipse_era5x3 beats the Circle
  on Chimney only. If instead ellipse_station or ellipse_era5x3 beats
  the Circle on Brattain, Ferguson or Pier, wind direction carries shape
  and the kernel work E30 would spend on it is worth its cost; if every
  variant only ties the Circle on those three, the *inputs* are the
  blocker and E30 is not.
  **Post-hoc addendum (2026-09-11, after seeing the E41 results, before
  any further run):** review of the rear-focus results found that the
  template alone bakes in a front/back rate skew, `(a + c) / (a − c)`,
  from `LB` before any visible stretch — at `LB = 1.1` (about Ferguson's
  own peak) that ratio is already ≈ 2.4. A win on Brattain or Ferguson
  could therefore come from the ellipse encoding "which way the fire
  runs" (a sign) rather than "how stretched" (a magnitude). One control
  variant is added, **not pre-registered**, to separate the two:
  `ellipse_era5_centred` — same ERA5 wind and the same `LB(U)`, but the
  ignition at the ellipse's *centre* instead of its rear focus, so head
  and back rates are equal (both `a`) and only the flank rate (`1`)
  differs: `r(θ) = a·b / √(b²·cos²θ + a²·sin²θ)`. It cannot express a
  front/back sign at all — if it still beats the Circle where the
  rear-focus version does, the stretch itself carries signal; if it
  only ties where the rear-focus version beats, the sign was doing the
  work. Same scoring, same six fires; no change to the three
  pre-registered variants' numbers.
  Added after E41 (2026-09-11, before the E42 analysis; no new runs):
  **E42 posterior trajectories** — the E33 five-seed reports already on
  disk carry everything needed to ask two more questions of the filter's
  posterior: does the learned p0 drift systematically with day-of-fire
  across fires, and does the learned containment operator agree with
  ICS-209's reported percent contained? Per-observation mean ± sd across
  the five E33 seeds of p0, duration, wind × and area ratio, aligned by
  day since the first mask; and, per fire, every member's FINAL
  `(contain_a, contain_b)` run against the OBSERVED daily growth from
  truth to get a daily hazard and a cumulative contained-by-day curve,
  compared with ICS-209's `PCT_CONTAINED_COMPLETED` on the same day axis.
  **Prediction, written before the analysis:** p0 posterior falls over
  days 1–5 on Bear, Buck, Pier (the slow fires) and rises on Ferguson
  (the model under-burns it); wind × is flat everywhere (E26: the kernel
  does not listen). The learned containment curve reaches 50 % contained
  members 5–10 days *earlier* than ICS-209 reports 50 % containment on
  Bear and Buck (E21: the model needs stopping before crews report it).
  Added after E38 ran (2026-09-11, before the E39 run): **E39
  area-ratio-gated immigrant reset** — E38's plain reset repaired Buck
  seed 3's lock-in (+0.105) but cost Pier a small mean loss (−0.008, 4/5
  seeds) and a little Brier on four fires, because it re-ignites
  immigrants even where the fire has genuinely stopped. `EnsembleConfig`
  gains `immigrant_reset_gate: Option<f64>` (default `None`): when set,
  an immigrant gets a fresh state only if the last assimilation's area
  ratio (mean member burned area over observed burned area) is **below**
  the gate value; `None` leaves the plain `immigrant_reset` bool in
  charge unmodified, so E38's run is reproduced bit-for-bit. Gate value
  pre-registered at **1.0**. Env knob in `wildfire_smc`:
  `SMC_IMM_RESET_GATE=1.0` (implies reset on, subject to the gate).
  Five seeds matched to E33/E38, all six fires.
  **Prediction, written before the run:** Buck seed 3 keeps its +0.10;
  Pier's mean loss (−0.008, 4/5 seeds) disappears (inside sd); Brier
  cost of E38 on Brattain/Chimney/Pier halves or vanishes; everywhere
  else ties E33.
  Added after E39 (2026-09-11, before the E40 run): **E40
  observed-perimeter immigrants** — E38 showed that immigrants starting
  *uncontained* can repair a locked-in population (+0.105 on Buck seed
  3) but E39 showed that gating that reset on the area ratio makes it
  inert: by the time the population under-predicts, the members' grids
  already have no burning cells left, so an uncontained flag on a
  copied burnt-out grid cannot restart anything. The missing piece is
  the *state*, not the flag: an immigrant needs a grid with a live
  burning rim, and the only honest source of one at assimilation time is
  the observed perimeter itself — standard particle-filter state
  correction (Rochoux et al. 2014; Xue, Gu & Hu 2012). Engine config
  `immigrant_source: Prior | Observed` (default `Prior`). With
  `Observed`, at each assimilation the immigrants' grid state is built
  from the observed mask: burned cells → the model's burned type;
  burned cells with at least one unburned fuel neighbour (the rim) → the
  burning type with age 0; everything else untouched from a fresh
  scenario grid. Genome fresh from the prior, driver state fresh
  (uncontained). The `assim` runner already builds an observed `Sim`
  (`observed_sim`) for scoring — reuse it. Env: `SMC_IMM_SOURCE=observed`.
  Five seeds matched to E33, all six fires, reset and gate (E38/E39)
  left off so the effect is isolated.
  **Prediction, written before the run:** Bear mean forecast IoU up by
  > sd (its late-day stall repaired), Ferguson up by > sd (days 4–7
  catch-up); Chimney and Buck ties; Brier worse by ≤ 0.005 on Pier (rim
  members disagree on where nothing will burn). Consensus never falls
  below persistence on any day.
  **Post-hoc addendum (2026-09-11, after seeing the E40 results, before
  the E40b run):** review of E40's own results found that its headline
  comparison (E40 vs the E33 twin, both scored against *plain*
  persistence — the frozen ignition mask) was the wrong dummy competitor
  for a mode that reseeds part of its population from the mask at
  t_{k−1} every window. The fair competitor sees exactly that and no
  more: **lagged persistence** (the observed mask at t_{k−1}, unchanged,
  scored at t_k) and **lagged Circle** (the Circle's own chamfer growth,
  area-matched, but re-seeded from the mask at t_{k−1} instead of the
  fixed ignition mask every window). Both computed only for the second
  scored window on: `lagged_persistence_iou`, `brier_lagged_persistence`,
  `lagged_circle_iou`, `brier_lagged_circle` in `wildfire_smc`'s per-window
  report (`assim` and `open` modes), plus their series means. Checked
  against E40's own raw reports (no rerun needed — both nulls depend only
  on the truth, not the ensemble): lagged persistence alone (0.88–0.96
  mean IoU across the six fires) beats E40's own consensus (0.50–0.67) by
  0.3–0.4 on every fire, because E40 only ever corrects 20 % of the
  population (`immigrant_source: Observed`, renamed `state_correction:
  Immigrants` in the same change that adds this) — the other 80 % is an
  uncorrected forecast dragging the consensus down. **E40b** (post-hoc,
  not itself pre-registered as a headline result): a new
  `state_correction: All` applies the same grid rebuild to *every*
  resampled child, each keeping its own learned/mutated genome, so
  learning continues while the state is corrected every window. Env:
  `SMC_STATE_CORRECTION=all`. Five seeds matched to E33/E40, all six
  fires, reset and gate left off, same base configuration.
  **Prediction, written before the E40b run:** with every child
  state-corrected, consensus IoU ≥ lagged persistence on every window
  where the fire grew, and it beats the lagged Circle on Ferguson and
  Brattain, ties elsewhere.
  Added after E42 (2026-09-11, before the E43 run): **E43 spotting
  illumination** — E37 found the model's reachable growth × elongation
  region is a wedge (small fires can be any shape, large fires are
  round) and left open whether spotting (E7) is a mechanism that gives a
  *large* fire more reach, i.e. moves the wedge. `wildfire_smc`'s `map`
  mode gains `SMC_SPOT=1`: switches spotting on in the config's wildfire
  model and adds two genes to the existing spread genes (p0,
  burn_duration, wind ×): `model.spotting.p_spot`, log-uniform
  0.001–0.005 (E7's pre-registered spotting space, `exp_spotting.py`'s
  SPOT_GRID: lo 0.001, mid 0.005, far 0.002 — already shown to move
  burned area 2–4×, so wide enough to show an effect without
  extrapolating past what has been tested), and
  `model.spotting.median_distance`, linear 2–20 cells (E7 tested 5–20;
  widened down to 2 to also cover a jump barely ahead of the front),
  both within `SpottingParams`'s declared bounds. Same MAP-Elites
  settings as E37: batch 32, 30 generations, iso + line emitter, 5 days
  of the scenario's own weather, growth axis 0–0.10 (20 bins),
  elongation axis 1–4 (20 bins), no stopping rule, no objective. All six
  fires (including the holdout pair); E37's own archive numbers are
  reused for the comparison rather than re-run.
  **Prediction, written before the run:** Coverage of the archive rises
  on every fire (spotting adds growth), but the maximum elongation at
  the observed size rises by < 0.2 on Brattain/Ferguson/Pier: spot fires
  merge into a rounder mass. The three dots stay outside the wedge.
  **Post-hoc addendum (2026-09-11, after seeing the E43 results, before
  the replay diagnostic run below): a component check.** E43's own
  elongation (`Metric::Elongation`) is a second-moment measure over
  *every* tracked cell with no connectivity distinction, and the archive
  stores no mask or component stats — so a round main body plus a
  handful of spot-fire embers landed well downwind can read as
  "elongated" exactly the way a genuinely stretched single blob would,
  which would undercut E43's "Ferguson/Pier inside the wedge" headline.
  A new `replay` mode in `wildfire_smc` (`SMC_MAP_REPLAY=<path>`)
  re-evaluates a stored elite's genome and reports connected-component
  stats (8-connected): total burned cells, the largest component's share
  of that total, the number of components, and the largest component's
  own elongation next to the whole-set figure. Run for the top 5 elites
  by elongation at or above the observed day-5 growth, on each of the
  six fires, 3 fresh seeds per elite (the archive does not record which
  search-time evaluation produced a given elite, so these are
  re-evaluations of the stored genome, not reproductions of the original
  stochastic run — see `Evolution::evaluate_genome_sim`'s own doc
  comment).
  **Prediction, written before the run:** on Ferguson and Pier the
  largest-component fraction of the best at-size elites is < 0.7 and
  their largest-component elongation falls below the observed value; on
  Brattain it is unchanged.
  Added after E43 (2026-09-11, before the E30a run): **E30a arrival-time
  kernel** — E37 found large fires come out round under the Bernoulli
  rule because it gives every unburned cell one ignition-probability
  roll per tick per burning neighbour, which saturates in every
  direction once enough neighbours are burning. `WildfireParams` gains
  `spread: "bernoulli" | "arrival"` (default `bernoulli`, nothing
  existing changes): under `arrival`, the same per-direction wind/slope
  factor is used as a rate instead of a probability, accumulated into a
  new per-cell `heat` buffer (0 at attach) until it reaches 1, so
  direction sets ignition *time* and the head:flank *speed* ratio
  (`dir[head] / dir[flank]`) survives regardless of size or burn
  duration. `arrival_jitter` (default 0.2) is a per-cell log-normal
  multiplier, one draw per cell for the whole run, keeping ensembles
  diverse without breaking reproducibility. Independently,
  `WildfireParams` gains `wind_law: "exponential" | "rear_focus"`
  (default `exponential`): the existing law
  `exp(c1·v)·exp(c2·v·(cosθ−1))` is kept for E30a's own c2 scan;
  `rear_focus` is a new Anderson-1983 ellipse template, `dir[j] =
  exp(c1·v) · r(θ_j)/r_max`, `r(θ) = 1/(a−c·cosθ)`, `a = LB(v)` (this
  plan's own `LB(U)` formula, clamped [1, 8]), `c = √(a²−1)`, `r_max =
  a+c` — at `v = 0`, `a = 1`, `c = 0`, so it reduces to the exponential
  law's own no-wind case exactly. Added per a controller ruling made
  after E41 showed the exponential law's head:back ratio is
  only `exp(2·c2·v)` = 1.17 at 0.6 m/s, far too weak to reproduce the
  front/back rate skew (≈ 2.4 at `LB ≈ 1.1`) that E41 found actually
  carries the wind-direction shape signal in the six fires' real (ERA5)
  wind. Three measurements, all on a flat/uniform grid so terrain and
  fuel heterogeneity cannot contribute shape (isolating the wind kernel
  alone): (1) the E19 flat-grid front-speed table (`wildfire_ros`, 240×120,
  full-height burning column), both spread rules, wind 0/2/5/8 m/s, p0
  0.12/0.22/0.44, burn duration 5/10, 3 seeds; (2) point-ignition
  elongation (E12's second-moment measure) vs. size: a 3×3 ignition at
  the centre of a 400×400 uniform grid, 8 m/s toward +x, elongation
  recorded at 2/5/10/20 % burned, both spread rules, 3 seeds; (3) a
  length-to-breadth table on the arrival rule at 10 % size for 2/5/8
  m/s: `c2` ∈ {0.131, 0.2, 0.3, 0.45} under the exponential law, plus
  the rear-focus law, against this plan's own `LB(U)`, and the
  closed-form head:back ratio at 0.6 m/s for both laws (no simulation
  needed for that number). Runner `exp_r6_arrival_flat.py`; figure
  `e30a()` in `figures_r6.py`.
  **Prediction, written before the run (from the task brief):** Bernoulli
  elongation at 8 m/s falls from > 1.5 at 2 % to < 1.3 at 20 %; arrival
  elongation stays within ± 0.15 across sizes at every wind. The default
  c2 (0.131) gives LB ≈ 1.6 at 8 m/s (Anderson: 7.9); c2 ≈ 0.3–0.45 is
  needed to approach Anderson at 5 m/s, and no single c2 matches at all
  three winds because the factor is exponential in v.
  **Prediction, written before the run (addendum, after the controller
  ruling that added the rear-focus law):** the rear-focus law gives
  head:back ≥ 2 already at 0.6 m/s, and its LB is within 20 % of
  Anderson at 2, 5 and 8 m/s at every size, under the arrival rule;
  under the Bernoulli rule its elongation still collapses with size.
  **E30a v2 (2026-09-11):** the rule was redefined as minimum travel
  time after v1 showed a death threshold and a saturated head; v1
  numbers are kept in the file for the record. **Prediction:**
  elongation flat with size at every wind for both laws; jitter-0 LB
  equals cosh(c2·v) within 15 % under the exponential law and is within
  20 % of Anderson under rear-focus at 2/5/8 m/s; p0 0.12 fires no
  longer die.
  **E30a measurement fix (2026-09-11):** measurement domain changed to
  upwind ignition on 900×300 after the centred grid's head hit the
  boundary at ≈ 10 % size; rule unchanged. The centred 400×400 domain
  put the boundary only 200 cells from a centred ignition in every
  direction; at 8 m/s under rear-focus the head's own cost is
  `1 / (p0 · exp(c1·v))` ≈ 5.8 ticks/cell (p0 = 0.12), so the head
  reached that boundary at ≈ tick 1,160 — almost exactly when an
  LB ≈ 7 shape's own area (`π·200²/7` ≈ 18,000 cells) crosses the old
  10 % checkpoint (16,000 cells of a 160,000-cell grid). The measured
  "collapse with size" in the v2 report above is this boundary
  artefact, not a property of minimum travel time. Checkpoints are now
  absolute burned-cell counts (2,000/5,000/10,000/20,000), not a
  fraction of the grid, each carrying a `boundary_contact` flag so a
  contaminated row can be identified rather than silently trusted.
  **E30a fix round 3 (2026-09-11):** documentation and two data points,
  no rule or measurement change. The rear-focus overshoot found by the
  measurement fix above is traced to a specific, reproducible mechanism:
  `rear_focus`'s `r(θ)` is the exact polar equation of Anderson's
  ellipse, but the arrival rule only samples it at the 8 grid
  directions, and at high eccentricity the ellipse's area collapses onto
  the single head direction faster than the grid can track — at `a=7`,
  `r(45°) ≈ 0.48` is already 29× down from the head's `r(0) = 13.93` and
  only 3.4× above the flank's `r(90°) = 0.14`. The resulting shape is a
  "needle" polygon strictly thinner than the ellipse (e.g. at `a=2`, the
  polygon's half-width at focus-frame `x=2.5` is 0.39 against the true
  ellipse's 0.93), and because shortest-path propagation on a fixed
  lattice scales its own per-tick reach polygon self-similarly (a convex
  polygon's Minkowski self-sum is a bigger copy, never a rounder one),
  the needle-vs-ellipse gap does not shrink as the fire grows — it is
  the same mechanism behind Table 2's "flat with size" finding, just
  read as "flat at the wrong (needle, not ellipse) level." Two new
  template points were added to the LB table at jitter 0 (template
  LB 1.2, wind 0.9690 m/s; template LB 2.0, wind 3.1771 m/s — wind
  values solved by bisecting `anderson_lb(v)` to hit the target exactly)
  to bracket the already-tested 1.5/3.2/7.0 points below and above. The
  file now states plainly that the (arrival, rear_focus) recommendation
  is validated for LB ≤ 1.5 only (wind ≲ 2 m/s in this model's units),
  which covers the six real fires' own ERA5 wind speeds (E41: 0.5–0.7
  m/s, `anderson_lb` 1.09–1.14) with margin; no prediction was
  re-registered since no rule changed, only the explanation and two
  bracketing measurements were added.
  **E30a v2b (2026-09-12):** diagonal cost double-count found in review
  and fixed; all v2 tables regenerated; rule otherwise unchanged.
  `step_chunk_arrival`'s cost had an extra `norm_j` factor on top of the
  one already inside `dir[j]`, doubling the diagonal-vs-cardinal cost
  ratio (`2×` instead of `√2×`) at every wind, including calm wind.
  Fixed (`cost_j = jitter / (p_base · dir[j] · slope)`), covered by a
  new isotropy test. Most of fix round 3's measured rear-focus overshoot
  was this bug, not the 8-direction hull effect it described: the fix
  removes 17 of 16.5 overshoot points at template LB 1.2 (now −0.8 %,
  i.e. a hair *under* Anderson) down to 138 of 373 points at LB 7 (still
  +235 % over — the hull effect alone, now isolated). At the ensemble's
  real operating ceiling (`wind_scale` gene × ERA5, LB ≤ ~1.3) the
  overshoot is now ≈ 0 %, not the previously-stated "≤ ~20 %". The
  exponential law's own closed-form check moved the other way (13 %
  short of `cosh(c2·v)` under the bug → 31.5 % short fixed; that unit
  test's bound widened from 15 % to 35 % with an explicit comment). No
  rule, law, or parameter changed — only the arrival rule's internal
  cost arithmetic and the numbers it produces.
  **E30a v2b, fix round 5 (2026-09-12):** the exponential-law "closed
  form" `cosh(c2·v)` used since fix round 1 was itself a controller
  error (it assumed the shape's half-width sits at the 90° flank rate;
  the true minimum-travel-time half-width is `max_θ [e^(c2·v·(cosθ−1))·
  sinθ]`, which peaks near 50° at c2·v ≈ 1, not 90°); corrected in the
  unit test (a 1°-step scan, bound restored to 15 %) and the experiment
  file. Against the correct closed form the exponential law is within
  3 % at 8 m/s and 2 % at 5 m/s, not "31.5 % short" — its template is
  simply nearly round at every tested wind by construction, which is
  the quantitative form of E19/E37's finding, not a new shortfall.
  Added after E30a (2026-09-12, before the E30 run): **E30 arrival-time
  kernel on the six real fires (Task 8)** — E30a (fix rounds 1–5)
  validated `spread: arrival` with `wind_law: rear_focus` for LB ≤ 1.5,
  which covers these six fires' actual operating range: ERA5 wind
  0.5–0.7 m/s times the ensemble's own `wind_scale` gene (ceiling ×1.5)
  gives LB ≤ ~1.3, comfortably inside the validated regime and nowhere
  near its LB ≈ 1.5 boundary. `wildfire_smc` gains four independent env
  knobs (`configure_spread`, following the `SMC_SPOT`/`enable_spotting`
  pattern): `SMC_SPREAD=bernoulli|arrival`,
  `SMC_WIND_LAW=exponential|rear_focus`, `SMC_C2=<f64>`,
  `SMC_ARRIVAL_JITTER=<f64>`; any left unset keeps the scenario config's
  own default. Two parts: (1) **E37b acceptance** — re-run E37's
  illumination (`map` mode, identical settings: batch 32, 30
  generations, 5 days of the scenario's own weather, growth axis
  0–0.10, elongation axis 1–4, no objective, no stopping rule) with
  `SMC_SPREAD=arrival SMC_WIND_LAW=rear_focus`; the wind × gene range is
  unchanged (0–1.5). `c2` is unchanged from its default (0.131) —
  `rear_focus` has no `c2` knob at all (`c2` only shapes the
  `exponential` law), so there is nothing to set there; `arrival_jitter`
  is likewise left at its default (0.2). (2) **E30 forecast** — five
  seeds (0–4) × six fires, `r5_common.BASE_ENV` (assim, β 10, σ 0.2,
  immigrants 0.2, containment-only stopping) plus `SMC_SPREAD=arrival
  SMC_WIND_LAW=rear_focus`; E39's area-ratio gate (Task 4 finding:
  inert, left off) and E40/E40b's state correction (Task 5/6 finding: a
  different score family, left at `none`) are both off (`BASE_ENV` sets
  neither) so the kernel change is isolated, matching E33's twins seed
  for seed. Spotting (E43) is a separate, not-yet-combined mechanism and
  stays out of scope here (named under "Questions this raises").
  **Prediction, written before the run:** E37b — the maximum elongation
  at the observed size rises above the observed value on at least two
  of Brattain, Ferguson, Pier (their dots move inside the reachable
  region) *if* the scenario wind, scaled by the gene, reaches ≥ 1.0
  m/s; with the six fires' actual ERA5 winds of 0.5–0.7 m/s the
  head:flank ratio is still < 1.2, so the honest expectation is that
  only Chimney and Brattain move and the input wind speed itself (not
  the kernel) is the remaining blocker (E41 already showed the wind's
  *sign*, not its magnitude, carries the front/back skew at these
  speeds). Forecast: Chimney's mean consensus IoU rises by more than
  its E33 sd (0.012); Brattain and Ferguson rise by ≥ 0.02; Bear, Buck
  and Pier tie (inside their own E33 sd); Brier is not worse than
  E33's by more than 0.005 on any fire.
  Added after E30 (2026-09-12, before the E30b run): **E30b uncapped
  clock, wider speed prior, and a learned wind-direction offset (pilot,
  one seed, two arms)** — E30's own diagnosis identified two confounds
  and a real finding: (1) under the arrival rule the head moves at most
  one cell per tick, which at E30's 50 ticks/day caps the front at
  1.5 km/day; Brattain's day-5 shape needs its rear-focus head to cover
  ≈ 480 cells in 250 ticks (≈ 1.9 cells/tick), unreachable by
  construction at the E25 prior's own top (p0 0.6 ≈ 0.62 cells/tick);
  (2) the learned p0 sat at 0.30–0.43 on every fire (E33: 0.19–0.34),
  nowhere near the prior's edge, so the filter was not speed-starved by
  the *prior* alone — something else was costing it IoU; (3) E41 already
  showed the ERA5 daily wind direction is wrong on Chimney and Bear and
  right on Ferguson and Brattain, and a directional kernel is punished
  by a wrong direction in a way a round Bernoulli blob never was — the
  *direction input*, not only the speed prior, is a live suspect. Both
  arms keep E30's base (arrival, rear_focus, c2/jitter default, gate/
  reset/state-correction off) and add a 4× clock: `SMC_STEPS_SCALE=4`
  multiplies the scenario's `steps_per_hour` (200 ticks/day, cap
  6 km/day) and, through the same field, the wildfire driver's
  `steps_per_day`, so one observation window still spans one day of
  forcing. `model.p0` prior widens to log-uniform **[0.02, 0.6]** at
  200 ticks/day (per-day head speed 4–120 cells/day, versus E30's
  4–31); `burn_duration` prior widens to **[20, 80]** (lifetime in
  hours unchanged); containment and wind × priors are unchanged (they
  act per day, not per tick). New prior file
  `validation/scripts/experiments/priors/arrival_x4.json`. **Arm A** is
  the above alone. **Arm B** adds a free, per-member gene
  `wind_rot_deg` uniform on **[−90, 90]** degrees
  (`SMC_WIND_ROT_GENE=90`; `cella_lib::wildfire::driver::GENE_WIND_ROT_DEG`),
  added to the forcing's wind *from*-bearing in the driver before it is
  written into the model (mod 360) — each member learns its own
  correction to the reported wind direction, on top of (not instead of)
  the existing fixed, whole-schedule `SMC_WIND_ROT_DEG` rotation.
  **Pilot scope:** forecasts only, seed 0 × six fires × two arms (12
  runs, 4 workers), judged against `exp33_noise.json` seed 0 and
  `exp30_arrival_fires.json` seed 0 with the E33 sd as the tie bar; no
  E37b re-run in the pilot. Wall time is reported per run.
  **Prediction, written before the run:** Arm A — Ferguson and Brattain
  (direction right per E41) recover to within sd of E33 or better;
  Chimney and Bear (direction wrong) still lose to E33 by more than
  2 sd; Buck and Pier tie. Arm B — Chimney recovers to at least E33
  (E9c showed rotating the wind toward the reported direction lifted it
  to 0.57) and Bear ties E33; the learned `wind_rot_deg` median on
  Chimney is greater than 45° in magnitude and less than 20° on
  Ferguson. If Arm B still loses to E33 on Chimney by more than 2 sd,
  the direction law is not the fix and the full E30b (five seeds plus
  E37b at 4×) is not run.
- v1.7 (2026-09-05, before the Round 5 runs E32–E37): a round about the
  *methods*, not the fire model. Base configuration = E31's recommended
  row (assim, β 10, σ 0.2, immigrants 0.2, containment only, M 32). Declared:
  E33 noise floor (5 seeds; per-fire sd becomes the bar for every later
  delta, replacing the 2-replicate E25d spread); E32 ensemble size M ∈ {8,
  16, 32, 64, 128}; E34 operator ablation (immigrants {0, 0.1, 0.2, 0.4},
  σ {0.1, 0.2, 0.4}, β {5, 10, 20}, genome crossover on/off — crossover is
  a new ensemble option); E35 prior width (narrow ±25 % around the E28/E31
  posterior medians, the E25 broad prior, very broad p0 0.02–0.95 /
  duration 2–60); E36 offline evolution fitted to the first 3 observation
  days only, then run forward and scored as forecasts on days 4+ against
  the filter's forecasts on the same days (the honest form of E20); E37
  MAP-Elites illumination of the fire model's knob space (growth × bounding
  -box aspect descriptors, no objective) to ask whether *any* setting
  reaches Brattain's observed elongation. Same metrics; same
  calibration/holdout split; all six fires reported because nothing is
  chosen per fire. A difference smaller than the E33 sd on that fire is
  reported as a tie.
  Added after E33 ran (2026-09-05, before E38 runs): **E38 immigrant
  reset** — E33 showed a seed in which every member was contained by day
  12 and the population could not recover because immigrants inherit the
  parent's contained flag; E38 runs the base configuration with
  `immigrant_reset` on (five seeds, so it is judged against E33's own
  five), predicting a gain on Buck seed 3 and a tie elsewhere.
- v1.6 (2026-09-05, before the E31 run): the wildfire-specific ensemble
  (`WildfireEnsemble`, `prior` block) was replaced by the model-agnostic
  `cella_lib::explore` engine with a `WildfireDriver` supplying the weather
  schedule, decay and containment roll (`docs/explore.md`). E31 is declared
  as a **replication, not an experiment**: re-run E25 (assimilating, 20 %
  immigrants) and E28 (containment only, decay off) through the unchanged
  runners `exp_smc_imm.py` / `exp_containment_op.py`. Acceptance: six-fire
  mean consensus IoU within 0.02 and mean Brier within 0.005 of the
  recorded rows (E25d replicate spread ≤ 0.02 is the bar). Bit-identity is
  not expected: the member seeds and gene draws come from a different
  generator. No metric, baseline or split changes.
- v1.5 (2026-09-04, before E26–E28 runs): declared the terrain wind field
  (mass-consistent downscaling, layer depth ∈ {150, 300, 600} m), painted
  retardant (density multiplier ∈ {0.02, 0.05, 0.1}, recovery ∈ {24, 72, ∞} h)
  and a containment-probability operator inside the ensemble (daily
  stochastic termination by growth rate, parameters in the prior) as the
  next mechanisms under test. Their sources are in
  `experiments/research-decline-wind-suppression.md`. Same metrics; same
  calibration/holdout split; ensemble runs report all six fires because no
  parameter is chosen per fire.
- v1.4 (2026-09-04, before E24/E25 runs): ensemble metrics declared for
  the Monte Carlo and assimilating-ensemble experiments. A probability map
  (fraction of members burned per cell) is scored by (a) **Brier score**
  against the observed mask, next to the Brier of the deterministic nulls
  (persistence, radial — each 0/1); (b) **consensus IoU** (cells with
  probability ≥ 0.5); (c) best-threshold IoU over 0.1..0.9 (reported, but
  it peeks at the truth to pick the threshold — diagnostic only); (d) mean
  member IoU. In assimilation mode every score at t_k is a
  **one-window-ahead forecast**: members are resampled on the observation
  at t_{k−1} and scored on t_k before seeing it. One broad prior for all
  fires (p0 ∈ [0.08, 0.6] log-uniform, dur ∈ [5, 20], τ ∈ [2, 100] d
  log-uniform, wind × ∈ [0, 1.5]); nothing is chosen per fire, so the
  holdout pair is scored alongside the calibration four.
- v1.3 (2026-09-02, before E20 runs): search space for the per-fire
  evolutionary calibration (E20) declared: p0 ∈ [0.03, 0.6],
  burn_duration ∈ [2, 20], containment τ ∈ [2, 200] days (200 ≈ off),
  station-wind multiplier ∈ [0, 4], moisture of extinction M_x ∈ [10, 200] %
  (200 ≈ off), grass:timber veg ratio ∈ [0.3, 4]. Objective: mean IoU over
  the series, 1 seed during search, 3-seed verification of the winner.
  Purpose is *learning which parameters transfer* between fires, not a
  per-fire score; per-fire optima are reported only next to the
  transferred (median) recipe on the holdout.
- v1.2 (2026-09-02): first holdout report (E16c). The containment decay
  `p0 × exp(−t/τ)` is recorded as a *calibrated suppression proxy* (τ and
  the p0 multiplier chosen on the calibration fires); its holdout result
  (Pier +0.14, Ferguson flat) is the number to quote. Observed station
  weather (`station_hourly.json`) is an optional input with its own
  `provenance.weather`; committed scenarios keep ERA5.
- v1.1 (2026-09-01): added §2.1 "Weather inputs: inspect before you
  compare" and process rule 6, after Round 2 showed the wind maths was
  correct but the ERA5 daily-mean wind input was too weak to act and, on
  Chimney 2016, pointed the wrong way on the run days. Also records the
  switch of `wind_dir_deg` (toward, 0° = +x, our own convention) to
  `wind_from_deg` (meteorological from-bearing) and scenario format v2;
  the conversion is exact and every reported score is unchanged.
- v1 (2026-08-14): initial plan. T0 split fixed (calibrate: Bear, Brattain,
  Buck, Chimney; holdout: Ferguson, Pier). Metrics, nulls, search space
  pre-registered. Starting-point record: uncalibrated model loses to the
  area-matched radial null on Bear 2020 (0.124 vs 0.524 final IoU).

## 10. Roadmap after v1

**Current (after Round 7, 2026-09-25) — in order:**

1. Separate Ferguson's station-wind direction repair from its
   speed-averaging artefact (E46): an arm that holds wind speed scale
   fixed while substituting only the direction, and/or the reverse.
2. Brattain's station-wind loss (all three E46 arms, unrelated to the
   gene) is unexplained; E48-style per-window diagnostics on this fire's
   station log would be the cheap next step.
3. Whether the resampling-degeneracy IQR collapse E45 found is
   `wind_rot_deg`-specific, or a general property of this ensemble's
   selection pressure (untested on another gene).
4. Arrival + rear_focus + spotting genes (E43) together — still not
   combined; E47, the task that would have run this, did not run because
   E44's stop rule tripped.
5. A finer angular neighbourhood, or a fitted template-LB correction, for
   the rear-focus hull overshoot that remains at high wind (LB > 1.5) —
   carried from Round 6.
6. A fuel term in the containment operator, and the ICS-209 check's own
   follow-up (does ICS-209's containment-line lag scale with fire size or
   fuel type?) — carried from Round 4/5; E49's audit narrows the lever to
   the learned `contain_a`/`contain_b` genes, not the growth floor.
7. For Round 8's own stop rule(s): pre-register a Welch/standard-error-
   of-the-difference criterion beside the existing baseline-sd bar, not
   in place of it (E44's Pier loss reads as "beyond 1 sd, more than four
   times over" in baseline-sd units but only ≈ 1.4 SE of the difference
   between the two arms' own five-seed noise — see `round-7.md`, "The
   promotion decision," and `50-e44-full-e30b-arm-b.md`'s Result 1
   table); and tie each arm's seed count to its own measured noise
   (more noise ⇒ more seeds, not fewer) rather than a fixed count picked
   in advance, the way E45's seed-count branch already ties itself to
   E44's own sd comparison.

Full context for each item: `validation/experiments/round-7.md`, "Still
open after this round" (which also carries forward `round-6.md`'s own
list where Round 7 didn't touch it).

**Original v1 roadmap (2026-08-14), superseded in substance by each
round's own "Still open" section but kept here for the record:**

1. Calibration campaign on the T0 calibration set (§6), report on the T0
   holdout.
2. `rasterize_isochrones.py` (shared GDAL tool) → PT-FireSprd + GOFER truth;
   Dogrib inputs converter + observed-perimeter truth (Prometheus sample).
3. Arrival-time metrics against GOFER; growth-rate curves.
4. Input upgrades driven by measured failures, in whatever order the
   failures rank them: canopy-cover density, fuel moisture proxy, per-cell
   wind (WindNinja-downscaled), suppression masks.

## 11. Where the results are

Every round's numbers live in `validation/experiments/`, one summary file
per round (`round-1.md` … `round-7.md`) linking that round's individual
experiment files, plus the plain-language walkthrough in
[ANALYSIS.md](ANALYSIS.md) (§5a–§5f, one subsection per round since
Round 2) and the per-experiment index in
[`experiments/README.md`](experiments/README.md)'s "All experiments"
table. This section is a pointer, not a summary: read `round-7.md` for
the current promotion decision and configuration, and §9 above (the plan
changelog) for what each round pre-registered before it ran.
