#!/usr/bin/env bash
# smoke.sh - verify the pack wiring without needing live campaign data.
set -euo pipefail
APP="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$APP/../.." && pwd)"
fail=0
chk(){ if eval "$2" >/dev/null 2>&1; then echo "ok  $1"; else echo "FAIL $1"; fail=1; fi; }
chk "hubctl executable" "[ -x '$APP/hubctl' ]"
chk "docker compose valid" "docker compose -f '$APP/docker-compose.yml' config"
chk "pack.json valid" "python3 -c \"import json;json.load(open('$APP/pack.json'))\""
chk "hub_all present" "[ -f '$REPO/scripts/hub_all.py' ]"
chk "neo4j_ingest present" "[ -f '$REPO/scripts/neo4j_ingest.py' ]"
chk "python neo4j driver" "python3 -c 'import neo4j'"
chk "python networkx" "python3 -c 'import networkx'"
chk "hubctl help" "'$APP/hubctl' help"
[ "$fail" = 0 ] && echo "PASS" || { echo "FAILURES"; exit 1; }
