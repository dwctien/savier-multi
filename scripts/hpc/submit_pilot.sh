#!/bin/bash
# Login node: P1-pilot = dev15 x {sdxl, flux} x seeds {5000, 5001, 5002}; arms A, I0, refs_only, I1_text_only, I1.
#   bash scripts/hpc/submit_pilot.sh [--dry-run] all                 # gen0 -> llm -> gen1 -> eval, chained
#   bash scripts/hpc/submit_pilot.sh [--dry-run] gen0|llm|gen1|eval  # one stage (or several, in this order)
# At most 2 jobs of the account may run at once, so jobs are chained with --dependency:
#   lane A: sdxl 5000 -> 5001 -> 5002, lane B: flux 5000 -> 5001 -> 5002 (gen0, and again for gen1);
#   llm (2 GPUs, one Mistral load for all six run dirs) after every gen0; gen1 after llm; eval after every gen1.
# A failed job cancels everything that depends on it (--kill-on-invalid-dep). SDXL loads the fp32 weights as in the
# paper (no --sdxl-variant). Real submission only after research/experiments/P1-pilot/protocol.md is locked.
# --time values: estimates + ~20% incl. warm-up, not yet measured on this cluster.
if [ "${1:-}" = --dry-run ]; then export DRY_RUN=1; shift; fi
source "$(dirname "$0")/submit_lib.sh"
if ! grep -qE "^\*\*Trạng thái: KHÓA" research/experiments/P1-pilot/protocol.md; then
  [ "$DRY_RUN" = 1 ] || { echo "protocol not locked"; exit 1; }
  echo "(dry-run: protocol is not locked yet; a real submission would stop here)" >&2
fi
stages=("$@"); [ ${#stages[@]} -gt 0 ] || { sed -n '2,4p' "$0"; exit 1; }
[ "${stages[*]}" != all ] || stages=(gen0 llm gen1 eval)
order=" gen0 llm gen1 eval "; last=-1
for st in "${stages[@]}"; do
  pre=${order%% $st *}; [ "$pre" != "$order" ] || { echo "unknown stage $st (gen0 llm gen1 eval all)"; exit 1; }
  i=$(wc -w <<< "$pre"); [ "$i" -gt "$last" ] || { echo "stages must be in the order gen0 llm gen1 eval"; exit 1; }; last=$i
done

BACKENDS=(sdxl flux); SEEDS=(5000 5001 5002)
declare -A T_GEN0=([sdxl]=01:30:00 [flux]=02:30:00) T_GEN1=([sdxl]=00:45:00 [flux]=01:30:00)
T_LLM=08:00:00; T_EVAL=03:00:00
COMMON=(--ids-file data/multi/dev15.txt --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json
        --contracts none --refs-dir data/reference_images_complex --refs-only-arm --text-only-arm)
OUTS=(); for b in "${BACKENDS[@]}"; do for s in "${SEEDS[@]}"; do OUTS+=(--out "runs/p1/${b}_s${s}"); done; done
dep() { local IFS=:; [ $# -eq 0 ] || echo "--dependency=afterok:$*"; }   # afterok on all given job ids

prev=()          # job ids of the previous stage submitted in this call
gen_stage() {    # $1 = gen0|gen1: two lanes, each a chain over the seeds, the first job waits for the previous stage
  local st=$1 b s o j lane_prev ids=() t
  for b in "${BACKENDS[@]}"; do
    lane_prev=("${prev[@]}")
    for s in "${SEEDS[@]}"; do
      o="runs/p1/${b}_s${s}"
      if [ "$st" = gen0 ]; then
        t=${T_GEN0[$b]}
        j=$(submit $(dep "${lane_prev[@]}") "${DEP_OPTS[@]}" --export=ALL,NEEDS_REFS=1 --time="$t" \
            scripts/hpc/gen.sbatch gen0 --out "$o" --backend "$b" --seed "$s" "${COMMON[@]}")
      else
        t=${T_GEN1[$b]}
        if [ ${#prev[@]} -eq 0 ] && [ "$DRY_RUN" != 1 ]; then   # gen1 alone: the llm results must already be there
          for pid in $(cat data/multi/dev15.txt); do
            [ -f "$o/$pid/stage1.json" ] || { echo "missing $o/$pid/stage1.json: run the llm stage first"; exit 1; }
          done
        fi
        j=$(submit $(dep "${lane_prev[@]}") "${DEP_OPTS[@]}" --export=ALL,NEEDS_REFS=1 --time="$t" \
            scripts/hpc/gen.sbatch gen1 --out "$o")
      fi
      ids+=("$j"); lane_prev=("$j")
    done
  done
  prev=("${ids[@]}")
}
for st in "${stages[@]}"; do
  case "$st" in
    gen0|gen1) gen_stage "$st" ;;
    llm)  prev=("$(submit $(dep "${prev[@]}") "${DEP_OPTS[@]}" --time="$T_LLM" scripts/hpc/llm.sbatch "${OUTS[@]}" --llm-cast-pixels)") ;;
    eval) prev=("$(submit $(dep "${prev[@]}") "${DEP_OPTS[@]}" --time="$T_EVAL" \
                 --export=ALL,IMAGES=runs/p1/images.json,MANIFEST_FROM="${OUTS[*]}" \
                 scripts/hpc/eval.sbatch --images runs/p1/images.json --quiet-tables --pair I0:I1 --pair I0:refs_only \
                 --pair I0:I1_text_only --pair refs_only:I1 --pair A:I0 -o runs/p1/metrics_multi)") ;;
  esac
  echo "$st: ${prev[*]}"
done
