# Sourced by the GPU scripts (parity.sh, chain.sh, pilot.sh): lib.sh, then the HPC preflight (venv, offline HF, clean git, driver,
# A100, bf16, disk), then the checks for this setup: exactly one 80 GB card. SAVIER_ALLOW_ANY_GPU=1 accepts another card than an A100.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
source "$(dirname "${BASH_SOURCE[0]}")/../hpc/preflight.sh"
mems=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits)
[ "$(wc -l <<< "$mems")" -eq 1 ] || { echo "PREFLIGHT FAIL: more than one GPU; the pilot is defined on one (device_map=auto would split Mistral)"; exit 2; }
[ "$(tr -dc 0-9 <<< "$mems")" -ge 79000 ] || { echo "PREFLIGHT FAIL: GPU has ${mems} MiB, need an 80 GB card (Mistral bf16 ~48 GB on one GPU)"; exit 2; }
GPU_CSV="$LOGS/gpu-$TAG.csv"
nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used --format=csv -l "${GPU_LOG_S:-60}" > "$GPU_CSV" & GPULOG=$!
