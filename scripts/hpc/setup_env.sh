#!/bin/bash
# Login node, once: build the venv with uv (no conda on the cluster). ~10-15 min, ~6 GB.
set -euo pipefail
source "$(dirname "$0")/env.sh"
command -v uv >/dev/null || { echo "install uv first: curl -LsSf https://astral.sh/uv/install.sh | sh"; exit 1; }
export UV_HTTP_TIMEOUT=300 UV_CONCURRENT_DOWNLOADS=4
[ -d "$VENV" ] || uv venv --python 3.12 "$VENV"
source "$VENV/bin/activate"
uv pip install "torch==2.11.0" --index-url https://download.pytorch.org/whl/cu126
uv pip install -r "$REPO/requirements.txt" sentencepiece protobuf safetensors pytest
# compel >= 2.3.0 breaks SDXL padding (EmbeddingsProviderMulti has no empty_z) for prompts > 77 tokens;
# 2.2.1 pads with the empty-string embedding, which savier/generators.py relies on.
uv pip install "compel==2.2.1"
python - <<'PY'
import torch, transformers, diffusers, compel
print("torch", torch.__version__, "cuda", torch.version.cuda, "| transformers", transformers.__version__, "| diffusers", diffusers.__version__)
from importlib.metadata import version; assert version("compel") == "2.2.1", version("compel")
PY
uv pip freeze > "$SAVIER_ROOT/env_freeze_$(date +%Y%m%d).txt"
uv cache clean
echo "SETUP_DONE -> $VENV"
