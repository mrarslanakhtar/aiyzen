#!/usr/bin/env bash
# Keep the MCP config watcher alive. Called from cron every minute.
# A plain `pgrep -f "mcp_guard.py --watch"` inside a cron one-liner matches the
# cron shell itself (the same line contains that text), which is why this lives
# in a separate script: nothing on this command line matches the pattern.
set -u

PY=/usr/bin/python3
GUARD=/home/arslan/.config/opencode/mcp_guard.py
PIDFILE=/home/arslan/.local/share/opencode/mcp-guard.watch.pid

if pgrep -f "mcp_guard.py --watch" >/dev/null 2>&1; then
  exit 0
fi

# stale pidfile from a killed watcher would otherwise block a restart
[ -f "$PIDFILE" ] && rm -f "$PIDFILE"

setsid "$PY" "$GUARD" --watch >/dev/null 2>&1 < /dev/null &
sleep 1

if pgrep -f "mcp_guard.py --watch" >/dev/null 2>&1; then
  printf '%s ensure: watcher started\n' "$(date -Iseconds)" >> /home/arslan/.local/share/opencode/mcp-guard.log
else
  printf '%s ensure: FAILED to start watcher\n' "$(date -Iseconds)" >> /home/arslan/.local/share/opencode/mcp-guard.log
fi
