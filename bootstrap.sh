#!/usr/bin/env bash
# bootstrap.sh - fully automated AIYZEN + AIYZEN-HUB setup. Idempotent.
# Works on a clean machine and from any harness prompt (see INSTALL.md).
# Run: bash bootstrap.sh [--artex-url URL] [--no-docker]
#
# This is install.sh (the single install path: deps, rules, plugins, cron,
# skills, launcher, ready gate) plus the optional graph stack, ARTEX bridge and
# a smoke test. Anything install-specific belongs in install.sh, not here.
set -uo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
ARTEX=""; NODOCKER=0; BROWSER=0
while [ $# -gt 0 ]; do case "$1" in
  --artex-url) ARTEX="${2:-}"; shift 2;;
  --no-docker) NODOCKER=1; shift;;
  --with-browse) BROWSER=1; shift;;
  *) echo "unknown: $1"; exit 2;; esac; done
say(){ echo ":: $*"; }
ok(){ echo "  ok $*"; }

say "AIYZEN bootstrap (repo $REPO)"

# 1 the engine install: one path, one root, ready gate enforced there
bash "$REPO/install.sh" || { echo "install.sh failed - fix the defects above and re-run"; exit 1; }
ok "install.sh complete"

# 2 optional browser automation (one human pairing step after install)
if [ "$BROWSER" = 1 ]; then
  bash "$REPO/scripts/install_browse.sh" && ok "browse installed (pair it: browse pair)"
else say "browse skipped (pass --with-browse to install browser automation)"; fi

# 3 optional graph DB stack (Neo4j + Affine behind apps/aiyzen-hub)
if [ "$NODOCKER" = 0 ] && command -v docker >/dev/null 2>&1; then
  cp -n "$REPO/apps/aiyzen-hub/.env.example" "$REPO/apps/aiyzen-hub/.env" 2>/dev/null || true
  docker compose --env-file "$REPO/apps/aiyzen-hub/.env" -f "$REPO/apps/aiyzen-hub/docker-compose.yml" up -d >/dev/null 2>&1 \
    && for i in $(seq 1 30); do (echo >/dev/tcp/127.0.0.1/7687) 2>/dev/null && { ok "neo4j up"; break; }; sleep 1; done
else say "docker skipped (--no-docker or no docker)"; fi

# 3 optional ARTEX bridge
if [ -n "$ARTEX" ]; then python3 "$REPO/scripts/artex_connect.py" --url "$ARTEX" && ok "artex MCP registered"; fi

# 4 smoke
bash "$REPO/apps/aiyzen-hub/tests/smoke.sh" >/dev/null 2>&1 && ok "smoke pass" || say "smoke warnings (non-fatal)"

cat <<EOF

AIYZEN + AIYZEN-HUB ready.
- start a campaign: aiyzen init --scope scope.md --target <t>
- feed the hub every run:  aiyzen-hub feed <target>
- view:  aiyzen-hub serve <target>  |  Neo4j http://127.0.0.1:7474  |  Obsidian vault
- ARTEX (optional):  python3 $REPO/scripts/artex_connect.py --url http://127.0.0.1:8787/mcp

Restart the harness once so MCP + plugin load.
EOF
