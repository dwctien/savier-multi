#!/bin/bash
# Login node: P1-pilot = dev15 x {sdxl, flux} x seeds {5000, 5001, 5002}; arms A, I0, refs-only, SAVIER-naive (I1).
# Chain: 6 x gen0 (1 GPU each) -> 1 x llm (2 GPUs, all 6 runs) -> 6 x gen1 (1 GPU) -> eval (1 GPU).
# The per-user limit of 4 GPUs is enforced by Slurm; extra jobs simply wait. Only run after protocol.md is locked.
set -euo pipefail
source "$(dirname "$0")/env.sh"; cd "$REPO"
grep -q "Trạng thái: KHÓA" research/experiments/P1-pilot/protocol.md || { echo "protocol not locked"; exit 1; }
COMMON=(--ids-file data/multi/dev15.txt --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json
        --contracts none --refs-dir data/reference_images_complex --refs-only-arm)
declare -A T0=([sdxl]=01:30:00 [flux]=03:30:00) T1=([sdxl]=00:45:00 [flux]=01:30:00)
gen0=(); outs=(); runs=()
for b in sdxl flux; do for s in 5000 5001 5002; do
  o="runs/p1/${b}_s${s}"; runs+=("$o"); outs+=(--out "$o")
  gen0+=("$(sbatch --parsable --export=ALL,NEEDS_REFS=1 --time="${T0[$b]}" scripts/hpc/gen.sbatch gen0 --out "$o" --backend "$b" --seed "$s" "${COMMON[@]}")")
done; done
dep0=$(IFS=:; echo "${gen0[*]}")
llm=$(sbatch --parsable --dependency=afterok:"$dep0" scripts/hpc/llm.sbatch "${outs[@]}")
gen1=()
for o in "${runs[@]}"; do
  b=$(basename "$o" | cut -d_ -f1)
  gen1+=("$(sbatch --parsable --export=ALL,NEEDS_REFS=1 --dependency=afterok:"$llm" --time="${T1[$b]}" scripts/hpc/gen.sbatch gen1 --out "$o")")
done
dep1=$(IFS=:; echo "${gen1[*]}")
ev=$(sbatch --parsable --dependency=afterok:"$dep1" --export=ALL,MANIFEST_FROM="${outs[*]}",IMAGES=runs/p1/images.json \
     scripts/hpc/eval.sbatch --images runs/p1/images.json --pair I0:I1 --pair I0:refs_only -o runs/p1/metrics_multi)
echo "gen0: ${gen0[*]} | llm: $llm | gen1: ${gen1[*]} | eval: $ev"
