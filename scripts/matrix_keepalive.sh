#!/usr/bin/env bash
# matrix_keepalive.sh - relaunch the recon matrix when the runner is gone and work remains.
#
# Safe by construction:
#   - respects PAUSE_TESTING / PAUSE_MATRIX
#   - uses the runner's own flock: if any process holds it, nothing is launched
#     (a stale lock file with no holder is fine; flock succeeds and is released)
#   - one campaign per invocation; never touches another campaign
#
# usage: matrix_keepalive.sh <campaign-dir> [--minutes 1440] [--dry-run]
set -u
CAMP="${1:-${AIYZEN_CAMPAIGN:-}}"
shift || true
MINUTES=1440
DRY=0
while [ $# -gt 0 ]; do
  case "$1" in
    --minutes) MINUTES="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    *) shift ;;
  esac
done
[ -n "$CAMP" ] && [ -d "$CAMP" ] || { echo "no campaign: $CAMP"; exit 2; }
CAMP="$(cd "$CAMP" && pwd -P)"
STATE="$CAMP/state"
[ -d "$STATE" ] || STATE="$CAMP/01_recon/state"
MATRIX="$STATE/recon_matrix.json"
[ -f "$MATRIX" ] || { echo "no matrix at $MATRIX"; exit 0; }
for p in PAUSE_TESTING PAUSE_MATRIX; do
  [ -e "$STATE/$p" ] && { echo "paused ($p present): not launching"; exit 0; }
done

LOCK="$STATE/recon_matrix.lock"
PIDFILE="$STATE/recon_matrix.pid"
# runner alive? the pid file + /proc check is the supervisor's own test (the
# matrix lock is only held in short critical sections, so it cannot prove it)
if [ -f "$PIDFILE" ]; then
  PID="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "${PID:-}" ] && [ -r "/proc/$PID/cmdline" ] && tr '\0' ' ' < "/proc/$PID/cmdline" | grep -q 'recon_matrix.py'; then
    echo "runner alive (pid $PID): nothing to do"
    exit 0
  fi
fi
# second guard: if the lock is held right now, a runner is starting or writing
exec 9>"$LOCK" || exit 0
if ! flock -n 9; then
  echo "matrix lock held: nothing to do"
  exit 0
fi

PENDING="$(python3 - "$MATRIX" <<'PY'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    print(0); raise SystemExit
n = 0
for mods in (d.get("matrix") or {}).values():
    for r in mods.values():
        s = r.get("status") if isinstance(r, dict) else r
        if s in ("pending", "running"):
            n += 1
print(n)
PY
)"
if [ "${PENDING:-0}" -le 0 ]; then
  echo "no pending cells: nothing to do"
  exit 0
fi
CMD=(/home/arslan/.local/bin/aiyzen recon run --campaign "$CAMP" --minutes "$MINUTES")
if [ "$DRY" = "1" ]; then
  echo "would launch (pending=$PENDING): ${CMD[*]}"
  exit 0
fi
mkdir -p "$CAMP/00_memory/loop"
echo "$(date -Is) keepalive: runner absent, pending=$PENDING -> launching ${CMD[*]}"
# 9>&- : the child must NOT inherit the flock fd, or it deadlocks on its own lock
AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$(basename "$CAMP")" AIYZEN_BASE="$(dirname "$CAMP")" \
  setsid nohup "${CMD[@]}" 9>&- >> "$CAMP/00_memory/loop/keepalive.log" 2>&1 &
echo "$(date -Is) keepalive: launched pid $!"
