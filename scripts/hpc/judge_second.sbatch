#!/bin/bash
# Second judge on the hand-labelled sample (scripts/judge_second.py): 240 questions, one 8B model in bf16, one GPU.
#   JUDGE_MODEL_DIR=<folder of Qwen3-VL-8B-Instruct> sbatch scripts/hpc/judge_second.sbatch [bundle, default runs/judge2]
# The model folder is only read. The weights go through the page cache first (scripts/hpc/warm.sh; exit 3 on slow NFS).
#SBATCH --job-name=savier-judge2
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:45:00
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
BUNDLE="${1:-runs/judge2}"
[ -f "${JUDGE_MODEL_DIR:?set JUDGE_MODEL_DIR}/config.json" ] || { echo "FAIL: no model in $JUDGE_MODEL_DIR (visible on this node?)"; exit 2; }
[ -f "$BUNDLE/items.json" ] || { echo "FAIL: no $BUNDLE/items.json"; exit 2; }
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 10 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
bash scripts/hpc/warm.sh "$JUDGE_MODEL_DIR"
python -u scripts/judge_second.py run --bundle "$BUNDLE" --model "$JUDGE_MODEL_DIR"
