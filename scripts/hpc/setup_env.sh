#!/bin/bash
# Login node, once: build the venv with uv (no conda on the cluster). ~10-15 min, ~6 GB (peak ~12 GB).
# Rented machine: run scripts/vast/setup.sh, which calls this file with DISK_CHECK=df (free space is checked first).
set -euo pipefail
source "$(dirname "$0")/env.sh"
command -v uv >/dev/null || { echo "install uv first: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }
if [ "${DISK_CHECK:-quota}" = df ] && [ ! -d "$VENV" ] && [ "$(free_gib)" -lt 15 ]; then
  echo "NOT ENOUGH DISK for the venv: $(free_gib) GiB free under $SAVIER_ROOT, need 15"; exit 2
fi
export UV_HTTP_TIMEOUT=300 UV_CONCURRENT_DOWNLOADS=4
[ -d "$VENV" ] || uv venv --python 3.12 "$VENV"
source "$VENV/bin/activate"
# torchvision: not in requirements.txt, but transformers 5.17 needs it for the Mistral processor (PixtralProcessor)
uv pip install "torch==2.6.0" "torchvision==0.21.0" --index-url https://download.pytorch.org/whl/cu124
# Pinned set of SAVIER a29636d (same versions as requirements.txt): the environment of the released images. compel's own
# padding helper fails for SDXL in these versions, but savier/generators.py pads the embeddings itself (_pad_same).
# The cu124 torch installed above already satisfies requirements.txt and is kept.
PINS=("transformers==5.17.0" "diffusers==0.40.0" "compel==2.6.0")
uv pip install -r "$REPO/requirements.txt" "${PINS[@]}" sentencepiece protobuf safetensors pytest
python - <<'PY'
from importlib.metadata import version
import torch, torchvision, transformers, diffusers, compel, huggingface_hub
print("torch", torch.__version__, "cuda", torch.version.cuda, "| transformers", transformers.__version__, "| diffusers",
      diffusers.__version__, "| compel", version("compel"), "| huggingface-hub", huggingface_hub.__version__)
want = {"torch": "2.6.0+cu124", "torchvision": "0.21.0+cu124", "transformers": "5.17.0", "diffusers": "0.40.0", "compel": "2.6.0"}
got = {"torch": torch.__version__, "torchvision": torchvision.__version__, "transformers": transformers.__version__, "diffusers": diffusers.__version__,
       "compel": version("compel")}
assert got == want, f"version mismatch: {got} != {want}"
PY
uv pip freeze > "$SAVIER_ROOT/env_freeze_$(date +%Y%m%d).txt"
uv cache clean
echo "SETUP_DONE -> $VENV"
