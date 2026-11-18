# E55 — Rothermel spread rates on the ladder · FINDING — physical surface rates do not place new fire better than a plain ring; they help one fire, hurt another, and gain most on the one fire whose fuel map contains its own scar

_Round 8 (2026-11-17) · deterministic, `nulls` mode, no ensemble · five spread-rate rungs × three forms × six fires × two fuel-moisture scenarios, on the `prefire_lf2016` variant · runner `exp_r8_e55.py` (`--table` rebuilds every table) · results `exp55_ros_ladder.json` · pre-registered TEST_PLAN v2.6 · ticket DS-012 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E54 showed the model's own slope, fuel and wind terms do
not say where fire goes. The obvious fix is the standard physics:
Rothermel's surface spread model on all 40 fuel models, with slope and
wind combined properly. Before building that into the model we put it
on the same test bench: start from yesterday's true perimeter, grow to
today's true area by those rates, and score the new fire. It does not
beat a plain ring by more than 0.02 on any of the five fires with a
pre-fire map. From the ignition it helps Ferguson (+0.07), hurts Pier
(−0.09) and ties the rest. Its one large gain (+0.05 to +0.13) is on
Chimney, the fire whose fuel map was made after it burned. The kernel
work waits; the next test on this bench is weather.

**Question.** Do the standard physical spread rates — Rothermel per
fuel model, slope and wind as vectors, the fire ellipse for flank and
backing rates — say where fire goes, on the same pre-fire map and the
same daily wind?

**What we ran.** E54's ladder with five more rungs, each matched to the
observed area every window, in the same three forms (from the ignition
with the clock restarted each window; from the ignition on one clock;
lagged, re-seeded from yesterday's observed perimeter).

| Rung | Spread rate into a cell |
|---|---|
| `ros_fuel` | its fuel model's no-wind, no-slope rate |
| `ros_slope` | fuel and slope |
| `ros_wind` | fuel and the window's wind |
| `ros` | fuel, slope and wind |
| `ros_onefuel` | slope and wind, every burnable cell given the fire's commonest fuel model |

Rates from `cella_lib/src/wildfire/rothermel.rs`, which reproduces
every surface-fire value in BehavePlus's own test suite to six
decimals. Fuel model, canopy cover, height and base height per cell
from LANDFIRE 2016 (`layers.json`). Slope from the elevation layer.
Wind: the window's ERA5 10 m wind, to 20 ft, to midflame height by
BehavePlus's adjustment for fuel depth and canopy. Moisture: fixed, D2L2
(dead 6, 7, 8 %; live 60, 90 %), repeated on D1L1 (3, 4, 5 %; 30,
60 %). Compared with E54's `barrier` rung in the same form. Tie bar:
the fire's E33 sd or 0.010, whichever is larger. E54's 120 cells on this
map came out identical in this run.

At D2L2 with no wind or slope the rates run from 0.04 to 2.8 m/min
across the 40 fuel models (grass GR2 0.47, timber litter TL3 0.064,
timber understory TU1 0.075).

**Result, from the ignition.** Mean cumulative IoU, D2L2, one clock;
difference from `barrier` and verdict. The restart form gives the same
verdict except where noted.

| Fire | `barrier` | `ros_fuel` | `ros_slope` | `ros_wind` | `ros` | `ros_onefuel` | Commonest fuel model |
|---|---|---|---|---|---|---|---|
| Bear | 0.541 | +0.001 tie | −0.016 below | +0.006 tie | −0.015 tie (restart: −0.017 below) | −0.008 tie | TU5 |
| Brattain | 0.413 | +0.002 tie | +0.008 tie | −0.016 below | −0.021 below | −0.013 below | GS2 |
| Buck | 0.656 | −0.007 tie | −0.007 tie | −0.041 below | −0.004 tie | +0.008 tie | TL8 |
| Chimney (not pre-fire) | 0.395 | +0.051 above | +0.132 above | +0.096 above | +0.109 above | +0.006 tie | GR2 |
| Ferguson* | 0.368 | +0.018 above | +0.056 above | +0.097 above | +0.066 above | +0.024 above | TU5 |
| Pier* | 0.560 | −0.064 below | −0.088 below | −0.120 below | −0.089 below | −0.015 below (restart: −0.007 tie) | TL6 |

**Result, given yesterday's perimeter.** New fire only, D2L2,
difference from the lagged `barrier` rung.

| Fire | Lagged `barrier`, growth IoU | `ros_fuel` | `ros_slope` | `ros_wind` | `ros` | `ros_onefuel` |
|---|---|---|---|---|---|---|
| Bear | 0.283 | −0.001 | −0.037 | −0.003 | −0.037 | −0.035 |
| Brattain | 0.229 | +0.002 | +0.020 | −0.008 | −0.009 | −0.008 |
| Buck | 0.171 | +0.005 | −0.004 | +0.006 | −0.002 | −0.002 |
| Chimney (not pre-fire) | 0.216 | +0.002 | **+0.039** | **+0.021** | **+0.034** | +0.020 |
| Ferguson* | 0.236 | −0.006 | −0.020 | −0.000 | −0.019 | +0.011 |
| Pier* | 0.210 | −0.031 | −0.052 | −0.055 | −0.052 | +0.011 |

The same within 375 m (tolerant F1; lagged `barrier` scores 0.811,
0.556, 0.621, 0.531, 0.627, 0.624):

| Fire | `ros_fuel` | `ros_slope` | `ros_wind` | `ros` | `ros_onefuel` |
|---|---|---|---|---|---|
| Bear | +0.006 | −0.032 | +0.006 | −0.032 | −0.034 |
| Brattain | +0.006 | +0.039 | +0.001 | +0.003 | −0.001 |
| Buck | +0.093 | +0.103 | +0.116 | +0.105 | +0.084 |
| Chimney (not pre-fire) | +0.026 | +0.087 | +0.068 | +0.086 | +0.034 |
| Ferguson* | +0.005 | +0.005 | +0.024 | +0.008 | +0.037 |
| Pier* | −0.033 | −0.063 | −0.080 | −0.065 | +0.034 |

**Prediction vs result, clause by clause** (TEST_PLAN v2.6; five
pre-fire fires unless stated).

| Clause | Result |
|---|---|
| (1) `ros_fuel` from the ignition below `barrier` on at least three of five | **failed**: one (Pier, −0.064). Ties on Bear, Brattain, Buck; above on Ferguson |
| (2) `ros_slope` from the ignition below `barrier` on at least two of Bear, Buck, Pier | held as written (Bear −0.016, Pier −0.088), but Pier's loss is its fuel map, not slope: against `ros_fuel`, slope costs Bear 0.017 and Pier 0.024 and nothing on Buck. The model's table cost 0.04–0.09 on all three |
| (3) `ros_wind` ties `ros_fuel` on at least four of six | **failed**: two. Wind adds +0.079 on Ferguson, +0.045 on Chimney; costs 0.057 on Pier, 0.018 on Brattain |
| (3) Ferguson's wind gain not reproduced (below +0.05) | **failed**: +0.079 |
| (4) `ros_onefuel` above `ros` from the ignition on at least three of five | **failed**: one (Pier, +0.074); below on Ferguson (−0.042); ties on three |
| (5) lagged, no `ros` rung beats `barrier` on growth IoU by more than 0.02 on more than one fire | **held**: on the five pre-fire fires none does (best: `ros_slope` on Brattain, +0.0199); Chimney does on three rungs |
| (6) on D1L1 at least four fifths of verdicts unchanged | **held**: 56 of 60 |

Three of my six predictions failed. I expected the fuel map to hurt
broadly and daily wind to be too weak to matter. The fuel map at full
detail is neutral on three fires, helps one and hurts one; and a wind
of half a metre a second does move a Rothermel fire, because grass and
shrub rates respond steeply to even a little wind.

**What it means.**

- **The gate holds: no physical rung places tomorrow's fire better than
  a plain ring.** This was the pre-registered test for building these
  rates into the model, and the pre-registered consequence applies: the
  kernel work in DS-012 waits, and weather goes on the bench next.
- **Chimney is the leak, measured.** The largest gains anywhere on the
  ladder are on the one fire whose fuel map post-dates it: inside its
  scar LANDFIRE maps more grass and grass-shrub (E50), which Rothermel
  burns several times faster than timber fuels. Give every cell the
  same fuel
  (`ros_onefuel`) and the gain is gone (+0.006). A model with real fuel
  contrast, fed a post-fire fuel map, is handed the footprint. That is
  the condition every published model on this dataset was run in.
- **Slope is no longer poison.** Rothermel's slope factor costs a third
  or less of what the model's table did, and within 375 m `ros_slope`
  is above the plain ring on Brattain, Buck and Chimney. It still hurts
  on Bear in every form.
- **Pier's fuel map points the wrong way.** Every rung that reads it
  loses 0.06–0.12; the one-fuel rung does not. Pier's commonest model is
  a timber litter with a low surface rate, and the fire ran through it.
  That is what a crown fire does to a surface-fire model.
- **Ferguson is a wind fire.** Wind adds 0.08 here as it added 0.13 on
  E54's ellipse; the simpler ellipse did better.
- **Fixed moisture is not the limit.** Halving the moisture changed 4
  of 60 verdicts.
- **Within 375 m there is signal on one fire.** On Buck every physical
  rung gains 0.08–0.12 in tolerant F1, as E54's slope and fuel rungs
  did. Exact-cell overlap does not see it. One fire is not a result;
  it says the 375 m score is the one to watch when weather goes in.

**Consequences, as pre-registered.**

1. DS-012's kernel tasks (rates in the arrival rule, wider stencils)
   wait. The rate module and the ladder rungs stay; they are the bench.
2. Next on this ladder: hourly wind and real fuel moisture (DS-010),
   in lagged form, against the same bar. Then crown fire, which Pier
   and Bear point to.
3. Clause (1) failed in the fuel map's favour, so the full fuel-model
   code is kept per cell (`layers.json`), not the six classes.

**Questions this raises.**

1. Does hourly wind turn Ferguson's and Buck's partial signals into a
   pass, and fix the sign on Bear and Brattain? (DS-010.)
2. Does a crown-fire rate (canopy bulk density and base height are
   already fetched) reverse Pier and Bear? (DS-013.)
3. Is exact-cell growth IoU at one-day steps too strict for any
   physical model against a 375 m truth? The tolerant score moved where
   the strict one did not on Buck, Brattain and Chimney. Worth settling
   before the next gate is written.

**Verdict.** Finding. Rothermel surface rates on pre-fire LANDFIRE
fuels with one wind a day do not beat a plain ring at placing new fire.

**Published results beside ours.** Same fires, cumulative IoU; not like
for like (see `validation/external_benchmarks.json` for each row's
protocol).

| Fire | Circle (no model, handed the observed area) | Barrier ring (same) | Rothermel rates: fuel, slope, wind (no model, handed the observed area) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|
| Bear | 0.541 | 0.541 | 0.526 | 0.74 | 0.408 |
| Brattain | 0.450 | 0.413 | 0.392 | 0.69 | — |
| Buck | 0.670 | 0.656 | 0.652 | 0.61 | — |
| Chimney | 0.372 | 0.395 | 0.504 (not pre-fire) | 0.66 | — |
| Ferguson* | 0.373 | 0.368 | 0.434 | 0.52 | — |
| Pier* | 0.559 | 0.560 | 0.471 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against
final burn scars over a large set of US fires. FARSITE, untuned, same
set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed
area (an area-matched test, as this is), 80 Corsican fires: best of
four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned
standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both.
FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071
against a ring-distance null's 0.037.

Our Rothermel rung is the same kind of test as ForeFire's 80-fire
benchmark (untuned physical rates, stopped at the observed area). It
scores 0.39–0.65 here against their mean of 0.29, on much larger fires
scored cumulatively day by day, so the two are not comparable in
level; they agree that untuned physical rates sit near or below a
circle.

**Close-out (ticket DS-012, 2026-11-18).** The ticket was to put
Rothermel spread rates per fuel model, with a moisture cutoff, into the
model's arrival-time spread rule. Its first step was this gate, and the
rates did not pass it, here or in the two later tests on better
footing:

| Test | Starting line | Weather | Result |
|---|---|---|---|
| E55 (this file) | whole of yesterday's perimeter | daily ERA5 wind, fixed moisture | no rung beats the plain ring by the bar on the pre-fire fires |
| [E56](60-e56-hourly-weather-ladder.md) | whole of yesterday's perimeter | hourly 3 km HRRR wind and gusts, moisture from hourly temperature and humidity and from gridMET | fails; Pier worse by 0.11–0.13 |
| [E60](64-e60-rim-ladder.md) | only the rim that moved | both of the above | no rate rung beats the rate-free rim ring on any pre-fire fire; Buck's earlier gain was the flank, not the rate |

What was built and is kept: `cella_lib::wildfire::rothermel` (the 53
standard fuel models, matched to the BehavePlus reference values to
1e-6, zero at the moisture of extinction), the full FBFM40 code per
cell in `layers.json`, hourly dead-fuel moisture in `weather.json`,
and the ladder rungs that use them. They are not used by the model.

What was not built, because the gate came first and failed: the
wind-and-slope vectoring of the rate inside the arrival-time rule, the
16- and 32-neighbour stencils, and the free-running and ensemble runs
that would have followed. The ticket's flat-grid shape test and step
cost benchmark belong to that unbuilt code and were not run.

What would reopen it: a crown-fire rung passing on Pier and Bear
(DS-013), since surface rates are furthest off on the two fires with
the longest runs; or a per-fire strength learned for slope, which E60
found helps Brattain and Chimney by 0.04–0.05 and costs Bear as much.

**Provenance.** `binary_git 9c355b1` on all 12 reports, clean tree.
Raw reports in `results/experiments/exp55_ros_ladder/<moisture>/`.
LANDFIRE layers retrieved 2026-11-17.
