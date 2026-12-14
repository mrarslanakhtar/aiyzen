#!/usr/bin/env python3
"""sync_deploy.py - refresh deploy/ from the live automation files, path-portable.

Live files become versioned deploy copies with @HOME@ and @AIYZEN_ROOT@ placeholders,
so a clone installs correctly on any machine. Run after editing RULES/AGENTS/CLAUDE,
a plugin or a keeper script.

    python3 sync_deploy.py [--check]   # --check only reports drift (exit 1)
"""
import os
import sys

HOME = os.path.expanduser("~")
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(HOME, ".config", "opencode")

MAP = [
    (os.path.join(CFG, "RULES.md"), "deploy/config/RULES.md"),
    (os.path.join(CFG, "AGENTS.md"), "deploy/config/AGENTS.md"),
    (os.path.join(HOME, ".claude", "CLAUDE.md"), "deploy/config/CLAUDE.md"),
    (os.path.join(CFG, "plugins", "vault-autosync.ts"), "deploy/plugins/vault-autosync.ts"),
    (os.path.join(CFG, "plugins", "advisor-feed.ts"), "deploy/plugins/advisor-feed.ts"),
    (os.path.join(CFG, "plugins", "auto-fallback.ts"), "deploy/plugins/auto-fallback.ts"),
    (os.path.join(CFG, "advisor_ensure.sh"), "deploy/bin/advisor_ensure.sh"),
    (os.path.join(CFG, "mcp_guard_ensure.sh"), "deploy/bin/mcp_guard_ensure.sh"),
    (os.path.join(CFG, "mcp_guard.py"), "deploy/bin/mcp_guard.py"),
    (os.path.join(CFG, "caido_start.sh"), "deploy/bin/caido_start.sh"),
    (os.path.join(CFG, "caido_login.sh"), "deploy/bin/caido_login.sh"),
    (os.path.join(CFG, "sync-harnesses.sh"), "deploy/bin/sync-harnesses.sh"),
    (os.path.join(HOME, ".local", "bin", "aiyzen-sync"), "deploy/bin/aiyzen-sync"),
    (os.path.join(HOME, ".local", "bin", "opencode-snapshot-health.sh"), "deploy/bin/opencode-snapshot-health.sh"),
]


def portable(text):
    return text.replace(os.path.join(HOME, "arsenal-skills"), "@AIYZEN_ROOT@").replace(HOME, "@HOME@")


def main():
    check = "--check" in sys.argv
    drift = 0
    for src, rel in MAP:
        dst = os.path.join(REPO, rel)
        if not os.path.isfile(src):
            print(f"missing live file: {src}"); drift += 1; continue
        want = portable(open(src, encoding="utf-8", errors="replace").read())
        have = open(dst, encoding="utf-8", errors="replace").read() if os.path.isfile(dst) else ""
        if want == have:
            continue
        drift += 1
        if check:
            print(f"drift: {rel}")
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "w", encoding="utf-8").write(want)
            print(f"synced {rel}")
    if check and drift:
        print(f"sync_deploy: {drift} file(s) drift"); return 1
    print(f"sync_deploy: {'clean' if not drift else str(drift) + ' synced'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
