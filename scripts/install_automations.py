#!/usr/bin/env python3
"""install_automations.py - install every AIYZEN automation into a fresh harness.

A clone must behave like this machine. This copies the deploy/ bundle (rules, agent
policy, plugins, keeper scripts), links the skill catalogue, and installs the cron
lines idempotently. Safe to re-run; existing files are backed up.

    python3 install_automations.py [--root DIR] [--no-cron] [--verify]
"""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(S)
CFG = os.path.join(HOME, ".config", "opencode")
MARK = "# aiyzen-automation-managed"
CRON_MARK = "# AIYZEN automations (managed by install_automations.py)"
CRON_BEGIN = "# BEGIN AIYZEN (managed)"
CRON_END = "# END AIYZEN (managed)"
ROOT = REPO


def copy(src, dst, executable=False):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and not os.path.islink(dst):
        shutil.copy2(dst, f"{dst}.bak-{int(time.time())}")
        try:
            old = sorted(__import__("glob").glob(dst + ".bak-*"))
            for f in old[:-4]:
                os.remove(f)
        except Exception:
            pass
    try:
        txt = open(src, encoding="utf-8", errors="replace").read()
        txt = txt.replace("@AIYZEN_ROOT@", ROOT).replace("@HOME@", HOME)
        open(dst, "w", encoding="utf-8").write(txt)
    except Exception:
        shutil.copy2(src, dst)
    if executable:
        os.chmod(dst, os.stat(dst).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    print(f"  installed {dst}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--no-cron", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--no-skills", action="store_true")
    a = ap.parse_args()
    global ROOT
    root = os.path.abspath(os.path.expanduser(a.root))
    ROOT = root
    print("[automations]")
    for name in ("DOCTRINE.md", "RULES.md", "AGENTS.md"):
        copy(os.path.join(root, "deploy", "config", name), os.path.join(CFG, name))
    copy(os.path.join(root, "deploy", "config", "CLAUDE.md"), os.path.join(HOME, ".claude", "CLAUDE.md"))
    for name in os.listdir(os.path.join(root, "deploy", "plugins")):
        copy(os.path.join(root, "deploy", "plugins", name), os.path.join(CFG, "plugins", name))
    for name in os.listdir(os.path.join(root, "deploy", "bin")):
        target = os.path.join(HOME, ".local", "bin", name) if name in ("aiyzen-sync", "aiyzen-hub", "opencode-snapshot-health.sh") else os.path.join(CFG, name)
        if name == "aiyzen-hub":
            os.makedirs(os.path.join(HOME, ".local", "bin"), exist_ok=True)
        copy(os.path.join(root, "deploy", "bin", name), target, executable=True)
    cfgp = os.path.join(CFG, "opencode.json")
    if not os.path.exists(cfgp):
        os.makedirs(CFG, exist_ok=True)
        open(cfgp, "w").write("{}")
    # MCP entries (silverbullet always; obsidian only when the server is installed)
    try:
        try:
            d2 = json.load(open(cfgp, encoding="utf-8")) if os.path.isfile(cfgp) else {}
        except Exception:
            d2 = {}
            print("  opencode.json unreadable; rebuilding base")
        m = d2.setdefault("mcp", {})
        m.setdefault("silverbullet", {"type": "http", "url": "http://127.0.0.1:3000/.mcp", "enabled": True})
        m.setdefault("silverbullet-desktop", {"type": "http", "url": "http://127.0.0.1:3001/.mcp", "enabled": True})
        if shutil.which("obsidian-mcp") or "obsidian" in m:
            m.setdefault("obsidian", {"type": "local", "command": ["obsidian-mcp", "serve"], "enabled": True})
        # one-shot advisor agent: inline context only, every filesystem/tool permission denied
        adv = {
            "description": "One-shot advisor: inline context only, no tools",
            "mode": "primary",
            "tools": {"read": False, "grep": False, "glob": False, "list": False, "bash": False,
                      "edit": False, "write": False, "patch": False, "webfetch": False, "task": False,
                      "todowrite": False, "todoread": False},
        }
        # A fresh install usually has only the user's own model configured; only pin
        # the SubQ model when the provider exists in opencode.json.
        if "subq" in (d2.get("provider") or {}):
            adv["model"] = "subq/subq-savant-1.4"
        d2.setdefault("agent", {}).setdefault("subq-advisor", adv)
        json.dump(d2, open(cfgp, "w"), indent=2)
    except Exception as e:
        print("  mcp entries warn:", str(e)[:80])
    # instructions: ensure the managed files load
    if os.path.isfile(cfgp):
        d = json.load(open(cfgp))
        ins = d.setdefault("instructions", [])
        doctrine = os.path.join(CFG, "DOCTRINE.md")
        doctrine_tag = "~" + doctrine[len(HOME):]
        if doctrine not in ins and doctrine_tag not in ins:
            ins.insert(0, doctrine_tag)  # doctrine loads before every other rule file
        for p in (os.path.join(CFG, "RULES.md"), os.path.join(CFG, "AGENTS.md"), os.path.join(HOME, ".claude", "CLAUDE.md")):
            tag = "~" + p[len(HOME):]
            if p not in ins and tag not in ins:
                ins.append(tag)
        json.dump(d, open(cfgp, "w"), indent=2)
        print("  instructions updated")
    # skills: symlink the catalogue so every skill loads
    os.makedirs(CFG, exist_ok=True)
    open(os.path.join(CFG, "aiyzen-root"), "w").write(root + "\n")
    try:
        sha = os.environ.get("AIYZEN_VERSION", "").strip()
        if not sha:
            import subprocess as _sp
            sha = _sp.run(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
        if not sha and os.path.isfile(os.path.join(root, "VERSION")):
            sha = open(os.path.join(root, "VERSION")).read().strip()
        if sha:
            open(os.path.join(root, "VERSION"), "w").write(sha + "\n")
    except Exception:
        pass
    if a.no_skills:
        open(os.path.join(CFG, "no-skills"), "w").write("1\n")
    elif os.path.exists(os.path.join(CFG, "no-skills")):
        os.remove(os.path.join(CFG, "no-skills"))
    skdir = os.path.join(CFG, "skills")
    os.makedirs(skdir, exist_ok=True)
    n = 0
    for name in ([] if a.no_skills else sorted(os.listdir(os.path.join(root, "skills")))):
        src = os.path.join(root, "skills", name)
        dst = os.path.join(skdir, name)
        if os.path.isdir(src) and not os.path.lexists(dst):
            os.symlink(src, dst); n += 1
    print(f"  linked {n} new skills ({len(os.listdir(skdir))} total)")
    # cron
    if not a.no_cron and not os.environ.get("AIYZEN_NO_CRON") and shutil.which("crontab"):
        tpl = open(os.path.join(root, "deploy", "cron", "aiyzen.cron.template"), encoding="utf-8").read()
        if os.path.exists(os.path.join(CFG, "no-snapshot-health")):
            tpl = "\n".join(l for l in tpl.splitlines() if "opencode-snapshot-health.sh" not in l) + "\n"
        lines = [l.replace("@AIYZEN_ROOT@", root).replace("@HOME@", HOME)
                 for l in tpl.splitlines() if l.strip() and not l.startswith("#")]
        try:
            cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
        except Exception:
            cur = ""
        # strip only our previous managed block (or exact legacy template lines), never user jobs
        kept, in_block = [], False
        legacy = set(lines)
        for l in cur.splitlines():
            if l.strip() == CRON_BEGIN:
                in_block = True; continue
            if l.strip() == CRON_END:
                in_block = False; continue
            if in_block:
                continue
            if l.strip() in (CRON_MARK, "") or l.strip() in legacy:
                continue
            # only our own absolute-path commands (same root), never a user tool of the same name
            if root in l and any(m in l for m in ("/advisor_ensure.sh", "/hub_feeder.py", "/skill_sync.py --auto",
                                                 "/doctrine_guard.py", "/advisor_daemon.py", "/mcp_guard_ensure.sh",
                                                 "/caido_start.sh", "/opencode-snapshot-health.sh", "/aiyzen-sync")):
                continue
            kept.append(l)
        block = [CRON_BEGIN] + lines + [CRON_END]
        all_lines = [l for l in kept if l.strip()] + ([""] if kept else []) + block
        new = "\n".join(all_lines) + "\n"
        cr = subprocess.run(["crontab", "-"], input=new, text=True)
        if cr.returncode == 0:
            print(f"  cron installed ({len(lines)} lines)")
        else:
            print(f"  cron install FAILED rc={cr.returncode}")
    # no backup litter after a successful install
    import glob as _glob
    for pat in (os.path.join(CFG, "*.bak-*"), os.path.join(CFG, "plugins", "*.bak-*")):
        for f in _glob.glob(pat):
            try:
                os.remove(f)
            except OSError:
                pass
    if a.verify:
        return subprocess.run([sys.executable, os.path.join(root, "scripts", "verify_install.py")]).returncode
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
