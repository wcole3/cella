# Wildfire model — experiment log

One file per experiment. Every file has the same shape, so you can read
any one of them cold:

- **In short**: the whole experiment in one plain paragraph.
- **Question** · **What we changed** · **Why we expected it to matter** ·
  **How we scored it**: what was run and how it was judged.
- **Result**: the numbers, then a "how to read it" line saying what the
  number is, which direction is better, and what bold and brackets mean.
- **What it means** · **Questions this raises** (each tagged with the
  experiment that answered it, or "open") · **Verdict** · **Later** (the
  experiments that changed how this one should be read).

Failed experiments stay (TEST_PLAN §8 rule 5). Every term is defined in
**[GLOSSARY.md](GLOSSARY.md)**. For the big picture in plain language, read
[../ANALYSIS.md](../ANALYSIS.md) first. Here, start with the six fires and
the two score families below, then the table; open a file when you need
its numbers. Each round also has a summary file (`round-1.md` to
`round-7.md`, `round-8.md`, `round-9.md`).

Round 1's raw results (E1–E8) are no longer on disk, so those files carry
only the numbers recorded at the time.

## The six fires

| Fire | first mask | grid (30 m cells) | ignition → final burned | days observed | what it is like | role |
|---|---|---|---|---|---|---|
| Bear 2020 | 2020-08-19 | 748 × 619 | 2.4k → 56k cells (51 km²) | 23 | slow and round; the model over-burns it 8× untuned; the learning ensemble beats the Circle on days 2–4 then stalls late | calibration |
| Brattain 2020 | 2020-09-07 | 1008 × 1085 | 1.6k → 226k (204 km²) | 22 | fast; the most elongated real fire (2.7× longer than wide); the model draws a disc | calibration |
| Buck 2017 | 2017-09-13 | 639 × 631 | 7.9k → 57k (52 km²) | 30 | slow and round with straight containment-line edges; the noisiest fire under the filter (lock-in) | calibration |
| Chimney 2016 | 2016-08-13 | 986 × 890 | 10.8k → 208k (187 km²) | 16 | the fastest, wind-driven; grows *against* the ERA5 wind; the one fire the model beats the Circle on | calibration |
| Ferguson 2018 | 2018-07-13 | 1155 × 1316 | 1.2k → 435k (392 km²) | 30 | fast and big; the model *under*-burns it; only the learning ensemble moved it (0.13 → 0.34) | **holdout** |
| Pier 2017 | 2017-08-29 | 873 × 846 | 23.5k → 164k (147 km²) | 31 | slow start, then large; the fire the stopping rules help most (0.32 → 0.51) | **holdout** |

Truth is one cumulative burn mask per day from satellite (375 m spatial
accuracy). Wind is the ERA5 daily domain mean unless a file says
otherwise. Calibration fires may be tuned on; the holdout pair never is,
so its scores are the only unbiased test of anything tuned.

## Two score families

Rounds 1–3 quote **single-run mean IoU**: one knob set, one run, the
overlap with the truth on each day, averaged. Rounds 4 onward quote
**forecast consensus IoU**: 32 runs with knobs drawn from a prior, a
probability map per day, cells at ≥ 50 % taken as the forecast, scored
against each day's mask *before* that mask is used to update the
ensemble (Rounds 6–7 also report nulls and diagnostics; see the
"score family" column of the table). The two are not
comparable. A single run is a lower bound on what the same model gives as
an ensemble, and a forecast made after seeing yesterday is a different
task from a run that saw nothing. Tables that mix them say so.

![Two lanes: how a single-run mean IoU and an ensemble forecast consensus IoU are computed](figures/overview-score-families.svg)

## The working configuration after each round

| Round | date | what changed | working configuration | score family | headline |
|---|---|---|---|---|---|
| baseline | 2026-08-14 | textbook parameters | p0 0.58, dur 5 | single run | loses to the Circle on 5 of 6 |
| 1 | 2026-08-15 | p0 × duration scan; temperature schedule | per fire: E1 (p0, dur) + temp; global: p0 0.22, dur 5 + temp | single run | Chimney beats the Circle |
| 2 | 2026-09-01 | wind audit; `wind_from_deg`; shape and speed diagnostics | unchanged | single run | wind maths right, wind input inert; p0 × ticks is one knob |
| 3 | 2026-09-02 | station weather; decay τ; moisture × decay; per-fire optimiser | per fire: E17 recipe (p0 ×4, station wind, moisture, τ 5 d); global: E20 transfer (p0 0.45, dur 15, τ 3.4 d, wind ×0.29) | single run | decay is the biggest gain; Pier holdout 0.32 → 0.51 |
| 4 | 2026-09-04 | ensembles; particle filter; containment operator | 32 members, β 10, σ 0.2, immigrants 0.2, containment on, decay off | ensemble forecast | learning as it burns; Ferguson 0.13 → 0.34 |
| E31 | 2026-09-05 | generic `explore` engine | same, bit-reproducible | ensemble forecast | replicates within 0.009 |
| 5 | 2026-09-05 | the methods: noise floor, members, operators, prior, GA vs filter, reachability | same; `immigrant_reset` option | ensemble forecast | 3 of 6 fires unreachable by shape; lock-in repaired |
| 6 | 2026-09-11/12 | nulls, state correction, a kernel that tells time: Ellipse null, posterior/ICS-209 check, gated reset, observed-perimeter state correction, spotting illumination, arrival-time kernel | unchanged (same as Round 5); every new mechanism (arrival kernel, `wind_rot_deg` gene, state correction, gated reset) is opt-in, off by default | mixed (deterministic nulls, forecast consensus IoU, illumination coverage) | wind's shape signal is mostly *sign*, not stretch; the validated arrival kernel loses to E33 as-tested but a one-seed pilot with a learned direction gene recovers it |
| 7 | 2026-09-23/25 | the promotion test: full five-seed Arm B, the 4× clock's own wedge coverage, two mechanism ablations (diversity vs. learning), station wind as the driver input, and a containment-operator audit under the 4× clock | unchanged (same as Round 5/6); Arm B **REJECTED as tested** (stop rule trips on Pier); `SMC_DIAG`, `SMC_WIND_ROT_SIGMA`, `SMC_WIND_SOURCE`, `SMC_CONTAIN_GROWTH_FLOOR` all opt-in, off by default | mixed (five-seed forecast consensus IoU, a per-window diagnostic read, an operator audit + single-seed sweep) | Arm B beats E33 on four of six fires but loses to it on Pier by 4.60 sd, tripping the pre-registered stop rule; neither of two independent mechanism tests could state the gene's gain in one sentence (both fire-specific); the containment operator has no scaling bug — Chimney's earlier-round low contained fraction was one seed |

![Timeline of Rounds 1–5 with the working configuration under each (Rounds 6–7 left it unchanged)](figures/overview-configurations.svg)

![Small multiples: score per fire across Rounds 1–5 against the Circle, with the score-family change marked](figures/overview-scores.svg)

## How to read any table here

1. **Find the metric and its direction.** IoU higher is better; Brier
   lower. The "how to read it" line under each table says which.
2. **Find the Circle.** Every score sits next to the area-matched null on
   the same fire. Beating it is the bar; beating persistence means little.
3. **Check the score family.** Single-run mean IoU (Rounds 1–3) and
   forecast consensus IoU (Rounds 4 onward) do not compare.
4. **Read the brackets.** `(×3.4)` is the area ratio: simulated burned
   area ÷ observed. A score that improved while the ratio fell from ×3 to
   ×1 improved by burning less, not by burning in better places.
5. **Mind the seeds.** One seed ranks settings; a kept result needs three
   (Rounds 1–3) or clears the five-seed noise floor (Round 5: 0.02 Bear
   and Chimney, 0.01 Brattain, Ferguson and Pier, 0.04 Buck). Smaller
   differences are ties. **A note on which "sd" this is:** the E33 tie
   bar quoted throughout Rounds 5–6 (Bear 0.015, Brattain 0.004, Buck
   0.039, Chimney 0.012, Ferguson 0.007, Pier 0.003) is the *sample*
   standard deviation of five seeds (`statistics.stdev`, divide by
   n − 1) — that is the convention to use when judging whether a delta
   is a tie. Not every "mean ± sd" column in this campaign uses the same
   convention: E42's posterior-trajectory tables (day 1 / day 5 / final,
   five-seed sd in parentheses) use *population* standard deviation
   (divide by n), a smaller number for the same data. Both exist in this
   campaign; the E33 sample sd is the one to check a claim against.
6. **Look at all six fires.** Holdout rows are marked `*` or "(holdout)".
   A gain on the calibration four with flat holdout means memorising, not
   learning.

## Ground rules (from [../TEST_PLAN.md](../TEST_PLAN.md))

- Calibration fires only: Bear, Brattain, Buck, Chimney. Holdout
  (Ferguson, Pier) never tuned on; scored when nothing is chosen per fire.
- "Mean IoU" = mean overlap over the observation series, t = 0 excluded.
- Every number sits next to the Circle on the same fire.
- Scan grade = 1 seed; anything promoted gets 3 seeds before it is
  believed; Round 5 judges against the E33 noise floor.
- Weather inputs get inspected before any comparison (TEST_PLAN §2.1).

**Tooling**: `cella_lib/examples/wildfire_experiment.rs` (hooks
`EXP_P0_SCALE`, `EXP_WIND_SCALE`, `EXP_WIND_ROT_DEG`, `EXP_SEED_BASE`, and
later ones named in each file), `cella_lib/examples/wildfire_smc/` (Rounds
4 onward; split into a module tree in Round 7 with the same CLI. Every
field its report carried before Round 7 is unchanged in value, but the
report has gained three new fields — `wind_source`,
`station_fallback_windows`, `contain_growth_floor` — so it is not
byte-identical to a pre-Round-7 report), and the
runners in `../scripts/experiments/`. Results land
in the gitignored `../results/experiments/`. **Build root trap (closed):**
runners call `target/release/examples/...`. Both cargo build roots now share
the repo-root `target/` via `.cargo/config.toml`, so the stale second
`cella_lib/target/` that caused the trap no longer exists.

**File order**: files are numbered in the order they were run, which is
not always experiment-number order (E12 before E11, E19 before E17, E23
before E22, E33 before E32). The front-speed note has no E number. E29
(spread-event gating) was designed in the research notes below and has not
been run.

Research notes: [why fires slow down, what wind a fire feels, what
suppression does](research-decline-wind-suppression.md) (2026-09-04),
sources behind E26–E30.

## All experiments

| # | Experiment | Verdict | Fires | Key number | Round |
|---|---|---|---|---|---|
| — | **Round 1 — 2026-08-15** — which knobs close the gap? | | | | [round-1.md](round-1.md) |
| E1 | [p0 × burn_duration scan](01-e1-p0-burn-duration-scan.md) | KEPT (the big lever) | Bear, Brattain, Buck, Chimney | best per-fire mean IoU 0.32–0.44; global 0.334 | Round 1 |
| E2 | [canopy-cover density layer](02-e2-canopy-cover-density-layer.md) | REJECTED | Bear, Brattain, Buck, Chimney | −0.045 Buck, +0.018 Bear | Round 1 |
| E3 | [weather-driven daily p0 schedule](03-e3-weather-driven-daily-p0-schedule.md) | KEPT (first physics win) | Bear, Brattain, Buck, Chimney | Buck +0.05 (temp); rain collapses Bear ×3.3→×0.3 | Round 1 |
| E4 | [wider veg_factor spread](04-e4-wider-veg-factor-spread.md) | REJECTED | Bear, Brattain, Buck, Chimney | Bear −0.061, Buck −0.064 | Round 1 |
| E5 | [wind gust multiplier ×2 / ×4](05-e5-wind-gust-multiplier-2-4.md) | REJECTED | Bear, Brattain, Buck, Chimney | Chimney +0.013 at ×2, Bear −0.04 at ×4 | Round 1 |
| E6 | [4× time resolution](06-e6-4-time-resolution.md) | REJECTED (as tested) | Bear, Brattain, Buck, Chimney | Bear −0.05 (p0/4 too crude) | Round 1 |
| E7 | [spotting on](07-e7-spotting-on.md) | REJECTED | Bear, Brattain, Buck, Chimney | −0.1 to −0.2 everywhere | Round 1 |
| E8 | [ensemble burn-probability threshold](08-e8-ensemble-burn-probability-threshold.md) | finding, not a lever | Bear, Brattain, Buck, Chimney | union of seeds best; halo is deterministic | Round 1 |
| — | **Round 2 — 2026-09-01: is the wind right, and why is the model too round?** | | | | [round-2.md](round-2.md) |
| E9a | [wind convention audit (code + converter + raster)](09-e9a-wind-convention-audit-code-converter-raster.md) | NO BUG | Bear, Brattain, Buck, Chimney | cos +0.96 row 0 = north; no bug | Round 2 |
| E9b | [rotate the whole wind schedule](10-e9b-rotate-the-whole-wind-schedule.md) | finding, not a lever | Bear, Brattain, Buck, Chimney | rotations ±0.02 at ERA5 speed; Chimney 0.571 at ×5 rot 270 | Round 2 |
| E9c | [is Chimney's 270° a lucky angle?](11-e9c-is-chimney-s-270-a-lucky-angle.md) | NO (robust plateau) | Chimney | 0.50–0.57 plateau for rot 225–300 | Round 2 |
| E10 | [wind-direction ORACLE (upper bound, cheats)](12-e10-wind-direction-oracle-upper-bound-cheats.md) | finding | Bear, Brattain, Buck, Chimney | oracle ≤ +0.08 (Chimney); hurts Bear/Buck | Round 2 |
| — | [Observed front speed vs the model's hard cap](13-observed-front-speed-vs-the-model-s-hard-cap.md) | finding (data) | all six (data only) | 80–98 % of area on over-cap days (Brattain, Chimney, Ferguson) | Round 2 |
| E12 | [shape: how round is the model?](14-e12-shape-how-round-is-the-model.md) | finding | Bear, Brattain, Buck, Chimney | Brattain elongation 2.70 truth vs 1.05 model | Round 2 |
| E11/E11b | [joint (steps/day, p0, burn_duration) scan](15-e11-e11b-joint-steps-day-p0-burn-duration-scan.md) | REJECTED (cap is not the binding limit) | Bear, Brattain, Buck, Chimney | ±0.03 for 50→400 steps/day; best p0 ∝ 1/steps | Round 2 |
| E13 | [daily temperature schedule × tick rate](16-e13-daily-temperature-schedule-tick-rate.md) | schedule KEPT, rate REJECTED | Bear, Brattain, Buck, Chimney | Buck +0.06 (0.485) at either rate | Round 2 |
| — | **Round 3 — 2026-09-02: real weather in, explosion out** | | | | [round-3.md](round-3.md) |
| E14 | [hourly station wind (NOAA ISD) instead of ERA5 daily](17-e14-hourly-station-wind.md) | REJECTED as drop-in; loader KEPT | Bear, Brattain, Buck, Chimney | flat Chimney, −0.02…−0.04 elsewhere; stations 41–66 km away | Round 3 |
| E15 | [hourly fuel-moisture damping from station RH/T](18-e15-hourly-fuel-moisture-damping.md) | REJECTED (as tested) | Bear, Brattain, Buck, Chimney | damped fire dies (×0.1) or, re-tuned, explodes again | Round 3 |
| E16 | [heterogeneity (a) and containment decay (b)](19-e16-heterogeneity-and-containment-decay.md) | (a) REJECTED, (b) KEPT | Bear, Brattain, Buck, Chimney | τ5 ×2: Bear +0.12, Buck +0.14, area ×0.7–1.0 | Round 3 |
| E16c | [containment decay as one global recipe, all six fires](20-e16c-containment-decay-global-recipe-holdout.md) | KEPT (suppression proxy) | all six incl. holdout | Pier (holdout) 0.32→0.46; Ferguson flat (under-burns) | Round 3 |
| E19 | [what is one tick in real time? model rate of spread](21-e19-what-is-one-tick-in-real-time.md) | finding (data) | synthetic grid | wind changes speed 5–10 %; E1 recipes need 100–210 ticks/day on run days | Round 3 |
| E17 | [moisture × containment decay](22-e17-moisture-times-decay.md) | KEPT (physics retained, no cost) | Bear, Brattain, Buck, Chimney | equals decay-alone on mean IoU, +0.01…+0.09 final IoU | Round 3 |
| E18 | [dynamic fire-line agent](23-e18-dynamic-fire-line-agent.md) | REJECTED as tested; direction KEPT | Bear, Brattain, Buck, Chimney | ring closes day 2 (×0.1) or never (×3.6); no middle | Round 3 |
| E20 | [evolutionary per-fire calibration + transfer](24-e20-evolutionary-per-fire-calibration-and-transfer.md) | finding: τ, dur, wind× transfer; fuel ratio does not | all six incl. holdout | transfer recipe: Pier (holdout) 0.32→0.51; Bear 0.45 | Round 3 |
| E21 | [observed percent-contained (ICS-209) replaces the decay](25-e21-observed-containment-replaces-decay.md) | REJECTED as p0 schedule; data KEPT; decay relabelled | Bear, Brattain, Buck, Chimney | real containment 0–13 % by day 4 → area ×3–8 vs decay ×0.7–1.0 | Round 3 |
| E22 | [rate-of-spread-driven clock (normalised / un-normalised)](27-e22-rate-of-spread-driven-clock.md) | REJECTED at daily truth | Bear, Brattain, Buck, Chimney | normalised ±0.02; extra ticks −0.08…−0.18 | Round 3 |
| E23 | [ramped, breachable, anchor-and-flank line agent](26-e23-ramped-breachable-line-agent.md) | REJECTED (parked) | Bear, Brattain, Buck, Chimney | perfect line strangles, veg 0.1 line ignored; Bear ×0.9 area but IoU 0.27 < 0.31 | Round 3 |
| — | **Round 4 — 2026-09-04: ensembles** — Monte Carlo maps and a fire that learns as it burns | | | | [round-4.md](round-4.md) |
| E24 | [Monte Carlo burn probability from one untuned prior](28-e24-monte-carlo-burn-probability.md) | KEPT (default product) | all six | consensus ties/beats tuned single runs; Brier 40–60 % below Circle on 3 fires | Round 4 |
| E25 | [particle filter with GA operators (learns as it burns)](29-e25-generational-ensemble-particle-filter.md) | KEPT (headline mode) | all six incl. holdout | forecast IoU +0.05…+0.21 over open; Ferguson 0.13→0.34; Bear beats Circle days 2–4 | Round 4 |
| E26 | [terrain-adjusted wind field (mass-consistent downscaling)](30-e26-terrain-wind-field.md) | NULL at this kernel; infrastructure KEPT | Bear, Brattain, Buck, Chimney | ±0.01 at ×1, ±0.02 at ×3; run cost 6 s | Round 4 |
| E27 | [painted retardant multiplier that dries out](31-e27-painted-retardant-multiplier.md) | REJECTED (tactics, not material) | Bear, Brattain, Buck, Chimney | 0.02 = fence, 0.1 = nothing; recovery time irrelevant | Round 4 |
| E28 | [containment-probability operator replaces the decay](32-e28-containment-probability-operator.md) | KEPT (recommended over τ) | all six incl. holdout | containment-only: Bear 0.482 vs decay 0.456; E31: a tie within noise | Round 4 |
| E31 | [replicate E25/E28 through the generic `explore` engine](33-e31-generic-engine-replication.md) | PASS (replication); E28 Bear gain = noise | all six incl. holdout | containment-only within 0.009 IoU of record on every fire | Round 4 |
| — | **Round 5 — 2026-09-05: the methods themselves** — noise floor, ensemble size, operators, priors, offline GA vs filter, illumination | | | | [round-5.md](round-5.md) |
| E33 | [noise floor: five seeds of the recommended ensemble](34-e33-noise-floor.md) | finding (the bar for the round) | all six incl. holdout | sd ≤ 0.015 on five fires, 0.039 on Buck (one seed locks in contained) | Round 5 |
| E32 | [ensemble size 8–128](35-e32-ensemble-size.md) | finding: keep 32; 64–128 for Brier | all six incl. holdout | IoU flat past 32 on five fires; 8 members −0.03…−0.07; Brier keeps improving to 128 | Round 5 |
| E34 | [operator ablation: immigrants, σ, β, crossover](36-e34-operator-ablation.md) | finding: plateau; keep defaults | all six incl. holdout | 38 of 54 cells ties; all runs end 100 % contained; crossover 0.5 +0.027 Bear (one seed) | Round 5 |
| E35 | [prior width: narrow / broad / very broad](37-e35-prior-width.md) | finding: never narrow the prior | all six incl. holdout | narrow prior −0.037 on Bear; very broad a tie on five fires, better Brier on four | Round 5 |
| E36 | [fit the first three days with a GA, then forecast](38-e36-offline-fit-versus-filter.md) | finding: the filter wins everywhere | all six incl. holdout | filter beats the fitted genome by 0.025–0.104 on forecast days; fits hit the box edges | Round 5 |
| E37 | [illuminate the fire model: growth × elongation reachability](39-e37-illuminate-the-fire-model.md) | finding: wedge; 3 fires unreachable | all six incl. holdout | model elongated only while small; Brattain/Ferguson/Pier shapes outside the reachable set | Round 5 |
| E38 | [immigrants start with a fresh driver state](40-e38-immigrant-reset.md) | KEPT as option (default off) | all six incl. holdout, 5 seeds | Buck seed 3 +0.105, its sd 0.039 → 0.021; ties elsewhere; Pier −0.008, Brier +0.003…0.006 | Round 5 |
| — | **Round 6 — 2026-09-11/12: nulls, state correction, and a kernel that tells time** | | | | [round-6.md](round-6.md) |
| E41 | [the Ellipse null: does wind direction carry shape?](41-e41-ellipse-null.md) | FINDING: the *sign*, not the stretch, carries the signal; E30 should target kernel directionality | all six incl. holdout | rear-focus beats Circle on Brattain (+0.019)/Ferguson (+0.131); post-hoc centred control (no sign) ties both (−0.005/+0.009) | Round 6 |
| E42 | [posterior trajectories and the ICS-209 containment check](42-e42-posterior-trajectories.md) | finding: direction held, size and Pier didn't | all six incl. holdout | model leads ICS-209 by 13.4 d (Bear) / 17.9 d (Buck), not the predicted 5–10; Pier's p0 rose, not fell | Round 6 |
| E39 | [area-ratio-gated immigrant reset](43-e39-gated-immigrant-reset.md) | REJECTED (as tested): safe, not useful | all six incl. holdout, 5 seeds | Buck seed 3 back to E33 (+0.000, not E38's +0.105) — too late, embers already dead; Pier's E38 loss vanishes (+0.000, all 5 seeds) | Round 6 |
| E40 / E40b | [immigrants seeded from the observed perimeter; all-member control](44-e40-observed-perimeter-immigrants.md) | KEPT as options, NOT a nowcast | all six incl. holdout, 5 seeds | E40 beats E33 by more than sd everywhere but loses to lagged persistence by 0.3–0.4 on every fire (only 20% of the population is corrected); E40b (everyone corrected) narrows that to 0.10–0.25 but still loses on 96.6% of grown windows | Round 6 |
| E43 | [does spotting extend the reachable shape region?](45-e43-spotting-illumination.md) | finding: yes on Ferguson, only marginally on Pier | all six incl. holdout | coverage roughly doubles or more on every fire; a connected-component replay confirms Ferguson's ceiling (1.38→2.66) is a real single-blob shape, clearing observed on 15/15 replays; Pier's (1.15→1.77) is fragile, clearing observed on only 6/15 replays by at most +0.10; Brattain (1.35→1.49) stays outside on every check | Round 6 |
| E30a | [the arrival-time kernel on a flat grid (fix round 4: diagonal-cost bug found and fixed)](46-e30a-arrival-time-kernel-flat.md) | finding: most of the rear-focus "overshoot" fix round 3 traced to an 8-direction sampling artefact was actually a diagonal-cost double-count bug (`step_chunk_arrival` costed a diagonal step at `2×` cardinal instead of `√2×`); fixed and covered by a new isotropy test, the kernel now matches Anderson's LB(U) within ~5 % at the ensemble's real operating wind (LB ≤ ~1.3, overshoot ≈ 0 %, down from "≤ ~20 %"), with a smaller, still-real hull-geometry residual left at high wind (+235 % at LB ≈ 7, was +373 %) — the (arrival, rear_focus) recommendation is validated for LB ≤ 1.5 with real margin now, not just a bound | synthetic grid | arrival was redefined as minimum travel time after v1's heat accumulator showed a death threshold and a saturated head; fix round 1's own "rear-focus collapses with size" turned out to be the fire's head hitting a centred 400×400 grid's boundary at ≈ 10 % size, not the rule — moving the ignition upwind on a 900×300 grid with absolute-count checkpoints and a boundary flag showed elongation flat with size under both laws and front speed matching the closed form within 1 %. Fix round 3 traced the remaining overshoot to the 8-direction grid under-sampling a highly eccentric ellipse and added two bracketing template points (LB 1.2 and 2.0). Fix round 4 (full-diff review) found that most of that overshoot was actually a code bug in the arrival rule's travel-cost formula, not the sampling artefact — fixing it removed 17 of 16.5 overshoot points at LB 1.2 down to 138 of 373 at LB 7, isolating the real (smaller) hull effect. Fix round 5 then found the exponential law's own "closed form" target (`cosh(c2·v)`) was itself a controller error: the true minimum-travel-time half-width peaks near 50°, not at the 90° flank the formula assumed. Measured against the corrected target, the exponential law is within 3 % of its own (much smaller, nearly-round) template at 8 m/s — not "31.5 % short," which was a real number but against the wrong target | Round 6 |
| E30 | [the arrival-time kernel on the six real fires (E37b acceptance)](47-e30-arrival-time-kernel-fires.md) | REJECTED (as tested): E37b's wedge shrinks instead of widening — coverage falls 2–4× on every fire and Brattain/Ferguson can no longer even reach their observed *size* in 960 evaluations (no elite to judge shape from at all), while Bear and Chimney flip from E37's "reachable" to "unreachable"; the forecast loses to its E33 twin by more than the noise floor on 5 of 6 fires (Chimney −0.144, Brattain −0.111, Ferguson −0.081, Pier −0.051, Bear −0.016), including both fires (Chimney, Brattain) the pre-registered prediction expected to improve — only Buck gains, and only inside its own noise band. Traced to `model.p0` changing meaning under the arrival rule (a saturating probability under Bernoulli becomes an unsaturating rate under arrival) with the gene range left numerically unchanged per the task's own instructions, not to a flaw in E30a's flat-grid validation itself | all six incl. holdout, 5 seeds (forecast); all six (illumination) | Round 6 |
| E30b | [uncapped clock, wider speed prior, and a learned wind-direction offset gene (pilot)](48-e30b-uncapped-clock-direction-gene-pilot.md) | Arm B PASS, recommend the full run; Arm A alone not enough | all six incl. holdout, seed 0, 2 arms (pilot) | Arm B beats Arm A on all six fires and beats/ties E33 on all six (Brattain +8.1 sd, Chimney +4.3 sd, Ferguson +6.5 sd, Buck +1.2 sd, Bear/Pier ties); Arm A alone recovers only Ferguson and ties Buck, and turns Brattain into the pilot's worst result (−13.2 sd) despite E41 calling its direction "right"; learned `wind_rot_deg` medians stay small (9–44°) even on the biggest wins, so ensemble angular diversity, not a corrected mean bearing, is the likelier mechanism | Round 6 |
| — | **Round 7 — 2026-09-23/25: the promotion test, its mechanism, and why it didn't clear the bar** | | | | [round-7.md](round-7.md) |
| E48 | [why Brattain fails under arrival without the gene](49-e48-brattain-arrival-diagnosis.md) | finding, not a lever test | Brattain only, seed 0, 2 arms | ERA5/station disagree 83°–139° on the three windows carrying 50.6 % of the burned area; Arm B cuts the downwind miss 42–45 % on the two biggest, but also helps as much on a well-agreeing window (day 7, +40.7 %) — "exactly those windows" overclaims | Round 7 |
| E44 | [five-seed E30b Arm B and E37b at the 4× clock (the promotion test)](50-e44-full-e30b-arm-b.md) | **REJECTED as tested** — stop rule trips on Pier | all six incl. holdout, 5 seeds (forecast); all six (illumination) | Brattain/Chimney/Ferguson beat E33 beyond 2 sd; Pier loses 4.60 sd (bar is 1 sd); Buck +1.27 sd, not a tie; 4× clock recovers illumination coverage past E37 on 3 of 6 fires, but only Ferguson newly enters the wedge, by 0.01 | Round 7 |
| E45 | [mechanism ablations on the `wind_rot_deg` gene](51-e45-wind-rot-mechanism.md) | **UNDETERMINED as one sentence** — fire-specific | all six incl. holdout, seeds 0–2, 2 arms | σ0 (diversity, no learning) ties Arm B on 4 of 6, Buck the one clear loss; ±20° (learning, narrow range) loses beyond 2 sd on 3 of 6 (Bear, Buck, Chimney); Chimney needs a learned value outside ±20°, Bear needs width, not a value — no one story fits both | Round 7 |
| E46 | [station hourly wind as the driver input](52-e46-station-wind-input.md) | fire-specific: input problem on Ferguson, mechanism problem on Chimney | all six incl. holdout, seeds 0–2, 3 arms | Ferguson: station wind alone recovers 214–404 % of the gene's gain (an input problem, partly a wind-averaging artefact); Chimney: station wind alone breaks the fire (−4.28 sd); only the gene recovers it (+5.25 sd, the largest single move in the round) | Round 7 |
| E49 | [the containment operator under the 4× clock](53-e49-containment-under-4x-clock.md) | finding: no bug, the floor never binds | 4 calibration fires, seed 0 (sweep); Bear diagnostic; Chimney/Bear/Buck/Brattain ICS-209 re-analysis | growth-floor sweep (1e-5/1e-4/1e-3) byte-identical on all 4 fires — smallest observed daily growth (0.052) is ~50× the largest floor; Chimney's 5-seed contained fraction (0.794) ties E33 (0.806); the ICS-209 lead is unchanged (Bear/Buck 13–18 d, Chimney 8.7 d) | Round 7 |
| E47 | arrival + rear_focus + spotting genes together | **not run** — E44's stop rule tripped | — | per TEST_PLAN v1.9's pre-registered consequence text, E47 does not run once E44's stop rule trips | Round 7 |
| — | **Round 8 — 2026-11-17: the inputs came from after the fires, a harder score, and a test bench for "where"** | | | | [round-8.md](round-8.md) |
| E50 | [unburnable cells, and the age of the fuel map](54-e50-unburnable-cells.md) | finding: handicap on one fire only; the fuel map post-dates the fires | all six, no ensemble (truth, fuel map, `nulls` mode) | observed burn in unburnable cells 0.8–4.8 % on five fires, 12.7 % on Brattain; barrier-obeying Circle vs Circle: Brattain −0.037, Buck −0.017, Chimney +0.027, others ±0.004; fuel layers are LANDFIRE 2022 and show the burn scars (Ferguson timber understory 15 % just inside the perimeter, 47 % just outside) | Round 8 |
| E51 | [the uniform-fuel control](55-e51-uniform-fuel-control.md) | finding: the fuel map's pattern is worth nothing on five fires, 0.016 on Pier | all six incl. holdout, 5 seeds, 2 arms | uniform fuel ties the 2022 map on Bear, Brattain, Buck, Chimney, Ferguson; Pier −0.016 (4.1 SE); the 2022 arm reproduces E33 to three decimals | Round 8 |
| E52 | [the recommended configuration on pre-fire fuels](56-e52-prefire-fuels.md) | finding: no "where" signal from six fuel classes at either vintage; Pier's gain was the scar | all six incl. holdout, 5 seeds (Chimney reported, not counted: no pre-fire map) | pre-fire map ties uniform fuel on every fire (all within 1 sd); against the 2022 map Pier −0.019 (3.5 SE), Ferguson −0.012, Bear +0.010, Buck +0.036 (ties) | Round 8 |
| E53 | [growth scores for the recommended configuration](57-e53-growth-scores.md) | finding: on new fire only, under the lagged Circle by more than half on every fire, free-running or re-seeded | all six incl. holdout, 5 seeds, 2 arms | growth IoU 0.012–0.079 free-running, 0.055–0.128 re-seeded, lagged Circle 0.169–0.278; re-seeding lifts Bear, Chimney, Ferguson and not Buck, Pier, Brattain; best tolerant F1 0.494 against 0.617 (Buck) | Round 8 |
| E54 | [the area-matched physics ladder](58-e54-physics-ladder.md) | finding: the gap to the Circle is shape, not timing; slope hurts as encoded, wind is fire-specific, fuel adds nothing, all together is worse than any one | all six incl. holdout; deterministic ladder on both fuel maps + 5 seeds, 2 arms | ensemble handed the observed area: −0.04…+0.03, still under the Circle on five; slope rung −0.04…−0.09 on Bear, Buck, Pier; wind rung +0.13 on Ferguson, −0.03/−0.07 on Bear/Chimney; no rung beats a plain ring from yesterday's perimeter by >0.02 on more than one fire | Round 8 |
| E55 | [Rothermel spread rates on the ladder](59-e55-rothermel-ladder.md) | finding: physical surface rates do not place new fire better than a plain ring; kernel work waits | all six incl. holdout; deterministic ladder, pre-fire map, 2 moisture scenarios | from yesterday's perimeter no rung beats the barrier ring by >0.02 on any pre-fire fire; from the ignition Ferguson +0.07, Pier −0.09, others tie; Chimney (post-fire map) +0.05…+0.13, gone with one fuel everywhere; 56 of 60 verdicts unchanged at half the moisture | Round 8 |
| E56 | [hourly weather on the ladder](60-e56-hourly-weather-ladder.md) | finding: hourly 3 km wind, gusts and fuel moisture do not place new fire better than a plain ring; hour by hour adds nothing over the day's mean | all six incl. holdout; deterministic ladder, pre-fire map, HRRR + gridMET weather | from yesterday's perimeter no hourly rung beats the barrier ring by 0.05 tolerant F1 on more than one of five pre-fire fires (Buck, which needs no weather); Pier −0.11; hourly minus daily wind within 0.01 on five fires | Round 8 |
| E57 | [yesterday's growth as an input](61-e57-active-perimeter.md) | **positive**: a ring grown from where the fire last grew beats the plain ring on all six fires; first "where" input to pass the ladder | all six incl. holdout; deterministic ladder (3 rungs) and a direction count, no ensemble | lagged tolerant F1 +0.06 to +0.24 over the barrier ring, growth IoU +0.05 to +0.12; 81–100 % of new fire is nearest to yesterday's new fire; growth follows the day's wind on Ferguson only | Round 8 |
| E58 | [re-light only the rim that moved](62-e58-recent-rim-void.md) | **void**: both arms identical; "state correction" never rebuilt a member's grid (it paints the observation over the parent's burn), so the switch had nothing to act on | all six incl. holdout, 5 seeds, 2 arms, pre-fire map | 30 of 30 run pairs identical; `sc_all` on the pre-fire map: tolerant F1 0.13–0.48 against a plain ring's 0.53–0.81 | Round 8 |
| E59 | [the model started cleanly from yesterday's perimeter](63-e59-fresh-rebuild.md) | **positive**: rebuilt daily with only the rim that moved alight, the model beats the plain lagged ring on new fire on five of six fires; still under the active ring | all six incl. holdout, 5 seeds, 2 new arms + E58's, pre-fire map | tolerant F1 0.64–0.78 (old setting 0.13–0.48; plain ring 0.53–0.81; active ring 0.66–0.87); whole burned area within 5–13 % (the day's growth is off by a factor of 2–5.5, E61) | Round 8 |
| E60 | [slope, wind and spread rates from the rim that moved](64-e60-rim-ladder.md) | finding: with the starting line right, no rate adds placement skill; Buck's earlier "physics signal" was the flank | all six incl. holdout; deterministic ladder, 8 rim rungs, pre-fire map, HRRR weather | no rung above `rim` by 0.05 tolerant F1 on any pre-fire fire; slope +0.04–0.05 on Brattain and Chimney, −0.03 to −0.06 on Bear; wind +0.016 on Ferguson | Round 8 |
| E61 | [how far ahead the rebuilt forecast holds](65-e61-lead-time.md) | finding: the model's lead over a plain ring is gone by day three and Bear fails the gate at every lead; the ring from the rim that moved holds for three days; the model's main fault is how much it burns | all six incl. holdout, 5 seeds, default forecast mode, leads 1–3, pre-fire map | tolerant F1 at lead 1/3: model 0.64–0.78 / 0.52–0.70, plain ring 0.53–0.81 / 0.46–0.79, rim ring 0.67–0.87 / 0.60–0.86; model growth 1.0–3.5 times the real growth | Round 8 |
| E62 | [our model under two published protocols](66-e62-published-protocols.md) | finding: scored the neural-CA paper's way our parameters-only model is below its numbers on all six fires; under PyTorchFire's it is above on Bear, level on Pier; "the last perimeter seen" beats every one of those numbers | all six incl. holdout, 5 seeds, post-fire and pre-fire layers; learn days 1–10, score days 1–20; in-sample fits on Bear and Pier | 20-day mean IoU: ours 0.34–0.58 (parameters only), 0.71–0.84 (rebuilt daily to day 10); neural CA 0.52–0.74; last perimeter seen 0.72–0.88 | Round 8 |
| — | **Round 9 — 2026-11-18 on: the forecast itself, and forecasters with no model in them** | | | | [round-9.md](round-9.md) |
| E63 | [the rings as forecasters](67-e63-ring-forecaster.md) | finding: a ring from the rim that moved, grown to "the same growth as yesterday", with no model, is within 0.03 of the model on four pre-fire fires and ahead on Bear; its gate (0.05 ahead on three) fails at every lead | all six incl. holdout, deterministic, leads 1–3, pre-fire map; model = E61's 30 runs | tolerant F1 at lead 1/3: rim ring on yesterday's growth 0.63–0.82 / 0.50–0.76, model 0.64–0.78 / 0.52–0.70, rim ring handed the area 0.67–0.87 / 0.60–0.83; cumulative IoU at one day ring ahead on four of six | Round 9 |
| E64 | [how far each part of the rim runs](68-e64-rim-shapes.md) | **negative**: yesterday's speed per rim cell costs up to 0.09 and gains nowhere; its square root changes nothing; a two-day rim is worse on every fire; the even one-day rim stays the best shape | all six incl. holdout, deterministic, leads 1–3, three shapes on two areas | tolerant F1 minus the even rim ring at lead 1/3, on yesterday's growth: speed −0.01…−0.08 / +0.01…−0.09, half-power ±0.03, two-day rim −0.01…−0.05 | Round 9 |
| E65 | [growth against fire weather](69-e65-growth-weather.md) | **negative**: the change in box-mean weather does not predict the change in growth; five of eight signs are wrong; the gate (10 % better than "same as yesterday" on both holdout fires) fails | all six incl. holdout, no model, 140 window pairs, HRRR + gridMET | pooled rank correlations all under 0.17; ridge on eight terms 8 % and 5 % better than "same as yesterday" on Ferguson and Pier, "drift" alone 5 % and 3 %; top-ERC fifth of days carried 0–59 % of growth | Round 9 |
| E67 | [the truth's clock, and weather against growth again](70-e67-clock-and-weather.md) | **finding**: the truth's day labels run 34 h early (audit against FEDS), so every weather input was a day and a half out; read 34 h later all eight weather terms have the expected sign and wind × dryness goes from −0.11 to +0.25; the amount gate still fails; E54/E56/E60's wind verdicts and E65 are open again | all six incl. holdout, no model; FEDS 12-hourly perimeters on our grids; 130 window pairs at five shifts | per-cell offset median 33.5–34.8 h (Buck 44.4); expected signs 2/8 at 0 h, 8/8 at +24 and +34 h, 6/8 at +48 h; ridge 7.6 % and 3.4 % better than "same as yesterday" against a gate of 10 % | Round 9 |
| — | [which earlier conclusions depend on the clock](70a-clock-audit-rounds-1-8.md) | audit: of 112 conclusions in Rounds 1–8, 58 stand, 40 were about wind or weather and were learned on the wrong day, 14 unclear | reading of the round reports, no runs | each with its cheapest re-test | Round 9 |
| E66 | [the model's shape on the ring's amount](71-e66-model-on-ring-area.md) | **negative**: cut at "the same growth as yesterday", the model's probability map is level with the rim ring on four pre-fire fires and behind on Bear; better than the model's own forecast on cumulative IoU only | all six incl. holdout, 5 seeds, default forecast mode, leads 1–3 | cut map minus rim ring, tolerant F1 at lead 1: −0.075 Bear, −0.028…+0.011 the other four pre-fire fires, +0.041 Chimney; cut minus model, strict IoU: lower on five of six | Round 9 |
| E68 | [wind on the right day](72-e68-wind-right-day.md) | **negative**: with the weather read 34 h later the wind rungs move +0.003 on average and none passes; only Brattain gains; on Bear, Buck and Chimney growth does not point down the box-mean wind on any clock | all six incl. holdout, deterministic ladder from the rim that moved, pre-fire map | rim_wind / rim_hwind minus rim: −0.016…+0.017 / −0.028…+0.009; change from the old clock: Brattain +0.041 / +0.032, others within 0.016 | Round 9 |
| E70 | [the satellite's active fire as the lit edge](73-e70-hot-rim.md) | **negative**: a ring from the edge near active-fire detections is 0.05–0.21 worse than from the edge that moved; pruning the moving edge to what is still hot is 0.04–0.13 worse; detections mostly mark old fire still burning | all six incl. holdout, deterministic, leads 1–3, five shapes on two areas, FEDS new fire pixels and fire line | 36–77 % of new fire pixels at a mask's own pass fall on ground burned a day or more before | Round 9 |
| E71 | [what says how deep each stretch of the lit rim runs](74-e71-rim-depth.md) | **negative**: boosted trees on eleven features reach a within-window rank correlation of 0.21 and 0.10 on the holdout fires (gate 0.30); yesterday's run is the best single clue (0.13–0.24 on five fires); slope ahead and the right day's wind are at zero or below | all six incl. holdout, no model, 9,901 stretches of lit rim in 114 windows | slope −0.21…+0.09, wind −0.12…+0.05, advance −0.06…+0.24, trees +0.07…+0.23 (leave one fire out) | Round 9 |
| E72 | [the rings on a hundred unseen fires](75-e72-hundred-fires.md) | finding: out of sample the rim ring beats the plain ring on 96 fires of 100 and by more than 0.05 on 66 (gate: two thirds; fails by one); the effect is about half its six-fire size, levels are lower, and "no growth" wins cumulative IoU on 81 fires | 100 western-US FEDS fires 2016–2021, seeded sample, 12-hourly 125 m perimeters, 3,535 one-day forecasts, no model | tolerant F1 medians at one day: plain ring 0.40, rim ring 0.50 on yesterday's growth, 0.60 handed the area; margin +0.075 | Round 9 |
| E69 | [the model with its wind on the right day](76-e69-model-wind-right-day.md) | **negative**: moving the model's daily wind to the day it belongs to changes its score by at most 0.009 on any fire at any lead; the wrong clock was no handicap | all six incl. holdout, 5 seeds, default forecast mode, leads 1–3, against E66 seed for seed | mean change in tolerant F1 0.000 / +0.002 / +0.003 at one / two / three days; learned wind-strength gene within 0.044 | Round 9 |
| E73 | [the amount of growth on a hundred fires](77-e73-amount-hundred-fires.md) | mixed: weather helps say whether a fire grows tomorrow (AUC 0.894 against 0.864 on history; gate 0.03, passes by 0.001) and not how much (5.5 % better than "same as yesterday"; gate 10 %); every weather term has the expected sign | 100 FEDS fires, 3,144 fire-days, gridMET daily; fitted on 2016–2019, tested on 2020–2021 | "ranked by yesterday's growth" alone AUC 0.873; change in VPD / ERC / wind against change in growth +0.18 / +0.17 / +0.14 | Round 9 |
| E74 | [a ring that knows when not to grow](78-e74-gated-ring.md) | **negative**: a rim ring gated by the weather fit is at or above "no growth" on cumulative IoU on 2 fires of 37; handed the *true* growth it is on 17; adding fire helps only if about 49 % of the added cells are right and the ring places 39 % | 37 FEDS fires of 2020–2021 (1,261 days, quiet days included), fits from 56 fires of 2016–2019 | cumulative IoU medians: no growth 0.955, yesterday's growth 0.945, gated 0.951, trees + weather 0.953, true amount 0.959 | Round 9 |
| E75 | [forecasts as probability maps](79-e75-probability-rings.md) | **positive**: a per-cell burn probability read off a learned table of distance from the edge that moved beats "no growth" on Brier on 31 of 37 unseen fires (gate: 80 %, median 0.05; passes); the same ring as a 0/1 map loses on all 37 | 37 FEDS fires of 2020–2021, tables from 56 fires of 2016–2019, 1,261 days, no model | median Brier skill: whole perimeter +0.035, edge that moved +0.093, split by yesterday +0.130, by the weather fit +0.122; 0/1 ring −0.457 | Round 9 |
| E77 | [the six-fire pack on the satellite's clock](80-e77-restamp.md) | **re-stamped**: every time in the pack is 34 h later and the shift knobs are gone; stored reports reproduced digit for digit; the independent test set up to support the move (the hundred-fire weather fit applied to the pack at five day pairings) could not tell one day from another | all six incl. holdout; 128 windows (part A); 12 `nulls` and 7 model runs against stored reports (part B) | detection time minus our arrival, median: −0.5 to +1.1 h (was +33.5 to +35.1); weather's AUC gain −0.053 re-stamped, −0.039 old stamps (both below zero); daily weather signs right: 7 of 7 re-stamped, 4 of 7 old | Round 9 |
| E78 | [where the weather signal lives](81-e78-weather-where.md) | **negative**: weather does not help mainly on days a fire's history leaves open (the gain is the same on days history calls confidently). The fire-by-fire finding first reported (weather helps fires whose history is a poor guide, rank correlation −0.68) shared its noise between the two sides and is corrected in E79 to a weak tendency (−0.38) | 44 FEDS fires of 2020–2021, 1,279 days, E73's fits; the campaign's six beside them; no model | weather's Brier gain: sure quiet +0.008, open +0.015, sure grow +0.015 (no interval excludes zero; pooled +0.012, 8 %) | Round 9 |
| E79 | [use weather when the fire stops following its own record](82-e79-follow-the-leader.md) | **negative**: a forecaster that follows whichever fit has done better on the fire so far lands between the two and is worse than always using the weather; which fit is ahead does not last within a fire (11 of 23); corrects E78 | 44 FEDS fires of 2020–2021, 1,279 days; choices made out of fold on 56 fires of 2016–2019; no model | Brier: history 0.1498, history + weather 0.1374, follow the leader 0.1442, switch 0.1367; leader minus weather +0.0068 (+0.0020 to +0.0122) | Round 9 |
| E80 | [what the weather-aware fit uses](83-e80-weather-terms.md) | finding (gate fails): the weather's gain fades fast with the weather's age. A day old it keeps between none and half (−8 % on the test fires, 50 % on the training fires out of fold), three days old none; the five fast terms alone do at least as well as all fourteen, and changes carry more than levels, on both samples. Every "perfect weather forecast" result of the round is an upper bound | 44 FEDS fires of 2020–2021, 1,279 days; ten sets of weather terms in E73's fit; second sample: 56 training fires out of fold; no model | Brier on the test fires: history 0.1498; all weather 0.1374; fast only 0.1329; one day old 0.1507; three days old 0.1584 | Round 9 |
| E83 | [the probability table two and three days ahead](84-e83-table-leads.md) | **positive**: the distance table beats "no growth" on Brier on all 44 unseen fires at two days and at three (gate: 80 %, median 0.05; passes at both), a little better than at one day; skill rises from one day to two and is flat to three | 44 FEDS fires of 2020–2021, tables from 56 fires of 2016–2019, 1,411 forecasts per lead, no model | median Brier skill, table split by yesterday: +0.138 / +0.152 / +0.151 at one / two / three days; pooled table +0.117 / +0.136 / +0.144 | Round 9 |
| E84 | [yesterday's run in the probability table](85-e84-table-run.md) | **negative**: a table that also knows how far each stretch of the edge ran the day before (four classes) is no better out of sample than the split by "grew yesterday" (ahead on 24 of 44 fires, median gain +0.0025; gate 60 % and 0.01); within a fire-day the side that ran far burns more on 45 % of days and less on 42–43 % | 44 FEDS fires of 2020–2021, tables from 56 fires of 2016–2019, E83's forecasts, no model | median Brier skill at one / two / three days: by run +0.137 / +0.148 / +0.146; split by yesterday +0.138 / +0.152 / +0.151 | Round 9 |
| E85 | [a cell's surroundings in the probability table](86-e85-table-surround.md) | **negative**, with a ceiling: how surrounded a cell is by burned ground adds +0.0005 of skill out of sample (26 of 44 fires; gate 60 % and 0.01), how much moving edge is near it +0.0026 (36 of 44). A direction-blind forecast handed each day's true amount would reach +0.20 and handed the true depth as well +0.28: 0.72 of the error is which side burns | 44 FEDS fires of 2020–2021, tables from 56 fires of 2016–2019, E83's forecasts, no model; ceiling on both sets | median Brier skill at one day: reference +0.138, + surround +0.139, + rim near +0.141; oracle amount +0.203, oracle amount and depth +0.280 | Round 9 |
