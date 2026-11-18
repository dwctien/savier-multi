# Sourced at the top of every job: fail in seconds instead of after a queue wait + model load.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
source "$VENV/bin/activate"
cd "$REPO"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1          # everything was downloaded on the login node
echo "== $(date -u +%FT%TZ) UTC · job ${SLURM_JOB_ID:-local} on $(hostname) · commit $(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain --untracked-files=no)" ] && [ "${ALLOW_DIRTY:-0}" != 1 ]; then
  echo "PREFLIGHT FAIL: uncommitted changes in $REPO (set ALLOW_DIRTY=1 only for debugging)"; exit 2
fi
drv=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1 | cut -d. -f1)
[ "$drv" -ge "$DRIVER_MIN" ] || { echo "PREFLIGHT FAIL: driver $drv < $DRIVER_MIN for cu126"; exit 2; }
nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv,noheader
python - <<'PY'
import torch
assert torch.cuda.is_available(), "no CUDA"
x = torch.randn(256, 256, device="cuda", dtype=torch.bfloat16); (x @ x).sum().item()
print("torch", torch.__version__, "cuda", torch.version.cuda, "gpus", torch.cuda.device_count(), "bf16 ok")
PY
free_gb=$(df -BG --output=avail "$SAVIER_ROOT" | tail -1 | tr -dc 0-9)
[ "$free_gb" -ge "${MIN_FREE_GB:-20}" ] || { echo "PREFLIGHT FAIL: only ${free_gb} GB free under $SAVIER_ROOT (need ${MIN_FREE_GB:-20})"; exit 2; }
if [ "${NEEDS_REFS:-0}" = 1 ]; then python scripts/verify_ref_freeze.py; fi
echo "== preflight ok"
