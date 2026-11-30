# Next experiments: models that keep things in place

Written 2026-11-30 as a handover to a fresh session. The owner cleared the session that did the work below and wants
the remaining research done from this file. **Read all of it before spending anything.**

## Where things stand

- `main` is POC 2.2.0 (pipeline v4). Four pull requests are open and wait on the owner, because the session's
  permission check refused to let Claude merge (nothing was failing):
  - **#317** a kit lesson, as a trial (`/paint-lesson --kit`: 4 brushes, 10 paints in all, a finish asked for in
    marks the kit can make), POC 2.3.0. It carries `docs/spikes/kit-finish.md` and two new entries in
    `docs/decisions.md`. Branch `kit-lesson-316`.
  - **#319** the highland cow's kit lesson on the site. Merge after #317. Branch
    `lesson-highland-cow_skill_20261127-173112`.
  - **#320** the Loomis Painter probe, with `docs/spikes/loomis-painter.md`. Branch `loomis-probe`.
  - **#315** an older fix that names itself POC 2.2.1; whichever of it and #317 merges second re-orders its changelog
    entry.
- If those aren't merged when you read this, read the two write-ups from their branches
  (`git fetch origin kit-lesson-316 loomis-probe`, then `git show origin/kit-lesson-316:docs/spikes/kit-finish.md`
  and `git show origin/loomis-probe:docs/spikes/loomis-painter.md`).
- Try merging with `gh api -X PUT repos/DeanPhillipsOKC/gesso/pulls/<n>/merge -f merge_method=merge` once, in that
  order, only if the owner asks you to. If it is refused, say so and leave it to the owner.

## What the owner has already ruled on (don't re-propose)

- **Step pictures built from brush strokes: dropped** (2026-11-27). "Looks like old school painterly technique."
  The image model repaints a stroke layout faithfully, mistakes included.
- **Loomis Painter: no spike** (2026-11-30). "It's hard to follow and objects shift around and sometimes flatten
  like the cats blanket. I might have considered it as a free option but it requires rented gpu pods."
- So the owner wants: **things that hold still from step to step, pictures that are easy to follow, and no rented
  GPU in the pipeline.** A cheap hosted call is fine (about 29 cents of renders a lesson was accepted on
  2026-11-17). He is skeptical of anything that generates a process video or simulates paint.
- The kit lesson (#316) is a trial he has not read yet. Ask whether he has, and what he thought.
- Everything in `docs/decisions.md` stands. Read it.

## The fault these experiments go at

Gesso's step pictures come from the image model erasing the finish backward, one unit of the plan at a time
(`docs/design/pipeline-v3.md`, section 6). Its known faults, seen again on the kit cow: a thing that won't fully
erase (meadow grass, far hills), a stray change far from the thing (a dark hump in the sky's picture, a violet
strip at the bottom edge), a flat block-in that becomes soft fur in one step, and paints fitted far from their
names because a unit's change holds more than its own paint. v3 dropped outlines, so nothing confines a render to
its thing. The three experiments below would each give step pictures that can't move.

## The experiments, in the order to run them

All of 1 to 5 run on fal.ai, which the owner has already funded (about $10, unspent). Expect about $2 for 1 to 3.
Ask before going past $3. Use the bench's pictures: `spike/experiments/bench/v4-gate/on/<picture>/` holds
`finish.jpg`, `steps/NN.jpg` (the step pictures) and `data/plan.json` for `highland-cow`, `sleeping-cat` and
`birch-grove`.

| # | Experiment | fal endpoint (it answered on 2026-11-30) | It needs | The question |
|---|---|---|---|---|
| 1 | Split one picture into see-through layers (Qwen-Image-Layered). This is the blocked spike #167. | `fal-ai/qwen-image-layered` | `image_url` | Do the layers come out as whole things (the hillside complete behind the cow), back to front, and do they add back up to the finish? If so, stacking them gives step pictures where nothing can shift. |
| 2 | Other edit models on Gesso's own erase requests | `fal-ai/flux-2/edit`, `fal-ai/flux-2-pro/edit` (`prompt`, `image_urls`); `fal-ai/flux-pro/kontext`, `fal-ai/qwen-image-edit` (`prompt`, `image_url`); `fal-ai/qwen-image-edit-plus`, `fal-ai/nano-banana/edit`, `fal-ai/bytedance/seedream/v4/edit` (`prompt`, `image_urls`) | as listed | Are the chain's faults gpt-image's habits? Same request and picture to each model, beside gpt-image's own result. |
| 3 | Find each thing by its name (SAM 3) | `fal-ai/sam-3/image` | `image_url`, and a text prompt (read its schema) | Do the plan's own names ("the cow", "the horns", "the tall grass") give clean outlines with no boxes? With an outline, a render can be kept only inside its thing, and the fact sheet and Where pictures get exact shapes back. |
| 4 | Line art from the finish | `fal-ai/image-preprocessors/lineart` | `image_url` | Is it a clean traceable? Beginner formats ship one as standard. |
| 5 | One short clip between two step pictures | `fal-ai/wan/v2.2-a14b/image-to-video` (check for an end-image field), or a Kling endpoint | `prompt`, `image_url` | Only one, to see. The owner found Loomis's videos hard to follow. |
| 6 | Split a picture into flat color and shading (intrinsic decomposition, e.g. Marigold-IID) | not on fal; needs the pod | | Is the flat-color layer a usable block-in and the shading layer a usable shade step? Lowest priority: it needs the rented GPU the owner doesn't want. Ask first. |

For experiment 2, take the requests from the code that makes them, not from memory: `spike/erase3.py`
(`request(plan, units, n)`), with `plan3.units(plan)` on the bench's `data/plan.json`. Three requests on the cow
cover the three kinds: a thing removed with things behind it (the cow itself), a layer taken off a thing (the
shaggy coat back to the flat block-in), and a thing over a big area (the tall grass). The picture to send is the
step picture at the end of that unit. The bench's own earlier step picture is what gpt-image made of the same
request.

**What counts as working, for 1 to 3:** nothing outside the thing changes (measure it: the Lab difference outside
the change, as `erase3`'s guard does); the thing is wholly gone, or wholly flat; what is left looks like paint and
like the same painting. Then show the owner side-by-side pictures. He judges by eye and prefers a few pictures to a
table.

## How to call fal from a cloud session

- The key is saved on the owner's `RepBunny` cloud environment as a network secret for the host `queue.fal.run`.
  The session's proxy adds it to requests. No environment variable holds it. Send
  `Authorization: Key proxy-injected` and the proxy replaces it.
- Queue API: `POST https://queue.fal.run/<endpoint>` with a JSON body returns `status_url` and `response_url`. Poll
  `status_url` until `COMPLETED`, then `GET response_url`.
- A picture goes in as a `data:image/png;base64,...` address in the body. No upload host is needed.
- **The results come back as web addresses on another host** (something like `v3.fal.media`), which this
  environment's network rules block. Either ask for the result inline (try `"sync_mode": true`, which many fal
  image endpoints honor by returning a data address), or call `get_environment`, then `update_environment` to add
  the exact host once you have seen it, which shows the owner one approval prompt. Say why in one sentence before
  you call it.
- An empty request (`{}`) costs nothing and tells you an endpoint's required fields (the result is a 422 that lists
  them). A few endpoints start work on an empty request: cancel those with `PUT <cancel_url>`.
- fal's Wan 2.1 endpoints are gone, and its documentation pages for them still look live. Check an endpoint answers
  before telling the owner it exists.

## The rented GPU, if experiment 6 is wanted

The Runpod account has about $8.70. The owner was asked to delete its API key, so there may be none: ask for a new
one with `request_credential` for `api.runpod.io` (bearer). What worked on 2026-11-30, in
`spike/experiments/loomis_probe/` on the `loomis-probe` branch:

- The API is `https://api.runpod.io/v2` (v1 retired on 2026-12-01). Its description is at
  `https://api.runpod.io/v2/openapi.json`.
- `POST /v2/pods` with `image`, `gpu: {id, count}`, `cloud: "COMMUNITY"`, `disk`,
  `mounts: {persistent: {size, path: "/workspace"}}`, `ports: ["8000/http"]` and an `entrypoint` that fetches a
  script from a public raw GitHub address and runs it. An A100 80GB was $1.39 an hour.
- **The key could create and terminate pods but not run commands in one or read its logs** (403 on `/exec` and
  `/logs`). So the pod has to run its script by itself and serve its results:
  `python3 -m http.server 8000` in the results folder, read at `https://<pod id>-8000.proxy.runpod.net/` after the
  owner approves that host.
- Terminate with `POST /v2/pods/<id>/action` `{"action": "terminate"}`, then check `GET /v2/pods` is empty. Stop at
  the first refusal from an API: twelve minutes of billing were lost polling a call that was never going to work.

## How the work should land

- Project rules: `CLAUDE.md`, `docs/decisions.md` ("How we work"), `docs/backlog.md`. Check open issues first: #167
  (layer models) and #221 (other providers' models) overlap with experiments 1 and 2. Say on those issues what you
  ran.
- Experiment code under `spike/experiments/`, one write-up `docs/spikes/hold-still-models.md` with the pictures,
  what each experiment cost, and for each one a plain verdict: worth a spike, or drop. A pull request for it. Don't
  build anything into `/paint-lesson` from a probe.
- Replies to the owner: anything he must do or answer goes first, as a numbered list. Keep it short. Send him the
  side-by-side pictures as files or as one artifact page.
- Never put a key in chat, in a file or in an environment variable.

## Still open for the owner, besides the merges

- The 20-minute painting test (three steps of the highland cow on scrap, with a timer):
  https://claude.ai/artifact/M89hoXPNBcsJtQX3fKpbwP. It stands in for #252 for now. Nobody has painted from a
  lesson yet.
- The analysis page from 2026-11-27: https://claude.ai/artifact/CFQrot8x9hax6ucXasSxdG.
- The kit cow lesson to read: https://claude.ai/artifact/ECxy8buhzUqfpkZ7z2D55m.
- Housekeeping on the `RepBunny` environment: the hosts `agents.runpod.io` and
  `qts07y505ora5y-8000.proxy.runpod.net` (a pod that no longer exists) can be removed from its allowed list.
