"""Experiment 2: Gesso's own erase requests (erase3.request) sent to other edit models, beside gpt-image.

Three units of the highland cow: the cow removed (unit 7, "behind"), its shaggy coat taken back to the shaded block-in
(unit 9, "back"), the tall grass taken off the meadow (unit 13, "back"). The picture sent is the step picture at the
end of the unit; the bench's step picture before the unit is what the chain made of the same request (guarded).
gpt-image is also called fresh, as the chain calls it (low quality, padded to its frame), for a raw to compare raws."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
import fal  # noqa: E402
import erase3, plan3, tools  # noqa: E402

BENCH = HERE.parents[0] / "bench/v4-gate/on/highland-cow"
OUT = HERE / "out/edits"
UNITS = {7: "cow-removed", 9: "coat-back", 13: "grass-back"}
# (endpoint, how it takes the picture, extra fields, estimated dollars a call)
MODELS = {
    "flux-2": ("fal-ai/flux-2/edit", "image_urls", {}, 0.03),
    "flux-2-pro": ("fal-ai/flux-2-pro/edit", "image_urls", {}, 0.045),
    "kontext": ("fal-ai/flux-pro/kontext", "image_url", {"aspect_ratio": "3:4"}, 0.04),
    "qwen-edit": ("fal-ai/qwen-image-edit", "image_url", {}, 0.03),
    "qwen-edit-plus": ("fal-ai/qwen-image-edit-plus", "image_urls", {}, 0.03),
    "nano-banana": ("fal-ai/nano-banana/edit", "image_urls", {}, 0.039),
    "seedream-4": ("fal-ai/bytedance/seedream/v4/edit", "image_urls", {"image_size": {"width": 1152, "height": 1536}}, 0.03),
}


def src_of(n: int, us) -> Path:
    return BENCH / "steps" / f"{us[n]['steps'][-1] + 1:02d}.jpg"


def fit(img: Image.Image, size) -> Image.Image:
    return img.convert("RGB").resize(size, Image.LANCZOS)


def via_fal(name, n, prompt, src):
    out = OUT / UNITS[n] / f"{name}.png"
    if out.exists():
        return name, "cached"
    ep, field, extra, price = MODELS[name]
    url = fal.data_url(src)
    body = {"prompt": prompt, field: [url] if field == "image_urls" else url, "sync_mode": True,
            "output_format": "png", **extra}
    res = fal.run(ep, body, f"edit {UNITS[n]} {name}", price)
    urls = fal.images_in(res)
    if not urls:
        (OUT / UNITS[n] / f"{name}.error.json").write_text(json.dumps(res)[:4000])
        return name, "no image: " + json.dumps(res)[:300]
    tmp = out.with_suffix(".got")
    if not fal.save(urls[0], tmp):
        return name, "fetch failed " + urls[0][:100]
    got = Image.open(tmp)
    note = f"came back {got.size}"
    fit(got, Image.open(src).size).save(out)
    tmp.unlink()
    return name, note


def via_gpt(n, prompt, src):
    """The chain's own call, as tools.erase's render does it (padded to the model's frame, low quality)."""
    out = OUT / UNITS[n] / "gpt-image.png"
    if out.exists():
        return "gpt-image", "cached"
    picture = Image.open(src).convert("RGB")
    size = tools.size_for(src)
    frame, box = tools._to_frame(np.array(picture), size)
    padded = box != (0, 0) + frame.size
    p = prompt.replace("No text, signature", "Keep the plain gray bands at the edges exactly as they are. No text, signature") if padded else prompt
    tmp = OUT / UNITS[n] / "gpt-frame.png"
    frame.save(tmp)
    from run import openai_client, IMAGE_MODEL
    import base64, io
    r = openai_client().images.edit(model=IMAGE_MODEL, image=("frame.png", tmp.read_bytes(), "image/png"), prompt=p,
                                    size=size, quality="low", output_format="png")
    got = Image.open(io.BytesIO(base64.b64decode(r.data[0].b64_json))).convert("RGB")
    if got.size != frame.size:
        got = got.resize(frame.size, Image.LANCZOS)
    if padded:
        got = got.crop(box)
    fit(got, picture.size).save(out)
    tmp.unlink()
    with open(HERE / "calls.jsonl", "a") as f:
        f.write(json.dumps({"label": f"edit {UNITS[n]} gpt-image", "endpoint": IMAGE_MODEL, "price": 0.02, "ok": True}) + "\n")
    return "gpt-image", "ok"


if __name__ == "__main__":
    plan = json.load(open(BENCH / "data/plan.json"))
    us = plan3.units(plan)
    want = sys.argv[1:] or list(MODELS) + ["gpt-image"]
    jobs = []
    with ThreadPoolExecutor(8) as ex:
        for n in UNITS:
            (OUT / UNITS[n]).mkdir(parents=True, exist_ok=True)
            src = src_of(n, us)
            prompt = erase3.request(plan, us, n)
            (OUT / UNITS[n] / "request.txt").write_text(f"sent: {src.name}\n\n{prompt}\n")
            for m in want:
                jobs.append(ex.submit(via_gpt, n, prompt, src) if m == "gpt-image" else ex.submit(via_fal, m, n, prompt, src))
        for j in jobs:
            try:
                print(j.result())
            except Exception as e:  # noqa: BLE001
                print("failed", repr(e)[:300])
    print("spent (estimated):", fal.spent())
