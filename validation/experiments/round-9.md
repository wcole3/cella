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
| [E66](71-e66-model-on-ring-area.md) | With its amount taken from the ring, is the model's shape worth anything? | 30 | no: its probability map cut at yesterday's growth is level with the rim ring on four pre-fire fires and 0.08–0.10 behind on Bear; it repairs the over-burn on cumulative IoU only |
| [E68](72-e68-wind-right-day.md) | Does wind place fire, read on the right day? | 6 (no ensemble) | no: the wind rungs move by +0.003 on average; only Brattain gains; no rung passes; growth does not point down the wind on Bear, Buck or Chimney on any clock |
| [E70](73-e70-hot-rim.md) | Does the satellite's active fire say which edge runs? | 6 (no ensemble) | no: 0.05–0.21 worse from the edge near detections, 0.04–0.13 worse from the moving edge pruned to what is still hot; the detections mostly mark old fire burning out |
| [E71](74-e71-rim-depth.md) | Does anything we hold say how deep each stretch of the lit rim runs? | none (a count per stretch) | no: a learned model on eleven features reaches 0.21 and 0.10 on the holdout against a gate of 0.30; yesterday's run is the best clue (0.13–0.24); slope and wind are at zero or below |
| [E72](75-e72-hundred-fires.md) | Do the rings hold on a hundred fires they have never seen? | none (100 FEDS fires, masks only) | in direction yes, at half the size: rim ring ahead of the plain ring on 96 fires, by more than 0.05 on 66 (gate 67); median tolerant F1 0.50 against 0.63–0.82 on the six; "no growth" wins cumulative IoU on 81 fires |
| [E69](76-e69-model-wind-right-day.md) | How much was the wrong day's wind costing the model? | 30 | nothing: at most 0.009 on any fire at any lead; the model barely answers to this wind on either clock |
| [E73](77-e73-amount-hundred-fires.md) | With 3,144 fire-days, does weather say whether and how much a fire grows? | none (100 fires, areas + gridMET) | whether: yes, a little (AUC 0.894 against 0.864; gate passes by a hair); how much: no (5.5 % against a gate of 10 %); all signs as expected |
| [E74](78-e74-gated-ring.md) | Does a ring that grows only when the weather fit expects growth beat doing nothing? | none (37 test fires) | no (2 of 37); nor does a ring handed the true growth (17 of 37): at one day a forecast beats persistence on the whole mask only if about half its new cells are right, and a ring places 39 % |
| [E75](79-e75-probability-rings.md) | Scored as a probability per cell, does a ring-shaped forecast beat doing nothing? | none (37 test fires) | **yes**: a learned table of burn share by distance from the edge that moved has Brier skill above zero on 31 of 37 fires (median +0.12); the gate passes; as a 0/1 map the same ring loses on all 37 |
| [E76](88-e76-model-vs-table.md) | Does the model's probability map beat a table of distances, and does it know anything about place that distance does not? | 30 | as issued, no: below the hundred-fire table on every pre-fire fire at every lead (over-confident: "nine in ten" means four in ten). As an input, yes: a table that reads its probability beats the distance table on every fire, lead and seed (+0.008 to +0.068 at one day; the 0.02 bar is cleared at three days only) |
| [E77](80-e77-restamp.md) | Does the pack on its real clock agree better with everything else, and does moving the files change any number? | 12 `nulls` + 7 model (against stored reports) | **re-stamped**: every time 34 h later, the shift knobs gone; stored reports reproduced digit for digit; against FEDS the detection gap is −0.5 to +1.1 h (was +33.5 to +35.1); a second, independent test (the hundred-fire weather fit on the pack) had no power and said nothing |
| [E78](81-e78-weather-where.md) | Does weather help only on the days a fire's history leaves open? | none (44 test fires, 1,279 days) | no: its gain is the same on days history calls confidently (+0.015 Brier on "sure grow", +0.015 on open, +0.008 on "sure quiet"); a fire-by-fire reading (it helps the fires whose history is a poor guide) was overstated and is corrected in E79 |
| [E79](82-e79-follow-the-leader.md) | Can a forecaster tell, while the fire burns, whether to listen to the weather? | none (44 test fires) | no: following whichever fit is ahead on the fire so far scores between the two (0.1442; history 0.1498, weather 0.1374) and is worse than always using the weather; which fit is ahead does not last within a fire (11 of 23) |
| [E80](83-e80-weather-terms.md) | Which weather terms carry the gain, and how fresh must they be? | none (44 test fires, ten fits; 56 training fires out of fold as a second sample) | the day's own weather, mostly: a day old it keeps between none and half of the gain (−8 % and 50 % on the two samples), three days old none; VPD, wind, humidity, temperature and rain alone do at least as well as all fourteen terms; changes carry more than levels |
| [E82](93-e82-wind-sources.md) | Does the model do better with a wind worth the name? | 60 + 12 `nulls` | not on the masks (largest change +0.046; gate fails for the airport's wind and for HRRR's burning-hours wind). It burns less and its probability map improves on all six fires; what it knows about place does not change with the wind |
| [E83](84-e83-table-leads.md) | Does the distance table beat doing nothing two and three days out, and by more? | none (44 test fires, 1,411 forecasts per lead) | **yes**, on all 44 fires at both leads; median Brier skill +0.138 / +0.152 / +0.151 at one / two / three days: a little more than at one day, then flat |
| [E84](85-e84-table-run.md) | Does the table do better if it knows how far each stretch of the edge ran yesterday? | none (44 test fires) | no: ahead of the "grew yesterday" split on 24 of 44, median gain +0.0025; the pattern is real by cell count (odds ratio 1.5–1.7 within a fire-day, both samples) and a coin toss by day |
| [E85](86-e85-table-surround.md) | Does the table do better if it knows how surrounded a cell is? | none (44 test fires); a ceiling on both sets | no: +0.0005 (26 of 44); moving edge nearby +0.0026 (36 of 44). Ceiling: with each day's true amount the table would reach +0.20, with the true depth too +0.28; the other 0.72 is which side burns |
| [E86](87-e86-learned-perimeter.md) | Do all the perimeter facts together, in a learner, beat the table? | none (44 test fires, 15 million sampled cells) | no: boosted trees on all twelve are worse than the table (18 of 44, median −0.013); geometry alone +0.006; whole-fire features and the heading do the damage |
| [E87](89-e87-ground.md) | Does the ground ahead say which side burns? | none (44 test fires, 15 million sampled cells) | no, not as facts about a cell: fuel, barriers and terrain make the learner worse (10 of 44, median −0.017) |
| [E88](91-e88-model-hundred.md) | Does the model's probability add to distance on fires it was never tuned on? | 480 (96 scenarios × 5 seeds) | in sign, yes (35 of 44 unseen fires); in size, no: +0.004 at one day, +0.008 at two and three (gate +0.01). As issued the model's map is below the table on all 44 |
| [E89](90-e89-through-fuel.md) | Does a distance that goes round what cannot burn beat a straight line? | none (44 test fires) | in direction (32 of 44), not in size (+0.0009; gate 0.01) |
| [E90](94-e90-overconfidence.md) | Can the filter's existing settings make the model's map less wrong? | 235 (scan) + 480 (confirmation) | one can: a prior floor of 0.02 on the spread probability takes the raw map's median skill from −0.28 to +0.02 on 44 unseen fires (better on all 44); widening the ensemble makes it worse; as a mask the model then under-burns |
| [E91](95-e91-growth-weight.md) | Does a filter that sees over-burn stop the model over-burning? | 141 (scan) + 480 | no: weighting on the overlap of new fire rewards burning everywhere (raw map −0.50, growth 1.65 times the observed) |
| [E92](96-e92-amount-weight.md) | Held to the right amount of new fire, does the ensemble become an honest probability? | 141 (scan) + 480 | the amount, yes (1.16 times the observed; masks a little better than the default on about 30 of 44 fires); the probability, no (−0.17 at one day, −0.30 at three) |
| [E93](97-e93-direction-spread.md) | If the members push in different directions, is their mean a better probability? | 141 (scan) + 480 | a better raw map, yes (+0.05 to +0.09, above "no growth" on 32–37 of 44 unseen fires); a map that knows more, no (what a table gets from it: +0.005 at three days, default +0.008) |
| [E94](98-e94-pack-amount.md) | At the grain it was built for, with an honest amount, what does the model know about place? | 30 | more than with the default filter, by a table's reading: gain over distance +0.013 to +0.22 (default −0.001 to +0.16), higher on six fires of six at every lead; growth 0.9–1.5 times the observed; raw map above "no growth" on three of five pre-fire fires at three days. Whether the gain is place or amount is open |
| [E95](99-e95-grain.md) | Is the model's addition a matter of grain? | 150 | no: at 120 m the pack keeps the gain (median +0.030 at three days against +0.032 at 30 m; gate: below half on four of five, got none) and the honest amount; with tables from 47 unrelated fires the gain is +0.02 on five of five |
| [E96](100-e96-rank-table.md) | Is what the model adds to a distance table knowledge of where, or of how much? | none (stored reports) | how much: the rank of its probability within a forecast and distance row adds +0.003 on the pack and +0.003 on the hundred fires; the whole probability +0.024 and +0.006. Where is at least half on one pack fire of five (gate: four) |
| [E97](101-e97-amount-table.md) | Does a table split by how much the fire advanced yesterday beat one split by whether it grew? | none (44 test fires) | for a day, nearly: +0.009 at one day (35 of 44), +0.0025 at three (24 of 44; gate 60 % and 0.01). The true amount's class is worth +0.08 at every lead on 43–44 of 44 |
| [E98](102-e98-amount-forecast.md) | Can the class of tomorrow's advance be forecast well enough to pay? | none (56 training fires, five-fold) | not from what is on file the night before (best +0.009 at one day, +0.004 at three; nothing promoted); with the window's own weather +0.015 to +0.02 at every lead (36–39 of 48 fires) |
| [E99](103-e99-weather-bound-half-days.md) | Does the window's own weather forecast the amount on unseen fires, and do the fire's last half-days? | none (37 test fires) | (a) yes: +0.023 to +0.027 on 30–31 of 37 (an upper bound). (b) at the bar: the promoted issuable arm gains +0.0093 / +0.0113 / +0.0100 at one / two / three days on 28 / 27 / 26 of 37 |
| [E100](104-e100-amount-vs-model.md) | Where the spread model is good, does a forecast of the amount with no model in it do as well? | none (stored reports) | on two pack fires of five (Buck, Brattain: better); the model is ahead on Bear, Ferguson, Pier (gate: four). On unseen FEDS fires the amount forecast gains +0.011 to +0.013 against the model's +0.002 to +0.006; the model's rank under it, +0.014 to +0.016 |
| [E101](105-e101-amount-predictors.md) | Is the model's amount the same information as the fitted amount, and do the half-days add to the combined forecaster? | none (stored reports) | the same or less: the model's expected count orders a fire's days no better than yesterday's gain and adds −0.000 to −0.002 to the amount forecast on unseen fires; on the pack within 0.005 of the better arm on one fire of five (gate: four). Half-days +0.0025 at three days in the scan (bar +0.003): none promoted |
| [E102](106-e102-depth-profile.md) | Is what the model adds to a distance table its depth profile? | none (stored reports) | yes on four pack fires of five (gate: four): the row's mean probability alone recovers 96–117 % of the whole. With no model, the share of the same row that burned the day before matches the model's table at one observation ahead (pack +0.028 against +0.023; unseen fires level) and is behind at three (+0.017 against +0.024) |
| [E103](107-e103-matched-profile.md) | Does a no-model profile of the forecast's own length hold at three days, and does the model's profile add to it? | none (stored reports) | no: the last three days' share is worse than yesterday's everywhere it was scored (scan −0.003 against +0.002; pack, below on four of five; unseen fires −0.002 against +0.003). Yesterday's share: within 0.005 of the model or above on five pack fires of five at one and two ahead, three at three (gate: four). The model's profile adds +0.004 on the pack, nothing on unseen fires |
| [E104](108-e104-profile-in-amount.md) | Does yesterday's share by row add to the fitted amount forecast? | none (stored reports) | no: +0.000 at three days out of fold as a joint table, −0.008 as a product; nothing promoted. The two no-model forecasts are each best on a different kind of fire (yesterday's share on Bear, Ferguson, Pier; the class forecast on Brattain, Buck and on 25 of 37 unseen fires) |
| [E105](109-e105-mean-of-two.md) | Does a plain mean of the two no-model forecasts hold on both kinds of fire? | none (stored reports) | on unseen fires yes (+0.0175 at three days against the amount forecast's +0.0130; above the table on 30 of 37; fire by fire level); on the pack at one and two observations ahead (five and four of five within 0.005 of the model or above), not at three (two; gate: four) |
| [E106](110-e106-mean-weather-bound.md) | Given the window's own weather, does the mean match the model on the pack at three days, and what is weather worth to the forecaster carried? | none (stored reports) | yes on four pack fires of five (gate: four; Bear 0.028 below). On unseen fires +0.023, +0.029, +0.032 against +0.011, +0.013, +0.018 without: up to +0.009 fire by fire (an upper bound) |
| [E107](111-e107-switch.md) | Can something known the night before say when to read yesterday's share alone? | none (stored reports) | no: by fire size or three days of growth every rule is −0.003 to −0.007 against the plain mean on the fires it changes; none promoted. Bear is a small fire in its scored days |
| [E108](112-e108-two-truths.md) | Do two truths made in different ways (FEDS; perimeters filed by fire teams) agree on when a fire grew? | none (no forecast) | on the amount, yes: growth rank correlation +0.63 and +0.74 in the two halves, the same big nights 72 % and 63 %. On the cell, no: same night for 31 % of cells, FEDS two or more nights early for 29 %. The pack is not an independent record |
| [E109](113-e109-shrink-or-shift.md) | Is FEDS's lead over the filed perimeter space or time? | none (no forecast) | not time: no shift helps. Partly space: a 250 m band evens the areas (0.82 to 0.92) and lifts the overlap 0.709 to 0.727; cells on the same night 42 % to 49 %, 17 % still two or more nights early. No cheap correction |
| [E110](114-e110-flights.md) | Do E108's findings hold on the test-year fires against infrared flights alone? | none (no forecast) | yes: growth correlation +0.80, big nights shared 71 %; cells on the same night 39 %, FEDS two or more nights early 25 %. North Complex (Bear) agrees better than most |
| [E111](115-e111-pack-bear-flights.md) | Is the pack's record of Bear's days the fire's? | none (no forecast) | as much as FEDS's: overlap with the flights 0.74 against 0.71. But in its 15 kept days Bear advances 1 to 10 km² a night and no two records agree on which nights (7 pairs). The pack stops at 51 km² where the flights reach 236 |
| [E112](116-e112-yesterday-two-truths.md) | Is "yesterday's share" the fire's, or the record's? | none (no forecast from a model) | the fire's: it gains +0.058 in FEDS and +0.042 in the infrared flights on the same 29 unseen fires. From FEDS to the flights it gains +0.001: a forecast issued at FEDS's edge is not a forecast of the flown edge |
| [E113](117-e113-flown-edge-from-feds.md) | What can a forecast made from FEDS say about the flown edge? | none (no forecast from a model) | a good deal, if it may speak inside FEDS's outline: 0.66 of a night's flown growth is already inside it. Signed distance from FEDS's edge +0.074, the flown state's own table +0.049, outside FEDS only +0.002 |
| [E114](118-e114-model-second-truth.md) | Does anything we concluded about the model change when the flown perimeter is its state and its judge? | 380 runs (76 scenarios × 5 seeds) | mostly not: raw map below "no growth", the no-model mean ahead of the model's table. But the table adds +0.014 to +0.018 (FEDS +0.003 to +0.006) and the model's rank adds +0.0045 to the mean on 21 fires of 21 |
| [E115](119-e115-gfs-forecast.md) | What does a real weather forecast keep of the weather bound? | none (archived GFS runs for 106 fires) | on FEDS about three quarters at three days (+0.0077 of +0.0094, gate passes) and more than half at two. With the fitting method held equal (control, not registered): FEDS own weather +0.008 to +0.013, GFS +0.004 to +0.008; flown and filed perimeters: nothing, own or forecast |
| [E116](120-e116-both-records.md) | Do the two records add up as a forecast of the flown edge? | none (no forecast from a model) | yes: flown distance, yesterday's share and whether FEDS holds the cell gain +0.107 against +0.085 for the flown record alone (above on 23 of 29) |
| [E117](121-e117-fuel-map.md) | Is the model's place on the flown record the fuel map? | none (no forecast from a model) | no: burnable-or-not adds +0.0004 in the flights (15 of 29 fires), fuel class +0.003 (15 of 29). The hull does cross more unburnable ground, at a size that does not matter |
| [E118](122-e118-pack-feds-truth.md) | Is the model's larger addition on the pack the perimeters? | 25 runs (pack scenarios, FEDS truth) | yes on four fires of five: median gain at three days +0.033 with the pack's masks, +0.001 with FEDS's record on the same scenario, +0.004 on FEDS's own scenario. Brattain keeps its +0.02 on every record |
| [E119](123-e119-weather-record.md) | Is the weather's worth on FEDS the record, the sample or the nights? | none (pairs of E114's and the standing FEDS forecasts) | none of the three as posed: it is the record the fit learned from. FEDS-taught fits find the same worth on FEDS and on flown or filed truth (+0.002 to +0.005); fits taught by filed perimeters find none on either |
| [E120](124-e120-weather-update.md) | Can the second record's own forecaster be given the weather? | none | no: its class forecast times the FEDS-taught weather update gains +0.0001 to +0.0012 on the flown fires (half above), +0.0003 to +0.0022 with the GFS forecast; gate fails |
| [E121](125-e121-labels-history.md) | Does a filed-perimeter fit lack the label or the history? | none | both, the label about twice the history (+0.002 against +0.001 of weather's worth); neither swap passes on flown truth; reading "neither alone" |
| [E122](126-e122-weather-rate.md) | Does the model forecast better when its spread rate follows the weather? | **passes, 3 of 3** | yes: the model table gains +0.006, +0.008, +0.005 on unseen fires (27–29 of 37–39 above) with the window's own weather and the gain a gene; a speculative library change; a bound |
| [E123](127-e123-old-rim-relight.md) | Does keeping part of the stalled edge alight help the model's map? | **fails, 0 of 3** | no: the share of burned cells given zero falls (0.43 to 0.38 at one day) but the map as issued moves +0.011, +0.002, −0.008 and the expected count orders a fire's days worse; a speculative library change, not proposed |
| [E124](128-e124-rate-shock.md) | Does a random daily shock on each member's rate help the model's map? | **passes, 3 of 3** | yes on FEDS: the map as issued gains +0.13, +0.15, +0.16 on 44 unseen fires of 44 and the table reading it does not move; on the pack the table loses 0.007 to 0.009. Calibration, not information; a speculative library change, proposed as an option |
| [E125](130-e125-weather-rate-forecast.md) | Does the weather rate survive a forecast? | **passes, 3 of 3** (GFS); 2 of 3 (night before) | yes: +0.0055, +0.0080, +0.0101 with the GFS run on hand at issue, level with the window's own weather fire by fire; the night before keeps about half and its map as issued gets worse |
| [E126](129-e126-switches-together.md) | Do the three switches add? | not a gate | on FEDS yes: map as issued +0.14, +0.15, +0.16 and model table +0.010, +0.012, +0.010, the map level with "no growth" at three days; on the pack worse than the weather rate alone |
| [E127](131-e127-larger-shock.md) | Where does the shock's gain stop? | scan only | not by 2.0: +0.21 to +0.28 at 1.5 and +0.27 to +0.35 at 2.0 on the training fires; at 2.0 the ensemble forecasts two thirds to three quarters of the growth, at 1.5 the right total |
| [E128](132-e128-lower-floor.md) | Does the model's map improve when the spread probability's prior reaches lower? | **passes, 3 of 3** | yes: with the floor at 0.002 (from 0.02) the map as issued gains +0.050, +0.080, +0.079 on unseen fires (41–44 of 44), the table does not lose and the total forecast moves towards the truth; a settings change |
| [E129](133-e129-shock-15.md) | Does the shock at 1.5 hold on unseen fires? | **fails** on the table's floor at one day (−0.0031 against −0.003); the map clears 3 of 3 | the map as issued gains +0.22, +0.30, +0.31 on 44 fires of 44 and is above "no growth" at every lead (+0.04, +0.02, +0.03) with the total right; on the pack the table loses 0.025 to 0.029 |
| [E130](134-e130-floor-0005.md) | Is a floor of 0.002 near the end of the gain? | scan only | no: at 0.0005 the map as issued gains +0.083, +0.097, +0.090 on the training fires, +0.027 over 0.002, the total still right |
| [E131](135-e131-floor-0005-unseen.md) | Does the floor at 0.0005 hold on unseen fires? | **passes, 3 of 3** | yes: +0.065, +0.098, +0.102 (42–44 of 44), above 0.002 on 34–39 fires of 44, total 0.91 to 1.05 of the truth; the floor proposed as the default |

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
7. **The model's shape adds nothing to the ring's** (E66). With its
   amount fixed at yesterday's growth, the model's probability map is
   level with the rim ring on four pre-fire fires and behind on Bear.
   The rim ring on yesterday's growth is now ahead of or level with
   every form of the model on every pre-fire fire. Growth-aware member
   weights were not built: their best case is this.
8. **Wind does not place these fires, on the right day either** (E68).
   The clock was wrong for E54, E56 and E60, and fixing it changes
   their answer on one fire (Brattain, +0.04). On Bear, Buck and
   Chimney a day's growth does not point down the wind over the fire's
   box at any lag.
9. **What a ring misses is depth** (E66, E68, from the masks). The lit
   rim rarely goes out: 77–91 % of it has new fire within 375 m the
   next day. But 26–67 % of a day's new fire lies more than 375 m past
   any edge. Nothing tried says where those runs go: not yesterday's
   speed (E64), not the wind (E68), not the satellite's hot pixels
   (E70), not the model (E66).
10. **Active-fire detections mark old fire, not the front** (E70). At
    the pass that belongs to a mask, 36–77 % of new fire pixels are on
    ground burned a day or more earlier. The same count confirms the
    34 h clock a second way.
11. **Depth along the rim is barely predictable from what we hold**
    (E71). Ranking 300 m stretches of lit rim by how deep they run:
    yesterday's own run reaches 0.13–0.24, slope ahead −0.21 to +0.09,
    the right day's wind −0.12 to +0.05, and boosted trees on all
    eleven features 0.07–0.23 on a fire they were not fitted to.
12. **Out of sample the rim ring holds in direction, at half the
    size** (E72). On 100 fires no experiment had touched it beats the
    plain ring on 96 and is never clearly worse; the median gain is
    0.075 at one day. Its level is 0.50, not the 0.63–0.82 of the six
    fires: those are not general numbers. And on that 12-hourly truth
    a fire stands still on half its steps, so "no growth" wins the
    whole-mask score on four fires in five.
13. **The model's wrong-day wind was no handicap** (E69). Moved to the
    right day, its wind changes the score by at most 0.009. The
    model-against-ring results stand as they were.
14. **The weather signal is real and small** (E73). On a hundred
    fires, out of sample, every weather term has the expected sign.
    It adds about 0.02–0.03 of AUC to "does the fire grow tomorrow"
    and 3.6 % to "by how much", beyond the fire's own recent growth.
15. **The bar for beating persistence is a number** (E74). If the last
    map overlaps tomorrow's truth at IoU *J*, adding cells helps only
    when more than *J / (1 + J)* of them are right: about 49 % at one
    day, 44 % at three. The rim ring handed the true amount places
    39 % on the hundred fires and 45–51 % on the six. So at one day
    no amount forecast can lift a ring over "no growth" on the whole
    mask, and a better fit of the amount (E73) orders the forecasters
    correctly without changing that.
16. **A forecast that states its uncertainty beats persistence**
    (E75). Half the cells 125 m outside a moving edge burn by the next
    night on a growth day, one in ten at a kilometre. Read as
    probabilities and scored by Brier, that table beats "no growth" on
    31 of 37 unseen fires. The form of the forecast was the obstacle
    in E72 and E74, not the information. This table is the row any
    model's probability map now has to beat.
17. **The pack is on the real clock** (E77). Every time in the six
    fires' files is 34 hours later; the knobs that carried the
    correction since E67 are gone and the binary refuses them. Nothing
    the knobs covered moved by a digit. One thing they never covered
    did: the station log, read 34 hours early from E14 to E76. The
    hundred-fire weather fit adds +0.012 to the yes/no ranking on
    these six fires even on FEDS's own clock, so it could not confirm
    the move; the daily weather's signs do (seven of seven at the
    re-stamped day, four at the old).
18. **The weather's gain is small and the same kind of small
    everywhere** (E78, E79). In "does the fire grow tomorrow" it is
    8 % of the Brier score on unseen fires. It is not concentrated in
    the days history leaves open (E78), and not in a kind of fire a
    forecaster can recognise: which fit is ahead does not carry from
    a fire's first half to its second (11 of 23), and following the
    leader is worse than always using the weather (E79). A first
    reading of E78 (weather helps the fires whose history is a poor
    guide, −0.68) shared its noise between the two sides; without
    that it is −0.38 on 23 fires. On the campaign's six the weather
    adds nothing, which is why E77's second test had nothing to work
    with.
19. **The weather that helps is mostly tomorrow's** (E80). The gain
    fades with the weather's age: a day old it keeps between none and
    half (the two samples disagree), three days old none. The fast
    terms alone (VPD, wind, humidity, temperature, rain) do at least
    as well as all fourteen, and their change from the day before
    carries more than their level. So every result here that used the
    day's own weather is an upper bound, and what a real day-ahead
    forecast keeps is unmeasured.
20. **The table holds at two and three days** (E83). On 44 unseen
    fires its Brier skill over "no growth" is +0.138, +0.152 and
    +0.151 at one, two and three days, above zero on 42, 44 and 44.
    Distance alone knows where fire goes about as well three days out
    as one; "the fire paused yesterday" cuts the odds near the edge to
    a quarter and is still felt at three days. These are the
    reference rows for a model's probability map.
21. **Where a fire ran yesterday is weak evidence of where it runs
    today, in every form tried** (E64, E71, E84). As a ring's speed
    it made the ring worse; as a ranking of stretches it reached
    0.13 to 0.24; as odds in the table, on a hundred fires, it is
    worth nothing over "grew yesterday". From the perimeters alone,
    the moving edge is the only thing found that places fire.
22. **Seven tenths of the error is direction** (E85). On the Brier
    scale, with "no growth" at 0 and a perfect forecast at 1, the
    table is at 0.14 one day ahead. A forecast that knew tomorrow's
    true amount of growth would be at 0.20; one that also knew how
    deep it goes at every distance, 0.28. Neither knows which side
    burns, and that is the remaining 0.72. All the work on the amount
    was aimed at 0.06 of the scale. The same on the training fires
    and the unseen ones.

23. **The model's map is a bad forecast and a useful input** (E76).
    Scored as a probability it loses to the lookup table on every
    pre-fire fire: it forecasts 1.1 to 4.2 times the growth, and the
    cells it is surest of burn 44 % of the time. But its map ranks
    cells, and a table that reads both distance and the model's
    probability beats the distance table on all six fires, all three
    leads and all five seeds, by +0.01 to +0.07 at one day. Inside a
    forecast, at a fixed distance, its higher-rated cells burn about
    1.5 times as often: that is knowledge of which side. It is the
    first input in the round to add anything about direction, and it
    is measured on six fires.
24. **Facts about a cell do not place fire; what lies between may**
    (E84 to E87, with E76). From the perimeters (run, surroundings,
    heading) or the ground (fuel, barriers, slope), per-cell facts
    add nothing on a hundred fires, in a table or a learner, and the
    ground makes a learner worse. The model reads the same ground and
    adds something. It spreads fire through the cells between. That
    contrast is across different fires and is the next thing to test
    properly.

25. **The model's signal is general and small** (E88, E89). Run for
    the first time on fires it was never tuned on (91 pre-fire FEDS
    fires at 125 m), the model's probability adds to the distance
    table on 35 of 44 unseen fires, by +0.004 of skill at one day and
    +0.008 at two and three. That is the largest of six additions
    tried on the hundred fires and under the +0.01 asked of all of
    them. A path length through burnable ground adds +0.001. On the
    pack's own 30 m masks the model's addition is several times
    larger (E76; +0.012 at 120 m, a figure E95 corrects: the gain
    does not fall with the grain), so some of what it knows is finer
    than FEDS's smoothed perimeters can show. As issued, its map
    loses to the table on every fire.

26. **At one day, the truth cannot tell our forecasters apart**
    ([two records](92-two-truths.md)). The six fires have two
    satellite records. One's day of growth, scored as a forecast of
    the other's, gets tolerant F1 0.65 to 0.75 and a Brier skill
    around zero. The model and the rim ring score 0.63 to 0.78; the
    lookup table beats the other record on Brier. So one-day mask
    scores on these fires are saturated, gaps of 0.03 between
    forecasters are inside the truth's noise, and part of the "0.72
    that is direction" is the records' own uncertainty about which
    day a cell burned. Over three days they agree at 0.77 to 0.88.

27. **Wind sets how much the model burns, not where** (E82, with E68
    and E69). Three winds, two clocks: the mask scores do not move.
    Under a real afternoon wind (3 to 4 m/s against the pack's 0.4 to
    1.8) the model's over-burn falls by 2 to 14 % and the Brier skill
    of its map rises on all six fires. The calm daily wind had been
    inflating its growth. What its map adds to distance is the same
    under every wind.

28. **The model's over-burn was mostly a prior that could not go
    slow** (E90). Judged on the Brier skill of its raw map for the
    first time, one setting matters: with the prior on the spread
    probability allowed down to 0.02 (from 0.08) the map goes from
    worse than "no growth" on 37 of 44 unseen fires to better than it
    on 28, and improves on all 44. Widening the ensemble (flatter
    weights, larger mutations, more immigrants) makes it worse. The
    map is still 0.11 below the lookup table, what it adds to
    distance is unchanged, and its mask now forecasts half the growth
    that happens: tuned on probability and tuned on overlap pull
    opposite ways.

29. **The model's map fails on direction, not on amount** (E91,
    E92). Weighted on the overlap of new fire, members burn
    everywhere (E91). Weighted on the amount alone, they forecast
    the right growth (1.16 times the observed on unseen fires), make
    slightly better masks than the default, and their probability
    map is still below "no growth". E90's floor arm crossed zero only
    by forecasting half the growth. The members differ in how fast
    they burn and never in which side, so their mean is a confident
    ring; the table beats it by spreading the same amount thinly over
    every side.

30. **What the model says can be changed a great deal; what it knows
    about place cannot** (E90 to E93). Across five designs of the
    ensemble (default, slow prior, growth-overlap weights, amount
    weights, free wind rotation with a strong wind) its raw map's
    skill at three days runs from −0.63 to +0.09 on unseen fires.
    What a table can get from that map stays between +0.002 and
    +0.008 throughout. The best issued forecast on unseen fires is
    the table reading the default model's map, +0.168 at three days
    against the table's +0.154.

31. **On the pack at 30 m the over-burn was the filter's, and the
    model's map is worth reading** (E94). Weighted on the amount of
    new fire, with slower members allowed, the same model forecasts
    0.9 to 1.5 times the observed growth on six fires (default 1.0
    to 3.5), its raw map is above "no growth" on three of five
    pre-fire fires at three days (default: one), and a table reading
    its map beats distance by a median +0.036, more than with the
    default filter on every fire at every lead and in 35 of 36
    halves of the forecasts. The same filter adds +0.006 at 125 m on
    the hundred fires. Not settled: whether the pack's gain is
    knowledge of place. The odds of picking the right side at a
    given distance did not rise, and a distance table scaled to one
    number from the default model (its expected count) does as well
    as reading its whole map on four of five pre-fire fires; on the
    44 unseen FEDS fires that one number makes the table worse on 32
    to 42 of them.

32. **The model does not need a fine grid, and the pack's gain is not
    the tables'** (E95). Coarsened to 60, 120 and 240 m with its
    truth, the pack keeps what the amount-weighted model adds to
    distance (median +0.032, +0.022, +0.030, +0.023 at three days)
    and its honest amount; only tolerant F1 falls. Read by tables
    counted on 47 FEDS fires that share nothing with the pack, the
    amount-weighted map still adds +0.007 to +0.078 on all five
    pre-fire fires at every lead, in both halves of each fire's
    forecasts; the default filter's map adds a third to a half of
    that. Why the same filter adds +0.006 on 44 unseen fires is not
    explained: not the grid, not the tables; on two of the four fires
    we hold in both forms (Buck, Pier) the gain goes when the scenario
    is built from FEDS perimeters and gridMET wind, and on the other
    two it does not.

33. **The model knows how much, and only slightly where** (E96). Read
    for the rank of its probability alone (which cells it prefers at
    a given distance in a given forecast, with no information on the
    amount) the model's map adds +0.003 to a distance table on the
    pack and +0.003 on 44 unseen FEDS fires, with either filter. The
    rest of what it adds, +0.02 on the pack and +0.003 on the hundred
    fires, is its forecast of the amount, the depth and its
    confidence. This is the same verdict at 30 m and 120 m, with
    tables from 47 FEDS fires or four pack fires, and in both halves
    of each fire's forecasts. It makes item 30 exact: the constant
    is the +0.003 of place; what differs between the pack and the
    hundred fires is how good the filter's amount is.

34. **The amount is the largest lever on the hundred fires, and
    yesterday carries a tenth of it** (E97). A distance table told
    which of four classes the fire's advance really fell in scores
    +0.08 above the grew-or-not table at one, two and three days, on
    43 or 44 of 44 unseen fires. Told yesterday's class it gains
    +0.009 at one day (35 of 44) and +0.0025 at three. Every other
    addition tried on these fires is at or under +0.008.

35. **The day's own weather forecasts a fifth of the amount; the
    night before's, almost none** (E98, inside the training fires).
    A hedged forecast of the class of a fire's advance, mixed over
    the true-amount tables, gains +0.015 to +0.02 over the
    grew-or-not table at every lead when it is given the window's
    own weather, on three fires in four: the first addition to clear
    +0.01. Given history and the night before's weather it gains
    +0.009 at one day and +0.002 to +0.004 at three. A confident
    class forecast is worse than none. Not yet scored on the test
    fires (E99).

36. **A forecast of the amount is the first addition to reach +0.01
    on unseen fires** (E99). With the window's own weather: +0.023 to
    +0.027 on 30 or 31 of 37 fires of 2020–2021, a third of the true
    amount's worth, and a bound. Issued from the night before
    (history, the last four half-days' growth and fire pixels,
    yesterday's weather; trees averaged with the base rates):
    +0.009, +0.011, +0.010 at one, two and three days on 70 to 76 %
    of fires; at the gate's lead it passes by 0.00001. The best
    issuable forecast on unseen fires at three days has no spread
    model in it.

37. **Amount forecast against spread model, on the same forecasts**
    (E100). With every table and fit from 47 FEDS fires: on unseen
    FEDS fires a fitted forecast of the amount (history and
    yesterday's weather) gains +0.011 to +0.013 over the table and
    the model's map +0.002 to +0.006; fire by fire the forecast is
    ahead on about 65 %. On the pack the forecast wins on the fires
    that stall (Buck, Brattain) and the model on the fires that run
    (Bear, Ferguson, Pier), where it also beats a table told the true
    class: the model's amount there is finer than a class. The
    model's rank under the amount forecast adds +0.001 to +0.003 on
    both sets: place and amount add.

38. **The model's amount, as one number, is yesterday's growth
    again** (E101). Within a fire the model's expected count of
    burned cells and yesterday's gain order the days almost alike
    (rank correlation with the true gain +0.62 and +0.65 at three
    days on 37 unseen fires; the model's is the higher on 7 to 14 of
    them). Put in the class fit beside history and yesterday's
    weather it changes the amount forecast by −0.000 to −0.002 on
    unseen fires. On the pack it helps on Brattain and Pier (+0.01)
    and not on Bear, where the model's table is +0.033 ahead of the
    distance table, the true class is worth +0.009, the model's
    ranks −0.007 (E96) and its count does not order the days
    (+0.05). What the model has there is none of place within a row,
    the day's class or the day's count. What is left is how its
    probability falls with distance that day; not yet measured. The
    half-days in this pipeline add +0.0025 at three days inside the
    training fires, under the bar set first: not promoted.

39. **The model's addition on the pack is its depth profile, and a
    day ahead the fire's own yesterday supplies it** (E102). A table
    told only the mean of the model's probability in each distance
    row (how much of the row, not which cells) gains what the whole
    probability gains on Bear, Brattain, Buck and Pier (96 to 117 %
    at 120 m, three ahead; the same at 30 m and in both halves of
    the forecasts). With the default filter the profile is worth
    nothing on the pack: it is what amount weights bought. A table
    with no model, keyed on the share of the same row that burned
    over the day before, gains a pack median +0.028 at one
    observation ahead against the model's +0.023 (ahead on three of
    five at 120 m, four at 30 m), and +0.017 against +0.024 at three
    (behind on all five at 30 m). On 44 unseen fires: level at one
    day (+0.0074, +0.0068), behind at three (+0.0028, +0.0064), and
    less steady from fire to fire. So the split of the model's
    addition is: place within a row, +0.003; the profile, the rest;
    and the profile is persistence at one day and the model's own
    work at three.

40. **The no-model profile is yesterday's, not a longer one** (E103).
    For a three-day forecast, the share of each row that burned over
    the last three days is a worse key than the share that burned
    yesterday: out of fold inside the training fires, on four pack
    fires of five, and on unseen fires. Both keys together fit in
    sample and fail out of fold. So the model's lead at three days
    (0.006 to 0.014 on two or three pack fires) is not the length of
    the key. Its profile adds +0.004 to yesterday's share on the
    pack and nothing on unseen fires; its rank +0.001 to +0.002 on
    both. Tables with 25 to 30 classes per row have now gained on
    the pack and lost on unseen fires three times.

41. **Two no-model forecasts, each best on a different kind of
    fire** (E104). Yesterday's share by row adds nothing to the
    fitted class forecast (+0.000 at three days out of fold): given
    the class, the profile is known. On identical forecasts at three
    days, yesterday's share alone is 0.093 ahead of the class
    forecast on Bear and 0.012 on Pier; the class forecast is ahead
    on Brattain, Buck and 25 of 37 unseen fires (median 0.011). On
    Bear the true class is worth +0.009 and yesterday's share
    +0.046: FEDS-fire class tables do not describe Bear's days. On
    Buck the true class is worth +0.31 and the forecast gets +0.12:
    the class matters and is not forecast. Yesterday's share matches
    the model's table on all five pack fires at one and two days in
    this pipeline too.

42. **Their plain mean is safe on unseen fires and does not reach
    the model on the pack at three days** (E105). Half the amount
    forecast plus half yesterday's share, nothing fitted: +0.011,
    +0.013, +0.018 on 37 to 39 unseen fires, above the table on
    more of them than either alone, level with the amount forecast
    fire by fire. On the pack within 0.005 of the model's table or
    above it on five, four and two fires of five at one, two and
    three observations ahead. On Bear at three the mean keeps
    +0.008 of yesterday's share's +0.046. The spread model's
    standing after E96 to E105: +0.001 to +0.003 of place on every
    set of fires; a depth profile that the fire's own yesterday
    supplies a day out; a lead at three days on running fires that
    no table has matched.

43. **The model's three-day lead on the pack is the weather, except
    on Bear** (E106). With the amount half given the window's own
    weather (an upper bound), the mean is within 0.005 of the
    model's table or above it on Brattain, Buck, Ferguson and Pier
    at three observations ahead, ahead by 0.012 and 0.048 on the
    first two. On unseen fires it gains +0.023, +0.029, +0.032
    against the issuable mean's +0.011, +0.013, +0.018: up to +0.009
    fire by fire is the most a weather forecast could add. Bear
    stays at +0.005 against the model's +0.033: every forecast with
    FEDS-fire class tables in it loses there, with or without
    weather, and yesterday's share at full weight (+0.046) is the
    only no-model forecast that works.

44. **No rule known the night before picks Bear's kind of fire**
    (E107). Fire size and a three-day run of growth, as switches to
    yesterday's share alone, are each worse than the plain mean on
    the fires they change. Bear in its scored days is under the
    training median in area: size is not why FEDS-fire class tables
    fail on it. The no-model forecaster to carry is the plain mean.

45. **Two unlike records agree on how much a fire grew each night
    and not on where its edge was** (E108). Perimeters filed by fire
    teams, most from night infrared flights, exist for every sampled
    FEDS fire of 2016–2019. On 52 matched fires, read against FEDS:
    a night's growth correlates +0.63 (reporting half) and +0.74 by
    rank within a fire, FEDS's big nights are big in the filed
    record 72 % and 63 % of the time, and the two agree on whether
    a night grew at all on 78 %. But FEDS's area is a quarter larger
    at the same time, and a cell reaches its perimeter on the same
    night as the filed one for 31 % of cells and two or more nights
    earlier for 29 %; it is late for 1 %. The six-fire pack is made
    from interpolated MODIS and VIIRS detections (Cheng et al.
    2022): a second sample of fires, not a second kind of truth.
    Amount results stand on what both records share; cell-by-cell
    results at short leads stand on FEDS's edge alone.

46. **FEDS's lead at the cell is not the filed record being late,
    and a band does not remove it** (E109). FEDS read earlier or
    later never matches the filed area better than FEDS as it is.
    Shrunk by 250 m it has nearly the filed area (0.92) and overlaps
    it a little better (0.727 from 0.709 on growing nights, on 19
    fires of 26), but under half of cells are reached on the same
    night and 17 % are still two or more nights early. FEDS's excess
    sits in particular places along the edge, not evenly around it.
    Two records of one fire overlap 0.71 on a growing night: the
    number to read any overlap score beside.

47. **Both findings hold on the test-year fires against infrared
    flights alone** (E110). 37 fires of 2020–2021, a published set
    of flight perimeters with times in UTC: growth correlates +0.80
    by rank within a fire, the same big nights 71 % of the time;
    cells on the same night 39 %, FEDS two or more nights early at
    25 % and late at 1 %. So the amount our forecasts are scored on
    is the fire's, on the very fires they are tested on, and FEDS's
    early edge is FEDS's, not the filed archive's. North Complex,
    which holds Bear, is among the best-agreeing fires (+0.85).

48. **The pack's Bear is as good a record as FEDS, of a slow
    fortnight** (E111; one fire). Against the infrared flights on
    the pack's own grid: overlap 0.74 on growing nights (FEDS 0.71),
    flown area 0.78 of the pack's. In the 15 days every experiment
    uses, the box gains 1 to 10 km² a night and the three records do
    not agree on which nights (7 pairs; too few to weigh). The run
    that made North Complex (8 September: 54 to 236 km² in the box)
    is after the pack's masks stop. Bear as scored is not a test of
    a fire that runs.

49. **Yesterday's share is something fires do** (E112). The
    no-model forecast keyed on what each distance row did the day
    before, made and scored in two records on the same 29 unseen
    fires and nights: +0.058 over a distance table in FEDS, +0.042
    in the infrared flights (above zero on 25 and 21 fires). The
    tables that rest on it (E102 to E107) are not reading how FEDS
    draws an edge. But made from FEDS and scored on the flown
    perimeter of the next night it gains +0.001, and the distance
    table itself drops from +0.049 to +0.027: place at short range
    does not carry from one record to the other, as the amount
    does.

50. **FEDS is a one-night lead on the flights** (E113). Two thirds
    of what the infrared flights add on a night already lies inside
    FEDS's outline (median 0.66 on 29 unseen fires). A table over
    signed distance from FEDS's edge forecasts the flown edge as
    well as the flown state's own distance table (+0.074 against
    +0.049, above on 20 of 29); a cell inside FEDS's outline and
    not yet flown is 7 % to 18 % likely to be flown the next night.
    A forecast confined to cells outside FEDS's edge gets +0.002. A
    spread model started at FEDS's edge cannot be re-scored on the
    flown edge as it is: it needs the flown perimeter as its state,
    or only its amount can be carried across.

51. **The two records are complements** (E116). One no-model table
    reading the flown perimeter, what it did yesterday and whether
    FEDS's outline already holds the cell forecasts the next
    night's flown growth at +0.107 over "no growth" on 29 unseen
    fires; the best table from the flown record alone has +0.085
    (above it on 23). Where FEDS holds ground beyond the flown edge
    the chance of being flown next night stays near 10 % out to a
    kilometre; where it does not, 5.5 % falling to 2 %. This is the
    mark a model assimilating both records has to beat.

52. **The model, judged by the flown perimeter** (E114). Started
    from and corrected by the second record on 76 fires: the map as
    issued is below "no growth" (18 of 24 unseen fires at one day)
    and the no-model mean is ahead of the model's table (14 of 21
    at three days), as on FEDS. But the model's table adds +0.014
    to +0.018 over the distance table where on FEDS, same fires and
    nights, it adds +0.003 to +0.006; and its rank within a row
    adds +0.0045 to the mean on every one of 21 fires (FEDS +0.0012
    on 16). The flown record is harder for a distance table (skill
    0.013 to 0.029 lower). A gain that uniform may be the fuel map:
    flown perimeters go round what cannot burn, FEDS's hull does
    not.

53. **The fuel map is not the model's place** (E117). A distance
    table that knows burnable from unburnable gains +0.0004 in the
    flights and −0.0006 in FEDS on 29 unseen fires; by fuel class
    +0.003 on half of them. Flown perimeters do go round unburnable
    ground more than FEDS's hull, but it is a twentieth of the
    cells in play. What the model's rank adds on the flown record
    (E114) is still unexplained and still +0.003 to +0.005.

54. **The model's larger addition on the pack was the pack's
    masks** (E118). The pack's scenarios with only the truth
    changed to FEDS's record of the same fires: the model's table
    over the distance table at three days goes from a median
    +0.033 to +0.001, the level of FEDS's own scenarios (+0.004).
    Bear and Pier fall below the distance table; Buck's +0.1 was a
    distance table that did not fit the pack's Buck; Brattain keeps
    +0.02 on every record. The pack's masks are an interpolated
    surface, which a spreading model fits. Question 1a is answered.

55. **A real weather forecast keeps most of the bound on FEDS, and
    weather is worth nothing on the second record** (E115). The GFS
    run on hand at issue, in place of the window's own weather:
    +0.0077 of +0.0094 over the no-weather mean at three days on 37
    unseen fires (gate passes), +0.006 of +0.009 at two. A control
    with the fitting method held equal (the no-weather fit is
    boosted trees, every weather fit logistic; not registered, two
    samples per record): on FEDS own weather +0.008, +0.013, +0.009
    and the GFS anomaly form +0.004, +0.007, +0.008; on the flown
    and filed perimeters own weather +0.0005, +0.0003, −0.0005 and
    +0.0007, +0.0011, −0.0009. Whether FEDS's weather signal is the
    fire or the satellite's view of it is open. The tree fit moves
    by 0.004 per fire when ten training forecasts in 4905 are left
    out.

56. **Weather's worth depends on the record that taught the fit, not
    the one that marks it** (E119). The same fires and nights in
    both records. A FEDS-taught fit: +0.0016, +0.0038, +0.0042
    marked on FEDS and +0.0024, +0.0035, +0.0048 marked on flights,
    level fire by fire, in the scan too. A fit taught by filed
    perimeters: nothing on either truth, at the same sample size.
    So FEDS's weather signal is not the satellite's view of the
    fire, and item 55's "nothing on the second record" was the
    teacher. The second record's own fit without weather still
    beats the carried fit with it (by 0.003 to 0.007). The
    registered three-way reading came out "the record" on the test
    pairs and "the sample" in the scan: it did not include what was
    found.

57. **The best forecaster of flown perimeters does not improve with
    weather** (E120). The second record's own fit times the
    FEDS-taught update for the window's weather: +0.0001, +0.0012,
    +0.0007 on 21 to 24 flown fires, half of them above; +0.0003,
    +0.0007, +0.0022 with the GFS forecast. The worth E119 found
    lives inside the carried fit, which starts 0.010 lower. On
    FEDS a GFS forecast is worth +0.004 to +0.008 (E115). The
    no-model reference on the flown record is weather-free: +0.023
    to +0.029 over a distance table, against the model's table at
    +0.014 to +0.018 (E114).

58. **A filed-perimeter fit lacks both the label and the history**
    (E121). Crossing whose history terms and whose label a training
    row carries: FEDS's label is worth +0.0016 to +0.0025 of
    weather skill, FEDS's history +0.0004 to +0.0016, on either
    truth in both samples. The two records class a window's growth
    the same half the time. No crossing passes on flown truth.

59. **A spread rate that follows the weather makes the model's map a
    better input** (E122). One multiplier on each member's spread
    probability, exp(gain × index), the index a ridge fit of advance
    on the day's weather from other fires and the gain a gene the
    filter weighs: on the fires of 2020–2021 the table reading the
    map gains +0.0061, +0.0075, +0.0051 over the standing runs
    (27–29 of 37–39 fires), and its addition over a distance table
    is +0.012 at every lead where it was +0.006, +0.004, +0.002.
    That is level with the no-model mean without weather (+0.011 to
    +0.018) and half of that mean given the same weather (+0.023 to
    +0.032). The filter does not learn the gain: its spread inside
    a fire at the end is the prior's. The first change to the model
    this round to pass a gate; the weather was the window's own.

60. **Relighting the stalled edge puts fire where there was none
    and does not help** (E123). A rebuilt member is lit only where
    the edge moved; a quarter of a window's new cells start nearer
    the edge that did not. Keeping a tenth of that edge alight, in
    8-cell blocks drawn per member, lowers the share of burned
    cells given exactly zero (0.43, 0.33, 0.27 to 0.38, 0.25, 0.20
    on the fires of 2020–2021) and moves the map as issued by
    +0.011, +0.002, −0.008: the gate fails at every lead. The
    expected count orders a fire's days worse (rank correlation
    0.65 to 0.58 at one day). Not proposed for the library.

61. **A daily shock on each member's rate calibrates the model's
    map and adds no information** (E124, E127, E129). A lognormal
    factor of mean one per member and day, log standard deviation
    1.0: the map as issued gains +0.13, +0.15, +0.16 on 44 unseen
    fires of 44 and a table reading the map moves by 0.001. Where
    the standing map said over 0.9, 0.38 to 0.41 burned; with the
    shock 0.43 to 0.47. On the training fires the gain keeps
    rising with the shock's size (+0.21 to +0.28 at 1.5, +0.27 to
    +0.35 at 2.0); at 2.0 the ensemble forecasts 0.64 to 0.76 of
    the true growth, because the driver caps the spread
    probability at one and the cap cuts the factor's mean (0.72
    left at 2.0, 0.89 at 1.5, for p0 = 0.1). At 1.5 on the fires of
    2020–2021 the map as issued gains +0.22, +0.30, +0.31 on 44 of
    44 and is above "no growth" at every lead (+0.04, +0.02,
    +0.03), the first time in the campaign, with the total at 0.91
    to 1.02 of the truth; the table is 0.0031 lower at one day and
    the gate's guard (0.003) fails by that hair (E129). On the
    pack's five fires the table loses 0.007 to 0.009 at 1.0 and
    0.025 to 0.029 at 1.5: its map was already useful as issued.

62. **The weather rate keeps its gain on a real forecast** (E125).
    E122's switch fed the archived GFS run on hand at issue, as
    the change it expects from the day before issue: the model
    table gains +0.0055, +0.0080, +0.0101 on the fires of
    2020–2021 (27–30 of 37–39), the gate passes at three leads,
    and fire by fire it is level with the window's own weather
    (median difference under 0.001). Fed the weather of the night
    before issue at every lead it gains +0.0029, +0.0037, +0.0059,
    about half, and its map as issued gets worse (−0.008 to
    −0.040). The model's addition over a distance table with a
    forecast: +0.013, +0.013, +0.011.

63. **The switches add on FEDS fires; the pack disagrees** (E126).
    Weather rate, relit edge and shock in one run: map as issued
    +0.14, +0.15, +0.16 and model table +0.010, +0.012, +0.010 on
    the fires of 2020–2021, the map level with "no growth" at
    three days (+0.009) and the expected count's rank correlation
    with the true gain 0.69 to 0.73, the highest of the campaign.
    On the pack's five fires the same run is below the weather
    rate alone by 0.014 to 0.025 on the table. Which of the three
    the combination needs is not separated.

64. **Half of the ensemble sat on the floor of its prior; a lower
    floor is a clean gain** (E128). At a fire's end 0.47 to 0.51 of
    the members' spread probabilities were within a quarter of the
    prior's floor of 0.02. With the floor at 0.002 the map as
    issued gains +0.050, +0.080, +0.079 on the fires of 2020–2021
    (41–44 of 44), the model table does not lose (+0.000 to
    +0.003), the median forecast in a quiet window halves (40, 76,
    104 cells to 19, 41, 57) and the total forecast goes from
    1.08–1.24 of the truth to 0.96–1.10. Unlike E90's lowering,
    which under-forecast, members here are weighed on the amount.
    The cost is reach: burned cells given exactly zero rise from
    0.43 to 0.46 at one day. A quarter of the members are still
    within a quarter of the new floor, and a floor four times
    lower again does more (E130, E131): at 0.0005 the map gains
    +0.065, +0.098, +0.102 on the fires of 2020–2021 (42–44 of
    44; gate passes), +0.011 to +0.015 over 0.002 on 34–39 fires,
    with the total at 0.91 to 1.05 of the truth and 0.18 of the
    members at the floor. The pack agrees at 0.002 (map +0.035 to
    +0.062 on five fires of five) and was not run at 0.0005. The
    weather rate and the shock were measured on the 0.02 floor.
    No library change.

65. **The driver's cap of one is not what limits the model today,
    and would be with a wide shock** (diagnostics, no model run;
    `diag_r9_reach.py`, `diag_r9_clamp.py`). In FEDS's record 0.24
    (training fires) to 0.31 (2020–2021) of a window's new cells
    lie more than twelve cells, the most a member can advance in a
    day at twelve ticks, beyond the last edge; a tenth of the
    windows hold nine in ten of those cells. With the weather rate
    the product of a member's spread probability and its weather
    factor reaches the cap of one in 0.3 to 0.5 % of member-windows,
    on both samples and both weather inputs: the rate seldom gets
    there. With a shock of log standard deviation 2.0 the cap cuts
    the factor's mean to 0.72 for a member at 0.1 (0.89 at 1.5),
    which is the size of that arm's shortfall in total growth
    (E127). Letting a rate above one become extra steps is a
    library feature, put to the operator.

## Predictions that failed

- E130 (1): a floor of 0.0005 would gain less over 0.002 than
  0.002 did over 0.005. It gains +0.027 against +0.015 on the
  training fires (+0.011 to +0.015 on the test fires, E131).
- E129 (4): the model table under a shock of 1.5 would be within
  0.003 of the standing runs at every lead. −0.0031 at one day.
- E129 (6): the gate would pass. It fails on that guard, by
  0.0001; the map as issued clears its bar at all three leads.
- E128 (1): under a lower floor fewer than 0.30 of final members
  would be within a quarter of it, in both arms. 0.34 at a floor
  of 0.005; 0.27 at 0.002.
- E128 (3): a floor of 0.002 would gain no more than 0.01 over
  0.005. It gains 0.015 to 0.017 more at every lead.
- E127 (2): a shock of 2.0 would be below 1.5 in the map as
  issued. It is above at every lead (+0.27 to +0.35 against +0.21
  to +0.28), in part by forecasting less fire.
- E125 (2): the GFS-fed rate would keep less of the bound's gain
  at three days than at one. Its median gain at three days is
  twice the bound's (+0.0101 against +0.0051; level fire by fire).
- E125 (3): the night before would keep at least half at one day
  and under a third at three. 0.48 at one day; at three its median
  gain is above the bound's.
- E125 (5): the gate would fail for the night before. It passes at
  two leads of three.
- E126 (1): the three switches together would be above each alone
  in the scan's map as issued at every lead. Below the shock alone
  at three days (−0.011).
- E126 (2): the model table under all three would be within 0.002
  of the weather rate alone. +0.0105, +0.0124, +0.0105 against
  +0.0061, +0.0075, +0.0051 in the medians.
- E126 (4): the map as issued would stay below zero skill at every
  lead on the test fires. +0.009 at three days.
- E124 (3): the expected count's rank correlation would not rise
  with the shock. In the scan it rises with it.
- E124 (5): the share of burned cells given zero would fall by a
  tenth in the scan. 0.452 to 0.401; it held on the test fires.
- E123 (2): every arm's median change in the map as issued would
  be above zero at every lead in the scan. The 0.25 arm and the
  cell-by-cell arm fall at two and three days.
- E122 (4): the change would be larger at three days than at one.
  In the scan it is (+0.0059 against +0.0038); on the test fires
  it is not (+0.0051 against +0.0061).
- E122 (5): the gate would fail, the bar cleared at no more than
  one lead. It is cleared at all three.
- E121 (3): the label alone would explain it. It is about twice
  the history's effect, and under twice on FEDS's truth.
- E121 (4): no fit with the second record's label would clear the
  bar at more than one lead. FEDS's history with that label does,
  on FEDS's truth (test pairs).
- E115 (1): the scan would promote the anomaly form. All three
  forms clear the bar; the rule takes bound-fit by 0.0002.
- E115 (3): bound-fit would be the lowest form at three days. It is
  the highest (+0.0077); raw and anomaly are level.
- E115 (4): at one day the anomaly form would be within 0.002 of
  the bound. +0.0037 against +0.0060.
- E115 (6): with the GFS forecast the no-model mean would match the
  model's table on three or four pack fires at three days. Two
  (Brattain, Pier).
- E118 (3): yesterday's share would gain less with FEDS's truth
  than with the pack's on four pack fires of five at one day. Three
  (Bear, Buck, Pier); on Brattain and Ferguson it gains more.
- E114 (2): the model's table would gain under +0.01 over the
  distance table on the second record, as on FEDS. It gains +0.014
  to +0.018.
- E114 (5): the model's rank would not add +0.003 to the no-model
  mean at three days on the second record. It adds +0.0045 on 21
  fires of 21.
- E111 (2): FEDS would overlap the flights better than the pack's
  Bear by 0.05. The pack is 0.025 ahead. (3): the pack's and FEDS's
  growth would correlate with the flights' at +0.5 and +0.7 on
  Bear's kept days. −0.07 and −0.21, on 7 pairs. (1): the pack's
  mask a day older fits better than the expected one.

- E110 (4): no shift of FEDS would beat none by 0.01. Twelve hours
  earlier is +0.026 better against the flights. (6): the same
  night's step would correlate best. The afternoon before, by 0.012.
  Both because a flight is flown before FEDS's night step and FEDS
  runs ahead.

- E109 (4): shrunk by the best band, cells on the same night would
  rise by 10 points and those two nights early fall below 15 %. +5
  and +7 points; 17 and 18 %. (2), half: the band would beat the
  best shift by 0.03 in median overlap. 0.018 between medians,
  +0.038 at the median fire.

- E108 (1): the step of FEDS that matches a filed night would be
  the same night's. The choosing half picked the afternoon after, by
  0.017; the other half has the same night ahead by 0.12. Not
  resolved on 21 fires. (4): 50 to 70 % of big nights shared. 72 %.
  (5): 50 to 65 % of cells on the same night, as Scaduto et al.
  found for interpolated detections. 31 %. (6), half: filed area
  0.80 to 0.95 of FEDS's. 0.79. (7): infrared-only nights would
  agree better by 0.05. +0.02 and −0.13.

- E103 (1): the scan would promote yesterday's and the matched share
  together. It promoted yesterday's alone; together they are the
  worst at three days out of fold. (4), half: the model's profile
  would add 0.005 to yesterday's share on Pier and under 0.005 on
  Buck. +0.004 and +0.010.

- E102 (2): profile and where together would be within 0.003 of the
  whole on four pack fires. Three. (3): the model's profile would
  gain +0.001 to +0.004 on the test fires. +0.004 to +0.006. (5):
  yesterday's share would be below the model's profile on three pack
  fires at 120 m. Two; it is above it on Bear, Buck and Ferguson.

- E101 (3): adding the model's count to the amount fit would change
  it by under 0.002 on the test fires at every lead. At three days
  it is −0.0023. (5): the scan would promote a set with the
  half-days. +0.0025 against a bar of +0.003; none promoted.

- E100 (1, half): the model would be ahead of the no-model amount
  forecast on Buck. The forecast is ahead there at every lead, by
  0.10 at one observation.
- E99 (4): no forecaster with the fire's last half-days would clear
  the bar at three days. One does inside the training fires and
  holds, just, on the test fires.
- E97 (2): yesterday's advance would add under +0.006 at one day on
  fewer than 70 % of fires. It adds +0.009 on 80 %, twice what the
  training fires showed in sample.
- E96 (4): the default filter would know place as well as the
  amount-weighted one. On Bear, Buck and Pier its ranks are worse by
  0.007 to 0.008 and at or below zero.
- E95 (1, 2): the model's addition would fall by half at 120 m and
  at every step of the ladder. It does not fall on any fire by half,
  and rises on two.
- E94 (3, half; 4): the raw map would be below the five-fire distance
  table on every pre-fire fire, and the mask's tolerant F1 would stay
  within 0.02 of the default's. On Buck the raw map is above a
  distance table that over-forecasts a slow fire; the mask is better
  by 0.04 on Bear and Buck and worse by 0.02 on Chimney.
- E92 (2, 3): a model held to the right amount would beat the floor
  arm's map. It beats it on 1 of 47 training fires: with the right
  amount and this placement, a confident map loses to "no growth".
- E91 (1, 2, 3): a growth-aware weight would stop the over-burn. It
  rewards it.
- E90 (1): no existing setting would bring the raw map above "no
  growth". A lower prior floor does.
- E82 (3, 4, 5, 6): a stronger wind would be turned down by the
  filter and what was left would show as more over-burn. The filter
  turns it up slightly, the model burns *less*, and its probability
  map improves.
- E88 (5): the model's addition would be no larger at three
  observations ahead than at one. It doubles (+0.004 to +0.008).
- E87 (1, 2, 4): the ground would help a little, mostly through what
  cannot burn. It hurts: ahead on 10 of 44 fires, median −0.017.
- E76 (7, 8): the model would add to distance by 0.02 at one day, and
  through knowing what cannot burn. It adds less than 0.02 on three
  of five, and "reached at all" adds nothing; the graded probability
  does.
- E76 (5): the table's lead over the model would widen with the
  lead. It narrows: the model's map improves as its ensemble spreads.
- E86 (4): the fire's growth history would be worth more to a learner
  than any geometry. The trees are 0.019 better without it.
- E85 (1): fire fills the bays in its own perimeter, so a table that
  knows how surrounded a cell is would gain 0.01. +0.0005.
- E84 (1, 5): yesterday's run, as four classes in the table, would
  beat the "grew yesterday" split on 60 % of fires by 0.01. 24 of 44,
  +0.0025.
- E83 (2), narrowly: the table's skill would keep rising with the
  lead. +0.138, +0.152, +0.151: flat from two days to three.
- E80 (1, 2, 4): yesterday's weather would carry most of the gain,
  and levels more than changes. Yesterday's carries half at most
  (−8 % on the test fires, 50 % on a second sample), three-day-old
  weather none, and changes carry more than levels.
- E79 (2, 3, 5): a forecaster choosing its fit by the fire's record
  so far would at least beat the history-only fit clearly, protect
  the fires the weather hurts, and show up in E75's tables. None of
  the three. And E78's own conclusion did not survive it.
- E78 (1, 2, 3, 5): weather would be a tie-breaker for the days a
  fire's history leaves open. Open days carry 38 % of its gain, not
  80 %; the gain on "sure grow" days is as large; on the campaign's
  six it is negative.
- E77 (1, 2, 4): a weather fit learned on a hundred correctly-clocked
  fires would pick out the right day on the pack. It is worse than
  the history-only fit at every pairing (−0.03 to −0.05 AUC); the
  signal it would have used is +0.012 on these six fires.
- E63 (3): the ring would pass its gate at three days. One fire above
  the model, not three. Tolerant F1 forgives the model's over-burn.
- E63 (6): not knowing the area would cost at most 0.10. Buck: 0.116.
- E75 (2): the edge-that-moved table would beat the whole-perimeter
  table on 70 % of fires. 68 %.
- E74 (3): a ring handed the true growth would beat "no growth" on
  70 % of fires. 17 of 37.
- E73 (1, 3): I expected the amount to be learnable from history
  (10 % better) and the yes/no not to be helped by weather. History
  gives 2 % on the amount; weather passes the yes/no gate.
- E72 (1): the rim ring would pass its gate out of sample (more than
  0.05 above the plain ring on two thirds of fires). 66 of 100.
- E72 (6): "no growth" would beat the rim ring on cumulative IoU on
  fewer than a third of new fires. 81 of 100.
- E71 (3): slope ahead would rank the deep runs (uphill deeper) on
  four fires. Three, weakly; negative on Bear and Chimney.
- E71 (2): yesterday's speed would be below 0.15 on four fires. It is
  0.17–0.24 on four: weak, and still the best clue there is.
- E70 (3): pruning the moving edge to the part still hot would be
  harmless. It is 0.07–0.13 worse on all six fires.
- E68 (4): the hourly-wind ring would be at or above the even ring on
  four fires. Two.
- E66 (2), half: the cut map would beat the model on strict IoU on
  Bear and Buck. It is lower on both.
- E64 (4), half: a two-day rim would be within 0.03 of the one-day rim
  on five fires. Four; it is 0.04–0.05 worse on Brattain and Chimney.
- E65 (4): the weather terms would at least have the expected signs.
  Three of eight. E67 found why: the clock. With it corrected, eight.
- E63 (1), half: Buck is ahead of the model only once the forecast
  issued at the ignition is set aside.

## Still open

Proposals, each with the question it answers. Anything that beats the
same rows is in scope (TEST_PLAN rule 9).

1. **Direction.** Which stretches of the edge run is 0.72 of the
   error on the Brier scale (E85), and nothing in the perimeters says
   it: not speed, run, surroundings or active fire (E64, E70, E71,
   E84, E85). What is untested on the hundred fires is the ground
   ahead: fuel, slope and barriers for the set (DS-018's remaining
   fetch), then wind direction against the edge's facing.
1a. **Why the model adds more on the pack than on the hundred
   fires** (E94, E95). *Answered by E118: the pack's masks (four
   fires of five). Left: the shape of a night's growth in the pack,
   FEDS and the flights; Brattain, where the gain is on every
   record.* Not the grain and not the tables (E95). On
   Buck and Pier the gain goes when the scenario is built from FEDS
   perimeters and gridMET wind; on Brattain and Ferguson it stays.
   The pack's 120 m scenario with its truth swapped for the FEDS
   record would say whether it is the perimeters (DS-047); with two
   fires carrying the difference it is an existence check.
1e. **Experiments on the pack can run at 120 m** (E95): the same
   gain and amount at about a hundredth of the run time. Tolerant F1
   is the score that does not carry over.
1c. **The amount** (E96 to E99). Worth +0.08 to +0.09 if known;
   +0.023 with the day's own weather; +0.010 from the night before.
   Next: (i) what a real day-ahead weather forecast keeps of the
   +0.013 between the last two (operator: the GFS fetch, DS-044);
   (ii) the amount forecaster read on the pack against the spread
   model's +0.02; (iii) the model's ranks (place) under this amount
   forecast, each used for what it knows. (ii) and (iii) were E100.
   The model's count in the fit and the half-days under rank were
   E101: neither adds.
1f. **What the model has on the fires that run** (E100, E101). Not
   place within a distance row, not the class of the day's total,
   not its expected count. By elimination, the depth profile: how
   its probability falls with distance on the day. A table read by
   distance and the row's mean probability would measure it (E102);
   if it holds, yesterday's own profile is the no-model form.
   E102: it holds on four fires of five, and yesterday's profile
   matches the model at one observation ahead and not at three.
   Next: a no-model profile of the forecast's own length (the last
   three days' reach for a three-day forecast), and whether the
   model's profile adds to it (E103); then the profile inside the
   fitted amount forecaster. E103: the longer key is worse; the
   model's profile adds only on the pack. Left: class tables keyed
   on yesterday's share inside the fitted amount forecast (E104),
   and why the model leads at three days on Brattain and Pier (the
   window's weather is the candidate). E104: the joint table adds
   nothing. Left: a plain mean of the two no-model forecasts (E105);
   a class of the moving edge's advance for fires like Bear. E105:
   the mean is safe on unseen fires and short on the pack at three
   days. Left: a weight on yesterday's share that depends on the
   fire (scan inside the training fires); the weather bound on the
   pack at three days (what the model has there that no table
   does). E106: weather is the lead on four fires of five. Left:
   Bear (why FEDS-fire class tables are wrong for it; whether fire
   size is the switch for the weight on yesterday's share), and
   what a real forecast keeps of the bound (operator, DS-044).
   *E115: on FEDS, three quarters at three days; with the fitting
   method equal, half at one and two days and nine tenths at three.
   Left: whether the weather's worth on FEDS is the fire or its
   detection (the FEDS-trained weather fit scored on the flown
   record, same fires and nights); a logistic amount fit as the
   carried reference; which term loses the one-day share.*
   E107: size is not the switch, nor a run of growth. Left on Bear:
   steadiness of the profile as a switch (one more rule on the same
   fires; low prior), and a second set of pack-quality fires
   (operator). E108: "pack-quality" is not a kind of truth (the pack
   is interpolated detections); the second record that exists is
   the filed perimeters, for 52 fires of 2016–2019.
1g. **A second truth** (E108 to E110). Not filing time, and a band
   is not enough (E109); the same on the test-year fires against
   infrared flights (E110: 37 of 46 fires now have a second truth).
   The pack's Bear is as good a record as FEDS (E111), of days in
   which little happens. E112: yesterday's share works in the
   flights as in FEDS (+0.042, +0.058), and not from one to the
   other (+0.001). E113: 0.66 of a night's flown growth is inside
   FEDS's outline; signed distance from FEDS's edge forecasts the
   flown edge (+0.074). E116: a table reading both records gains
   +0.107 (flown alone +0.085). E114: the model started from the
   second record adds more than on FEDS (table +0.017, rank +0.0045
   over the mean on 21 of 21). E117: that rank is not the fuel
   map. E115, E119: weather is worth nothing in a fit taught by
   the second record and +0.002 to +0.005 on it in a fit taught by
   FEDS; left: FEDS's weather lesson as one term in the second
   record's own fit (E120: adds nothing, +0.000 to +0.002; and not
   because the flown record's history holds the weather: it does
   not, in either record), re-dating
   filed perimeters, flights as teacher. Left: the model's probability per cell beside fuel, slope,
   wind-facing and exact distance (an output added to the example
   binary; one run); the satellite detections as a second
   observation for the model (proposed to the operator); raw
   detections in place of FEDS's hull; flown distance by FEDS
   depth; the fires where FEDS's lead fails; the same on the pack
   fires
   with a second record (five fires); where along the edge FEDS is
   ahead
   (bays between lobes, or flanks the filed record did not redraw);
   the same forecasts scored
   against both records on about 38 fires (scenario variants with
   the filed truth; model runs); a source for the test fires of
   2020–2021 (the published infrared-flight set of 2020–2024; NIFC's
   operational archive).
1d. **The default filter** (E94, question 4): decided by the
   operator on 2026-11-20. Amount weights with the prior floor at
   0.02 and sharpness 3 are the binary's default; the filter before
   it is a named mode, and earlier runners are pinned to it
   (TEST_PLAN v3.47).
1b. **Why the hundred score lower than the six.** Not the detection
   gaps or the merged objects (E72, checked after the run). The hull
   smoothing or the fires themselves; a second truth for the same
   fires (agency infrared perimeters for 2020) would say. E108 has
   that second truth for 2016–2019: FEDS's edge runs ahead of it.
3. **The time base** (DS-036): re-stamped in E77. Left: Bear's last
   nine days, where the truth stops and the fire did not (operator
   decision); the station-wind results, read 34 hours early until E77
   (re-run, DS-040); and the 40 earlier conclusions about wind that
   were learned on the wrong day
   ([audit](70a-clock-audit-rounds-1-8.md)). E68 says the largest
   group of them (wind does not place fire) survives the fix.
3a. **What a real weather forecast keeps** (E80, question 1; E98,
   question 2: the stake is now +0.015 to +0.02 on the table, and
   the fetch is put to the operator). The
   weather's gain needs tomorrow's fast weather. The fast-terms fit
   with an archived day-ahead forecast in place of the analysis, on
   the hundred fires: the share of the gain kept says whether
   weather belongs in an operational forecaster (DS-044; needs the
   HRRR fetch DS-018 lists).
4. **The amount.** Weather tracks it once the clock is right (E67) and
   is too weak on six fires to beat "the same as yesterday". A larger
   fire set (DS-018) is what it needs.
5. **A forecaster learned from the fires themselves** (rule 9). E71
   was its gate on six fires and failed; it comes back with the larger
   set, where there is enough to learn from.
6. Carried: the neural CA's code under our nulls (DS-019).
