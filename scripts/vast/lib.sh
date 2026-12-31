# Sourced first by every scripts/vast/*.sh (one rented machine, no Slurm). Sets the paths of the rented disk, logs everything to
# $LOGS/<script>-<time>.log and leaves one status file when the script ends:
#   $SAVIER_ROOT/status/<script>.DONE     the script reached mark_done and exited 0
#   $SAVIER_ROOT/status/<script>.FAILED   anything else (error, failed check, Ctrl-C, kill)
# Neither file = still running, or the machine died: always wait with a time limit.
set -euo pipefail
export USER="${USER:-$(id -un)}"                                     # often unset in containers
export SAVIER_ROOT="${SAVIER_ROOT:-/workspace/savier-multi}"
export DISK_CHECK="${DISK_CHECK:-df}"                                # the free space of this disk, not the cluster quota
export PATH="$HOME/.local/bin:$PATH"                                 # uv; a fresh tmux shell does not have it
source "$(dirname "${BASH_SOURCE[0]}")/../hpc/env.sh"
NAME="$(basename "$0" .sh)"; TAG="$NAME-$(date +%Y%m%d-%H%M%S)"
STATUS="$SAVIER_ROOT/status"; mkdir -p "$STATUS"
rm -f "${STATUS:?}/${NAME:?}.DONE" "${STATUS:?}/${NAME:?}.FAILED"    # status of the previous run of this script
DONE_MSG=""; GPULOG=""
on_exit() {
  local rc=$?; trap - EXIT
  [ -z "$GPULOG" ] || kill "$GPULOG" 2>/dev/null || true
  if [ "$rc" -eq 0 ] && [ -n "$DONE_MSG" ]; then
    echo "$(date -u +%FT%TZ) $DONE_MSG" > "$STATUS/$NAME.DONE"
  else
    echo "$(date -u +%FT%TZ) exit $rc, log $LOGS/$TAG.log" > "$STATUS/$NAME.FAILED"
    echo "== FAILED (exit $rc): $STATUS/$NAME.FAILED"
    [ "$rc" -ne 0 ] || rc=1
  fi
  exit "$rc"
}
trap on_exit EXIT
trap 'exit 130' INT; trap 'exit 143' TERM; trap 'exit 129' HUP
mark_done() { DONE_MSG="$*"; echo "$*"; }                            # call once, as the last command
exec > >(tee -a "$LOGS/$TAG.log") 2>&1
echo "== log: $LOGS/$TAG.log"
