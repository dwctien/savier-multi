#!/bin/bash
# Rented machine: rerun the Culture-TRIP expansion of the prompts whose sentence changed, with the settings of the other files
# (qwen2.5:14b through Ollama, threshold 40, Wikipedia only). Output: $OUT, one file per prompt.
#   CTRIP_SCRIPT=/path/culture_trip_prompts.py bash scripts/vast/ctrip.sh C008,C019
# CTRIP_SCRIPT is our chaining script (not in this repo). The install must finish within CTRIP_INSTALL_S (30 minutes), otherwise this fails
# and p2.sh goes on without these prompts. The run itself is not under that limit.
source "$(dirname "$0")/lib.sh"
ids="${1:?ids, for example C008,C019}"; SCRIPT="${CTRIP_SCRIPT:?set CTRIP_SCRIPT to the chaining script}"
[ -f "$SCRIPT" ] || { echo "no file $SCRIPT"; exit 1; }
OUT="${OUT:-$REPO/runs/p2/ctrip_new}"; WORK="$SAVIER_ROOT/ctrip"; mkdir -p "$OUT" "$WORK"
export OLLAMA_MODELS="$WORK/ollama" OLLAMA_NUM_PARALLEL=6 OLLAMA_MAX_LOADED_MODELS=2
unset GOOGLE_API_KEY GOOGLE_CSE_ID SERPER_API_KEY                     # a key would change the search source
end=$((SECONDS + ${CTRIP_INSTALL_S:-1800}))
step() { local left=$((end - SECONDS)); [ "$left" -gt 0 ] && timeout "$left" "$@" || { echo "INSTALL FAILED or over the time limit: $*"; exit 1; }; }
[ -d "$WORK/Culture-TRIP/.git" ] || step git clone -q https://github.com/Kakaomacao/Culture-TRIP "$WORK/Culture-TRIP"
echo "Culture-TRIP $(git -C "$WORK/Culture-TRIP" rev-parse HEAD)" | tee "$WORK/versions.txt"
[ -x "$WORK/venv/bin/python" ] || step uv venv -q --python "${CTRIP_PYTHON:-3.11}" "$WORK/venv"
step uv pip install -q --python "$WORK/venv/bin/python" -r "$WORK/Culture-TRIP/requirements.txt" langchain-community==0.3.16 transformers
command -v ollama >/dev/null || { step curl -fsSL https://ollama.com/install.sh -o "$WORK/ollama_install.sh"; step sh "$WORK/ollama_install.sh"; }
ollama serve > "$LOGS/ollama-$TAG.log" 2>&1 & SERVER=$!
GPULOG=$SERVER                                                        # lib.sh stops this process on exit: the GPU is free for the next stage
for _ in $(seq 30); do ollama list >/dev/null 2>&1 && break; sleep 1; done
step ollama pull qwen2.5:14b
{ ollama --version; ollama list; } | tee -a "$WORK/versions.txt"
"$WORK/venv/bin/python" "$SCRIPT" --repo "$WORK/Culture-TRIP" --prompts "$REPO/data/multi/prompts_complex.json" --ids "$ids" \
  --out "$OUT" --model qwen2.5:14b --threshold 40 --workers 2
for p in ${ids//,/ }; do [ -f "$OUT/$p.json" ] || { echo "no expansion for $p"; exit 1; }; done
cp "$WORK/versions.txt" "$OUT/versions.txt"
mark_done "CTRIP_DONE $ids"
