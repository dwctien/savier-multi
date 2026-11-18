#!/bin/bash
# Download model weights into $HF_HUB_CACHE, one group at a time (resumable). Usage:
#   bash scripts/hpc/fetch_models.sh sdxl-fp16          # HPC (~10.5 GB): run_staged.py ... --sdxl-variant fp16
#   bash scripts/hpc/fetch_models.sh mistral flux qwen  # vast.ai (~101 GB)
# Groups and sizes (GB, from the HF API on 2026-11-18):
#   sdxl-fp16 10.5   SDXL fp16 files + fp16-fix VAE + IP-Adapter Plus + ViT-H encoder (safetensors only)
#   sdxl      17.3   same, with the fp32 SDXL files the paper loaded (no --sdxl-variant)
#   mistral   48.1   Mistral-Small-3.1-24B, HF-format shards (gated: accept the licence on huggingface.co first)
#   flux      36.4   FLUX.1-dev diffusers folders (gated) + XLabs IP-Adapter + CLIP ViT-L/14 encoder
#   qwen      16.6   Qwen2.5-VL-7B-Instruct (evaluation)
# Refuses to start a group when free space < what is still missing + 2 GB. The HF token is asked only for gated
# groups, read without echo, never written to disk; revoke it when done.
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$VENV/bin/activate"
[ $# -ge 1 ] || { sed -n '2,12p' "$0"; exit 1; }
declare -A SIZE=([sdxl-fp16]=10.5 [sdxl]=17.3 [mistral]=48.1 [flux]=36.4 [qwen]=16.6)
declare -A REPOS=([sdxl-fp16]="stabilityai/stable-diffusion-xl-base-1.0 madebyollin/sdxl-vae-fp16-fix h94/IP-Adapter"
                  [sdxl]="stabilityai/stable-diffusion-xl-base-1.0 madebyollin/sdxl-vae-fp16-fix h94/IP-Adapter"
                  [mistral]="mistralai/Mistral-Small-3.1-24B-Instruct-2503"
                  [flux]="black-forest-labs/FLUX.1-dev XLabs-AI/flux-ip-adapter openai/clip-vit-large-patch14"
                  [qwen]="Qwen/Qwen2.5-VL-7B-Instruct")
for g in "$@"; do [ -n "${SIZE[$g]:-}" ] || { echo "unknown group: $g (sdxl-fp16 sdxl mistral flux qwen)"; exit 1; }; done

dl() { hf download "$@" --max-workers 4; }
ipa() { dl h94/IP-Adapter --include "sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors" "models/image_encoder/*.json" \
                                     "models/image_encoder/model.safetensors"; }        # not the duplicate pytorch_model.bin
have_gb() {   # GB already in the cache for the given repos (a resumed download needs only the rest)
  local t=0 r d
  for r in "$@"; do d="$HF_HUB_CACHE/models--${r//\//--}"; [ -d "$d" ] && t=$((t + $(du -sBM "$d" | cut -f1 | tr -dc 0-9))); done
  echo "$((t / 1000))"
}
for g in "$@"; do
  need=$(python -c "import math; print(max(0, math.ceil(${SIZE[$g]} - $(have_gb ${REPOS[$g]}))) + 2)")
  free=$(df -BG --output=avail "$HF_HUB_CACHE" | tail -1 | tr -dc 0-9)
  echo "== $g: needs ~${need} GB more (incl. 2 GB margin), ${free} GB free"
  [ "$free" -ge "$need" ] || { echo "NOT ENOUGH DISK for $g, stopping before download"; exit 2; }
  if [[ "$g" == mistral || "$g" == flux ]] && [ -z "${HF_TOKEN:-}" ]; then
    read -r -s -p "HF read-only token: " HF_TOKEN; echo; export HF_TOKEN
  fi
  case "$g" in
    sdxl-fp16) dl stabilityai/stable-diffusion-xl-base-1.0 --include "*.json" "*.txt" "*/model.fp16.safetensors" \
                                                                     "unet/diffusion_pytorch_model.fp16.safetensors"
               dl madebyollin/sdxl-vae-fp16-fix --include "*.json" "diffusion_pytorch_model.safetensors"; ipa ;;
    sdxl)      dl stabilityai/stable-diffusion-xl-base-1.0 --include "*.json" "*.txt" "*/model.safetensors" \
                                                                     "unet/diffusion_pytorch_model.safetensors"
               dl madebyollin/sdxl-vae-fp16-fix --include "*.json" "diffusion_pytorch_model.safetensors"; ipa ;;
    mistral)   dl mistralai/Mistral-Small-3.1-24B-Instruct-2503 --exclude "consolidated.safetensors" ;;  # HF-format shards only
    flux)      dl black-forest-labs/FLUX.1-dev --exclude "flux1-dev.safetensors" "ae.safetensors" "*.jpg" "*.png"   # diffusers folders
               dl XLabs-AI/flux-ip-adapter --include "ip_adapter.safetensors"
               dl openai/clip-vit-large-patch14 --exclude "*.bin" "*.msgpack" "*.h5" ;;
    qwen)      dl Qwen/Qwen2.5-VL-7B-Instruct ;;
  esac
done
unset HF_TOKEN
du -sh "$HF_HUB_CACHE"
echo "FETCH_DONE $*"
