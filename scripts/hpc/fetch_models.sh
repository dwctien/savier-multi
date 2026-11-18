#!/bin/bash
# Login node, once: download every model the pilot needs into $HF_HOME (~120 GB, resumable).
# Mistral-Small-3.1 and FLUX.1-dev are gated: accept their licences on huggingface.co with your account first.
# The token is read without echo, never written to disk; revoke it when done.
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$VENV/bin/activate"
read -r -s -p "HF read-only token: " HF_TOKEN; echo; export HF_TOKEN
dl() { hf download "$@" --max-workers 4; }
dl mistralai/Mistral-Small-3.1-24B-Instruct-2503 --exclude "consolidated.safetensors"          # HF-format shards only
dl stabilityai/stable-diffusion-xl-base-1.0 --include "*.json" "*.txt" "*/model.safetensors" "unet/diffusion_pytorch_model.safetensors"
dl madebyollin/sdxl-vae-fp16-fix --include "*.json" "diffusion_pytorch_model.safetensors"
dl h94/IP-Adapter --include "sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors" "models/image_encoder/*"
dl black-forest-labs/FLUX.1-dev --exclude "flux1-dev.safetensors" "ae.safetensors" "*.jpg" "*.png"   # diffusers folders only
dl XLabs-AI/flux-ip-adapter --include "ip_adapter.safetensors"
dl openai/clip-vit-large-patch14 --exclude "*.bin" "*.msgpack" "*.h5"
dl Qwen/Qwen2.5-VL-7B-Instruct
unset HF_TOKEN
du -sh "$HF_HUB_CACHE"
echo "FETCH_DONE"
