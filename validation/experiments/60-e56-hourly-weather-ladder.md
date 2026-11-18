# E56 — hourly weather on the ladder · FINDING — hourly 3 km wind, gusts and fuel moisture do not place new fire better than a plain ring; hour-by-hour wind adds nothing over the day's mean, and makes the surface-fire rungs worse on Pier

_Round 8 (2026-11-17) · deterministic, `nulls` mode, no ensemble · seven hourly rungs × two forms × six fires, on the `prefire_lf2016` variant with `weather.json` · runner `exp_r8_e56.py` (`--table` rebuilds every table) · results `exp56_hourly_ladder.json` · pre-registered TEST_PLAN v2.7 · ticket DS-010 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Every wind test so far used one ERA5 wind per day, a
vector mean of half a metre to two metres a second. The suspicion was
that the hours in which fires run were being averaged away. We fetched
3 km HRRR weather for every hour of all six fires and put it on the
test bench: start from yesterday's true perimeter, grow to today's true
area hour by hour, score the new fire. No rung beats a plain ring on
more than one of the five fires with a pre-fire map, and the one fire
(Buck) was already ahead with no weather at all. Reading the wind hour
by hour instead of as a day's mean changes the score by 0.01 or less
on five fires and costs 0.04 on Pier. Hourly fuel moisture, gusts and
a wind per cell move nothing. Wind stays out of the model.

**Question.** With 3 km wind, gust and fuel moisture every hour, does a
forecaster handed yesterday's perimeter and today's area place new fire
better than a plain ring? What does each step buy: the new source, the
hour-by-hour resolution, moisture, gusts, a wind per cell?

**What we ran.** The ladder of E54 and E55 with seven more rungs. A
window is now grown hour by hour: the spread rate into a cell changes on
the hour, a step that starts late in one hour finishes at the next
hour's rate, and all the window's rates are multiplied by the one
number at which the fire reaches the observed area at the window's end
(`hourly.rs`). So the weather decides how the day's growth is shared
between hours and directions, and nothing else.

| Rung | Spread rate into a cell |
|---|---|
| `hday` | the E41 ellipse for the window's vector-mean HRRR wind (the `wind` rung on the new source) |
| `hwind` | the E41 ellipse for each hour's wind |
| `ros_hday` | Rothermel fuel, slope and the window's vector-mean HRRR wind (the `ros` rung on the new source) |
| `ros_h` | Rothermel with each hour's wind |
| `ros_hm` | and each hour's dead fuel moisture |
| `ros_hm_gust` | and the hour's gust as its wind speed |
| `ros_hm_cell` | `ros_hm` with the wind interpolated to the cell from the 3 km grid |

Weather from `fetch_weather.py` ([FORMATS.md](../FORMATS.md),
`weather.json`): HRRR analyses on the hour, wind turned from HRRR's grid
axes to ours, checked against the nearest weather station (TEST_PLAN
v2.7 has the inspection). Dead fuel moisture from the hour's
temperature and humidity with 1 h and 10 h lags; 100-hour moisture from
gridMET; live moisture fixed (D2L2, as E55). Two forms: lagged (the
gate) and from the ignition with the clock restarted each window.
Compared with the `barrier` rung in the same form. Every rung E55 ran
came out identical in this run.

What the new input looks like, medians over each fire's windows:

| Fire | ERA5 day wind, m/s | HRRR day vector mean | HRRR mean hourly speed | HRRR hourly peak | Windows where the two sources' day direction differs by over 45° |
|---|---|---|---|---|---|
| Bear | 0.6 | 1.1 | 2.5 | 4.4 | 36 % |
| Brattain | 2.0 | 2.5 | 3.0 | 5.3 | 19 % |
| Buck | 1.2 | 2.2 | 2.8 | 4.8 | 21 % |
| Chimney | 1.5 | 2.3 | 2.8 | 5.7 | 0 % |
| Ferguson* | 0.4 | 0.7 | 3.0 | 4.6 | 52 % |
| Pier* | 0.5 | 1.0 | 2.7 | 4.7 | 63 % |

The premise was right about the input: the day's vector mean is a
third of the wind the fire feels on Ferguson and Pier.

**Result, the gate.** Lagged form, pooled tolerant F1 on new fire (new
fire within 375 m counts). Difference from the lagged `barrier`; a rung
beats it when the difference is over 0.05.

| Fire | `barrier` | `wind` (ERA5 day) | `ros` (ERA5 day) | `hday` | `hwind` | `ros_hday` | `ros_h` | `ros_hm` | `ros_hm_gust` | `ros_hm_cell` |
|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 0.811 | −0.006 | −0.032 | −0.028 | −0.013 | −0.032 | −0.031 | −0.032 | −0.031 | −0.032 |
| Brattain | 0.556 | −0.018 | +0.003 | −0.050 | −0.041 | −0.011 | −0.018 | −0.020 | −0.033 | +0.010 |
| Buck | 0.621 | +0.038 | **+0.105** | +0.024 | +0.031 | **+0.101** | **+0.110** | **+0.110** | **+0.107** | **+0.107** |
| Chimney (not pre-fire) | 0.531 | −0.044 | +0.086 | −0.035 | −0.027 | +0.086 | +0.086 | +0.068 | +0.063 | +0.076 |
| Ferguson* | 0.627 | +0.025 | +0.008 | +0.034 | +0.015 | +0.007 | −0.004 | −0.003 | −0.006 | −0.002 |
| Pier* | 0.624 | +0.015 | **−0.065** | +0.019 | +0.016 | **−0.070** | **−0.110** | **−0.109** | **−0.129** | **−0.113** |
| Pre-fire fires above / below | | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |

Needed to pass: above on three of five, below on none. No rung is
above on more than one. Buck's gain is not a weather result: E55's
`ros_fuel`, with no wind and no slope, already scored +0.093 there.

On exact-cell growth IoU (E55's gate, bar 0.02) the hourly Rothermel
rungs are below the plain ring on four of the five pre-fire fires
(three for `ros_hm_cell`) and above on none; the wind-only ellipses are below on two (Bear,
Brattain) and above on none.

**What each step adds.** Lagged tolerant F1, one rung minus the one it
was built from (growth IoU in brackets).

| Fire | New source, ellipse (`hday` − `wind`) | New source, Rothermel (`ros_hday` − `ros`) | Hour by hour, ellipse (`hwind` − `hday`) | Hour by hour, Rothermel (`ros_h` − `ros_hday`) | Hourly dead moisture (`ros_hm` − `ros_h`) | Gusts (`ros_hm_gust` − `ros_hm`) | Wind per cell (`ros_hm_cell` − `ros_hm`) |
|---|---|---|---|---|---|---|---|
| Bear | −0.022 (−0.019) | −0.000 (−0.001) | +0.015 (+0.012) | +0.001 (−0.000) | −0.000 (−0.001) | +0.001 (−0.000) | +0.000 (+0.001) |
| Brattain | −0.032 (−0.021) | −0.014 (−0.008) | +0.009 (+0.007) | −0.007 (−0.005) | −0.001 (−0.000) | −0.013 (−0.010) | +0.029 (+0.019) |
| Buck | −0.014 (−0.015) | −0.004 (−0.003) | +0.007 (+0.004) | +0.009 (+0.005) | +0.000 (+0.000) | −0.003 (+0.002) | −0.003 (+0.000) |
| Chimney (not pre-fire) | +0.009 (+0.004) | +0.001 (−0.001) | +0.008 (+0.004) | −0.000 (−0.002) | −0.018 (−0.013) | −0.005 (−0.004) | +0.008 (+0.007) |
| Ferguson* | +0.009 (+0.005) | −0.001 (−0.001) | −0.019 (−0.011) | −0.010 (−0.008) | +0.001 (+0.001) | −0.003 (−0.003) | +0.001 (−0.000) |
| Pier* | +0.004 (−0.005) | −0.005 (−0.003) | −0.002 (−0.001) | −0.040 (−0.018) | +0.001 (+0.001) | −0.020 (−0.008) | −0.004 (−0.002) |

Nothing in this table reaches the 0.05 bar in either direction.

**Result, from the ignition.** Mean cumulative IoU, clock restarted
each window; difference from `barrier` in the same form. Tie bar: the
fire's E33 sd or 0.010.

| Fire | `barrier` | `wind` (ERA5 day) | `ros` (ERA5 day) | `hday` | `hwind` | `ros_hday` | `ros_h` | `ros_hm` | `ros_hm_gust` | `ros_hm_cell` |
|---|---|---|---|---|---|---|---|---|---|---|
| Bear | 0.541 | −0.030 below | −0.017 below | −0.055 below | −0.013 tie | −0.016 below | −0.016 below | −0.016 below | −0.013 tie | −0.014 tie |
| Brattain | 0.415 | +0.009 tie | −0.023 below | −0.060 below | −0.055 below | −0.053 below | −0.063 below | −0.064 below | −0.081 below | −0.039 below |
| Buck | 0.641 | +0.048 above | −0.000 tie | −0.016 tie | −0.011 tie | −0.009 tie | −0.033 tie | −0.008 tie | −0.038 tie | −0.018 tie |
| Chimney (not pre-fire) | 0.395 | −0.076 below | +0.114 above | −0.076 below | −0.076 below | +0.113 above | +0.111 above | +0.063 above | +0.052 above | +0.096 above |
| Ferguson* | 0.368 | +0.133 above | +0.064 above | +0.100 above | +0.016 above | +0.060 above | +0.030 above | +0.036 above | +0.031 above | +0.026 above |
| Pier* | 0.554 | +0.011 above | −0.090 below | +0.036 above | +0.031 above | −0.090 below | −0.133 below | −0.130 below | −0.152 below | −0.137 below |

**Against the predictions.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | No hourly rung passes the gate; the best beats the plain ring on at most two of five | **Held.** One of five (Buck), for every Rothermel rung; none for the ellipses |
| 2 | The new source alone changes little (within 0.03 on four of six); on Ferguson `hday` is below `wind` | **Half.** Within 0.03 on five of six (ellipse) and six of six (Rothermel). On Ferguson `hday` is 0.009 *above* `wind` in the gate score |
| 3 | Hour by hour beats the day's mean on at least three of six | **Failed.** `ros_h` is above `ros_hday` by more than 0.01 on none, and 0.040 below on Pier |
| 4 | Hourly dead fuel moisture does almost nothing | **Held.** Within 0.02 on all six |
| 5 | Gusts overdo it on at least three of six | **Failed.** Below by more than 0.01 on two (Brattain, Pier) |
| 6 | A wind per cell adds little | **Held.** Within 0.02 on five of six; Brattain +0.029 |
| 7 | From the ignition `ros_hm` is still below the plain ring on Bear and Pier | **Held.** −0.016 and −0.130 |

The prediction I cared about, (3), was wrong in the direction that
matters. I expected the hours to carry information the day's mean
destroys. They do not, on this test.

**What it means.**

- **The gate fails, and it was the best free weather there is.** Surface
  spread physics on a pre-fire fuel map with 3 km hourly wind does not
  say where a fire's next day of growth goes, given where it was
  yesterday. Per the pre-registration: wind and Rothermel rates stay
  out of the model's kernel, `SMC_WIND_SOURCE=hrrr` is not built, and
  the E33-on-HRRR runs DS-010 named are not run.
- **The daily wind was not hiding the answer.** This was the leading
  suspect after Round 2 and again after E54 and E55. The HRRR hourly
  wind is 1.5 to 7 times the ERA5 day mean, and using it hour by hour
  moves the gate score by 0.01 or less on five fires and down by 0.04
  on the sixth. Stronger, better-resolved wind
  stretches the forecast more; it does not stretch it the right way.
- **Ferguson's "wind fire" is a steady drift, not the wind of the
  hour.** From the ignition, the ERA5 day wind gains 0.133, the HRRR day
  mean 0.100, and the same HRRR wind hour by hour 0.016. What helped was
  a small push in one direction, held for weeks. Hourly winds swing
  through the day and wash it out. From yesterday's perimeter none of
  the three gains more than 0.034.
- **Pier gets worse the more surface physics it is given**: −0.065
  with the day's wind, −0.110 hour by hour, −0.129 with gusts. The
  rates point fire into the fuels and directions a surface fire would
  take; the real fire went elsewhere. That is the crown-fire signature
  E55 pointed to, now stronger.
- **Earlier wind conclusions were not artefacts of ERA5.** Swapping
  the source at the same daily resolution changes the gate score by
  0.03 or less on eleven of twelve comparisons (clause 2). E41, E44–E46
  and E54 would read the same on HRRR.
- **Moisture, gusts and per-cell wind are not worth their complexity
  here.** One grid-wide moisture mostly re-weights hours; it cannot
  change where fire goes, and it does not. Brattain's +0.029 from a
  wind per cell is the only movement.

**Consequences, as pre-registered.**

1. Wind stays out of the model's kernel. The weather file and the
   hourly rungs stay as bench equipment.
2. The remaining candidates for "where", in the order the evidence
   points: what the fire did yesterday (which part of the perimeter was
   active; no rung reads this yet), crown fire (DS-013; Pier, Bear),
   spotting, and the timing of the observations themselves.
3. From here the gate is tolerant F1 with growth IoU beside it, as
   v2.7 set out.

**Questions this raises.**

1. A plain ring grows the whole of yesterday's perimeter equally. Real
   fires grow from the part that is still active. Does a ring grown
   only from where the fire grew yesterday beat the plain ring? It needs
   no weather, no fuel map, and only past observations.
2. Does new growth go downwind at all at day scale? The ladder tests a
   spread model fed with wind; a direct count (direction of each day's
   growth against the day's wind and against the upslope direction)
   would say whether any wind model could pass.
3. Does a crown-fire rate reverse Pier? (DS-013.)

**Verdict.** Finding. Hourly weather does not pass the ladder.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Ours, pre-fire fuels (one day ahead, learning as it goes) | Circle (no model, handed the observed area) | Rothermel rates, one ERA5 wind a day (no model, handed the observed area, clock restarted daily) | Rothermel rates, hourly HRRR wind and fuel moisture (no model, handed the observed area, clock restarted daily) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.490 | 0.541 | 0.524 | 0.525 | 0.74 | 0.408 |
| Brattain | 0.411 | 0.450 | 0.392 | 0.351 | 0.69 | — |
| Buck | 0.626 | 0.670 | 0.641 | 0.633 | 0.61 | — |
| Chimney | 0.438 | 0.372 | 0.509 (not pre-fire) | 0.458 (not pre-fire) | 0.66 | — |
| Ferguson* | 0.331 | 0.373 | 0.432 | 0.404 | 0.52 | — |
| Pier* | 0.516 | 0.559 | 0.465 | 0.424 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test, as this is), 80 Corsican fires: best of
four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned
standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both.
FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071
against a ring-distance null's 0.037.

How to read it. The hourly-weather column is what ELMFIRE and FARSITE
are, in outline: Rothermel rates on LANDFIRE fuels with gridded hourly
weather, untuned. Their published scores against final scars (0.18)
and ours here are not comparable in level (ours is handed the area
every day), but the ordering agrees: untuned surface physics with good
weather sits at or under a circle. FireGraphNet's result is the
closest published analogue of our gate, and it reports the same kind of
margin: a learned model twice a ring-distance null on a score where
both are under 0.08. No published result on these six fires reports a
growth-only score or a lagged null.

**Close-out (ticket DS-010, 2026-11-18).** The ticket was to give the
model hourly per-cell weather. The data half is done and kept: all six
fires carry hourly 3 km HRRR wind, gust, temperature and humidity and
daily gridMET fuel moisture in `weather.json`, fetched by
`validation/scripts/fetch_weather.py` and documented in
`validation/README.md` and `FORMATS.md`; the HRRR, ERA5 and station
winds were set side by side per window before any score was read
(TEST_PLAN v2.7); runs on the default ERA5 wind are unchanged.

The model half was not built, because this experiment was its gate and
the gate failed: there is no `SMC_WIND_SOURCE=hrrr`, and the ensemble
runs the ticket lists (the Ellipse nulls on HRRR, five seeds of the
recommended configuration, three of Arm A) were not run. [E60](64-e60-rim-ladder.md)
asked the same weather again from the rim that moved, the right
starting line, and it still added nothing (hourly wind +0.016 on
Ferguson, less elsewhere).

What would reopen it: 12-hourly perimeters (DS-011). A day is long
enough for the wind to turn right round, and a daily perimeter cannot
show which hours the fire ran in; a half-day one might. The fetch
script and the hourly rungs would be used as they are.

**Provenance.** `binary_git f46bd20` on all six reports, clean tree.
Raw reports in `results/experiments/exp56_hourly_ladder/`. HRRR and
gridMET retrieved 2026-11-17; hours taken from a short forecast because
the analysis is missing from the archive: Bear 0, Brattain 0, Buck 22,
Chimney 111, Ferguson 39, Pier 36.
