#!/bin/bash
# Login node: generator half of the parity check (simple set S001-S010, SDXL fp16 files, seed 5000).
# Hybrid setup (HPC disk ~25 GB): the LLM half (runs/parity/llm_on_paper_I0, Mistral bf16) runs on vast.ai with
#   python scripts/run_staged.py llm --llm-device auto --out runs/parity/llm_on_paper_I0
set -euo pipefail
source "$(dirname "$0")/env.sh"; cd "$REPO"
IDS=S001,S002,S003,S004,S005,S006,S007,S008,S009,S010
# regenerate A and I0 (contracts_v2 as in the paper; no references needed for A/I0)
j1=$(sbatch --parsable --time=01:00:00 scripts/hpc/gen.sbatch gen0 --out runs/parity/gen_sdxl_s5000 --backend sdxl --seed 5000 \
     --sdxl-variant fp16 --ids "$IDS")
echo "submitted gen0=$j1"
echo "then: python scripts/parity_paper.py compare --paper <paper results/sdxl> --llm-run runs/parity/llm_on_paper_I0 --gen-run runs/parity/gen_sdxl_s5000"
