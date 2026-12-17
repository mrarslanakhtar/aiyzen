#!/usr/bin/env bash
# install_recon_tools.sh - install the core recon toolchain before recon starts.
# Downloads official GitHub release binaries into ~/.local/bin (or $AIYZEN_TOOLS_DIR).
# Usage: bash scripts/install_recon_tools.sh [--check]
set -u

BIN="${AIYZEN_TOOLS_DIR:-$HOME/.local/bin}"
CHECK=0
[ "${1:-}" = "--check" ] && CHECK=1
mkdir -p "$BIN"

case "$(uname -m)" in
  x86_64|amd64) ARCH=amd64 ;;
  aarch64|arm64) ARCH=arm64 ;;
  *) echo "unsupported architecture: $(uname -m)" >&2; exit 1 ;;
esac

REQUIRED="subfinder dnsx httpx naabu katana tlsx asnmap mapcidr waybackurls gau"
if [ "$CHECK" = 1 ]; then
  miss=""
  for t in $REQUIRED; do
    if ! command -v "$t" >/dev/null 2>&1 && [ ! -x "$BIN/$t" ]; then miss="$miss $t"; fi
  done
  [ -z "$miss" ] && { echo "recon tools: OK ($REQUIRED)"; exit 0; }
  echo "recon tools missing:$miss (run: bash scripts/install_recon_tools.sh)" >&2
  exit 1
fi

command -v curl >/dev/null 2>&1 || { echo "curl is required to download recon tools" >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is required to unpack recon tools" >&2; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
fail=0

asset_url() { # repo, pattern-regex
  local repo="$1" pat="$2" json
  json="$(curl -fsSL --max-time 30 "https://api.github.com/repos/$repo/releases/latest" 2>/dev/null)" || return 1
  printf '%s' "$json" | python3 -c '
import json,re,sys
try:
    d=json.load(sys.stdin)
except Exception:
    sys.exit(1)
pat=re.compile(sys.argv[1])
for a in d.get("assets") or []:
    n=a.get("name") or ""
    if pat.search(n):
        print(a.get("browser_download_url") or ""); break
' "$pat"
}

install_pd() {
  local tool="$1"
  if command -v "$tool" >/dev/null 2>&1 || [ -x "$BIN/$tool" ]; then
    echo "  ok $tool"; return 0
  fi
  local url="$TMP/$tool.zip"
  local dl
  dl="$(asset_url "projectdiscovery/$tool" "_linux_${ARCH}\\.zip$")" || true
  if [ -z "${dl:-}" ] || ! curl -fsSL --max-time 120 "$dl" -o "$url"; then
    echo "  FAIL $tool download (projectdiscovery/$tool linux-$ARCH)" >&2; fail=1; return 1
  fi
  python3 - "$url" "$BIN/$tool" "$tool" <<'PY'
import sys, zipfile, os, shutil
z, dst, tool = sys.argv[1:4]
tmp = dst + ".tmp"
with zipfile.ZipFile(z) as fh:
    name = next((n for n in fh.namelist() if os.path.basename(n) == tool), None)
    if not name:
        name = next((n for n in fh.namelist() if not n.endswith("/")), None)
    if not name:
        sys.exit("no binary in archive")
    with fh.open(name) as src, open(tmp, "wb") as out:
        shutil.copyfileobj(src, out)
os.chmod(tmp, 0o755)
os.replace(tmp, dst)
PY
  if [ -x "$BIN/$tool" ]; then echo "  installed $tool"; else echo "  FAIL $tool unpack" >&2; fail=1; fi
}

install_gau() {
  if command -v gau >/dev/null 2>&1 || [ -x "$BIN/gau" ]; then echo "  ok gau"; return 0; fi
  local dl url="$TMP/gau.tar.gz"
  dl="$(asset_url lc/gau "gau_.*_linux_${ARCH}\\.tar\\.gz$")" || true
  if [ -z "${dl:-}" ] || ! curl -fsSL --max-time 120 "$dl" -o "$url"; then
    echo "  FAIL gau download" >&2; fail=1; return 1
  fi
  tar -xzf "$url" -C "$TMP" 2>/dev/null || true
  local bin
  bin="$(find "$TMP" -type f -name gau -perm -u+x 2>/dev/null | head -1)"
  if [ -n "$bin" ]; then cp "$bin" "$BIN/gau" && chmod +x "$BIN/gau" && echo "  installed gau"; else echo "  FAIL gau unpack" >&2; fail=1; fi
}

install_waybackurls() {
  if command -v waybackurls >/dev/null 2>&1 || [ -x "$BIN/waybackurls" ]; then echo "  ok waybackurls"; return 0; fi
  local dl url="$TMP/wb.tar.gz"
  dl="$(asset_url tomnomnom/waybackurls "waybackurls-linux-${ARCH}-.*\\.tgz$")" || true
  if [ -z "${dl:-}" ] || ! curl -fsSL --max-time 120 "$dl" -o "$url"; then
    echo "  FAIL waybackurls download" >&2; fail=1; return 1
  fi
  tar -xzf "$url" -C "$TMP" 2>/dev/null || true
  local bin
  bin="$(find "$TMP" -type f -name waybackurls -perm -u+x 2>/dev/null | head -1)"
  if [ -n "$bin" ]; then cp "$bin" "$BIN/waybackurls" && chmod +x "$BIN/waybackurls" && echo "  installed waybackurls"; else echo "  FAIL waybackurls unpack" >&2; fail=1; fi
}

echo "installing recon tools into $BIN (linux-$ARCH)"
for t in subfinder dnsx httpx naabu katana tlsx asnmap mapcidr; do
  install_pd "$t" || true
done
install_gau || true
install_waybackurls || true
if [ "$fail" = 0 ]; then
  echo "recon tools installed: $BIN"
  exit 0
fi
echo "some recon tools failed; rerun: bash scripts/install_recon_tools.sh" >&2
exit 1
