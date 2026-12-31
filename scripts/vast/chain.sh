#!/bin/bash
# Rented machine: technical test of the whole chain gen0 -> llm -> gen1 with reference photos, before the pilot. C008 (7 entities)
# and C042 (2 entities), SDXL and FLUX, seed 1234 (not a pilot seed), same inputs and flags as pilot.sh. Not a quality test.
# scripts/check_chain.py then loads the Qwen judge for 10 format-only questions (no answer is shown), checks the pass
# conditions and writes runs/smoke/chain_report.md and chain_grid.png; a condition that fails makes this script end with FAILED. Re-running resumes (finished prompts are skipped).
export NEEDS_REFS=1 GPU_LOG_S="${GPU_LOG_S:-5}"
source "$(dirname "$0")/common.sh"
COMMON=(--ids C008,C042 --seed 1234 --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json
        --contracts none --refs-dir data/reference_images_complex --refs-only-arm --text-only-arm)
S=runs/smoke; X=$S/chain_sdxl_s1234; F=$S/chain_flux_s1234; TIMES=$S/chain_times.tsv; mkdir -p "$S"
step() {   # step <label> <run_staged.py args...>: run and append "label, start, end" (epoch seconds)
  local label=$1 t0; shift; t0=$(date +%s); echo "== $(date -u +%FT%TZ) $label"
  python -u scripts/run_staged.py "$@"
  printf '%s\t%s\t%s\n' "$label" "$t0" "$(date +%s)" >> "$TIMES"
}
step gen0_sdxl gen0 --out "$X" --backend sdxl "${COMMON[@]}"
step gen0_flux gen0 --out "$F" --backend flux "${COMMON[@]}"
step llm       llm --llm-device auto --llm-cast-pixels --out "$X" --out "$F"
step gen1_sdxl gen1 --out "$X"
step gen1_flux gen1 --out "$F"
python -u scripts/check_chain.py --run "$X" --run "$F" --times "$TIMES" --gpu-csv "$GPU_CSV" --log "$LOGS/$TAG.log" --judge qwen \
       -o "$S/chain_report.md" --grid "$S/chain_grid.png"
mark_done "CHAIN_DONE"
