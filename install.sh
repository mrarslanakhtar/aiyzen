#!/usr/bin/env bash
# AIYS installer. Works from a clone or from curl | bash.
#
#   git clone https://github.com/mrarslanakhtar/arsenal-skills.git
#   cd arsenal-skills && ./install.sh
#
#   curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/arsenal-skills/master/install.sh | bash
#
# Options:
#   --home DIR      install root (default ~/.aiys)
#   --bin DIR       binary directory (default ~/.local/bin)
#   --no-skills     do not link skills into harness roots
#   --uninstall     remove the launcher and AIYS-owned skill links
set -euo pipefail

REPO_URL="https://github.com/mrarslanakhtar/arsenal-skills.git"
HOME_DIR="${AIYS_HOME:-$HOME/.aiys}"
BIN_DIR="${AIYS_BIN:-$HOME/.local/bin}"
DO_SKILLS=1
UNINSTALL=0
SOURCE_DIR=""

while [ $# -gt 0 ]; do
  case "$1" in
    --home) HOME_DIR="$2"; shift 2 ;;
    --bin) BIN_DIR="$2"; shift 2 ;;
    --no-skills) DO_SKILLS=0; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    --source) SOURCE_DIR="$2"; shift 2 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

HOME_DIR="${HOME_DIR/#\~/$HOME}"
BIN_DIR="${BIN_DIR/#\~/$HOME}"

remove_links() {
  for root in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills" \
              "$HOME/.config/opencode/skills" "$HOME/.hermes/skills"; do
    [ -d "$root" ] || continue
    find "$root" -maxdepth 1 -type l -lname "$HOME_DIR/skills/*" -delete 2>/dev/null || true
  done
}

if [ "$UNINSTALL" = "1" ]; then
  rm -f "$BIN_DIR/aiys"
  remove_links
  echo "removed AIYS launcher and skill links"
  echo "data kept at $HOME_DIR"
  exit 0
fi

if [ -z "$SOURCE_DIR" ]; then
  if [ -f "$(dirname "$0")/aiys/cli.py" ]; then
    SOURCE_DIR="$(cd "$(dirname "$0")" && pwd)"
  else
    tmp="$(mktemp -d)"
    git clone --depth 1 "$REPO_URL" "$tmp/arsenal-skills" >/dev/null 2>&1
    SOURCE_DIR="$tmp/arsenal-skills"
  fi
fi

if [ "$SOURCE_DIR" != "$HOME_DIR" ]; then
  mkdir -p "$HOME_DIR"
  tar -C "$SOURCE_DIR" \
    --exclude='.git' --exclude='recon' --exclude='dist' \
    --exclude='__pycache__' --exclude='*.pyc' \
    -cf - . | tar -C "$HOME_DIR" -xf -
fi

mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/aiys" <<EOF
#!/usr/bin/env bash
set -e
export AIYS_HOME="\${AIYS_HOME:-$HOME_DIR}"
export PYTHONPATH="\$AIYS_HOME\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m aiys "\$@"
EOF
chmod +x "$BIN_DIR/aiys"

if [ "$DO_SKILLS" = "1" ] && [ -x "$HOME_DIR/scripts/link.sh" ]; then
  "$HOME_DIR/scripts/link.sh" >/dev/null 2>&1 || true
fi
if [ -x "$HOME_DIR/scripts/opencode-commands.sh" ]; then
  "$HOME_DIR/scripts/opencode-commands.sh" >/dev/null 2>&1 || true
fi

echo "AIYS installed"
echo "  home: $HOME_DIR"
echo "  bin:  $BIN_DIR/aiys"
echo "  next: aiys doctor"
echo "        aiys init --scope scope.md --target example"
echo "        aiys run --target example"
