#!/bin/bash
# Smoke test before the first real job (needs the venv and the sdxl group): preflight (A100, driver, bf16, disk),
# NFS read speed on a 2 GB sample of the SDXL unet, and a timed bf16 matmul. Usage: sbatch scripts/hpc/smoke.sbatch
# A second run on the same node may read from the page cache and report a much higher speed.
#SBATCH --job-name=savier-smoke
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:15:00
#SBATCH --nodelist=gpu01
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 10 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
echo "== node $(hostname) · $(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader)"
unet=$(ls "$(hub_dir stabilityai/stable-diffusion-xl-base-1.0)"/snapshots/*/unet/diffusion_pytorch_model*.safetensors | head -1)
WARM_MAX_MB=2048 bash scripts/hpc/warm.sh "$unet" || echo "SMOKE: warm.sh exit $? (slow NFS on $(hostname))"
python - <<'PY'
import time, torch
x = torch.randn(8192, 8192, device="cuda", dtype=torch.bfloat16)
for _ in range(3): x @ x
torch.cuda.synchronize(); t = time.time(); n = 20
for _ in range(n): x @ x
torch.cuda.synchronize(); dt = time.time() - t
print(f"bf16 matmul 8192^2: {2 * 8192**3 * n / dt / 1e12:.0f} TFLOP/s")
PY
echo "SMOKE_DONE"
