# Sourced by scripts/hpc/submit_*.sh (login node). Provides:
#   submit <sbatch args...>   prints "<jobid>"; with DRY_RUN=1 (or --dry-run) prints the sbatch command to stderr and a fake id
# NODELIST: node pin passed to every job (default gpu01: fastest NFS reads measured and 957 GB RAM for the page
#   cache; not yet measured for this repo). NODELIST= (empty) removes the pin.
# The cluster runs at most 2 jobs per account safely (a 3rd running job was cancelled); the account is shared with
# other projects, so submission refuses while the account has jobs in the queue unless ALLOW_BUSY=1.
set -euo pipefail
NODELIST="${NODELIST-gpu01}"
DRY_RUN="${DRY_RUN:-0}"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."                     # repository root (= $REPO on the cluster)
if [ "$DRY_RUN" = 1 ]; then
  _fake_ctr=$(mktemp); echo 1000 > "$_fake_ctr"; trap 'rm -f "$_fake_ctr"' EXIT   # ids survive $(...) subshells
  sbatch() { local id=$(( $(cat "$_fake_ctr") + 1 )); echo "$id" > "$_fake_ctr"
             echo "[$id] sbatch $*" | sed 's/--parsable //' >&2; echo "$id"; }
else
  source scripts/hpc/env.sh                                   # creates $LOGS, which Slurm needs before the job starts
  n=$(squeue -u "$USER" -h | wc -l)
  [ "$n" -eq 0 ] || [ "${ALLOW_BUSY:-0}" = 1 ] || {
    echo "account already has $n job(s) in the queue (squeue -u \$USER); at most 2 may run at once. ALLOW_BUSY=1 to submit anyway"; exit 1; }
fi
PIN=(); [ -z "$NODELIST" ] || PIN=(--nodelist="$NODELIST")
DEP_OPTS=(--kill-on-invalid-dep=yes)                           # a failed parent cancels its dependents
submit() { sbatch --parsable "${PIN[@]}" "$@" | tail -1 | cut -d";" -f1; }
