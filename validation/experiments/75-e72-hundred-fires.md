# E72 — do the rings hold on a hundred fires they have never seen? · FINDING — the direction holds and the size halves: the ring from the edge that moved beats the plain ring on 96 fires of 100 and is never clearly worse, but by more than 0.05 on 66, one short of the gate; and on the whole-mask score "the fire does nothing" beats every ring on four fires in five

_Round 9 (2026-11-19) · no model: mask-only forecasters on 100 western-US fires from the FEDS archive, 2016–2021, drawn by a fixed rule and a seeded sample, none touched by any earlier experiment · 12-hourly perimeters on a 125 m grid, real satellite-pass times · 3,535 one-day forecasts · runner `exp_r9_e72.py` (`--table` rebuilds every table) · data `scripts/fetch_feds_fires.py` · results `exp72_feds_fires.json` · pre-registered TEST_PLAN v3.9 · ticket DS-018 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** Every conclusion of this round about forecasters with
no model in them was drawn from six fires, and each choice in them
was made looking at those six. So the same forecasters were run on a
hundred fires nobody had looked at. The main choice holds in
direction: starting the ring from the edge that moved, instead of
from the whole perimeter, is better on 96 fires of 100 and worse by
more than 0.05 on none. It is smaller than on the six: a median gain
of 0.075 tolerant F1 where the six gave 0.06 to 0.22, and more than
0.05 on 66 fires, where the gate I set asked for two thirds. It
fails that gate by one fire. Three other things are different out of
sample. The scores are much lower (the rim ring on yesterday's growth
has a median of 0.50, against 0.63 to 0.82 on the six). Not knowing
the area costs more (a median of 0.08, rising to 0.12 at three days).
And on the overlap of everything burned, "no growth" beats the rim
ring on 81 fires of 100, which on the six it did on one (Buck): seen every
twelve hours through cloud and smoke, a fire stands still on half
its steps, and a forecaster that always adds yesterday's growth pays
for it.

**Question.** Do the six-fire choices (the edge that moved; one day
of it; "the same growth as yesterday") hold on fires they were not
chosen on?

**What we ran.** A hundred fires from the FEDS archive: western US,
2016–2021, final area 50–3,000 km², at least six days long, sampled
from the 346 that qualify (stratified by year, seed 0), disjoint from
the six campaign fires. No fuel map, so no barriers; rings grow by
straight-line distance. A forecast is issued at every step that has
two earlier steps and scored 2, 4 and 6 steps later (one, two, three
days) on everything burned since, with the six-fire scores. Targets
under 50 new cells (0.8 km²) are skipped.

| Name | What it is |
|---|---|
| No growth | the issuing perimeter, unchanged |
| Plain ring | grown evenly from the whole perimeter |
| Rim ring, one-day edge | grown evenly from the edge that burned in the last two steps |
| Rim ring, 12-hour edge | the same, the last step only |
| on yesterday's growth | to the issuing area plus the last day's growth rate times the hours ahead |
| handed the observed area | to the observed area at the scored time: a ceiling, not a forecast |

**Result, tolerant F1.** Median over the hundred fires, with the lower
and upper quartile.

| Forecaster | One day ahead | Two days | Three days |
|---|---|---|---|
| Plain ring, on yesterday's growth | 0.397 (0.348–0.473; 100 fires) | 0.400 (0.339–0.467; 100 fires) | 0.394 (0.327–0.455; 100 fires) |
| Rim ring, one-day edge, on yesterday's growth | 0.503 (0.436–0.562; 100 fires) | 0.468 (0.410–0.534; 100 fires) | 0.440 (0.391–0.521; 100 fires) |
| Rim ring, 12-hour edge, on yesterday's growth | 0.479 (0.411–0.556; 100 fires) | 0.445 (0.406–0.528; 100 fires) | 0.428 (0.386–0.507; 100 fires) |
| Plain ring, handed the observed area | 0.469 (0.402–0.533; 100 fires) | 0.484 (0.415–0.555; 100 fires) | 0.497 (0.413–0.559; 100 fires) |
| Rim ring, one-day edge, handed the observed area | 0.596 (0.520–0.633; 100 fires) | 0.588 (0.517–0.634; 100 fires) | 0.575 (0.510–0.633; 100 fires) |
| Rim ring, 12-hour edge, handed the observed area | 0.569 (0.510–0.632; 100 fires) | 0.577 (0.522–0.624; 100 fires) | 0.574 (0.520–0.619; 100 fires) |

**The gate, and the other comparisons, fire by fire.**

| Comparison | Lead | Above | Within | Below | Median difference |
|---|---|---|---|---|---|
| Rim ring against plain ring, both on yesterday's growth (the gate) | 1 d | 66 | 34 | 0 | +0.075 |
| Rim ring against plain ring, both on yesterday's growth (the gate) | 2 d | 50 | 50 | 0 | +0.050 |
| Rim ring against plain ring, both on yesterday's growth (the gate) | 3 d | 44 | 56 | 0 | +0.041 |
| Rim ring against plain ring, both handed the observed area | 1 d | 75 | 24 | 1 | +0.096 |
| Rim ring against plain ring, both handed the observed area | 2 d | 67 | 32 | 1 | +0.080 |
| Rim ring against plain ring, both handed the observed area | 3 d | 60 | 38 | 2 | +0.065 |
| 12-hour edge against one-day edge, on yesterday's growth | 1 d | 5 | 78 | 17 | -0.020 |
| 12-hour edge against one-day edge, on yesterday's growth | 2 d | 3 | 87 | 10 | -0.015 |
| 12-hour edge against one-day edge, on yesterday's growth | 3 d | 1 | 90 | 9 | -0.012 |
| What not knowing the area costs the rim ring | 1 d | 73 | 27 | 0 | +0.082 |
| What not knowing the area costs the rim ring | 2 d | 82 | 18 | 0 | +0.102 |
| What not knowing the area costs the rim ring | 3 d | 84 | 16 | 0 | +0.120 |

The gate row is the first: 66 above, 34 within, none below. Two
thirds of a hundred is 67. The four fires just under the line are at
+0.045 to +0.049. Of the hundred differences 96 are positive; the
lowest is −0.042 and the mean +0.086. By fire size the median margin
is 0.068 (50–100 km², 38 fires), 0.080 (100–300 km², 39) and 0.068
(over 300 km², 23).

**Strict IoU.**

| Forecaster | One day ahead | Two days | Three days |
|---|---|---|---|
| Plain ring, on yesterday's growth | 0.143 (0.119–0.174; 100 fires) | 0.157 (0.131–0.196; 100 fires) | 0.165 (0.136–0.197; 100 fires) |
| Rim ring, one-day edge, on yesterday's growth | 0.203 (0.171–0.241; 100 fires) | 0.213 (0.172–0.243; 100 fires) | 0.208 (0.175–0.252; 100 fires) |
| Rim ring, 12-hour edge, on yesterday's growth | 0.209 (0.164–0.237; 100 fires) | 0.215 (0.164–0.243; 100 fires) | 0.203 (0.168–0.241; 100 fires) |
| Plain ring, handed the observed area | 0.184 (0.150–0.216; 100 fires) | 0.213 (0.168–0.252; 100 fires) | 0.226 (0.180–0.264; 100 fires) |
| Rim ring, one-day edge, handed the observed area | 0.264 (0.229–0.299; 100 fires) | 0.288 (0.252–0.326; 100 fires) | 0.294 (0.257–0.335; 100 fires) |
| Rim ring, 12-hour edge, handed the observed area | 0.259 (0.234–0.300; 100 fires) | 0.284 (0.250–0.327; 100 fires) | 0.290 (0.258–0.340; 100 fires) |

**Cumulative IoU.**

| Forecaster | One day ahead | Two days | Three days |
|---|---|---|---|
| No growth | 0.865 (0.819–0.899; 100 fires) | 0.814 (0.746–0.863; 100 fires) | 0.784 (0.703–0.838; 100 fires) |
| Plain ring, on yesterday's growth | 0.834 (0.773–0.874; 100 fires) | 0.770 (0.681–0.830; 100 fires) | 0.725 (0.627–0.795; 100 fires) |
| Rim ring, one-day edge, on yesterday's growth | 0.848 (0.796–0.886; 100 fires) | 0.794 (0.719–0.850; 100 fires) | 0.741 (0.670–0.818; 100 fires) |
| Rim ring, 12-hour edge, on yesterday's growth | 0.843 (0.795–0.882; 100 fires) | 0.793 (0.713–0.847; 100 fires) | 0.738 (0.665–0.814; 100 fires) |
| Plain ring, handed the observed area | 0.858 (0.805–0.884; 100 fires) | 0.817 (0.758–0.854; 100 fires) | 0.782 (0.718–0.834; 100 fires) |
| Rim ring, one-day edge, handed the observed area | 0.875 (0.829–0.899; 100 fires) | 0.835 (0.776–0.877; 100 fires) | 0.807 (0.747–0.861; 100 fires) |
| Rim ring, 12-hour edge, handed the observed area | 0.869 (0.831–0.898; 100 fires) | 0.831 (0.780–0.871; 100 fires) | 0.805 (0.751–0.858; 100 fires) |

"No growth" has the highest median at one day of anything that is a
forecast. Fire by fire it is at or above the rim ring on yesterday's
growth on 81 of 100 at one day, 76 at two, 73 at three.

**How much.**

| One day ahead | Two days | Three days |
|---|---|---|
| 0.98 (0.88–1.21) | 1.01 (0.97–1.40) | 1.05 (0.99–1.75) |

In total "the same as yesterday" is about right on the median fire
(0.98) and the spread between fires is wide: from a sixth of the real
growth to nearly ten times it.

**The six campaign fires, as this product draws them** (not in the
hundred):

| FEDS fire | Area, km2 | Plain ring, yesterday's growth | Rim ring, yesterday's growth | Rim ring, handed the area |
|---|---|---|---|---|
| Chimney_2016 | 213 | 0.412 | 0.598 | 0.610 |
| Pier_2017 | 162 | 0.453 | 0.534 | 0.612 |
| Buck_2017 | 65 | 0.556 | 0.702 | 0.709 |
| Ferguson_2018 | 450 | 0.495 | 0.658 | 0.696 |
| Bear_2020 | 1429 | 0.234 | 0.331 | 0.443 |
| Brattain_2020 | 214 | 0.464 | 0.581 | 0.638 |

On the pack's masks the rim ring on yesterday's growth scored 0.63 to
0.82 on these fires (E63). On FEDS's it scores 0.53 to 0.70 on five
of them, and 0.33 on "Bear", which here is the whole North Complex.
The same fires are harder on this truth; the hundred are not unusual
fires.

**Added after the run: is it the gaps?** Question 1 below asks
whether the lower scores come from passes with no detection and from
fires that are several polygons. The same forecasts, kept only when
the last day and every step of the target period had new detections
and the fire was one polygon at issue (`--clean`; 80 fires have at
least five such forecasts):

| Forecaster | One day ahead | Two days | Three days |
|---|---|---|---|
| Plain ring, on yesterday's growth | 0.429 (0.367–0.496; 80 fires) | 0.446 (0.364–0.522; 80 fires) | 0.439 (0.369–0.528; 80 fires) |
| Rim ring, one-day edge, on yesterday's growth | 0.537 (0.479–0.595; 80 fires) | 0.527 (0.457–0.600; 80 fires) | 0.509 (0.449–0.587; 80 fires) |
| Rim ring, 12-hour edge, on yesterday's growth | 0.528 (0.446–0.590; 80 fires) | 0.511 (0.433–0.578; 80 fires) | 0.496 (0.431–0.568; 80 fires) |
| Plain ring, handed the observed area | 0.472 (0.420–0.540; 80 fires) | 0.506 (0.441–0.571; 80 fires) | 0.512 (0.435–0.587; 80 fires) |
| Rim ring, one-day edge, handed the observed area | 0.619 (0.547–0.660; 80 fires) | 0.608 (0.550–0.682; 80 fires) | 0.607 (0.554–0.682; 80 fires) |
| Rim ring, 12-hour edge, handed the observed area | 0.597 (0.541–0.643; 80 fires) | 0.603 (0.537–0.657; 80 fires) | 0.600 (0.532–0.656; 80 fires) |

Slightly higher (the rim ring on yesterday's growth 0.54 against
0.50 at one day, 0.51 against 0.44 at three), the margin over the
plain ring the same (+0.078; above by more than 0.05 on 57 of 80
fires), still far from the six fires' 0.63–0.82. Gaps and merged
objects are a small part of it. What is left is the truth itself
(1 km hulls on a 125 m grid) or the fires.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | The gate passes | **failed**, by one fire: 66 of 100 above by more than 0.05, none below |
| 2 | Median margin at one day at least 0.08 | **failed**, narrowly: 0.075 |
| 3 | Not knowing the area costs the rim ring a median of 0.03–0.10 at one day | held (0.082) |
| 4 | "The same as yesterday" over-forecasts: median ratio 1.0–1.3 at one day | **failed**, narrowly: 0.98 |
| 5 | The 12-hour edge within 0.03 of the one-day edge on the median fire | held (−0.020; clearly worse on 17 fires, better on 5) |
| 6 | "No growth" at or above the rim ring on cumulative IoU on fewer than a third of fires | **failed**: 81 of 100 |

The plan's reading of a failed gate was that "the edge that moved" is
a property of six fires or of the pack's masks. By the rule it fails.
What the numbers show is narrower than that reading: the effect is
there on nearly every fire and is about half the size it has on the
six. I report both and change no rule after the fact.

**Questions this raises, and what would answer them.**

1. *Why is everything lower on this truth?* Three candidates, all
   properties of the product and not of the fires. (a) A pass with no
   detection repeats the perimeter, and the next clear pass shows
   several half-days at once: the largest single step is 30 % or more
   of the final area in 22 of these fires. Neither "yesterday's
   growth" nor "the edge that moved" means much across such a gap.
   (b) Perimeters are 1 km hulls: growth under about a kilometre is
   partly the hull re-fitting. (c) Three fires in four are several
   FEDS objects under one id, growing as separate polygons.
   *Done, above:* (a) and (c) explain little. (b) remains, and
   cannot be separated from "these fires are harder" without a second
   truth for the same fires.
2. *Does "no growth" winning on cumulative IoU say the rings are
   bad forecasts?* It says half of all steps add nothing and a
   forecaster should know which. That is the amount problem again,
   now with 3,535 fire-days to learn from instead of 140.
   *Follow-up (data being fetched):* daily gridMET fire weather per
   fire, the change in growth against the change in weather as in
   E67, fitted on 2016–2019 and tested on 2020–2021; and a
   two-stage amount (does it grow at all; if so how much).
3. *Is the six-fire pack's truth easier than reality, or FEDS's
   harder?* The pack's daily masks are interpolated to one clean map
   a day by a method we have not seen; FEDS's are raw 12-hourly
   hulls. A third source would say: agency infrared perimeters exist
   for the 2020 fires (DS-011's notes). Not followed up yet.
4. *Finer history does not help here either.* The 12-hour edge is
   slightly worse than the one-day edge, as the two-day edge was
   worse on the six (E64). One day is the right length on both
   clocks, though for different reasons: half the 12-hour steps are
   empty.

**What this means.**

- The rim ring stays the better no-model shape, with an honest effect
  size from a hundred fires: about +0.08 tolerant F1 over a plain ring
  at one day, +0.04 at three, not the +0.06 to +0.22 of the six.
- The six-fire levels (0.63–0.82) are not to be quoted as what a
  ring forecaster achieves in general. On this set it is 0.50.
- The hundred-fire set is now the test bed for anything that claims
  to forecast: it is out of sample, on a correct clock, and large
  enough to fit on some years and test on others. Terrain and fuel
  for it are a data task not yet started; weather is being fetched.
- On the whole-mask score, any forecaster on this truth has to beat
  "no growth" first. No ring here does.

**Published results beside ours.** Different fires, so context only
(`validation/external_benchmarks.json`): ELMFIRE and FARSITE, untuned,
mean Jaccard 0.18 against final scars over a large set of US fires;
ForeFire stopped at the observed area, 80 Corsican fires, mean Jaccard
0.29 for the best of four spread models per fire. Here, one day ahead
on a hundred fires, the rim ring's cumulative IoU has a median of 0.85
and "no growth" 0.87, which says again that whole-mask overlap is
mostly a measure of how recently the forecaster saw the fire. On new
fire only, FireGraphNet reports PR-AUC 0.071 against a ring-distance
null's 0.037 on held-out fires at 12 hours; our strict IoU on new
fire at one day is 0.14 for the plain ring and 0.20 for the rim ring.
Not the same metric.

**Disclosures.** The fire set was built, and its oddities listed
(cloud gaps, merged objects, idle tails), before the plan was
written; none of that is a score. The runner was checked on a
synthetic fire and on the first three fires for forecast counts
only. The set was built by a delegated agent to a written rule; I
checked the six campaign fires' rasters against the earlier ones
through its report (areas within 0.8 % at every step) and did not
re-derive the selection. Fires in the set reached 50 km² and lasted
six days: a forecaster is not told that in advance.

**Provenance.** Scripts at the commit that pre-registered v3.9; FEDS
CONUS archive v1.4.1 (Zenodo 22921773), read 2026-11-19; no binary;
407 s.
