#!/bin/bash
# Login node, inside tmux: download model weights into $HF_HUB_CACHE, one group at a time (resumable). Usage:
#   bash scripts/hpc/fetch_models.sh sdxl mistral     # batch 1 (parity)
#   bash scripts/hpc/fetch_models.sh qwen flux        # batch 2 (pilot), only after the parity report was read
# Groups and sizes (GiB, from the HF API on 2026-11-18):
#   sdxl      16.4   SDXL base with the fp32 files the paper loaded + fp16-fix VAE + IP-Adapter Plus + ViT-H encoder
#   mistral   44.8   Mistral-Small-3.1-24B, HF-format shards (gated: accept the licence on huggingface.co first)
#   qwen      15.5   Qwen2.5-VL-7B-Instruct (evaluation)
#   flux      33.9   FLUX.1-dev diffusers folders (gated) + XLabs IP-Adapter + CLIP ViT-L/14 encoder
#   sdxl-fp16 10.0   SDXL fp16 files instead (run_staged.py --sdxl-variant fp16); not used for parity or the pilot
# Before each group: the account usage (du -sBG over $QUOTA_DIR, hidden folders included; the quota counts every
# project of the account) plus what the group still needs must stay <= QUOTA_SOFT_GIB - QUOTA_MARGIN_GIB
# (160 - 10: room for the venv peak and logs), otherwise it stops. FORCE=1 skips this check: only when you decided so.
# On a rented machine (scripts/vast/fetch.sh sets DISK_CHECK=df) there is no quota: what the group still needs plus
# DISK_MARGIN_GIB (25: images, logs, the 20 GB that preflight.sh wants free) must fit in the free space of the disk.
# The HF token is asked only for gated groups, read without echo, never written to disk; revoke it when done.
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$VENV/bin/activate"
[ $# -ge 1 ] || { sed -n '2,16p' "$0"; exit 1; }
[ -z "${SAVIER_HF_HOME:-}" ] || { echo "SAVIER_HF_HOME is set (shared copy, read-only): not downloading into it"; exit 1; }
DISK_CHECK="${DISK_CHECK:-quota}"; DISK_MARGIN_GIB="${DISK_MARGIN_GIB:-25}"
QUOTA_DIR="${QUOTA_DIR:-/media02/${USER:-}}"; QUOTA_SOFT_GIB="${QUOTA_SOFT_GIB:-160}"; QUOTA_MARGIN_GIB="${QUOTA_MARGIN_GIB:-10}"
[[ "$DISK_CHECK" == quota || "$DISK_CHECK" == df ]] || { echo "DISK_CHECK must be quota or df"; exit 1; }
declare -A SIZE=([sdxl-fp16]=10.0 [sdxl]=16.4 [mistral]=44.8 [flux]=33.9 [qwen]=15.5)
declare -A REPOS=([sdxl-fp16]="stabilityai/stable-diffusion-xl-base-1.0 madebyollin/sdxl-vae-fp16-fix h94/IP-Adapter"
                  [sdxl]="stabilityai/stable-diffusion-xl-base-1.0 madebyollin/sdxl-vae-fp16-fix h94/IP-Adapter"
                  [mistral]="mistralai/Mistral-Small-3.1-24B-Instruct-2503"
                  [flux]="black-forest-labs/FLUX.1-dev XLabs-AI/flux-ip-adapter openai/clip-vit-large-patch14"
                  [qwen]="Qwen/Qwen2.5-VL-7B-Instruct")
for g in "$@"; do [ -n "${SIZE[$g]:-}" ] || { echo "unknown group: $g (sdxl mistral qwen flux sdxl-fp16)"; exit 1; }; done
echo "recommended order: sdxl -> mistral (parity), then qwen, flux after the parity report"

# snapshot_download with pattern lists. Not `hf download --include A B`: since huggingface-hub 1.x each --include takes
# ONE pattern and the rest are read as file names (then --include is ignored), which silently skipped files.
dl() {   # dl <repo> <allow-patterns JSON or null> <ignore-patterns JSON or null>
  python -c 'import json, sys
from huggingface_hub import snapshot_download
repo, allow, ignore = sys.argv[1], json.loads(sys.argv[2]), json.loads(sys.argv[3])
print("downloaded", repo, "->", snapshot_download(repo, allow_patterns=allow, ignore_patterns=ignore, max_workers=4), flush=True)' "$@"
}
ipa() { dl h94/IP-Adapter '["sdxl_models/ip-adapter-plus_sdxl_vit-h.safetensors", "models/image_encoder/*.json",
                            "models/image_encoder/model.safetensors"]' null; }   # not the duplicate pytorch_model.bin
have_mib() {   # MiB already in the cache for the given repos (a resumed download needs only the rest)
  local t=0 r d  # -L: recent huggingface-hub keeps the data in a shared hub/blobs, only symlinks in each repo folder
  for r in "$@"; do d=$(hub_dir "$r"); [ -d "$d" ] && t=$((t + $(du -sLBM "$d" | cut -f1 | tr -dc 0-9))); done
  echo "$t"
}
for g in "$@"; do
  need=$(python -c "import math; print(max(0, math.ceil(${SIZE[$g]} - $(have_mib ${REPOS[$g]}) / 1024)))")
  if [ "$DISK_CHECK" = df ]; then
    free=$(free_gib)
    echo "== $g: needs ~${need} GiB more; ${free} GiB free under $SAVIER_ROOT; margin ${DISK_MARGIN_GIB} GiB"
    if [ $((need + DISK_MARGIN_GIB)) -gt "$free" ] && [ "${FORCE:-0}" != 1 ]; then
      echo "NOT ENOUGH DISK for $g (${need} + ${DISK_MARGIN_GIB} > ${free} GiB), stopping before download"; exit 2
    fi
  else
    used=$(du -sBG "$QUOTA_DIR" 2>/dev/null | cut -f1 | tr -dc 0-9)
    limit=$((QUOTA_SOFT_GIB - QUOTA_MARGIN_GIB))
    echo "== $g: needs ~${need} GiB more; account uses ${used} GiB of $QUOTA_DIR; limit ${limit} GiB (soft quota ${QUOTA_SOFT_GIB} - ${QUOTA_MARGIN_GIB})"
    if [ $((used + need)) -gt "$limit" ] && [ "${FORCE:-0}" != 1 ]; then
      echo "NOT ENOUGH QUOTA for $g (${used} + ${need} > ${limit} GiB), stopping before download"; exit 2
    fi
  fi
  if [[ "$g" == mistral || "$g" == flux ]] && [ -z "${HF_TOKEN:-}" ]; then
    read -r -s -p "HF read-only token: " HF_TOKEN; echo; export HF_TOKEN
  fi
  t0=$SECONDS; before=$(have_mib ${REPOS[$g]})
  # vae_1_0 is never used (the fp16-fix VAE replaces vae/), but offline diffusers (0.43, hub 2.8) builds the expected
  # file list from the cached repo tree and refuses the snapshot without it; seen on the cluster for sdxl, fp16 by analogy.
  case "$g" in
    sdxl-fp16) dl stabilityai/stable-diffusion-xl-base-1.0 '["*.json", "*.txt", "*/model.fp16.safetensors",
                                                             "unet/diffusion_pytorch_model.fp16.safetensors",
                                                             "vae_1_0/diffusion_pytorch_model.fp16.safetensors"]' null
               dl madebyollin/sdxl-vae-fp16-fix '["*.json", "diffusion_pytorch_model.safetensors"]' null; ipa ;;
    sdxl)      dl stabilityai/stable-diffusion-xl-base-1.0 '["*.json", "*.txt", "*/model.safetensors",
                                                             "unet/diffusion_pytorch_model.safetensors",
                                                             "vae_1_0/diffusion_pytorch_model.safetensors"]' null
               dl madebyollin/sdxl-vae-fp16-fix '["*.json", "diffusion_pytorch_model.safetensors"]' null; ipa ;;
    mistral)   dl mistralai/Mistral-Small-3.1-24B-Instruct-2503 null '["consolidated.safetensors"]' ;;  # HF-format shards only
    flux)      dl black-forest-labs/FLUX.1-dev null '["flux1-dev.safetensors", "ae.safetensors", "*.jpg", "*.png"]'  # diffusers folders
               dl XLabs-AI/flux-ip-adapter '["ip_adapter.safetensors"]' null
               dl openai/clip-vit-large-patch14 null '["*.bin", "*.msgpack", "*.h5"]' ;;
    qwen)      dl Qwen/Qwen2.5-VL-7B-Instruct null null ;;
  esac
  got=$(( $(have_mib ${REPOS[$g]}) - before )); dt=$((SECONDS - t0))
  echo "== $g done: ${got} MiB in ${dt} s ($( [ "$dt" -gt 0 ] && echo $((got / dt)) || echo -) MiB/s)"
done
unset HF_TOKEN
du -sh "$HF_HUB_CACHE"
if [ "$DISK_CHECK" = df ]; then echo "disk: $(free_gib) GiB free under $SAVIER_ROOT"
else echo "account: $(du -sBG "$QUOTA_DIR" | cut -f1) of soft ${QUOTA_SOFT_GIB} GiB"; fi
echo "FETCH_DONE $*"
