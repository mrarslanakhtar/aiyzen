#!/usr/bin/env bash
# install_caido.sh - install or update the Caido CLI and wire it into OpenCode.
#
#   bash install_caido.sh                 # update from CAIDO_CLI_TARBALL or the Downloads copy
#   bash install_caido.sh --from <tgz>    # explicit tarball
#   bash install_caido.sh --check         # report only
#
# What it does:
#   1. installs/updates the CLI at ~/tools/caido/caido-cli (keeps the previous binary)
#   2. starts it headless and ensures a selected project (scripts/caido_up.sh)
#   3. registers the MCP server in opencode.json (caido-mcp-server serve)
#   4. prints the one-time login step if no OAuth token exists yet
set -u

HOME_DIR="${HOME}"
BIN_DIR="$HOME_DIR/tools/caido"
BIN="$BIN_DIR/caido-cli"
TARBALL=""
CHECK=0
while [ $# -gt 0 ]; do case "$1" in
  --from) TARBALL="${2:-}"; shift 2;;
  --check) CHECK=1; shift;;
  -h|--help) sed -n '2,12p' "$0"; exit 0;;
  *) echo "unknown: $1" >&2; exit 2;; esac; done

have() { command -v "$1" >/dev/null 2>&1; }
version() { [ -x "$BIN" ] && "$BIN" --version 2>/dev/null || echo "missing"; }

if [ "$CHECK" = 1 ]; then
  echo "caido cli: $(version)"
  [ -x "$HOME_DIR/.local/bin/caido-mcp-server" ] && "$HOME_DIR/.local/bin/caido-mcp-server" --version || echo "caido-mcp-server: missing"
  python3 "$(dirname "$0")/caido_project.py" --json 2>/dev/null || echo "project: not selectable yet"
  exit 0
fi

# 1 the binary
TARBALL="${TARBALL:-${CAIDO_CLI_TARBALL:-$HOME_DIR/Downloads/caido-cli-linux-x86_64.tar.gz}}"
if [ -n "$TARBALL" ] && [ -f "$TARBALL" ]; then
  tmp=$(mktemp -d)
  tar -xzf "$TARBALL" -C "$tmp" || { echo "cannot extract $TARBALL" >&2; exit 1; }
  mkdir -p "$BIN_DIR"
  [ -x "$BIN" ] && cp "$BIN" "$BIN.bak-$(date +%Y%m%d-%H%M%S)"
  install -m 0755 "$tmp/caido-cli" "$BIN"
  rm -rf "$tmp"
  echo "caido cli installed: $(version)"
else
  echo "caido cli: $(version) (no tarball supplied; set CAIDO_CLI_TARBALL or --from to update)"
fi

# 2 instance + project + capture check
bash "$(dirname "$0")/caido_up.sh" || { echo "caido_up failed; fix before wiring the MCP" >&2; exit 1; }

# 3 MCP entry
MCP_BIN="$HOME_DIR/.local/bin/caido-mcp-server"
CFG="${OPENCODE_CONFIG:-$HOME_DIR/.config/opencode/opencode.json}"
if [ -x "$MCP_BIN" ] && [ -f "$CFG" ]; then
  python3 - "$CFG" "$MCP_BIN" "${CAIDO_URL:-http://127.0.0.1:8081}" <<'PY'
import json, sys
cfg, mcp_bin, url = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(cfg))
entry = {"command": [mcp_bin, "serve"], "enabled": True,
         "environment": {"CAIDO_URL": url}, "type": "local"}
d.setdefault("mcp", {})["caido"] = entry
json.dump(d, open(cfg, "w"), indent=2)
print(f"opencode.json: caido MCP -> {mcp_bin} serve ({url})")
PY
else
  echo "caido-mcp-server or opencode.json missing; MCP not wired" >&2
fi

# 4 the one human step
TOKENS="$HOME_DIR/.caido-mcp/tokens"
if [ -d "$TOKENS" ] && ls "$TOKENS"/*.json >/dev/null 2>&1; then
  echo "caido auth: token present"
else
  echo
  echo "One-time login (human):"
  echo "  CAIDO_URL=${CAIDO_URL:-http://127.0.0.1:8081} caido-mcp-server login"
  echo "  approve the device code, then re-run this script"
fi
