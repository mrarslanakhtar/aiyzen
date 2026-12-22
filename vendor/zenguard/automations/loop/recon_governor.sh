#!/usr/bin/env bash
# recon_governor.sh - keep the recon matrix moving without fighting the TUI.
#
# Modes (state/recon_matrix.mode):
#   tui      (default) the interactive session dispatches subagents; the
#             governor only resumes the detached runner when the heartbeat is
#             stale (session died), so it never duplicates live workers.
#   detached fully human-less: the governor keeps a runner alive.
#
# It also honours state/PAUSE_TESTING: while that file exists, nothing starts.
set -u
CAMP="${AIYZEN_CAMPAIGN:-/path/to/campaign}"
MAT="$CAMP/01_working/loop/recon_matrix.py"
cd "$CAMP" || exit 0

if [ -f state/PAUSE_TESTING ] || [ -f state/PAUSE_MATRIX ]; then
  LOG=00_memory/loop/governor.log
  last=$(tail -1 "$LOG" 2>/dev/null | cut -c1-16)
  now=$(date -Is)
  if [ -z "$last" ] || [ "${now%%T*}" != "${last%%T*}" ] || [ $(( $(date +%s) - $(date -d "$last" +%s 2>/dev/null || echo 0) )) -gt 3600 ]; then
    echo "$now skip: PAUSE_TESTING/PAUSE_MATRIX present" >> "$LOG"
  fi
  exit 0
fi

# disk guard: never let a 578-cell run fill the disk
FREE_GB=$(df -BG --output=avail /home | tail -1 | tr -dc '0-9')
if [ "${FREE_GB:-99}" -lt 5 ]; then
  printf 'paused %s: only %sG free on /home. Archive raw evidence or move it, then remove this file.\n' \
    "$(date -Is)" "$FREE_GB" > state/PAUSE_MATRIX  # disk below 5 GB
  echo "$(date -Is) disk guard: ${FREE_GB}G free, matrix paused" >> 00_memory/loop/governor.log
  exit 0
fi
MODE=$(cat state/recon_matrix.mode 2>/dev/null || echo tui)

# a STALLED verdict from finalize stops all automatic resumption until the operator looks
if [ -f state/STALLED.json ]; then
  echo "$(date -Is) runner not resumed: state/STALLED.json present (operator review needed)" >> 00_memory/loop/governor.log
  exit 0
fi

# keep the pool fresh: re-probe stale lanes at most once every 60 minutes
STAMP=00_memory/loop/last_probe_round
if [ ! -f "$STAMP" ] || [ $(( $(date +%s) - $(stat -c %Y "$STAMP") )) -gt 3600 ]; then
  # detached + locked + stamped only after the probe finishes: the governor
  # never blocks, two probes never overlap, and a failed or skipped probe is
  # retried on the next run instead of being hidden by an early stamp
  export CAMP
  setsid flock -n 00_memory/loop/probe.lock bash -c '
    cd "$CAMP" || exit 1
    python3 01_working/loop/model_rotation.py probe --workers 2 --timeout 150 \
      >> 00_memory/loop/probe.log 2>&1 && touch 00_memory/loop/last_probe_round
  ' &
fi

# skill synchronization: the contract graph must stay consistent
python3 "$CAMP/01_working/loop/recon_graph.py" --check >> 00_memory/loop/skill_graph.log 2>&1 || \
  echo "$(date -Is) recon_graph check FAILED" >> 00_memory/loop/skill_graph.log

# corpus epoch: revalidate old cells when skills or tools changed
python3 "$MAT" epoch --auto >> 00_memory/loop/epoch.log 2>&1 || true

if [ "$MODE" = "detached" ]; then
  exec python3 "$MAT" ensure
fi

last=$(python3 - <<'PY'
import json
try:
    print(json.load(open('state/category_loop.json')).get('last_action',''))
except Exception:
    print('')
PY
)
if [ -z "$last" ]; then
  exec python3 "$MAT" ensure
fi
age=$(python3 - "$last" <<'PY'
import datetime, sys
try:
    t = datetime.datetime.fromisoformat(sys.argv[1])
    if t.tzinfo is None:
        t = t.replace(tzinfo=datetime.timezone.utc)
    print(int((datetime.datetime.now(datetime.timezone.utc) - t).total_seconds()))
except Exception:
    print(999999)
PY
)
if [ "$age" -gt 7200 ]; then
  echo "$(date -Is) heartbeat stale ${age}s, resuming the detached runner" >> 00_memory/loop/governor.log
  exec python3 "$MAT" ensure
fi
exit 0
