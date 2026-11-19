# E82 — a measured wind on the right clock as the model's driver · NEGATIVE on the mask scores, with a side effect — neither the airport's wind nor HRRR's burning-hours wind moves tolerant F1 by more than 0.05 on any fire at any lead (the gate fails for both); the stronger wind does make the model burn less, and its probability map less wrong, on all six fires

_Round 9 (2026-11-19) · 60 model runs (six fires × seeds 0–4 × two wind arms; default forecast mode named, 32 members, `prefire_lf2016` on the re-stamped pack, `SMC_LEAD=3`), compared with E76's 30 runs on the pack's daily wind; 12 `nulls` runs · runner `exp_r9_e82.py`, after-the-run table `diag_r9_e82_gain.py` · results `exp82_wind_station/`, `exp82_wind_afternoon/`, `exp82_wind_sources.json`, `exp82_tables.txt` · pre-registered TEST_PLAN v3.20 · ticket DS-040 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The wind the model has always been given is the pack's:
one vector a day, averaged over a 31 km box, 0.4 to 1.8 m/s. Two
better winds were tried with the clock now right: the nearest
airport's, and HRRR's wind over the fire itself during the burning
hours (3.1 to 4.4 m/s). On the scores this campaign has used for
masks, nothing happens: the largest change in tolerant F1 is +0.046
(Bear, three days, burning-hours wind), the mean is +0.004 to +0.012,
and the gate fails for both winds at every lead. That is the third
time (E68, E69). What I predicted wrong is the direction of the side
effect. I expected a stronger wind to make the model burn more. It
burns less: forecast growth over observed falls on all six fires (on
Buck from 3.5 to 3.0), and the Brier skill of its probability map
rises on all six (Bear −0.80 to −0.57, Buck −1.53 to −1.18). A wind
that points somewhere stops the model spreading in every direction at
once. Its map is still far below the lookup table, and what its map
adds to distance (E76) is the same under all three winds.

**Question.** Does the model do better with a wind worth the name?

**What we ran.** Three winds for the driver, one vector per
observation window in each:

| Arm | Wind | Mean speed over a fire's windows, m/s |
|---|---|---|
| Pack's daily wind (E76's runs) | reanalysis, 31 km box, daily vector mean | 0.42 to 1.82 |
| Airport, whole window | nearest airport, hourly, vector mean 10:00 to 10:00 UTC | 1.04 to 4.28 |
| HRRR, burning hours | HRRR over the fire's box, vector mean 19:00 to 03:00 UTC | 3.12 to 4.35 |

**Result, the gate (tolerant F1 at 375 m).**

| Fire | Lead | Pack's daily wind | Airport, whole window | HRRR, burning hours | Rim ring on yesterday's growth (no model) |
|---|---|---|---|---|---|
| Bear | 1 / 3 | 0.741 / 0.617 | 0.742 / 0.618 | 0.758 / 0.663 | 0.823 / 0.756 |
| Brattain | 1 / 3 | 0.639 / 0.525 | 0.638 / 0.520 | 0.634 / 0.526 | 0.627 / 0.498 |
| Buck | 1 / 3 | 0.734 / 0.707 | 0.738 / 0.711 | 0.751 / 0.728 | 0.742 / 0.727 |
| Chimney (not pre-fire) | 1 / 3 | 0.692 / 0.589 | 0.690 / 0.588 | 0.684 / 0.578 | 0.634 / 0.511 |
| Ferguson* | 1 / 3 | 0.757 / 0.680 | 0.757 / 0.679 | 0.760 / 0.691 | 0.755 / 0.657 |
| Pier* | 1 / 3 | 0.783 / 0.692 | 0.784 / 0.696 | 0.783 / 0.696 | 0.755 / 0.680 |

| Arm | Lead | Above the daily wind by more than 0.05 | Below by more than 0.05 | Passes | Mean change, six fires | Largest change |
|---|---|---|---|---|---|---|
| Airport | 1 / 2 / 3 | none | none | no | +0.000 / +0.002 / +0.000 | Buck +0.004 / Buck +0.007 / Brattain −0.006 |
| HRRR, burning hours | 1 / 2 / 3 | none | none | no | +0.004 / +0.011 / +0.012 | Buck +0.017 / Bear +0.039 / Bear +0.046 |

**Result, the probability map and the over-burn.** Brier skill of the
model's map over "no growth" (mean over seeds), and forecast growth
over observed, one observation ahead:

| Fire | Skill: pack's daily wind | airport | HRRR, burning hours | Growth ratio: pack's daily wind | HRRR, burning hours |
|---|---|---|---|---|---|
| Bear | −0.799 | −0.741 | −0.569 | 2.49 | 2.17 |
| Brattain | +0.002 | −0.015 | +0.006 | 1.09 | 1.07 |
| Buck | −1.534 | −1.366 | −1.182 | 3.53 | 3.04 |
| Chimney (not pre-fire) | +0.137 | +0.153 | +0.168 | 1.01 | 0.90 |
| Ferguson* | −0.074 | +0.006 | −0.021 | 1.43 | 1.34 |
| Pier* | −0.378 | −0.346 | −0.294 | 1.94 | 1.81 |

(The growth ratio here is of the consensus mask, pooled; E76's 1.1 to
4.2 was of the probability map's expected cells.)

The wind-strength gene the filter learns goes *up* a little under the
stronger winds (0.75–0.84 to 0.77–0.91), not down.

**Does the wind change what the model knows about place? (after the
run, not pre-registered.)** E76's second gate, per wind arm: the gain
of a table reading distance and the model's probability over distance
alone, tables from the other five fires in the same arm.

| Wind given to the model | Lead | Bear | Brattain | Buck | Chimney (not pre-fire) | Ferguson* | Pier* | Mean |
|---|---|---|---|---|---|---|---|---|
| Pack's daily wind (E76) | 1 | +0.038 | +0.015 | +0.068 | +0.028 | +0.008 | +0.016 | +0.029 |
| Airport | 1 | +0.034 | +0.016 | +0.064 | +0.028 | +0.003 | +0.015 | +0.027 |
| HRRR, burning hours | 1 | +0.042 | +0.017 | +0.076 | +0.026 | +0.010 | +0.016 | +0.031 |
| Pack's daily wind (E76) | 3 | +0.043 | +0.027 | +0.151 | +0.040 | +0.012 | +0.013 | +0.047 |
| Airport | 3 | +0.032 | +0.027 | +0.121 | +0.040 | +0.001 | +0.015 | +0.039 |
| HRRR, burning hours | 3 | +0.065 | +0.029 | +0.155 | +0.037 | +0.018 | +0.013 | +0.053 |

The same, to within 0.01, on five fires; a little more on Bear at
three days. Whatever the model knows about which side burns, it does
not get it from the wind.

**No model: the Ellipse on each wind, both clocks** (mean IoU; the
Circle takes no wind):

| Fire | Circle | Ellipse, pack's daily wind: old clock | re-stamped | Ellipse, airport wind: old clock | re-stamped | Change |
|---|---|---|---|---|---|---|
| Bear | 0.541 | 0.513 | 0.518 | 0.496 | 0.479 | −0.017 |
| Brattain | 0.450 | 0.469 | 0.496 | 0.333 | 0.414 | +0.081 |
| Buck | 0.670 | 0.701 | 0.698 | 0.654 | 0.687 | +0.033 |
| Chimney (not pre-fire) | 0.372 | 0.247 | 0.247 | 0.205 | 0.208 | +0.003 |
| Ferguson* | 0.373 | 0.503 | 0.510 | 0.421 | 0.429 | +0.008 |
| Pier* | 0.559 | 0.566 | 0.563 | 0.510 | 0.519 | +0.009 |

Read 34 hours early (every report before E77), the airport Ellipse
was 0.08 too low on Brattain and 0.03 on Buck; elsewhere within
0.02. On the right clock it is still below the Ellipse on the pack's
wind on every fire, and E41's pattern stands (the wind-oriented
Ellipse beats the Circle on Brattain, Buck and Ferguson and loses on
Bear and Chimney).

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate fails for both arms at every lead | held |
| 2 | Tolerant F1 moves by 0.03 or less on at least four of six at one ahead, both arms | held: at most 0.017 |
| 3 | The filter turns the stronger wind down (the gene falls on at least five of six) | **failed**: it rises on five |
| 4 | What is left shows as over-burn: growth ratio up, cumulative IoU down, on at least four of six | **failed**, reversed: the growth ratio falls on all six and cumulative IoU rises on five |
| 5 | The Brier skill of the map moves by less than 0.05 on at least four of six, both arms | **failed**: it rises by more on three (airport) and four (burning hours) |
| 6 | The largest change in the airport arm is on Ferguson | **failed**: Buck, at +0.004; nothing moves |
| 7 | The Ellipse on airport wind moves by less than 0.02 between the clocks on at least four of six | held: four |

**Questions this raises, and what would answer them.**

1. *Is the model's over-burn partly a calm-wind artefact?* With a
   near-calm wind the model's spread is the same in every direction
   and the fire grows as a disc; with a wind it is cut back on three
   sides. The burning-hours wind takes 2 to 14 % off the
   over-burn. That makes it a free improvement to calibration, and
   belongs in the sweep of the model's over-confidence, now possible
   on 44 unseen fires (gridMET's daily wind there is already 2.4 to
   4.3 m/s). Folded into DS-046.
2. *Should the burning-hours wind become the model's default input on
   the pack?* It is better on Brier skill on all six fires, level on
   the masks, and needs no change to the binary. It also makes every
   earlier model number non-comparable. Recommendation: use it in
   DS-046's sweep as an arm, and decide the default there (rule 9: a
   default is a baseline, not a path).
3. *Do the Round 3 and Round 7 station-wind verdicts need re-running?*
   E14, E46 and E48 compared wind sources in configurations no longer
   used. On the current default the airport wind changes nothing, on
   the right clock. The audit's entries for them
   ([70a](70a-clock-audit-rounds-1-8.md), rows 28 to 39, 73, 79) can
   be marked: not re-run as such; the question they asked is answered
   here for the current model. No ticket.

**What this means.**

- Wind, as an input to this model, does not place fire. Three
  experiments, three winds, two clocks.
- Wind does set how much the model burns. The calm daily wind was
  inflating its growth; a real afternoon wind trims it.
- The station-log clock error (E77) mattered for one number in the
  record: the airport Ellipse on Brattain.

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Ours, pack's daily wind, one day ahead | Ours, airport wind, one day ahead | Ours, HRRR burning-hours wind, one day ahead | Rim ring on yesterday's growth, one day ahead (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|
| Bear | 0.837 | 0.839 | 0.846 | 0.895 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.865 | 0.866 | 0.864 | 0.69 | — |
| Buck | 0.869 | 0.875 | 0.881 | 0.931 | 0.61 | — |
| Chimney | 0.856 | 0.855 | 0.857 | 0.847 | 0.66 | — |
| Ferguson* | 0.882 | 0.886 | 0.885 | 0.893 | 0.52 | — |
| Pier* | 0.921 | 0.922 | 0.924 | 0.943 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

**Disclosures.** Seen before the plan: the wind each arm hands the
driver; one 8-member run on Bear (compared for equality only); the
Ellipse on Bear on both clocks. The burning-hours wind is HRRR's
*analysis* for the hours being forecast: a perfect wind forecast. It
goes in through the station-wind switch with a file per fire; no
change to the binary. Its direction is the box's vector-mean wind and
its speed the mean of the cells' speeds. The table of the model's
addition to distance per wind was made after the run. The two
batches ran on binaries built from the same source at two commits
(docs changed between them).

**Provenance.** Binaries `e29afe4` (airport arm) and `ddb9143`
(burning-hours arm), each a clean HEAD at its batch start; 30 runs each at 2 workers, 76 and 75
minutes; the daily-wind arm is E76's (`cac2b1f`); scripts at
`5fdd866` (runner) and the commit that adds this file.
