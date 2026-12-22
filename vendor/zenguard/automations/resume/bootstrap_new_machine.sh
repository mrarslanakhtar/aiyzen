#!/usr/bin/env bash
# bootstrap_new_machine.sh - make a fresh clone of this campaign usable.
# Idempotent. Does not start any recon and does not remove PAUSE_TESTING.
#
#   bash 01_working/resume/bootstrap_new_machine.sh            # core setup + verify
#   bash 01_working/resume/bootstrap_new_machine.sh --cron     # also install campaign cron
#   bash 01_working/resume/bootstrap_new_machine.sh --check    # verify only
set -uo pipefail
CRON_TMP=$(mktemp /tmp/zg_cron.XXXXXX)

CAMP="$(cd "$(dirname "$0")/../.." && pwd)"
for _env in "$CAMP/zenguard/campaign.env" "$CAMP/01_working/loop/campaign.env"; do
  [ -f "$_env" ] || continue
  # only fill what the environment does not already define
  while IFS='=' read -r _k _v; do
    case "$_k" in ''|'#'*|' '*|'#'*) continue;; esac
    [ -n "${!_k:-}" ] && continue
    [ -d "$_v" ] || [ "${_k#AIYZEN_}" = "$_k" ] || case "$_k" in AIYZEN_HOME) continue;; esac
    export "$_k=$_v"
  done < "$_env"
  break
done
TARGET="${AIYZEN_TARGET:-$(basename "$CAMP")}"
BASE="${AIYZEN_BASE:-$(dirname "$CAMP")}"
AIYZEN="${AIYZEN_HOME:-$HOME/.aiyzen}"
VAULT="$CAMP/03_vaults/${TARGET}_obsidian_vault"
DO_CRON=0
CHECK_ONLY=0
for a in "$@"; do
  [ "$a" = "--cron" ] && DO_CRON=1
  [ "$a" = "--check" ] && CHECK_ONLY=1
done

say() { printf '== %s\n' "$*"; }

say "campaign $CAMP (base $BASE)"
for f in state/scope.json AGENTS.md scope.md 01_working/loop/model_rotation.py 03_vaults/${TARGET}_obsidian_vault; do
  [ -e "$CAMP/$f" ] && echo "   ok   $f" || echo "   MISS $f"
done

if [ "$CHECK_ONLY" = 0 ]; then
  if [ ! -d "$AIYZEN/scripts" ]; then
    say "AIYZEN engine not found at $AIYZEN"
    echo "   install it first: curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash"
    exit 2
  fi
  say "vault registry"
  python3 "$AIYZEN/scripts/vault_registry.py" --vault "$TARGET=$VAULT" --ensure --register 2>&1 | tail -3

  say "brain rebuild"
  python3 "$AIYZEN/scripts/hub_store.py" --target "$TARGET" --base "$BASE" --force 2>&1 | tail -2

  say "hub feed"
  aiyzen-hub feed "$TARGET" 2>&1 | tail -3 || python3 "$AIYZEN/scripts/hub_all.py" --target "$TARGET" --base "$BASE" 2>&1 | tail -3

  if [ "$DO_CRON" = 1 ]; then
    say "campaign cron"
    if [ -x "$CAMP/01_working/resume/install_campaign_cron.sh" ]; then
      AIYZEN_CAMPAIGN="$CAMP" AIYZEN_TARGET="$TARGET" bash "$CAMP/01_working/resume/install_campaign_cron.sh" "$CAMP"
    else
      echo "install_campaign_cron.sh missing - substituting inline"
      while read -r line; do
        case "$line" in \#*|"") continue;; esac
        line="${line//@CAMPAIGN@/$CAMP}"; line="${line//@TARGET@/$TARGET}"; line="${line//@HOME@/$HOME}"
        line="${line//@CAMPAIGN_PARENT@/$(dirname "$CAMP")}"
        key=$(echo "$line" | grep -oE '# [a-z-]+$' | tr -d '# ')
        [ -z "$key" ] && continue
        if crontab -l 2>/dev/null | grep -q "# $key\$"; then
          echo "   exists  $key"
        else
          { crontab -l 2>/dev/null; echo "$line"; } > "$CRON_TMP"
          crontab "$CRON_TMP" && rm -f "$CRON_TMP"
          echo "   added   $key"
        fi
      done < "$CAMP/01_working/resume/campaign.cron"
    fi
  else
    say "cron skipped (pass --cron to install 01_working/resume/campaign.cron)"
  fi
fi

say "verify"
python3 "$AIYZEN/scripts/ready.py" 2>&1 | tail -1
python3 "$AIYZEN/scripts/loop_monitor.py" --target "$TARGET" --base "$BASE" 2>&1 | tail -1
python3 "$AIYZEN/scripts/vault_graph.py" --vault "$VAULT" --check 2>&1 | sed -n '2p'
python3 "$CAMP/01_working/loop/recon_matrix.py" status 2>&1 | head -1
if [ -f "$CAMP/state/PAUSE_TESTING" ] || [ -f "$CAMP/state/PAUSE_MATRIX" ]; then echo "== pause present (PAUSE_TESTING/PAUSE_MATRIX): recon held"; else echo "== no pause file: recon may run"; fi
echo "== done. Read 01_working/resume/RESUME.md next."
