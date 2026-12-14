#!/usr/bin/env python3
"""silverbullet_sync.py - mirror the target vault into the SilverBullet space.

SilverBullet is an Obsidian-like web hub (markdown + wikilinks + graph). The space is
a directory; this rsyncs the vault into it, deletes stale, excludes app debris. Overwrite
is idempotent by design.

    python3 silverbullet_sync.py --target kraken [--space /space-dir]
"""
import argparse
import os
import subprocess
import sys

S = os.path.dirname(os.path.abspath(__file__))


def vault_of(target, base):
    try:
        import skill_sync as ss
        v = ss.discover().get(target, {}).get("vault")
        if v:
            return v
    except Exception:
        pass
    return os.path.join(os.path.expanduser(base), target, "03_vaults", f"{target}_obsidian_vault")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--space", default=os.environ.get("SILVERBULLET_SPACE", os.path.expanduser("~/tools/sb2/spaces/notes")))
    a = ap.parse_args()
    V = vault_of(a.target, a.base)
    if not os.path.isdir(V):
        print(f"vault not found: {V}", file=sys.stderr)
        return 2
    dest = a.space
    os.makedirs(dest, exist_ok=True)
    r = subprocess.run(["rsync", "-a", "--delete",
                        "--exclude", ".obsidian/", "--exclude", ".obsidian-mcp/", "--exclude", ".trash/",
                        "--exclude", "__pycache__/", "--exclude", ".git/",
                        "--exclude", "Assets/", "--exclude", "Skills/", "--exclude", "Parts/", "--exclude", ".dashboard/",
                        V.rstrip("/") + "/", dest.rstrip("/") + "/"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"rsync failed: {r.stderr[:200]}", file=sys.stderr)
        return 3
    n = sum(len(fs) for _, _, fs in os.walk(dest))
    print(f"silverbullet: mirrored {n} files into {dest} (view /notes/vault)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
