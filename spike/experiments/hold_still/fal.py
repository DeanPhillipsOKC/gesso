"""A small fal.ai queue client for the hold-still probes (docs/spikes/hold-still-models.md).

The key is a network secret on the cloud environment: the proxy swaps `Key proxy-injected` for it. Nothing here
reads or stores a key. Every call is logged to calls.jsonl beside this file with its endpoint, time and price.
"""

from __future__ import annotations

import base64
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).parent
QUEUE = "https://queue.fal.run/"
HEAD = {"Authorization": "Key proxy-injected", "Content-Type": "application/json"}


def _http(method: str, url: str, body: dict | None = None, timeout: int = 120) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=HEAD)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"_http_error": e.code, "_body": e.read().decode(errors="replace")[:4000]}


def data_url(path: Path | str, fmt: str = "JPEG", long: int | None = None) -> str:
    im = Image.open(path).convert("RGB")
    if long and max(im.size) > long:
        s = long / max(im.size)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, fmt, quality=95) if fmt == "JPEG" else im.save(buf, fmt)
    mime = "image/jpeg" if fmt == "JPEG" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()


def run(endpoint: str, body: dict, label: str, price: float, poll: float = 3.0, limit: float = 600) -> dict:
    """Submit, wait, return the result JSON. `price`: the expected dollars, logged."""
    t0 = time.time()
    sub = _http("POST", QUEUE + endpoint, body)
    if "status_url" not in sub:
        out = {"error": sub}
    else:
        while time.time() - t0 < limit:
            st = _http("GET", sub["status_url"])
            if st.get("status") == "COMPLETED" or "_http_error" in st:
                break
            time.sleep(poll)
        out = _http("GET", sub["response_url"], timeout=300)
    log = {"label": label, "endpoint": endpoint, "price": price, "seconds": round(time.time() - t0, 1),
           "ok": "error" not in out and "_http_error" not in out and "detail" not in out}
    with open(HERE / "calls.jsonl", "a") as f:
        f.write(json.dumps(log) + "\n")
    return out


def images_in(result) -> list[str]:
    """Every image the result holds (a data address or a web address), in order."""
    found = []

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("url"), str):
                found.append(x["url"])
            for k, v in x.items():
                if k != "url":
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(result)
    return found


def save(url: str, path: Path) -> bool:
    """Write an image the result gave. A data address is decoded; a web address is fetched (its host must be
    allowed on the environment). Returns False when it can't be had."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if url.startswith("data:"):
        path.write_bytes(base64.b64decode(url.split(",", 1)[1]))
        return True
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            path.write_bytes(r.read())
        return True
    except Exception as e:  # noqa: BLE001
        print("could not fetch", url, e)
        return False


def spent() -> float:
    p = HERE / "calls.jsonl"
    return round(sum(json.loads(l)["price"] for l in p.read_text().splitlines()), 3) if p.exists() else 0.0
