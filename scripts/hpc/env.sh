# Sourced by every HPC script. All paths live under /media02 (never /home), one folder per project.
# Override SAVIER_ROOT before sourcing if your storage area differs.
export SAVIER_ROOT="${SAVIER_ROOT:-/media02/$USER/savier-multi}"
export REPO="$SAVIER_ROOT/repo"                 # git clone of this repository
export VENV="$SAVIER_ROOT/venv-cu124"            # torch 2.6.0+cu124: needs driver >= 525 (CUDA 12.x minor-version compatibility)
export DRIVER_MIN=525
# Model cache of this project. Not taken from a generic HF_HOME: the cluster login profile sets one for every user.
# Point SAVIER_HF_HOME at another copy only if you decided to share it (read-only use).
export HF_HOME="${SAVIER_HF_HOME:-$SAVIER_ROOT/hf}"
export HF_HUB_CACHE="$HF_HOME/hub"
export UV_CACHE_DIR="$SAVIER_ROOT/cache/uv"
export PIP_CACHE_DIR="$SAVIER_ROOT/cache/pip"
export XDG_CACHE_HOME="$SAVIER_ROOT/cache/xdg"
export TORCH_HOME="$SAVIER_ROOT/cache/torch"
export TMPDIR="$SAVIER_ROOT/tmp"
export LOGS="$SAVIER_ROOT/slurm_logs"            # must exist before sbatch (Slurm does not create it)
export UV_LINK_MODE=copy
export PYTHONUTF8=1
free_gib() { df -BG --output=avail "$SAVIER_ROOT" | tail -1 | tr -dc 0-9; }   # free GiB of the disk that holds SAVIER_ROOT
hub_dir() { echo "$HF_HUB_CACHE/models--${1//\//--}"; }   # HF repo id -> its cache folder
[ -n "${SAVIER_HF_HOME:-}" ] || mkdir -p "$HF_HUB_CACHE"   # never write into a shared copy
mkdir -p "$UV_CACHE_DIR" "$PIP_CACHE_DIR" "$XDG_CACHE_HOME" "$TORCH_HOME" "$TMPDIR" "$LOGS"
