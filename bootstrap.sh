#!/usr/bin/env bash
# bootstrap.sh - fully automated AIYZEN + AIYZEN-HUB setup. Idempotent.
# Works on a clean machine and from any harness prompt (see INSTALL.md).
# Run: bash bootstrap.sh [--artex-url URL] [--no-docker]
set -uo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
ARTEX=""; NODOCKER=0
while [ $# -gt 0 ]; do case "$1" in
  --artex-url) ARTEX="${2:-}"; shift 2;;
  --no-docker) NODOCKER=1; shift;;
  *) echo "unknown: $1"; exit 2;; esac; done
say(){ echo ":: $*"; }
ok(){ echo "  ok $*"; }

say "AIYZEN bootstrap (repo $REPO)"

# 1 python deps
say "python deps"
pip3 install --quiet --break-system-packages networkx pyvis python-louvain graphviz neo4j kuzu duckdb 2>/dev/null \
  || pip3 install --quiet networkx pyvis python-louvain graphviz neo4j kuzu duckdb 2>/dev/null || say "pip issues (continue)"

# 2 engine vault (isolated shared engine vault)
V="$HOME/.aiyzen/aiyzen-vault"; mkdir -p "$V/.obsidian" "$V/Targets"
[ -f "$V/.obsidian/app.json" ] || echo '{}' > "$V/.obsidian/app.json"
[ -f "$V/.obsidian/graph.json" ] || echo '{"showTags":true,"colorGroups":[]}' > "$V/.obsidian/graph.json"
ok "vault $V"

# 3 opencode config: register vault + plugin + optional artex
CFG="$HOME/.config/opencode/opencode.json"
# plugin is installed regardless of an existing config so a fresh harness gets autosync
mkdir -p "$HOME/.config/opencode/plugins"
cp "$REPO/plugins/vault-autosync.ts" "$HOME/.config/opencode/plugins/" 2>/dev/null && ok "autosync plugin installed"
cp "$REPO/plugins/advisor-feed.ts" "$HOME/.config/opencode/plugins/" 2>/dev/null && ok "advisor-feed plugin installed"
install -m 755 "$REPO/scripts/advisor_ensure.sh" "$HOME/.config/opencode/advisor_ensure.sh" 2>/dev/null && ok "advisor ensure installed"
if command -v crontab >/dev/null 2>&1; then
  { crontab -l 2>/dev/null | grep -v 'advisor_ensure.sh'; \
    echo "@reboot $HOME/.config/opencode/advisor_ensure.sh >/dev/null 2>&1"; \
    echo "* * * * * $HOME/.config/opencode/advisor_ensure.sh"; } | crontab - 2>/dev/null && ok "advisor cron installed"
fi
export AIYZEN_ROOT="${AIYZEN_ROOT:-$REPO}"
if [ -f "$CFG" ]; then
  python3 "$REPO/scripts/vault_registry.py" --vault "main=$V" --ensure --register >/dev/null 2>&1 && ok "vault registered in MCP"
  [ -n "$ARTEX" ] && python3 "$REPO/scripts/artex_connect.py" --url "$ARTEX" && ok "artex MCP registered"
else
  say "no opencode config; skipping MCP registration (run scripts/vault_registry.py later)"
fi

# 4 CLI on PATH
mkdir -p "$HOME/.local/bin"
ln -sf "$REPO/scripts/aiyzen-hub" "$HOME/.local/bin/aiyzen-hub" && chmod +x "$REPO/scripts/aiyzen-hub" && ok "aiyzen-hub CLI -> ~/.local/bin"
ln -sf "$REPO/scripts/hub_leads.py" "$HOME/.local/bin/hub_leads.py" 2>/dev/null || true

# 5 graph DB stack
if [ "$NODOCKER" = 0 ] && command -v docker >/dev/null 2>&1; then
  cp -n "$REPO/apps/aiyzen-hub/.env.example" "$REPO/apps/aiyzen-hub/.env" 2>/dev/null || true
  docker compose --env-file "$REPO/apps/aiyzen-hub/.env" -f "$REPO/apps/aiyzen-hub/docker-compose.yml" up -d >/dev/null 2>&1 \
    && for i in $(seq 1 30); do (echo >/dev/tcp/127.0.0.1/7687) 2>/dev/null && { ok "neo4j up"; break; }; sleep 1; done
else say "docker skipped (--no-docker or no docker)"; fi

# 6 smoke
bash "$REPO/apps/aiyzen-hub/tests/smoke.sh" >/dev/null 2>&1 && ok "smoke pass" || say "smoke warnings (non-fatal)"

cat <<EOF

AIYZEN + AIYZEN-HUB ready.
- start a campaign: vault_registry.py --vault <id>=~/proj/<proj>_obsidian_vault --ensure --register
- feed the hub every run:  aiyzen-hub feed <target>
- view:  aiyzen-hub serve <target>  |  Neo4j http://127.0.0.1:7474  |  Obsidian vault
- ARTEX (optional):  aiyzen-hub/.. or: python3 $REPO/scripts/artex_connect.py --url http://127.0.0.1:8787/mcp
python3 "$REPO/scripts/install_automations.py" --root "$REPO" >/dev/null 2>&1 || say "automation install issues (run scripts/install_automations.py)"
python3 "$REPO/scripts/verify_install.py" || say "verify_install reported defects"

Restart the harness once so MCP + plugin load.
EOF
