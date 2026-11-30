# Hold-still models: layers, other edit models, things found by name

Probes run 2026-11-30 from the handover `docs/spikes/next-experiments.md` (experiments 1, 2 and 3), on fal.ai with the
owner's key. The question behind all three: can a model give step pictures in which nothing moves between steps,
where gpt-image's erase chain (`docs/design/pipeline-v3.md`, section 6) sometimes leaves a thing standing, changes
something far from the thing, or turns a flat block-in into soft fur. These are probes, with no A/B and no graders:
one picture per model and request, judged by eye and by one measure. Nothing goes into `/paint-lesson` from them.

Code and results: `spike/experiments/hold_still/` (`fal.py` the queue client, `layers.py`, `edits.py` with
`measure_edits.py`, `names.py`; `calls.jsonl` lists every call). The pictures sent are the frozen bench's
(`spike/experiments/bench/v4-gate/on/<picture>/`).

## Verdicts

| # | Experiment | Verdict |
|---|---|---|
| 1 | Split the finish into see-through layers (Qwen-Image-Layered, #167) | **Drop.** It splits into 3 to 5 layers of its own choosing, not the plan's, at about 550 by 740 pixels, with ghosts and copies, and a prompt doesn't steer it. |
| 2 | Gesso's own erase requests sent to seven other edit models | **Drop six; a small spike for one (nano-banana) as a second try.** gpt-image holds still best by far. Only nano-banana comes near, and it took the tall grass off completely where gpt-image leaves blades. It redrew the cow when asked to take only the coat off. |
| 3 | Find each thing by its plan name (SAM 3) | **Drop, after a check (below); the owner agreed on 2026-11-30.** Clean outlines with no boxes for solid things (the cow, both horns, the cat, the blanket, the window frame, the rock, eight birch trunks), and a plain noun per thing finds what the plan's descriptive names don't. But the use worth having, measuring each paint inside its thing, fixed 1 of the 4 paints flagged far from their names, and the fence it gives a render covers 3 of 25 known problems. |

## 1. Layers (`fal-ai/qwen-image-layered`)

The finish goes in; RGBA layers come out, back to front. Five calls: the cow at 4 and 8 layers, the cat and the
birch grove at 6, and the cow at 6 with the plan's order written as the prompt.

![The cow in 4 layers: layer 0 is everything but the cow, with the meadow painted in whole behind it](hold-still-layers-cow.jpg)

- **What works.** The cow comes off whole, horns and all, and the layer behind it has the meadow and hillside
  painted in complete where the cow stood. Stacked, the layers add back up to the finish (a mean RGB difference of
  6 to 8 on 255, at the model's size). The cat comes apart into wall, window, head, blanket and body.
- **What doesn't.** The layers are the model's choice, not the plan's units: at 4 layers, sky, hills, hillside and
  meadow came out as one layer on the cow; at 8, as two (sky with hills, hillside with meadow), and 5 of the 8 came
  back empty. The cat's blanket layer carries a
  second copy of the cat's head and paws, and its wall layer keeps a hump where the cat lay. The birch grove's base
  layer is nearly empty and one layer is an orange smear (a mean difference of 12.6 when stacked).
- **The prompt makes it worse.** Told the plan's six layers back to front, it invented a foggy base layer that
  isn't in the painting, kept sky, hills and hillside as one, and left a brown ghost of the cow's legs in the
  meadow layer.
- **Size.** Every layer came back at about 544 by 736 pixels (or 736 by 544), against the bench's 900 by 1200.

![The cat in 6 layers](hold-still-layers-cat.jpg)
![The birch grove in 6 layers](hold-still-layers-birch.jpg)
![The cow, with the plan's order as the prompt](hold-still-layers-cow-prompted.jpg)

**Drop**, for the step pictures. Its strong case, a subject lifted off with what's behind it painted in, is the
chain's "behind" render, which gpt-image already does at full size with the guard holding everything else.

## 2. Other edit models on the chain's own requests

Three of the cow's units, from `erase3.request(plan, plan3.units(plan), n)` on the bench's `plan.json`, each sent
with the step picture at the end of that unit (the requests are saved in `out/edits/<unit>/request.txt`):

- `cow-removed`: unit 7, the flat cow block-in removed with the hillside and meadow behind it ("behind"), from step 11.
- `coat-back`: unit 9, the shaggy coat taken back to the shaded block-in ("back"), from step 14.
- `grass-back`: unit 13, the tall grass taken off the meadow ("back", over a big area), from step 21.

Each went to the seven fal models in the handover and, as the like-for-like baseline, to gpt-image itself, called
as the chain calls it (low quality, padded to its frame). The bench's step picture is the chain's guarded result.

**The measure.** The thing's area is where the chain's own step changed, widened a little. "Off-target" is the share
of the rest of the picture that changed by 9 or more (Lab, both pictures softened as `erase3`'s guard softens them),
after lining each result up with the picture sent (a scale and shift found outside the thing), so a model that
returned another shape isn't marked down for that alone. Magenta in the pictures' lower rows is that off-target
change.

| Off-target change | cow-removed | coat-back | grass-back |
|---|---|---|---|
| gpt-image (fresh, raw) | 0.0% | 0.8% | 2.1% |
| nano-banana | 1.2% | 4.1% | 7.8% |
| flux-2-pro | 3.0% | 3.9% | 58% |
| seedream-4 | 47% | 42% | 29% |
| kontext | 44% | 51% | 69% |
| qwen-edit-plus | 74% | 96% | 34% |
| qwen-edit | 70% | 43% | 79% |
| flux-2 | 76% | 99% | 77% |

Before lining up, nano-banana's numbers were 12%, 15% and 17%: its pictures came back 864 by 1184 and stretch
when fitted. qwen-edit-plus returned a square picture (no size was asked for); lining up cut its grass number from
82% to 34%, but its colors and style change so much on the other two that the shape isn't what sinks it there.

![The cow removed: every model](hold-still-edits-cow-removed.jpg)
![The coat taken back: every model](hold-still-edits-coat-back.jpg)
![The tall grass taken off: every model](hold-still-edits-grass-back.jpg)

What the pictures show beyond the number:

- **gpt-image's faults are partly its own habits, but it is still the one that holds still.** Its fresh raw changed
  almost nothing outside the thing. On the grass it left the meadow as soft green blades rather than the plan's
  "smooth base with no grass blades": the known fault of a thing that won't fully erase.
- **nano-banana** removed the cow cleanly, and took the grass off completely to a smooth flat meadow, which is what
  the request asks for and gpt-image didn't do. But on the coat it painted a different, smaller cow with legs and a
  face, where the request says the cow keeps its size and outline. A "back" request isn't safe with it.
- **flux-2-pro** held still on two of three but put a fence post where the cow was, the "new thing" the request
  forbids by name, and repainted most of the picture on the grass.
- **The other five** repaint the whole picture: new skies, other cows, other styles.

![gpt-image and nano-banana, larger](hold-still-edits-gpt-vs-nano.jpg)

**Drop** flux-2, flux-2-pro, kontext, qwen-edit, qwen-edit-plus and seedream-4. **A small spike for nano-banana**,
narrowly: as the second try when gpt-image leaves a thing standing (`erase3.WHY` "left"), for "behind" units and
big-area "back" units like the grass (the kinds tried here; no "bare" unit was), with the guard kept, and never for
a "back" unit on the subject.
This is one picture per request, so the first thing a spike would learn is whether the grass result repeats.

## 3. Things by name (`fal-ai/sam-3/image`)

Every thing in the three bench plans, by its plan name (`name`, lowercased), on the finish. The endpoint takes
`image_url` and `prompt`, and returns the shape as the alpha of a cut-out PNG. By default it returns only the best
match. With `return_multiple_masks: true` and `max_masks: 20` it returns all of them (both horns, eight trunks). The
sheets show every match. Where the plan name found nothing, a one-word name was tried too.

![The cow's things](hold-still-names-cow.jpg)
![The cat's things](hold-still-names-cat.jpg)
![The birch grove's things](hold-still-names-birch.jpg)

| Picture | Plan names that found the thing cleanly | Found something else | Found nothing; a plain word that worked |
|---|---|---|---|
| highland cow | the highland cow, the horns (both), the sunset sky, the bushes on the hillside (2 of many) | the green hillside (took the meadow too); the sunset cloud streaks (the whole sky) | the far violet hills → "mountains"; the loch → "lake"; the tall-grass meadow → "grass" (took the hillside too) |
| sleeping cat | the sleeping tabby cat, the yellow knitted blanket, the white window frame, the wooden windowsill | the blue wall (gave the sky through the window) | the sky through the window → "sky"; the trees through the window → "trees" |
| birch grove | the leaf-covered ground and path, the mossy rock | | the birches → "birch trees" (8 trunks); the far misty trunks → "tree trunks"; the golden leaves overhead → "yellow leaves" (scattered leaves only). "pine trees" took the birch trunks with one pine. Nothing for the glow, the mist, the undergrowth or the fallen leaves by any name tried. |

Where it finds a thing, the outline is exact to the brushstroke, with no box and no prompt beyond the words. Where it
doesn't, it mostly finds nothing at all. The wrong shapes it did give: the wall (the window's sky), the pines (birch
trunks), and three where neighbours run together (the hillside with the meadow, the cloud streaks with the whole
sky, "grass" with the hillside).

**First reading: worth a spike** (replaced by the check below). Gesso's subjects and solid things are what it finds, and those are the units whose renders do
the damage (a subject's "back" render spreading into the meadow, a block-in turning into fur). The spike: the plan
writer adds a plain noun for each thing (`seg: "cow"`); SAM 3 finds each one on the finish once a lesson; a
"behind" or "back" render on a found thing is kept only inside its outline (widened a little), with `erase3`'s guard
as now everywhere else; the fact sheet and the Where pictures take the outline's exact shape. Things it can't find or
can't separate (mist, glow, a meadow under a hillside) keep today's guard. An outline stops a render changing
anything outside its thing, whichever model renders; it doesn't stop a model redrawing the thing inside its own
outline, as nano-banana's smaller cow did.

### The check: would outlines fix the paints? (2026-11-30, after the owner asked)

The owner asked what selecting a thing would do for a lesson, and didn't want a spike that leads to little. Two uses:

- **Fence each render inside its thing.** Of the 25 known problems on the four newest lessons (the v4 gate's three,
  whose runs without the stop rule repeat the same ones, and the kit cow), 3 are a render changing something outside
  its thing (the far trunks' step painting the top of a pine; the wall step taking out the leaves in the window; a
  dark hump in the kit cow's sky). The guard already stops most stray change. The bigger
  chain fault, a thing that won't erase (the mist, the fallen leaves, the meadow grass), happens inside the thing.
- **Measure each paint inside its thing.** "A paint measured far from its name" is the most common problem, 9 of the
  25. Paints are fitted to everything a unit changed (`steps3.fit`), which can hold more than the thing.

The second was checked for about 4 cents (`spike/experiments/hold_still/paint_check.py`, results in
`out/paint_check.json`). Only lessons with their chain saved could be re-fitted: the kit cow and the v3.1 gate's
bench (the v4 gate's bench kept no chain). Today's `steps3.fit` flags 4 paints on them, the kit cow's three matching
its review. Each flagged paint's unit was cut to its thing's SAM 3 outline (a plain noun, every match, widened 1% of
the long side) and the paints fitted again.

![Each flagged paint: the plan's color, as measured now, and as measured inside the outline](hold-still-paint-check.jpg)

| Paint | Plan | Measured now | Inside the outline | |
|---|---|---|---|---|
| Soft sky blue (kit cow) | #9cb0d8 | #4e648b, off by 30 | #afbfce, off by 15 | fixed |
| Horn cream (kit cow) | #e4d6b4 | #a68c65, off by 27 | #c3a176, off by 21 | under the line (25), but still a tan, not a cream |
| Coat gold (kit cow) | #dc9a3e | #ad5f28, off by 26 | #ad5f28, off by 26 | no change |
| Leaf green (cat, 3.1) | #5e8a68 | #82a4ad, off by 28 | #7ca3ad, off by 28 | no change |

The sky blue was pulled dark by the slate hump the sky's render left low on the right (a kit cow known problem),
which is outside the sky's outline. The other three are the colors the image model really painted: the coat is rust,
the horns tan, the window's trees blue-gray. An outline can't change those; a recipe from the plan's color, or a
render asked again, could.

**Drop.** One clear fix in four paints (the same sky hump the fence would catch), and the fence for 3 problems in 25,
isn't the improvement a spike should buy.

## Cost

Prices are Claude's estimates, not fal's figures: fal's pages are blocked from this environment and its results
carry no price. The per-call guesses (10 cents a layer split, 3 to 4.5 cents an edit, 1 cent a SAM 3 call) are in
`calls.jsonl`; the fal dashboard has the real total.

| | Calls | Estimated |
|---|---|---|
| Layers | 5 | $0.50 |
| Seven edit models × 3 requests | 21 | $0.73 |
| gpt-image (OpenAI, low) × 3 | 3 | $0.06 |
| SAM 3 (most calls were re-asks: a misread mask format, then all matches, then plain words) | 94 | $0.94 |
| SAM 3 for the paint check | 4 | $0.04 |
| **Total** | 127 | **about $2.27** (the rows are rounded) |

## Notes for whoever runs the spikes

- fal's image endpoints honor `"sync_mode": true` and return the image inline as a data address, so no result host
  needs allowing. fal.ai itself (docs, schemas) is blocked; an empty request still lists required fields for free.
- `qwen-image-layered` takes `num_layers` and an optional `prompt`; `sam-3/image` takes `prompt`,
  `return_multiple_masks`, `max_masks`, `include_scores`, and returns `masks` as cut-outs (the shape is the alpha).
- The edit models need their output size asked for, or they come back in another shape (qwen-edit-plus square).
