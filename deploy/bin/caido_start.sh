#!/usr/bin/env bash
# Start Caido CLI headless (no browser window) and keep one instance only.
# Guest Mode is enabled so it works without a Caido account. Log in later from
# the UI if you want saved projects; the instance keeps the same port.
set -u

BIN=/home/arslan/tools/caido/caido-cli
PORT="${CAIDO_PORT:-8081}"
DATA="${CAIDO_DATA:-$HOME/.local/share/caido}"
LOG=/home/arslan/.local/share/caido.log
PIDFILE=/home/arslan/.local/share/caido.pid

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "caido already running on 127.0.0.1:$PORT (pid $(cat "$PIDFILE"))"
  exit 0
fi
rm -f "$PIDFILE"

mkdir -p "$DATA"
nohup "$BIN" --no-open --listen "127.0.0.1:$PORT" --allow-guests --data-path "$DATA" \
  >>"$LOG" 2>&1 &
echo $! >"$PIDFILE"
sleep 6

if kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "caido started on http://127.0.0.1:$PORT (pid $(cat "$PIDFILE"))"
else
  echo "caido failed to start, last lines of $LOG:"
  tail -5 "$LOG"
  exit 1
fi
