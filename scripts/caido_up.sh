#!/usr/bin/env bash
# caido_up.sh - bring the Caido automation stack up and prove it works.
# Idempotent: safe from cron, from a skill, or by hand.
#
#   1. start the headless instance (deploy/bin/caido_start.sh, 127.0.0.1:8081)
#   2. ensure a selected project (scripts/caido_project.py; no UI needed)
#   3. verify: one proxied request is captured and readable through GraphQL
#
# Env: CAIDO_PORT (8081), CAIDO_PROJECT (aizen), CAIDO_URL, CAIDO_TEST_URL
set -u

AIYZEN_ROOT="${AIYZEN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
PORT="${CAIDO_PORT:-8081}"
URL="http://127.0.0.1:${PORT}"
PROJECT="${CAIDO_PROJECT:-aizen}"

start() {
  for s in "$HOME/.config/opencode/caido_start.sh" "$AIYZEN_ROOT/deploy/bin/caido_start.sh"; do
    [ -f "$s" ] || continue
    if grep -q '@HOME@' "$s"; then
      sed "s|@HOME@|$HOME|g" "$s" > /tmp/opencode/caido_start.local.sh
      bash /tmp/opencode/caido_start.local.sh
    else
      bash "$s"
    fi
    return 0
  done
  echo "no caido_start.sh found" >&2
  return 1
}

start || exit 1
for i in $(seq 1 15); do
  curl -s -m 2 -o /dev/null "$URL" && break
  sleep 1
done

python3 "$AIYZEN_ROOT/scripts/caido_project.py" --url "$URL" --name "$PROJECT" || exit 1

# prove the proxy writes and the API reads
BEFORE=$(python3 "$AIYZEN_ROOT/scripts/caido_history.py" --url "$URL" --count 2>/dev/null || echo 0)
curl -s -m 10 -x "$URL" "${CAIDO_TEST_URL:-http://example.com/}" -o /dev/null || true
sleep 1
AFTER=$(python3 "$AIYZEN_ROOT/scripts/caido_history.py" --url "$URL" --count 2>/dev/null || echo 0)
echo "caido: proxy captured $BEFORE -> $AFTER requests at $URL"
[ "$AFTER" -gt "$BEFORE" ] || { echo "caido: capture check failed" >&2; exit 1; }
