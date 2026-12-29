#!/bin/bash
# Login node: parity check against the paper on the simple set S001-S010, seed 5000. Two jobs, run concurrently:
#   gen0  SDXL with the fp32 weight files as in the paper (regenerates A and I0; contracts_v2; no references)
#   llm   Mistral bf16 on 2 GPUs over the paper's own I0 (runs/parity/v2/llm_on_paper_I0, made locally by
#         `scripts/parity_paper.py prepare` and copied up)
#   bash scripts/hpc/submit_parity.sh [--dry-run]
if [ "${1:-}" = --dry-run ]; then export DRY_RUN=1; shift; fi
source "$(dirname "$0")/submit_lib.sh"
[ -f runs/parity/v2/llm_on_paper_I0/run.json ] || [ "$DRY_RUN" = 1 ] || { echo "copy runs/parity/v2/llm_on_paper_I0 from the local machine first"; exit 1; }
IDS=S001,S002,S003,S004,S005,S006,S007,S008,S009,S010
j1=$(submit --time=01:00:00 scripts/hpc/gen.sbatch gen0 --out runs/parity/v2/gen_sdxl_s5000 --backend sdxl --seed 5000 --ids "$IDS")
j2=$(submit --time=03:00:00 scripts/hpc/llm.sbatch --out runs/parity/v2/llm_on_paper_I0 --llm-cast-pixels)
echo "submitted gen0=$j1 llm=$j2"
echo "when both are done, copy runs/parity/v2 back and run locally:"
echo "  python scripts/parity_paper.py compare --paper <paper results/sdxl> --llm-run runs/parity/v2/llm_on_paper_I0 --gen-run runs/parity/v2/gen_sdxl_s5000 -o runs/parity/v2/report.md"
