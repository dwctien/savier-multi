#!/bin/bash
# Rented machine, inside tmux: model weights through scripts/hpc/fetch_models.sh, with the disk check on this machine's free space.
#   bash scripts/vast/fetch.sh [sdxl mistral flux qwen]     # default: all four (~111 GiB); resumable
# Asks for the HF token (read-only, not echoed, not stored) when a gated group (mistral, flux) needs it.
source "$(dirname "$0")/lib.sh"
groups=("$@"); [ ${#groups[@]} -gt 0 ] || groups=(sdxl mistral flux qwen)
bash "$REPO/scripts/hpc/fetch_models.sh" "${groups[@]}"
mark_done "FETCH_DONE ${groups[*]}"
