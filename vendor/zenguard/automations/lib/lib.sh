#!/usr/bin/env bash
# lib.sh - resolve campaign parameters for every script in this kit.
# Source it:  . "$(dirname "$0")/../../lib/lib.sh"
# Resolution order: exported env > campaign.env (walking up from the script) > defaults.
# Nothing is project-specific: any project works by setting AIYZEN_CAMPAIGN.

_aiyzen_find_up() { # _aiyzen_find_up <start-dir> <relative-file>
  local dir="$1" want="$2"
  while [ "$dir" != "/" ]; do
    for cand in "$dir/$want" "$dir/loop/$want" "$dir/zenguard/$want"; do
      [ -f "$cand" ] && { echo "$cand"; return 0; }
    done
    dir="$(dirname "$dir")"
  done
  return 1
}

if [ -z "${AIYZEN_ENV_LOADED:-}" ]; then
  _envf="$(_aiyzen_find_up "$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)" campaign.env || true)"
  if [ -n "${_envf:-}" ]; then
    # fill-only: an exported AIYZEN_* always wins over campaign.env
    while IFS='=' read -r _k _v; do
      case "$_k" in ''|'#'*) continue;; esac
      [ -n "${!_k:-}" ] && continue
      export "$_k=$_v"
    done < "$_envf"
  fi
  AIYZEN_ENV_LOADED=1
fi

export AIYZEN_CAMPAIGN="${AIYZEN_CAMPAIGN:-$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/../.." 2>/dev/null && pwd)}"
export AIYZEN_TARGET="${AIYZEN_TARGET:-$(basename "$AIYZEN_CAMPAIGN")}"
export AIYZEN_BASE="${AIYZEN_BASE:-$(dirname "$AIYZEN_CAMPAIGN")}"
export AIYZEN_HOME="${AIYZEN_HOME:-$HOME/.aiyzen}"
export CAIDO_PORT="${CAIDO_PORT:-8081}"
export BROWSE_RELAY_PORT="${BROWSE_RELAY_PORT:-19988}"
export SILVERBULLET_PORT="${SILVERBULLET_PORT:-3000}"
export BURP_MCP_PORT="${BURP_MCP_PORT:-9876}"
export ARTEX_PORT="${ARTEX_PORT:-8787}"
