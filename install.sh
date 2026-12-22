#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
# AIYZEN installer. Works from a clone or from curl | bash.
#
#   git clone https://github.com/mrarslanakhtar/aiyzen.git
#   cd aiyzen && ./install.sh
#
#   curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
#
# Options:
#   --home DIR      install root (default ~/.aiyzen)
#   --bin DIR       binary directory (default ~/.local/bin)
#   --vault DIR     Obsidian vault (default ~/.aiyzen/aiyzen-vault)
#   --no-skills     do not link skills into harness roots
#   --no-deps       skip automatic system dependency installation (you must install: kuzu duckdb networkx pyvis python-louvain graphviz neo4j)
#   --no-tools      skip the recon toolchain download (subfinder dnsx httpx naabu katana tlsx asnmap mapcidr waybackurls gau)
#   --no-obsidian   skip Obsidian vault and MCP configuration
#   --uninstall     remove the launcher and AIYZEN-owned skill links
set -euo pipefail

REPO_URL="https://github.com/mrarslanakhtar/aiyzen.git"
HOME_DIR="${AIYZEN_HOME:-$HOME/.aiyzen}"
BIN_DIR="${AIYZEN_BIN:-$HOME/.local/bin}"
VAULT="${AIYZEN_VAULT:-}"
DO_SKILLS=1
DO_DEPS=1
DO_OBSIDIAN=1
DO_TOOLS=1
UNINSTALL=0
SOURCE_DIR=""

while [ $# -gt 0 ]; do
  case "$1" in
    --home) HOME_DIR="$2"; shift 2 ;;
    --bin) BIN_DIR="$2"; shift 2 ;;
    --vault) VAULT="$2"; shift 2 ;;
    --no-skills) DO_SKILLS=0; shift ;;
    --no-deps) DO_DEPS=0; shift ;;
    --no-tools) DO_TOOLS=0; shift ;;
    --no-obsidian) DO_OBSIDIAN=0; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    --source) SOURCE_DIR="$2"; shift 2 ;;
    -h|--help) sed -n '3,19p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

HOME_DIR="${HOME_DIR/#\~/$HOME}"
BIN_DIR="${BIN_DIR/#\~/$HOME}"
VAULT="${VAULT:-$HOME_DIR/aiyzen-vault}"
VAULT="${VAULT/#\~/$HOME}"

remove_links() {
  for root in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills" \
              "$HOME/.config/opencode/skills" "$HOME/.hermes/skills"; do
    [ -d "$root" ] || continue
    find "$root" -maxdepth 1 -type l -lname "$HOME_DIR/skills/*" -delete 2>/dev/null || true
  done
}

ensure_cmd() {
  cmd="$1"; pkg="$2"
  command -v "$cmd" >/dev/null 2>&1 && return 0
  [ "$DO_DEPS" = "1" ] || return 0
  if command -v apt-get >/dev/null 2>&1; then
    echo "installing dependency: $pkg"
    if command -v sudo >/dev/null 2>&1; then
      sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq || true
      sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$pkg" || true
    else
      DEBIAN_FRONTEND=noninteractive apt-get update -qq || true
      DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$pkg" || true
    fi
  fi
}

install_deps() {
  ensure_cmd python3 python3
  ensure_cmd pip3 python3-pip
  ensure_cmd git git
  ensure_cmd curl curl
  ensure_cmd jq jq
  ensure_cmd dig dnsutils
  ensure_cmd crontab cron
  ensure_cmd openssl openssl
  ensure_cmd node nodejs
  ensure_cmd npm npm
  if [ "$DO_DEPS" = "1" ] && command -v pip3 >/dev/null 2>&1; then
    python3 -c "import kuzu, duckdb, networkx, pyvis, neo4j" >/dev/null 2>&1 || \
      pip3 install --quiet --user --break-system-packages kuzu duckdb networkx pyvis python-louvain graphviz neo4j >/dev/null 2>&1 || \
      pip3 install --quiet --user kuzu duckdb networkx pyvis python-louvain graphviz neo4j >/dev/null 2>&1 || \
      pip3 install --quiet --break-system-packages kuzu duckdb networkx pyvis python-louvain graphviz neo4j >/dev/null 2>&1 || \
      pip3 install --quiet kuzu duckdb networkx pyvis python-louvain graphviz neo4j >/dev/null 2>&1 || \
        echo "WARN: python deps install failed; install manually: pip3 install --user --break-system-packages kuzu duckdb networkx pyvis python-louvain graphviz neo4j"
  fi
  if ! command -v obsidian-mcp >/dev/null 2>&1 && command -v npm >/dev/null 2>&1 && [ "$DO_DEPS" = "1" ]; then
    echo "installing Obsidian MCP"
    npm install -g obsidian-mcp >/dev/null 2>&1 || sudo npm install -g obsidian-mcp >/dev/null 2>&1 || true
  fi
  if ! command -v opencode >/dev/null 2>&1; then
    echo "warning: opencode CLI not found; set the agent command with: aiyzen config agent_cmd '...'"
  fi
}

install_obsidian() {
  [ "$DO_OBSIDIAN" = "1" ] || return 0
  [ "$DO_DEPS" = "1" ] || return 0
  # MCP server is what the agent needs; the desktop app is best-effort
  if ! command -v obsidian-mcp >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
    echo "installing obsidian-mcp"
    npm install -g obsidian-mcp >/dev/null 2>&1 || sudo npm install -g obsidian-mcp >/dev/null 2>&1 || echo "warning: npm install -g obsidian-mcp failed (hub notes still build; rerun: sudo npm i -g obsidian-mcp)"
  fi
  if command -v obsidian >/dev/null 2>&1; then return 0; fi
  case "$(uname -s)" in
    Linux)
      if grep -qi microsoft /proc/version 2>/dev/null; then
        echo "WSL detected: desktop Obsidian skipped (hub builds from markdown + obsidian-mcp)"
        return 0
      fi
      if command -v snap >/dev/null 2>&1; then
        echo "installing Obsidian (snap)"; sudo snap install obsidian --classic >/dev/null 2>&1 || true
      elif command -v flatpak >/dev/null 2>&1; then
        echo "installing Obsidian (flatpak)"; flatpak install -y flathub md.obsidian.Obsidian >/dev/null 2>&1 || true
      elif command -v apt-get >/dev/null 2>&1; then
        url="$(curl -fsSL https://api.github.com/repos/obsidianmd/obsidian-releases/releases/latest 2>/dev/null | jq -r '.assets[]|select(.name|test("amd64.deb$"))|.browser_download_url' 2>/dev/null | head -1)"
        if [ -n "$url" ] && [ "$url" != "null" ]; then
          echo "installing Obsidian (deb)"
          deb="$(mktemp --suffix=.deb)"
          curl -fsSL "$url" -o "$deb" && (sudo dpkg -i "$deb" >/dev/null 2>&1 || sudo apt-get install -f -y -qq >/dev/null 2>&1 || true)
          rm -f "$deb"
        fi
      fi
      ;;
    Darwin)
      if command -v brew >/dev/null 2>&1; then
        echo "installing Obsidian (brew)"; brew install --cask obsidian >/dev/null 2>&1 || true
      fi
      ;;
  esac
  command -v obsidian >/dev/null 2>&1 || echo "note: Obsidian desktop app not installed (vault + obsidian-mcp are ready; install the app from obsidian.md if you want the GUI)"
}

configure_obsidian() {
  [ "$DO_OBSIDIAN" = "1" ] || return 0
  mkdir -p "$VAULT/.obsidian"
  [ -f "$VAULT/.obsidian/app.json" ] || echo '{}' > "$VAULT/.obsidian/app.json"
  if [ ! -f "$VAULT/Work Hub.md" ]; then
    printf '%s\n' '---' 'type: hub' 'tags: [hub]' '---' '' '# Work Hub' '' 'Shared engine vault. Per-engagement vaults live inside each engagement folder.' > "$VAULT/Work Hub.md"
  fi
  if command -v obsidian-mcp >/dev/null 2>&1; then
    mkdir -p "$HOME/.config/opencode"
    python3 - "$HOME/.config/opencode/opencode.json" "$VAULT" <<'PYVAULT'
import glob, json, os, re, shutil, sys
path = sys.argv[1]
main_vault = sys.argv[2]
vaults = [("main", main_vault)]
seen = {os.path.realpath(main_vault)}
for pat in ("~/.*/*-vault", "~/*/*-vault", "~/*/*/*-vault", "~/*/*/*/*-vault", "~/*/*/*/*/*-vault"):
    for p in glob.glob(os.path.expanduser(pat)):
        rp = os.path.realpath(p)
        if rp in seen or not os.path.isdir(os.path.join(p, ".obsidian")):
            continue
        seen.add(rp)
        vid = re.sub(r"[^A-Za-z0-9._-]+", "-", os.path.basename(os.path.dirname(p)) or "vault").strip("-")
        vaults.append((vid or "vault", p))
cmd = ["obsidian-mcp", "serve"]
for vid, vp in vaults[:10]:
    cmd += ["--vault", f"{vid}={vp}"]
data = {}
if os.path.exists(path):
    shutil.copy2(path, path + ".bak-aiyzen")
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception:
        data = {}
data.setdefault("mcp", {})["obsidian"] = {"type": "local", "command": cmd, "enabled": True}
data["mcp"].setdefault("silverbullet", {"type": "http", "url": "http://127.0.0.1:3000/.mcp", "enabled": True})
data["mcp"].setdefault("silverbullet-desktop", {"type": "http", "url": "http://127.0.0.1:3001/.mcp", "enabled": True})
with open(path, "w", encoding="utf-8") as fh:
    json.dump(data, fh, indent=2, sort_keys=True)
    fh.write("\n")
PYVAULT
  fi
  AIYZEN_HOME="$HOME_DIR" PYTHONPATH="$HOME_DIR" python3 -m aiyzen config vault "$VAULT" >/dev/null 2>&1 || true
}

if [ "$UNINSTALL" = "1" ]; then
  # stop agents (per-project advisor daemons from older installs are cleaned up too)
  for p in $(ps -eo pid,args | awk -v root="$HOME_DIR" '/apps\/advisor-live\/daemon\.py --target|hub_feeder\.py --target/ && !/awk/ && index($0, root) {print $1}'); do kill "$p" 2>/dev/null || true; done
  # managed cron block + known AIYZEN lines, keep user jobs
  if [ -z "${AIYZEN_NO_CRON:-}" ] && command -v crontab >/dev/null 2>&1; then
    crontab -l 2>/dev/null | awk -v root="$HOME_DIR" '
      /# BEGIN AIYZEN \(managed\)/ {skip=1; next}
      /# END AIYZEN \(managed\)/ {skip=0; next}
      skip {next}
      index($0, root) && /advisor_ensure\.sh|hub_feeder\.py|skill_sync\.py --auto|doctrine_guard\.py|mcp_guard_ensure\.sh|caido_start\.sh|opencode-snapshot-health\.sh|aiyzen-sync|advisor_daemon\.py/ {next}
      {print}' | crontab - 2>/dev/null || true
  fi
  # installed plugins / keepers
  rm -f "$HOME/.config/opencode/plugins/vault-autosync.ts" "$HOME/.config/opencode/plugins/advisor-feed.ts" "$HOME/.config/opencode/plugins/auto-fallback.ts"
  for f in advisor_ensure.sh mcp_guard_ensure.sh mcp_guard.py caido_start.sh caido_login.sh sync-harnesses.sh aiyzen-root no-skills advisor-targets.json; do rm -f "$HOME/.config/opencode/$f"; done
  if [ -f "$HOME/.config/opencode/opencode.json" ]; then
    python3 - "$HOME/.config/opencode/opencode.json" <<'PYU'
import json, os, sys
p = sys.argv[1]
home = os.path.expanduser("~")
cfg = os.path.join(home, ".config", "opencode")
claude = os.path.join(home, ".claude")
try:
    d = json.load(open(p)); m = d.get("mcp", {})
    for k in ("obsidian", "silverbullet", "silverbullet-desktop"):
        m.pop(k, None)
    def managed(x):
        full = os.path.expanduser(x)
        return os.path.basename(full) in ("DOCTRINE.md", "RULES.md", "AGENTS.md", "CLAUDE.md") and os.path.dirname(full) in (cfg, claude)
    d["instructions"] = [x for x in d.get("instructions", []) if not managed(x)]
    json.dump(d, open(p, "w"), indent=2)
except Exception:
    pass
PYU
  fi
  rm -f "$BIN_DIR/aiyzen" "$BIN_DIR/aiyzen-hub" "$BIN_DIR/aiyzen-sync" "$BIN_DIR/opencode-snapshot-health.sh" "$BIN_DIR/community"
  # prune the backups our installer created (never user files)
  for n in DOCTRINE.md RULES.md AGENTS.md advisor_ensure.sh mcp_guard_ensure.sh caido_start.sh caido_login.sh \
           advisor-feed.ts vault-autosync.ts auto-fallback.ts aiyzen-sync aiyzen-hub \
           opencode-snapshot-health.sh advisor-targets.json opencode.json; do
    rm -f "$HOME/.config/opencode/$n".bak-* "$HOME/.config/opencode/plugins/$n".bak-* \
          "$BIN_DIR/$n".bak-* "$HOME/.claude/$n".bak-* 2>/dev/null || true
  done
  remove_links
  echo "removed AIYZEN automation, launcher, keepers and skill links"
  echo "data kept at $HOME_DIR (vault + campaigns untouched); delete it manually for a full purge"
  exit 0
fi

if [ -z "$SOURCE_DIR" ]; then
  if [ -f "$(dirname "$0")/aiyzen/cli.py" ]; then
    SOURCE_DIR="$(cd "$(dirname "$0")" && pwd)"
  else
    if ! command -v git >/dev/null 2>&1; then
      ensure_cmd git git
    fi
    if ! command -v git >/dev/null 2>&1; then
      echo "ERROR: git is required to install AIYZEN. Install git (for example: sudo apt-get update && sudo apt-get install -y git) and re-run." >&2
      exit 1
    fi
    tmp="$(mktemp -d)"
    if ! git clone --depth 1 "$REPO_URL" "$tmp/aiyzen" >/dev/null 2>&1; then
      echo "ERROR: could not clone $REPO_URL (check network access, then re-run)." >&2
      exit 1
    fi
    SOURCE_DIR="$tmp/aiyzen"
  fi
fi

install_deps

if [ "$SOURCE_DIR" != "$HOME_DIR" ]; then
  mkdir -p "$HOME_DIR"
  tar -C "$SOURCE_DIR" \
    --exclude='.git' --exclude='recon' --exclude='dist' --exclude='vendor' \
    --exclude='__pycache__' --exclude='*.pyc' \
    -cf - . | tar -C "$HOME_DIR" -xf -
fi

# Zenguard recon layer: vendored at vendor/zenguard in the master repo, installed
# to the historical runtime path $HOME_DIR/zenguard. A leftover clone's .git is
# moved (never deleted) to $HOME_DIR/.stale so the runtime is not a second working copy.
if [ -d "$SOURCE_DIR/vendor/zenguard" ]; then
  mkdir -p "$HOME_DIR/zenguard"
  tar -C "$SOURCE_DIR/vendor/zenguard" --exclude='.git' --exclude='__pycache__' -cf - . | tar -C "$HOME_DIR/zenguard" -xf -
  if [ -d "$HOME_DIR/zenguard/.git" ]; then
    mkdir -p "$HOME_DIR/.stale"
    mv "$HOME_DIR/zenguard/.git" "$HOME_DIR/.stale/zenguard-git-$(date +%Y%m%d%H%M%S)" 2>/dev/null || true
  fi
fi

# Prune stale root-level files that have moved into docs/ or parts/. Move
# (not delete) so it is recoverable; only touch a root .md when a copy exists
# under docs/ or parts/, so unique root files (README.md, PARTS.md,
# PUBLIC_CONTENT.md) are never moved.
stale_dir="$HOME_DIR/.stale"
for f in "$HOME_DIR"/*.md; do
  [ -e "$f" ] || continue
  base="$(basename "$f")"
  if [ -f "$HOME_DIR/docs/$base" ] || [ -f "$HOME_DIR/parts/$base" ]; then
    mkdir -p "$stale_dir"
    mv "$f" "$stale_dir/$base"
  fi
done

mkdir -p "$BIN_DIR"
sed "s|@AIYZEN_HOME@|$HOME_DIR|g" "$HOME_DIR/scripts/aiyzen_launcher.sh" > "$BIN_DIR/aiyzen"
chmod +x "$BIN_DIR/aiyzen"

if [ "$DO_TOOLS" = "1" ] && [ -x "$HOME_DIR/scripts/install_recon_tools.sh" ]; then
  bash "$HOME_DIR/scripts/install_recon_tools.sh" || echo "warning: some recon tools are missing; rerun: bash $HOME_DIR/scripts/install_recon_tools.sh"
fi

install_obsidian
configure_obsidian

if [ "$DO_SKILLS" = "1" ] && [ -x "$HOME_DIR/scripts/link.sh" ]; then
  "$HOME_DIR/scripts/link.sh" >/dev/null 2>&1 || true
fi
python3 "$HOME_DIR/scripts/build_categories.py" >/dev/null 2>&1 || true
if [ -x "$HOME_DIR/scripts/opencode-commands.sh" ]; then
  "$HOME_DIR/scripts/opencode-commands.sh" >/dev/null 2>&1 || true
fi

# automations, rules, plugins, cron, verifier (everything except keys)
mkdir -p "$HOME/.config/opencode" "$HOME_DIR"
[ -f "$HOME/.config/opencode/opencode.json" ] || echo '{}' > "$HOME/.config/opencode/opencode.json"
mkdir -p "$HOME_DIR"
[ -f "$HOME_DIR/env.example" ] || cp "$HOME_DIR/deploy/env.example" "$HOME_DIR/env.example" 2>/dev/null || true
if [ -f "$HOME_DIR/scripts/install_automations.py" ]; then
  AIYZEN_VERSION="$(git -C "$SOURCE_DIR" rev-parse --short HEAD 2>/dev/null || true)"
  export AIYZEN_VERSION
  if [ "$DO_SKILLS" = "1" ]; then
    AIYZEN_ROOT="$HOME_DIR" python3 "$HOME_DIR/scripts/install_automations.py" --root "$HOME_DIR" >/dev/null 2>&1 || true
  else
    AIYZEN_ROOT="$HOME_DIR" python3 "$HOME_DIR/scripts/install_automations.py" --root "$HOME_DIR" --no-skills >/dev/null 2>&1 || true
  fi
  python3 "$HOME_DIR/scripts/hub_feeder.py" --auto --ensure >/dev/null 2>&1 || true
  if command -v service >/dev/null 2>&1; then
    sudo service cron start >/dev/null 2>&1 || true
  fi
  sleep 1
  if ! python3 "$HOME_DIR/scripts/ready.py"; then
    echo "install finished but AIYZEN is NOT ready - fix the defects above and run:"
    echo "  python3 $HOME_DIR/scripts/ready.py --fix"
    exit 1
  fi
fi

# make ~/.local/bin reachable (idempotent, marker-guarded)
if ! printf '%s' ":$PATH:" | grep -q ":$BIN_DIR:"; then
  wrote=0
  for rc in "$HOME/.bashrc" "$HOME/.zshrc" "$HOME/.profile"; do
    [ -f "$rc" ] || continue
    if ! grep -q "aiyzen PATH marker" "$rc" 2>/dev/null; then
      printf '\n# aiyzen PATH marker\nexport PATH="%s:$PATH"\nexport AIYZEN_ROOT="%s"\n' "$BIN_DIR" "$HOME_DIR" >> "$rc"
    elif ! grep -q "aiyzen root marker" "$rc" 2>/dev/null && ! grep -q 'AIYZEN_ROOT=' "$rc" 2>/dev/null; then
      printf '\n# aiyzen root marker\nexport AIYZEN_ROOT="%s"\n' "$HOME_DIR" >> "$rc"
    fi
    wrote=1
  done
  if [ "$wrote" = "0" ]; then
    printf '# aiyzen PATH marker\nexport PATH="%s:$PATH"\nexport AIYZEN_ROOT="%s"\n' "$BIN_DIR" "$HOME_DIR" > "$HOME/.profile"
    printf '# aiyzen PATH marker\nexport PATH="%s:$PATH"\nexport AIYZEN_ROOT="%s"\n' "$BIN_DIR" "$HOME_DIR" > "$HOME/.bashrc"
    echo "note: created $HOME/.profile and $HOME/.bashrc adding $BIN_DIR to PATH (open a new shell, or: export PATH=\"$BIN_DIR:\$PATH\")"
  else
    echo "note: added $BIN_DIR to PATH in your shell rc (open a new shell, or: export PATH=\"$BIN_DIR:\$PATH\")"
  fi
fi
echo "AIYZEN installed"
echo "  home: $HOME_DIR"
echo "  bin:  $BIN_DIR/aiyzen"
echo "  vault: $VAULT"
echo "  keys: cp $HOME_DIR/env.example $HOME_DIR/env && edit it (or run: opencode auth login)"
echo "  next: aiyzen doctor   (ready gate already passed)"
echo "        aiyzen init --scope scope.md --target example"
echo "        aiyzen run --target example"
