# E50 — unburnable cells · FINDING — not the handicap we suspected (one fire only), but the fuel map itself is from after the fires

_Round 8 (2026-11-17) · no ensemble, truth + fuel map + deterministic nulls only · runner `exp_r8_e50_unburnable.py` (`nulls` mode for part 5) · results `exp50_unburnable.json` · ticket DS-007 · not pre-registered in TEST_PLAN: the question and measures 1–5 were written in the ticket before the run; measure 6 is post-hoc · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** We suspected the model was handicapped against the Circle
because it cannot burn "unburnable" cells (roads, rock, water) while the
Circle grows straight through them, and a paper on this same dataset
was relayed to us as reporting 41.3 % of Chimney's observed burn in such
cells (a misreading: that figure is cells without tree canopy, see
below). On our scenarios the unburnable share is 1.2 %. The share is 1–5 % on five fires and
12.7 % on Brattain (barren ground). A Circle made to obey the model's
barriers scores the same as the plain Circle on three fires, lower on
Brattain (−0.037) and Buck (−0.017), and *higher* on Chimney (+0.027):
the barriers are mostly real fire boundaries, not a handicap. Brattain is
the one fire where the handicap accounts for the model's whole gap to the
Circle.

Looking at the fuel layer turned up something bigger. Its name,
`230FBFM40`, is LANDFIRE version 2.3.0 — the 2022 map, made two to six
years after these fires. LANDFIRE re-codes fuels inside burn scars, and
the scar is visible in our inputs: on Ferguson, timber-understory fuel is
15 % of the cells just inside the final perimeter and 47 % just outside;
timber litter is 41 % inside and 16 % outside. Every fuel-dependent
result in this campaign, and in the papers that use this dataset, was
computed on a fuel map that already contains the answer's footprint.

**Question.** How much of the observed burn sits where the model cannot
burn, how much does the Circle gain by ignoring that, and what is the
most a perfect model could score?

**What we ran.** `exp_r8_e50_unburnable.py`, reading the raw HDF5 (fuel
codes, daily masks) directly:

1. Share of observed burned cells whose fuel code is outside the six
   burnable families (the converter makes those `Inactive`), by code,
   excluding the ignition cells (always set Burning).
2. Two ceilings: the IoU of a perfect model that burns every observed
   cell it can (`burnable`), and one that can only reach cells connected
   to the ignition through burnable cells (`reachable`).
3. Distance from each observed-burned unburnable cell to the nearest
   burnable cell (half the width of the feature it sits in), against the
   truth's stated 375 m accuracy.
4. Unburnable share of the whole grid and of the 1 km ring outside the
   final perimeter.
5. A new null in `nulls` mode, the **barrier-obeying Circle**
   (`radial_barrier_iou`): same area target as the Circle, but distance
   is the shortest path that stays on burnable cells, 8-neighbour, the
   same way the model spreads.
6. Post-hoc: fuel-family shares just inside (0–300 m) and just outside
   (150–450 m, clear of the truth's blur) the final perimeter, and the
   mean `veg_factor` the model is handed inside the perimeter and in the
   2 km ring around it.

**Result 1 — share and ceilings.**

| Fire | Observed burn in unburnable cells (final / worst day) | Mostly | Ceiling, burnable (mean / worst day) | Ceiling, reachable (mean) | Unburnable: grid / 1 km ring |
|---|---|---|---|---|---|
| Bear 2020 | 1.0 % / 1.0 % | barren, water | 0.993 / 0.990 | 0.993 | 3.2 % / 1.8 % |
| Brattain 2020 | 12.7 % / 12.9 % | barren (11.7 %) | 0.884 / 0.873 | 0.882 | 10.9 % / 8.0 % |
| Buck 2017 | 4.8 % / 6.1 % | urban (3.1 %), barren | 0.963 / 0.958 | 0.963 | 5.4 % / 6.8 % |
| Chimney 2016 | 1.2 % / 1.9 % | water, urban | 0.987 / 0.985 | 0.987 | 7.2 % / 5.6 % |
| Ferguson 2018 | 2.8 % / 4.6 % | barren, urban | 0.967 / 0.954 | 0.966 | 3.9 % / 4.1 % |
| Pier 2017 | 0.8 % / 1.0 % | barren, urban | 0.994 / 0.993 | 0.994 | 1.9 % / 2.9 % |

The two ceilings agree to 0.002 everywhere: barriers do not cut any real
part of these fires off from the ignition. Every observed-burned
unburnable cell is within 187.5 m of a burnable one (median 30 m, largest
175 m, on Brattain), so every such feature is narrower than the truth
can resolve: the truth mask paints over roads, streams and rock bands
that the fire in fact went around or jumped.

On Ferguson and Bear, unburnable cells are several times denser in the
first 150 m outside the final perimeter than further out (Ferguson
10.9 % against 2.5–4.6 %, Bear 7.7 % against about 1 %): those two fires
stopped against them. Buck and Chimney show a weaker rise (8 % against
5–7 %); Brattain and Pier show none worth naming.

**Result 2 — the barrier-obeying Circle.** Mean IoU over all
observations.

| Fire | Circle | Barrier-obeying Circle | Difference (range over days) | Recommended model (E33, five seeds) |
|---|---|---|---|---|
| Bear 2020 | 0.541 | 0.541 | +0.000 (−0.002 … +0.005) | 0.479 |
| Brattain 2020 | 0.450 | 0.412 | −0.037 (−0.045 … −0.009) | 0.416 |
| Buck 2017 | 0.670 | 0.653 | −0.017 (−0.029 … −0.004) | 0.590 |
| Chimney 2016 | 0.372 | 0.399 | +0.027 (+0.007 … +0.048) | 0.434 |
| Ferguson 2018 | 0.373 | 0.369 | −0.004 (−0.018 … +0.020) | 0.344 |
| Pier 2017 | 0.559 | 0.561 | +0.002 (+0.000 … +0.005) | 0.535 |

The model column is copied from [round-7.md](round-7.md), not re-run
here, and is a one-window-ahead ensemble score, so read it against the
two Circle columns only as the campaign always has. On that reading the
model moves from "loses" to "ties" on Brattain when the Circle has to
obey the same barriers, and nothing else changes: it still wins only on
Chimney, by 0.035 instead of 0.062.

**Result 3 — the fuel map is post-fire (post-hoc).** LANDFIRE names a
version for the last disturbance year it includes: 2.3.0 is LF 2022
([naming convention](https://www.landfire.gov/LFNameConvention)). All
`230*` layers in the dataset (fuel model, canopy cover/height/bulk
density, vegetation type/cover/height) are that version.

| Fire | Largest step in family share at the perimeter (just inside → just outside) | Mean `veg_factor`: inside / 2 km ring |
|---|---|---|
| Bear 2020 | timber litter 75 % → 59 % (timber understory 9 % → 21 %) | 0.591 / 0.690 |
| Brattain 2020 | shrub 11 % → 19 % | 0.936 / 0.951 |
| Buck 2017 | timber understory 12 % → 28 % | 0.698 / 0.676 |
| Chimney 2016 | timber understory 14 % → 7 % | 0.885 / 0.915 |
| Ferguson 2018 | timber understory 15 % → 47 % (timber litter 41 % → 16 %) | 0.797 / 0.839 |
| Pier 2017 | shrub 11 % → 24 % | 0.927 / 0.876 |

Ferguson's step is abrupt: timber litter is 40–42 % in every band from
the perimeter to 3 km inside, 25 % in the first 150 m outside and
13–17 % beyond. That is a mapped scar edge, not a vegetation gradient.
Bear shows the same direction spread over about 600 m. The model's
first-guess factors make timber litter the slowest fuel (0.5) and timber
understory faster (0.8), so on Bear, Chimney, Ferguson and Brattain the
model is told the ground the fire actually took is *less* flammable than
the ground around it; on Pier and Buck the reverse.

**What it means.**

- The unburnable-cell handicap is real on one fire (Brattain) and small
  or absent on the rest. It does not explain losing to the Circle.
- The barrier-obeying Circle is the like-for-like null for any model
  that respects `Inactive` cells. Report it beside the plain Circle from
  now on; keep the plain Circle as the headline so earlier rounds stay
  comparable.
- The 41.3 % figure from the neural-CA paper was misread in the November
  literature review. Read in full since (arXiv 2606.11676, section 1):
  it is the share of Chimney's final burned area "outside mapped fuel
  coverage" under a *canopy* fuel mask, that is, cells with no tree
  canopy. The dataset reproduces it exactly as the share of the final
  burn with zero canopy cover: Chimney 41.3 %, Brattain 65.3 %, Buck
  36.9 %, Ferguson 28.9 %, Pier 23.5 %, Bear 11.3 %. Those cells are
  grass and shrub, which our model burns. The figure describes a
  weakness of models that take fuel from canopy layers (PyTorchFire),
  not of one that uses FBFM40 fuel models.
- The fuel map cannot be trusted to say where the fire should go. On
  four fires it pushes the model *away* from the true footprint; on two
  it pulls toward it. How much of either is the scar, and how much is
  the vegetation that stood there before the fire, cannot be told from
  this map alone. Every earlier conclusion that
  depended on fuel class — the veg-factor ordering, the fuel-line
  experiments (E23), spotting by fuel — was drawn on this map.
- It also changes how to read published scores on this dataset. The
  neural-CA model's network takes the 2022 fuel model, canopy cover,
  canopy height and canopy bulk density as inputs (its repository's
  `src/config.yaml` and `src/preprocessing.py`, read 2026-11-17), learns
  per-cell parameters from them, and its shipped configuration trains
  on days 0–10 of all six fires with no fire held out. A network fed
  layers that contain the scars can learn their outline. How much of its
  reported IoU (event means 0.52–0.74) comes from that cannot be told
  without re-running it on pre-fire layers; the caveat goes in the
  external-benchmark table (DS-021).

**Decision (DS-007's a/b/c).** None of the three as a model change yet.
Brattain's ceiling (0.873–0.884) is below the ticket's 0.9 line, but its
"barren" cells are 2022 ground cover inside a 2020 burn scar and may be
the scar itself. Replace the fuel layers with pre-fire vintages first
(follow-up ticket), re-run this audit, and only then decide whether
sub-375 m unburnable features should be passable.

**Questions this raises.**

1. How much of the model's gap to the Circle closes with pre-fire fuels
   alone? (Bear and Ferguson are the fires to watch: largest step, and
   the two where the model is pointed away from the footprint.)
2. With uniform fuel (every burnable cell the same factor), does the
   recommended configuration score better or worse than with this map?
   Cheap to run, and it bounds what the post-fire map costs or gives.
3. Are Brattain's barren cells present in the pre-fire map?
4. Do the canopy and vegetation layers carry the scar more sharply than
   the fuel model does? (Relevant to any model that reads them.)

**Verdict.** Hypothesis mostly rejected: unburnable cells cost the model
its gap on Brattain only. New finding: the dataset's LANDFIRE layers
post-date all six fires and carry the burn scars.

**Later.** Pre-fire LANDFIRE layers (LF 2016 Remap for the 2017–2020
fires, an earlier version for Chimney 2016); uniform-fuel control;
barrier-obeying Circle added to the ensemble modes' reports.

**Addendum, same day — the audit repeated on pre-fire fuels.**
`fetch_landfire.py` pulled LANDFIRE 2016 Remap (version 2.0.0) onto each
fire's grid from LANDFIRE's open Web Coverage Service, and
`exp_r8_e50_unburnable.py --fuel lf2016` re-ran every measure on it
(`exp50_unburnable_lf2016.json`). This answers questions 3 and 4 above
and part of 1.

| Fire | Observed burn in unburnable cells: 2022 map → 2016 map | Barrier-obeying Circle − Circle: 2022 → 2016 | Largest family step at the perimeter, 2016 map | Mean `veg_factor` inside / ring: 2022 → 2016 |
|---|---|---|---|---|
| Bear 2020 | 1.0 % → 1.1 % | +0.000 → +0.000 | timber understory 67 % → 75 % | 0.591 / 0.690 → 0.756 / 0.732 |
| Brattain 2020 | 12.7 % → 12.1 % | −0.037 → −0.036 | grass-shrub 54 % → 58 % | 0.936 / 0.951 → 0.930 / 0.956 |
| Buck 2017 | 4.8 % → 2.5 % | −0.017 → −0.015 | timber litter 34 % → 43 % | 0.698 / 0.676 → 0.752 / 0.703 |
| Chimney 2016 | 1.2 % → 1.9 % | +0.027 → +0.023 | **grass-shrub 33 % → 10 %** | 0.885 / 0.915 → 0.877 / 0.847 |
| Ferguson 2018 | 2.8 % → 2.4 % | −0.004 → −0.004 | timber litter 38 % → 34 % | 0.797 / 0.839 → 0.707 / 0.753 |
| Pier 2017 | 0.8 % → 0.7 % | +0.002 → +0.001 | timber litter 34 % → 26 % | 0.927 / 0.876 → 0.727 / 0.830 |

- **The scar step is gone on five fires.** Ferguson's timber understory
  is 40 % just inside the perimeter and 36 % just outside on the 2016
  map; it was 15 % and 47 % on the 2022 map. What remains (4–9 points)
  is the size of ordinary vegetation change across a few hundred metres.
- **Chimney has no pre-fire fuel map.** LANDFIRE 2016 includes 2016
  disturbances: its fuel-disturbance layer is set on 98 % of Chimney's
  final perimeter and 5 % of the ring, and grass-shrub jumps from 10 %
  outside to 33 % inside. LANDFIRE no longer distributes any earlier
  fuel map (checked: Web Coverage Service, full-extent downloads,
  product service, ScienceBase archive). Chimney is the one fire the
  model beats the Circle on, and it is the one fire whose fuel map
  contains its own scar under either vintage.
- **Brattain's barren ground is real.** 11.7 % of its observed burn is
  mapped barren before the fire too, in features no wider than 350 m.
  The truth mask paints over rock the fire went around. The fair
  comparison is the barrier-obeying Circle (model 0.416, barrier Circle
  0.413 on the 2016 map); whether to let fire cross such features is
  left to a later experiment, since it changes the model and the
  comparison already holds without it.
- **The two maps disagree widely.** The fuel *class* changes on 36–55 %
  of all cells between the 2016 and 2022 maps, far outside the scars:
  LANDFIRE re-derived its fuel assignment between versions. The mean
  factor inside against the ring flips sign on Bear, Chimney and Pier.
  A model whose "where" signal is six classes with guessed factors is
  reading a layer that does not agree with its own next edition.
- **LANDFIRE's own disturbance map for each fire's year** covers 100 %
  of the pack's final perimeter on all six fires and 5–7 % of the 2 km
  ring on five. The pack's final masks are that agency perimeter. On
  Bear it covers 75 % of the ring: the pack's "Bear 2020" is part of a
  larger burned area (the North Complex), so its masks stop where the
  pack's crop or date range stops, not where the fire did.

The `make_fuel_variants.py prefire_lf2016` scenario variant is the
Round 8 working input for the five fires that have a pre-fire map
(TEST_PLAN v2.1, process rule 7). E51 and E52 measure what the change
does to the recommended configuration.

**Provenance.** `binary_git b12785f-dirty` (working tree with the E50
`nulls`-mode change, uncommitted at run time). Dataset
`validation/data/dataset.hdf5` fetched 2026-11-17 from the README's URL.
Scenarios converted the same day with `convert_pytorchfire.py` at
`b12785f`. Nulls reports in `results/experiments/exp50_unburnable/`.
The `nulls` report gained seven keys (`radial_barrier_iou`,
`brier_radial_barrier` per observation; `mean_`/`final_radial_barrier_iou`,
`mean_brier_radial_barrier`, `unburnable_cells`,
`unreachable_burnable_cells` at the top level); no existing value changed.
