#!/usr/bin/env python3
"""Normalize a workspace into a numbered, stable layout.

Content directories get a two-digit prefix (00-89). Root files and .git stay
put. Archives go last (09). Vaults live under 03_vaults and keep their
<directory_name>_obsidian_vault name. A moved venv has its shebangs rewritten.

Dry run by default; --apply performs the moves. --commit also commits the
tracked renames with git.

    python3 scripts/organize_workspace.py --dir ~/project
    python3 scripts/organize_workspace.py --dir ~/project --apply
    python3 scripts/organize_workspace.py --dir ~/project --apply --commit
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

SKIP = {".git", ".obsidian", "__pycache__", "node_modules"}
KEEP_AT_ROOT = {"AGENTS.md", "SOUL.md", "USER.md", "IDENTITY.md", "MEMORY.md",
                "PATH-MAP.md", "README.md"}
DEFAULT = {
    "memory": "00_memory",
    "working": "01_working",
    "artex-task8": "02_artex_task8",
    "neo_projectdiscovery_agent": "04_neo/NEO_PROJECTDISCOVERY_AGENT",
    "binary": "05_binary",
    "binaries": "05_binary",
    "outputs": "06_outputs",
    "venv": "07_env/venv",
    ".venv": "07_env/venv",
    "archives": "09_archives",
    "archive": "09_archives",
}


def is_numbered(name):
    return re.match(r"^\d{2}_", name) is not None


def plan(d, mapping):
    moves, skipped, unknown = [], [], []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isdir(p) or os.path.islink(p) or name in SKIP or is_numbered(name):
            continue
        dest = mapping.get(name.lower())
        if not dest and name.endswith("_obsidian_vault"):
            dest = os.path.join("03_vaults", name)
        if not dest:
            unknown.append(name)
            continue
        destp = os.path.join(d, dest)
        if os.path.exists(destp):
            skipped.append((name, dest, "destination exists"))
            continue
        moves.append((name, dest))
    return moves, skipped, unknown


def rewrite_venv(d, rel, old_abs):
    root = os.path.join(d, rel)
    old = old_abs
    for rootdir, _dirs, files in os.walk(root):
        for fn in files:
            p = os.path.join(rootdir, fn)
            try:
                with open(p, "r", encoding="utf-8", errors="strict") as fh:
                    t = fh.read()
            except (UnicodeDecodeError, OSError):
                continue
            if old in t:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(t.replace(old, os.path.abspath(root)))
    subprocess.run([os.path.join(root, "bin", "python3"), "-m", "compileall",
                    "-q", "-f", os.path.join(root, "lib")],
                   capture_output=True)


def update_refs(d, moves):
    table = {f"{old}/": f"{new}/" for old, new in moves}
    for fn in ("AGENTS.md", "MEMORY.md"):
        p = os.path.join(d, fn)
        if not os.path.exists(p):
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        for old, new in table.items():
            t = t.replace(f"`{old}", f"`{new}").replace(f" {old}", f" {new}")
        open(p, "w", encoding="utf-8").write(t)
    pm = os.path.join(d, "PATH-MAP.md")
    lines = ["# PATH-MAP", "", "| Old path | New path |", "|---|---|"]
    if os.path.exists(pm):
        lines = [l.rstrip() for l in open(pm, encoding="utf-8") if l.rstrip()]
        if not any(l.startswith("| Old path") for l in lines):
            lines += ["", "| Old path | New path |", "|---|---|"]
    for old, new in moves:
        row = f"| `{old}/` | `{new}/` |"
        if row not in lines:
            lines.append(row)
    lines += ["", "Rules: content uses 00-89, 90+ reserved; numbers are stable; "
                  "root files stay; .git and 07_env are infrastructure."]
    open(pm, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def stage_git(d, moves):
    if not os.path.isdir(os.path.join(d, ".git")):
        return "no git"
    tracked = subprocess.run(["git", "-C", d, "ls-tree", "-r", "--name-only", "HEAD"],
                             capture_output=True, text=True).stdout.splitlines()
    prefixes = {f"{old}/": f"{new}/" for old, new in moves}
    new_paths, old_prefixes = [], []
    for p in tracked:
        for old, new in prefixes.items():
            if p.startswith(old):
                old_prefixes.append(old.rstrip("/"))
                np = new + p[len(old):]
                if os.path.exists(os.path.join(d, np)):
                    new_paths.append(np)
                break
    if old_prefixes:
        subprocess.run(["git", "-C", d, "add", "-u", "--"] + sorted(set(old_prefixes)),
                       capture_output=True, text=True)
    if new_paths:
        pf = os.path.join(d, ".git", "aiyzen-organize-paths")
        open(pf, "w", encoding="utf-8").write("\n".join(new_paths) + "\n")
        r = subprocess.run(["git", "-C", d, "add", "--pathspec-from-file=" + pf],
                           capture_output=True, text=True)
        os.unlink(pf)
        if r.returncode:
            return r.stderr.strip()
    return f"staged {len(new_paths)} paths under {len(set(old_prefixes))} prefixes"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--commit", action="store_true")
    ap.add_argument("--map", action="append", default=[], metavar="old=new")
    a = ap.parse_args()

    d = os.path.abspath(os.path.expanduser(a.dir))
    if not os.path.isdir(d):
        print(f"no such directory: {d}", file=sys.stderr)
        return 2

    mapping = dict(DEFAULT)
    for pair in a.map:
        if "=" not in pair:
            print(f"bad --map {pair!r}, expected old=new", file=sys.stderr)
            return 2
        k, v = pair.split("=", 1)
        mapping[k.strip().lower()] = v.strip()

    moves, skipped, unknown = plan(d, mapping)
    print(f"dir={d} moves={len(moves)} skipped={len(skipped)} unknown={len(unknown)}")
    for old, new in moves:
        print(f"  move {old}/ -> {new}/")
    for name, dest, why in skipped:
        print(f"  skip {name}/ -> {dest}/ ({why})")
    for name in unknown:
        print(f"  leave {name}/ (no rule; pass --map {name}=<NN_name>)")

    if not a.apply:
        print("dry run; pass --apply to perform the moves")
        return 0

    done = []
    for old, new in moves:
        src, dst = os.path.join(d, old), os.path.join(d, new)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        done.append((old, new))
        if new.rstrip("/").endswith("venv"):
            rewrite_venv(d, new, os.path.join(d, old))
    update_refs(d, done)
    print(f"applied {len(done)} moves; PATH-MAP.md updated")
    print(stage_git(d, done))

    if a.commit:
        msg = "workspace: numbered top-level layout\n\n" + "\n".join(
            f"- {old}/ -> {new}/" for old, new in done)
        r = subprocess.run(["git", "-C", d, "commit", "-q", "-m", msg],
                           capture_output=True, text=True)
        print("committed" if r.returncode == 0 else r.stderr.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
