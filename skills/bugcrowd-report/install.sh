#!/usr/bin/env bash
# Install bugcrowd-report into Agent Skills directories.
#
# Usage:
#   ./install.sh              # copy into detected harness skill dirs
#   ./install.sh --link       # symlink instead of copy (good for git pull)
#   ./install.sh --copy       # copy (default)
#   ./install.sh --all        # create every known harness dir, even if absent
#   ./install.sh --dest DIR   # install into one custom skills directory
#
# No personal paths are hardcoded. Works on Linux, macOS, and WSL.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="$(basename "$ROOT")"
MODE="copy"
ALL=0
DEST=""

while [ $# -gt 0 ]; do
  case "$1" in
    --link) MODE="link" ;;
    --copy) MODE="copy" ;;
    --all) ALL=1 ;;
    --dest)
      shift
      [ $# -gt 0 ] || { echo "--dest needs a directory" >&2; exit 2; }
      DEST="$1"
      ;;
    -h|--help)
      sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      exit 2
      ;;
  esac
  shift
done

XDG="${XDG_CONFIG_HOME:-$HOME/.config}"

DESTINATIONS=()
if [ -n "$DEST" ]; then
  DESTINATIONS=("$DEST")
else
  DESTINATIONS+=(
    "$HOME/.agents/skills"
    "$HOME/.claude/skills"
    "$HOME/.codex/skills"
    "$XDG/opencode/skills"
  )
  # Add harness dirs only when the harness exists, unless --all.
  for candidate in "$HOME/.hermes/skills" "$HOME/.gemini/config/skills"; do
    if [ "$ALL" -eq 1 ] || [ -d "$(dirname "$candidate")" ]; then
      DESTINATIONS+=("$candidate")
    fi
  done
fi

copy_skill() {
  local source="$1" target="$2"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --delete \
      --exclude '.git' --exclude '__pycache__' --exclude '.DS_Store' \
      "$source/" "$target/"
    find "$target" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
  else
    rm -rf "$target"
    cp -a "$source" "$target"
    rm -rf "$target/.git"
    find "$target" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
    find "$target" -name '.DS_Store' -delete 2>/dev/null || true
  fi
}

for base in "${DESTINATIONS[@]}"; do
  mkdir -p "$base"
  target="$base/$NAME"
  if [ "$target" = "$ROOT" ]; then
    echo "skip $target (source)"
    continue
  fi
  if [ "$MODE" = "link" ]; then
    rm -rf "$target"
    ln -s "$ROOT" "$target"
    echo "linked $target -> $ROOT"
  else
    copy_skill "$ROOT" "$target"
    echo "copied $target"
  fi
done

echo
echo "Installed $NAME."
echo "Load it from your agent's skill picker, or mention Bugcrowd report / VRT."
