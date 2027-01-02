#!/bin/bash
# Rented machine, in its own tmux window: stop (never destroy) this machine when P2-design is over or at the hard limit.
#   bash scripts/vast/autostop.sh 2027-01-03T02:00:00Z        # when the rental started, UTC
# State, read from $SAVIER_ROOT/status (written by p2.sh):
#   p2.WAITING              a person has to decide: only the hard limit applies
#   p2.DONE with "report"   finished: stop GRACE_S (60 min) later
#   p2.FAILED               crashed: stop GRACE_S later
#   anything else           running or idle: only the hard limit applies
# Hard limit: LIMIT_S (12 h) after the start of the rental, in every state. The next stop is always in status/AUTOSTOP; status/AUTOSTOP_NOTICE
# appears as soon as the person should know: while waiting, and NOTICE_S (60 min) before any stop. No stop happens before its notice is NOTICE_S
# old; so a run of this script that begins less than NOTICE_S before the hard limit stops a little after it.
# A stopped machine keeps its disk, still costs storage, and restarts only if the GPU is free.
set -uo pipefail
ROOT="${SAVIER_ROOT:-/workspace/savier-multi}"; STATUS="$ROOT/status"; mkdir -p "$STATUS"
VASTAI="${VASTAI:-$ROOT/venv-vastai/bin/vastai}"; LOG="$STATUS/autostop.log"
LIMIT_S="${LIMIT_S:-43200}"; GRACE_S="${GRACE_S:-3600}"; NOTICE_S="${NOTICE_S:-3600}"; POLL_S="${POLL_S:-30}"
start=$(date -u -d "${1:?start of the rental, for example 2027-01-03T02:00:00Z}" +%s) || exit 1
[ "$start" -le $(($(date +%s) + 60)) ] || { echo "the start is in the future: use UTC"; exit 1; }
for v in CONTAINER_ID CONTAINER_API_KEY; do                           # an ssh session may not have the variables of the container
  [ -n "${!v:-}" ] || export "$v=$(tr '\0' '\n' < /proc/1/environ 2>/dev/null | sed -n "s/^$v=//p")"
  [ -n "${!v}" ] || { echo "no $v: the machine could not be stopped from here"; exit 1; }
done
utc() { date -u -d "@$1" +%FT%TZ; }
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
vast() { "$VASTAI" "$1" instance "$CONTAINER_ID" --api-key "$CONTAINER_API_KEY" 2>&1; }
out=$(vast start) || { say "the key does not work: $out"; exit 1; }   # harmless on a running machine, same permission as stop
say "key tested: $out"
cap=$((start + LIMIT_S)); last=""; noticed_for=0; noticed_at=0
rm -f "$STATUS/AUTOSTOP_NOTICE"
while :; do
  now=$(date +%s); target=$cap; f=""
  if [ -f "$STATUS/p2.WAITING" ]; then state="waiting for a decision: $(cat "$STATUS/p2.WAITING" 2>/dev/null)"
  elif [ -f "$STATUS/p2.FAILED" ]; then state="failed"; f="$STATUS/p2.FAILED"
  elif grep -qs "report" "$STATUS/p2.DONE"; then state="finished"; f="$STATUS/p2.DONE"
  else state="running or idle"; fi
  if [ -n "$f" ]; then t=$(stat -c %Y "$f" 2>/dev/null || echo "$now"); [ $((t + GRACE_S)) -ge "$cap" ] || target=$((t + GRACE_S)); fi
  if [ "$state|$target" != "$last" ]; then
    last="$state|$target"; say "$state; stop at $(utc "$target")" | tee "$STATUS/AUTOSTOP"
    [ "$noticed_for" = "$target" ] || rm -f "$STATUS/AUTOSTOP_NOTICE"
  fi
  if [ "$noticed_for" != "$target" ] && { [ -f "$STATUS/p2.WAITING" ] || [ $((target - now)) -le "$NOTICE_S" ]; }; then
    say "NOTICE: $state; this machine stops at $(utc "$target")" | tee "$STATUS/AUTOSTOP_NOTICE"; noticed_for=$target; noticed_at=$(date +%s)
  fi
  if [ "$now" -ge "$target" ] && [ "$noticed_for" = "$target" ] && [ "$now" -ge $((noticed_at + NOTICE_S)) ]; then
    say "stopping ($state)"; say "$(vast stop)"; sleep "$POLL_S"       # still here: try again
  fi
  sleep "$POLL_S"
done
