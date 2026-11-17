# E50 — unburnable cells · FINDING — not the handicap we suspected (one fire only), but the fuel map itself is from after the fires

_Round 8 (2026-11-17) · no ensemble, truth + fuel map + deterministic nulls only · runner `exp_r8_e50_unburnable.py` (`nulls` mode for part 5) · results `exp50_unburnable.json` · ticket DS-007 · not pre-registered in TEST_PLAN: the question and measures 1–5 were written in the ticket before the run; measure 6 is post-hoc · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** We suspected the model was handicapped against the Circle
because it cannot burn "unburnable" cells (roads, rock, water) while the
Circle grows straight through them, and a paper on this same dataset
reports that 41.3 % of Chimney's observed burn lies in such cells. On our
scenarios that number is 1.2 %. The share is 1–5 % on five fires and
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
- The 41.3 % figure from the neural-CA paper (as relayed in the November
  literature review, not read in full by us) does not describe this
  dataset under the standard FBFM40 non-burnable codes. Either it was
  misread or the paper defines "non-burnable" differently. It should not
  be quoted until checked (DS-020).
- The fuel map cannot be trusted to say where the fire should go. On
  four fires it pushes the model *away* from the true footprint; on two
  it pulls toward it. How much of either is the scar, and how much is
  the vegetation that stood there before the fire, cannot be told from
  this map alone. Every earlier conclusion that
  depended on fuel class — the veg-factor ordering, the fuel-line
  experiments (E23), spotting by fuel — was drawn on this map.
- It also changes how to read published scores on this dataset. A model
  with learned per-cell parameters fed these layers can read the scar's
  outline straight from its inputs (canopy cover and vegetation height
  drop inside a burn). That is a caveat for the external-benchmark table
  (DS-021), to be confirmed against the paper's input list.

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

**Provenance.** `binary_git b12785f-dirty` (working tree with the E50
`nulls`-mode change, uncommitted at run time). Dataset
`validation/data/dataset.hdf5` fetched 2026-11-17 from the README's URL.
Scenarios converted the same day with `convert_pytorchfire.py` at
`b12785f`. Nulls reports in `results/experiments/exp50_unburnable/`.
The `nulls` report gained seven keys (`radial_barrier_iou`,
`brier_radial_barrier` per observation; `mean_`/`final_radial_barrier_iou`,
`mean_brier_radial_barrier`, `unburnable_cells`,
`unreachable_burnable_cells` at the top level); no existing value changed.
