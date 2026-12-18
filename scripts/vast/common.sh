# Fallback only (the HPC cluster is the default; renting needs the user's go-ahead). Sourced by scripts/vast/*.sh:
# one rented GPU (>= 80 GB), no Slurm. Reuses the HPC env/preflight with another root.
export SAVIER_ALLOW_ANY_GPU="${SAVIER_ALLOW_ANY_GPU:-1}"                 # not an A100 40 GB; the 80 GB check is below
export SAVIER_ROOT="${SAVIER_ROOT:-/workspace/savier-multi}"
source "$(dirname "${BASH_SOURCE[0]}")/../hpc/preflight.sh"        # set -euo pipefail, venv, offline HF, git clean, driver, disk
mem=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
[ "$mem" -ge 79000 ] || { echo "PREFLIGHT FAIL: GPU has ${mem} MiB, need an 80 GB card (Mistral bf16 ~48 GB on one GPU)"; exit 2; }
TAG="$(basename "$0" .sh)-$(date +%Y%m%d-%H%M%S)"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 60 > "$LOGS/gpu-$TAG.csv" &
GPULOG=$!; trap 'kill $GPULOG 2>/dev/null || true' EXIT
exec > >(tee -a "$LOGS/$TAG.log") 2>&1                               # everything below is also logged
echo "== log: $LOGS/$TAG.log"
