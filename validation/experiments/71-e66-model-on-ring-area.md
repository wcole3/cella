# E66 — the model's shape on the ring's amount · NEGATIVE — with its amount fixed by "the same growth as yesterday", the model's burn-probability map places new fire no better than a ring from the edge that moved, and worse on Bear; both gates fail; cutting the map repairs the over-burn on cumulative IoU and nothing else

_Round 9 (2026-11-18/19) · 32 members, seeds 0–4, the default forecast mode (`SMC_STATE_CORRECTION=fresh`, `SMC_SEED_RIM=recent`) with `SMC_LEAD=3` · six fires, `prefire_lf2016` variant · 30 runs · runner `exp_r9_e66.py` (`--table` rebuilds every table) · results `exp66_model_on_ring_area.json`, raw reports in `exp66_model_on_ring_area/` · pre-registered TEST_PLAN v3.3 · ticket DS-033 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** The rebuilt model burns 1.1–3.9 times the real growth
(E61, E63). The cheapest repair is to stop trusting its amount: take
the area from "the same growth as yesterday" and keep only the
*order* in which the ensemble thinks cells burn, cutting its
burn-probability map at that area. If the model's spread rule knows
anything about where fire goes that a ring does not, this is where it
would show. It does not show. Against the ring grown from the edge
that moved, on the same area, the cut map is within 0.05 tolerant F1
on four pre-fire fires and 0.08–0.10 behind on Bear. Against the
model's own forecast it is level on tolerant F1, better on cumulative
IoU where the model over-burns (Bear +0.02 to +0.06, Buck +0.05 to
+0.06) and, which I did not expect, *worse* on strict IoU on five of
six fires: with fewer cells to spend, the map spends them in the
wrong places more often than the fuller forecast did. Both gates
fail. One caution on all of this: these runs, like every model run
before E67, read their wind a day and a half early. E69 measures what
that cost.

**Question.** With its amount taken from the ring, is the model's
shape a better forecaster than its own 0.5 threshold (gate A), and
than the rim ring on the same area (gate B)?

**What we ran.** E61's 30 runs again, unchanged, on a binary that
records two more forecasters at every lead:

| Name | What it is |
|---|---|
| Model, its own amount | the ensemble's burn probability at 0.5 or more (E61's forecast) |
| Model's map cut at yesterday's growth | the most probable cells first, up to the issuing area plus yesterday's growth rate times the hours ahead |
| Rim ring on yesterday's growth | E63's no-model forecaster, grown to the same area |

The runner checked that every forecaster E61 recorded is unchanged,
seed for seed and window for window, and that the rim ring equals
E63's.

**Result, tolerant F1 (the gates).** On fire since the forecast was
issued, pooled over every forecast.

| Fire | Lead | Model, its own amount | Model's map cut at yesterday's growth | Rim ring on yesterday's growth | Cut − model | Cut − rim ring |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.741 ± 0.003 | 0.748 ± 0.004 | 0.823 | +0.007 | -0.075 |
| Bear | 2 | 0.648 ± 0.010 | 0.686 ± 0.003 | 0.787 | +0.038 | -0.101 |
| Bear | 3 | 0.617 ± 0.022 | 0.673 ± 0.006 | 0.756 | +0.056 | -0.083 |
| Brattain | 1 | 0.637 ± 0.001 | 0.638 ± 0.001 | 0.627 | +0.001 | +0.011 |
| Brattain | 2 | 0.550 ± 0.002 | 0.543 ± 0.002 | 0.552 | -0.007 | -0.008 |
| Brattain | 3 | 0.517 ± 0.004 | 0.483 ± 0.001 | 0.498 | -0.034 | -0.015 |
| Buck | 1 | 0.740 ± 0.010 | 0.715 ± 0.007 | 0.742 | -0.025 | -0.028 |
| Buck | 2 | 0.726 ± 0.012 | 0.706 ± 0.004 | 0.753 | -0.020 | -0.047 |
| Buck | 3 | 0.703 ± 0.020 | 0.691 ± 0.004 | 0.727 | -0.013 | -0.036 |
| Chimney (not pre-fire) | 1 | 0.691 ± 0.004 | 0.675 ± 0.002 | 0.634 | -0.016 | +0.041 |
| Chimney (not pre-fire) | 2 | 0.619 ± 0.004 | 0.602 ± 0.004 | 0.548 | -0.017 | +0.054 |
| Chimney (not pre-fire) | 3 | 0.585 ± 0.007 | 0.566 ± 0.005 | 0.511 | -0.019 | +0.055 |
| Ferguson* | 1 | 0.756 ± 0.002 | 0.750 ± 0.001 | 0.755 | -0.006 | -0.005 |
| Ferguson* | 2 | 0.696 ± 0.003 | 0.698 ± 0.001 | 0.692 | +0.002 | +0.006 |
| Ferguson* | 3 | 0.679 ± 0.003 | 0.675 ± 0.001 | 0.657 | -0.005 | +0.018 |
| Pier* | 1 | 0.782 ± 0.003 | 0.747 ± 0.001 | 0.755 | -0.035 | -0.008 |
| Pier* | 2 | 0.728 ± 0.002 | 0.682 ± 0.003 | 0.710 | -0.046 | -0.028 |
| Pier* | 3 | 0.693 ± 0.007 | 0.641 ± 0.003 | 0.680 | -0.051 | -0.038 |

| Gate | Lead | Above by more than 0.05 | Below by more than 0.05 | Passes |
|---|---|---|---|---|
| A: the cut map against the model's own amount | 1 | none | none | no |
| A: the cut map against the model's own amount | 2 | none | none | no |
| A: the cut map against the model's own amount | 3 | Bear | Pier | no |
| B: the cut map against the rim ring on the same area | 1 | none | Bear | no |
| B: the cut map against the rim ring on the same area | 2 | none | Bear | no |
| B: the cut map against the rim ring on the same area | 3 | none | Bear | no |

**Strict IoU.**

| Fire | Lead | Model, its own amount | Model's map cut at yesterday's growth | Rim ring on yesterday's growth | Cut − model | Cut − rim ring |
|---|---|---|---|---|---|---|
| Bear | 1 | 0.222 ± 0.002 | 0.207 ± 0.002 | 0.313 | -0.016 | -0.106 |
| Bear | 2 | 0.237 ± 0.008 | 0.229 ± 0.003 | 0.325 | -0.008 | -0.096 |
| Bear | 3 | 0.251 ± 0.014 | 0.263 ± 0.005 | 0.332 | +0.012 | -0.069 |
| Brattain | 1 | 0.270 ± 0.003 | 0.273 ± 0.001 | 0.272 | +0.003 | +0.001 |
| Brattain | 2 | 0.258 ± 0.003 | 0.250 ± 0.001 | 0.262 | -0.008 | -0.011 |
| Brattain | 3 | 0.252 ± 0.004 | 0.229 ± 0.001 | 0.244 | -0.023 | -0.015 |
| Buck | 1 | 0.164 ± 0.003 | 0.148 ± 0.004 | 0.210 | -0.016 | -0.063 |
| Buck | 2 | 0.201 ± 0.006 | 0.188 ± 0.003 | 0.244 | -0.014 | -0.057 |
| Buck | 3 | 0.223 ± 0.011 | 0.208 ± 0.003 | 0.245 | -0.015 | -0.037 |
| Chimney (not pre-fire) | 1 | 0.308 ± 0.007 | 0.304 ± 0.000 | 0.285 | -0.003 | +0.019 |
| Chimney (not pre-fire) | 2 | 0.317 ± 0.003 | 0.300 ± 0.003 | 0.268 | -0.017 | +0.033 |
| Chimney (not pre-fire) | 3 | 0.311 ± 0.008 | 0.298 ± 0.003 | 0.261 | -0.014 | +0.036 |
| Ferguson* | 1 | 0.298 ± 0.002 | 0.284 ± 0.001 | 0.315 | -0.014 | -0.031 |
| Ferguson* | 2 | 0.321 ± 0.002 | 0.312 ± 0.001 | 0.325 | -0.009 | -0.013 |
| Ferguson* | 3 | 0.342 ± 0.002 | 0.336 ± 0.001 | 0.334 | -0.006 | +0.002 |
| Pier* | 1 | 0.261 ± 0.002 | 0.235 ± 0.003 | 0.287 | -0.026 | -0.052 |
| Pier* | 2 | 0.301 ± 0.002 | 0.255 ± 0.002 | 0.300 | -0.046 | -0.045 |
| Pier* | 3 | 0.319 ± 0.006 | 0.269 ± 0.003 | 0.310 | -0.049 | -0.040 |

**Cumulative IoU.**

| Fire | Lead | No growth since the forecast | Model, its own amount | Model's map cut at yesterday's growth | Rim ring on yesterday's growth |
|---|---|---|---|---|---|
| Bear | 1 | 0.882 | 0.836 ± 0.003 | 0.859 ± 0.002 | 0.895 |
| Bear | 2 | 0.808 | 0.760 ± 0.008 | 0.801 ± 0.002 | 0.836 |
| Bear | 3 | 0.754 | 0.712 ± 0.017 | 0.767 ± 0.003 | 0.793 |
| Brattain | 1 | 0.852 | 0.866 ± 0.001 | 0.863 ± 0.000 | 0.864 |
| Brattain | 2 | 0.787 | 0.805 ± 0.001 | 0.800 ± 0.000 | 0.807 |
| Brattain | 3 | 0.745 | 0.770 ± 0.001 | 0.750 ± 0.000 | 0.759 |
| Buck | 1 | 0.941 | 0.869 ± 0.002 | 0.914 ± 0.001 | 0.931 |
| Buck | 2 | 0.905 | 0.811 ± 0.006 | 0.874 ± 0.002 | 0.892 |
| Buck | 3 | 0.875 | 0.782 ± 0.011 | 0.840 ± 0.002 | 0.856 |
| Chimney (not pre-fire) | 1 | 0.845 | 0.855 ± 0.003 | 0.849 ± 0.001 | 0.847 |
| Chimney (not pre-fire) | 2 | 0.748 | 0.777 ± 0.005 | 0.760 ± 0.001 | 0.749 |
| Chimney (not pre-fire) | 3 | 0.662 | 0.718 ± 0.005 | 0.685 ± 0.002 | 0.669 |
| Ferguson* | 1 | 0.888 | 0.882 ± 0.001 | 0.888 ± 0.000 | 0.893 |
| Ferguson* | 2 | 0.832 | 0.833 ± 0.003 | 0.842 ± 0.000 | 0.845 |
| Ferguson* | 3 | 0.783 | 0.804 ± 0.004 | 0.807 ± 0.000 | 0.806 |
| Pier* | 1 | 0.943 | 0.922 ± 0.002 | 0.931 ± 0.001 | 0.943 |
| Pier* | 2 | 0.904 | 0.888 ± 0.003 | 0.893 ± 0.001 | 0.907 |
| Pier* | 3 | 0.874 | 0.868 ± 0.006 | 0.867 ± 0.001 | 0.880 |

**What the scores are made of.**

| Fire | Lead | Model precision | recall | Cut map precision | recall | Rim ring precision | recall |
|---|---|---|---|---|---|---|---|
| Bear | 1 | 0.644 | 0.873 | 0.726 | 0.772 | 0.899 | 0.759 |
| Bear | 2 | 0.511 | 0.884 | 0.637 | 0.743 | 0.885 | 0.709 |
| Bear | 3 | 0.478 | 0.872 | 0.624 | 0.731 | 0.835 | 0.691 |
| Brattain | 1 | 0.616 | 0.659 | 0.626 | 0.651 | 0.632 | 0.623 |
| Brattain | 2 | 0.500 | 0.612 | 0.515 | 0.575 | 0.535 | 0.569 |
| Brattain | 3 | 0.474 | 0.569 | 0.455 | 0.515 | 0.475 | 0.522 |
| Buck | 1 | 0.641 | 0.875 | 0.728 | 0.702 | 0.817 | 0.680 |
| Buck | 2 | 0.599 | 0.924 | 0.708 | 0.705 | 0.832 | 0.688 |
| Buck | 3 | 0.567 | 0.927 | 0.670 | 0.713 | 0.768 | 0.690 |
| Chimney (not pre-fire) | 1 | 0.738 | 0.650 | 0.715 | 0.639 | 0.700 | 0.580 |
| Chimney (not pre-fire) | 2 | 0.627 | 0.611 | 0.608 | 0.596 | 0.574 | 0.524 |
| Chimney (not pre-fire) | 3 | 0.616 | 0.557 | 0.558 | 0.574 | 0.515 | 0.507 |
| Ferguson* | 1 | 0.757 | 0.755 | 0.800 | 0.706 | 0.848 | 0.681 |
| Ferguson* | 2 | 0.661 | 0.734 | 0.713 | 0.684 | 0.752 | 0.641 |
| Ferguson* | 3 | 0.651 | 0.711 | 0.669 | 0.680 | 0.677 | 0.638 |
| Pier* | 1 | 0.745 | 0.823 | 0.762 | 0.733 | 0.845 | 0.683 |
| Pier* | 2 | 0.647 | 0.833 | 0.662 | 0.704 | 0.789 | 0.646 |
| Pier* | 3 | 0.611 | 0.801 | 0.619 | 0.665 | 0.729 | 0.636 |

Cutting the map raises precision and lowers recall, as it must. On
Bear the cut map's precision (0.73 at one day) is still far under the
ring's (0.90) at the same area: more than a quarter of the cells the
ensemble ranks highest are over 375 m from any new fire.

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | Gate A fails; on tolerant F1 the cut map is more than 0.05 above the model on Bear at most | held (Bear at three days only, +0.056; Pier −0.051 at three days) |
| 2 | Where over-burn is counted the cut helps: cumulative IoU at one day higher on Bear, Buck, Ferguson and Pier; strict IoU higher on Bear and Buck | **half**: cumulative IoU yes on all four (+0.023, +0.045, +0.006, +0.009); strict IoU **no**, lower on both (−0.016, −0.016) |
| 3 | Gate B fails; the cut map within 0.05 of the rim ring on at least four of six fires at one day, below it on Bear | held (five within 0.05; Bear −0.075) |
| 4 | On Chimney the cut map is above the rim ring at every lead | held (+0.041, +0.054, +0.055) |

**Questions this raises, and what would answer them.**

1. *Why is the cut map worse on strict IoU than the forecast it was
   cut from?* The plan's reading of this outcome, written before the
   run: the probability map is not ordered the way the fire spreads,
   and the 0.5 threshold was hiding it. The ensemble's high-probability
   cells are the ones every member reaches, which is the ground just
   outside the whole lit rim; the real fire's new ground is deeper and
   narrower. A ring from the same rim has the same fault, but it does
   not also spread sideways onto flanks. *Not followed up as a fix:*
   see 3.
2. *Why does the model's shape win only on Chimney?* Chimney's fuel
   map was drawn after the fire (E50). The model reads the scar. Third
   experiment in a row where the model's only clear lead is on the one
   fire with a leaked input (E63, E61's handed-area row, this).
3. *Is there anything left for the spread rule to add?* On pre-fire
   inputs, at one to three days, with this wind: no. What a day's
   growth is missing from the ring is *depth*: 26–67 % of each day's
   new fire lies more than 375 m beyond the lit rim
   (`diag_r9_rim_survival.py`), and the lit rim itself rarely goes out
   (77–91 % of it has new fire beside it the next day). Depth is what
   wind is supposed to explain, and the wind has been a day and a half
   early (E67). *Follow-up:* E68 (wind rungs on the right day), E69
   (this model with its wind moved a day).

**What this means.**

- Growth-aware member weights (DS-033's second task) are not built.
  Their best case is the model with the right amount, which is this
  experiment, and it does not beat a ring.
- The cut map is not adopted as the model's forecast. It is the better
  number on cumulative IoU and the worse one on strict IoU; a repair
  that depends on which score is read is not a repair. Both stay in
  the report (`consensus_area_yesterday` beside `consensus`).
- The rim ring on yesterday's growth is now ahead of or level with
  every form of the model we have on every pre-fire fire: its own
  amount (E63), the observed amount (E61), and the ring's amount
  (here).

**Published results beside ours.** Same fires, cumulative IoU; not like for like (see `validation/external_benchmarks.json` for each row's protocol).

| Fire | Ours, its own amount, one day ahead | Ours, map cut at yesterday's growth, one day ahead | Rim ring on yesterday's growth, one day ahead (no model) | Ours, map cut at yesterday's growth, three days ahead | Rim ring on yesterday's growth, three days ahead (no model) | Neural CA, 20-day mean (in-sample: fitted on days 1–10 of all six fires; post-fire inputs) | PyTorchFire, best calibrated run (in-sample, per fire; one score per run, read from its figures) |
|---|---|---|---|---|---|---|---|
| Bear | 0.836 | 0.859 | 0.895 | 0.767 | 0.793 | 0.74 | 0.408 |
| Brattain | 0.866 | 0.863 | 0.864 | 0.750 | 0.759 | 0.69 | — |
| Buck | 0.869 | 0.914 | 0.931 | 0.840 | 0.856 | 0.61 | — |
| Chimney | 0.855 | 0.849 | 0.847 | 0.685 | 0.669 | 0.66 | — |
| Ferguson* | 0.882 | 0.888 | 0.893 | 0.807 | 0.806 | 0.52 | — |
| Pier* | 0.922 | 0.931 | 0.943 | 0.867 | 0.880 | 0.69 | 0.525 |

Context, different fires: ELMFIRE, untuned: mean Jaccard 0.178 against final burn scars over a large set of US fires. FARSITE, untuned, same set: mean Jaccard 0.176. ForeFire, untuned and stopped at the observed area (an area-matched test), 80 Corsican fires: best of four spread models per fire, mean Jaccard 0.287. WRF-Fire, untuned standard fuels, two Israeli fires, four hours: Jaccard 0.13 on both. FireGraphNet, held-out fires, new growth only, 12 h: PR-AUC 0.071 against a ring-distance null's 0.037.

How to read it. All of ours are one- and three-day forecasts from an
observed perimeter; the published columns are a 20-day mean with ten
days forecast (neural CA) and an in-sample fit (PyTorchFire). E62
scores ours their way.

**Disclosures.** Brattain, seed 0, was run before the predictions
were written (TEST_PLAN v3.3); it is the fire whose amount the model
gets nearly right and it showed almost no difference, which shaped
prediction 1. At the ignition the cut map adds a few cells where the
ring adds none (the most probable cells are not exactly the ignition
mask); it is scored as it stands. The model's wind in these runs is
the scenario's daily wind on the old clock (E67).

**Provenance.** `binary_git 8d9bcb7` on all 30 reports, clean tree at
batch start; 30 runs, 2 workers, 4,745 s.
