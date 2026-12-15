#!/usr/bin/env python3
"""silverbullet_sync.py - mirror a target vault into its own SilverBullet sub-space.

Per-project isolation: every campaign syncs into <space>/<target>/, so two campaigns
never delete or overwrite each other (the old whole-space --delete made the last feed win).
A root landing page links every target.

    python3 silverbullet_sync.py --target acme [--space /space-dir]
"""
import argparse
import os
import subprocess
import shutil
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
    dest = os.path.join(a.space, a.target)
    os.makedirs(dest, exist_ok=True)
    r = subprocess.run(["rsync", "-a", "--delete", "--checksum",
                        "--exclude", ".obsidian/", "--exclude", ".obsidian-mcp/", "--exclude", ".trash/",
                        "--exclude", "__pycache__/", "--exclude", ".git/",
                        "--exclude", ".dashboard/",
                        V.rstrip("/") + "/", dest.rstrip("/") + "/"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"rsync failed: {r.stderr[:200]}", file=sys.stderr)
        return 3
    # root landing: one line per target, idempotent
    target_idx = os.path.join(dest, "vault.md")
    if not os.path.exists(target_idx):
        open(target_idx, "w", encoding="utf-8").write(
            f"# AIYZEN-HUB {a.target}\n\n[[Work Hub]] · [[Targets/{a.target}/Leads Hub]] · [[Targets/{a.target}/Overview]] · [[Targets/{a.target}/Leads/Leads Index]]\n")
    # drop stale whole-space trees from the old single-space sync (targets now live in subdirs)
    for stale in ("Parts", "Skills", "Targets", "Assets"):
        d = os.path.join(a.space, stale)
        if os.path.isdir(d) and not os.path.exists(os.path.join(d, "vault.md")):
            shutil.rmtree(d, ignore_errors=True)
    idx = os.path.join(a.space, "index.md")
    lines = ["# AIYZEN-HUB", ""]
    for name in sorted(os.listdir(a.space)):
        d = os.path.join(a.space, name)
        if name.startswith(".") or not os.path.isdir(d):
            continue
        if not os.path.exists(os.path.join(d, "vault.md")):
            continue
        lines.append(f"- [[{name}/vault|{name}]]")
    open(idx, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    n = sum(len(fs) for _, _, fs in os.walk(dest))
    print(f"silverbullet: mirrored {n} files into {dest} (view /notes/{a.target}/vault)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
