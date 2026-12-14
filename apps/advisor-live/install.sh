#!/usr/bin/env bash
# Install the live advisor: plugin, config, cron keep-alive, first start.
# Never pushes anywhere. Idempotent: re-running updates the plugin and cron only.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PLUGIN_DIR="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}/plugins"
CONFIG="${ADVISOR_CONFIG:-$HOME/.config/opencode/advisor-targets.json}"

mkdir -p "$PLUGIN_DIR" "$(dirname "$CONFIG")" "$HOME/.local/share/opencode"

# 1. plugin (back up any previous copy)
if [ -f "$PLUGIN_DIR/advisor-feed.ts" ]; then
  cp "$PLUGIN_DIR/advisor-feed.ts" "$PLUGIN_DIR/advisor-feed.ts.bak-$(date +%s)"
fi
cp "$HERE/plugin/advisor-feed.ts" "$PLUGIN_DIR/advisor-feed.ts"
echo "plugin: $PLUGIN_DIR/advisor-feed.ts"

# 2. config, created once from the example
if [ ! -f "$CONFIG" ]; then
  cp "$HERE/targets.example.json" "$CONFIG"
  echo "config: $CONFIG (edit the targets and the pre_sync path)"
else
  echo "config: $CONFIG (kept)"
fi

# 3. executable bits
chmod +x "$HERE/daemon.py" "$HERE/ensure.sh"

# 4. cron keep-alive, guarded so re-runs do not duplicate lines
CRON_TMP="$(mktemp)"
crontab -l 2>/dev/null > "$CRON_TMP" || true
if ! grep -q "$HERE/ensure.sh" "$CRON_TMP"; then
  printf '@reboot %s/ensure.sh >/dev/null 2>&1\n* * * * * %s/ensure.sh >/dev/null 2>&1\n' "$HERE" "$HERE" >> "$CRON_TMP"
  crontab "$CRON_TMP"
  echo "cron: installed (@reboot and every minute)"
else
  echo "cron: already present"
fi
rm -f "$CRON_TMP"

# 5. first start
"$HERE/ensure.sh"

cat <<EOF

Installed. Next:
  1. edit $CONFIG (target names, bases, model, interval, pre_sync)
  2. run: $HERE/ensure.sh
  3. start a new OpenCode session; the plugin injects the newest advice on prompt
  4. watch:  tail -f <campaign>/state/advisor.log
EOF
