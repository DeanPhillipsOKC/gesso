"""Measure and lay out experiment 2: for each request, what each model changed inside and outside the thing.

The thing's region is where the chain's own step (the bench, gpt-image after the guard) changed, widened a little.
`outside`: share of the rest of the picture that changed by erase3.WEAK or more (Lab, both pictures softened as the
guard softens them). `mean_out`: the mean Lab difference there. `inside`: share of the region that changed by WEAK."""
import json, sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
import erase3, plan3  # noqa: E402
from edits import UNITS, MODELS, BENCH, OUT, src_of  # noqa: E402

ORDER = ["bench", "gpt-image"] + list(MODELS)


def lab_d(a, b):
    return np.sqrt(((erase3._lab(a) - erase3._lab(b)) ** 2).sum(2))


def register(src, img, region):
    """Line `img` up with `src` (scale and shift, found outside the thing), so a model that returned another shape or
    nudged the frame isn't marked down for that alone. Returns the lined-up picture and the scale and shift found."""
    a = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32)
    b = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    warp = np.eye(2, 3, dtype=np.float32)
    mask = (~region).astype(np.uint8)
    try:
        _, warp = cv2.findTransformECC(cv2.GaussianBlur(a, (0, 0), 3), cv2.GaussianBlur(b, (0, 0), 3), warp,
                                       cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5),
                                       mask, 5)
    except cv2.error:
        return img, None
    out = cv2.warpAffine(img, warp, (src.shape[1], src.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                         borderMode=cv2.BORDER_REFLECT)
    return out, [round(float(x), 3) for x in warp.ravel()]


def main():
    plan = json.load(open(BENCH / "data/plan.json"))
    us = plan3.units(plan)
    rows, results = [], {}
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for n, tag in UNITS.items():
        src = np.array(Image.open(src_of(n, us)).convert("RGB"))
        bench = np.array(Image.open(BENCH / "steps" / f"{us[n]['steps'][0]:02d}.jpg").convert("RGB"))
        region = erase3.changed(src, bench)
        region = cv2.dilate(region.astype(np.uint8), erase3._ellipse(41, region.shape)) > 0
        res = {}
        pics = {"bench": bench}
        for m in ORDER[1:]:
            p = OUT / tag / f"{m}.png"
            if p.exists():
                pics[m] = np.array(Image.open(p).convert("RGB"))
        W = 300
        H = round(src.shape[0] * W / src.shape[1])
        cells = [("sent", src, None)]
        for m, img in pics.items():
            raw_out = float((lab_d(src, img) >= erase3.WEAK)[~region].mean())
            warp = None
            if m != "bench":
                img, warp = register(src, img, region)
            d = lab_d(src, img)
            ch = d >= erase3.WEAK
            res[m] = {"outside": round(float(ch[~region].mean()), 3), "mean_out": round(float(d[~region].mean()), 1),
                      "inside": round(float(ch[region].mean()), 3),
                      "outside_unaligned": round(raw_out, 3), "warp": warp}
            heat = img.copy()
            out = ch & ~region
            heat[out] = (0.35 * heat[out] + 0.65 * np.array([255, 0, 200])).astype(np.uint8)
            cells.append((m, img, heat))
        results[tag] = res
        sheet = Image.new("RGB", (len(cells) * (W + 6) + 6, 2 * (H + 36) + 12), "white")
        dr = ImageDraw.Draw(sheet)
        for i, (m, img, heat) in enumerate(cells):
            x = 6 + i * (W + 6)
            label = m if m != "bench" else "chain (bench)"
            dr.text((x, 6), label, fill="black", font=font)
            sheet.paste(Image.fromarray(img).resize((W, H), Image.LANCZOS), (x, 36))
            if heat is not None:
                r = res[m]
                dr.text((x, H + 44), f"off-target {round(100 * r['outside'])}%", fill=(160, 0, 120), font=font)
                sheet.paste(Image.fromarray(heat).resize((W, H), Image.LANCZOS), (x, H + 72))
            else:
                reg = img.copy()
                reg[~region] = (reg[~region] * 0.35).astype(np.uint8)
                dr.text((x, H + 44), "the thing's area", fill="black", font=font)
                sheet.paste(Image.fromarray(reg).resize((W, H), Image.LANCZOS), (x, H + 72))
        sheet.save(OUT / f"{tag}-sheet.jpg", quality=86)
    (OUT / "measures.json").write_text(json.dumps(results, indent=1))
    for tag, res in results.items():
        print(tag)
        for m, r in res.items():
            print(f"  {m:15s} outside {r['outside']:.3f}  mean_out {r['mean_out']:5.1f}  inside {r['inside']:.3f}")


main()
