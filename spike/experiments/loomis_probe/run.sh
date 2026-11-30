#!/usr/bin/env bash
# The Loomis Painter probe on a rented GPU pod (see probe.py). Paste into the pod's web terminal:
#   curl -sL https://raw.githubusercontent.com/DeanPhillipsOKC/gesso/loomis-probe/spike/experiments/loomis_probe/run.sh | bash
# It needs about 80 GB of GPU memory and 150 GB of disk under /workspace. Safe to run again: finished runs are kept.
set -uo pipefail
mkdir -p /workspace/loomis-out && cd /workspace
export HF_HOME=/workspace/hf OUT=/workspace/loomis-out HF_HUB_ENABLE_HF_TRANSFER=1
echo "== disk and GPU"; df -h /workspace | tail -1; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "== packages"
pip install -q --upgrade "diffusers>=0.35.1" "peft>=0.17.1" transformers accelerate ftfy sentencepiece \
  imageio imageio-ffmpeg opencv-python-headless huggingface_hub hf_transfer pillow 2>&1 | tail -2
curl -sL -o probe.py https://raw.githubusercontent.com/DeanPhillipsOKC/gesso/loomis-probe/spike/experiments/loomis_probe/probe.py
# the results, served on port 8000 while the run goes on, so they can be collected as each one finishes
(cd /workspace/loomis-out && nohup python -m http.server 8000 >/workspace/http.log 2>&1 &)
echo "== the run (the model is over 100 GB: the first download takes a while)"
python probe.py 2>&1 | tee -a /workspace/loomis-out/run.log
(cd /workspace/loomis-out && rm -f results.zip && python - <<'PY'
import zipfile, pathlib
with zipfile.ZipFile("results.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(pathlib.Path(".").rglob("*")):
        if p.is_file() and p.name != "results.zip" and p.suffix in (".jpg", ".mp4", ".json", ".log"):
            z.write(p)
print("results.zip written")
PY
)
echo "== FINISHED. Tell Claude. Do not terminate the pod until Claude has the results."
