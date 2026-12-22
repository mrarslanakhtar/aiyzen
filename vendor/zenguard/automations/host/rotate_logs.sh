#!/usr/bin/env bash
# Bound the logs that AIYZEN and its tools append to, so a long matrix run
# cannot fill the disk. Keeps one rotated generation per file.
set -u
MAX=$((20*1024*1024))
CAMP="${AIYZEN_CAMPAIGN:-$HOME/work/taps_im}"
dirs=("$HOME/.local/share/opencode" "$HOME/.local/share/caido" "$HOME/.aiyzen" \
      "$CAMP/00_memory/loop" "$CAMP/00_memory/loop/matrix" \
      "$HOME/tools/sb2" "$HOME/tools/burp-mcp")
for d in "${dirs[@]}"; do
  [ -d "$d" ] || continue
  find "$d" -maxdepth 2 -type f \( -name "*.log" -o -name "*.log.*" \) -size +20M 2>/dev/null | while read -r f; do
    case "$f" in *.1) continue;; esac
    cp -p "$f" "$f.1" 2>/dev/null && : > "$f"
  done
done
