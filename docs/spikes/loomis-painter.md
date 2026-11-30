# Probe: Loomis Painter on three bench finishes

2026-11-30. A probe, not a filed spike, following `docs/spikes/kit-finish.md` ("Not solved, and where it might go").
Code: `spike/experiments/loomis_probe/` (`probe.py`, `run.sh`). Results: `docs/spikes/loomis/` (a sheet of 18 frames
and the video for each run, and `log.json`). Every frame of every run was downloaded too (504 files) and is not in
the repo.

**Verdict: no spike (owner's call, 2026-11-30).** The owner looked at the six runs: "It's interesting but I don't
know that we need to make a spike out of it. It's hard to follow and objects shift around and sometimes flatten like
the cats blanket. I might have considered it as a free option but it requires rented gpu pods." Don't re-propose it
unless it becomes free to run or a later version holds things in place. To record in `docs/decisions.md` once #317,
which also edits that file, has merged.

## What it is

Loomis Painter (Pobitzer et al., arXiv 2511.17344; github.com/Markus-Pobitzer/wlp) is a LoRA for the Wan 2.1
image-to-video model (I2V 14B, 480p), trained on painting tutorial videos. Given a finished painting it generates
81 frames of the painting being un-painted; played backward, that is a painting process. Gesso's step pictures come
from an image model erasing the finish backward a unit at a time, and that is where a flat shape turning into soft
fur in one step and a thing that won't erase come from. This is the one model found that learned its in-between
states from people painting.

## What ran

The inference code in the repository's README, unchanged but for one thing (the LoRA is left unfused, so the two can
be swapped): the picture padded onto white at 832 x 480, 81 frames, 50 steps, guidance 1.0, the frames reversed and
cropped back to the picture's shape. Three pictures, the published POC 2.2.0 finishes of the bench (the highland cow,
the sleeping cat, the birch grove), each with two LoRAs:

- `base` with the prompt "Painting process step by step.";
- `art_media_transfer` with `<acrylic> Painting process step by step.` and a line on what the picture shows.

One rented A100 80GB (Runpod, Community Cloud, $1.39 an hour), 200 GB of disk. The model downloaded in a few
minutes. A video took 8 minutes 15 seconds (10 1/2 for the first, with loading). The pod ran about an hour:
**$1.40 in all**, with about 12 minutes of that lost to finding out how to drive the pod.

fal.ai could not run it: its Wan 2.1 endpoints are gone, and its Wan 2.2 LoRA endpoint answers "Failed to apply
LoRA. The LoRA may be incompatible with the selected model architecture."

## What it shows

### The base LoRA

![The cow, base](loomis/highland-cow-base-sheet.jpg)

![The cat, base](loomis/sleeping-cat-base-sheet.jpg)

![The birch grove, base](loomis/birch-grove-base-sheet.jpg)

- **The in-between pictures look like a painting in progress**, on all three: loose first coats, shapes firmed up
  later, detail last. Nothing like the erase chain's soft fur or its things left standing.
- **It ends on the picture it was given.**
- **The order is its own, and differs by picture.** The cow goes back to front, as Gesso's plan does: sky and far
  hills, hillside, meadow, the cow, its locks, the grass over its legs. The birch grove mostly does (the dark pines
  first, then the mist and the ground, the bushes, the trunks, the fallen leaves). The cat does not: the blanket and
  the cat go in first and the blue wall is filled in behind them about two thirds of the way through.
- **It starts on a tan toned canvas with sketch lines**, which Gesso's paint-along does not use.
- **A subject is held as a pale shape** from the first frames (the cow, the birch trunks) while the background is
  painted around it.
- **The useful stages are in the first half.** The birch grove's last eight of the 18 frames are nearly one
  picture.
- 480 pixels tall, with the picture padded to fit, so a portrait picture is small and soft.

### The acrylic LoRA

![The cow, acrylic](loomis/highland-cow-acrylic-sheet.jpg)

![The cat, acrylic](loomis/sleeping-cat-acrylic-sheet.jpg)

![The birch grove, acrylic](loomis/birch-grove-acrylic-sheet.jpg)

- **It starts on a white canvas**, as Gesso's lessons do, and the cat goes closer to back to front (the sill, the
  wall, the blanket and a rough cat together, then the cat's face, then the window, then the stripes).
- **But it paints a different painting and jumps to ours at the end.** It is a medium transfer: the frames build
  its own acrylic version (a paler cow with other colors, tan birch trunks), and only the last frame is the picture
  given. So its last step is a jump no painter could make.
- A hand or brush shows in a few of the cat's frames.

## What it would mean for Gesso

- The model can't be told the order, so the plan could not come first as it does now. The steps would have to be
  read off the video (a writer looking at the frames and naming what each stretch adds), or a picture whose order
  disagrees with the technique's rules would have to be turned down.
- A lesson needs a picture at the end of each named step, at about 1,000 pixels. These are a flow of frames at 480.
  The frames could guide the erase chain (as what each stage should look like) or be redrawn larger by the image
  model; neither was tried.
- The toned canvas and sketch contradict the paint-along technique the owner chose (`docs/decisions.md`,
  2026-10-19). The pale held shapes are close to the optional chalk outline.
- It needs a GPU with about 80 GB for 8 minutes a lesson, about 20 cents at this price, and no hosted service
  found still serves the model it needs. The repository states no license.

## Limits

One run of each. No blind grader and no student test looked at these. Only the three published finishes were tried,
none of them a kit finish. The base LoRA at the picture's own shape (480 x 832 for a portrait) was not tried.
