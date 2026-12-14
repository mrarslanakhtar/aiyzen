#!/usr/bin/env bash
# Idempotent keep-alive for the live advisor daemons. Safe to run every minute.
#
# Reads the target list from the config and starts any daemon that is not running.
# A target may set its own model, interval and watch list.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
CONFIG="${ADVISOR_CONFIG:-$HOME/.config/opencode/advisor-targets.json}"
DAEMON="$HERE/daemon.py"

if [ ! -f "$DAEMON" ]; then
  echo "advisor ensure: daemon.py missing at $DAEMON" >&2
  exit 0
fi
if [ ! -f "$CONFIG" ]; then
  echo "advisor ensure: no config at $CONFIG (run install.sh)" >&2
  exit 0
fi

python3 - "$CONFIG" "$HERE" "${ADVISOR_BASE:-$HOME/recon}" <<'PY'
import json, os, subprocess, sys
cfg_path, here, base = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(cfg_path, encoding="utf-8"))
# auto-register campaigns created after install (state/ exists, not in targets)
have = {r.get("target") for r in cfg.get("targets", [])}
added = False
for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
    d = os.path.join(base, name)
    if os.path.isdir(os.path.join(d, "state")) and name not in have:
        cfg.setdefault("targets", []).append({"target": name, "base": base})
        added = True
if added:
    cfg["pre_sync"] = cfg.get("pre_sync") or ("python3 %s --auto" % os.path.join(os.path.dirname(os.path.dirname(here)), "scripts", "skill_sync.py"))
    json.dump(cfg, open(cfg_path, "w"), indent=2)
daemon = os.path.join(here, "daemon.py")
for row in cfg.get("targets", []):
    target = row.get("target")
    if not target:
        continue
    cmd = [sys.executable, daemon, "--target", target,
           "--base", str(row.get("base") or os.path.expanduser("~")),
           "--ensure",
           "--interval", str(row.get("interval") or cfg.get("interval") or 300)]
    if row.get("model") or cfg.get("model"):
        cmd += ["--model", str(row.get("model") or cfg.get("model"))]
    if cfg.get("pre_sync"):
        cmd += ["--pre-sync", str(cfg["pre_sync"])]
    for w in row.get("watch") or []:
        cmd += ["--watch", w]
    r = subprocess.run(cmd, capture_output=True, text=True)
    line = (r.stdout or r.stderr or "").strip().splitlines()
    if line:
        print(line[-1])
PY
