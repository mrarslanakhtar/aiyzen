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
        have.add(name); added = True
# campaigns registered by `aiyzen init` may live outside the default base
reg = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "vault-sync.json")
try:
    for name, v in json.load(open(reg, encoding="utf-8")).items():
        if name in have or not isinstance(v, dict):
            continue
        camp = v.get("campaign") or ""
        if os.path.isdir(os.path.join(camp, "state")):
            cfg.setdefault("targets", []).append({"target": name, "base": v.get("base") or os.path.dirname(camp)})
            have.add(name); added = True
except Exception:
    pass
if added:
    cfg["pre_sync"] = cfg.get("pre_sync") or ("python3 %s --auto" % os.path.join(os.path.dirname(os.path.dirname(here)), "scripts", "skill_sync.py"))
    json.dump(cfg, open(cfg_path, "w"), indent=2)
daemon = os.path.join(here, "daemon.py")
import hashlib
def ver():
    h = hashlib.sha1()
    for f in ("daemon.py", "turn_review.py"):
        try:
            h.update(open(os.path.join(here, f), "rb").read())
        except OSError:
            pass
    return h.hexdigest()[:16]
V = ver()
verfile = os.path.join(here, ".version")
try:
    cur_ver = open(verfile).read().strip()
except OSError:
    cur_ver = ""

def proc_start(pid):
    """Process start time (epoch) from /proc, so a newer daemon.py forces a restart."""
    try:
        btime = 0
        for ln in open("/proc/stat"):
            if ln.startswith("btime "):
                btime = int(ln.split()[1]); break
        fields = open(f"/proc/{pid}/stat").read().rsplit(") ", 1)[1].split()
        return btime + int(fields[19]) / os.sysconf("SC_CLK_TCK")
    except Exception:
        return 0

code_mtime = 0
for f in ("daemon.py", "turn_review.py"):
    try:
        code_mtime = max(code_mtime, os.path.getmtime(os.path.join(here, f)))
    except OSError:
        pass

all_ok = True
for row in [r for r in cfg.get("targets", []) if r.get("target")] or []:
    target = row.get("target")
    camp = row.get("base") or cfg.get("base") or os.path.expanduser("~")
    pidd = os.path.join(camp, target, "state", "advisor.pid")
    old = ""
    try:
        old = open(pidd).read().strip()
        if old and os.path.isdir(f"/proc/{old}"):
            cmd = open(f"/proc/{old}/cmdline", "rb").read().decode("utf-8", "replace")
            if "advisor-live/daemon.py" in cmd and target in cmd:
                started = proc_start(old)
                stale = cur_ver != V or (code_mtime and started and code_mtime > started + 1)
                if stale:
                    os.kill(int(old), 15); import time as _t; _t.sleep(1)
                    if os.path.isdir(f"/proc/{old}"):
                        os.kill(int(old), 9)
    except Exception:
        pass
    cmd = [sys.executable, daemon, "--target", target,
           "--base", str(row.get("base") or cfg.get("base") or os.path.expanduser("~")),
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
    if not line or not any(w in line[-1] for w in ("started", "already running")):
        all_ok = False
if all_ok:
    try:
        open(verfile, "w").write(V)
    except OSError:
        pass
PY
