#!/bin/bash
# Login node: sanity check of the staged HPC setup against the paper (simple set S001-S010, SDXL, seed 5000).
# Needs runs/parity/llm_on_paper_I0 copied from the local machine (made by scripts/parity_paper.py prepare).
set -euo pipefail
source "$(dirname "$0")/env.sh"; cd "$REPO"
[ -f runs/parity/llm_on_paper_I0/run.json ] || { echo "copy runs/parity/llm_on_paper_I0 from the local machine first"; exit 1; }
IDS=S001,S002,S003,S004,S005,S006,S007,S008,S009,S010
# generator part: regenerate A and I0 (contracts_v2 as in the paper; no references needed for A/I0)
j1=$(sbatch --parsable --time=01:00:00 scripts/hpc/gen.sbatch gen0 --out runs/parity/gen_sdxl_s5000 --backend sdxl --seed 5000 --ids "$IDS")
# LLM part: Mistral on 2 GPUs reading the paper's own I0 images
j2=$(sbatch --parsable --time=02:00:00 scripts/hpc/llm.sbatch --out runs/parity/llm_on_paper_I0)
echo "submitted gen0=$j1 llm=$j2"
echo "then: python scripts/parity_paper.py compare --paper <paper results/sdxl> --llm-run runs/parity/llm_on_paper_I0 --gen-run runs/parity/gen_sdxl_s5000"
