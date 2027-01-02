#!/bin/bash
# Rented machine: P2-design on dev15 (research/experiments/P2-design/protocol.md). Needs runs/p2/from_p1 (made by scripts/run_p2.py prepare).
#   bash scripts/vast/p2.sh                       # ctrip base llm, then STOP: a person reads runs/p2/stop2.md
#   P2_APPROVED=1 bash scripts/vast/p2.sh         # round1 eval1 select1 round2 eval2 select2 round3 eval3 report
#   P2_APPROVED=1 bash scripts/vast/p2.sh round2 eval2     # only some stages (each skips what is already done)
# Stops: more than 20% of the units with an agent _error, or an action cut from a FLUX T-short / T-none prompt (ALLOW_LLM_CHECK=1 to go on);
# the no-image arm not below the chosen one after round 2 (ALLOW_NO_REF_GAIN=1 to go on). Only when the person in charge allows it.
# Where a person has to decide, status/p2.WAITING says so: autostop.sh then keeps the machine until its hard limit.
export NEEDS_REFS=1
source "$(dirname "$0")/common.sh"
grep -qE "^\*\*Trạng thái: KHÓA" research/experiments/P2-design/protocol.md || { echo "protocol not locked"; exit 1; }
[ -f runs/p2/from_p1/manifest.json ] || { echo "runs/p2/from_p1 is missing: run scripts/run_p2.py prepare where runs/p1 is, then copy it here"; exit 1; }
stages=("$@")
if [ ${#stages[@]} -eq 0 ]; then
  [ "${P2_APPROVED:-0}" = 1 ] && stages=(round1 eval1 select1 round2 eval2 select2 round3 eval3 report) || stages=(ctrip base llm)
fi
p2() { python -u scripts/run_p2.py "$@"; }
allow() { [ "${!1:-0}" != 1 ] || echo --allow; }
waiting() { echo "$(date -u +%FT%TZ) $*" > "$STATUS/p2.WAITING"; echo "== WAITING: $*"; }
check_llm() { p2 check-llm $(allow ALLOW_LLM_CHECK) || { waiting "a technical condition does not hold after llm, see runs/p2/stop2.md"; exit 1; }; }
runs=(sdxl:5000 sdxl:5001 sdxl:5002 flux:5000 flux:5001)
base_ids() { python -c "import json; print(','.join(json.load(open('runs/p2/ids.json', encoding='utf-8'))['rerun']))"; }
for st in "${stages[@]}"; do
  echo "== $(date -u +%FT%TZ) stage $st"
  case "$st" in round*|eval*|select*|report) [ "${P2_APPROVED:-0}" = 1 ] || { echo "read runs/p2/stop2.md first, then set P2_APPROVED=1"; exit 1; } ;; esac
  rm -f "$STATUS/p2.WAITING"
  case "$st" in
    ctrip)   bash scripts/vast/ctrip.sh C008,C019 || echo "no new expansions: the protocol goes on with the other prompts"
             p2 expansions ;;
    base)    ids=$(base_ids)
             [ -z "$ids" ] || for r in "${runs[@]}"; do b=${r%:*}; s=${r#*:}
               python -u scripts/run_staged.py gen0 --out "runs/p2/base/${b}_s${s}" --backend "$b" --seed "$s" --ids "$ids" \
                 --prompts data/multi/prompts_complex.json --culture-trip runs/p2/culture_trip --wiki data/wiki_curated/complex_dev15.json \
                 --contracts none --refs-dir data/reference_images_complex --refs-only-arm; done ;;
    llm)     p2 llm; check_llm; waiting "read runs/p2/stop2.md, then P2_APPROVED=1" ;;
    round1)  check_llm
             ids=$(base_ids)
             [ -z "$ids" ] || for r in "${runs[@]}"; do python -u scripts/run_staged.py gen1 --out "runs/p2/base/${r%:*}_s${r#*:}"; done
             for b in sdxl flux; do p2 gen --round 1 --backend "$b"; done ;;
    round2|round3) for b in sdxl flux; do p2 gen --round "${st#round}" --backend "$b"; done ;;
    eval[123])   p2 eval --round "${st#eval}" ;;
    select1) p2 select --round 1 ;;
    select2) p2 select --round 2 $(allow ALLOW_NO_REF_GAIN) || { rc=$?; [ "$rc" != 3 ] || waiting "reference photos do not help, see runs/p2/select2.json"; exit "$rc"; } ;;
    report)  p2 report ;;
    *) echo "unknown stage $st"; exit 1 ;;
  esac
done
mark_done "P2_DONE ${stages[*]}"
