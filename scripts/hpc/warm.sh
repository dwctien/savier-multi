#!/bin/bash
# Read model files sequentially into the page cache before python loads them (same node, inside the job).
#   bash scripts/hpc/warm.sh <file or dir>...      # a HF cache dir (models--org--name) reads its blobs once
# Why: /media02 is NFS; reads are slow on some nodes (a few MB/s) and a job whose GPU and CPU idle for 60 min is
# released. Prints MB/s about every 30 s and exits 3 if the average since start is below MIN_MBPS after the first
# 120 s (WARM_GRACE_S), so a slow node fails in minutes instead of idling. Env: MIN_MBPS (default 30), WARM_MAX_MB (stop after
# this many MB, for a speed sample; default 0 = read all), WARM_CHUNK_MB (default 64).
set -euo pipefail
MIN_MBPS="${MIN_MBPS:-30}"; GRACE_S="${WARM_GRACE_S:-120}"; MAX_MB="${WARM_MAX_MB:-0}"; CHUNK_MB="${WARM_CHUNK_MB:-64}"
[ $# -ge 1 ] || { sed -n '2,7p' "$0"; exit 1; }

files=()
for p in "$@"; do
  [ -e "$p" ] || { echo "WARM FAIL: not found: $p"; exit 2; }
  if [ -d "$p/blobs" ]; then p="$p/blobs"; fi             # HF hub cache: snapshot entries are symlinks to blobs
  while IFS= read -r f; do files+=("$f"); done < <(find -L "$p" -type f ! -name '*.lock' ! -name '*.incomplete' | sort)
done
[ ${#files[@]} -gt 0 ] || { echo "WARM FAIL: no files under $*"; exit 2; }

now() { date +%s.%N; }
mbps() { awk -v b="$1" -v t="$2" 'BEGIN { printf "%.1f", (t > 0 ? b / 1048576 / t : 0) }'; }
elapsed() { awk -v a="$1" -v b="$(now)" 'BEGIN { printf "%.1f", b - a }'; }

total=0; for f in "${files[@]}"; do total=$((total + $(stat -L -c %s "$f"))); done
echo "== warm: ${#files[@]} files, $((total / 1048576)) MB on $(hostname); MIN_MBPS=$MIN_MBPS"
t0=$(now); last=0; done_b=0; chunk=$((CHUNK_MB * 1048576))
for f in "${files[@]}"; do
  size=$(stat -L -c %s "$f"); k=0
  while [ $((k * chunk)) -lt "$size" ]; do
    dd if="$f" of=/dev/null bs="${CHUNK_MB}M" skip="$k" count=1 status=none
    k=$((k + 1)); done_b=$((done_b + (size - (k - 1) * chunk < chunk ? size - (k - 1) * chunk : chunk)))
    t=$(elapsed "$t0"); ti=${t%.*}
    if [ "$ti" -ge $((last + 30)) ]; then
      last=$ti; echo "   ${ti}s  $((done_b / 1048576))/$((total / 1048576)) MB  avg $(mbps "$done_b" "$t") MB/s"
    fi
    if [ "$ti" -ge "$GRACE_S" ] && awk -v v="$(mbps "$done_b" "$t")" -v m="$MIN_MBPS" 'BEGIN { exit !(v < m) }'; then
      echo "WARM FAIL: avg $(mbps "$done_b" "$t") MB/s < $MIN_MBPS after ${ti}s on $(hostname) (slow NFS?)"; exit 3
    fi
    if [ "$MAX_MB" -gt 0 ] && [ "$done_b" -ge $((MAX_MB * 1048576)) ]; then break 2; fi
  done
done
t=$(elapsed "$t0")
echo "WARM_DONE $((done_b / 1048576)) MB in ${t}s = $(mbps "$done_b" "$t") MB/s on $(hostname)"
