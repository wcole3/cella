# E77 — the six-fire pack on the satellite's clock · ADOPTED — every time in the pack is now 34 hours later and the three shift knobs are gone; the re-stamped files give the stored reports digit for digit; the second, independent test we set up to support the move could not tell one day from another

_Round 9 (2026-11-19) · part A: E73's fits from the hundred FEDS fires applied to the pack's masks, five day pairings, 128 windows, runner `exp_r9_e77.py` · part B: `scripts/restamp_pack.py` (`--verify`) and `exp_r9_e77_accept.py`, 12 `nulls` runs and 7 model runs against stored reports · results `exp77_restamp_consistency.json`, `exp77_restamp_accept.json` · pre-registered TEST_PLAN v3.13 · ticket DS-036 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E67 found that each mask in the six-fire pack is the
fire about 34 hours after the time our converter gave it. Since then
the correction has lived in three environment knobs, and every file
still said the old time. The operator's call: re-stamp if
it makes results more consistent. It does, in the plain sense that
there is now one clock instead of two and nothing to remember:
`t0` is 34 hours later in every scenario and variant, each window has
the daily wind of the day that covers it, the hourly weather, the
station log and the FEDS layers count from the same `t0`, and the
binary refuses the old knobs on the new files. The move changes no
number that the knobs already covered. Checked against reports
written before the script existed: 18 `nulls` comparisons and 7 model
runs, equal to the last digit. Against FEDS, the median gap between a
detection and the time our truth gives its cell is now −0.5 to
+1.1 hours on the six fires (it was +33.5 to +35.1). The second,
independent test we wrote down beforehand did not help either way: a
"will it grow tomorrow" fit learned on a hundred correctly-clocked
fires was no better with the weather of the right day than of the
wrong one, because on these six fires it is no better with weather
than without. Four of five predictions failed, all in that part.

**Question.** Does the pack on its real clock agree better with
everything else, and does moving the files change anything it should
not?

**What we ran.**

*Part A, a test that does not use E67's evidence.* E73's two fits of
"does the fire grow by at least 0.8 km² tomorrow" (boosted trees on
the fire's last three days of growth, its age and area; and the same
plus the day's gridMET weather) were fitted on all 3,144 fire-days of
the hundred FEDS fires, whose clock is the satellite's own. They were
then applied to the pack's masks on the six fires: 128 windows between
consecutive masks, from the fourth on. The only thing varied was the
gridMET day paired with a window: the day the old stamps imply, the
day the re-stamped clock implies, and two controls either side. Score:
what the weather adds to the AUC of the history-only fit, which no
pairing changes. Gate: the re-stamped day has the largest gain and
beats the old day in at least 90 % of 2,000 resamples of windows.

*Part B, the re-stamped files.* `restamp_pack.py` copies the pack to
`data/clock_v2/` (read-only), then for all 18 scenario directories:

| File | What moves |
|---|---|
| `scenario.json` | format 3; `t0_utc` 34 h later; wind entry k takes the pack's daily value for day k+1; a `clock` block keeps the pack's own `t0` and wind |
| `truth.json` | format 3, `t0_utc` added; no cell and no hour changes |
| `weather.json` | `t0_utc` 34 h later, every hour 34 less: the same rows at the same real times |
| `feds.json` | the same; cell arrival hours clamped at 0 as before |
| `station_hourly.json` | the same, then re-made by `wind_station.py` from the cached station files to fill the last 34 hours |
| `config.json`, `layers.json` | nothing |

Checks, fixed in the plan: (B1) against FEDS, the median of detection
time minus our arrival time within 3 hours of zero on all six fires;
(B2) the binary on the re-stamped files with no knob equals, digit
for digit, the old files with the knobs; (B3) the old files with no
knob equal a report from before E67; (B4) the binary refuses a shift
knob on a re-stamped scenario and a `weather.json` on another `t0`.

**Result, part A: the gate fails, and so does the test.**

| gridMET day paired with a window | What the weather adds to the AUC (5–95 %) | Rank correlation, forecast against observed growth (5–95 %) |
|---|---|---|
| two days before the closing mask's date | −0.045 (−0.078 to −0.014) | +0.853 (+0.806 to +0.887) |
| the day before (the old stamps) | −0.039 (−0.072 to −0.005) | +0.868 (+0.831 to +0.896) |
| the closing mask's date (re-stamped) | −0.053 (−0.092 to −0.017) | +0.875 (+0.835 to +0.901) |
| the day after | −0.045 (−0.081 to −0.013) | +0.855 (+0.804 to +0.891) |
| two days after | −0.025 (−0.060 to +0.008) | +0.865 (+0.813 to +0.901) |

AUC of the history-only fit: 0.934. The weather-aware fit is *worse*
than the history-only fit at every pairing, by 0.03 to 0.05. The
re-stamped day beats the old one in 22 % of resamples on the gain and
64 % on the rank correlation. Neither the gate (90 %) nor its
opposite (10 %) is met. By the rule fixed in the plan, part A neither
supports nor contradicts the re-stamp, and E67's audit stays the
evidence.

Fire by fire (what the weather adds to the AUC / the rank correlation):

| Fire | Old stamps | Re-stamped |
|---|---|---|
| Bear | −0.011 / +0.73 | +0.000 / +0.76 |
| Brattain | +0.025 / +0.81 | −0.012 / +0.84 |
| Buck | −0.054 / +0.21 | −0.185 / +0.15 |
| Chimney (not pre-fire) | grows in every window: no AUC | |
| Ferguson* | −0.050 / +0.45 | −0.042 / +0.48 |
| Pier* | −0.057 / +0.76 | −0.085 / +0.83 |

**Why part A could not see the clock (after the run, not
pre-registered; `diag_r9_e77_transfer.py`).**

*The fit has almost nothing to add on these six fires, on any clock.*
The same two fits on FEDS's own record of the same six fires, where
the clock is right by construction:

| Fire | Days | Grows | AUC, history | AUC, history + weather | Weather adds |
|---|---|---|---|---|---|
| Bear | 50 | 43 | 0.897 | 0.937 | +0.040 |
| Brattain | 22 | 8 | 0.982 | 0.973 | −0.009 |
| Buck | 34 | 19 | 0.744 | 0.835 | +0.091 |
| Chimney (not pre-fire) | 14 | 12 | 0.875 | 0.583 | −0.292 |
| Ferguson* | 51 | 25 | 1.000 | 0.998 | −0.002 |
| Pier* | 46 | 14 | 0.922 | 0.940 | +0.018 |
| All six, pooled | 217 | 121 | 0.945 | 0.957 | +0.012 |

On the hundred fires' unseen years the weather added +0.030 (E73). On
these six it adds +0.012 with the right clock and FEDS's own masks.
"Did it grow yesterday" already ranks their days at 0.93 to 0.95:
they are large fires with long runs of growth and long tails of none.
A signal of +0.012 cannot be used to tell which of five days it
belongs to. The test was sound in design and had no power on these
fires; that should have been checked on FEDS's record of the six
before it was registered, and was not.

*Without a fit, the daily weather does pick the re-stamped day.* The
rank correlation of each gridMET term's day-to-day change with the
change in ln(1 + growth), pooled over the pack's 128 windows:

| Term (expected sign) | −2 | −1 (old stamps) | 0 (re-stamped) | +1 | +2 |
|---|---|---|---|---|---|
| change in ERC (+) | −0.04 | +0.04 | +0.09 | +0.02 | −0.00 |
| change in VPD (+) | −0.09 | +0.04 | +0.12 | −0.02 | −0.04 |
| change in wind speed (+) | −0.01 | −0.09 | +0.01 | −0.00 | −0.01 |
| change in minimum humidity (−) | +0.08 | −0.06 | −0.11 | −0.02 | +0.02 |
| change in maximum temperature (+) | −0.09 | −0.02 | +0.14 | −0.00 | −0.03 |
| change in 100-hour fuel moisture (−) | +0.01 | +0.04 | −0.05 | −0.08 | +0.02 |
| change in rain (−) | +0.11 | −0.00 | −0.07 | +0.03 | −0.11 |
| Terms with the expected sign | 0 of 7 | 4 of 7 | 7 of 7 | 3 of 7 | 1 of 7 |

All seven terms have the expected sign at the re-stamped day and at no
other. This is E67's finding again on a different weather product
(daily gridMET, not hourly HRRR) and a different unit (days, not
hours). It was looked at after the gate failed, each correlation is
small (0.14 at most, on 128 windows), and it is not independent of
E67 in what it measures. It is reported as agreement, not as a test
passed.

**Result, part B: every check passes.**

*B1, against FEDS.* The detections that push the FEDS perimeter out,
in cells our truth burns after its first mask; real time of the
detection minus the time our truth gives the cell, hours:

| Fire | Detections | Median, old stamps | Median, re-stamped | Middle half, re-stamped |
|---|---|---|---|---|
| Bear | 214 | +35.1 | +1.1 | −0.8 to +24.6 |
| Brattain | 1073 | +33.5 | −0.5 | −12.2 to +1.2 |
| Buck | 178 | +34.5 | +0.5 | −12.7 to +31.9 |
| Chimney (not pre-fire) | 748 | +33.8 | −0.2 | −12.5 to +11.3 |
| Ferguson* | 1552 | +34.5 | +0.4 | −0.9 to +24.1 |
| Pier* | 404 | +34.4 | +0.4 | −12.4 to +24.2 |

The old-stamp column is E67's table, reproduced from the kept copy.
The spread that remains (a middle half 12 to 45 hours wide) is the
satellite's: a pass every 12 hours, and a daily mask.

*B2 and B3, the binary against stored reports.* "Equal" is equal as
parsed JSON, every number to its last digit; the fields that say which
binary, which knobs and how long are left out.

| Check | Run | Compared with | Fires | Result |
|---|---|---|---|---|
| B2a | re-stamped pack, no knob: `nulls` with the ladder's hourly-weather rungs | E68's reports (weather +34 h, wind +1 day): everything in the report | 6 | equal on all six |
| B2b | the same runs' forecast rings: 25 forecasters at three leads, the hot-rim ones included | E70's reports (truth lag 34 h) | 6 | equal on all six |
| B2c | re-stamped pack, no knob: the model, default forecast mode named, 32 members, seed 0, `SMC_LEAD=3` | E69's reports (wind +1 day): everything in the report | 6 | equal on all six |
| B3a | old pack, no knob: `nulls` with forecast rings | E63's reports, written before E67: the nine forecasters at three leads both binaries have, and the nulls' own scores | 6 | equal on all six |
| B3b | old pack, no knob: the model, as B2c | E66's report | Brattain | equal |

The new model reports hold one block the stored ones do not
(`lead.probability`, added for E76); it is listed by the runner and
compared with nothing.

*B4, the guards.* On a re-stamped scenario the binary stops with a
message for each of `SMC_WEATHER_SHIFT_H=34`, `SMC_WIND_SHIFT_DAYS=1`
and `SMC_TRUTH_LAG_H=34`, and for a re-stamped scenario left beside
the old `weather.json`. Round 9's own scripts that apply the 34 hours
in Python (E65, E67, E71, two diagnostics) stop on the re-stamped pack
and name `CELLA_PACK_CLOCK=v2`.

*The converter.* `convert_pytorchfire.py` now writes format 3 from
the pack. Run into an empty directory, its `scenario.json`,
`truth.json` and `config.json` equal the re-stamped ones on all six
fires (bar the provenance stamps).

**Found on the way.**

- *The station log was never moved.* The clock audit had said so
  ([70a](70a-clock-audit-rounds-1-8.md), point 3), and nothing was
  done about it until now. `SMC_WEATHER_SHIFT_H` covered
  `weather.json` and nothing else. Every station-wind number (E14, E15,
  E17 and E22 in Round 3; the Ellipse on station wind from E41;
  `SMC_WIND_SOURCE=station` in E46 and E48) paired each window with
  the station's readings of a day and a half earlier, and went on
  doing so after E67. The Round 9 runs with the
  knobs used the `prefire_lf2016` variant, which has no station log,
  so no Round 9 number is touched; B2 could not have caught it. The
  re-stamped pack has the log on the right clock: on Bear the
  Ellipse on station wind reads a mean IoU of 0.479 there, where
  the old log gave 0.496 (the runners' binary-check line, before and
  after). Ticket DS-040.
- *The daily wind is still a day-sized compromise.* A window now runs
  10:00 to 10:00 UTC and carries the pack's wind for the UTC day that
  holds 14 of its 24 hours. That is what the knob did and what E68
  and E69 scored. A vector mean of the hourly weather over the window
  itself would be the honest daily wind; E68 and E69 give no reason to
  expect it to matter.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The part A gate passes | **failed**: largest gain at +2 days; re-stamped beats old in 22 % of resamples |
| 2 | The weather's gain is +0.01 to +0.05 at the re-stamped day, under +0.01 at the old day and the day after | **failed**: −0.053; the "under +0.01" half holds emptily, since every pairing is negative |
| 3 | The rank correlation is highest at the re-stamped day | held: +0.875 against +0.868 at the old day, by less than its own noise (64 % of resamples) |
| 4 | Fire by fire, the re-stamped day's gain is at or above the old day's on at least four of five | **failed**: two of five (Bear, Ferguson) |
| 5 | Part B passes on every check, exactly | held |

**Questions this raises, and what would answer them.**

1. *Why does the hundred-fire weather fit add +0.030 on unseen FEDS
   fires and +0.012 on these six?* Candidate: its gain sits in fires
   where history is a poor guide (short, stop-start fires), and the
   campaign's six are the opposite. Test: E73's gain by fire, against
   the fire's history-only AUC, final size and number of days, on the
   44 test fires. If the gain falls as history-only AUC rises, the six
   were simply the wrong place to look for it, and the weather signal
   is a property of small fires. No new data. Ticket DS-041.
2. *Were the station-wind results wrong, or just noisy?* The station
   rows were read 34 hours early from E14 to E76. Test: the `nulls`
   Ellipse-on-station row and the E46 station-wind model runs again
   on the re-stamped pack, against the stored ones. E68 and E69 found
   the gridded wind's day barely matters, so the expectation is a
   change within seed noise; an expectation, not a result. Ticket
   DS-040.
3. *Does a window-true daily wind (10:00 to 10:00 from the hourly
   weather) differ from the UTC-day value enough to move anything?*
   Not ticketed: E68 moved the wind a whole day and changed the wind
   rungs by +0.003.
4. *Bear's last nine days.* The truth stops at 50.7 km² on 2 September
   and the fire did not (E67). Unchanged by this experiment and still
   the operator's decision (DS-036).

**What this means.**

- The pack's files say what time it is. A new experiment reads them
  as they are; there is no shift to name, and rule 6 loses that
  sentence.
- Nothing reported in Round 9 with the knobs moves. Numbers from
  before E67 are on the old clock; the audit
  ([70a](70a-clock-audit-rounds-1-8.md)) says which of them depended
  on it, and `CELLA_PACK_CLOCK=v2` re-makes any of them.
- The case for the 34 hours still rests on one kind of evidence, the
  FEDS audit, seen three ways (per cell, per mask, per detection) and
  echoed by the weather's signs on two weather products. The attempt
  at a second kind failed for lack of power, not by pointing the
  other way.
- A check for the next test of this sort: before registering a test
  that leans on a fitted signal, measure the signal where the test
  will run.

**Published results beside ours.** No burned mask is scored here, so
no row of `validation/external_benchmarks.json` is on the same metric.
Context for the clock itself: the pack is the data behind two of the
rows we hold (the neural CA's 0.52–0.74 mean IoU over 20 days and
PyTorchFire's 0.41–0.53 in sample), and as packaged it keys each mask
and each day's wind to the same date. Read that way, the wind paired
with a mask is the wind of the day before the burning it shows. We
have not checked how either paper's code pairs them, and E68 and E69
found the pairing worth at most 0.01 on our own model, so this is a
note on the data, not a claim about their scores.

**Disclosures.** Part A's row counts were printed before the plan was
written; no fit and no score was. The two diagnostic tables under "Why
part A could not see the clock" were made after the gate failed. While
editing the converter, a failed patch let the unchanged converter run
against the live pack: it wrote format 2 `scenario.json`,
`truth.json` and `config.json` over the six re-stamped scenarios in
`data/scenarios/` (the variants were not touched). The six directories
were restored from `data/clock_v2/` and re-stamped again;
`restamp_pack.py --verify` passes on all 18, and the converter now
refuses to write over an existing scenario without `--force`. The
`nulls` half of part B was running on the variants at the time and
does not read `data/scenarios/`. The 34 hours are one number for all
six fires, Buck included (its per-cell median was 44 h in E67; its
per-detection median is +0.5 h after the move).

**Provenance.** Pre-registration and part A runner at `43c6eba`; part A's fits scikit-learn 1.7.2, seed 0, about a minute. Re-stamp script at `84609b6` (variants) and `751dd49` (the six scenarios, after the restore); the `clock` block of each `scenario.json` records its own. Part B: `nulls` runs with the binary at `751dd49`, model runs and all comparisons at `d0dd27a` (which adds the `lead.probability` block and changes no other field); 12 `nulls` runs about 35 minutes, 7 model runs about 20 minutes at 2 workers. Stored reports compared against: `exp63_ring_forecaster/`, `exp66_model_on_ring_area/`, `exp68_wind_realigned/`, `exp69_model_wind_realigned/`, `exp70_hot_rim/`. Reports and log: `exp77_restamp_accept/`, `exp77_restamp_accept.log`.
