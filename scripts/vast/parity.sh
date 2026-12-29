#!/bin/bash
# vast.ai fallback (default: scripts/hpc/submit_parity.sh): parity check against the paper (simple set S001-S010, SDXL fp32 weights as in the paper, seed 5000).
#   generator half: regenerate A and I0;  LLM half: Mistral on the paper's own I0 (runs/parity/v2/llm_on_paper_I0,
#   made locally by `scripts/parity_paper.py prepare` and copied up). Compare locally afterwards.
# Re-running resumes: finished prompts are skipped.
source "$(dirname "$0")/common.sh"
[ -f runs/parity/v2/llm_on_paper_I0/run.json ] || { echo "copy runs/parity/v2/llm_on_paper_I0 from the local machine first"; exit 1; }
IDS=S001,S002,S003,S004,S005,S006,S007,S008,S009,S010
python -u scripts/run_staged.py gen0 --out runs/parity/v2/gen_sdxl_s5000 --backend sdxl --seed 5000 --ids "$IDS"
python -u scripts/run_staged.py llm --llm-device auto --llm-cast-pixels --out runs/parity/v2/llm_on_paper_I0
echo "PARITY_DONE"
