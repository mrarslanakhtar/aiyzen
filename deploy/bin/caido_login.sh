#!/usr/bin/env bash
# One-time Caido MCP login: device flow, then enable the caido MCP entry.
# Requires a free Caido account (dashboard.caido.io). Caido itself runs in
# Guest Mode without an account; only the MCP server needs this login.
set -u

MCP=/home/arslan/.local/bin/caido-mcp-server
URL="${CAIDO_URL:-http://127.0.0.1:8081}"
CFG=/home/arslan/.config/opencode/opencode.json

/home/arslan/.config/opencode/caido_start.sh >/dev/null 2>&1 || true

echo "Starting Caido MCP login against $URL"
echo "A URL and a code will appear below. Open the URL, sign in, and approve."
echo

"$MCP" login -u "$URL" || {
  echo "login failed or was cancelled; nothing changed"
  exit 1
}

if [ ! -f "$HOME/.caido-mcp/token.json" ]; then
  echo "token file missing after login; not enabling the MCP entry"
  exit 1
fi

python3 - "$CFG" <<'PY'
import json, sys
p = sys.argv[1]
d = json.load(open(p))
caido = d.setdefault("mcp", {}).setdefault("caido", {
    "type": "local",
    "command": ["/home/arslan/.local/bin/caido-mcp-server", "serve"],
    "environment": {"CAIDO_URL": "http://127.0.0.1:8081"},
})
caido["enabled"] = True
json.dump(d, open(p, "w"), indent=2)
open(p, "a").write("\n")
print("caido MCP entry enabled")
PY

echo
echo "OpenCode reloads config automatically. Check with:"
echo "  cd /home/arslan/kraken && opencode mcp list"
