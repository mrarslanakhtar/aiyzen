#!/usr/bin/env bash
# Mirror this skill into every harness skill directory.
# Canonical copy: ~/.agents/skills/hackerone-report
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NAME="$(basename "$ROOT")"

DESTINATIONS=(
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.config/opencode/skills"
  "$HOME/.hermes/skills"
  "$HOME/.gemini/config/skills"
)

have_rsync=0
if command -v rsync >/dev/null 2>&1; then
  have_rsync=1
fi

for base in "${DESTINATIONS[@]}"; do
  mkdir -p "$base"
  target="$base/$NAME"
  if [ "$target" = "$ROOT" ]; then
    continue
  fi
  if [ "$have_rsync" -eq 1 ]; then
    rsync -a --delete --exclude "__pycache__" --exclude ".DS_Store" "$ROOT/" "$target/"
  else
    rm -rf "$target"
    cp -a "$ROOT" "$target"
    find "$target" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
  fi
  printf 'synced %s\n' "$target"
done

printf 'canonical %s\n' "$ROOT"
