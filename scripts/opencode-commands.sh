#!/usr/bin/env bash
# Generate OpenCode slash commands from the skills in this repo.
# Each command loads the matching SKILL.md and executes it, instead of
# relying on description-based auto-discovery alone.
set -u
repo="$(cd "$(dirname "$0")/.." && pwd)"
cmd_dir="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/commands"
mkdir -p "$cmd_dir"
for skill in "$repo"/skills/*/; do
  name="$(basename "$skill")"
  file="$skill/SKILL.md"
  [ -f "$file" ] || continue
  desc=$(awk '/^description:/{sub(/^description: */,"");gsub(/^"|"$/,"");print;exit}' "$file")
  [ -n "$desc" ] || desc="$name recon skill"
  cat > "$cmd_dir/$name.md" <<EOF
---
description: $desc Usage: /$name <target-domain-or-host>
---

# /$name

Operating procedure: **~/.config/opencode/skills/$name/SKILL.md** (also in ~/.agents/skills, ~/.claude/skills, ~/.codex/skills, ~/.hermes/skills — same file, symlinked).

Read that file and **execute it as the procedure for this task**. Do not summarize it back to me.

Arguments: \$ARGUMENTS
If no target was given, ask for the in-scope domain/host before running anything.

Rules for this run:
- Run the skill's pipeline, not a description of it.
- Every claim needs a command + its output in the transcript.
- Follow the skill's DEPTH CONTRACT and stop gates; do not stop at the apex host.
- Write results under the campaign work dir the skill's OUTPUT section specifies (never another project).
EOF
  echo "wrote $cmd_dir/$name.md"
done
