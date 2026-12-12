#!/usr/bin/env bash
# Sync AIYZEN skills into every harness root.
#
# Non-destructive by design:
#   - symlink mode: replace an existing symlink or fill a gap; never touch a real directory
#   - copy mode:   refresh a real directory that is byte-identical to the repo;
#                  keep anything that differs (a native or locally edited skill)
#
# Nothing is deleted. Nothing is moved. Native skills survive untouched.
set -uo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$repo/skills"
[ -d "$SRC" ] || { echo "no skills dir at $SRC" >&2; exit 1; }

# root:mode  — copy mode for harnesses that cannot see the host filesystem (containers)
targets=(
  "$HOME/.agents/skills:symlink"
  "$HOME/.claude/skills:symlink"
  "$HOME/.codex/skills:symlink"
  "$HOME/.config/opencode/skills:symlink"
  "$HOME/.hermes/skills:symlink"
  "$HOME/ARTEX/skills:copy"
)

linked=0; refreshed=0; kept=0; filled=0; skipped=0

for entry in "${targets[@]}"; do
  root="${entry%:*}"; mode="${entry##*:}"
  [ -d "$root" ] || { printf '%-42s ABSENT (skipped)\n' "$root"; continue; }
  l=0; r=0; k=0; f=0
  for skill in "$SRC"/*/; do
    name="$(basename "$skill")"
    dst="$root/$name"

    if [ "$mode" = "symlink" ]; then
      if [ -L "$dst" ]; then
        ln -sfn "$skill" "$dst"; l=$((l+1))
      elif [ ! -e "$dst" ]; then
        ln -sfn "$skill" "$dst"; f=$((f+1))
      else
        # real directory: keep it, it is native or locally edited
        k=$((k+1))
      fi
    else
      if [ -L "$dst" ]; then
        rm -f "$dst"; cp -a "$skill" "$dst"; r=$((r+1))
      elif [ ! -e "$dst" ]; then
        cp -a "$skill" "$dst"; f=$((f+1))
      elif diff -rq --exclude=__pycache__ "$skill" "$dst" >/dev/null 2>&1; then
        rm -rf "$dst"; cp -a "$skill" "$dst"; r=$((r+1))
      else
        k=$((k+1))   # differs from the repo: keep the native version
      fi
    fi
  done
  printf '%-42s mode=%-7s linked=%-4s refreshed=%-4s filled=%-4s native-kept=%s\n' \
    "$root" "$mode" "$l" "$r" "$f" "$k"
  linked=$((linked+l)); refreshed=$((refreshed+r)); filled=$((filled+f)); kept=$((kept+k))
done

echo "---"
echo "linked=$linked refreshed=$refreshed filled=$filled native-kept=$kept"
