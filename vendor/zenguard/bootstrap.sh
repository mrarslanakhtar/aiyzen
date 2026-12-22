#!/usr/bin/env bash
# bootstrap.sh - point a harness at a scope folder and let the engine run.
#
#   mkdir -p ~/work/acme && cp scope.md ~/work/acme/      # the target's scope
#   bash bootstrap.sh ~/work/acme --target acme [--cron]
#
# What it does, in order:
#   1. checks the AYZEN engine is installed (this repo is its recon layer)
#   2. installs the 42 recon skills into $AIYZEN_HOME/skills and links the harness root
#   3. copies the loop into <campaign>/01_working/loop (+ lib) and writes campaign.env
#   4. builds the scope contract from <campaign>/scope.md
#   5. initialises the recon matrix and prints the one command to start
# It never touches the target and never sends a request.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CAMP="${1:?usage: bootstrap.sh <campaign-dir> [--target name] [--cron]}"
shift || true
TARGET=""
DO_CRON=0
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --cron) DO_CRON=1; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done
CAMP="$(mkdir -p "$CAMP" && cd "$CAMP" && pwd)"
TARGET="${TARGET:-$(basename "$CAMP")}"
AIYZEN_HOME="${AIYZEN_HOME:-$HOME/.aiyzen}"
HARNESS_SKILLS="${HARNESS_SKILLS:-$HOME/.config/opencode/skills}"
say() { printf '== %s\n' "$*"; }

mkdir -p "$CAMP/state"
export AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$TARGET" AIYZEN_BASE="$(dirname "$CAMP")"
say "campaign $CAMP (target $TARGET)"
if [ ! -d "$AIYZEN_HOME/scripts" ]; then
  cat >&2 <<EOF
AIYZEN engine not found at $AIYZEN_HOME.
This repository is the RECON LAYER of AIYZEN; install the engine first:
  curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
EOF
  exit 2
fi

say "install the recon skills"
mkdir -p "$AIYZEN_HOME/skills"
n=0
for src in "$HERE"/skills/*/; do
  name="$(basename "$src")"
  if [ -d "$AIYZEN_HOME/skills/$name" ]; then
    if ! diff -rq "$src" "$AIYZEN_HOME/skills/$name" >/dev/null 2>&1; then
      mkdir -p "$AIYZEN_HOME/.skill-backups/$(date +%s)"
      cp -a "$AIYZEN_HOME/skills/$name" "$AIYZEN_HOME/.skill-backups/$(date +%s)/$name"
    fi
  fi
  rsync -a "$src" "$AIYZEN_HOME/skills/$name/"
  n=$((n+1))
done
[ -d "$HARNESS_SKILLS" ] && for src in "$HERE"/skills/*/; do ln -sfn "$AIYZEN_HOME/skills/$(basename "$src")" "$HARNESS_SKILLS/$(basename "$src")"; done
echo "   $n skill(s) installed"

say "copy the loop + lib + resume"
mkdir -p "$CAMP/01_working/loop" "$CAMP/01_working/lib" "$CAMP/01_working/resume" "$CAMP/00_memory/loop"
rsync -a --exclude 'legacy/' "$HERE/automations/loop/" "$CAMP/01_working/loop/"
cp -f "$HERE/automations/lib/lib.sh" "$CAMP/01_working/lib/"
rsync -a "$HERE/automations/resume/" "$CAMP/01_working/resume/"
if [ ! -f "$CAMP/01_working/loop/campaign.env" ]; then
  sed -e "s#^AIYZEN_CAMPAIGN=.*#AIYZEN_CAMPAIGN=$CAMP#" \
      -e "s#^AIYZEN_TARGET=.*#AIYZEN_TARGET=$TARGET#" \
      -e "s#^AIYZEN_BASE=.*#AIYZEN_BASE=$(dirname "$CAMP")#" \
      -e "s#^AIYZEN_HOME=.*#AIYZEN_HOME=$AIYZEN_HOME#" \
      "$HERE/automations/loop/campaign.env.example" > "$CAMP/01_working/loop/campaign.env"
fi
echo "   loop installed, campaign.env written"

say "scope contract"
if [ ! -f "$CAMP/scope.md" ]; then
  echo "   scope.md missing - write the target scope there, then re-run" >&2
  exit 3
fi
python3 "$AIYZEN_HOME/scripts/scope_check.py" init --input "$CAMP/scope.md" --name "$TARGET" \
  --out "$CAMP/state/scope.json" 2>&1 | tail -1 || true

# the engine resolves a campaign as <base>/<target>: register this one explicitly
python3 - "$AIYZEN_HOME/config.json" "$TARGET" "$(dirname "$CAMP")" <<'PYC' || true
import json, sys
p, t, base = sys.argv[1:4]
try:
    d = json.load(open(p))
except (OSError, ValueError):
    d = {}
d.setdefault("bases", {})[t] = base
json.dump(d, open(p, "w"), indent=2, sort_keys=True)
PYC

say "vault"
VAULT="$CAMP/03_vaults/${TARGET}_obsidian_vault"
mkdir -p "$VAULT/.obsidian"
[ -f "$VAULT/.obsidian/app.json" ] || echo '{}' > "$VAULT/.obsidian/app.json"
[ -f "$VAULT/Work Hub.md" ] || printf -- '---\ntype: hub\ntags: [hub]\n---\n\n# Work Hub\n' > "$VAULT/Work Hub.md"
if [ -f "$AIYZEN_HOME/scripts/vault_registry.py" ]; then
  python3 "$AIYZEN_HOME/scripts/vault_registry.py" --vault "$TARGET=$VAULT" --ensure --register 2>&1 | tail -1 || true
fi
echo "   $VAULT"

# register the campaign where every engine tool discovers it
python3 - "$TARGET" "$CAMP" "$VAULT" <<'PYR' || true
import json, os, sys
t, camp, vault = sys.argv[1:4]
p = os.path.join(os.environ.get("HOME", ""), ".local/share/opencode/vault-sync.json")
os.makedirs(os.path.dirname(p), exist_ok=True)
try:
    d = json.load(open(p))
except (OSError, ValueError):
    d = {}
d[t] = {"campaign": camp, "base": os.path.dirname(camp), "target": t, "vault": vault}
json.dump(d, open(p, "w"), indent=2, sort_keys=True)
PYR

say "category loop + recon matrix"
python3 "$AIYZEN_HOME/scripts/category_loop.py" init --category recon --target "$TARGET" --base "$(dirname "$CAMP")" 2>&1 | head -1 || true
python3 "$CAMP/01_working/loop/recon_matrix.py" init 2>&1 | head -2

if [ "$DO_CRON" = "1" ]; then
  say "campaign cron"
  AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$TARGET" bash "$CAMP/01_working/loop/../../resume/install_campaign_cron.sh" "$CAMP" 2>/dev/null \
    || bash "$HERE/automations/resume/install_campaign_cron.sh" "$CAMP"
fi

cp -f "$HERE/automations/contract/skill_contract.json" "$CAMP/state/skill_contract.json" 2>/dev/null || true
say "first brain build + vault stamp"
python3 "$AIYZEN_HOME/scripts/hub_all.py" --target "$TARGET" >/dev/null 2>&1 || true
python3 "$AIYZEN_HOME/scripts/skill_sync.py" --target "$TARGET" --base "$(dirname "$CAMP")" >/dev/null 2>&1 || true

say "green gate"
python3 "$CAMP/01_working/loop/green_gate.py" 2>&1 | tail -3 || true

cat <<EOF

NEXT (one step):
  cd "$CAMP" && python3 01_working/loop/recon_matrix.py run

The loop runs unattended. It stops only at the ARTEX handover:
  bash 01_working/loop/handover_artex.sh    # operator reviews the bundle
EOF
