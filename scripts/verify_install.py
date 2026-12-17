#!/usr/bin/env python3
"""verify_install.py - prove a machine has every AIYZEN automation.

Exit 1 with a defect list when anything is missing: repo scripts, rules/agent
policy, plugins, keeper scripts, cron, MCP entries, skill parity, daemons, brain dirs.
"""
import json
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(S)
CFG = os.path.join(HOME, ".config", "opencode")

REQUIRED_SCRIPTS = [
    "hub_store.py", "hub_feeder.py", "hub_all.py", "subq_advisor.py", "escalation_log.py",
    "lead_categorizer.py", "direction_note.py", "skill_sync.py", "vault_guard.py",
    "loop_monitor.py", "category_loop.py", "verify_install.py", "install_automations.py", "ready.py", "doctrine_guard.py", "escalation_autostart.py", "hub_filter.py", "project_guard.py",
]
REQUIRED_PLUGINS = ["vault-autosync.ts", "auto-fallback.ts"]
REQUIRED_BIN = ["mcp_guard_ensure.sh", "caido_start.sh"]
REQUIRED_MCP = ["obsidian", "silverbullet"]


def shutil_which_bin(name):
    import shutil
    return shutil.which(name)


def main():
    d = []

    for f in ("deploy/config/CLAUDE.md", "deploy/bin/aiyzen-hub", "deploy/bin/opencode-snapshot-health.sh", "deploy/README.md", "deploy/cron/aiyzen.cron.template", "deploy/config/RULES.md",
              "deploy/config/AGENTS.md", "deploy/plugins/auto-fallback.ts"):
        if not os.path.isfile(os.path.join(REPO, f)):
            d.append(f"missing deploy file: {f}")
    for s in REQUIRED_SCRIPTS:
        if not os.path.isfile(os.path.join(REPO, "scripts", s)):
            d.append(f"missing repo script: {s}")
    for p in REQUIRED_PLUGINS:
        if not os.path.isfile(os.path.join(CFG, "plugins", p)):
            d.append(f"plugin not installed: {p}")
        elif os.path.isfile(os.path.join(REPO, "deploy", "plugins", p)):
            live = open(os.path.join(CFG, "plugins", p), encoding="utf-8", errors="replace").read()
            want = open(os.path.join(REPO, "deploy", "plugins", p), encoding="utf-8", errors="replace").read()
            want = want.replace("@AIYZEN_ROOT@", REPO).replace("@HOME@", HOME)
            if live != want:
                d.append(f"plugin drift: {p}")
    if not os.access(os.path.join(HOME, ".local", "bin", "aiyzen-hub"), os.X_OK):
        d.append("aiyzen-hub CLI not installed")
    for b in REQUIRED_BIN:
        path = os.path.join(CFG, b)
        if not os.path.isfile(path):
            d.append(f"keeper not installed: {b}")
        elif not os.access(path, os.X_OK):
            d.append(f"keeper not executable: {b}")
    if not os.path.isfile(os.path.join(CFG, "opencode.json")):
        d.append("opencode.json missing (run install_automations.py)")
    for name in ("RULES.md", "AGENTS.md", os.path.join("..", "..", ".claude", "CLAUDE.md")):
        if not os.path.isfile(os.path.normpath(os.path.join(CFG, name))):
            d.append(f"policy missing: {name}")
    cfgp = os.path.join(CFG, "opencode.json")
    try:
        cfg = json.load(open(cfgp))
    except Exception:
        cfg = {}
        d.append("opencode.json unreadable")
    for m in REQUIRED_MCP:
        if m not in (cfg.get("mcp") or {}):
            d.append(f"mcp entry missing: {m}")
    if "subq-advisor" not in (cfg.get("agent") or {}):
        d.append("advisor agent missing from opencode.json (run install_automations.py)")
    # functional checks: things that were green-by-construction before
    nh = open(os.path.join(REPO, "scripts", "normalize_handoff.py"), encoding="utf-8", errors="replace").read()
    if "${AIYZEN_ROOT:-" not in nh:
        d.append("handoff root default missing in normalize_handoff.py")
    sample = open(os.path.join(REPO, "skills", "hunt-idor", "SKILL.md"), encoding="utf-8", errors="replace").read()
    if "${AIYZEN_ROOT:-" not in sample:
        d.append("handoff block not regenerated with a runnable root default")
    else:
        rr = subprocess.run(["bash", "-c", 'echo ${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}'],
                            capture_output=True, text=True)
        root_res = rr.stdout.strip()
        if root_res in ("", "/scripts"):
            d.append("handoff root default resolves to an empty path")
        elif not os.path.isfile(os.path.join(root_res, "scripts", "skill_sync.py")):
            hint = ""
            try:
                hint = open(os.path.join(CFG, "aiyzen-root"), encoding="utf-8").read().strip()
            except OSError:
                pass
            if hint and os.path.isfile(os.path.join(hint, "scripts", "skill_sync.py")):
                pass  # custom install home recorded by install_automations
            elif os.path.isdir(os.path.join(HOME, ".aiyzen")) or os.path.isdir(os.path.join(HOME, "arsenal-skills")):
                d.append(f"handoff root default points at {root_res} but scripts/skill_sync.py is not there")
    cl = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "category_loop.py"), "advance", "--help"],
                        capture_output=True, text=True)
    if "--force" not in (cl.stdout + cl.stderr):
        d.append("category_loop advance has no --force override")
    rl = ""
    try:
        rl = open(os.path.join(CFG, "RULES.md"), encoding="utf-8", errors="replace").read()
    except OSError:
        pass
    claude_txt = ""
    try:
        claude_txt = open(os.path.join(HOME, ".claude", "CLAUDE.md"), encoding="utf-8", errors="replace").read()
    except OSError:
        pass
    for needle in ("total-kill", "Never stop below P1"):
        if needle not in rl and needle not in claude_txt:
            d.append(f"doctrine text missing: {needle}")
    if rl and "Advisor is operator-invoked only" not in rl:
        d.append("advisor rule missing from RULES.md (run install_automations.py)")
    ins = " ".join(cfg.get("instructions") or [])
    if "RULES.md" not in ins:
        d.append("instructions does not load RULES.md")
    if "DOCTRINE.md" not in ins:
        d.append("instructions does not load DOCTRINE.md (master rules; re-run install_automations.py)")
    # browse is optional but must be wired when the binary exists
    browse_bin = os.path.join(HOME, ".local", "bin", "browse")
    if os.path.exists(browse_bin):
        mcp = cfg.get("mcp") or {}
        entries = dict(mcp)
        entries.update(mcp.get("servers") or {})
        if "browse" not in entries:
            d.append("browse binary installed but no browse MCP entry (run scripts/install_browse.sh)")
    # deploy drift (live vs vauled deploy copies)
    sd = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "sync_deploy.py"), "--check"],
                        capture_output=True, text=True)
    if sd.returncode != 0:
        d.append("deploy drift (run scripts/sync_deploy.py): " + " ; ".join(
            x.strip() for x in sd.stdout.splitlines() if x.startswith("drift: ")))
    # skill parity (skipped when the user installed with --no-skills)
    repo_skills = sorted(x for x in os.listdir(os.path.join(REPO, "skills")))
    skdir = os.path.join(CFG, "skills")
    if os.path.exists(os.path.join(CFG, "no-skills")):
        print("note: --no-skills install; skill link check skipped")
    elif not os.path.isdir(skdir):
        d.append("skills dir missing")
    else:
        have = set(os.listdir(skdir))
        for s in repo_skills:
            if s not in have:
                d.append(f"skill not linked: {s}")
    cmd_dir = os.path.join(CFG, "commands")
    missing_cmds = [s for s in repo_skills if not os.path.isfile(os.path.join(cmd_dir, f"{s}.md"))]
    if missing_cmds:
        d.append(f"opencode skill commands missing: {len(missing_cmds)} (run scripts/opencode-commands.sh)")
    try:
        cats = json.load(open(os.path.join(REPO, "categories.json"), encoding="utf-8"))["categories"]
        for c in cats:
            if not os.path.isfile(os.path.join(cmd_dir, f"{c['id']}.md")):
                d.append(f"category command missing: /{c['id']} (run scripts/build_categories.py)")
    except Exception:
        pass
    pg = subprocess.run([sys.executable, os.path.join(REPO, "scripts", "project_guard.py")], capture_output=True, text=True)
    if pg.returncode != 0:
        d.append("project mixing: " + " ; ".join(x.strip()[2:] for x in pg.stdout.splitlines() if x.strip().startswith("- ")))
    recon_tools = ["subfinder", "dnsx", "httpx", "naabu", "katana", "tlsx", "asnmap", "mapcidr", "waybackurls", "gau"]
    local_bin = os.path.join(HOME, ".local", "bin")
    miss_tools = [t for t in recon_tools if not (shutil_which_bin(t) or os.path.isfile(os.path.join(local_bin, t)))]
    if miss_tools:
        d.append("recon tools missing: %s (run: bash %s/scripts/install_recon_tools.sh)" % (", ".join(miss_tools), REPO))
    miss_mods = []
    for mod in ("kuzu", "duckdb", "networkx", "pyvis", "neo4j"):
        r = subprocess.run([sys.executable, "-c", f"import {mod}"], capture_output=True)
        if r.returncode != 0:
            miss_mods.append(mod)
    if miss_mods:
        d.append("python modules missing: %s (pip3 install %s)" % (", ".join(miss_mods), " ".join(miss_mods)))
    # cron
    if os.environ.get("AIYZEN_NO_CRON"):
        print("note: AIYZEN_NO_CRON set, cron checks skipped")
    elif shutil_which := subprocess.run(["bash", "-lc", "command -v crontab"], capture_output=True, text=True).stdout.strip():
        cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
        for needle in ("mcp_guard_ensure.sh", "hub_feeder.py", "skill_sync.py --auto"):
            if needle not in cur:
                d.append(f"cron line missing: {needle}")
    else:
        print("note: no crontab on PATH (cron checks skipped)")
    # daemons/dirs
    camps = []
    rec = os.path.join(HOME, "recon")
    if os.path.isdir(rec):
        camps += [os.path.join(rec, x) for x in sorted(os.listdir(rec))
                  if os.path.isdir(os.path.join(rec, x))]
    reg = os.path.join(HOME, ".local", "share", "opencode", "vault-sync.json")
    try:
        for v in json.load(open(reg, encoding="utf-8")).values():
            c = v.get("campaign") if isinstance(v, dict) else None
            if c and os.path.isdir(c) and c not in camps:
                camps.append(c)
    except (OSError, ValueError):
        pass
    for name, pidfile in (("feeder", "hub_feeder.pid"),):
        if not camps:
            print(f"note: no campaign yet, {name} daemon starts with the first one")
            continue
        found = False
        for camp in camps:
            p = os.path.join(camp, "state", pidfile)
            if os.path.isfile(p):
                try:
                    pid = int(open(p).read().strip() or 0)
                    if pid > 0:
                        os.kill(pid, 0)
                        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
                        if ("daemon.py" in cmd or "hub_feeder.py" in cmd):
                            found = True
                            break
                except (OSError, ValueError):
                    continue
        if not found:
            d.append(f"{name} daemon not running for any campaign")

    if d:
        print(f"verify_install: {len(d)} defect(s)")
        for x in d:
            print(" -", x)
        return 1
    print("verify_install: OK (all automations present)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
