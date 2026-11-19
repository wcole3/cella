# Which earlier conclusions depend on the truth's clock · AUDIT — of 112 conclusions in Rounds 1–8, 58 stand, 40 are about wind or weather and were learned on the wrong day, 14 are unclear

_Round 9 (2026-11-19) · a reading of the round reports and experiment files after [E67](70-e67-clock-and-weather.md), no runs · tickets DS-036, DS-035 · compiled by a delegated agent from the documents and from a grep of `cella_lib/examples/`; I have not re-checked each row against the code. Rows for E68, E69 name experiments that have since run; their results are in their own files._

**In short.** E67 found that every weather input was read about a day
and a half before the fire it was paired with. This file goes through
every numbered conclusion of Rounds 1 to 8 and sorts it: it stands (no
weather, or the same weather in both arms and the conclusion is not
about wind); it is about wind or weather and needs a re-run; or it is
unclear, which here means one of two things: the model on the wrong
day's wind against a null that reads no wind, or the containment
record, which is on real dates. The last column is the cheapest
re-test. Nothing here says what a re-test would show.

## Summary

112 conclusions classified: **58 STANDS, 40 WIND-DEPENDENT (re-run needed), 14 UNCLEAR.** Of the 14 unclear, 11 are the model set against a no-model null and 3 are the ICS-209 containment record; none is unclear for lack of reading.

The short version: everything the campaign learned by scoring wind, weather, the wind law or the wind-rotation gene against observed growth was learned on the wrong day and is open. Wind findings that involve no truth stand (E19 and E30a on synthetic grids, E37's model-side map, E10's mask-derived oracle, the source-against-source speed comparisons). What the campaign says about fuel, slope, stopping rules, the filter's machinery, the rings and the fire's own history stands. The model's scores against the rings carry a handicap nobody has measured yet (E69 is pre-registered for it).

How I applied the three classes:

- **STANDS**: no weather enters; or both arms share the same (misaligned) wind and the conclusion is not about wind; or the result is a property of the model alone (synthetic grid, or a map with no truth in it), so no mask is paired with weather.
- **WIND-DEPENDENT, RE-RUN NEEDED**: the conclusion is about wind or weather (direction, speed, source, rotation gene, wind law, hourly weather, moisture, temperature or rain schedule) and was scored against growth.
- **UNCLEAR**: two cases the task's definitions do not cover, both marked in the "Why" column.
  - *One-sided*: the model (run on wind a day and a half early) against a no-model null that reads no weather (Circle, persistence, rings). The null's number stands. E67 calls the model's side "a handicap of unknown size". I did not class these as STANDS because weather enters one arm only.
  - *Non-weather clock*: the ICS-209 containment record is keyed to real dates and was paired with mask labels that run 34 h early. Not weather, but the same clock error enters.

Three facts about tooling that set the "cheapest re-test" column (checked by grep in `cella_lib/examples/`, not by running anything):

1. `SMC_WIND_SHIFT_DAYS` and `SMC_WEATHER_SHIFT_H` exist only in `wildfire_smc` (Round 4 on). `wildfire_experiment.rs`, which Rounds 1-3 used, has no shift hook. "Shift copy" below means a scenario copy with each daily wind entry replaced by the next day's, which is what `knobs::apply_wind_shift_days` does in memory.
2. `SMC_WIND_SHIFT_DAYS` moves the scenario's daily ERA5 entries (`main.rs:431`, before the mode is chosen, so `map` and `nulls` modes get it too). `SMC_WEATHER_SHIFT_H` moves `weather.json` only (`main.rs:471`).
3. Neither knob reaches `station_hourly.json`. `nulls::station_vector_mean` and `station_wind_schedule` read the window's own bounds. So every station-wind re-test (E14, E15, E17, E22, E41's station variant, E46, E48) needs a small code change first.

Files read in full: `70-e67-clock-and-weather.md`; `round-1.md` to `round-8.md` (and `round-9.md` for context); `experiments/README.md`; `validation/README.md`; `validation/ANALYSIS.md`; `validation/TEST_PLAN.md` lines 1-515 (sections 1-8 and changelog entries v3.3-v3.7); experiment files E3, E5, E7, E9a, E9b, E9c, E10, the front-speed note, E12, E13, E14, E15, E17, E19, E20, E21, E22, E26, E37.

Skimmed (the "In short", the method, and the tables that decide a split): E41, E42, E43, E30a, E30, E30b, E53, E54, E55, E56, E57, E59, E60, E61, E62; one GLOSSARY entry.

Not opened, classified from the round reports and the index alone: E1, E2, E4, E6, E8, E11, E16, E16c, E18, E23, E24, E25, E27, E28, E31-E36, E38-E40, E44-E52, E58.

## 1. Table

| # | Round | Experiment(s) | Conclusion | Class | Why | Cheapest re-test |
|---|---|---|---|---|---|---|
| 1 | 1 | E1 | Best p0 is 0.12-0.30 and burn duration 5-10 per fire; both knobs matter. | STANDS | Arms differ only in p0 and duration, on the same wind. | none needed |
| 2 | 1 | E2 | Canopy cover as a density layer does not help. | STANDS | No weather in the change; same wind in both arms. | none needed |
| 3 | 1 | E3 | A daily p0 multiplier from ERA5 temperature never hurts and lifts Buck by 0.05 (kept). | WIND-DEPENDENT, RE-RUN NEEDED | Each day's weather is paired with that label-day's growth, which is the misaligned pairing. | E13's 3-seed arms with the schedule built one day later (shifted schedule file; no knob) |
| 4 | 1 | E3 | A rain factor fixes Bear's over-burn and starves Buck. | WIND-DEPENDENT, RE-RUN NEEDED | Same pairing as row 3. | same run as row 3, rain arm |
| 5 | 1 | E4 | A wider fuel-class spread does not help. | STANDS | No weather in the change. | none needed |
| 6 | 1 | E5 | Multiplying the daily wind by 2 or 4 does not improve the score (rejected). | WIND-DEPENDENT, RE-RUN NEEDED | About wind speed, scored against growth with the wrong day's wind. | E5 arms on a shift copy |
| 7 | 1 | E5 | Stronger wind makes the model's burn narrower (area ratio falls). | STANDS | A response of the model to wind strength; the truth's clock does not enter how much the model burns. | none needed |
| 8 | 1 | E6 | 4x ticks with p0 / 4 was not a fair test (redone as E11). | STANDS | No weather in the change. | none needed |
| 9 | 1 | E7 | Spotting costs 0.1-0.2 IoU by burning 2-4 times the area (rejected). | STANDS | The verdict rests on the amount burned. Embers did travel on the wrong day's wind; the write-up does not separate that, and raw results were not kept. | none needed |
| 10 | 1 | E8 | The union of seeds wins; the over-burn halo is the same on every seed. | STANDS | Seeds only. | none needed |
| 11 | 1 | round table | After tuning, the model still loses to the Circle on 3 of 4 calibration fires. | UNCLEAR | One-sided: the Circle reads no weather, the model ran on wind a day and a half early. | 3-seed verify on a shift copy |
| 12 | 1 | engine findings | p0 written after attach is ignored; the front cannot exceed one cell per tick. | STANDS | Code facts. | none needed |
| 13 | 2 | E9a | Code, converter and raster orientation agree on the wind convention (no bug). | STANDS | Code and raster check; no mask is paired with weather. | none needed |
| 14 | 2 | E9a, round-2 item 1 | "No result in the log was mis-winded"; "every score in Round 1 stands". | WIND-DEPENDENT, RE-RUN NEEDED | True of the direction convention only. E67 shows every run had the wind of the wrong day. | none: needs rewording, not a run |
| 15 | 2 | E9b | At ERA5 speeds wind is inert: rotations and wind-off score within 0.02 of each other. | WIND-DEPENDENT, RE-RUN NEEDED | A sensitivity to wind measured as IoU against growth, with the wrong day's wind. E19 (synthetic, stands) supports a weak response independently. | E9b x1 arms (unrotated, wind off) on a shift copy |
| 16 | 2 | E9b | At x5 no single rotation wins on every fire, so there is no constant convention error. | WIND-DEPENDENT, RE-RUN NEEDED | With the wrong day's wind no rotation should win whatever the convention, so this test could not have shown an error. "No bug" now rests on E9a alone. | E9b x5 arms on a shift copy |
| 17 | 2 | E9b, E9c | Chimney wants a 3-5 m/s westward wind (plateau at rotations 225-300, 0.50-0.57) that ERA5 does not contain; ERA5 is wrong on Chimney's run days. | WIND-DEPENDENT, RE-RUN NEEDED | Direction and source judged against growth on the wrong day. | E9c sweep on a shift copy |
| 18 | 2 | E10 | With perfect daily direction the kernel gains at most +0.08 (Chimney) and loses on Bear and Buck. | STANDS | The oracle direction is read from the masks, so it is on the truth's own clock. Only the ERA5 control column and the calm-day fallback used the misaligned wind. | none needed |
| 19 | 2 | front-speed note | Real fronts exceed 1.5 km/day on the days that carry 80-98 % of the area on Brattain, Chimney and Ferguson. | STANDS | Masks only. | none needed |
| 20 | 2 | E12 | Observed elongations: Brattain 2.70, Bear 2.30, Chimney 1.56, Buck 1.02. | STANDS | Masks only. | none needed |
| 21 | 2 | E12 | The model draws Brattain as a disc (1.05). | UNCLEAR | One-sided: the model's shape comes from a run on the wrong day's wind. E19 gives reason to expect little change; it was not checked on the right day. | covered by row 57's re-test |
| 22 | 2 | E12 | Real growth is unrelated or opposed to the ERA5 wind (Bear 92 deg, Chimney 128 deg); on Bear the ERA5 direction is "actively misleading". | WIND-DEPENDENT, RE-RUN NEEDED | Each day's growth direction is compared with that label-day's wind. | recompute E12's truth-against-wind angles with the wind one entry later (no model run) |
| 23 | 2 | E11/E11b, E6, E13 (rate half) | p0 x ticks is one knob; more ticks per day does not help. | STANDS | Not about wind; arms share the wind. | none needed |
| 24 | 2 | E13 | The temperature schedule holds at 3 seeds: +0.06 on Buck (kept). | WIND-DEPENDENT, RE-RUN NEEDED | As row 3. | as row 3 |
| 25 | 2 | round-2 item 2 | Wind input, not wind maths, is the weak link. | WIND-DEPENDENT, RE-RUN NEEDED | The "maths" half rests on E9a (stands). The "input is too weak and wrong on Chimney" half rests on rows 15-17. | as rows 15-17 |
| 26 | 2 | round-2 item 4 | Time-varying drivers are the lever. | WIND-DEPENDENT, RE-RUN NEEDED | Rests on E13's temperature gain. | as row 3 |
| 27 | 2 | round-2 item 5 | Shape diagnostics catch what IoU hides. | STANDS | A method point. | none needed |
| 28 | 3 | E14 | Hourly station wind is not a drop-in improvement (flat on Chimney, 0.02-0.04 worse elsewhere); a valley airport is not the wind on the fire. | WIND-DEPENDENT, RE-RUN NEEDED | A comparison of wind sources, both read a day and a half early. For an hourly record 34 h is also 10 h of day/night phase. | E14 arms with station rows read 34 h later (needs a station shift path) |
| 29 | 3 | E15 | Periodic damping (hourly moisture, night) cannot cap the burn: restore p0 and the area explodes again. | STANDS | The argument is about total burned area, which does not depend on which hours are paired with which growth. | none needed |
| 30 | 3 | E15 | Hourly moisture damping gives no score gain over the undamped control (rejected as tested). | WIND-DEPENDENT, RE-RUN NEEDED | Moisture from station humidity and temperature, read 34 h early. | with row 28 |
| 31 | 3 | E16 | Patchy fuel does nothing; a steady decay gains 0.07-0.14 and gets the area right. | STANDS | No weather in the change. | none needed |
| 32 | 3 | E16c | One global decay holds on Pier (+0.14) and not on Ferguson. | STANDS | No weather in the change. | none needed |
| 33 | 3 | E19 | On a flat synthetic grid p0 sets the front speed and wind changes it by 5-10 %. | STANDS | No fire, no truth, no real weather. | none needed |
| 34 | 3 | E17 | Moisture x decay equals decay alone on mean IoU and improves the final-day map (kept). | WIND-DEPENDENT, RE-RUN NEEDED | The moisture term's worth was judged with misaligned humidity and temperature. | E17's two headline rows with station rows read 34 h later |
| 35 | 3 | E18, E23 | Fire-line agents strangle the fire or are ignored. | STANDS | No weather in the change. | none needed |
| 36 | 3 | E20 | Three of four searches agree on a decay of 2.5-3.7 days and burn duration 15-16; the median recipe lifts Pier to 0.51; fuel ratios do not transfer. | STANDS | Not about wind; all four searches used the same wind input. (The transfer table's comparison columns used different wind inputs.) | none needed |
| 37 | 3 | E20 | Every search turned the station wind down (x0.15-0.77); three of four switched moisture off. | WIND-DEPENDENT, RE-RUN NEEDED | Weights for wind and moisture, fitted against growth on the wrong day's weather. | low value: E20 is retired as a forecaster (E36); see row 45 for the same gene in the filter |
| 38 | 3 | E21 | ICS-209 percent-contained cannot replace the decay (0-13 % by day 4), so the decay is not suppression. | UNCLEAR | Non-weather clock: `containment.json` is in hours since scenario t0 on real dates; the masks' labels run 34 h early. The documents do not say what the day-4/7/10/15 figures become. | re-tabulate `containment.json` at label + 34 h (a table, no run) |
| 39 | 3 | E22 | Moving ticks to windy hours is invisible at daily truth (within 0.02). | WIND-DEPENDENT, RE-RUN NEEDED | Hourly station wind drives the clock, on the wrong day. | E22's normalised arms with station rows read 34 h later |
| 40 | 3 | E22b | Adding ticks on windy hours burns more (area x1.5-3.6): E11 again. | STANDS | The effect is the number of ticks, as in E11. | none needed |
| 41 | 3 | round table | Five of six fires still lose to the Circle. | UNCLEAR | One-sided, as row 11. | E20-transfer or E17 recipe on a shift copy |
| 42 | 4 | E24 | A 32-member map from an untuned prior ties tuned single runs and is better calibrated. | STANDS | Arms share the wind; not about wind. | none needed |
| 43 | 4 | E25 | Learning from each day's mask adds 0.05-0.21 forecast IoU on every fire. | STANDS | Arms share the wind; not about wind. | none needed |
| 44 | 4 | E25, round-4 item 3 | With the state corrected daily the filter settles on a decay of 5-20 days, not E20's 3. | STANDS | Not about wind. | none needed |
| 45 | 4 | E25, round-4 item 3 | ...and on a wind multiplier near 1, not E20's "wind off". | WIND-DEPENDENT, RE-RUN NEEDED | A learned wind multiplier, selected against growth on the wrong day's wind. | E33 twin with `SMC_WIND_SHIFT_DAYS=1`, read `wind_scale_mean` |
| 46 | 4 | E26 | Terrain-downscaled wind changes scores by 0.01 (null). | WIND-DEPENDENT, RE-RUN NEEDED | A per-cell wind built from the misaligned daily wind. | E26's plain arms on a shift copy |
| 47 | 4 | E27 | Painted retardant is a fence or nothing. | STANDS | No weather in the change. | none needed |
| 48 | 4 | E28, E31 | The containment operator does the decay's job; the generic engine replicates it; E28's Bear gain was noise. | STANDS | No weather in the change. | none needed |
| 49 | 4 | round table | The ensemble is within 0.03-0.07 of the Circle on five fires and above it on Chimney. | UNCLEAR | One-sided, as row 11. | E33 twin with `SMC_WIND_SHIFT_DAYS=1` (same run as row 45) |
| 50 | 5 | E33 | The run-to-run noise is sd 0.015 or less on five fires and 0.039 on Buck. | STANDS | One configuration, seeds only. It is the bar for runs on the old clock. | none needed |
| 51 | 5 | E32 | 32 members is the knee. | STANDS | Arms share the wind. | none needed |
| 52 | 5 | E34 | The filter's operators sit on a plateau. | STANDS | Arms share the wind. | none needed |
| 53 | 5 | E35 | Never narrow the prior. | STANDS | Arms share the wind. | none needed |
| 54 | 5 | E36 | The filter beats an offline fit on every fire by 0.025-0.104. | STANDS | Arms share the wind. | none needed |
| 55 | 5 | E38 | `immigrant_reset` repairs lock-in (+0.105 on the locked seed). | STANDS | Arms share the wind. | none needed |
| 56 | 5 | E37 | Across the knob space the model's large fires are round, and raising the wind multiplier makes fires bigger and rounder ("a speed knob, not a shape knob"). | STANDS | A map of the model alone, with no objective; no mask is paired with weather. | none needed |
| 57 | 5 | E37 | The observed day-5 shapes of Brattain, Ferguson and Pier lie outside what the model can reach. | UNCLEAR | One-sided: observed shape (masks) against a reach computed under label-days 0-5 of wind. | `exp_r5_illuminate.py` map with `SMC_WIND_SHIFT_DAYS=1` |
| 58 | 6 | E41 | A wind-oriented Ellipse beats the Circle on Brattain (+0.019) and Ferguson (+0.131) and loses on Bear and Chimney; the signal is the sign, not the stretch. | WIND-DEPENDENT, RE-RUN NEEDED | A null built from each window's ERA5 (or station) wind, on the wrong day. | `exp_r6_ellipse.py` (deterministic) with `SMC_WIND_SHIFT_DAYS=1`; its station variant needs a shift path |
| 59 | 6 | E41 | Decision: point the kernel work (E30) at the direction of the wind response. | WIND-DEPENDENT, RE-RUN NEEDED | Follows from row 58. | as row 58 |
| 60 | 6 | E42 | The learned p0 falls on Bear and Buck and rises on Ferguson and Pier. | STANDS | A read of E33's runs; not about wind. | none needed |
| 61 | 6 | E42 | The learned wind multiplier is not flat: it rises from day 1 to day 5 on five of six fires. | WIND-DEPENDENT, RE-RUN NEEDED | The posterior of a wind gene. | same run as row 45 |
| 62 | 6 | E42 | The model reaches 50 % contained 13.4 days (Bear) and 17.9 days (Buck) before ICS-209 does. | UNCLEAR | Non-weather clock: ICS-209 on real dates against model days tied to labels 34 h early. The offset enters the lead directly. | `exp_r6_posterior.py` with ICS-209 hours moved 34 h (analysis only) |
| 63 | 6 | E39 | The gated immigrant reset protects Pier and fires too late on Buck (rejected). | STANDS | Arms share the wind. | none needed |
| 64 | 6 | E40/E40b | State correction beats E33 by more than sd on every fire. | STANDS | Arms share the wind. | none needed |
| 65 | 6 | E40/E40b | ...but loses to lagged persistence by 0.3-0.4 (0.10-0.25 for E40b). | UNCLEAR | One-sided. Also read with E58: the grid was never rebuilt. | superseded by rows 104 and 105 |
| 66 | 6 | E43 | Spotting genes bring Ferguson (robustly) and Pier (fragile) inside the reachable shapes, not Brattain. | WIND-DEPENDENT, RE-RUN NEEDED | The added reach is wind-aligned spotting under label-days' wind, set against the observed shape. | `exp_r6_spot_illuminate.py` and the replay with `SMC_WIND_SHIFT_DAYS=1` |
| 67 | 6 | E30a | On a flat grid the arrival kernel with the rear-focus law matches Anderson's length-to-breadth within about 5 % up to 1.5; two errors found and fixed. | STANDS | Synthetic grid. The "operating range up to 1.3" uses the range of ERA5 daily speeds, which moving entries by a day does not change. | none needed |
| 68 | 6 | E30 | Dropped in as-is, the arrival kernel with the rear-focus law loses to E33 on 5 of 6 fires (rejected as tested). | WIND-DEPENDENT, RE-RUN NEEDED | The arms differ in the wind law, tested on the wrong day's wind. | `exp_r6_arrival_fires.py` arms and the E33 twin with `SMC_WIND_SHIFT_DAYS=1` |
| 69 | 6 | E30 | Diagnosis: p0 is a probability under the Bernoulli rule and a rate under the arrival rule, so an unchanged gene range means slower fires. | STANDS | A code fact. | none needed |
| 70 | 6 | E30b | Arm A (4x clock, wider prior) is not enough; Arm B (plus the `wind_rot_deg` gene) beats or ties E33 on all six, one seed. | WIND-DEPENDENT, RE-RUN NEEDED | The gene rotates the wrong day's wind. | superseded by row 74's re-test |
| 71 | 6 | E30b | Reading: the gain is angular diversity hedging a noisy daily bearing; learned rotations stay small (9-44 deg). | WIND-DEPENDENT, RE-RUN NEEDED | A mechanism claim about wind direction. | as row 77 |
| 72 | 6 | tooling | Parallel stepping is 11.4 % faster for batches (no default changed); reports carry a binary stamp. | STANDS | No fire data. | none needed |
| 73 | 7 | E48 | ERA5 and the station disagree by 83-139 deg on the Brattain windows that carry 50.6 % of the burned area; Arm A misses downwind there; the gene cuts the miss by 42-45 %. | WIND-DEPENDENT, RE-RUN NEEDED | Each window's wind is paired with that window's growth. | `exp_r7_e48.py` with the ERA5 shift; the station side needs a shift path |
| 74 | 7 | E44 | Five-seed Arm B beats E33 on Brattain, Chimney and Ferguson, ties Bear, and loses Pier by 4.60 sd: the stop rule trips. | WIND-DEPENDENT, RE-RUN NEEDED | Arm B is a wind law plus a wind-rotation gene; both arms ran on the wrong day's wind. | E44's Arm B and the E33 twin, five seeds, `SMC_WIND_SHIFT_DAYS=1` |
| 75 | 7 | E44 (E37b at 4x) | The 4x clock restores illumination coverage; only Ferguson newly enters the wedge, by 0.01. | WIND-DEPENDENT, RE-RUN NEEDED | Reach of the rear-focus wind law under label-days' wind. | the E37b map with `SMC_WIND_SHIFT_DAYS=1` |
| 76 | 7 | E44 (nulls table) | Arm B beats the Circle on two of six fires and the Ellipse on one; E33 beats the Circle on one. | UNCLEAR | One-sided against the Circle. The Ellipse bar is itself row 58. | falls out of row 74's re-test |
| 77 | 7 | E45 | The gene's mechanism is fire-specific: frozen mutation ties on four fires; a 20 deg range loses on three. | WIND-DEPENDENT, RE-RUN NEEDED | Ablations of a wind-rotation gene on the wrong day's wind. | only if row 74 changes: E45's two arms with the shift |
| 78 | 7 | E45 | With mutation off the gene's spread still collapses through resampling, so a narrowing spread does not show learning. | STANDS | A property of the filter's selection, whatever it selects against. | none needed |
| 79 | 7 | E46 | Station wind as the driver is fire-specific: +9.41 sd on Ferguson without the gene; breaks Chimney (-4.28 sd) unless the gene is added (+5.25 sd). | WIND-DEPENDENT, RE-RUN NEEDED | A comparison of wind sources and a rotation gene, on the wrong day. | E46's three arms with both sources shifted (station needs a shift path) |
| 80 | 7 | E46 (post-hoc) | ERA5's daily wind is a domain-and-time vector mean and the station's a point mean; station speed is at or above ERA5's (10.19x on Ferguson). | STANDS | Weather against weather on the same real clock; no mask. | none needed |
| 81 | 7 | E49 | The containment operator scales correctly under the 4x clock; the growth-floor sweep is byte-identical; Chimney's low contained fraction was one seed. | STANDS | No weather in the question. | none needed |
| 82 | 7 | E49 | The ICS-209 lead is unchanged under the 4x clock (Bear 13.0, Buck 17.4, Chimney 8.7 days). | UNCLEAR | Non-weather clock, as row 62. | as row 62 |
| 83 | 7 | promotion decision | Arm B is not promoted; the Bernoulli configuration stays recommended; E47 does not run. | WIND-DEPENDENT, RE-RUN NEEDED | Both conditions (E44's stop rule; a one-sentence mechanism from E45 or E46) are wind experiments on the wrong day. | as row 74 |
| 84 | 8 | E50 | Unburnable cells handicap the model only on Brattain; the fuel layers post-date the fires. | STANDS | E67 lists it as standing; no weather. | none needed |
| 85 | 8 | E51 | The fuel map's pattern is worth nothing on five fires and 0.016 on Pier. | STANDS | Arms share the wind. | none needed |
| 86 | 8 | E52 | The pre-fire map ties uniform fuel everywhere; Pier's gain was the scar. | STANDS | Arms share the wind. | none needed |
| 87 | 8 | E53 | Cumulative IoU cannot see placement: yesterday's map scores 0.88-0.96. | STANDS | Masks only. | none needed |
| 88 | 8 | E53 | The recommended model overlaps 1-8 % of new fire against the plain ring's 17-28 %. | UNCLEAR | One-sided. Also read with E58's correction. | superseded by row 105 |
| 89 | 8 | E54 part 2 | Handed the true area, the ensemble's score moves by -0.04 to +0.03: the gap to the Circle is shape, not amount. | STANDS | The same runs scored two ways. | none needed |
| 90 | 8 | E54 | The model's slope term hurts on Bear, Buck and Pier; the fuel term is neutral to slightly negative. | STANDS | These rungs read no weather. | none needed |
| 91 | 8 | E54 | The wind rung (E41 ellipse, ERA5 daily) gains 0.13 on Ferguson and hurts Bear and Chimney: "wind is fire-specific". | WIND-DEPENDENT, RE-RUN NEEDED | E67: open again. | lagged form: E68 (pre-registered, includes `wind`); from-ignition form: `exp_r8_e54.py` ladder with `SMC_WIND_SHIFT_DAYS=1` |
| 92 | 8 | E54 | Slope, fuel and wind multiplied together are worse than the best single one on every fire. | WIND-DEPENDENT, RE-RUN NEEDED | The product includes the wind term. | same deterministic run as row 91 |
| 93 | 8 | E55 | Rothermel fuel-only and fuel-plus-slope rungs do not beat a plain ring from yesterday's perimeter. | STANDS | No wind in these rungs. E55's moisture is a fixed scenario (D2L2, D1L1), not read from weather, so in E55 only the wind term depends on the clock (E67's table says "its wind and moisture terms"). | none needed |
| 94 | 8 | E55 | Rothermel rungs with the daily wind (`ros_wind`, `ros`, `ros_onefuel`) do not pass either; they help Ferguson and hurt Pier. | WIND-DEPENDENT, RE-RUN NEEDED | E67: open again for the wind term. The `ros` rung is also the "Rothermel rates" column of round-8's published-results table. | E68 (`rim_ros`); whole-perimeter `ros` via `exp_r8_e55.py` with `SMC_WIND_SHIFT_DAYS=1` |
| 95 | 8 | E55 | Chimney's post-fire fuel map is worth 0.05-0.13 and the gain goes with one fuel everywhere. | STANDS | Seen on the no-wind rungs; `ros` and `ros_onefuel` share the same wind. | none needed |
| 96 | 8 | E56 | No hourly rung (3 km wind, gusts, dead fuel moisture, wind per cell) beats the plain ring on more than one of five fires. | WIND-DEPENDENT, RE-RUN NEEDED | E67: open again. | E68 (`weather.json` read 34 h later) |
| 97 | 8 | E56 | Hour-by-hour wind adds nothing over the day's mean (within 0.01 on five fires, -0.04 on Pier); Ferguson's wind gain is a steady drift. | WIND-DEPENDENT, RE-RUN NEEDED | About wind resolution, on the wrong day. | `hwind` against `hday` at +34 h (both read `weather.json`). Not `rim_hwind` against `rim_wind`: E68 moves those by 34 h and 24 h, so they no longer cover the same hours |
| 98 | 8 | E56 | Earlier ERA5 wind results were not artefacts of ERA5: the same rungs on HRRR's daily mean score within 0.03. | WIND-DEPENDENT, RE-RUN NEEDED | Two sources agreeing with each other on the wrong day says nothing about either against growth. | `hday` against `wind` under E68's shifts |
| 99 | 8 | E56 (input table) | ERA5's daily speed is about a third of HRRR's mean hourly speed on Ferguson and Pier; the two sources' day directions differ by over 45 deg on 0-63 % of windows. | STANDS | Weather against weather; no mask. | none needed |
| 100 | 8 | E57 | A ring grown from yesterday's new fire beats the plain ring on all six fires; 81-100 % of new fire is nearest yesterday's new fire; growth direction persists on five. | STANDS | Masks only (E67 lists the rings as standing). | none needed |
| 101 | 8 | E57 | Growth follows the day's wind on one fire of six (Ferguson). | WIND-DEPENDENT, RE-RUN NEEDED | A direction count against the label-day's HRRR and ERA5 wind. E67's table does not list it. | `exp_r8_e57.py` direction count with both shifts (no forecaster) |
| 102 | 8 | E57 | New fire lies uphill of the nearest perimeter by 6-17 points more than a ring's on three fires. | STANDS | Masks and elevation only. | none needed |
| 103 | 8 | E58 | Void: "state correction" never rebuilt a member's grid. | STANDS | A code fact. | none needed |
| 104 | 8 | E59 | Among model arms, rebuilding from yesterday's perimeter with only the moving rim alight is far better than lighting the whole rim or the old setting. | STANDS | The arms share the wind; the conclusion is about the starting state. | none needed |
| 105 | 8 | E59 | The rebuilt model is above the plain ring on five of six fires and at 85-99 % of the active ring; handed the area it equals the ring, so "its own spread rule adds no placement skill beyond the flank". | UNCLEAR | One-sided. E67: "the rings stand; the model was run with a handicap of unknown size". | E69 (pre-registered, `exp_r9_e69.py`) |
| 106 | 8 | E60 | From the moving rim, slope and the Rothermel fuel and fuel-plus-slope rungs do not pass (slope +0.04-0.05 on Brattain and Chimney, -0.03 to -0.06 on Bear); Buck's earlier gain was the flank. | STANDS | These rungs read no weather. Buck's gain was already there on E55's no-wind `ros_fuel` (+0.093). | none needed |
| 107 | 8 | E60 | From the moving rim, the wind rungs (`rim_wind`, `rim_ros`, `rim_hwind`, `rim_ros_hm`) add nothing: "wind is not a day-scale placement input"; +0.016 on Ferguson. | WIND-DEPENDENT, RE-RUN NEEDED | E67: open again for wind. | E68 |
| 108 | 8 | E60 decision, round-8 configuration | No wind, hourly weather or wind-driven spread rate goes into the model; DS-010 and DS-012 closed on these gates. | WIND-DEPENDENT, RE-RUN NEEDED | The gates that failed were rows 91, 94, 96 and 107. (The rebuilt-plus-moving-rim default itself rests on row 104 and stands.) | E68 |
| 109 | 8 | E61 | The rim ring holds for three days (0.67-0.87 to 0.60-0.86); 79-100 % of three days' growth lies nearer the rim that moved. | STANDS | Masks only. | none needed |
| 110 | 8 | E61 | The model's lead over the plain ring is gone by day three and Bear fails the gate at every lead; it burns 1.0-3.5 times the real growth, and "the same growth as yesterday" guesses the amount better. | UNCLEAR | One-sided, as row 105. | E69 |
| 111 | 8 | E62 | "The last perimeter seen" scores above both published numbers on these fires. | STANDS | Masks against published numbers. | none needed |
| 112 | 8 | E62 | Under the neural-CA protocol ours is below on all six fires; under PyTorchFire's it is above on Bear and level on Pier. | UNCLEAR | One-sided: ours ran on wind a day and a half early. E67 notes the published models may share the misalignment and that their code was not checked. | E62's arms with `SMC_WIND_SHIFT_DAYS=1`; read the papers' date pairing |

## 2. The wind-dependent conclusions that matter most

Ranked by how much each bears on the current recommendation or on a stated known limit.

1. **"No wind or weather-driven rate places new fire, so wind stays out of the model" (rows 91, 94, 96, 97, 107, 108; E54, E55, E56, E60).** This is the rule that closed DS-010 and DS-012 and fixed the default forecast mode as rate-free. All four gates read the weather a day and a half early. E68 is pre-registered for exactly this.
2. **The Round 7 promotion decision (rows 74, 77, 79, 83; E44, E45, E46).** "Arm B rejected as tested" is why the recommended kernel is still Bernoulli and why E47 never ran. The thing compared is a wind law plus a wind-rotation gene, and both mechanism tests are about wind direction or wind source. The stop rule tripped on Pier alone.
3. **"The daily ERA5 wind is weak and sometimes points the wrong way" (rows 15, 17, 22, 58, 73, 91; E9b, E9c, E12, E41, E48, E54).** This is a stated known limit in README and ANALYSIS. Every "points the wrong way" finding compared a label-day's wind with that label-day's growth. "Weak" as a speed is not in doubt (row 99 stands); "wrong direction" is.
4. **"Growth follows the day's wind on one fire of six" (row 101; E57).** ANALYSIS uses it to explain why "every wind test read like a coin flip". E67 gives a different explanation for the same coin flip, and E67's own table of affected results does not list this count.
5. **"Wind carries the sign, not the stretch" (rows 58, 59; E41).** It retargeted the kernel work, and the E41 ellipse is the shape used by every later wind rung (E54 `wind`, E56 `hday`/`hwind`, E60 `rim_wind`) and as a bar in E44.
6. **"Hour by hour adds nothing over the day's mean" and "not an artefact of ERA5" (rows 97, 98; E56).** These closed the question of whether a better wind source or finer time would help. Note for the re-test: E68 shifts the daily wind by 24 h and the hourly by 34 h, so only the two rungs that both read `weather.json` compare resolution cleanly.
7. **"Spotting lifts the shape limit for Ferguson, maybe Pier, not Brattain" (row 66; E43), with row 57 (E37, UNCLEAR) beside it.** Both are in README's known limits. The model-side finding that large fires come out round stands (row 56); which observed fires fall outside is the part that used the wrong days' wind.
8. **The early weather-driver verdicts (rows 3, 24, 28, 30, 34, 39, 46; E3/E13, E14, E15, E17, E22, E26).** None is in the current configuration, so this is last. They are the record behind "station wind is no better than ERA5", "hourly moisture earns nothing at daily truth" and "the temperature schedule is the first physics win". The station ones cannot be re-run until a shift reaches `station_hourly.json`.

Not wind-dependent in the task's sense, but it bears on the default more directly than anything above: the model-against-ring verdicts of E59 and E61 (rows 105, 110, UNCLEAR). E69 is pre-registered to measure the handicap. Its pre-registration records one look before the predictions were written (Brattain, seed 0): tolerant F1 at leads 1/2/3 of 0.637/0.547/0.511 on the old clock against 0.638/0.553/0.521 with the wind one day later (TEST_PLAN.md lines 304-309). One fire, one seed.

## 3. Statements in README.md, ANALYSIS.md and TEST_PLAN.md sections 1-8 that are now false or need a caveat

### validation/README.md

README's "Current status" already reports E67 (lines 78-86). These remain:

- **Lines 84-86**, incomplete: "Results that compare masks with masks stand; the verdicts on wind (E54, E56, E60) are being re-run". E67's own table also opens E55's wind term and "anything about wind direction, station wind or wind rotation (Rounds 6 and 7)", and says the model in E57/E59/E61 "was run with a handicap of unknown size". E57's direction count is affected too (row 101).
- **Lines 48-51**, needs a caveat: "Round 6 and 7 tested an arrival-time spread kernel with a learned wind-direction gene ("Arm B"). It was **rejected as tested**: it loses to the recommended configuration on Pier by 4.60 sd". The test was of a wind law and a wind-direction gene on the wrong day's wind.
- **Lines 55-58, 61-66, 72-75**, need a caveat: "It is the first configuration to place new fire better than a plain ring round yesterday's perimeter (five of six fires). It still sits level with or under a ring grown from the moving edge"; "it is gone by the third day, and on Bear the model is under the plain ring at every lead"; "A forecaster with no model in it matches the model (E63, Round 9)". In each the model ran on wind a day and a half early and the ring read none.
- **Lines 89-90**, two points: "Known limits: the daily ERA5 wind input is weak, was read a day early (above), and sometimes points the wrong way". "A day early" understates lines 81-82 of the same file ("a day and a half"). "Sometimes points the wrong way" rests on comparisons made on the old clock (item 3 of the ranked list).
- **Lines 90-92**, needs a caveat: "the model cannot draw the long, thin shapes of Brattain, Ferguson and Pier at their size (spotting lifts this for Ferguson, and maybe Pier, not Brattain)". Rows 57 and 66.
- **Lines 190-191**, needs a caveat: "Round 2 spent a day proving our wind math right and our ERA5 daily-mean input wrong." The "input wrong" half was judged on the old clock.
- **History section (lines 348 on).** It is labelled "as recorded at the time" (lines 350-352), so these are for a note, not a correction:
  - Lines 386-389, now false on timing: "all agree, so the validation runs were never mis-winded. What the audit did find: ERA5 daily domain-mean winds (0.1-3 m/s) leave the wind kernel inert, and on Chimney 2016 they point the wrong way on the run days".
  - Lines 397-398: "the nearest airports are 40-70 km off the fire and score no better than ERA5."
  - Lines 427-429: "Terrain wind (`cella_lib::wildfire::wind_field`, E26) and painted retardant (`set_density`, E27) are in place but null/negative".
  - Lines 468-469: "Wind's shape signal is mostly the *sign* (which end is the front), not the stretch."
  - Lines 478-482: the Round 7 summary of E44-E46.

### validation/ANALYSIS.md

ANALYSIS.md does not mention E67, FEDS or the clock anywhere (grep for "E67", "34 h", "FEDS", "day and a half" finds nothing). It stops at Round 8. So "Where things stand now" has no clock item, and these lines are uncaveated:

- **Lines 121-124**, now false: "For each one we give the simulator exactly what was known at the start — where the fire began, the terrain, the vegetation, and the wind each day". The wind given for each day was the wind of about a day and a half earlier.
- **Lines 809-810**, now false as stated: "So wind stays out of the model, and "the weather input was too crude" is no longer an available explanation." E67 reopens E56 and E60.
- **Lines 820-824**, needs a caveat: "at a one-day scale these fires mostly did not travel downwind: only Ferguson's growth followed the day's wind, and on three fires growth ran against or across it more often than with it. That is why every wind test read like a coin flip." Row 101; E67 offers the clock as the reason.
- **Lines 873-876**, needs a caveat: "Wind helps nowhere at a one-day scale, not even on the fire whose growth points downwind. The plain conclusion: at one day and 375 m, knowing which part of the fire is alive is nearly everything these inputs can tell you."
- **Lines 901-903**, needs a caveat: "The work moved to the inputs that should say where: slope, real spread rates per fuel type, and wind at finer scale. All three failed the test." Slope and the fuel-only rates stand; wind does not yet.
- **Lines 57-58**: "the daily wind input is weak and sometimes points the wrong way [5a]."
- **Lines 65-67**: "**The latest test failed.** A new spread rule with a learned wind direction (Round 7) lost on Pier under a rule written before the run, so it was not adopted."
- **Lines 77-78**: "Its slope rule makes shapes worse, its wind input is wrong on some fires, and its fuel map adds nothing [5g]."
- **Lines 79-83**: "**Better physics and better weather did not fix "where".**" through "so neither went into the model [5g]."
- **Lines 86-87**: "Nearly all new fire is next to yesterday's new fire, and little of it goes downwind [5g]." The first half stands; the second is row 101.
- **Lines 94-96**: "Adding slope, wind or textbook spread speeds on top of the moving edge did not improve it, so they stay out [5g]."
- **Lines 307-311**: "**The bright spot — wind direction is real signal.**" through "evidence the model's wind physics contributes something even before tuning."
- **Lines 333-337**: "rotating that wind by 90°, 180°, or switching it off changes the scores by less than the dice noise. And on Chimney 2016 the newspapers describe hard easterly gusts driving the fire west on the days it ran, while the daily average says a light wind from the south-west."
- **Lines 359-361**: "The one such input we have (a daily temperature proxy) is already worth +0.06 on Buck 2017 and never hurts".
- **Lines 368-370**: "Used as a drop-in for the wind, it scored the same or a little worse".
- **Lines 452-455**: "We also built a proper terrain wind (air squeezed over ridges speeds up, valleys steer it) and found it changes nothing yet".
- **Lines 520-522**: "wind tells the model *which way* a fire is likely to run, but at these gentle wind speeds it says almost nothing about *how much longer* than wide the fire should be."
- **Lines 613-615**: "**The new configuration is not promoted. The model we already had remains the recommendation.**" With lines 626-633 on the station-wind test.
- **Lines 764-768**: "*Wind is right on some fires and wrong on others.*" through "One wind reading a day for a whole fire is sometimes pointing the wrong way."
- **Lines 943-951** (checklist item 6), needs an addition: it lists convention, units, height and averaging for a weather feed and says nothing about what time the truth is on.

### validation/TEST_PLAN.md, sections 1-8

- **Lines 261-264 (section 8, rule 6)**, out of step with the changelog. Rule 6 reads "Weather inputs are inspected before they are compared (§2.1)..." and has no clock clause. The v3.4 changelog entry (lines 458-462) says of rule 6: "Added to it now: **the time base of the truth is checked against an independent source before any weather is paired with it.**" E67's write-up says the same. The rule's own text was not changed.
- **Lines 53-55 and 96-97 (section 2.1)**, need an addition: the eight-item list a weather-driven result must pass ("A weather-driven score quoted without these answers on file is a pre-registration violation") has no item on the truth's time base.
- **Lines 89-94 (section 2.1, item 8)**, need a caveat: the "two cheap sanity experiments" are the rotation test ("a rotated schedule must *not* beat the unrotated one") and E12's alignment ("mean |observed growth direction − wind| should sit well below the 90° of "no relationship" on wind-driven fires"). Both pair a label-day's wind with that label-day's growth, so on the old clock neither can pass or fail for the right reason (rows 16 and 22).
- **Lines 48-52 (section 2.1)**, need a caveat: "Round 2 of [experiments/](experiments/README.md) found that our wind maths was right and our wind *input* was the problem: ERA5 daily domain means at 0.1–3 m/s leave the wind kernel inert, and on Chimney 2016 they point the opposite way to the gusts that actually drove the fire."
- **Lines 73-75 (section 2.1, item 4)**: "(Chimney: mean 1 m/s from the south-west; reported easterly gusts on the run days)". Which ERA5 entries are "the run days" depends on the clock.
- **Lines 199-201 (section 5)**, need a caveat: "The one exception, Chimney 2016, was the fastest wind-driven fire in the set: where real spread is strongly directional, even the uncalibrated wind kernel adds spatial signal." An attribution to wind made with the wrong day's wind.
- **Line 231 (section 7)**, minor: "T0: over-spread on low-wind days (no fuel moisture)". Any check of this hypothesis pairs days with wind and needs the shift.

Not a clock matter, seen in passing: README.md line 33 still says "As of the latest round (Round 7, 2026-09-23/25)" above a status list that runs to Round 9.
