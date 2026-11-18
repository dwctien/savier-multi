#!/bin/bash
# One generator stage (gen0 or gen1) on 1 GPU. Usage:
#   sbatch --time=02:00:00 scripts/hpc/gen.sbatch gen0 --out runs/p1/sdxl_s5000 --backend sdxl ...
#   sbatch --time=01:00:00 scripts/hpc/gen.sbatch gen1 --out runs/p1/sdxl_s5000
# FLUX runs with model CPU offload (as in the paper), hence the RAM request.
#SBATCH --job-name=savier-gen
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
export MIN_FREE_GB="${MIN_FREE_GB:-3}"         # a gen job writes < 1 GB of images; the HPC disk is tight (~25 GB)
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 60 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
python -u scripts/run_staged.py "$@"
