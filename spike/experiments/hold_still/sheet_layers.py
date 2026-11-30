"""A sheet for experiment 1: each layer on a checkerboard, the stack built up back to front, and the finish."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

d = Path(sys.argv[1]); finish = Image.open(sys.argv[2]).convert("RGB")
Ls = [Image.open(p).convert("RGBA") for p in sorted(d.glob("L*.png"))]
W, H = Ls[0].size
fin = finish.resize((W, H), Image.LANCZOS)

def checker(w, h, s=16):
    a = (np.indices((h, w)) // s).sum(0) % 2
    return Image.fromarray(np.where(a[..., None], 235, 200).repeat(3, 2).astype(np.uint8))

# which order is back to front? try both and keep the one that rebuilds the finish best
def stack(order):
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255)); outs = []
    for L in order:
        c = Image.alpha_composite(c, L); outs.append(c.convert("RGB"))
    return outs
def err(img): return float(np.abs(np.asarray(img, float) - np.asarray(fin, float)).mean())
a, b = stack(Ls), stack(Ls[::-1])
order, outs = ("as given", a) if err(a[-1]) <= err(b[-1]) else ("reversed", b)
print("order", order, "mean RGB error of full stack vs finish:", round(min(err(a[-1]), err(b[-1])), 2))
for i, L in enumerate(Ls):
    al = np.asarray(L)[..., 3]
    print(f"L{i}: covers {(al > 128).mean():.2f} of the picture, partly see-through {((al > 10) & (al < 245)).mean():.3f}")
cols = len(Ls) + 1; pad = 8; lab = 28
sheet = Image.new("RGB", (cols * (W + pad) + pad, 2 * (H + lab + pad) + pad), "white")
dr = ImageDraw.Draw(sheet)
for i, L in enumerate(Ls):
    x = pad + i * (W + pad)
    bg = checker(W, H); bg.paste(L, (0, 0), L)
    sheet.paste(bg, (x, lab)); dr.text((x, 6), f"layer {i} alone", fill="black")
    o = outs[i]; sheet.paste(o, (x, 2 * lab + H + pad)); dr.text((x, lab + H + pad + 6), f"stack up to {i + 1}", fill="black")
x = pad + len(Ls) * (W + pad)
sheet.paste(fin, (x, lab)); dr.text((x, 6), "finish (sent)", fill="black")
sheet.save(sys.argv[3], quality=88)
