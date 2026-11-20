# E117 — is the model's place on the flown record the fuel map? · NEGATIVE for the hypothesis (all four predictions held) — a distance table split by burnable or not gains +0.0004 in the infrared flights and −0.0006 in FEDS on 29 unseen fires, above zero on half of them; split by the seven fuel classes, +0.003 on 15 of 29. Flown perimeters do go round unburnable ground more than FEDS's hull, but the fuel map helps only where there is much of it. It is not the small, uniform gain the model's rank showed in E114

_Round 9 (2026-11-20) · no model · tables counted on 42 FEDS fires of 2017–2019 with a pre-fire fuel map and filed perimeters, scored on 29 FEDS fires of 2020–2021 with infrared flights and at least 5 forecasts · runner `exp_r9_e117.py` · results `exp117_fuel_map.json` and its `.log` · pre-registered TEST_PLAN v3.57 · ticket DS-060 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** E114 found that the model's sense of which cells in a
ring burn adds a little on every fire when the flown perimeter is
the judge. Our guess was the fuel map: the model will not burn
lakes and rock, flown perimeters go round them, FEDS's smooth
outline does not. The guess is half right. Flown perimeters do
avoid unburnable ground more. But a table that knows the fuel map
gains almost nothing at the typical fire, and what it gains depends
on how much unburnable ground the fire has. That is not the even
+0.003 to +0.005 seen on 21 fires of 21.

**Question.** Is the model's place on the flown record the fuel map?

**Result.** Each record made and scored in itself. Gain over the
distance table, per fire: median (quartiles), fires above zero.

| Table | FEDS | Flights | Flights minus FEDS |
|---|---|---|---|
| Distance × burnable or not | −0.0006 (−0.0034 to +0.0025), 13 of 29 | +0.0004 (−0.0053 to +0.0051), 15 of 29 | +0.0007 (−0.0037 to +0.0034), flights above on 16 |
| Distance × fuel class (seven) | +0.0038 (−0.0037 to +0.0102), 18 of 29 | +0.0031 (−0.0078 to +0.0092), 15 of 29 | −0.0033 (−0.0109 to +0.0018), flights above on 10 |

Unburnable cells are 5.7 % of the cells outside the fire at the
median test fire. Rank correlation over fires of that share with
the burnable table's gain: +0.46 in FEDS, +0.56 in the flights.

The tables, as counted on the 2017–2019 fires: share of cells taken
the next night, unburnable | burnable.

| Cells from the edge | 1 | 2 | 4 |
|---|---|---|---|
| FEDS | 0.072 \| 0.168 | 0.051 \| 0.124 | 0.032 \| 0.078 |
| Filed perimeters | 0.041 \| 0.145 | 0.026 \| 0.097 | 0.016 \| 0.060 |

E114's bar (+0.003 at the median on 60 % of fires): the fuel-class
table in the flights has +0.0031 on 52 %. **Does not clear it.**

**Predictions, scored.**

| # | Prediction | Outcome |
|---|---|---|
| 1 | In the flights the burnable table gains 0 to +0.003, above zero on under 80 % of fires | held: +0.0004, 52 % |
| 2 | The fuel-class table does not clear E114's bar in the flights | held, on the share of fires (52 %), not on size (+0.0031) |
| 3 | The burnable table gains more in the flights than in FEDS on more than half the fires | held, barely: 16 of 29 |
| 4 | The burnable gain in the flights rises with the unburnable share (rank correlation +0.3 or more) | held: +0.56 |

**Why.**

- *The mechanism is real and small.* One cell out, unburnable
  ground is taken 28 % as often as burnable ground in the filed
  record and 43 % as often in FEDS. The hull does run across more
  of what cannot burn. But unburnable ground is a twentieth of the
  cells in play, so getting it right moves a fire's score only
  where there is a lot of it.
- *"Unburnable" is not unburned.* Even in the filed record 4 % of
  unburnable cells next to the edge are inside the perimeter the
  next night: a perimeter is an outline, and the 2016 fuel map is
  coarse. The model's hard zero there is wrong as often as that.
- *Fuel class helps and hurts.* +0.003 at the median with quartiles
  from −0.008 to +0.009: class tables learned on one set of fires
  carry unevenly to another, as every class table in this round has
  (E104, E107).

**Questions this raises, and what would answer them.**

1. *Then what is the model's rank made of on the flown record?*
   Remaining candidates: the spread rule's direction (wind and
   slope against the edge's facing), or simply a finer distance
   than the 125 m rows. Neither can be read from the stored reports,
   which hold counts by row and probability column. It needs the
   model's probability per cell beside fuel, slope, wind-facing and
   exact distance: an output added to the example binary
   (permitted), then a regression of rank on those four. The stake
   is +0.003 to +0.005; worth one run, not a programme.
2. *Should the no-model mean be given the fuel map anyway?* On the
   evidence here, no: nothing at the median, a risk on fires with
   little unburnable ground.

**What this means.**

- The simple story for E114's passed gate is not supported. The
  model's place knowledge on the flown record is still unexplained,
  and still small.
- FEDS's hull overshooting unburnable ground is confirmed as a
  property of the record, at a size that does not matter for
  scoring.

**Published results beside ours.** Different fires and measures;
context only (`validation/external_benchmarks.json`). The learned
models in the file take fuel and vegetation as inputs and do not
report their worth alone against a distance baseline; WildfireSpreadTS
reports that adding all its features to vegetation alone lowers its
best model's average precision from 0.372 to 0.321. Ours: a fuel
map added to a distance table, +0.0004 (burnable or not) and +0.003
(seven classes) on 29 unseen fires scored on infrared flights.

**Disclosures.** This is not the model's rank but a table that
knows what the rank could know from the fuel map, on day steps and
whole-perimeter distance rows where E114 used the reports' rows;
it can fail to match for that reason alone. Tables from filed
perimeters, scored on flights. In sample the seven-class table was
flattered (+0.006) and the plan said so. The in-sample numbers were
read before the plan was written and are in it. One run.

**Provenance.** Run at `1ee11af`; 20 seconds.
