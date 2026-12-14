#!/usr/bin/env bash
# Keep the persistent advisor daemon alive for every campaign under the recon base.
# Idempotent (pidfile + flock), safe to run every minute.
set -u
ROOT="${AIYZEN_ROOT:-$HOME/arsenal-skills}"
DAEMON="$ROOT/scripts/advisor_daemon.py"
[ -f "$DAEMON" ] || exit 0
python3 "$DAEMON" --auto --base "${ADVISOR_BASE:-$HOME/recon}" >/dev/null 2>&1 || true
