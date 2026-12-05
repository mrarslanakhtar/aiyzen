#!/usr/bin/env bash
# Symlink every skill in this repo into every harness skill root.
# Idempotent: replaces existing symlinks, never touches real directories.
set -u
repo="$(cd "$(dirname "$0")/.." && pwd)"
roots=(
  "$HOME/.agents/skills"        # omp
  "$HOME/.claude/skills"        # Claude Code
  "$HOME/.codex/skills"         # Codex
  "$HOME/.config/opencode/skills" # OpenCode
  "$HOME/.hermes/skills"        # Hermes
)
for root in "${roots[@]}"; do
  mkdir -p "$root"
  for skill in "$repo"/skills/*/; do
    name="$(basename "$skill")"
    target="$root/$name"
    if [ -L "$target" ] || [ ! -e "$target" ]; then
      ln -sfn "$skill" "$target" && echo "linked $target -> $skill"
    else
      echo "SKIP  $target (real directory exists)" >&2
    fi
  done
done
