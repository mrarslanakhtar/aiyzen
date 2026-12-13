#!/usr/bin/env python3
"""Refuse a vault that belongs to another project.

The rule is one project = one vault directory, named
``<directory_name>_obsidian_vault``. A shared, nested or already-populated
vault is how two campaigns overwrite each other, so this check runs before the
first write and on every sync.

Usage:
    python3 scripts/check_vault_isolation.py --vault <path> --target <name>
    python3 scripts/check_vault_isolation.py --vault <path> --target <name> --json

Exit 0 when isolated, 1 when the vault must not be used. ``--allow-shared``
turns the check into a warning for a genuine engine-meta vault.
"""
import argparse
import json
import os
import sys

SHARED = ("Documents/Obsidian/Main", ".aiyzen/aiyzen-vault")


def problem(vault, target="", allow_shared=False):
    if allow_shared:
        return None
    v = os.path.abspath(os.path.expanduser(vault))

    # nested inside another vault: an ancestor carries .obsidian
    parent = os.path.dirname(v)
    while parent and parent != "/":
        if os.path.isdir(os.path.join(parent, ".obsidian")):
            return f"{v} is nested inside another vault ({parent}); create a sibling vault"
        parent = os.path.dirname(parent)

    # a known archive or shared engine vault
    home = os.path.expanduser("~")
    for rel in SHARED:
        shared = os.path.abspath(os.path.join(home, rel))
        if v == shared or v.startswith(shared + os.sep):
            return f"{v} is a shared archive/engine vault; a live target belongs in its own vault"

    # already populated by another target
    tdir = os.path.join(v, "Targets")
    if os.path.isdir(tdir):
        others = sorted(
            x for x in os.listdir(tdir)
            if os.path.isdir(os.path.join(tdir, x)) and x != target
        )
        if others:
            return f"{v} already holds another target ({', '.join(others)}); one project, one vault"

    # name convention (soft): the last path segment should end in _obsidian_vault
    name = os.path.basename(v.rstrip(os.sep))
    if name and not name.endswith("_obsidian_vault"):
        return f"{v} does not follow <directory_name>_obsidian_vault; rename it before use"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--target", default="")
    ap.add_argument("--allow-shared", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    p = problem(a.vault, a.target, a.allow_shared)
    if a.json:
        print(json.dumps({"vault": a.vault, "target": a.target,
                          "isolated": p is None, "problem": p}))
    else:
        print(f"vault={a.vault}")
        if p:
            print(f"REFUSED: {p}")
        else:
            print("isolated: one project, one vault")
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
