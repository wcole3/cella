# Two records of the same fires: how far they agree on what burned each day · FINDING (an audit, not pre-registered) — FEDS's daily growth scored as a forecast of the pack's gets a Brier skill between −0.63 and +0.04 and a tolerant F1 of 0.65 to 0.75; our forecasters already score that well; over three days the two records agree far better

_Round 9 (2026-11-19) · no forecaster: the pack's daily masks against FEDS's perimeters on the pack's own grids, both on the re-stamped clock, six fires · runner `diag_r9_two_truths.py` · output `results/experiments/diag_two_truths.txt` · ticket DS-047 · terms: [GLOSSARY.md](GLOSSARY.md)_

**In short.** After six failed attempts to say which side of a fire
burns (E84 to E89), the question became whether the truth we score
against can show it. The six campaign fires have two satellite
records each: the pack's daily masks and FEDS's perimeters, now on
one clock. If one record's cells-burned-today are scored as a
*forecast* of the other's, on the scores we use for forecasters, the
answer is sobering. On the Brier scale against "no growth", FEDS's
day of growth scores −0.63 to +0.04 against the pack's on the five
fires where the two cover the same fire, and the pack's scores −0.27
to +0.09 against FEDS's. The lookup table scores +0.12 to +0.28 on
the same fires. On tolerant F1 (375 m) the two records agree at 0.65
to 0.75; the model and the rim ring score 0.63 to 0.78. Our
forecasters are already as close to the pack's masks as a second
record of the real fire is. Over three days the records agree much
better (tolerant F1 0.77 to 0.88, Brier skill up to +0.52): what they
disagree about is mostly *which day* a cell burned.

**What was compared.** For each pack observation after the first,
the cells each record says burned between the previous observation
and this one, each by its own masks; FEDS's step is the night pass
nearest in time (within 3 hours). One record's growth is scored
against the other's exactly as a forecaster's 0/1 map would be.
Both ways round, and over windows of one, two and three
observations.

**Result.**

| Fire | Window | FEDS's growth scored against the pack's: Brier skill | The pack's against FEDS's | Tolerant F1 (375 m) between them | FEDS growth / pack growth |
|---|---|---|---|---|---|
| Bear | 1 / 2 / 3 days | −4.89 / −4.49 / −4.18 | −0.06 / +0.02 / +0.06 | 0.28 / 0.32 / 0.34 | 5.6 |
| Brattain | 1 / 2 / 3 days | +0.04 / +0.37 / +0.49 | +0.09 / +0.41 / +0.52 | 0.75 / 0.85 / 0.88 | 1.06 |
| Buck | 1 / 2 / 3 days | −0.63 / −0.39 / −0.26 | −0.27 / −0.06 / +0.06 | 0.65 / 0.74 / 0.77 | 1.3 |
| Chimney (not pre-fire) | 1 / 2 / 3 days | −0.10 / +0.29 / +0.44 | +0.05 / +0.39 / +0.53 | 0.72 / 0.84 / 0.88 | 1.16 |
| Ferguson* | 1 / 2 / 3 days | −0.35 / +0.00 / +0.19 | −0.17 / +0.15 / +0.32 | 0.69 / 0.80 / 0.85 | 1.15 |
| Pier* | 1 / 2 / 3 days | −0.39 / −0.10 / +0.07 | −0.22 / +0.02 / +0.18 | 0.66 / 0.76 / 0.81 | 1.14 |

Bear is set aside in what follows: FEDS's record there is the whole
North Complex, five times the pack's growth (E67).

Beside it, forecasters scored against the pack's masks, one
observation ahead (E76's runs; the rim ring is the no-model
forecaster of E63):

| Fire | Tolerant F1: the model | the rim ring on yesterday's growth | FEDS's own growth | Brier skill: hundred-fire table | table reading the model's probability | FEDS's own growth |
|---|---|---|---|---|---|---|
| Brattain | 0.64 | 0.63 | 0.75 | +0.25 | +0.23 | +0.04 |
| Buck | 0.73 | 0.74 | 0.65 | −0.04 | −0.02 | −0.63 |
| Chimney (not pre-fire) | 0.69 | 0.63 | 0.72 | +0.24 | +0.26 | −0.10 |
| Ferguson* | 0.76 | 0.76 | 0.69 | +0.28 | +0.29 | −0.35 |
| Pier* | 0.78 | 0.76 | 0.66 | +0.21 | +0.26 | −0.39 |

On three of the five fires the model and the ring are *closer* to the
pack's masks, by tolerant F1, than FEDS's record of the same day is.
On the Brier scale the lookup table beats the other record on all
five.

**How to read it.**

- *This is not a statement about which record is right.* Both come
  from the same satellite. They differ in how detections become a
  burned area and in which pass a cell is credited to. After the
  re-stamp the middle half of FEDS detections still fall between 12
  hours before and 24 hours after the time the pack gives the same
  cell (E77).
- *A sharp map that is a day off scores worse than an honest
  probability.* That is why the table beats the other record on the
  Brier scale. A 0/1 map of exactly the right cells, credited to the
  neighbouring day, is punished twice.
- *At one day, on these fires, the mask scores have no headroom
  left.* A forecaster at tolerant F1 0.7 is where a second
  observation of the real fire is. Differences of 0.03 between
  forecasters at that level (most of Rounds 8 and 9) are inside what
  the truth can resolve.
- *The "0.72 that is direction" (E85) is not all knowable.* Some of
  it is the truth's own uncertainty about which day a cell burned.
  How much cannot be read off this table without assuming the two
  records err independently, which they do not. It is safe to say
  the knowable part is smaller than 0.72, and that it grows with the
  window: at three days the records agree at +0.2 to +0.5.

**Questions this raises, and what would answer them.**

1. *What score has headroom?* Growth over two or three days (the
   records agree at tolerant F1 0.8 to 0.88 there), or a score that
   forgives a day as tolerant F1 forgives 375 m. The campaign already
   scores two and three observations ahead; the same forecasts can be
   re-scored on growth accumulated over the window against either
   record. Re-scoring E76 and E88 against FEDS instead of the pack on
   the five shared fires would show how much a forecaster's rank
   depends on the record. No new runs. Part of DS-047.
2. *Is the hundred-fire set any better?* It has one record per fire.
   The 12-hourly steps allow a self-check: FEDS's night-pass growth
   against its own day-pass growth shifted half a day. And a second
   record for some 2020–2021 fires (agency infrared perimeters)
   would settle it. Part of DS-047.
3. *Does this change any verdict?* It weakens every verdict that
   rested on a one-day mask-score gap under about 0.05 on these six
   fires, in either direction, the model's included. It does not
   touch results on cumulative area, on the hundred fires' Brier
   skill (one record, consistent with itself), or on calibration.

**What this means.**

- For forecasts one day ahead on the six campaign fires, the
  campaign's mask scores are saturated: the best forecasters and a
  second satellite record are equally close to the truth we use.
- Probability forecasts scored by Brier are the right form for a
  truth this uncertain in time, and E75's move to them was more
  necessary than it looked.
- The next scoring change to consider is a window longer than a day.
  That is a change to the test plan's metrics and is the operator's
  to approve.

**Published results beside ours.** No forecast is scored here.
Context: FEDS's own validation reports per-fire IoU of 0.71 to 0.93
against California's agency perimeters for whole fires of 2018
(Chen et al. 2022); against the pack's masks, day by day, it is far
lower, as above. The two published models scored on these fires
(neural CA, mean IoU 0.52–0.74 over 20 days; PyTorchFire 0.41–0.53
in sample) are scored on cumulative masks against the pack only; no
published score we hold says how far a second record of the same
fires agrees with the first.

**Disclosures.** An audit, not pre-registered. A first version
compared FEDS's burned area outside the *pack's* previous mask with
the pack's growth and gave FEDS two to eighteen times the growth;
that was a bookkeeping error (FEDS's extra area counted every day),
corrected to each record's own growth before these tables were made.
Both directions, three windows and six fires are shown; nothing was
selected. The forecaster columns are from E76 and E63's forecaster as
run in E76's reports.

**Provenance.** Script at the commit that adds this file; no binary;
about five minutes. `feds.json` and the pack's masks as re-stamped in
E77.
