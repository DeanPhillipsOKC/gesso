"""Experiment 3's sheet: each thing's masks (every match kept) over the finish, by its plan name, and by a one-word name where that found nothing."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
BENCH = Path(__file__).parents[1] / "bench/v4-gate/on"; OUT = Path(__file__).parent / "out/sam3"
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
for pic in ["highland-cow", "sleeping-cat", "birch-grove"]:
    fin = np.array(Image.open(BENCH / pic / "finish.jpg").convert("RGB"))
    things = json.load(open(BENCH / pic / "data/plan.json"))["things"]
    cells = []
    for t in things:
        for d in (OUT / (pic + "-multi"), OUT / (pic + "-multi-short")):
            j = d / f"{t['id']}.json"
            if not j.exists():
                continue
            info = json.loads(j.read_text())
            m = np.array(Image.open(d / f"{t['id']}.png")) > 127
            img = (fin * 0.35).astype(np.uint8)
            img[m] = fin[m]
            edge = m ^ np.roll(m, 1, 0) | m ^ np.roll(m, 1, 1)
            img[edge] = (255, 0, 200)
            cells.append((f'"{info["prompt"]}"' + ("" if info["masks"] else "  (nothing)"), img))
    W = 300; H = round(fin.shape[0] * W / fin.shape[1]); per = 6
    rows = (len(cells) + per - 1) // per
    sheet = Image.new("RGB", (per * (W + 6) + 6, rows * (H + 52) + 6), "white"); dr = ImageDraw.Draw(sheet)
    for i, (lab, img) in enumerate(cells):
        x = 6 + (i % per) * (W + 6); y = 6 + (i // per) * (H + 52)
        words = lab.split(); line1, line2 = "", ""
        for w in words:
            if len(line1 + w) < 26 and not line2: line1 += w + " "
            else: line2 += w + " "
        dr.text((x, y), line1, fill="black", font=f); dr.text((x, y + 22), line2, fill="black", font=f)
        sheet.paste(Image.fromarray(img).resize((W, H), Image.LANCZOS), (x, y + 48))
    sheet.save(OUT / f"{pic}-sheet.jpg", quality=86)
print("ok")
