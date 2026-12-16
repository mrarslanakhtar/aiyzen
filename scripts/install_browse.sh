#!/usr/bin/env bash
# install_browse.sh - install the browse CLI and register it with OpenCode.
# Idempotent. Never touches /usr/bin/browse (Debian's xdg-open alias).
#
#   bash install_browse.sh          install binary + MCP entry, print pairing steps
#   bash install_browse.sh --check  report state only, change nothing
#   bash install_browse.sh --pair   print a pairing code and wait for the browser
#
# Optional: pairing is the one human step. After that the agent drives the browser unattended.
set -euo pipefail

BIN_OPENCODE="${HOME}/.opencode/bin/opencode"
BIN_BROWSE="${HOME}/.local/bin/browse"
CHECK=0
PAIR=0
for a in "$@"; do
  case "$a" in
    --check) CHECK=1 ;;
    --pair) PAIR=1 ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown: $a" >&2; exit 2 ;;
  esac
done

have() { command -v "$1" >/dev/null 2>&1; }

state() {
  if [ -x "$BIN_BROWSE" ]; then
    echo "binary:   $BIN_BROWSE ($("$BIN_BROWSE" version 2>/dev/null || echo unknown))"
  else
    echo "binary:   missing"
  fi
  "$BIN_BROWSE" status 2>/dev/null | sed -n '1,3p;10,16p' || true
}

if [ "$CHECK" = 1 ]; then
  echo "browse check"
  state
  exit 0
fi

if [ "$PAIR" = 1 ]; then
  [ -x "$BIN_BROWSE" ] || { echo "browse not installed; run: bash $0" >&2; exit 1; }
  exec "$BIN_BROWSE" pair
fi

# 1 the binary (official installer, checksum-verified), only when missing
if [ ! -x "$BIN_BROWSE" ]; then
  echo "installing browse into ~/.local/bin"
  curl -fsSL https://opencode.ai/browse/install | bash -s -- --no-setup
else
  echo "browse present: $("$BIN_BROWSE" version 2>/dev/null || echo unknown)"
fi

# 2 the MCP entry for OpenCode (uses the explicit binary path; safe to re-run)
if [ -x "$BIN_OPENCODE" ]; then
  "$BIN_BROWSE" install --agent opencode --no-open --no-wait --no-modify-path || true
else
  echo "opencode not found at $BIN_OPENCODE; skip agent registration"
fi

# 3 state + the one human step
echo
"$BIN_BROWSE" status 2>/dev/null | sed -n '1,16p' || true
echo
echo "Pairing (one human step):"
echo "  1) Chrome extension: https://chromewebstore.google.com/detail/mfnicocicmmlkpjnaffgihfjhdgjkdjg"
echo "  2) run: browse pair   (or: bash $0 --pair) and enter the code in the extension"
echo "  3) verify: browse status --json"
echo
echo "Windows Chrome cannot reach 127.0.0.1:19988 from WSL? Then:"
echo "  browse set hostname 0.0.0.0 && browse restart   and use the WSL IP in the extension"
