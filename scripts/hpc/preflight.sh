# Sourced at the top of every job: fail in seconds instead of after a queue wait + model load.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
source "$VENV/bin/activate"
cd "$REPO"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1          # everything was downloaded on the login node
export USE_HUB_KERNELS=0    # transformers 5.27 + kernels 0.19 fetch hub kernels at generate time; offline that fails
echo "== $(date -u +%FT%TZ) UTC · job ${SLURM_JOB_ID:-local} on $(hostname) · commit $(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain --untracked-files=no)" ] && [ "${ALLOW_DIRTY:-0}" != 1 ]; then
  echo "PREFLIGHT FAIL: uncommitted changes in $REPO (set ALLOW_DIRTY=1 only for debugging)"; exit 2
fi
drv=$(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1 | cut -d. -f1)
[ "$drv" -ge "$DRIVER_MIN" ] || { echo "PREFLIGHT FAIL: driver $drv < $DRIVER_MIN for cu124"; exit 2; }
nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv,noheader
# Every allocated GPU must be an A100 with ~40 GB or more (the V100 32 GB node is excluded in the sbatch files;
# this catches a wrong allocation). SAVIER_ALLOW_ANY_GPU=1 skips the check (e.g. a rented machine).
if [ "${SAVIER_ALLOW_ANY_GPU:-0}" != 1 ]; then
  while IFS=, read -r name mem; do
    mem=$(echo "$mem" | tr -dc 0-9)
    [[ "$name" == *A100* ]] || { echo "PREFLIGHT FAIL: GPU '$name' is not an A100 (SAVIER_ALLOW_ANY_GPU=1 to override)"; exit 2; }
    [ "$mem" -ge 39000 ] || { echo "PREFLIGHT FAIL: GPU '$name' has ${mem} MiB < 39000"; exit 2; }
  done < <(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits)
fi
python - <<'PY'
import torch
assert torch.cuda.is_available(), "no CUDA"
x = torch.randn(256, 256, device="cuda", dtype=torch.bfloat16); (x @ x).sum().item()
print("torch", torch.__version__, "cuda", torch.version.cuda, "gpus", torch.cuda.device_count(), "bf16 ok")
PY
# df is the shared file system of the whole cluster, not the account quota: it only catches a full disk.
free_gb=$(df -BG --output=avail "$SAVIER_ROOT" | tail -1 | tr -dc 0-9)
[ "$free_gb" -ge "${MIN_FREE_GB:-20}" ] || { echo "PREFLIGHT FAIL: only ${free_gb} GB free under $SAVIER_ROOT (need ${MIN_FREE_GB:-20})"; exit 2; }
# The quota (soft 160 / hard 200 GiB) counts all projects of the account; check it on the login node with
# du -sBG /media02/$USER (too slow inside a job). Here only this project's size is printed.
echo "== disk: ${free_gb} GB free on the shared file system; $(du -sh "$SAVIER_ROOT" 2>/dev/null | cut -f1) used by $SAVIER_ROOT"
if [ "${NEEDS_REFS:-0}" = 1 ]; then python scripts/verify_ref_freeze.py; fi
echo "== preflight ok"
