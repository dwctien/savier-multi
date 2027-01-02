#!/bin/bash
# Second judge on ALL questions of the pilot (scripts/judge_second.py run-all): one 8B model in bf16, one GPU, about 0.5 s per question.
#   JUDGE_MODEL_DIR=<folder of Qwen3-VL-8B-Instruct> sbatch scripts/hpc/judge_second_all.sbatch [bundle] [image folder ...]
# Answers are appended one by one to <bundle>/answers.jsonl: a job that was cut off continues there.
# Images are checked (sha256) before the model is loaded. The model folder is only read.
#SBATCH --job-name=savier-judge2all
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
BUNDLE="${1:-runs/judge2_all}"; shift || true
[ $# -gt 0 ] || set -- runs/judge2/img "$BUNDLE/img"
[ -f "${JUDGE_MODEL_DIR:?set JUDGE_MODEL_DIR}/config.json" ] || { echo "FAIL: no model in $JUDGE_MODEL_DIR (visible on this node?)"; exit 2; }
python scripts/judge_second.py run-all --bundle "$BUNDLE" --images "$@" --model "$JUDGE_MODEL_DIR" --limit 0    # checks the input only
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 10 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
bash scripts/hpc/warm.sh "$JUDGE_MODEL_DIR"
python -u scripts/judge_second.py run-all --bundle "$BUNDLE" --images "$@" --model "$JUDGE_MODEL_DIR"
