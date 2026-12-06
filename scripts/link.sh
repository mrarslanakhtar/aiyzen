#!/usr/bin/env bash
# Symlink every skill in this repo into every harness skill root.
# - replaces existing symlinks
# - backs up a real directory (never deletes it), then links the arsenal copy
# - idempotent: re-runs only refresh links
set -u
repo="$(cd "$(dirname "$0")/.." && pwd)"
roots=(
  "$HOME/.agents/skills"        # omp
  "$HOME/.claude/skills"        # Claude Code
  "$HOME/.codex/skills"         # Codex
  "$HOME/.config/opencode/skills" # OpenCode
  "$HOME/.hermes/skills"        # Hermes
)
backup_root="${ARSENAL_BACKUP:-$HOME/.arsenal-backup}"
stamp="$(date +%Y%m%dT%H%M%S)"
linked=0
backed=0
for root in "${roots[@]}"; do
  mkdir -p "$root"
  for skill in "$repo"/skills/*/; do
    name="$(basename "$skill")"
    target="$root/$name"
    if [ -L "$target" ] || [ ! -e "$target" ]; then
      ln -sfn "$skill" "$target" && linked=$((linked + 1))
    else
      # real directory: preserve it, then point the harness at the arsenal copy
      safe="$(printf '%s' "$root" | sed "s#$HOME/##; s#/#-#g")"
      mkdir -p "$backup_root/$safe"
      mv "$target" "$backup_root/$safe/$name.$stamp"
      ln -sfn "$skill" "$target"
      echo "backed up $target -> $backup_root/$safe/$name.$stamp"
      backed=$((backed + 1))
    fi
  done
done
echo "linked=$linked backed_up=$backed skills=$(ls -d "$repo"/skills/*/ | wc -l)"
