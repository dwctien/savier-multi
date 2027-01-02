#!/bin/bash
# Rented machine: rerun the Culture-TRIP expansion of the prompts whose sentence changed, with the settings of the other files
# (qwen2.5:14b through Ollama, threshold 40, Wikipedia only). Output: $OUT, one file per prompt.
#   CTRIP_SCRIPT=/path/culture_trip_prompts.py bash scripts/vast/ctrip.sh C008,C019
# CTRIP_SCRIPT is our chaining script (not in this repo). Two separate limits of 30 minutes (protocol P2-design), after which this fails and
# p2.sh goes on without these prompts:
#   CTRIP_INSTALL_S  install, counted from the first try: running this again does not start a new 30 minutes
#   CTRIP_RUN_S      the run itself; over it, the files move to $OUT/late_files and $OUT/OVER_LIMIT blocks another try
source "$(dirname "$0")/lib.sh"
ids="${1:?ids, for example C008,C019}"; SCRIPT="${CTRIP_SCRIPT:?set CTRIP_SCRIPT to the chaining script}"
[ -f "$SCRIPT" ] || { echo "no file $SCRIPT"; exit 1; }
OUT="${OUT:-$REPO/runs/p2/ctrip_new}"; WORK="$SAVIER_ROOT/ctrip"; mkdir -p "$OUT" "$WORK"
[ ! -f "$OUT/OVER_LIMIT" ] || { echo "the run went over its time limit before: $(cat "$OUT/OVER_LIMIT")"; exit 1; }
export OLLAMA_MODELS="$WORK/ollama" OLLAMA_NUM_PARALLEL=6 OLLAMA_MAX_LOADED_MODELS=2
unset GOOGLE_API_KEY GOOGLE_CSE_ID SERPER_API_KEY                     # a key would change the search source
COMMIT="${CTRIP_COMMIT:-b6b260730757c559193a576ff90c53318e857e9b}"    # head of their main branch, 2025-04-01
[ -f "$WORK/install_started" ] || date +%s > "$WORK/install_started"
end=$(( $(cat "$WORK/install_started") + ${CTRIP_INSTALL_S:-1800} ))
step() {
  [ ! -f "$WORK/installed" ] || { "$@"; return; }
  local left=$((end - $(date +%s)))
  [ "$left" -gt 0 ] && timeout "$left" "$@" || { echo "INSTALL FAILED or over the time limit: $*"; exit 1; }
}
if [ ! -f "$WORK/installed" ]; then
  [ -d "$WORK/Culture-TRIP/.git" ] || step git clone -q https://github.com/Kakaomacao/Culture-TRIP "$WORK/Culture-TRIP"
  step git -C "$WORK/Culture-TRIP" checkout -q "$COMMIT"
  [ -x "$WORK/venv/bin/python" ] || step uv venv -q --python "${CTRIP_PYTHON:-3.11}" "$WORK/venv"       # 3.11: their environment.yml
  # transformers only counts CLIP tokens; version 5 cannot be installed next to their pinned packages
  step uv pip install -q --python "$WORK/venv/bin/python" -r "$WORK/Culture-TRIP/requirements.txt" langchain-community==0.3.16 transformers==4.57.1
  command -v ollama >/dev/null || { step curl -fsSL https://ollama.com/install.sh -o "$WORK/ollama_install.sh"; step sh "$WORK/ollama_install.sh"; }
fi
ollama serve > "$LOGS/ollama-$TAG.log" 2>&1 & SERVER=$!
GPULOG=$SERVER                                                        # lib.sh stops this process on exit: the GPU is free for the next stage
for _ in $(seq 30); do ollama list >/dev/null 2>&1 && break; sleep 1; done
kill -0 "$SERVER" 2>/dev/null || { echo "our ollama server did not start (another one on the same port?), see $LOGS/ollama-$TAG.log"; exit 1; }
step ollama pull qwen2.5:14b
touch "$WORK/installed"
{ echo "Culture-TRIP $(git -C "$WORK/Culture-TRIP" rev-parse HEAD)"; "$WORK/venv/bin/python" --version; ollama --version; ollama list; } | tee "$WORK/versions.txt"
run_s="${CTRIP_RUN_S:-1800}"; t0=$SECONDS; rc=0
timeout -k 30 "$run_s" "$WORK/venv/bin/python" "$SCRIPT" --repo "$WORK/Culture-TRIP" --prompts "$REPO/data/multi/prompts_complex.json" --ids "$ids" \
  --out "$OUT" --model qwen2.5:14b --threshold 40 --workers 2 || rc=$?
{ echo "run: $((SECONDS - t0)) s, exit $rc"; ollama ps; } | tee -a "$WORK/versions.txt"                   # ollama ps shows the context length
cp "$WORK/versions.txt" "$OUT/versions.txt"
if [ "$rc" = 124 ] || [ "$rc" = 137 ]; then
  mkdir -p "$OUT/late_files"; for p in ${ids//,/ }; do [ ! -f "$OUT/$p.json" ] || mv "$OUT/$p.json" "$OUT/late_files/"; done
  echo "$(date -u +%FT%TZ) more than $run_s s" > "$OUT/OVER_LIMIT"; echo "RUN over the time limit ($run_s s)"; exit 1
fi
[ "$rc" = 0 ] || { echo "the chaining script failed (exit $rc)"; exit 1; }
for p in ${ids//,/ }; do [ -f "$OUT/$p.json" ] || { echo "no expansion for $p"; exit 1; }; done
mark_done "CTRIP_DONE $ids"
