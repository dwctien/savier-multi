#!/bin/bash
# Login node, once: build the venv with uv (no conda on the cluster). ~10-15 min, ~6 GB.
set -euo pipefail
source "$(dirname "$0")/env.sh"
command -v uv >/dev/null || { echo "install uv first: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }
export UV_HTTP_TIMEOUT=300 UV_CONCURRENT_DOWNLOADS=4
[ -d "$VENV" ] || uv venv --python 3.12 "$VENV"
source "$VENV/bin/activate"
uv pip install "torch==2.11.0" --index-url https://download.pytorch.org/whl/cu126
# Pinned set (decision 2026-12-19): compel >= 2.3.0 breaks SDXL padding (EmbeddingsProviderMulti has no empty_z) for
# prompts > 77 tokens, and every compel that works (<= 2.2.1) needs transformers 4.x. huggingface-hub and tokenizers
# follow transformers. The cu126 torch installed above already satisfies requirements.txt and is kept.
PINS=("transformers==4.57.6" "diffusers==0.39.0" "compel==2.2.1")
uv pip install -r "$REPO/requirements.txt" "${PINS[@]}" sentencepiece protobuf safetensors pytest
python - <<'PY'
from importlib.metadata import version
import torch, transformers, diffusers, compel, huggingface_hub
print("torch", torch.__version__, "cuda", torch.version.cuda, "| transformers", transformers.__version__, "| diffusers",
      diffusers.__version__, "| compel", version("compel"), "| huggingface-hub", huggingface_hub.__version__)
want = {"torch": "2.11.0+cu126", "transformers": "4.57.6", "diffusers": "0.39.0", "compel": "2.2.1"}
got = {"torch": torch.__version__, "transformers": transformers.__version__, "diffusers": diffusers.__version__,
       "compel": version("compel")}
assert got == want, f"version mismatch: {got} != {want}"
PY
uv pip freeze > "$SAVIER_ROOT/env_freeze_$(date +%Y%m%d).txt"
uv cache clean
echo "SETUP_DONE -> $VENV"
