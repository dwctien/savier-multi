#!/bin/bash
# LLM stage: Mistral-Small-3.1-24B bf16 (~48 GB) split over 2 x A100 40 GB with device_map="auto".
# Several run dirs share one model load. Usage:
#   sbatch scripts/hpc/llm.sbatch --out runs/p1/sdxl_s5000 --out runs/p1/flux_s5000 ...
# Resubmitting the same command resumes: finished prompts are skipped.
# The Mistral shards are read into the page cache first (scripts/hpc/warm.sh; exit 3 on slow NFS).
#SBATCH --job-name=savier-llm
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=12
#SBATCH --mem=120G
#SBATCH --time=08:00:00
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
nvidia-smi --query-gpu=timestamp,index,utilization.gpu,memory.used --format=csv -l 60 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
bash scripts/hpc/warm.sh "$(hub_dir mistralai/Mistral-Small-3.1-24B-Instruct-2503)"
python -u scripts/run_staged.py llm --llm-device auto "$@"
