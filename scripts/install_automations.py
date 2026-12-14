#!/usr/bin/env python3
"""install_automations.py - install every AIYZEN automation into a fresh harness.

A clone must behave like this machine. This copies the deploy/ bundle (rules, agent
policy, plugins, keeper scripts), links the skill catalogue, and installs the cron
lines idempotently. Safe to re-run; existing files are backed up.

    python3 install_automations.py [--root DIR] [--no-cron] [--verify]
"""
import argparse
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
ROOT = REPO


def copy(src, dst, executable=False):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and not os.path.islink(dst):
        shutil.copy2(dst, f"{dst}.bak-{int(time.time())}")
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
    a = ap.parse_args()
    global ROOT
    root = os.path.abspath(os.path.expanduser(a.root))
    ROOT = root
    print("[automations]")
    for name in ("RULES.md", "AGENTS.md"):
        copy(os.path.join(root, "deploy", "config", name), os.path.join(CFG, name))
    copy(os.path.join(root, "deploy", "config", "CLAUDE.md"), os.path.join(HOME, ".claude", "CLAUDE.md"))
    for name in os.listdir(os.path.join(root, "deploy", "plugins")):
        copy(os.path.join(root, "deploy", "plugins", name), os.path.join(CFG, "plugins", name))
    for name in os.listdir(os.path.join(root, "deploy", "bin")):
        target = os.path.join(HOME, ".local", "bin", name) if name in ("aiyzen-sync", "aiyzen-hub", "opencode-snapshot-health.sh") else os.path.join(CFG, name)
        if name == "aiyzen-hub":
            os.makedirs(os.path.join(HOME, ".local", "bin"), exist_ok=True)
        copy(os.path.join(root, "deploy", "bin", name), target, executable=True)
    # advisor targets config (created once from the example)
    tgt = os.path.join(CFG, "advisor-targets.json")
    if not os.path.isfile(tgt):
        shutil.copy2(os.path.join(root, "apps", "advisor-live", "targets.example.json"), tgt)
        print(f"  advisor config: {tgt} (edit targets)")
    # instructions: ensure the managed files load
    cfgp = os.path.join(CFG, "opencode.json")
    if os.path.isfile(cfgp):
        import json
        d = json.load(open(cfgp))
        ins = d.setdefault("instructions", [])
        for p in (os.path.join(CFG, "RULES.md"), os.path.join(CFG, "AGENTS.md"), os.path.join(HOME, ".claude", "CLAUDE.md")):
            tag = "~" + p[len(HOME):]
            if p not in ins and tag not in ins:
                ins.append(tag)
        json.dump(d, open(cfgp, "w"), indent=2)
        print("  instructions updated")
    # skills: symlink the catalogue so every skill loads
    skdir = os.path.join(CFG, "skills")
    os.makedirs(skdir, exist_ok=True)
    n = 0
    for name in sorted(os.listdir(os.path.join(root, "skills"))):
        src = os.path.join(root, "skills", name)
        dst = os.path.join(skdir, name)
        if os.path.isdir(src) and not os.path.lexists(dst):
            os.symlink(src, dst); n += 1
    print(f"  linked {n} new skills ({len(os.listdir(skdir))} total)")
    # cron
    if not a.no_cron and not os.environ.get("AIYZEN_NO_CRON") and shutil.which("crontab"):
        tpl = open(os.path.join(root, "deploy", "cron", "aiyzen.cron.template"), encoding="utf-8").read()
        lines = [l.replace("@AIYZEN_ROOT@", root).replace("@HOME@", HOME)
                 for l in tpl.splitlines() if l.strip() and not l.startswith("#")]
        try:
            cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
        except Exception:
            cur = ""
        kept = [l for l in cur.splitlines() if l.strip() and l != CRON_MARK
                and not any(k in l for k in ("aiyzen", "/.config/opencode/", "/.local/bin/", "opencode-snapshot-health"))]
        all_lines = list(dict.fromkeys(kept + (["", CRON_MARK] if kept else [CRON_MARK]) + lines))
        new = "\n".join(all_lines) + "\n"
        subprocess.run(["crontab", "-"], input=new, text=True)
        print(f"  cron installed ({len(lines)} lines)")
    if a.verify:
        return subprocess.run([sys.executable, os.path.join(root, "scripts", "verify_install.py")]).returncode
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
