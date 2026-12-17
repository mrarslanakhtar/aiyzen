#!/usr/bin/env python3
"""Normalize a workspace into a numbered, stable layout.

Content directories get a two-digit prefix (00-89). Root files and .git stay
put. Archives go last (09). THE VAULT IS THE ONE EXCEPTION: it is never
numbered; its name is always <directory_name>_obsidian_vault under 03_vaults
(a numbered vault like 08_vault is renamed to that name). A moved venv has its
shebangs rewritten.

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
    "01_reports": "10_reports",
    "reports": "10_reports",
    "report": "10_reports",
}

REPORTS_RE = re.compile(r"^(\d{2}_reports|reports?)$", re.I)
# nested reports inside these are vault/memory/state artifacts, not the project
# reports root; lifting them would corrupt the vault and the memory tree.
NESTED_SKIP = {"00_memory", "state", "audit", "archive", "09_archives",
               "07_env", "03_vaults", "08_vault"}


def is_numbered(name):
    return re.match(r"^\d{2}_", name) is not None


VAULT_SUFFIX = "_obsidian_vault"


def is_vault_dir(d, name):
    """True for a vault: *_obsidian_vault, *_vault, or a dir holding .obsidian."""
    p = os.path.join(d, name)
    if name.lower().endswith(VAULT_SUFFIX) or name.lower().endswith("_vault"):
        return True
    return os.path.isdir(os.path.join(p, ".obsidian"))


def vault_name(project, name):
    """Canonical vault name: <directory_name>_obsidian_vault - never numbered."""
    core = re.sub(r"^\d{2}_", "", name)
    if core.endswith(VAULT_SUFFIX):
        return core
    base = os.path.basename(os.path.abspath(project).rstrip("/")) or "project"
    if core.lower().endswith("_vault"):
        return core[: -len("_vault")] + VAULT_SUFFIX
    return base + VAULT_SUFFIX



def nested_reports(d):
    """Reports folders that are not directly under the project root."""
    found = []
    for child in sorted(os.listdir(d)):
        cp = os.path.join(d, child)
        if not os.path.isdir(cp) or os.path.islink(cp) or child in SKIP:
            continue
        if REPORTS_RE.match(child):
            continue  # top-level, handled by plan()
        if child.lower() in NESTED_SKIP or "vault" in child.lower():
            continue
        if os.path.isdir(os.path.join(cp, ".obsidian")):
            continue
        try:
            names = os.listdir(cp)
        except OSError:
            continue
        for name in names:
            if REPORTS_RE.match(name) and os.path.isdir(os.path.join(cp, name)):
                found.append(os.path.join(child, name))
    return found


def plan(d, mapping):
    moves, skipped, unknown = [], [], []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isdir(p) or os.path.islink(p) or name in SKIP:
            continue
        if name == "10_reports":
            continue
        # THE ONE EXCEPTION: a vault is never numbered. It is <directory_name>_obsidian_vault
        # under 03_vaults/ (a numbered vault like 08_vault is renamed to that name).
        if is_vault_dir(d, name):
            dest = os.path.join("03_vaults", vault_name(d, name))
            if name == dest:
                continue
            if os.path.exists(os.path.join(d, dest)):
                skipped.append((name, dest, "destination exists"))
                continue
            moves.append((name, dest))
            continue
        # reports root is always 10_reports; any other name is normalized
        if REPORTS_RE.match(name):
            dest = "10_reports"
        elif is_numbered(name):
            continue
        else:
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
    nested = nested_reports(d)
    print(f"dir={d} moves={len(moves)} skipped={len(skipped)} unknown={len(unknown)} nested_reports={len(nested)}")
    for old, new in moves:
        print(f"  move {old}/ -> {new}/")
    for name, dest, why in skipped:
        print(f"  skip {name}/ -> {dest}/ ({why})")
    for name in unknown:
        print(f"  leave {name}/ (no rule; pass --map {name}=<NN_name>)")
    for rel in nested:
        print(f"  nested reports {rel}/ must become 10_reports/ at the root")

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
    for rel in nested_reports(d):
        src, dst = os.path.join(d, rel), os.path.join(d, "10_reports")
        if os.path.exists(dst):
            print(f"  skip nested {rel}/ -> 10_reports/ (destination exists; merge by hand)")
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        done.append((rel, "10_reports"))
        print(f"  moved nested {rel}/ -> 10_reports/")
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
