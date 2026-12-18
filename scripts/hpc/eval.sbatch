#!/bin/bash
# Entity-level evaluation (Qwen2.5-VL-7B judge, contract v3). Usage:
#   sbatch scripts/hpc/eval.sbatch --images runs/p1/images.json --pair I0:I1 --pair I0:refs_only -o runs/p1/metrics_multi
# The Qwen weights are read into the page cache first (scripts/hpc/warm.sh; exit 3 on slow NFS).
#SBATCH --job-name=savier-eval
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 60 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
# optional: build the image list first (MANIFEST_FROM="--out runs/p1/a --out runs/p1/b", IMAGES=runs/p1/images.json)
if [ -n "${MANIFEST_FROM:-}" ]; then python -u scripts/run_staged.py manifest $MANIFEST_FROM -o "$IMAGES"; fi
bash scripts/hpc/warm.sh "$(hub_dir Qwen/Qwen2.5-VL-7B-Instruct)"
python -u scripts/eval_multi.py score --judge qwen "$@"
