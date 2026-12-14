#!/usr/bin/env python3
"""ready.py - readiness gate with named errors and named fixes.

Runs the verifier. On success prints exactly `AIYZEN IS CONFIGURED AND READY TO USE`.
On defects it prints each defect WITH the command that fixes it, a grouped fix plan,
and never prints the READY line.

    python3 ready.py                 # check, show defects + fixes
    python3 ready.py --fix           # auto-run the safe fixes, then re-check once
    python3 ready.py --explain       # list the defect -> fix map
    python3 ready.py --require-keys  # also fail when no model key is configured
"""
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(S)
VERIFY = os.path.join(S, "verify_install.py")

FIXES = [
    ("plugin", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("keeper", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("policy missing", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("instructions", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("mcp entry missing: obsidian", "npm install -g obsidian-mcp && python3 %s --root %s" % (os.path.join(S, 'install_automations.py'), REPO)),
    ("mcp entry", f"bash {os.path.join(HOME, '.config/opencode/advisor_ensure.sh')}"),
    ("skill not linked", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("cron line missing", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("deploy drift", f"python3 {os.path.join(S, 'sync_deploy.py')}"),
    ("doctrine text", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("advisor targets", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("daemon not running", f"bash {os.path.join(REPO, 'apps/advisor-live/ensure.sh')} && python3 {os.path.join(S, 'hub_feeder.py')} --auto --ensure"),
    ("missing repo script", "git -C %s pull --rebase" % REPO),
    ("missing deploy file", "git -C %s pull --rebase" % REPO),
    ("missing advisor package", "git -C %s pull --rebase" % REPO),
    ("python modules missing", "pip3 install kuzu duckdb networkx pyvis python-louvain graphviz neo4j  (or re-run install.sh without --no-deps)"),
    ("project mixing", f"python3 {os.path.join(S, 'project_guard.py')} (inspect the crossing, else re-register the vault)"),
    ("opencode.json", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("advisor targets config still has CHANGEME", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("handoff root default", "python3 %s --apply && git -C %s commit -am 'handoff' (or git pull)" % (os.path.join(S, 'normalize_handoff.py'), REPO)),
    ("cron line missing", f"python3 {os.path.join(S, 'install_automations.py')} --root {REPO}"),
    ("silverbullet", f"bash {os.path.join(HOME, '.config/opencode/advisor_ensure.sh')}"),
]


def fix_for(line):
    for needle, cmd in FIXES:
        if needle in line:
            return cmd
    return "inspect manually"


def check():
    v = subprocess.run([sys.executable, VERIFY], capture_output=True, text=True)
    out = (v.stdout or "") + (v.stderr or "")
    defects = [l.strip()[2:] for l in out.splitlines() if l.strip().startswith("- ")]
    return v.returncode, defects, out


def main():
    if not os.path.isfile(os.path.join(S, "hub_store.py")):
        print(f"AIYZEN IS NOT INSTALLED here ({S} has no engine scripts); run install.sh")
        return 2
    if "--explain" in sys.argv:
        print("defect -> fix")
        for needle, cmd in FIXES:
            print(f"  {needle:28s} {cmd}")
        return 0
    rc, defects, out = check()
    if rc != 0 and "--fix" in sys.argv:
        print(f"{len(defects)} defect(s): running the safe fixes")
        subprocess.run([sys.executable, os.path.join(S, "sync_deploy.py")], capture_output=True)
        subprocess.run([sys.executable, os.path.join(S, "install_automations.py"), "--root", REPO], capture_output=True)
        subprocess.run(["bash", os.path.join(REPO, "apps", "advisor-live", "ensure.sh")], capture_output=True)
        subprocess.run([sys.executable, os.path.join(S, "hub_feeder.py"), "--auto", "--ensure"], capture_output=True)
        rc, defects, out = check()
    if rc != 0:
        print(f"AIYZEN IS NOT READY - {len(defects)} defect(s)")
        seen = set()
        for dline in defects:
            cmd = fix_for(dline)
            print(f" - DEFECT: {dline}")
            print(f"   FIX:    {cmd}")
            seen.add(cmd)
        print("\nrun all safe fixes at once:")
        print("  python3 " + os.path.abspath(__file__) + " --fix")
        return 1
    env = os.path.join(REPO, "env")
    keys = []
    if os.path.isfile(env):
        def _valid(v):
            v = v.strip().strip('"').strip("'")
            return len(v) >= 16 and " " not in v and "bogus" not in v.lower()
        keys = [l.split("=", 1)[0] for l in open(env, encoding="utf-8", errors="replace")
                if "=" in l and _valid(l.split("=", 1)[1]) and not l.startswith("#")]
    if not keys:
        print("keys: none in ~/.aiyzen/env - the CLI and hub work without keys; a campaign (aiyzen run) needs a model: add one to ~/.aiyzen/env or run `opencode auth login`")
        if "--require-keys" in sys.argv:
            print("AIYZEN IS NOT READY - no model key")
            return 1
    else:
        print(f"keys: {len(keys)} configured")
    print("AIYZEN IS CONFIGURED AND READY TO USE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
