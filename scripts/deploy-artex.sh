#!/usr/bin/env bash
# One-command deploy for ARTEX (portable copy; ARTEX_DIR overrides the path).
#
# Builds the frontend if the embedded dist is empty, builds the Go binary WITH
# the embedui tag (without it the UI is a stub), swaps it into the running
# container, restarts, verifies, and resumes any task it paused.
#
#   ./deploy.sh              build, swap, restart, verify, resume
#   ./deploy.sh --no-pause   do not pause running tasks
#   ./deploy.sh --image      rebuild the whole image with docker compose instead
#
# Exit code 0 means the UI answered 200 and the embedded frontend is present.
set -euo pipefail

cd "${ARTEX_DIR:-$HOME/ARTEX}"
ROOT="$PWD"
PAUSE=1
MODE=binary
for arg in "$@"; do
  case "$arg" in
    --no-pause) PAUSE=0 ;;
    --image) MODE=image ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown flag: $arg" >&2; exit 2 ;;
  esac
done

say() { printf '\n== %s\n' "$*"; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

command -v go >/dev/null || die "go is not on PATH"
command -v docker >/dev/null || die "docker is not on PATH"

CID="$(docker compose ps -q artex 2>/dev/null | head -1)"
[ -n "$CID" ] || die "artex container is not running (docker compose up -d first)"

# --- API helpers: pause/resume running tasks so a restart is not a surprise ---
TOK=""
[ -r "$HOME/.artex/token" ] && TOK="$(cat "$HOME/.artex/token")"
# Refresh the token quietly so pause/resume works even after expiry.
if [ -x ./artex-cli ]; then
  ./artex-cli login >/dev/null 2>&1 || true
  [ -r "$HOME/.artex/token" ] && TOK="$(cat "$HOME/.artex/token")"
fi
api() { # method path [body]
  [ -n "$TOK" ] || return 1
  local m="$1" p="$2" b="${3:-}"
  if [ -n "$b" ]; then
    curl -sS -m 10 -X "$m" "http://127.0.0.1:8787$p" -H "Authorization: Bearer $TOK" \
      -H 'Content-Type: application/json' -d "$b"
  else
    curl -sS -m 10 -X "$m" "http://127.0.0.1:8787$p" -H "Authorization: Bearer $TOK"
  fi
}
paused_ids() {
  [ -n "$TOK" ] || return 0
  api GET /api/tasks 2>/dev/null | python3 -c '
import sys,json
try: d=json.load(sys.stdin)
except Exception: sys.exit(0)
items=d if isinstance(d,list) else (d.get("tasks") or d.get("items") or [])
for t in items:
    if (t.get("status") or "")=="running":
        print(t.get("id"))
' 2>/dev/null || true
}

PAUSED=""
if [ "$PAUSE" = 1 ]; then
  PAUSED="$(paused_ids | tr '\n' ' ' | sed 's/ *$//')"
  if [ -n "$PAUSED" ]; then
    say "pausing tasks: $PAUSED"
    ids="$(printf '%s' "$PAUSED" | python3 -c 'import sys,json;print(json.dumps([x for x in sys.stdin.read().split() if x]))')"
    api POST /api/tasks/control/batch "{\"task_ids\":$ids,\"action\":\"pause\"}" >/dev/null 2>&1 || echo "  (pause failed; continuing)"
  fi
fi

resume_tasks() {
  [ -n "${PAUSED:-}" ] || return 0
  say "resuming tasks: $PAUSED"
  ids="$(printf '%s' "$PAUSED" | python3 -c 'import sys,json;print(json.dumps([x for x in sys.stdin.read().split() if x]))')"
  api POST /api/tasks/control/batch "{\"task_ids\":$ids,\"action\":\"resume\"}" >/dev/null 2>&1 || echo "  (resume failed; resume manually)"
}
trap resume_tasks EXIT

if [ "$MODE" = image ]; then
  say "building the image (docker compose build)"
  docker compose build artex
  docker compose up -d artex
else
  say "frontend"
  if [ ! -f server/webui/dist/index.html ]; then
    [ -d web/node_modules ] || (cd web && npm ci)
    (cd web && NEXT_EXPORT=1 npm run build:static)
    mkdir -p server/webui/dist
    cp -a web/out/. server/webui/dist/
    echo "  built frontend into server/webui/dist"
  else
    echo "  server/webui/dist present, reusing"
  fi

  say "build (embedui)"
  V="$(git describe --tags --always --dirty 2>/dev/null || echo dev)"
  go build -tags embedui -ldflags "-s -w -X main.version=$V" -o artex ./cmd/artex
  if [ "$(strings artex | grep -c 'Frontend is not embedded')" != "0" ]; then
    die "built binary still contains the frontend stub; embedui tag missing"
  fi
  echo "  built artex (embedui), version $V"

  say "swap into container"
  docker cp artex "$CID:/app/artex"
  docker restart "$CID" >/dev/null
fi

say "wait for health"
for i in $(seq 1 30); do
  if curl -sf -m 3 http://127.0.0.1:8787/api/auth/status >/dev/null 2>&1; then break; fi
  sleep 2
done
curl -sf -m 5 http://127.0.0.1:8787/api/auth/status >/dev/null || die "engine did not come back up"

say "verify UI"
code="$(curl -s -o /tmp/artex-ui.html -w '%{http_code}' -m 5 http://127.0.0.1:8787/ || true)"
[ "$code" = "200" ] || die "UI root returned $code"
if grep -q "Frontend is not embedded" /tmp/artex-ui.html 2>/dev/null; then
  die "UI served the frontend stub"
fi
echo "  root HTTP $code, no stub"

say "verify routing"
if docker logs "$CID" --since 3m 2>&1 | grep -q '\[routing\] injected'; then
  docker logs "$CID" --since 3m 2>&1 | grep '\[routing\] injected' | tail -1
else
  echo "  (no routing line yet; it appears on the next planner or worker run)"
fi

say "done"
echo "task state:"
api GET /api/tasks 2>/dev/null | python3 -c '
import sys,json
try: d=json.load(sys.stdin)
except Exception: sys.exit(0)
items=d if isinstance(d,list) else (d.get("tasks") or d.get("items") or [])
for t in items:
    if (t.get("status") or "") in ("running","paused"):
        print("  #%s %s" % (t.get("id"), t.get("status")))
' 2>/dev/null || true
