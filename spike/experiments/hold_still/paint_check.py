"""The 10-cent check after experiment 3: do the paints flagged "far from their name" come back near it when each
unit's change is cut to its things' SAM 3 outline before the paints are fitted (steps3.fit)?

Lessons with their chain saved: the kit cow (output/, POC 2.3.0) and the v3.1 gate's bench (cow, cat, birch grove;
its chain is kept as P pictures and each unit's change in masks.npz). The v4 gate's bench kept no chain."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).parent
SPIKE = HERE.parents[1]
sys.path.insert(0, str(SPIKE))
import plan3, steps3  # noqa: E402

LESSONS = {
    "kit-cow": SPIKE.parent / "output/highland-cow_skill_20261127-173112",
    "cow-3.1": SPIKE / "experiments/bench/v31-gate/highland-cow",
    "cat-3.1": SPIKE / "experiments/bench/v31-gate/sleeping-cat",
    "birch-3.1": SPIKE / "experiments/bench/v31-gate/birch-grove",
}


def load(tag):
    L = LESSONS[tag]
    if tag == "kit-cow":
        plan = json.load(open(L / "plan.json"))
        n = len(plan3.units(plan))
        ch = [{"P": np.array(Image.open(L / f"chain/P{k:02d}.png").convert("RGB")),
               "D": np.array(Image.open(L / f"chain/D{k:02d}.png")) > 0} for k in range(n)]
        finish = L / "99_finish.png"
    else:
        plan = json.load(open(L / "data/plan.json"))
        z = np.load(L / "chain/masks.npz")
        n = len(plan3.units(plan))
        ch = [{"P": np.array(Image.open(L / f"chain/P{k:02d}.jpg").convert("RGB")), "D": z[f"s{k:02d}"]}
              for k in range(n)]
        finish = L / "chain" / f"P{n - 1:02d}.jpg"
    return plan, plan3.units(plan), ch, finish


if __name__ == "__main__":
    for tag in LESSONS:
        plan, us, ch, _ = load(tag)
        _, _, rows = steps3.fit(plan, us, ch)
        print("==", tag)
        for r in rows:
            if r["far_from_name"]:
                print(f"  {r['paint']:18s} plan {r['color']} fitted {r['hex']} moved {r['moved']} unit {r['from_unit']} "
                      f"things {us[r['from_unit']]['things']}")


# ---- the check: each flagged paint's unit cut to its things' outline (a plain noun each, as the spike would add)
NOUN = {"sky": "sky", "cow": "cow", "horns": "horns", "garden-trees": "trees"}
WIDEN = 0.01  # share of the long side: the outline is widened this much, so a soft edge stays in


def outline(tag, finish, thing, shape):
    import io, base64, cv2
    import fal
    out = HERE / "out/paint_check" / f"{tag}-{thing}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        body = {"image_url": fal.data_url(finish), "prompt": NOUN[thing], "sync_mode": True,
                "return_multiple_masks": True, "max_masks": 20}
        res = fal.run("fal-ai/sam-3/image", body, f"paint-check {tag} {thing}", price=0.01)
        m = None
        for mk in res.get("masks") or []:
            a = np.array(Image.open(io.BytesIO(base64.b64decode(mk["url"].split(",", 1)[1]))).convert("RGBA"))[..., 3] > 127
            m = a if m is None else m | a
        Image.fromarray(((m if m is not None else np.zeros((10, 10), bool)) * 255).astype(np.uint8)).save(out)
    m = np.array(Image.open(out).resize((shape[1], shape[0]), Image.NEAREST)) > 127
    k = max(3, int(WIDEN * max(shape)) | 1)
    return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0


def check():
    from mixing import __name__ as _  # noqa: F401  (the tools' own import path is set)
    results = []
    for tag in LESSONS:
        plan, us, ch, finish = load(tag)
        _, _, rows = steps3.fit(plan, us, ch)
        flagged = [r for r in rows if r["far_from_name"]]
        if not flagged:
            continue
        ch2 = [dict(c) for c in ch]
        cut = {}
        for r in flagged:
            n = r["from_unit"]
            for t in us[n]["things"]:
                m = outline(tag, finish, t, ch[n]["P"].shape)
                cut[n] = cut.get(n, np.zeros_like(m)) | m
        for n, m in cut.items():
            ch2[n]["D"] = ch[n]["D"] & m
        _, _, rows2 = steps3.fit(plan, us, ch2)
        after = {r["paint"]: r for r in rows2}
        for r in flagged:
            a = after[r["paint"]]
            results.append({"lesson": tag, "paint": r["paint"], "plan": r["color"], "before": r["hex"],
                            "before_off": r["moved"], "after": a["hex"], "after_off": a["moved"],
                            "still_far": a["far_from_name"], "outline_share": round(float(cut[r["from_unit"]].mean()), 3)})
    (HERE / "out/paint_check.json").write_text(json.dumps(results, indent=1))
    for r in results:
        print(f"{r['lesson']:8s} {r['paint']:14s} plan {r['plan']}  before {r['before']} ({r['before_off']})  "
              f"after {r['after']} ({r['after_off']})  {'still far' if r['still_far'] else 'NEAR NOW'}")
    return results
