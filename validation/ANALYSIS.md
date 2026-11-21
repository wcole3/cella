# How to Read the Wildfire Validation Results

This is the plain-language companion to [TEST_PLAN.md](TEST_PLAN.md). You do
not need to know Rust, cellular automata, or statistics to read it. If you
only remember one thing, make it this:

> **Right now the model burns far too much land, and on 5 of our 6 test
> fires its map is worth less than simply drawing a circle of the right
> size. That is the honest starting point everything else gets measured
> against.**

That sounds bad — and it is the point. Our rule is that the goal is the
best answer, not a flattering score. A shortcoming we can see and measure
is a to-do list. A shortcoming hidden by a friendly metric is a landmine.

This is a personal-interest research project, not a tool for modeling real
fires.

## Contents

- [1. What we are actually testing](#1-what-we-are-actually-testing)
- [2. The scores, in plain words](#2-the-scores-in-plain-words)
- [3. The two dummy forecasters: our honesty floor](#3-the-two-dummy-forecasters-our-honesty-floor)
- [4. The starting scorecard (uncalibrated, August 2026)](#4-the-starting-scorecard-uncalibrated-august-2026)
- [5. What was wrong with the model at the start](#5-what-was-wrong-with-the-model-at-the-start)
- [5a. The September 1 wind audit](#5a-the-september-1-wind-audit)
- [5b. September 2: real weather, and a way to stop](#5b-september-2-real-weather-and-a-way-to-stop)
- [5c. September 4: many runs at once, and a fire that learns as it burns](#5c-september-4-many-runs-at-once-and-a-fire-that-learns-as-it-burns)
- [5d. September 5: checking the machinery itself](#5d-september-5-checking-the-machinery-itself)
- [5e. September 11-12: nulls, state correction, and a kernel that tells time](#5e-september-11-12-nulls-state-correction-and-a-kernel-that-tells-time)
- [5f. September 23-25: the promotion test, and why it didn't pass](#5f-september-23-25-the-promotion-test-and-why-it-didnt-pass)
- [5g. November 17: the inputs came from after the fires, and a harder score](#5g-november-17-the-inputs-came-from-after-the-fires-and-a-harder-score)
- [6. Reading any future results table: a checklist](#6-reading-any-future-results-table-a-checklist)
- [7. The rules that keep us honest](#7-the-rules-that-keep-us-honest)

Sections 4 and 5 describe the untuned starting point. Sections 5a-5g are
a dated log of what each batch of experiments (a "round") changed, oldest
first. You do not have to read the log to know where things stand; the
next section sums it up.

## Where things stand now

Everything here is restated from the sections listed in brackets.

- **The starting point was bad.** With textbook settings the model burns
  far too much and beats the Circle (the dummy "draw a disc of the right size" forecaster,
  section 3) on only 1 of 6 fires [section 4].
- **What helped: making the fire stop, and running
  many versions at once.** A fitted slow-down lifted the
  never-tuned Pier fire from 0.32 to 0.51 [5b]. Running 32 versions that
  learn from each day's observed perimeter brought the gap to the Circle
  down to 0.03-0.07 on five fires and took Ferguson from 0.13 to 0.34
  [5c]. The learning ensemble with a containment rule is the
  recommended model.
- **Even so, the recommended model beats the Circle on only one of the six
  fires** [5f]. The late-fire stall and the fast-fire speed problem
  were left open in Round 4 [5c], and the daily wind input is weak and
  sometimes points the wrong way [5a].
- **Big fires always come out round.** Brattain, Ferguson and Pier are
  long, so no tuning of the current model draws them. Ember spotting moves
  that limit on Ferguson, maybe on Pier, not on Brattain [5d, 5e].
- **Giving the model yesterday's real map helps, but is not a forecast
  product.** The trivial guess "same as yesterday" still beats it on every
  fire [5e].
- **The latest test failed.** A new spread rule with a learned wind
  direction (Round 7) lost on Pier under a rule written before the run,
  so it was not adopted. The recommended model did not change [5f].
- **The dataset's fuel map was made after the fires.** It shows their
  burn scars. Swapping in a map from before the fires changed almost
  nothing, and so did a map with no pattern at all: the model was not
  using the fuel map to decide where fire goes [5g].
- **On new fire only, the model shows no skill yet.** Scored on just the
  land that burned each day, it does worse than a plain ring drawn
  around yesterday's fire, on every fire [5g].
- **The gap to the Circle is about where, not how much.** Told the
  fire's true size each day, the model still loses to the Circle on the
  same five fires. Its slope rule makes shapes worse, its wind input is
  wrong on some fires, and its fuel map adds nothing [5g].
- **Better physics and better weather did not fix "where".** The
  standard spread formula on 40 fuel types, then hour-by-hour 3 km
  weather, were each tested on their own before being built in. Neither
  places a day's new fire better than a plain ring around yesterday's
  fire, so neither went into the model [5g].
- **The first thing that does say "where" is the fire's own last day.**
  A ring started from the part of the edge that moved yesterday beats
  the plain ring on every fire. Nearly all new fire is next to
  yesterday's new fire, and little of it goes downwind [5g].
- **Restarted each day from the real fire map, with only the moving
  edge alight, the model beats the plain ring on new fire on five fires
  of six.** It is the first like-for-like dummy it has beaten on
  placement. It is still just under the smarter ring that uses the same
  information. Getting here took fixing a setting that had never done
  what its description said [5g].
- **That daily restart is now how the model runs by default.** Adding
  slope, wind or textbook spread speeds on top of the moving edge did
  not improve it, so they stay out [5g]. The older way of running
  (members left to run free, the Circle as the dummy) is kept and its
  results stand as run. The new default is the bar the next idea has to
  clear, whatever kind of method that idea is.
- **Its lead lasts about a day, and its weak point is how much fire,
  not where.** Asked for two and three days ahead with no new map, the
  model's advantage over the plain ring fades to nothing, and on one
  fire (Bear) it was never ahead. A ring started from the moving edge,
  with no model in it, stays good for three days, because flanks that
  have gone out stay out. The model burns up to three and a half times
  the real growth; guessing "the same growth as yesterday" is closer
  [5g].
- **Scored the way other teams score, we are behind one and level with
  the other, and a do-nothing forecast beats all three.** Two papers
  report results on these same fires. Run under their rules, our model
  is below the neural-network CA on every fire and about level with
  PyTorchFire. Simply repeating the last fire map seen scores higher
  than either paper's number and than ours [5g].

---

## 1. What we are actually testing

We have a simulator that tries to predict how a wildfire spreads across a
landscape, hour by hour. To find out whether it is any good, we replay six
real fires from recent US history (2016–2020). For each one we give the
simulator exactly what was known at the start — where the fire began, the
terrain, the vegetation, and the wind each day — and let it predict the
spread. Then we compare its predicted burn map against what actually
burned, day by day, using satellite observations.

The simulator rolls dice internally (real fire spread is partly chance),
so we never judge a single run. We run it several times with different
dice ("seeds") and score the average.

## 2. The scores, in plain words

Every score compares two maps: the area the model *predicted* would burn,
and the area that *really* burned.

**Overlap score (IoU)** — the headline number, between 0 and 1. Take the
two maps, measure the land they agree on (burned in both), and divide by
the total land either map marks as burned. Identical maps score 1.0; maps
that never touch score 0.0. For intuition: two equally-sized maps that
share two-thirds of their area score 0.5. This is the standard score in
published wildfire papers, so we can compare against other people's
models. (You will also see **Sørensen** in the raw output — a close cousin
of IoU that weighs overlap slightly more generously. It rises and falls
with IoU; if you understand IoU you can ignore it.)

One overlap number hides *which way* a prediction is wrong, so we also
track the two failure directions separately:

- **Miss rate** — of the land that really burned, what fraction did the
  model fail to predict? Misses are the dangerous direction: a miss is a
  neighborhood nobody warned.
- **False-alarm rate** — of the land the model predicted would burn, what
  fraction never actually did? False alarms erode trust and waste
  resources. The untuned model's false-alarm rate (section 4) is about 0.88:
  88% of what it paints as burned did not burn.

**Arrival-time error** — for land that both maps agree burned, how many
hours off was the model about *when* the fire got there? A model can draw
the right final map but be uselessly late or early at every point along
the way; this catches that.

## 3. The two dummy forecasters: our honesty floor

Scores mean nothing in a vacuum. Is 0.28 good? To answer that, every
single scoring run also scores two deliberately brainless "models" on the
same fire. They are built into the harness and cannot be switched off.

**Dummy #1 — "Persistence."** Predicts the fire never spreads at all: the
burn map stays frozen at the starting ignition. This is the floor of
floors. Any model scoring below persistence is actively destroying
information.

**Dummy #2 — "The Circle."** Draws a simple disc spreading evenly outward
from the ignition point — no wind, no terrain, no vegetation, no physics
of any kind. The one thing we let it cheat on: at each observation time we
tell it the *total area* that really burned, and it sizes its circle to
match exactly.

The Circle is the test that matters. Because its total area is always
perfectly right, the only way to beat it is to know *where* the fire went,
not just *how much* burned. All of the model's physics — wind response,
slope, fuel types — exists precisely to answer "where." **If the model
cannot beat the Circle, its physics is currently adding nothing over a
child's crayon guess.** That is a harsh bar, and it is exactly the bar an
honest evaluation needs.

## 4. The starting scorecard (uncalibrated, August 2026)

These are the out-of-the-box results, before any tuning — textbook
parameter values taken straight from the research literature.

One picture of the core problem before any numbers. Same fire, same final
day, three predictions:

![Three maps of the Bear 2020 fire side by side: the real burn is a small
compact shape of 51 square km; the model's prediction covers the entire
map, 402 square km; the Circle baseline is a plain disc of the correct
size.](figures/bear_triptych.png)

*The real Bear 2020 fire (left) burned 51 km². The model (middle) burned
essentially everything on the map — 402 km², stopped only by rivers and
roads. The Circle (right) knows no physics at all, but because its size is
forced to match reality it overlaps the real fire far better than the
model does. This is what "loses to the Circle" looks like.*

Full scorecard — higher is better; best score per fire in bold:

| Fire | Model | Persistence | The Circle | Verdict |
|---|---|---|---|---|
| Bear 2020 | 0.12 | 0.04 | **0.52** | loses to the Circle |
| Brattain 2020 | 0.20 | 0.01 | **0.44** | loses to the Circle |
| Buck 2017 | 0.14 | 0.14 | **0.62** | ties persistence — worst result |
| Chimney 2016 | **0.28** | 0.05 | 0.26 | **beats the Circle** |
| Ferguson 2018 | 0.29 | 0.00 | **0.36** | loses to the Circle |
| Pier 2017 | 0.22 | 0.14 | **0.54** | loses to the Circle |

How to read a row: on Bear 2020, the model's map overlapped the real burn
with a score of 0.12, while the brainless Circle scored 0.52 — the model's
physics made its prediction four times *worse* than guessing a circle.
The same table as a picture:

![Horizontal bar chart of final overlap scores for all six fires. The grey
Circle bar is longer than the orange model bar on every fire except
Chimney 2016.](figures/final_scores.png)

And here is *where* the predictions go wrong, fire by fire. Dark cells are
land the model got right; orange is land the model burned that reality did
not (false alarms); blue is land that really burned but the model missed:

![Six maps, one per fire. In every map a dark correct region sits in the
middle of a much larger orange false-alarm region covering most of the
map. Blue missed areas are small fringes.](figures/agreement_maps.png)

*Two honest observations from these maps. The bad news: the sea of orange
is the over-burning — the model paints most of each map as burned. The
good news: the dark core shows the model does capture the real fire's
shape and location; the real burn is almost entirely inside the
prediction (very little blue). The model's problem today is knowing where
to* ***stop****, not where to start. Note Buck 2017's real perimeter has
straight edges — those are firefighter containment lines, physics the
model doesn't have (§5). Maps show one representative run (seed 0);
table scores are 3-run averages.*

## 5. What was wrong with the model at the start

**Shortcoming 1 — it burns far too much.** With textbook settings, the
model predicted roughly 400 km² burned on Bear 2020; the real fire burned
about 50 km². Eight times too much. This single problem drives most of the
bad scores: the 88% false-alarm rate *is* the over-burning. The textbook
values were tuned decades ago for a different setup, so this was expected
— it is why the test plan's first action item is calibration (tuning the
knobs on four fires, then verifying on two fires the tuning never saw).

![Six line charts, one per fire, of burned area versus time. On every
fire the orange model curve climbs far above the dashed reality curve
and keeps climbing after reality flattens out.](figures/area_curves.png)

*Watch the shape, not just the gap. Real fires (dashed) grow and then
flatten out — they run into damp fuel, cooler weather, and firefighters.
The model (orange) never flattens on its own; it climbs until it runs out
of land. On some fires (Ferguson, Brattain) reality actually spreads*
***faster*** *than the model early on, then the model blows past it — so
the model is both too slow at the start and unstoppable at the end. A
single speed knob cannot fix both directions at once; that is a shape
problem, not a tuning problem.*

**Shortcoming 2 — it sits on a knife edge.** Fire spread models of this
family have a known trap: below a threshold the simulated fire fizzles
out, above it the fire consumes everything reachable, and reality lives in
a narrow band between. We swept the main spread knob (`p0`, the base
chance that fire jumps to a neighboring cell) across its range on Bear
2020:

![Line chart of final burned area versus the p0 setting, on a log scale.
The curve is nearly flat and low up to 0.12, jumps almost vertically
between 0.12 and 0.20 — crossing the dashed reality line at about
0.15 — then flattens high.](figures/knife_edge.png)

*Between 0.12 and 0.20 — a small nudge of the knob — the burned area
jumps 35-fold, from "fizzled" (6 km²) to "exploded" (192 km²). Reality
sits on the cliff face. Small parameter changes swing results wildly,
which means calibration is genuinely hard, not a formality. This
sensitivity is itself a documented finding about this class of model.*

The sweep also produced a sharper finding: at p0 = 0.15 the model burns
almost exactly the right *amount* (45 km² vs the real 51 km²) — but its
overlap score is still only 0.12, far below the Circle's 0.52. **Even
with its size fixed, the model puts the burn in the wrong places on this
fire.** So calibration alone will not close the gap to the Circle;
better physics (below) has to carry some of the load. Knowing that
before the calibration campaign starts is exactly what these baselines
are for.

**Shortcoming 3 — missing real-world physics.** The model currently does
not know about: **fuel moisture** (a damp forest spreads slowly no matter
the wind — likely why slow, long fires like Buck score worst, with the
model 186 hours off on arrival times); **firefighters** (real fires stall
at containment lines crews build — the model has no concept of
suppression, so late in a fire it keeps spreading where the real fire was
stopped); **local wind** (we feed one average wind for the whole map,
but canyons channel and redirect wind); and **ember spotting** (embers
igniting new fires far ahead of the front — the code supports it but it is
untuned and off). These are not oversights; they are deliberately staged
future work, and the tests are designed to measure how much each one hurts
before we build it.

**The bright spot — wind direction is real signal.** The one fire the
model beats the Circle on, Chimney 2016, was the fastest, most
wind-driven fire in the set. When a fire's shape is dictated by strong
wind, knowing the wind direction beats knowing nothing — evidence the
model's wind physics contributes something even before tuning.

## 5a. The September 1 wind audit

Two more things we now know, in plain words. Details and numbers are in
[experiments/](experiments/README.md) Round 2.

**The wind arrow points the right way — but the wind we feed in is tiny
and sometimes wrong.** Someone testing the app expected "wind 0°" to mean
a north wind (weather-report style: the direction the wind comes *from*).
The model instead uses the direction the wind blows *toward*, with 0°
pointing right (east) on the grid. That second convention turned out to
be one we had made up, so we dropped it. The model now speaks
weather-report everywhere: you give it where the wind comes *from*
(0° north, 90° east), the same number a forecast or a weather station
prints, and it turns that into grid directions internally. Old files
that still use the made-up angle are refused with a clear error rather
than quietly read wrong. We checked the whole chain — the code, the file
converter, and whether the maps are stored north-up — and all three agree.

The real problem is upstream. The weather data we feed in (ERA5, one
average wind per day over the whole map) reports 0.1–3 m/s, a gentle
breeze that barely nudges the model: rotating that wind by 90°, 180°, or
switching it off changes the scores by less than the dice noise. And on
Chimney 2016 the newspapers describe hard easterly gusts driving the
fire west on the days it ran, while the daily average says a light wind
from the south-west. When we artificially strengthened the wind and
turned it to match the news, Chimney's score jumped from 0.30 to 0.57 —
the best any run has scored, and well above the Circle. So the wind
physics can work; it is being starved of a usable wind input. Even a
"cheating" run that borrows the real fire's growth direction each day
only helps one fire, because of the next point.

**The model has a speed limit, and real fires break it most days that
matter.** Fire can only jump one cell (30 m) per tick, and we run 50
ticks per day, so nothing can move faster than 1.5 km/day. Measured from
the satellite maps, real fronts advanced 2–7 km on their big days, and on
Chimney, Brattain, and Ferguson 80–98% of all burned land arrived on days
that broke the limit. A fire capped at walking pace cannot form a long,
wind-stretched shape: Brattain's real burn is 2.7× longer than wide, the
model's is a near-perfect disc.

We then tried the obvious fix — more ticks per day, up to 400 — and it
did **nothing** (every fire moved by less than 0.03). The reason is
worth understanding: in this model, the speed of the fire and the total
amount it burns are the same knob. Turn it up and the fire is faster
*every* day, so it also burns far too much. Real fires have a few
racing days and many stalled days. The model needs something that
changes day to day — weather — not a finer clock. The one such input we
have (a daily temperature proxy) is already worth +0.06 on Buck 2017
and never hurts; stronger day-to-day drivers (hourly wind, humidity)
are the next thing to build.

## 5b. September 2: real weather, and a way to stop

**Real weather is now an input — but the nearest weather station is not
on the fire.** We can pull hourly wind, temperature and humidity from
the closest airport (NOAA's public archive, no account needed). Used as
a drop-in for the wind, it scored the same or a little worse: the
airports are 40–70 km away in valleys, and the fire is on a ridge.
Getting the wind right needs a fire-weather station or a wind model that
knows the terrain.

**Making the fire slow down at night does not stop it.** We tried the
textbook trick — damp the spread when the air is humid, as operational
simulators do. The fire either fizzled or, once we turned it back up,
burned everything again. The reason is simple: a pause is not a stop.
Whatever the fire can reach on a dry afternoon, it reaches eventually.

**Making the fire slowly lose strength does stop it — and it is the
biggest improvement yet.** Multiply the spread chance by a factor that
shrinks day after day (a stand-in for firefighters gaining ground) and
the model finally burns about the right *amount*: overlap scores jump
by 0.07–0.14 on three of the four tuning fires and, more importantly, on
Pier, a fire we never tuned on. Two honest caveats. It is a fitted knob,
not physics — it says when the fire stops, not where — so the Circle
still wins on five of six fires, by half the old margin. And it can only
fix a fire that burns too much; on Ferguson, which the model already
under-burns, it does nothing. The next step is to replace the knob with
real containment records from the incident reports.

**Later the same day, four more things.** Keeping the day/night humidity
physics *and* the slow weakening together costs nothing and slightly
improves the final map, so both stay. Measuring the model's own speed
showed that wind barely changes it (5–10 %, where a real fire speeds up
two to three times), so "one tick" is not yet a fixed length of time on
windy days — a clock driven by spread rate is the fix to build. Letting
a simulated crew paint fire line along the fire's own edge during the run
works mechanically but, done naively, either does nothing or strangles
the fire on day two; it needs ramping resources and line that can fail.
And an evolutionary search run separately on each tuning fire agreed on
the same three settings (a 3-day weakening, a long burn duration, the
airport wind turned down); the median of those settings lifted the
never-tuned Pier fire from 0.32 to 0.51. The fast Chimney fire wants the
opposite — no weakening, short burn — and Ferguson, which the model
cannot keep up with, is unmoved by any of it.

**And the three follow-ups, all negative but instructive.** We fetched
the real daily "percent contained" numbers the fire crews reported
(NIFC's ICS-209 archive, now stored with every fire) and used them
instead of our invented slow-down. They did far worse: crews report
0–13 % containment in the first four days, so the real record does
nothing while the model runs away, whereas our knob had already halved
the spread by day four. Lesson: the knob is not "firefighters"; it is
something that slows these fires in their first days that the model does
not know about. A clock that runs faster in windy hours changed nothing
the daily satellite maps can see, and running it faster overall just
burned more (the wind in this model widens the fire rather than
stretching it). And the smarter fire-line crew still either strangled
the fire or was ignored. Three doors closed, which is what a log is for.

## 5c. September 4: many runs at once, and a fire that learns as it burns

Two changes in how we *use* the model, not in the model itself.

**Ask thirty-two runs, not one.** Draw thirty-two parameter sets from a
wide range — no tuning to any fire — run them all, and colour each cell
by the share of runs in which it burned. Where more than half the runs
agree, call it "burned". That map alone ties the hand-tuned single runs
of Round 1 on four of six fires and is much better *calibrated*: when it
says 30 % it is right about 30 % of the time, where a single map can only
say yes or no.

**Then let the runs learn from yesterday.** Each day, compare every run
with the perimeter actually observed, keep the ones that match, give
their settings a small random nudge, add a few fresh ones so the crowd
never becomes a clone, and let them keep burning from where they are.
Tomorrow's map is scored *before* tomorrow's observation is used, so this
is a real forecast, the way a fire camp would use last night's perimeter.
Result: forecasts improve by 0.05–0.21 on every fire, including the two
we never tuned on; Ferguson, which nothing else had touched, goes from
0.13 to 0.34; and on Bear the learning crowd beats the Circle on days
two to four. The gap to the Circle is now 0.03–0.07 on five fires, from
0.13–0.32 at the start. What remains is the late-fire stall (the model
still cannot stop *in place*) and the fast-fire speed problem.

**Later that day: three more doors.** We read how the professionals make
simulated fires stop, and replaced our invented "fire gets tired" knob
with their rule: each day a fire that grew slowly yesterday has a good
chance of being caught today, a fast one almost none. Learned from the
perimeters like everything else, it does the old knob's job as well or
better on all six fires — so the invented knob can go. We also built a
proper terrain wind (air squeezed over ridges speeds up, valleys steer
it) and found it changes nothing yet: the model's spread speed barely
listens to wind at all, which is the next thing to fix before any wind
work can pay off. And retardant painted as "this fuel is 50× harder to
light" behaved exactly like the fences before it: either strangled the
fire or was ignored. The paint is right; the crew's judgement about
where to put it is what we have not modelled.

## 5d. September 5: checking the machinery itself

Two more things, in plain words. Details in
[experiments/](experiments/README.md) E31 and Round 5, and every term in
[experiments/GLOSSARY.md](experiments/GLOSSARY.md).

**The numbers came back.** The code that runs the crowd of simulations
was rewritten so any model can use it, not just the fire. Before trusting
it we re-ran the recorded runs through the new code. They came back
within about a hundredth, which is the size of the dice noise. One
earlier claim did not survive: the new stopping rule (a fire is caught
with a chance that depends on how fast it grew yesterday) had looked a
little better than the old fixed slow-down on one fire. Re-run, the two
are a tie everywhere. We keep the new rule because it is a published
mechanism that costs nothing, not because it scores higher.

**Then we tested the methods, not the fire.** Six questions:

- *How much is luck?* Run the same setup with five different dice and
  the scores differ by 0.01–0.02 on five fires and 0.04 on Buck. Anything
  smaller than that is a tie, and every claim in this round is judged
  against it.
- *How many runs?* 32 is enough for the yes/no map. Eight is far too
  few. More than 32 only sharpens the probabilities.
- *Do the learning knobs matter?* Within a factor of two, no. What moves
  the score is whether the whole crowd has given up (every run stopped)
  while the real fire is still growing. That happened on one seed in
  thirty and cost it 0.1. A one-line fix (newcomers start fresh rather
  than already stopped) repairs it. It is kept as an option, because it
  slightly hurts fires that really have stopped.
- *Wide or narrow starting ranges?* Wide. A narrow range built from what
  earlier runs had learned locked Bear out of its own answer, and the
  crowd can never leave a range it was never given.
- *Learn day by day, or fit the first three days and extrapolate?* Learn
  day by day, on every fire, by 0.03–0.10. A three-day fit reproduces the
  early growth by pushing knobs to their extremes, then forecasts badly.
- *What shapes can the fire model make at all?* We mapped every size and
  shape it can produce with any knob setting. Small fires can be any
  shape; big fires are always round. Brattain, Ferguson and Pier are big
  and long, so no tuning will ever draw them. That is now the target for
  the next model change: after it, those three fires must fall inside
  the map.

## 5e. September 11-12: nulls, state correction, and a kernel that tells time

Details in [experiments/](experiments/README.md) E41–E43, E30a, E30, E30b
and Round 6, and every term in
[experiments/GLOSSARY.md](experiments/GLOSSARY.md).

**Does the wind tell the model which way to grow, or just how stretched to
be?** We built a third dumb forecaster next to the round disc from before:
an oval stretched along the day's wind. On two of the six fires it beat
the round disc by a wide margin — evidence, it looked like, that wind
carries real information about shape. But an oval has two things baked
into it at once: which end is the front (the *sign* — "this side is
downwind"), and how much longer the front end grows than the back (the
*stretch*). We built a second oval that keeps the same wind but removes
the sign — both ends grow at the same rate, only the middle bulges — and
almost all of the win disappeared. So the finding is narrower than it
first looked: wind tells the model *which way* a fire is likely to run,
but at these gentle wind speeds it says almost nothing about *how much
longer* than wide the fire should be. That matters because it tells us
what to fix next: get the direction right, don't just make the model more
stretchy in general.

**Giving the model yesterday's real map helps a lot — but "a lot" is a low
bar here.** We tried rebuilding part of the model's population every day
from the satellite's actual picture of the fire so far, instead of only
letting it guess from physics. Every one of the six fires' scores went up
by more than the round's noise floor — a real, repeatable gain. But then
we checked it against the honest competition: a person who does nothing
but reread yesterday's map and guess "probably about the same today."
That trivial guess still beat our corrected model by a wide margin on
every fire, because a fire that is still growing but has already burned a
lot of area makes "unchanged since yesterday" an extremely strong guess
almost by arithmetic alone. Correcting the *whole* population instead of
part of it closed some of that gap but not most of it. The honest
conclusion: this correction genuinely helps the model, but it is not yet
good enough to call a forecasting product, and every future write-up of
it has to be compared against the "reread yesterday's map" guess, not
against our own earlier, uncorrected model.

**Does letting embers jump ahead of the fire change what shapes the model
can draw?** Round 5 found the model can only draw long, stretched fires
while they are small — once a fire gets big, this model always rounds it
off. We tried switching on ember-jump ("spotting") to see if that limit
moves. On one fire (Ferguson) it clearly does: the model can now draw a
fire as stretched as the real one, and we double-checked this was one
real connected fire shape and not just a scatter of separate embers
counted as if they were stretch. On a second fire (Pier) the same trick
barely works — only 6 of 15 repeated tries actually produce a
stretched-enough shape, so call that one "maybe." On the third fire
(Brattain), nothing changes; that fire is still simply too long and thin
for anything we have tried.

**We built a kernel meant to fix the wind-shape problem directly — and
it made real fires worse, not better, until we changed one more thing.**
Rather than only nudging the odds of catching fire, the new kernel tracks
*when* each cell would catch, the way a wave spreads outward at a set
speed — a much more natural way to let wind pull a fire's shape long and
thin. On a clean test grid (no real terrain, no real fire, just squares
of open ground) this new kernel does exactly what a well-known formula
for real fire shapes predicts, once we found and fixed two mistakes: a
math bug that had doubled how expensive a diagonal step was compared to
a straight one, and a wrong target formula for a different setting that
we had been checking the model against for weeks. Both mistakes are
written up plainly in the experiment files, not hidden. But when we
pointed this newly-fixed kernel at the six real fires, it did worse than
the model we already had — because the same knob ("how fast can a cell
catch fire") means a different thing under the new rule than under the
old one, and we had not yet re-tuned it. A quick follow-up test, using a
faster clock and letting each simulated fire learn its own small
correction to the day's wind direction, recovered the lost ground on one
trial run — a promising sign, not yet a proven fix, since it is only one
run instead of the usual five.

**What is left.** The wind-direction fix above needs the full, five-run
test before we trust it. Two cheap follow-up checks would tell us whether
that fix works because each simulated fire is *learning* the right
direction, or simply because giving many simulated fires slightly
different directions to try is enough by itself. The ember-jump trick and
the new time-based kernel have never been tried together, so we don't yet
know if they help the same problem twice or two different problems.
Nothing here should be read as fixed for production use yet — every new
option above ships turned off by default until it has been proven on
enough independent runs.

## 5f. September 23-25: the promotion test, and why it didn't pass

Details in [experiments/](experiments/README.md) E48, E44, E45, E46, E49
and [round-7.md](experiments/round-7.md), and every term in
[experiments/GLOSSARY.md](experiments/GLOSSARY.md).

**Round 6 left one big trial run on the table: does the wind-fixing kernel
and its learned direction gene actually deserve to replace the model we
already trust?** We had one lucky-looking single trial (one random seed)
where it beat the old model on every one of the six fires. This round ran
it properly — five trials each, the way every other promoted change in
this project has been checked — and set a hard rule in advance: if the
new configuration loses to the old one by more than a small margin on
*any* fire, it does not get promoted, no matter how well it does
elsewhere. It lost on one fire, Pier, by more than four times that
margin, measured the way the rule itself measures it (against how much
that fire's old-model runs normally wiggle from one random seed to the
next). Measured a different way instead — against how much *both*
configurations' own five runs wiggle, not just the old model's — Pier's
loss looks a good deal less dramatic, roughly the same size as the best
gain the new configuration won on a different fire. That does not change
the outcome: the rule was written, and agreed to, before the run, in the
first way of measuring it, and a second, separate check (below) also
came back "no" on its own. Three fires it clearly won on average, but the
rule was written to catch exactly this shape of result — a good-looking
average that hides a fire it makes worse — and it did its job. **The new
configuration is not promoted. The model we already had remains the
recommendation.**

**We also asked why the new configuration's gene helps, and it turns out
there isn't one answer.** We ran two separate tests, each designed to
pin down whether the learned per-member wind-direction gene works because
each simulated fire converges on the *one correct* bearing, or because
having many simulated fires all guessing *different* bearings is what
actually helps (the ensemble spreads its bets and something usually
lands close). One fire's own result argued for "one correct value";
another fire's result, from the very same test, argued for "spread
matters more than any single value." Both readings are real, and they
contradict each other. A second test asked a related question with real
weather-station readings standing in for the (coarser) reanalysis wind
data the model normally uses: on one fire, just swapping in the
better-measured wind alone did all the work and the gene added nothing;
on a different fire, the better-measured wind alone made things *worse*,
and only the learned gene fixed it. Two independent tests, two different
questions, and both came back "it depends which fire you ask" rather
than one tidy explanation. That is itself useful to know — a change we
cannot explain in one sentence is not a change we should make the
default, which is exactly what our own rule (above) said before either
test ran.

**A closer look afterward turned up a third possible story the
pre-written test did not consider, though it does not settle the
question either.** On five of the six fires, simply switching the gene's
*learning* off (freezing each simulated fire's guess at whatever it
started with) did about as well as leaving learning on — it only lost
clearly on one fire, Buck. Meanwhile, the version that kept learning on
but narrowed how far each fire's guess was allowed to range lost badly on
exactly the fire (Chimney) where the full version's own best learned
answer needed more room than that narrow range gave it. Read together,
this suggests the gene may be doing most of its work just by giving each
simulated fire a wide starting range of guesses to pick from, not by
learning anything through mutation — mutation only clearly mattered on
one of the six fires. This is a candidate explanation offered after the
fact, not a tested one: nobody ran the one experiment that would check it
directly (varying only how wide the range is, with learning left on at
its normal strength throughout).

**One more honesty check, using the dumbest possible forecasters as a
floor.** Compared against a plain expanding circle and a wind-shaped
oval — two deliberately unintelligent stand-ins used throughout this
project as a sanity floor — the picture is thinner than the headline
numbers alone suggest. The new configuration only beats the plain circle
on two of the six fires (barely, on one of them), and only beats the oval
on one. The model we already recommend does no better against the
circle, beating it on only one of the six fires. That is not a new
problem this round created, but it is worth keeping in mind before
reading any of this round's numbers as a decisive win: the circle and
oval are already strong, cheap competitors on several of these fires.

**A smaller worry from Round 6 turned out to be nothing.** One fire's
"percentage of the simulated fire under control" number had looked
unexpectedly low under the faster clock the new configuration uses,
which raised a fair question: is the part of the model that decides
"this fire is contained now" somehow not keeping pace with the faster
clock? We checked every quantity that logic depends on, and all of them
correctly speed up or slow down with the clock the way they should. We
even tried three very different settings for the one fixed number in
that logic (how small a day's growth has to get before it's treated as
"basically stopped") and got the *exact same result* every time — the
real fires never grow slowly enough for that number to matter at all. And
once we ran the low-looking fire five times instead of one, its average
matched the old model almost exactly; the one low run had just been an
unlucky roll of the dice, not a sign of a broken clock.

**What is left.** Because the promotion test failed, a planned sixth
experiment — adding one more piece, embers jumping ahead of the main
fire and starting new spot fires (already separately promising on its
own), on top of this round's full new configuration — was skipped by our
own pre-written rule: there was no point adding another piece to a
configuration we had just decided not to use. Two
follow-up checks are worth doing regardless of promotion: one fire's
"better-measured wind alone helped enormously" result turned out to be
partly explained by a subtle mismatch in how the two wind data sources
average speed over an area versus at a single point, so that result needs
a cleaner follow-up test before it is trusted at full strength; and a
second fire lost ground under the better-measured wind for reasons we
still don't understand. Nothing about the model we recommend for real use
changed this round — every option this round tested stays off by
default, the same rule Round 6 followed.

## 5g. November 17: the inputs came from after the fires, and a harder score

Details in [experiments/](experiments/README.md) E50, E51, E52, E53, E54,
E55, E56, E57, E58, E59, E60 and [round-8.md](experiments/round-8.md), and every term in [experiments/GLOSSARY.md](experiments/GLOSSARY.md).

**We went looking for a handicap and found a leak.** The model cannot
burn rock, water or roads, while the Circle grows straight through them.
We suspected that was costing the model its comparison. It is not: on
five fires almost none of the real burn sits on such ground, and a
Circle forced to respect the same barriers scores about the same as the
plain one. Brattain is the exception. An eighth of its mapped burn is
bare rock the satellite map paints over, and there the model ties the
barrier-respecting Circle (E50).

Checking the fuel map for that test turned up something worse. The
dataset's vegetation and fuel layers are from 2022. The fires are from
2016 to 2020. The mapping agency re-labels fuel inside burn scars, so
the map the model reads already has each fire's outline drawn into it:
on Ferguson, one fuel type covers 15 % of the ground just inside the
final fire edge and 47 % just outside. Any model fed these layers is
being shown part of the answer. That includes the published models
trained on this dataset.

**What the leak was worth to us: almost nothing.** We ran the
recommended model three ways. With the 2022 map. With every fuel type
given the same value, so the map has no pattern (E51). With the same
agency's 2016 map, made before five of the six fires (E52). All three
score the same on five fires. On Pier the 2022 map was worth 0.016, and
that gain disappears on the pre-fire map, so it was the scar. The plain
reading: our six fuel types with guessed multipliers never told the
model where fire goes, with or without the leak. From here on we use the
2016 map. Chimney burned in 2016 and has no clean earlier map, so its
fuel results count toward nothing.

**A harder score.** The overlap score we have used counts all land
burned so far. After the first few days most of that is old fire, so a
forecast that just keeps yesterday's map scores about 0.9 while
predicting nothing. We added scores that count only the land that burned
during each day, with a 375 m allowance because the satellite map is no
sharper than that (E53).

On that score the recommended model overlaps 1-8 % of each day's new
fire. A plain ring drawn around yesterday's real perimeter, sized to
today's true area, overlaps 17-28 %. Giving the model yesterday's real
perimeter as well lifts it on three fires and does nothing on the other
three, and it stays below the ring on all six. The ring is told how much
the fire grows and the model is not, so part of that gap could be size
and part shape. The next experiment separates the two.

**Size or shape? Shape.** We gave the model the same help the Circle
gets: each day its forecast was trimmed or padded to the fire's true
size, keeping the cells it was most sure of (E54). Its score barely
moved, and it stayed below the Circle on all five fires where it was
already below. Knowing how much will burn does not help the model,
because it puts the fire in the wrong places. No amount of work on when
the fire speeds up or stops can fix that.

**Which ingredient is at fault?** We then built the Circle up one
ingredient at a time, using the model's own numbers: first make it go
around rock and water, then add slope, or fuel, or wind, each alone.
Three things came out.

- *Slope makes it worse.* The model lets fire run uphill ten times
  faster than on flat ground and downhill ten times slower. Real fires
  over a whole day also creep downhill and sideways. With the model's
  slope rule the shape is worse on three fires and better on none.
- *Wind is right on some fires and wrong on others.* On Ferguson a
  wind-stretched shape with no fire model at all scores 0.50, far above
  both the Circle (0.37) and our model (0.33). On Bear and Chimney the
  same wind data makes the shape worse. One wind reading a day for a
  whole fire is sometimes pointing the wrong way.
- *All ingredients together are worse than the best one alone, on
  every fire.* The model multiplies three partly-wrong factors, and the
  errors compound.

And the test that matters most for forecasting: starting from
yesterday's real fire edge, none of these ingredients places today's
new fire better than a plain ring, apart from slope on one fire.

**Would textbook fire physics do better?** The standard way to say how
fast fire moves through a given fuel, up a given slope, in a given wind
is a 1972 formula by Rothermel that every operational US fire tool
uses. We built it, checked it against the Forest Service's own test
numbers, and put it through the same one-ingredient test with all 40
standard fuel types (E55). It does not pass either: starting from
yesterday's real fire edge, it places today's new fire no better than a
plain ring. It helps on one fire where wind drove the spread, and hurts
on one where the fire ran through tree crowns, which a ground-fire
formula cannot see. Its biggest gain by far is on Chimney, the one fire
whose fuel map was made after it burned — a clear measure of how much a
post-fire map gives away. So we have not built the formula into the
model. The two things it most obviously lacked were better weather
(one wind reading a day is coarse) and crown fire.

**Was the wind simply too coarse?** This had been the leading suspect
since the second round: our wind was one number per day from a global
weather record, usually under two metres a second, because a day's
average cancels the afternoon wind against the night wind. So we
fetched the US weather service's own hour-by-hour analysis on a 3 km
grid for every hour of all six fires, plus fuel dryness, and reran the
one-ingredient test with the fire grown hour by hour (E56). The hourly
wind is indeed several times stronger than the daily figure. It does
not help. Starting from yesterday's real fire edge, no version (hourly
wind, gusts, hourly fuel dryness, a separate wind for every part of
the map) places today's new fire better than a plain ring on more than
one fire of five, and that one fire scores just as well with no weather
at all. Reading the wind hour by hour instead of as a daily average
changes the score by a hundredth. On Pier, the crown-fire case, more
detailed weather makes the ground-fire formula worse. One fire, Ferguson,
does look wind-driven over its whole life, but what helps there is a
small steady push in one direction for weeks, and the hour-by-hour wind
washes that out. So wind stays out of the model, and "the weather input
was too crude" is no longer an available explanation.

**What does say where the fire goes: where it went yesterday.** Every
ingredient above was tested by letting the whole of yesterday's fire
edge spread. But most of a big fire's edge is dead: burned out, held by
crews, or up against rock. So we tried the simplest ingredient left,
one that needs no map and no weather: start the ring only from the
part of the edge that moved yesterday (E57). It beats the plain ring on
every fire, by a wide margin, the first ingredient to pass the test. A
direct count shows why. Between 81 % and 100 % of each day's new fire
is next to what burned the day before. The same count shows that at a
one-day scale these fires mostly did not travel downwind: only
Ferguson's growth followed the day's wind, and on three fires growth
ran against or across it more often than with it. That is why every
wind test read like a coin flip.

**A mistake of ours, found by the next experiment.** We then tried to
put this into the model, and the test (E58) came back with its two
versions identical to the last digit, which cannot happen if the change
does anything. It did nothing, because of something we had wrong about
our own code. We had been describing one setting as "restart the model
from yesterday's real fire map". It never did that. It drew yesterday's
real fire on top of whatever the model had already burned, and kept all
of the model's earlier mistakes outside the real fire. It also put the
fire out wherever the model had been right about the edge. A comment in
the code said otherwise and we believed it without checking. So two
earlier statements in this document's sources were wrong: that the
model "cannot place new fire even when started from yesterday's
perimeter" (it was never started from it), and that it "sets the whole
edge burning" when restarted. The scores themselves are unchanged.

**The model, restarted properly, places new fire.** With a real restart
built, we ran the experiment the last one was meant to be (E59). Each
day every copy of the model is wiped back to the blank map, yesterday's
real fire is drawn in, and only the part of its edge that moved since
the day before is set alight. The model then forecasts one day. Scored
on new fire within 375 m, it reaches 0.64–0.78, against 0.13–0.48 for
the old setting. That is better than a plain ring around yesterday's
fire on five fires of six, even though the ring is told how much fire
there will be and the model has to work that out (it gets the whole
burned area within about 5–13 %; the day's growth, we found next, is
much further off). This is the first time the model has
beaten a like-for-like dummy forecaster at saying where fire goes.

Two cautions. First, it does not yet beat the smarter ring from E57,
the one started from yesterday's new fire: the model is at 85–99 % of
it. Told the day's area as the ring is, the model draws about the same
new fire as that ring on five fires and a worse one on Bear. So the
model is now as good as the simplest use of the same information, not
better: its own rules about fuel and slope add nothing yet. Second, the cumulative score that earlier
rounds used still says "no change since yesterday" wins, as it always
will; the result is on the new-fire scores. The setting that lights
the whole edge instead of the moving part does badly, which is what the
plain ring's weakness predicts.

**Slope, wind and fire physics, asked again from the right place.** The
earlier one-ingredient tests had all started from the whole edge, which
we now know is wrong. So each was rerun starting only from the moving
part (E60). The verdict did not change: none improves on a plain ring
started from the moving edge, on any fire with a trustworthy fuel map.
One earlier hopeful sign went away: on Buck the physics had seemed to
help, but it turns out it was only keeping fire off the dead flank by
coincidence. Slope does help a little on two fires and hurts on a
third, so no single slope rule is right for all. Wind helps nowhere at
a one-day scale, not even on the fire whose growth points downwind.
The plain conclusion: at one day and 375 m, knowing which part of the
fire is alive is nearly everything these inputs can tell you.

**Two and three days ahead.** A forecast is more useful the longer it
holds, so each one-day forecast was also read two and three days after
it was made, with no new map in between (E61). Three things came out.
First, the model's lead over the plain ring shrinks every day and is
gone by the third; on Bear the model was behind the plain ring even at
one day, which a stricter reading of the earlier result would have
caught. Second, the ring started from the moving edge barely weakens
over three days. In the real fires, between 79 and 100 % of three
days' growth lies closer to the part of the edge that was moving than
to the rest: once a flank goes out it stays out, at least for days.
Third, the model's biggest error is the amount of fire. On three fires
it burns two to three and a half times what really burned, and day by
day it is off by a factor of two to five, too much on quiet days and
too little on big ones. The one-line guess "today's growth will be the
same as yesterday's" is closer on every fire. An earlier sentence in
this section said the model got the day's growth within 5–13 %; that
figure was the fire's whole area, not the day's growth, and has been
corrected. Given the right amount, the model's shapes are about as
good as the moving-edge ring's, a little better on two fires and worse
on two.

**What this changes.** The old headline ("the model beats the Circle on
one fire of six") undersold the problem. The honest summary is that the
model has not yet shown it knows where new fire goes. The work moved
to the inputs that should say where: slope, real spread rates per fuel
type, and wind at finer scale. All three failed the test. What passed
is what the fire itself did yesterday: which part of its edge was still
moving. And when we scored our model the way the two published papers
on these fires score theirs (E62: learn from the first ten days, then
average the overlap of everything burned over twenty days), ours came
out below the neural-network model on all six fires when run as theirs
runs, and level with the other. The more useful finding is that a
forecaster with no model at all, one that just repeats the last map it
was shown, scores above both papers' numbers and above ours. Neither
paper prints that row. So those published scores do not show that
either model can forecast, and nor do ours on that measure; it is why
we judge on new fire only. What is now plainly missing is a forecast of how much the fire
will grow, which no ring has needed so far because the rings are told.
Crown fire and spotting are untested. Each input has to pass
the
one-ingredient test first — beat the plain ring from yesterday's edge —
before it goes into the model. Every table from here on carries the new-fire scores,
and published results from other models beside ours.

## 5h. November 18-19: a forecaster with no model in it, and a clock that was wrong

Details in [experiments/](experiments/README.md) E63 to E75 and
[round-9.md](experiments/round-9.md), and every term in
[experiments/GLOSSARY.md](experiments/GLOSSARY.md).

**The fairest opponent yet has no model in it.** Round 8 ended with the
model behind a ring grown from the part of the fire's edge that moved
the day before. But that ring had been told how big the fire would be,
and the model had not. So we gave the ring its own guess: the fire will
grow tomorrow by as much as it grew yesterday. That is the whole
forecaster: start from the edge that moved, grow evenly, stop at
yesterday's amount. Scored one, two and three days ahead exactly as the
model is, it is within 0.03 of the model on four fires, clearly ahead
on Bear, and behind only on Chimney, the one fire whose fuel map was
drawn after it burned (E63). Thirty model runs a fire buy nothing this
rule of thumb does not give for free.

**Why they tie: the model burns too much, and the score mostly forgives
it.** The model burns 1.1 to 3.9 times the real growth. Our main score
gives credit for new fire within 375 m of real new fire, and most of
the extra is that close, so the model loses on precision what it gains
on reach. Scores that count every wrong cell do not forgive it: on the
overlap of everything burned so far, "the fire does nothing tomorrow"
beats the model on four fires. The model's amount turns out to follow
how much edge was lit, which is yesterday's growth, not the day. It is
a rule of thumb with a bias (E63).

**Fixing the amount does not rescue the shape.** We then took the
model's amount away and kept only its opinion of *which* cells burn
first, cutting its probability map at the ring's amount. If its spread
rule knew something about place, this is where it would show. It is
level with the ring on four fires and behind on Bear (E66).

**The fire's own history is used up.** Two natural improvements to the
ring both made it worse. Letting each stretch of edge keep yesterday's
speed (the head that ran two kilometres runs far again) costs up to
0.09: a run is an event, not a habit. Counting two days of moving edge
instead of one is worse on every fire: edge that sat still for a day
has mostly stopped for good (E64). What the ring still misses is depth.
The lit edge rarely goes out (eight or nine tenths of it has new fire
beside it next day), but between a quarter and two thirds of each day's
new fire lies more than 375 m beyond it, and an even ring cannot know
where the deep runs will be.

**Then the weather turned out to be on the wrong day.** Depth is what
wind should explain, and three experiments had said wind explains
nothing. A first try at predicting the amount of growth from weather
agreed with them: no relation, most signs backwards (E65). Looking for
better data on which part of the edge is burning, we put an
independent satellite product on our grids, one that keeps the real
time of every satellite pass. Its fire arrives a day and a half after
ours, cell after cell, on every fire. Our truth came as one map per
date, and we had stamped each at the start of that date. Each is really
the fire as seen in the small hours of the *next* night: 34 hours later
(E67). One of our fires is shown burning a day before it started.

Nothing that compares maps with maps is touched by this. Everything
that pairs a map with weather is. Since the first round, every wind
the model has been given, and every wind, humidity and fuel-moisture
value we tested, belonged to a day and a half before the growth it was
supposed to explain. Read 34 hours later, the same weather behaves: all
eight weather measures move the right way with growth (two of eight
before), and the link is strongest at exactly the lag the satellite
times give and gone a day either side (E67). It is still a weak guide
to *how much* a fire grows, too weak to beat "the same as yesterday" by
the margin we set.

So the verdicts on wind from Rounds 2 to 8 are open again, and a list
of which earlier conclusions stand and which do not is in
[the clock audit](experiments/70a-clock-audit-rounds-1-8.md): 58 stand,
40 were about wind or weather and were learned on the wrong day, 14
cannot be told from the documents.

**With the clock fixed, wind still does not say where.** This was the
test that could have overturned three earlier experiments, so we ran
it first: the same wind-stretched rings as before, with the weather of
the right day (E68). The scores move by three thousandths on average.
One fire, Brattain, gains a little. A direct count says why: on three
of the six fires a day's growth simply does not point down the wind
measured over the fire's surroundings, whichever day's wind is used.
In this terrain the wind at the fire is steered by canyons and ridges
that a three-kilometre weather grid averages away. So the earlier
verdict on wind and *place* stands, now for the right reason, while
the earlier verdict on weather and *amount* (E65) is replaced by a
weak but real link (E67).

**The satellite's hot pixels do not say where either.** The same
satellite product records where it saw active fire at each pass. We
tried starting the ring from the edge near those detections, and from
the moving edge trimmed to the part still hot. Both are clearly worse
than the plain moving edge (E70). At the pass that belongs to a map,
between a third and three quarters of the hot pixels sit on ground
that burned a day or more before: the satellite at 3 am sees what is
still burning out, not where the fire will go.

**Where this leaves the model.** Every form of the model we have, on
its own amount, on the true amount, on the ring's amount, is level
with or behind "the edge that moved, the same amount as yesterday" on
every fire with a clean fuel map. What that rule misses is the depth
of the day's run, and nothing we have tested predicts it: not the
fire's past, not the wind, not the satellite's heat. That is the
open problem, stated more narrowly than at any point before.

**The model's wrong wind was no handicap.** We reran the model with
each day's wind moved to the day it belongs to (E69). Its scores
changed by less than one hundredth. The model barely responds to this
wind at all, so its earlier comparisons with the rings stand.

**Nothing we hold says how deep each stretch of edge will run.** We
cut the lit edge into 300-metre stretches and asked what ranks them by
how far they run the next day: the slope ahead, the wind against the
stretch's facing, the fuel and tree cover ahead, how far that stretch
ran yesterday, where it sits on the fire (E71). The best single clue
is yesterday's own run, and it is weak. Slope ahead is at zero or the
wrong way round. A learned model on all eleven clues ranks the
stretches of a fire it has not seen barely better than chance.

**A hundred fires nobody had looked at.** Six fires are few, and every
choice above was made looking at them. The same satellite product
covers every large fire in the western US, so we drew a hundred by a
fixed rule and reran the no-model forecasters on them (E72). The main
finding holds in direction and shrinks: starting from the edge that
moved beats starting from the whole perimeter on 96 fires of 100 and
is never clearly worse, but the gain is about half what the six
showed, and it missed the two-thirds bar we had set by one fire. The
scores themselves are much lower than on the six. The six-fire numbers
are not what a ring forecaster achieves in general.

**With enough fires the weather signal is visible, and small.** Three
thousand fire-days instead of 140 (E73): every weather measure has the
sign physics says, on fires the fit never saw. It helps a little with
*whether* a fire grows tomorrow and not enough with *how much*.

**And the bar for a forecast turns out to be a number.** On those
hundred fires "the fire does nothing tomorrow" beats every ring on the
overlap of everything burned. We tried letting the weather fit switch
the ring's growth off on days the fire should stand still (E74). It
still lost, and so did a ring told the exact true growth. The reason
is arithmetic. When yesterday's map already overlaps tomorrow's by
95 %, adding new cells only raises the overlap if about half of them
are right. An even ring gets about four in ten right. So one day
ahead, no forecast of the amount can make a ring beat doing nothing;
only better placement can. That is the plainest statement yet of what
the model, or anything else, has to do: put more than half of its new
fire on ground that actually burns.

**Changing what a forecast is.** A map that says "burned" or "not
burned" for every cell has to commit, and is punished when it commits
wrongly. So we let the forecast say how likely each cell is to burn
instead, using nothing but a table counted from earlier fires: of all
cells 250 m outside an edge that moved, about three in ten burned by
the next night; at a kilometre, one in ten (E75). Scored fairly for
probabilities, that table beats "the fire does nothing" on 31 of 37
fires it had never seen. It is the first thing in this project to
beat doing nothing out of sample, and it is a lookup table. From here
on, a model's probability map has to beat that table to count as
knowing where fire goes.

**Fixing the clock in the files.** Since the clock error was found,
every run had to remember to read the weather 34 hours late, through
three separate switches. That is how mistakes come back, so the files
themselves were moved (E77): every time in the six fires' data is now
the real time the satellite saw the fire, and the program refuses the
old switches on the new files. No burned cell was touched; only the
labels saying *when*. To make sure the move changed nothing it should
not, the new files were run against results already on disk, and
they match to the last digit. The old files are kept, so any older
number can be re-made. The move also fixed one thing the switches
never reached: the airport weather-station record, so every
station-wind result so far used readings from a day and a half too
early. We also tried to confirm the 34 hours a second, independent
way, with a growth forecaster trained on the hundred fires, and
learned only that on these six fires that forecaster gets almost
nothing from weather, so it could not tell a right day from a wrong
one. The evidence for the 34 hours is still the comparison with the
satellite record. It is strong, and it is one kind of evidence.

**Does the weather help some days, or some fires? Neither.** That
last failure made us ask where the weather's small help comes from.
First guess (E78): it helps on the days when a fire's recent behaviour
leaves tomorrow open. It does not; the help is the same on days that
looked settled. Second guess, which we wrote down too early: it helps
particular fires, the ones that do not follow their own record. A
forecaster built on that idea, one that listens to the weather only
when the weather-aware forecast has been doing better on this fire so
far, did worse than simply always listening (E79). Looking again, the
"particular fires" pattern was partly an accident of how we measured
it: we had compared a score with a difference that contained the same
score, which manufactures a pattern out of noise. Measured properly it
is weak, and which forecast is ahead on a fire in its first half tells
you nothing about its second half. So the plain reading is the right
one: the day's weather improves a will-it-grow forecast by a small
amount, about the same everywhere, and there is no clever switch.

**Whose weather?** One more question settled what that small help is
made of (E80). All along we had handed the forecaster the weather of
the very day it was forecasting, which nobody has in advance. We
assumed yesterday's weather would do nearly as well, since weather
changes slowly. It does much worse than that: with yesterday's
weather somewhere between none and half of the help is left (two
samples of fires disagree on which), and with weather three days old
none. Most of the help comes from what is *new* about tomorrow: the
wind getting up, the air drying out. A plausible reason is that a
fire that has been burning for days has already shown, by how it
grew, what the weather has been like. So everything we have reported
with "the day's weather" is the most a forecaster could get from a
perfect weather forecast. How much survives a real one is the next
thing to measure.

**The lookup table, further out.** The table that beat "the fire does
nothing" one day ahead was counted again for two and three days ahead
(E83). On 44 fires it had never seen, it beats doing nothing on every
one at both, by about the same modest margin as at one day. A cell a
kilometre outside a moving edge burns by the next night one time in
twelve, within two nights one time in six, within three one time in
five. That is now the yardstick at all three leads: whatever a model
says about where fire will be, it has to say it better than a table
of distances.

**Where the missing skill is.** We then tried to improve the table
with more facts taken from the fire's own outline: how far each part
of the edge ran yesterday (E84), and how surrounded a spot already is
by burned ground (E85). Both look promising in the fires the table
was built from, and both add nothing on new fires. So we asked how
good a forecast *could* be if it were told things no forecaster
knows. Told exactly how much the fire will grow tomorrow, the table's
score goes from 0.14 to 0.20 (on a scale where doing nothing is 0 and
a perfect forecast is 1). Told also exactly how far out it will
reach, 0.28. Everything else, about seven tenths, comes down to one
question: *which side* of the fire will run. Nothing in the fire's
outline answers it. All our work on weather and on "how much" was
aimed at the small part; the large part is direction.

**What the model turns out to be good for.** With that yardstick we
finally put the fire model itself on the same footing as the lookup
table (E76). Its ensemble gives every spot a chance of burning; so
does the table. Taken at its word, the model is much worse than the
table. It is wildly over-sure: of the places it says are nine-in-ten
certain to burn by tomorrow, fewer than half do. But its map does put
places in the right *order*. So we let a table read the model's
number as well as the distance, learning from five fires what the
model's "nine in ten" really means and applying that to the sixth.
That combined forecast beat distance alone on all six fires, at one,
two and three days, with every random seed. The gain is small. It is
also the only thing in three months of work that says anything about
which side of a fire will run: among spots the same distance from the
edge, the ones the model favours burn about one and a half times as
often.

**And what does not help.** Two more attempts to find direction
without the model both failed on the hundred fires. A learning
program given every fact we could compute from the fire's outline did
worse than the plain table (E86). Given the ground as well (what
grows there, what cannot burn, how steep it is) it did worse still
(E87). So knowing what a spot is like does not tell you whether fire
reaches it. The model knows the same ground and does add something;
the difference is that it burns its way toward a spot through
everything in between. Whether that explanation holds needs the model
run on the hundred fires, which is now possible and is next.

**The model on fires it had never seen.** That run was made the same
day (E88): ninety-one fires, built from the satellite record, maps of
vegetation from before each fire, and daily wind. On the 44 held back
for testing, the table that also reads the model's number beat the
plain distance table on 35. So what we saw on six fires was real. It
was also small: about three percent better at one day, five percent
at two and three. A simpler stand-in for "what lies between", the
length of the shortest path that avoids ground that cannot burn,
gained even less (E89). And taken at its word, the model's own
forecast was worse than the lookup table on every single fire. Where
that leaves us: the simple table is the best forecast we have on
fires at large; the model knows a little that the table does not and
wastes it by being over-sure; and most of what decides which side of
a fire runs tomorrow is still not captured by anything we have tried.
It may be that the satellite outlines we score against, smoothed over
about a kilometre, cannot show it. That is the next thing to measure.

**Two maps of the same fire.** We measured it. The six original fires
have been mapped twice from the same satellite, by two different
methods. We took one map's "what burned today" and scored it as if it
were a forecast of the other's. It does about as well as our
forecasters do, and on the stricter score it does worse than the
lookup table. In other words, a second honest observation of the real
fire is no closer to our truth than our forecasts already are. The
two maps mostly disagree about *which day* a spot burned; over three
days they agree far better. Two consequences. First, much of the
round's fine comparison between forecasters one day ahead, the
model's included, was inside what the truth can resolve. Second, part
of the "which side will run" problem is not ignorance about fire but
uncertainty in the record of it. The fix is to score over a longer
window, or to forgive a day the way we already forgive a few hundred
metres. That changes the test plan's yardsticks and needs the
operator's say.

**Why the model was so over-sure, and a cheap partial cure.** The
last experiment of the day went back to the model's worst habit:
forecasting far more fire than happens (E90). We tried the dials the
model already has, judging them for the first time by how honest its
odds are instead of by how well its map overlaps the truth. Making
its ensemble more varied, the textbook cure for over-confidence, made
things worse. One dial mattered: how slowly the model is *allowed* to
let fire spread. It had a floor, set long ago, and the floor was too
high: the slowest fire it could imagine was still too fast. Lower the
floor and its odds go from clearly worse than "nothing will happen"
to about level with it, on every one of 44 fires it had never seen.
That is still well short of the lookup table. And it exposes a choice
we have been making without noticing: a model tuned to overlap the
truth and a model tuned to give honest odds want different settings.

**Not how much, but which side.** Two follow-ups looked at how the
model learns from each day's observation (E91, E92). Until now it kept
the ensemble members whose whole burned map best matched the truth,
which hardly notices a member that burns a bit too much. First we
tried keeping the members whose *new* fire best overlapped the day's
real new fire. That made things worse: a member that burns in every
direction is sure to cover wherever the fire really went, so
"overlap" rewards burning everywhere. Then we kept the members that
burned the right *amount*, wherever they put it. That worked for what
it could reach: on fires it had never seen the model now forecasts
about the right amount of growth, and its maps are slightly better.
But its odds are still worse than "nothing will happen". The earlier
fix (E90) had only looked good because it made the model forecast
half as much fire as really occurs. The plain conclusion: the model's
problem is no longer how much fire it predicts. Every member of the
ensemble spreads fire all the way round the edge, so together they
draw a confident ring, while a real fire takes one part of that ring.
Nothing in the ensemble says "one of these sides, and I do not know
which". Giving it a way to say that is the next experiment.

**Letting the ensemble disagree about direction.** That experiment
was run (E93). The model has a setting that turns each member's wind
by its own random angle; with a wind strong enough to steer the fire,
members now push in different directions. Result: for the first time
the model's own odds beat "nothing will happen" on most fires it had
never seen, at one, two and three days. But the check that matters
failed. When a table reads this new map alongside the distance, it
learns no more about where fire goes than it learned from the old
map. The members disagree at random, so their disagreement is
caution, not knowledge, and the lookup table is already cautious in
the right proportion for free. Across five different ways of running
the ensemble, how good the model's odds *look* swings enormously;
what the model actually *knows* about place stays the same small
amount. The best forecast we can issue on new fires today is the
lookup table with the model's map as a second opinion, and it is only
slightly better than the table alone.

**Back on the six original fires, at full detail.** All of the above
was on a hundred fires mapped coarsely from satellite. The model was
built for the six campaign fires, mapped at 30 m. E94 ran the
amount-weighted version there. It passed its test. The model used to
forecast up to three and a half times as much new fire as happened on
these fires; now it forecasts between 0.9 and 1.5 times. Its own odds
beat "nothing will happen" on three of the five fires it can be
fairly judged on, three days out (before: one). And the lookup table
gets more out of this model's map than out of the old one's, on all
six fires. On these fires the best forecast we can issue is the table
with the model as a second opinion, and here the second opinion is
worth having: +0.31 against the table's +0.27. Two cautions. First,
this is six fires; on the hundred, the same model adds almost
nothing, and we do not yet know whether that is the coarser grid, the
coarser satellite outlines or the fires. Second, we tried to work out
whether the model is telling the table *where* the fire will go or
only *how much* it will grow. On the six fires it looked like "how
much". On the hundred fires that explanation fell apart. Under the
rule adopted in this round (check any unplanned finding on a second
sample before believing it) it is recorded as an open question, not a
result.

**Is it the coarser grid?** The obvious suspect for "works on the six
fires, barely on the hundred" was resolution: the six are mapped at
30 m, the hundred at 125 m. E95 tested exactly that by blurring the
six fires to 60, 120 and 240 m and running everything again. The
model's contribution did not shrink. So the grid is cleared, and
there is a practical bonus: experiments on these fires can be run on
the coarse grid about a hundred times faster. We also checked a
worry of our own, that the model only looked useful on the six fires
because the lookup table it was compared with had been built from too
few fires. Using the table built from 47 unrelated fires instead, the
model still adds about the same. What remains unexplained is why the
hundred fires show so little. For two of the four fires we have in
both forms, the benefit disappears when the fire is rebuilt from the
coarse satellite outlines and the coarser weather; for the other two
it does not. Four fires are too few to say more.

**Where, or how much?** One more experiment (E96) finally separated
the two things a fire forecast can know: *where* the fire will go and
*how much* it will grow. The trick: instead of reading the model's
odds for each spot, read only the model's ranking of spots that are
equally far from the fire, on the same day. A ranking says which
spots the model prefers; it says nothing about how much fire it
expects. Result: the ranking alone improves the lookup table by a
sliver (+0.003), and by the same sliver on the six fires and on the
hundred. Nearly everything else the model contributes on the six
fires is its sense of how much the fire will grow that day. So the
picture is now simple. The model's detailed geometry (fuel, slope and
wind on a grid) tells it very little about where. What it does well,
on the fires where it does well, is judge the amount, because its
filter is fitted to how fast the fire has been growing. That points
the next work at forecasting the amount directly, which is also where
the largest known headroom is.

**Forecasting the amount.** Three quick experiments followed, none
using the fire model at all (E97 to E99). First: how much is the
amount worth? If the lookup table were simply told how far the fire's
edge would advance (in four rough classes), it would improve by about
+0.08, more than half again on top of what it scores now. That is by
far the largest prize found on the hundred fires. Second: can we
forecast it? Not from the fire's own recent history; yesterday's
growth says little about tomorrow's beyond "it was growing". The
weather of the day itself does: knowing it recovers about a third of
the prize (+0.023), and this held on fires the method had never seen.
That is an upper limit, because the weather record we used is written
after the fact; a real forecast would keep some share of it. Third:
what can be issued the night before? Adding the satellite's
half-daily record of how active the fire was, with yesterday's
weather, gives about +0.01. That is small, but it is the first
improvement to the table to reach the threshold set for all of them,
and it only just reaches it. One caution worth
repeating in plain terms: a forecast of the amount must be modest. A
confident one made the table worse than having none.

**The fitted amount forecast against the fire model.** Finally the
two were compared on exactly the same forecasts (E100). On fires
neither had seen, the small fitted forecast of the amount (a handful
of numbers about the fire's last three days and yesterday's weather)
improves the lookup table by more than the fire model's map does.
On the six original fires the answer splits: the fitted forecast is
better on the fires that stop and start, and the fire model is better
on the fires that run, where it seems to know how deep the day's
burning will go in more detail than "small, medium or large". The
model's one piece of knowledge about place, its ranking of spots, is
worth the same small amount whichever amount forecast it is paired
with, and the pairing is the best forecast we can currently issue on
new fires.

**Is the fire model's own estimate of the amount worth using as an
input?** No (E101). The model reports how many cells it expects to
burn. Day by day within a fire, that number goes up and down with
the real growth about as closely as yesterday's growth does, and on
most fires a little less closely. It is, in effect, yesterday's
growth passed through the model. Handing it to the fitted forecast
changed nothing on new fires. That sharpens the puzzle on the one
big running fire (Bear), where the model's map still clearly helps:
the help is not its ranking of spots, not its total, and not the
size class of the day. What remains is the shape of its forecast
with distance, how quickly the chance of burning falls off as you
move away from the edge on that particular day. That is the next
thing to measure. The half-day satellite activity was also tried in
this combined forecast and fell just short of the bar we set in
advance, so it was not carried forward.

**What the fire model actually contributes: how far the fire will
reach.** We then measured that leftover directly (E102). For each
band of distance from the fire's edge, we told the lookup table only
how much of that band the model expected to burn, and nothing about
which spots. On four of the five original fires that single piece of
information reproduced everything the model's full map had added.
So the model's contribution is a forecast of reach: on this
particular day, will the fire creep a few hundred metres or run for
kilometres. Then the uncomfortable part. We built the same thing
with no model at all, by looking at how far the fire reached
yesterday, band by band. For a forecast one day ahead, that matched
the model on the original fires and on new ones. The model only
pulls ahead at two and three days, where yesterday's single day is a
poorer guide and the model's simulation carries the fire forward.

We tried the obvious repair for the longer forecasts: instead of
yesterday's reach, use the reach over the last three days for a
three-day forecast (E103). It was worse everywhere we scored it. The
most recent day says more about the next three than a three-day
average does, because the average still remembers a run that has
stopped or misses one that has just begun. So the model's advantage
at three days is not about how far back you look. The likeliest
remaining difference is that the model is given the wind for the
days ahead.

**Two simple forecasts, two kinds of fire.** We now have two
forecasts that use no fire model: the fitted "how big a day" forecast
and the "how far did it reach yesterday" table. We tried to fuse
them into one (E104) and the fusion added nothing: once you know how
big the day is, yesterday's reach tells you nothing more. But side
by side they split the fires cleanly. Yesterday's reach is much the
better on the big running fire and the fitted forecast is the better
on the fires that stall and on most new fires. Neither is a
substitute for the other.

The simplest way to use both is to average them (E105). The average
is a safe choice on new fires: about as good as the fitted forecast
fire by fire, and less often badly wrong. On the original fires it
matches the fire model one and two days ahead. Three days ahead on
the big running fire it does not, because half of a bad forecast is
still bad, and nothing known the night before tells us that a fire
is the running kind. That, and the wind of the days ahead, is where
the fire model still earns its keep.

**How much of that is just knowing the weather?** Most of it (E106).
We gave the averaged forecast the weather that was later recorded
for the days being forecast, which is better than any real forecast
could be. On four of the five original fires it then matched or beat
the fire model three days ahead, and on new fires its gain nearly
doubled. So the fire model's advantage at three days was mostly that
it was told the wind and the simple forecasts were not. The one
exception is the big running fire, where no amount of weather helps
the "how big a day" forecast: its idea of a big day, learned from
ordinary fires, does not fit a fire that size. This also sizes the
prize for fetching real weather forecasts: at best about as much
again as the simple forecast already gains.

We looked for a simple rule that would tell us, the night before,
that a fire is the running kind and should be read from yesterday's
reach alone (E107). Fire size does not do it and neither does "it
has grown three days in a row": each rule made the forecast worse on
the fires it touched. It also turned out that the big fire was not
big during the days we score, so its size was never the explanation.
The plain average stays the forecast to use.

All of this had been scored against records made from satellite fire
detections. We found a record made another way for sixty of our
fires: the outline the fire team filed each day, usually drawn from
an infrared flight that night (E108). We also learned that our six
original fires are not such a record: their daily outlines are
interpolated satellite detections too. Putting the two records side
by side on 52 fires, they agree well on how much a fire grew each
night (the big nights are mostly the same nights) and poorly on
where the edge was: the satellite outline is about a quarter larger
and reaches a given spot two or more nights before the filed one for
three spots in ten. So what we have learned about "how big a day" is
about the fire. What we have learned about "exactly which cells burn
next" is partly about one record's way of drawing an edge, and needs
checking against the other.

We then asked whether the satellite outline is simply early because
the filed outlines are stamped late, or simply fat by a fixed margin
(E109). It is not the stamps: sliding the satellite record in time
only makes the match worse. Trimming a 250 m band off it evens out
the areas but the two still disagree on when half the cells burned.
So there is no quick fix that turns one record into the other; to
know how a forecast does against the filed outlines we will have to
score it against them.

Finally we repeated the comparison on the fires our forecasts are
actually tested on, the ones from 2020 and 2021, using a cleaner
second record: outlines from night-time infrared flights only
(E110). Thirty-seven of those forty-six fires have them. The answer
was the same on both points: the two records agree on how much a
fire grew each night, slightly better than before, and disagree on
exactly where the edge was, by the same margin. That makes "how big
a day" a safe thing to keep working on, and "which cells burn next"
the thing to re-score against the flights before trusting.

One of our six original fires, Bear, had been our example of a fire
that runs. We checked its outlines against the flights too (E111).
They are as good as the satellite record's. But the two weeks of
Bear that we score are a slow stretch, a few square kilometres a
night, in which the records cannot agree on which night was the
bigger one; the fire's famous run came a week later, after our
copy of it ends. So Bear tells us less about running fires than we
had been reading into it.

Our best forecast without a model says: however deep the fire
reached past its edge yesterday, expect about that today. Because
the satellite record draws a smooth outline around detections, we
worried that this "today looks like yesterday" might be a habit of
the outline and not of the fire. So we made the same forecast from
the flown outlines and scored it on them (E112). It works there
too, about three quarters as well, on the same 29 fires. It is the
fire. What does not work is mixing the two: a forecast that starts
from the satellite outline and is judged by the next night's flown
outline is worth almost nothing, because the satellite outline is
already past where the aircraft will draw the edge. Before we
score any model against the flights we have to decide what a fair
target is.

We then looked at why (E113). Of the ground the aircraft add to a
fire on a given night, two thirds is ground the satellite outline
already shows as burned. The satellite is not wrong so much as
early: it sees heat where the mapped edge will be drawn a night
later. Read that way it is useful. A simple table that asks "how
far inside or outside the satellite outline is this cell?" predicts
tomorrow night's flown edge as well as a table built from the flown
edge itself. For our model the consequence is plain: it starts from
the satellite outline and treats everything inside as burned, so
its maps cannot simply be re-scored against the flights. To test it
against them it has to be started from the flown perimeter.

If the satellite is early and the aircraft are exact, the two
should be worth more together than apart, and they are (E116). A
table that knows three things (how far a cell is from the flown
edge, how deep that edge moved yesterday, and whether the satellite
outline already covers the cell) forecasts the next flown perimeter
better than anything we have that uses one record alone. There is
no fire model in it. That sets a higher bar for the model on this
target than the one it has been judged against so far.

Finally we ran the model itself from the flown outlines (E114): 76
fires, started from the aircraft's perimeter and corrected by it
each night. Most of what we had concluded on the satellite record
came out the same. The model's own map is still worse than assuming
no growth, and two simple forecasts averaged together still beat a
table built from the model. Two things came out better for the
model than we had predicted in writing. Its table helps about three
times as much as on the satellite record, and its sense of which
cells in a ring will burn, which had looked worthless, helps a
little on every single fire. We suspect the reason is plain: the
model knows where lakes and rock are, the flown outline goes round
them, and the satellite outline is a smooth shape drawn straight
across. That is the next thing to check.

We checked (E117), and the suspicion was only half right. The flown
outlines do avoid lakes and rock more than the satellite outline
does. But such ground is about a twentieth of the land around a
fire, and a forecast that knows the fuel map gains nothing at the
typical fire. So the model's small edge on the flown record is not
simply its map of what can burn. We do not yet know what it is.

The same day we settled an older puzzle (E118). On our original six
fires the model had always looked far more useful than on the
hundred others. Those six come with outlines made by smoothing
satellite detections into a continuous surface. We kept everything
about those scenarios (terrain, fuel, wind) and swapped in the
other satellite record's outlines of the same fires. The model's
advantage vanished on four of the five fires we could test. A
smooth surface grows in neat bands, and a spreading model produces
neat bands, so the two agreed for a reason that has little to do
with the fire. The six fires were telling us about their outlines.
Our honest estimate of what the model adds is the small one from
the hundred fires, and the somewhat larger one from the flown
perimeters.

Last, the weather forecast (E115). We had shown that our no-model
forecaster would do better if it knew the weather of the days ahead,
which nobody does. So we fetched what a forecaster really had: the
national weather model's run from a few hours before each forecast,
for all 106 fires. On the satellite record that real forecast is
worth most of what perfect weather is worth at two and three days
ahead: about three quarters. Checking the result against the earlier
one exposed a flaw in the earlier one. The forecaster without
tomorrow's weather and the one with it had been fitted by two
different statistical methods, so their difference mixed the method
with the weather. With one method for both, weather is worth
somewhat more on the satellite record than we had said. On the
perimeters flown by aircraft and filed by fire teams it is worth
nothing, perfect or forecast, in two separate sets of fires. We do
not know why yet. One possibility is uncomfortable: the satellite
sees less fire on humid, cloudy days, so weather may predict when
the satellite records growth better than when the fire grows. The
next experiment asks the fit trained on the satellite record to
forecast the flown one.

That experiment (E119) cleared the satellite record. We lined up the
two records fire for fire and night for night, and swapped which
record taught the forecaster and which one marked it. A forecaster
taught on the satellite record gets the same benefit from weather
whether the satellite or the aircraft marks its work. A forecaster
taught on the perimeters filed by fire teams learns nothing about
weather at all, with the same amount of teaching. So the weather
signal is about fires, and the filed perimeters are a poor teacher,
most likely because growth is dated by when it was mapped. We had
written down three possible answers in advance and the truth was a
fourth; every single prediction held and the summary we had promised
still came out wrong on one sample and right on the other. The
practical question is still open: the forecaster that knows the
aircraft record's habits and the one that knows weather are two
different forecasters, and the first is the better one on that
record.

We then tried to build the forecaster with both (E120): the one that
knows the aircraft record's habits, corrected by what the satellite-
taught one knows about weather. It did not improve: a thousandth or
less, with half the fires better and half worse. So for perimeters
flown by aircraft our best forecast has no weather in it, and
neither perfect weather nor a real forecast helps it. For the
satellite record a real forecast does help. We do not yet know
whether that difference is about the fires that get flown (large,
already running, their recent growth saying what the weather is) or
about the records.

What does the filed record lack as a teacher (E121)? A training
example differs between the records in its label (how much the fire
grew in the window) and in its history terms (what it had done
before). Crossed on the same pairs, FEDS's label is worth +0.0016 to
+0.0025 of weather skill and FEDS's history +0.0004 to +0.0016, in
both samples and on both truths; the registered reading, which asked
for the label to be twice the history everywhere, came out "neither
alone". The two records put a window in the same growth class half
the time. Both parts are the same quantity, a record's account of
growth in a window, one window apart.

Can the model use the weather itself (E122)? Until now the weather
reached the simulated fire only as wind direction and speed; how
fast it spread was a number per simulated fire that did not change
with the day. We tried one change to the library, kept off by
default: a multiplier on the spread rate that goes up on hot, dry,
windy days and down on cool wet ones, sized by a fit to other
fires, with each simulated fire carrying its own strength for it.
On fires the fit had not seen, the forecast built on the model's
map improved at one, two and three days (+0.006, +0.008, +0.005,
on about three fires in four), the first change to the model in
this round to pass its test. The model's map is now as useful as
the best no-model forecaster that is given no weather, and about
half as useful as that forecaster given the same weather. The run
used the weather that happened, so it is a ceiling; E125 feeds the
same switch a forecast.

Does the weather switch survive a real forecast (E125)? Yes. Told
only what the weather service forecast on the morning of issue,
the model keeps the whole improvement (+0.006, +0.008, +0.010 on
fires it had not seen, the test passed at all three days ahead).
Told nothing but yesterday's weather it keeps about half, and its
own map gets worse. This is the change we propose for the library
first.

Two more changes to the model itself were tried the same night.
Keeping part of a fire's quiet edge alight, so that the model can
restart where it had given up, put fire in more of the right
places and as many wrong ones; it failed its test and is not
proposed (E123). Giving every simulated fire a random daily jump
in how fast it spreads did something different: it made the
model's map honest about how unsure it is (E124). The standing map
said "nine chances in ten" about cells of which four in ten
burned. With the jump, the map as the model issues it improved on
every one of 44 unseen fires, while a forecast that recalibrates
the map with a table did not change at all: the jump adds no
knowledge, it removes false confidence. A larger jump did more on
the training fires, up to the point where the simulated fires
together forecast less fire than happens (E127). At one and a half times the first size the model's own map beat a
forecast of "no growth" on unseen fires at one, two and three days
for the first time, with the amount of fire right, though it
missed one guard of its test by a hair (E129). On the campaign's
own five fires, whose map was already useful as issued, the jump
cost a little and the larger jump three times as much; we propose it as an option that is off unless asked
for. All three changes in one run gave the best forecasts of the
campaign on satellite-tracked fires and were worse than the
weather switch alone on the campaign's five (E126).

Looking for why the model cannot produce a fire's biggest days, we
found something at the other end. Each simulated fire has a
spread probability the filter may choose from a range, and at the
end of a fire half of them were at the bottom of the range: quiet
fires wanted to spread more slowly than they were allowed (E128).
With the bottom ten times lower the model's map improved on 41 to
44 of 44 unseen fires and on all five of the campaign's own, quiet periods are forecast at half the
growth they were, and the total amount of fire forecast is closer
to the truth than before. Four times lower again did better still,
on the training fires and then on the unseen ones (E130, E131).
This is a setting, not a change to the library, and we propose
the lowest value tested as the new default. The biggest days
remain out of reach: a quarter to a third of a day's new fire lies
further from yesterday's edge than a simulated fire can travel in
a day, and a way to let it travel further is a larger change to
the library that we put to the operator as a question.

## 6. Reading any future results table: a checklist

1. **Compare the model to the Circle first.** Beating persistence means
   almost nothing. Beating the Circle is the only evidence of real
   spatial skill.
2. **Look at all the fires, not the best one.** Our rules require every
   fire to be reported, including failures. A model that shines on one
   fire and fails five is a failing model. Averages across several dice
   rolls, never a lucky single run.
3. **Check which fires the number comes from.** Four fires (Bear,
   Brattain, Buck, Chimney) are used for tuning. Two (Ferguson, Pier) are
   *holdout* — the model is never tuned on them, so they are the only
   unbiased test. **A tuning improvement only counts if the holdout
   fires improve too.** Better tuning-fire scores with flat holdout
   scores means we memorized four fires, not learned fire behavior.
4. **Mind the two failure directions.** A model can inflate its overlap
   score by burning everything (few misses, huge false alarms). Miss rate
   and false-alarm rate keep it honest.
5. **Note the truth's own error.** Satellite burn maps have limited
   resolution (375 m for this dataset — carried in every report). No
   score should be read as more precise than the data behind it.
6. **Check the weather feed before believing a wind result — ours or
   anyone else's.** Wind can be written four ways (where it comes from
   or goes to; 0° at north or east; clockwise or not), in four units, at
   three heights, averaged over an hour or a day. Any one of those
   mismatches makes a correct model look wrong, and a wrong one look
   right. Every scenario now carries a `provenance.weather` note saying
   how its wind was measured and converted; a comparison with another
   model's published score needs the same note for *their* inputs. If
   that note is missing, the comparison is not yet a comparison.

## 7. The rules that keep us honest

Written down *before* results were collected, in [TEST_PLAN.md](TEST_PLAN.md):

- The tuning/holdout split is fixed and may never be reshuffled to move a
  badly-scoring fire out of the holdout.
- The dummy forecasters run automatically inside every scoring pass —
  they cannot be forgotten or quietly dropped.
- All fires, all seeds, all metrics get reported. No cherry-picking.
- Observed truth data is never edited to fit the model.
- Negative results — failed tunings, worse-than-Circle configurations —
  are kept in the record, not deleted.
