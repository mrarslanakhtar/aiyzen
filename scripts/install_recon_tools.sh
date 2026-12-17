#!/usr/bin/env bash
# install_recon_tools.sh - install the recon toolchain before recon starts.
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

CORE="subfinder dnsx httpx naabu katana tlsx asnmap mapcidr waybackurls gau"
EXTRA="cdncheck uncover nuclei urlfinder chaos gospider subjs unfurl findomain gowitness amass"
if [ "$CHECK" = 1 ]; then
  miss=""
  for t in $CORE $EXTRA; do
    if ! command -v "$t" >/dev/null 2>&1 && [ ! -x "$BIN/$t" ]; then miss="$miss $t"; fi
  done
  [ -z "$miss" ] && { echo "recon tools: OK ($CORE $EXTRA)"; exit 0; }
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

present() { command -v "$1" >/dev/null 2>&1 || [ -x "$BIN/$1" ]; }

unpack_zip() { # archive dst binary
  python3 - "$1" "$2" "$3" <<'PY'
import sys, zipfile, os, shutil
z, dst, tool = sys.argv[1:4]
tmp = dst + ".tmp"
with zipfile.ZipFile(z) as fh:
    names = [n for n in fh.namelist() if not n.endswith("/")]
    name = next((n for n in names if os.path.basename(n) == tool), None) or (names[0] if names else None)
    if not name:
        sys.exit("no binary in archive")
    with fh.open(name) as src, open(tmp, "wb") as out:
        shutil.copyfileobj(src, out)
os.chmod(tmp, 0o755)
os.replace(tmp, dst)
PY
}

unpack_tar() { # archive tmpdir dst binary
  local arc="$1" dir="$2" dst="$3" tool="$4"
  tar -xf "$arc" -C "$dir" 2>/dev/null || true
  local found
  found="$(find "$dir" -type f -name "$tool" 2>/dev/null | head -1)"
  if [ -n "$found" ]; then cp "$found" "$dst" && chmod +x "$dst"; return 0; fi
  return 1
}

install_bin() { # tool repo asset-regex kind(core|extra)
  local tool="$1" repo="$2" pat="$3" group="${4:-core}"
  if present "$tool"; then echo "  ok $tool"; return 0; fi
  local dl="" arc="$TMP/$tool.dl" dir="$TMP/$tool.d"
  mkdir -p "$dir"
  dl="$(asset_url "$repo" "$pat")" || true
  if [ -z "${dl:-}" ] || ! curl -fsSL --max-time 180 "$dl" -o "$arc"; then
    echo "  FAIL $tool download ($repo)" >&2; [ "$group" = core ] && fail=1; return 1
  fi
  case "$dl" in
    *.zip) unpack_zip "$arc" "$BIN/$tool" "$tool" ;;
    *.tar.gz|*.tgz) unpack_tar "$arc" "$dir" "$BIN/$tool" "$tool" || { echo "  FAIL $tool unpack" >&2; [ "$group" = core ] && fail=1; return 1; } ;;
    *) cp "$arc" "$BIN/$tool" && chmod +x "$BIN/$tool" ;;
  esac
  if [ -x "$BIN/$tool" ]; then echo "  installed $tool"; else echo "  FAIL $tool unpack" >&2; [ "$group" = core ] && fail=1; fi
}

echo "installing recon tools into $BIN (linux-$ARCH)"
# core tools required by the recon phase
for t in subfinder dnsx httpx naabu katana tlsx asnmap mapcidr; do
  install_bin "$t" "projectdiscovery/$t" "_linux_${ARCH}\\.zip$" core || true
done
install_bin gau "lc/gau" "gau_.*_linux_${ARCH}\\.tar\\.gz$" core || true
install_bin waybackurls "tomnomnom/waybackurls" "waybackurls-linux-${ARCH}-.*\\.tgz$" core || true

# additional tools used by the deeper recon skills (best effort)
for t in cdncheck uncover urlfinder; do
  install_bin "$t" "projectdiscovery/$t" "_linux_${ARCH}\\.zip$" extra || true
done
install_bin nuclei "projectdiscovery/nuclei" "_linux_${ARCH}\\.zip$" extra || true
install_bin chaos "projectdiscovery/chaos-client" "_linux_${ARCH}\\.zip$" extra || true
GOSPIDER_ARCH=arm64
[ "$ARCH" = amd64 ] && GOSPIDER_ARCH=x86_64
install_bin gospider "jaeles-project/gospider" "gospider_.*_linux_${GOSPIDER_ARCH}\\.zip$" extra || true
install_bin subjs "lc/subjs" "subjs_.*_linux_${ARCH}\\.tar\\.gz$" extra || true
install_bin unfurl "tomnomnom/unfurl" "unfurl-linux-${ARCH}-.*\\.tgz$" extra || true
install_bin findomain "Findomain/Findomain" "findomain-linux.*\\.zip$" extra || true
install_bin gowitness "sensepost/gowitness" "gowitness-.*-linux-${ARCH}$" extra || true
install_bin amass "owasp-amass/amass" "amass_linux_${ARCH}\\.tar\\.gz$" extra || true

if [ "$fail" = 0 ]; then
  echo "recon tools installed: $BIN"
  exit 0
fi
echo "some core recon tools failed; rerun: bash scripts/install_recon_tools.sh" >&2
exit 1
