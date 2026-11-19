# Round 9 — 2026-11-18 on: the forecast itself, and forecasters with no model in them

_Score family: forecasts issued from an observed perimeter and scored
one, two and three observations ahead on everything that burned since
(`lead.rs`): pooled tolerant F1 at 375 m (the gate), strict growth IoU,
cumulative IoU, and the amount of growth · six fires, `prefire_lf2016`
variant (Chimney's map is not pre-fire and is reported, not counted) ·
the model beside every row is the default forecast mode's 30 runs of
E61 unless a row says otherwise · pre-registered TEST_PLAN v3.0 on ·
terms: [GLOSSARY.md](GLOSSARY.md)_

## What we knew before

Round 8 ended with the model, restarted daily from the last perimeter,
ahead of a plain ring on new fire for a day and no longer by day three
(E61), and behind a ring grown from the rim that moved at every fire
and lead. But every ring had been handed the observed area. The model
was the only thing on the board that forecast how much the fire would
grow, and it got that wrong by a factor of 2–5.5 a day.

## What we ran

| # | Question | Runs | Result |
|---|---|---|---|
| [E63](67-e63-ring-forecaster.md) | Given an area forecast from the fire's own growth, is a ring a better forecaster than the model? | 6 (no ensemble) | level: the rim ring on "the same growth as yesterday" is within 0.03 of the model on four pre-fire fires and 0.08–0.14 ahead on Bear; the gate (0.05 ahead on three) fails at every lead; on cumulative IoU the ring is ahead on four fires of six |
| [E64](68-e64-rim-shapes.md) | Does what each part of the rim did yesterday say how far it runs next? | 6 (no ensemble) | no: each lit cell at yesterday's speed is 0.01–0.09 worse, its square root level, a two-day rim worse on every fire |
| [E65](69-e65-growth-weather.md) | Does fire weather say which days grow more than yesterday? | none (area series + weather) | no: no weather change correlates with the change in growth above 0.17, five of eight signs are wrong, and the fitted model is 5–8 % better than "same as yesterday" against a gate of 10 % |
| [E67](70-e67-clock-and-weather.md) | Is the truth on the clock we thought, and does weather track growth once it is? | none (FEDS audit; area series + weather) | **the day labels run 34 h early**; with the weather read 34 h later all eight terms have the expected sign (two of eight before) and wind × dryness goes from −0.11 to +0.25; the amount gate still fails |

## What we know now

1. **A forecaster with no model in it matches the model** (E63). The
   ring grown from the rim that moved, to yesterday's growth carried
   forward: tolerant F1 0.63–0.82 at one day and 0.50–0.76 at three,
   against the model's 0.64–0.78 and 0.52–0.70. Ahead on Bear, level
   on Brattain, Buck, Ferguson and Pier, behind on Chimney.
2. **The model's amount is set by yesterday's growth, with a bias**
   (E63, from E61's reports). Its growth ranks with yesterday's real
   growth (0.74–0.96) more than with the day's own, because the amount
   of rim lit is yesterday's growth. Its ignition probability hardly
   moves while the over-burn runs from 1.2 to 20 times.
3. **Tolerant F1 mostly hides over-burn; strict and cumulative IoU do
   not** (E63). The model trades precision for recall and comes out
   level on F1. On cumulative IoU at one day "no growth" beats it on
   four fires.
4. **The losses, smallest first** (E63, rim ring at one day): not
   knowing the area 0.03–0.12; starting from the whole edge instead of
   the rim that moved 0.06–0.22; and with both right, 0.13–0.33 is
   still missing: how far each part of the edge runs.
5. **The truth's day labels run 34 hours early, and every weather
   input was read a day and a half before its fire** (E67). A mask
   stamped 00:00 UTC on date D is the fire at about 10:00 UTC on D+1
   (checked per cell against FEDS: median 33.5–34.8 h on five fires,
   44 on Buck; Ferguson's truth burns before the fire's ignition).
   Mask-against-mask results stand. E65's "weather does not track
   growth" does not: read 34 h later, all eight weather terms have the
   expected sign and the relation peaks at +24 to +34 h. E54's, E56's
   and E60's verdicts on wind are open again, and every model run so
   far used the wrong day's wind.
6. **Persistence is spent** (E64). Of the fire's own past, "which edge
   moved in the last window" and "how much it grew" carry the signal.
   How fast each part ran, and what moved the day before that, do not:
   the first costs up to 0.09, the second 0.01–0.05.

## Predictions that failed

- E63 (3): the ring would pass its gate at three days. One fire above
  the model, not three. Tolerant F1 forgives the model's over-burn.
- E63 (6): not knowing the area would cost at most 0.10. Buck: 0.116.
- E64 (4), half: a two-day rim would be within 0.03 of the one-day rim
  on five fires. Four; it is 0.04–0.05 worse on Brattain and Chimney.
- E65 (4): the weather terms would at least have the expected signs.
  Three of eight. E67 found why: the clock. With it corrected, eight.
- E63 (1), half: Buck is ahead of the model only once the forecast
  issued at the ignition is set aside.

## Still open

Proposals, each with the question it answers. Anything that beats the
same rows is in scope (TEST_PLAN rule 9).

1. **Which parts of the lit rim go out, and which out-run the ring**
   (E67). E64 ruled out yesterday's speed. Count the even ring's error
   by cause, and test whether slope, fuel, wind against the rim's
   facing or how long a stretch has been alight tell a stretch that
   keeps burning from one that stops.
2. **Wind, asked again on the right day** (E68, next). E60's wind
   rungs from the rim that moved, with the hourly weather read 34 h
   later and the daily wind one day later. Then the model's own wind.
3. **The model's shape on the ring's amount.** Cut the model's
   probability map at yesterday's growth and compare with the rim ring
   on the same area. Says whether the spread rule places anything.
4. **Why the rebuilt model over-burns** (DS-033): weight members on
   growth, not on the whole burned mask.
5. **A forecaster learned from the fires themselves** (rule 9): rank
   the cells outside the perimeter by features (distance to the rim
   that moved, yesterday's local advance, slope, fuel, wind), fitted
   on the other fires.
6. Carried from Round 8: crown fire on the ladder (DS-013), 12-hourly
   perimeters (DS-011), the neural CA's code under our nulls (DS-019).
