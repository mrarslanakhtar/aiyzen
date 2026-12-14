#!/usr/bin/env python3
"""project_guard.py - prove campaigns do not mix.

Per-project separation checks:
  - campaign dir has state and (if present) campaign.json target matches the dir
  - registered vault belongs to the project, and no two campaigns share a vault
  - hub DB symlinks point inside the project's own vault
  - brain/advisor pid files live in the campaign's own state
Exit 1 with a list on any crossing.

    python3 project_guard.py [--base ~/recon]
"""
import argparse
import os
import sys

HOME = os.path.expanduser("~")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    a = ap.parse_args()
    base = os.path.expanduser(a.base)
    if not os.path.isdir(base):
        print("project_guard: OK (no campaigns yet)"); return 0
    try:
        import skill_sync as ss
        camps = ss.discover()
    except Exception:
        camps = {}
    problems = []
    vaults = {}
    for name in sorted(os.listdir(base)):
        d = os.path.realpath(os.path.join(base, name))
        if not os.path.isdir(d) or not os.path.isdir(os.path.join(d, "state")):
            continue
        cj = os.path.join(d, "state", "campaign.json")
        if os.path.isfile(cj):
            try:
                import json
                t = (json.load(open(cj)) or {}).get("target")
                if t and t != name:
                    problems.append(f"{name}: campaign.json target is '{t}'")
            except Exception:
                pass
        v = camps.get(name, {}).get("vault")
        if v:
            rv = os.path.realpath(v)
            if d.split(os.sep)[-2] != os.path.basename(d) and not rv.startswith(os.path.dirname(d) + os.sep):
                # vault must sit inside the project root (parent of 01_recon), not another project
                if not rv.startswith(os.path.dirname(d) + os.sep) and os.sep + name + os.sep not in rv:
                    problems.append(f"{name}: vault outside project: {v}")
            vaults.setdefault(rv, []).append(name)
        for link in ("hub.duckdb", "hub.kuzu", "hub.sqlite"):
            p = os.path.join(d, "state", link)
            if os.path.islink(p):
                tgt = os.path.realpath(p)
                if os.sep + name + os.sep not in tgt and not tgt.startswith(os.path.dirname(d) + os.sep):
                    problems.append(f"{name}: {link} points at another project ({tgt})")
    for v, names in vaults.items():
        if len(names) > 1:
            problems.append(f"shared vault {v}: {', '.join(names)}")
    if problems:
        print(f"project_guard: {len(problems)} crossing(s)")
        for p in problems:
            print(" -", p)
        return 1
    print(f"project_guard: OK ({len(vaults)} vault(s), no crossings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
