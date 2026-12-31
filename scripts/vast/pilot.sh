#!/bin/bash
# Rented machine (the cluster version is scripts/hpc/submit_pilot.sh): P1-pilot = dev15 x {sdxl, flux} x seeds {5000, 5001, 5002}; arms A, I0, refs_only, I1_text_only, I1.
#   bash scripts/vast/pilot.sh            # all stages in order: gen0 -> llm -> gen1 -> eval
#   bash scripts/vast/pilot.sh gen1 eval  # only some stages (each skips prompts already done)
# After llm, and again before gen1, it ends with FAILED if more than 20% of the units have an agent _error (protocol).
# Only when the person in charge allows it: ALLOW_AGENT_ERRORS=1 bash scripts/vast/pilot.sh gen1 eval
# SDXL loads the fp32 weights as in the paper (no --sdxl-variant). Only runs after protocol.md is locked.
export NEEDS_REFS=1
source "$(dirname "$0")/common.sh"
grep -qE "^\*\*Trạng thái: KHÓA" research/experiments/P1-pilot/protocol.md || { echo "protocol not locked"; exit 1; }
stages=("$@"); [ ${#stages[@]} -gt 0 ] || stages=(gen0 llm gen1 eval)
COMMON=(--ids-file data/multi/dev15.txt --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json
        --contracts none --refs-dir data/reference_images_complex --refs-only-arm --text-only-arm)
runs=(); outs=()
for b in sdxl flux; do for s in 5000 5001 5002; do runs+=("runs/p1/${b}_s${s}"); outs+=(--out "runs/p1/${b}_s${s}"); done; done
check_errors() { python -u scripts/run_staged.py check-errors "${outs[@]}" $([ "${ALLOW_AGENT_ERRORS:-0}" = 1 ] && echo --allow); }
for st in "${stages[@]}"; do
  echo "== $(date -u +%FT%TZ) stage $st"
  case "$st" in
    gen0) for o in "${runs[@]}"; do b=$(basename "$o" | cut -d_ -f1); s=${o##*_s}
            python -u scripts/run_staged.py gen0 --out "$o" --backend "$b" --seed "$s" "${COMMON[@]}"; done ;;
    llm)  python -u scripts/run_staged.py llm --llm-device auto --llm-cast-pixels "${outs[@]}"          # one Mistral load for all six runs
          check_errors ;;
    gen1) check_errors
          for o in "${runs[@]}"; do python -u scripts/run_staged.py gen1 --out "$o"; done ;;
    eval) python -u scripts/run_staged.py manifest "${outs[@]}" -o runs/p1/images.json
          python -u scripts/eval_multi.py score --judge qwen --images runs/p1/images.json --quiet-tables --pair I0:I1 --pair I0:refs_only \
                 --pair I0:I1_text_only --pair refs_only:I1 --pair A:I0 -o runs/p1/metrics_multi ;;   # no tables on screen: hand labels first
    *) echo "unknown stage $st (gen0 llm gen1 eval)"; exit 1 ;;
  esac
done
mark_done "PILOT_DONE ${stages[*]}"
