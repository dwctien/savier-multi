#!/bin/bash
# First command on a rented machine, once the code is there and before uploading data: is it worth keeping? One A100 80 GB, driver, RAM, free disk, download speed
# from Hugging Face (200 MB of a public file, not kept). Exits 1 if anything fails: destroy the machine and take another.
# Limits (env): MIN_DISK_GIB 150 = weights 111 + venv peak 12 + 25 spare; MIN_RAM_GIB 64 (FLUX CPU offload); MIN_HF_MBPS 20 (~1.6 h for the weights).
source "$(dirname "$0")/lib.sh"
bad=0
row() { local s=ok; [ "$1" = 1 ] || { s=FAIL; bad=1; }; printf '%-5s %s\n' "$s" "$2"; }
ge() { [ "${1:-0}" -ge "$2" ] && echo 1 || echo 0; }
gpus=$(nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits)
IFS=, read -r name mem drv <<< "$(head -1 <<< "$gpus")"; mem=$(tr -dc 0-9 <<< "$mem"); drv=$(tr -d ' ' <<< "$drv")
n=$(wc -l <<< "$gpus")
row "$([ "$n" -eq 1 ] && echo 1 || echo 0)" "GPU count $n (need 1)"
row "$([[ "$name" == *A100* ]] && echo 1 || echo 0)" "GPU $name (need A100)"
row "$(ge "$mem" 79000)" "GPU memory $mem MiB (need 79000)"
row "$(ge "${drv%%.*}" "$DRIVER_MIN")" "driver $drv (need $DRIVER_MIN)"
ram=$(awk '/^MemTotal/ { print int($2 / 1048576) }' "${MEMINFO:-/proc/meminfo}")
row "$(ge "$ram" "${MIN_RAM_GIB:-64}")" "RAM $ram GiB (need ${MIN_RAM_GIB:-64})"
free=$(free_gib)
row "$(ge "$free" "${MIN_DISK_GIB:-150}")" "free disk $free GiB under $SAVIER_ROOT (need ${MIN_DISK_GIB:-150})"
bps=$(curl -sSL --max-time 120 -r 0-209715199 -o /dev/null -w '%{speed_download}' \
      https://huggingface.co/madebyollin/sdxl-vae-fp16-fix/resolve/main/diffusion_pytorch_model.safetensors) || true
mbps=$(awk -v b="${bps:-0}" 'BEGIN { print int(b / 1e6) }')
row "$(ge "$mbps" "${MIN_HF_MBPS:-20}")" "Hugging Face download $mbps MB/s (need ${MIN_HF_MBPS:-20})"
[ "$bad" = 0 ] || { echo "CHECK FAIL: destroy this machine"; exit 1; }
mark_done "CHECK_DONE"
