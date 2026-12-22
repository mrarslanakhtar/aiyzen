#!/usr/bin/env bash
# install_campaign_cron.sh - install this kit's cron lines for ANY campaign.
# usage: bash install_campaign_cron.sh [campaign-dir]
# Reads campaign.cron, substitutes @CAMPAIGN@ @TARGET@ @HOME@, and adds only
# lines whose marker (# name) is not already in the crontab.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
CAMP="${1:-${AIYZEN_CAMPAIGN:-$(cd "$HERE/../.." && pwd)}}"
TARGET="${AIYZEN_TARGET:-$(basename "$CAMP")}"
TPL="$HERE/campaign.cron"
[ -f "$TPL" ] || { echo "missing $TPL" >&2; exit 2; }
added=0
CRON_TMP=$(mktemp /tmp/zg_cron.XXXXXX)
# cron has a minimal PATH: install the tool paths once so browse/env helpers resolve
if ! crontab -l 2>/dev/null | grep -q "^PATH="; then
  { echo "PATH=$HOME/.local/bin:$HOME/go/bin:$HOME/.opencode/bin:/usr/local/bin:/usr/bin:/bin"; crontab -l 2>/dev/null; } > "$CRON_TMP"
  crontab "$CRON_TMP" && rm -f "$CRON_TMP"
  echo "added   PATH"
fi
while IFS= read -r line; do
  case "$line" in ''|\#*) continue;; esac
  line="${line//@CAMPAIGN@/$CAMP}"
  line="${line//@TARGET@/$TARGET}"
  line="${line//@HOME@/$HOME}"
  line="${line//@CAMPAIGN_PARENT@/$(dirname "$CAMP")}"
  key="$(printf '%s' "$line" | grep -oE '# [a-z-]+$' | sed 's/# //')"
  [ -z "$key" ] && continue
  cur=$(crontab -l 2>/dev/null)
  case "$line" in
    *@CAMPAIGN@*) : ;;
    *) if printf '%s\n' "$cur" | grep -qF "$line"; then echo "exists  $key"; continue; fi ;;
  esac
  # the marker alone collides across campaigns: the line must also name THIS campaign
  if printf '%s\n' "$cur" | grep "# $key\$" | grep -qF "$CAMP"; then
    old=$(printf '%s\n' "$cur" | grep "# $key\$" | grep -F "$CAMP" | head -1)
    if [ "$old" = "$line" ]; then
      echo "exists  $key"
    else
      printf '%s\n' "$cur" | awk -v k="# $key" -v c="$CAMP" '!(index($0,k) && index($0,c))' > "$CRON_TMP"
      printf '%s\n' "$line" >> "$CRON_TMP"
      crontab "$CRON_TMP" && echo "updated $key"
      rm -f "$CRON_TMP"
      added=$((added + 1))
    fi
  else
    { printf '%s\n' "$cur"; printf '%s\n' "$line"; } > "$CRON_TMP"
    crontab "$CRON_TMP" && rm -f "$CRON_TMP"
    echo "added   $key"
    added=$((added + 1))
  fi
done < "$TPL"
echo "campaign=$CAMP target=$TARGET added=$added"
