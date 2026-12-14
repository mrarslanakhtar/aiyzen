#!/usr/bin/env bash
# Keep the persistent advisor daemon alive for every campaign under the recon base.
# Idempotent (pidfile + flock), safe to run every minute. Also re-asserts MCP entries.
set -u
if [ -n "${AIYZEN_ROOT:-}" ]; then ROOT="$AIYZEN_ROOT"
elif [ -f "$(dirname "$0")/../scripts/advisor_daemon.py" ]; then ROOT="$(cd "$(dirname "$0")/.." && pwd)"
elif [ -f "$HOME/.aiyzen/scripts/advisor_daemon.py" ]; then ROOT="$HOME/.aiyzen"
else ROOT="$HOME/arsenal-skills"; fi
DAEMON="$ROOT/scripts/advisor_daemon.py"
if [ -x "$ROOT/apps/advisor-live/ensure.sh" ]; then
  bash "$ROOT/apps/advisor-live/ensure.sh" >/dev/null 2>&1 || true
fi
if [ -f "$DAEMON" ]; then
  python3 "$DAEMON" --auto --base "${ADVISOR_BASE:-$HOME/recon}" >/dev/null 2>&1 || true
fi
python3 - "$HOME/.config/opencode/opencode.json" <<'PY'
import json, os, sys
p = sys.argv[1]
if not os.path.exists(p):
    sys.exit(0)
try:
    d = json.load(open(p, encoding="utf-8"))
except Exception:
    sys.exit(0)
m = d.setdefault("mcp", {})
want = {
    "silverbullet": {"type": "http", "url": "http://127.0.0.1:3000/.mcp", "enabled": True},
    "silverbullet-desktop": {"type": "http", "url": "http://127.0.0.1:3001/.mcp", "enabled": True},
}
changed = False
for k, v in want.items():
    if k not in m:
        m[k] = v; changed = True
if changed:
    json.dump(d, open(p, "w"), indent=2); print("mcp entries restored")
PY
