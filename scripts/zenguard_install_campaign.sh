#!/usr/bin/env bash
# zenguard_install_campaign.sh - install the Zenguard recon layer into a campaign.
# Makes the recon loop tools + skill contract available to ANY campaign/project.
#
# usage: zenguard_install_campaign.sh <campaign-dir> [--target name] [--cron] [--init]
#   --target NAME   target name (default: basename of campaign dir)
#   --cron          install the campaign cron block (idempotent)
#   --init          initialise the recon matrix (all 42 recon skills x free models)
#
# Source layer: ${ZENGUARD_HOME:-$HOME/.aiyzen/zenguard}
# Idempotent; never deletes campaign data; copies only loop/lib/resume + contract.
set -euo pipefail

SELF="$(cd "$(dirname "$0")" && pwd)"
AIYZEN_HOME="${AIYZEN_HOME:-$(cd "$SELF/.." && pwd)}"
SRC="${ZENGUARD_HOME:-$AIYZEN_HOME/zenguard}"
[ -d "$SRC/automations/loop" ] || [ ! -d "$AIYZEN_HOME/vendor/zenguard/automations/loop" ] || SRC="$AIYZEN_HOME/vendor/zenguard"

CAMP="${1:?usage: zenguard_install_campaign.sh <campaign-dir> [--target name] [--cron] [--init]}"
shift || true
TARGET=""; DO_CRON=0; DO_INIT=0
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="$2"; shift 2;;
    --cron) DO_CRON=1; shift;;
    --init) DO_INIT=1; shift;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done

CAMP="$(cd "$CAMP" && pwd)"
TARGET="${TARGET:-$(basename "$CAMP")}"
BASE="${AIYZEN_BASE:-$(dirname "$CAMP")}"

[ -d "$SRC/automations/loop" ] || { echo "zenguard layer store missing at $SRC" >&2; exit 2; }

echo "== campaign $CAMP (target $TARGET, base $BASE)"
mkdir -p "$CAMP/01_working/loop" "$CAMP/01_working/lib" "$CAMP/01_working/resume" "$CAMP/00_memory/loop" "$CAMP/state"
rsync -a --exclude 'legacy/' "$SRC/automations/loop/" "$CAMP/01_working/loop/"
cp -f "$SRC/automations/lib/lib.sh" "$CAMP/01_working/lib/"
rsync -a "$SRC/automations/resume/" "$CAMP/01_working/resume/"
cp -f "$SRC/automations/contract/skill_contract.json" "$CAMP/state/skill_contract.json"

# campaign.env (only written if absent; keeps operator edits)
if [ ! -f "$CAMP/01_working/loop/campaign.env" ]; then
  sed -e "s#^AIYZEN_CAMPAIGN=.*#AIYZEN_CAMPAIGN=$CAMP#" \
      -e "s#^AIYZEN_TARGET=.*#AIYZEN_TARGET=$TARGET#" \
      -e "s#^AIYZEN_BASE=.*#AIYZEN_BASE=$BASE#" \
      -e "s#^AIYZEN_HOME=.*#AIYZEN_HOME=$AIYZEN_HOME#" \
      "$SRC/automations/loop/campaign.env.example" > "$CAMP/01_working/loop/campaign.env"
  echo "   campaign.env written"
else
  echo "   campaign.env exists (kept)"
fi

# register the campaign base in AIYZEN config (idempotent)
python3 - "$AIYZEN_HOME/config.json" "$TARGET" "$BASE" <<'PYC' || true
import json, sys
p, t, base = sys.argv[1:4]
try:
    d = json.load(open(p))
except (OSError, ValueError):
    d = {}
d.setdefault("bases", {})[t] = base
json.dump(d, open(p, "w"), indent=2, sort_keys=True)
PYC

if [ "$DO_INIT" = "1" ]; then
  ( cd "$CAMP" && AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$TARGET" AIYZEN_BASE="$BASE" \
      AIYZEN_HOME="$AIYZEN_HOME" python3 01_working/loop/recon_matrix.py init ) || true
fi
if [ "$DO_CRON" = "1" ]; then
  AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$TARGET" AIYZEN_BASE="$BASE" \
    bash "$CAMP/01_working/resume/install_campaign_cron.sh" "$CAMP" || true
fi
echo "== done"
