#!/usr/bin/env bash
# Keep the local services up across reboots: SilverBullet hub (3000),
# browse relay (19988) and Caido (8081). Idempotent; safe every 5 minutes.
set -u
if ! curl -sf -m 3 --noproxy '*' -o /dev/null http://127.0.0.1:3000/ 2>/dev/null; then
  ( cd $HOME/tools/sb2 && nohup bin/silverbullet -L 127.0.0.1 -p 3000 $HOME/tools/sb2 >> server-3000.log 2>&1 & )
fi
if ! curl -sf -m 3 --noproxy '*' -o /dev/null http://127.0.0.1:19988/ 2>/dev/null; then
  nohup browse serve >> "$HOME/.local/state/browse-serve.log" 2>&1 &
fi
bash "$HOME/.config/opencode/caido_start.sh" >/dev/null 2>&1 || true
