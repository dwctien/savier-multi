#!/bin/bash
# Rented machine: parity check against the paper (simple set S001-S010, SDXL fp32 weights cast to fp16, seed 5000).
#   generator half: regenerate A and I0;  LLM half: Mistral on the paper's own I0.
# Everything goes to runs/parity/vast/, so the cluster results in runs/parity/v2/ are never overwritten. The input
# runs/parity/vast/llm_on_paper_I0 is made locally by `scripts/parity_paper.py prepare` (not a copy of v2: that one already
# holds finished llm results, which would be skipped here). Compare locally afterwards. Re-running resumes.
source "$(dirname "$0")/common.sh"
OUT=runs/parity/vast
grep -qs "$OUT/llm_on_paper_I0/S001/I0.png" "$OUT/llm_on_paper_I0/S001/stage0.json" || {
  echo "$OUT/llm_on_paper_I0 is missing or was not prepared for this path: run locally"
  echo "  python -X utf8 scripts/parity_paper.py prepare --paper <paper results/sdxl> --out $OUT/llm_on_paper_I0"; exit 1; }
IDS=S001,S002,S003,S004,S005,S006,S007,S008,S009,S010
python -u scripts/run_staged.py gen0 --out "$OUT/gen_sdxl_s5000" --backend sdxl --seed 5000 --ids "$IDS"
python -u scripts/run_staged.py llm --llm-device auto --llm-cast-pixels --out "$OUT/llm_on_paper_I0"
mark_done "PARITY_DONE"
