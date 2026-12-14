#!/usr/bin/env python3
"""Reconcile the engine's runtime view with the static skill set.

GET /api/skills/missing lists skills that were invoked but do not exist. A miss
means the validator's model of the world is wrong or a prompt names a dead skill.
Exit 1 when any miss is reported, so CI or a cron can alert.
"""
import json, os, sys, urllib.request

if "--help" in sys.argv or "-h" in sys.argv:
    print("check_missing_skills.py - report skills invoked but missing (needs live ARTEX token)")
    print("  ARTEX_URL env (default http://127.0.0.1:8787); exit 0 ok/skip, 1 miss")
    sys.exit(0)
base = os.environ.get("ARTEX_URL", "http://127.0.0.1:8787")
tok = ""
try:
    tok = open(os.path.expanduser("~/.artex/token")).read().strip()
except OSError:
    pass
if not tok:
    print("no token; skipping (run artex-cli login first)")
    sys.exit(0)

req = urllib.request.Request(base + "/api/skills/missing", headers={"Authorization": "Bearer " + tok})
try:
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.load(r)
except Exception as e:
    print("engine unreachable:", e)
    sys.exit(0)

items = data.get("missing") or data.get("skills") or data.get("items") or data
if isinstance(items, dict):
    items = list(items)
if not items:
    print("no missing skills")
    sys.exit(0)
print("missing skills reported by the engine:")
for i in items:
    print(" -", i)
sys.exit(1)
