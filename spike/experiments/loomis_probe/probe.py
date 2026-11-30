"""A probe, run on a rented GPU: Loomis Painter on three Gesso finishes.

Loomis Painter (Pobitzer et al., arXiv 2511.17344; github.com/Markus-Pobitzer/wlp) is a LoRA for the Wan 2.1
image-to-video model, trained on painting tutorials. Given a finished painting it generates the painting being
un-painted; played backward, that is a painting process. The question for Gesso: do its frames look like believable
stages of an acrylic painting, in an order close to back to front?

This follows the inference code in that repository's README: the picture padded onto white at 832 x 480, 81 frames,
guidance 1.0, the frames reversed. Two LoRAs are tried on each picture: `base`, and `art_media_transfer` with the
`<acrylic>` tag and a line on what the picture shows.

    python probe.py            every run that isn't done yet (needs a GPU with about 80 GB)
    DRY=1 python probe.py      no model: made-up frames, to test everything around it

Each run writes <name>-<kind>.mp4, <name>-<kind>-sheet.jpg (18 frames, blank canvas to finish) and its frames.
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

OUT = Path(os.environ.get("OUT", "/workspace/loomis-out"))
RAW = "https://raw.githubusercontent.com/DeanPhillipsOKC/gesso/main/spike/experiments/bench/v4-gate/on/"
SIZE = (832, 480)  # width, height: what the LoRA was trained at
PICTURES = {
    "highland-cow": "The image depicts a shaggy brown highland cow with curved horns standing in tall golden-green "
                    "grass on a hillside at sunset, with violet hills, a small lake and a gold and blue sky behind.",
    "sleeping-cat": "The image depicts a gray tabby cat asleep on a yellow knitted blanket on a brown wooden "
                    "windowsill, with a blue wall behind and a white window frame with green leaves outside.",
    "birch-grove": "The image depicts white birch trunks with dark marks in a misty blue forest, with golden and "
                   "orange autumn leaves overhead and on the ground, dark green pines and a gray rock by a path.",
}
KINDS = {"base": "base.safetensors", "acrylic": "art_media_transfer.safetensors"}


def pad(image: Image.Image) -> Image.Image:
    """The picture whole, centered on white at the model's size (the README's pil_resize with pad_input)."""
    return ImageOps.pad(ImageOps.contain(image, SIZE), SIZE, color="white")


def unpad(frame: Image.Image, size: tuple[int, int]) -> Image.Image:
    """A frame back at the picture's own shape (the README's undo_pil_resize)."""
    box = ImageOps.contain(Image.new("RGB", size), frame.size).size
    left, top = round((frame.width - box[0]) / 2), round((frame.height - box[1]) / 2)
    return frame.crop((left, top, left + box[0], top + box[1])).resize(size)


def sheet(frames: list[Image.Image], path: Path, count: int = 18, cols: int = 6) -> None:
    pick = [frames[round(i * (len(frames) - 1) / (count - 1))] for i in range(count)]
    w = 300
    h = round(w * pick[0].height / pick[0].width)
    out = Image.new("RGB", (cols * (w + 6), -(-count // cols) * (h + 6)), "white")
    for i, f in enumerate(pick):
        out.paste(f.resize((w, h)), ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    out.save(path, quality=88)


def fetch(name: str) -> Image.Image:
    path = OUT / f"{name}.jpg"
    if not path.exists():
        urllib.request.urlretrieve(RAW + name + "/finish.jpg", path)
    return Image.open(path).convert("RGB")


def load():
    """The pipeline as the README builds it, on the GPU."""
    import torch
    from diffusers import AutoencoderKLWan, WanImageToVideoPipeline
    from transformers import CLIPVisionModel

    model = "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers"
    vae = AutoencoderKLWan.from_pretrained(model, subfolder="vae", torch_dtype=torch.float32)
    encoder = CLIPVisionModel.from_pretrained(model, subfolder="image_encoder", torch_dtype=torch.float32)
    pipe = WanImageToVideoPipeline.from_pretrained(model, vae=vae, image_encoder=encoder, torch_dtype=torch.bfloat16)
    return pipe


def with_lora(pipe, kind: str, loaded: str | None):
    """The pipeline with this kind's LoRA on it, and the other one taken off first."""
    from huggingface_hub import hf_hub_download

    if loaded == kind:
        return
    if loaded:
        pipe.unload_lora_weights()
    pipe.load_lora_weights(hf_hub_download(repo_id="Markus-Pobitzer/wlp-lora", filename=KINDS[kind]))
    pipe.to("cuda")


def fake(image: Image.Image) -> list[Image.Image]:
    """Stand-in frames for a dry run: the picture fading to white, as the model's un-painting would."""
    white = Image.new("RGB", image.size, "white")
    return [Image.blend(image, white, i / 80) for i in range(81)]


def main() -> None:
    dry = bool(os.environ.get("DRY"))
    OUT.mkdir(parents=True, exist_ok=True)
    log_path = OUT / "log.json"
    log = json.loads(log_path.read_text()) if log_path.exists() else []
    pipe, loaded = None, None
    only = sys.argv[1:]
    for kind in KINDS:
        for name, says in PICTURES.items():
            run = f"{name}-{kind}"
            if (only and run not in only) or (OUT / f"{run}-sheet.jpg").exists():
                continue
            picture = fetch(name)
            prompt = ("Painting process step by step." if kind == "base"
                      else f"<acrylic> Painting process step by step. {says}")
            started = time.time()
            if dry:
                frames = fake(pad(picture))
            else:
                if pipe is None:
                    pipe = load()
                with_lora(pipe, kind, loaded)
                loaded = kind
                frames = pipe(image=pad(picture), prompt=prompt, height=SIZE[1], width=SIZE[0], num_frames=81,
                              output_type="pil", guidance_scale=1.0).frames[0]
            # the model un-paints: play it backward, at the picture's own shape
            frames = [unpad(f, picture.size) for f in frames][::-1]
            (OUT / run).mkdir(exist_ok=True)
            for i, f in enumerate(frames):
                f.save(OUT / run / f"{i:02d}.jpg", quality=90)
            if not dry:
                from diffusers.utils import export_to_video

                export_to_video(frames, str(OUT / f"{run}.mp4"), fps=3)
            sheet(frames, OUT / f"{run}-sheet.jpg")
            log.append({"run": run, "kind": kind, "prompt": prompt, "frames": len(frames),
                        "seconds": round(time.time() - started), "dry": dry})
            log_path.write_text(json.dumps(log, indent=1))
            print(f"done {run}: {len(frames)} frames in {log[-1]['seconds']} s", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
