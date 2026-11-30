"""Experiment 3: find each thing of the plan by its own name (fal-ai/sam-3/image), on the bench's finishes."""
import io, json, base64, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import fal

BENCH = Path(__file__).parents[1] / "bench/v4-gate/on"
OUT = Path(__file__).parent / "out/sam3"


def name_of(t):
    n = t["name"]
    return n[0].lower() + n[1:] if n.lower().startswith("the ") else n


SHORT = {"far-hills": "mountains", "loch": "lake", "meadow": "grass", "bushes": "bushes", "window-sky": "sky",
         "trees": "trees", "glow": "sky", "far-trunks": "tree trunks", "mist": "fog", "pines": "pine trees",
         "birches": "birch trees", "canopy": "yellow leaves", "fallen-leaves": "fallen leaves"}


MULTI = {"return_multiple_masks": True, "max_masks": 20, "include_scores": True}


def find(pic, t, short=False, multi=False):
    d = OUT / (pic + ("-short" if short else "") + ("-multi" if multi else ""))
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{t['id']}.png"
    if out.exists():
        return t["id"], "cached"
    body = {"image_url": fal.data_url(BENCH / pic / "finish.jpg"), "prompt": SHORT[t["id"]] if short else name_of(t), "sync_mode": True, **(MULTI if multi else {})}
    res = fal.run("fal-ai/sam-3/image", body, f"sam3 {pic} {t['id']}" + (" multi" if multi else ""), price=0.01)
    masks = res.get("masks") or []
    W, H = Image.open(BENCH / pic / "finish.jpg").size
    m = np.zeros((H, W), bool)
    for mk in masks:
        a = np.array(Image.open(io.BytesIO(base64.b64decode(mk["url"].split(",", 1)[1]))).convert("RGBA").resize((W, H)))[..., 3]
        m |= a > 127  # a mask is the cut-out: its shape is the alpha
    Image.fromarray((m * 255).astype(np.uint8)).save(out)
    (d / f"{t['id']}.json").write_text(json.dumps({"prompt": body["prompt"], "masks": len(masks),
                                                    "scores": res.get("scores"), "metadata": res.get("metadata")}))
    return t["id"], f"{len(masks)} masks, covers {m.mean():.3f}"


if __name__ == "__main__":
    multi = "--multi" in sys.argv
    pics = [a for a in sys.argv[1:] if not a.startswith("--")] or ["highland-cow", "sleeping-cat", "birch-grove"]
    with ThreadPoolExecutor(6) as ex:
        things = {p: json.load(open(BENCH / p / "data/plan.json"))["things"] for p in pics}
        if multi:  # every plan name again, every match kept
            for p, j in [(p, ex.submit(find, p, t, False, True)) for p in pics for t in things[p]]:
                print(p, j.result())
            print("spent (estimated):", fal.spent())
            sys.exit()
        jobs = [(p, ex.submit(find, p, t)) for p in pics for t in things[p]]
        # a one-word name for each thing its plan name found nothing for
        jobs += [(p + " short", ex.submit(find, p, t, True)) for p in pics for t in things[p] if t["id"] in SHORT
                 and json.loads((OUT / p / f"{t['id']}.json").read_text())["masks"] == 0]
        for p, j in jobs:
            print(p, j.result())
    print("spent (estimated):", fal.spent())
