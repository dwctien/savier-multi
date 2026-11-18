#!/bin/bash
# Login node: SDXL half of P1-pilot = dev15 x sdxl x seeds {5000, 5001, 5002} (hybrid setup, HPC disk ~25 GB).
#   bash scripts/hpc/submit_pilot.sh gen0   # A, I0, refs-only        -> copy runs/p1/sdxl_s* to vast.ai for the llm stage
#   bash scripts/hpc/submit_pilot.sh gen1   # I1, after stage1.json files came back from vast.ai
# vast.ai runs: FLUX gen0/gen1, the llm stage for all six run dirs, and eval (docs/hpc_runbook.md).
# SDXL loads its fp16 weight files (--sdxl-variant fp16, pinned in run.json). Only run after protocol.md is locked.
set -euo pipefail
source "$(dirname "$0")/env.sh"; cd "$REPO"
grep -q "Trạng thái: KHÓA" research/experiments/P1-pilot/protocol.md || { echo "protocol not locked"; exit 1; }
stage="${1:-}"; [[ "$stage" == gen0 || "$stage" == gen1 ]] || { echo "usage: $0 gen0|gen1"; exit 1; }
COMMON=(--ids-file data/multi/dev15.txt --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json
        --contracts none --refs-dir data/reference_images_complex --refs-only-arm --sdxl-variant fp16)
jobs=()
for s in 5000 5001 5002; do
  o="runs/p1/sdxl_s${s}"
  if [ "$stage" = gen0 ]; then
    jobs+=("$(sbatch --parsable --export=ALL,NEEDS_REFS=1 --time=01:30:00 scripts/hpc/gen.sbatch gen0 --out "$o" --backend sdxl --seed "$s" "${COMMON[@]}")")
  else
    for pid in $(cat data/multi/dev15.txt); do
      [ -f "$o/$pid/stage1.json" ] || { echo "missing $o/$pid/stage1.json: copy the llm results back from vast.ai first"; exit 1; }
    done
    jobs+=("$(sbatch --parsable --export=ALL,NEEDS_REFS=1 --time=00:45:00 scripts/hpc/gen.sbatch gen1 --out "$o")")
  fi
done
echo "$stage: ${jobs[*]}"
