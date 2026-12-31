#!/bin/bash
# Rented machine, inside tmux: uv + the venv of scripts/hpc/setup_env.sh (same pinned versions as the cluster).
source "$(dirname "$0")/lib.sh"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh      # into ~/.local/bin, already on PATH (lib.sh)
bash "$REPO/scripts/hpc/setup_env.sh"
mark_done "SETUP_DONE"
