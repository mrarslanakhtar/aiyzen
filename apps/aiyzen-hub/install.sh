#!/usr/bin/env bash
# install.sh - deps + stack up + health check for the AIYZEN-HUB pack.
set -euo pipefail
APP="$(cd "$(dirname "$0")" && pwd)"
echo "[1/4] python deps"
pip3 install --quiet --break-system-packages networkx pyvis python-louvain graphviz neo4j kuzu 2>/dev/null \
  || pip3 install --quiet networkx pyvis python-louvain graphviz neo4j kuzu
echo "[2/4] env"
[ -f "$APP/.env" ] || cp "$APP/.env.example" "$APP/.env"
echo "[3/4] neo4j stack"
docker compose --env-file "$APP/.env" -f "$APP/docker-compose.yml" up -d
echo "[4/4] health"
for i in $(seq 1 30); do (echo > /dev/tcp/127.0.0.1/7687) 2>/dev/null && { echo "ready: bolt up"; exit 0; }; sleep 1; done
echo "bolt did not come up"; exit 1
