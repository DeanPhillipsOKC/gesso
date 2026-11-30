"""Experiment 1: split a finish into see-through layers (fal-ai/qwen-image-layered, #167)."""
import json, sys
from pathlib import Path
import fal

BENCH = Path(__file__).parents[1] / "bench/v4-gate/on"
OUT = Path(__file__).parent / "out/layers"

pic, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4
body = {"image_url": fal.data_url(BENCH / pic / "finish.jpg"), "num_layers": n, "sync_mode": True,
        "output_format": "png"}
res = fal.run("fal-ai/qwen-image-layered", body, f"layers {pic} {n}", price=0.10)
d = OUT / f"{pic}-{n}"
d.mkdir(parents=True, exist_ok=True)
urls = fal.images_in(res)
(d / "result.json").write_text(json.dumps({k: (v if k != "images" else f"{len(urls)} images") for k, v in res.items()}
                                          if isinstance(res, dict) else res, indent=1)[:5000])
for i, u in enumerate(urls):
    print(i, u[:80], fal.save(u, d / f"L{i}.png"))
if not urls:
    print(json.dumps(res)[:3000])
