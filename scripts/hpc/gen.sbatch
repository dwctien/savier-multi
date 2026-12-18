#!/bin/bash
# One generator stage (gen0 or gen1) on 1 GPU. Usage:
#   sbatch --time=02:00:00 scripts/hpc/gen.sbatch gen0 --out runs/p1/sdxl_s5000 --backend sdxl ...
#   sbatch --time=01:00:00 scripts/hpc/gen.sbatch gen1 --out runs/p1/sdxl_s5000
# FLUX runs with model CPU offload (as in the paper), hence the RAM request.
# The weights of the backend (--backend, or run.json of the first --out for gen1) are read into the page cache
# first (scripts/hpc/warm.sh); the job stops with exit 3 if the node reads NFS too slowly.
#SBATCH --job-name=savier-gen
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --exclude=gpu04
#SBATCH --output=/media02/%u/savier-multi/slurm_logs/%x-%j.out
export MIN_FREE_GB="${MIN_FREE_GB:-3}"         # a gen job writes < 1 GB of images
source "${SAVIER_REPO:-/media02/$USER/savier-multi/repo}/scripts/hpc/preflight.sh"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l 60 > "$LOGS/gpu-${SLURM_JOB_ID}.csv" &
backend=""; out=""; prev=""
for a in "$@"; do
  [ "$prev" = --backend ] && backend="$a"; [ "$prev" = --out ] && [ -z "$out" ] && out="$a"; prev="$a"
done
[ -n "$backend" ] || backend=$(python -c "import json,sys; print(json.load(open(sys.argv[1] + '/run.json'))['backend'])" "$out")
case "$backend" in
  sdxl) warm=(stabilityai/stable-diffusion-xl-base-1.0 madebyollin/sdxl-vae-fp16-fix h94/IP-Adapter) ;;
  flux) warm=(black-forest-labs/FLUX.1-dev XLabs-AI/flux-ip-adapter openai/clip-vit-large-patch14) ;;
  *) echo "unknown backend '$backend'"; exit 2 ;;
esac
bash scripts/hpc/warm.sh $(for r in "${warm[@]}"; do hub_dir "$r"; done)
python -u scripts/run_staged.py "$@"
