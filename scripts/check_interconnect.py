#!/usr/bin/env python3
"""Audit whether the skills actually connect to each other.

Checks, in order of severity:
  H1 every routing target resolves
  H2 every non-pointer skill has a router and a planner artifact
  H3 every non-pointer skill names its inputs
  H4 every skill is reachable from route-skills by routing
  H5 every skill belongs to a category
  H6 every part hands off to the next part
Warnings:
  W1 a skill no other skill routes to (inbound 0)
  W2 a category without an OpenCode command
  W3 duplicate routing rows

Exit 1 on any H failure. `--json` writes the full report.
"""
import argparse
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SK = ROOT / "skills"
PARTS_ORDER = ["01 - RECON", "02 - TEST", "03 - ESCALATION", "04 - VERIFICATION",
               "05 - REPORT", "06 - TRIAGER-AUDIT", "07 - NOTES"]


def read(p):
    return p.read_text(encoding="utf-8")


def router_targets(text):
    m = re.search(r"## ROUTING AND BOUNDARY\n(.*?)(?=\n## |\Z)", text, re.S)
    if not m:
        return []
    out = []
    for line in m.group(1).splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2:
                out += re.findall(r"`([a-z0-9][a-z0-9-]+)`", cells[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=None)
    a = ap.parse_args()

    skills, texts, kind = {}, {}, {}
    for p in sorted(SK.glob("*/SKILL.md")):
        n = p.parent.name
        t = read(p)
        skills[n] = t
        texts[n] = t
        kind[n] = "pointer" if "superseded_by:" in t else ("imported" if "aiyzen: imported" in t else "native")

    names = set(skills)
    cats_path = ROOT / "categories.json"
    cat_of = {}
    if cats_path.exists():
        for c in json.loads(read(cats_path))["categories"]:
            for s in c["skills"]:
                cat_of.setdefault(s, []).append(c["id"])
    edges = {n: [x for x in router_targets(t) if x in names] for n, t in skills.items()}
    # a category is a dispatch edge: the entry skill reaches every member
    for c in json.loads(read(cats_path))["categories"] if cats_path.exists() else []:
        entry = c.get("entry")
        if entry in names:
            for m in c["skills"]:
                if m in names and m not in edges[entry]:
                    edges[entry].append(m)
    inbound = {n: 0 for n in names}
    for n, ts in edges.items():
        for t in ts:
            inbound[t] += 1

    H = {"dangling": [], "no_router": [], "no_planner": [], "no_inputs": [],
         "unreachable": [], "no_category": [], "part_break": []}
    W = {"no_inbound": [], "no_command": [], "dup_rows": []}

    # H1 dangling
    for n, ts in edges.items():
        m = re.search(r"## ROUTING AND BOUNDARY\n(.*?)(?=\n## |\Z)", skills[n], re.S)
        if not m:
            continue
        for line in m.group(1).splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            for t in re.findall(r"`([a-z0-9][a-z0-9-]+)`", cells[-1]):
                if t not in names:
                    H["dangling"].append((n, t))

    for n, t in skills.items():
        if kind[n] == "pointer" or n == "route-skills":
            continue
        if "ROUTING AND BOUNDARY" not in t:
            H["no_router"].append(n)
        if "Planner output" not in t:
            H["no_planner"].append(n)
        if not re.search(r"## (INPUTS|FEEDERS|CONTEXT)\b", t, re.I):
            H["no_inputs"].append(n)

    # H4 reachability from route-skills
    seeds = ["route-skills"] if "route-skills" in names else []
    if cats_path.exists():
        seeds += [c.get("entry") for c in json.loads(read(cats_path))["categories"] if c.get("entry") in names]
    seen = set()
    if seeds:
        stack = list(seeds)
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            for t in edges.get(cur, []):
                if t not in seen:
                    stack.append(t)
    H["unreachable"] = sorted(n for n in names if n not in seen and kind[n] != "pointer")

    # H5 category
    H["no_category"] = sorted(n for n in names if n not in cat_of and n != "route-skills")

    # part map
    parts = {}
    text = read(ROOT / "PARTS.md")
    for sec in PARTS_ORDER:
        m = re.search(rf"### {re.escape(sec)}\n(.*?)\n\n", text, re.S)
        parts[sec] = [n for n in re.findall(r"`([a-z0-9-]+)`", m.group(1)) if n in names]
    owner = {n: sec for sec, ns in parts.items() for n in ns}
    for i in range(len(PARTS_ORDER) - 1):
        src, dst = PARTS_ORDER[i], PARTS_ORDER[i + 1]
        ok = any(owner.get(t) == dst for n in parts[src] for t in edges.get(n, []))
        if not ok:
            H["part_break"].append(f"{src} -> {dst}")

    # warnings
    W["no_inbound"] = sorted(n for n in names if inbound[n] == 0 and kind[n] != "pointer")
    cmd_dir = pathlib.Path(os.path.expanduser("~/.config/opencode/commands"))
    if cats_path.exists():
        for c in json.loads(read(cats_path))["categories"]:
            if not (cmd_dir / f"{c['id']}.md").exists():
                W["no_command"].append(c["id"])
    for n, t in skills.items():
        m = re.search(r"## ROUTING AND BOUNDARY\n(.*?)(?=\n## |\Z)", t, re.S)
        if not m:
            continue
        rows = [l for l in m.group(1).splitlines() if l.startswith("|")]
        if len(rows) != len(set(rows)):
            W["dup_rows"].append(n)

    # hub connection: every part should have at least one direct edge to the vault
    parts_no_hub = []
    for sec, ns in parts.items():
        if ns and not any("obsidian-memory" in edges.get(n, []) for n in ns):
            parts_no_hub.append(sec)
    W["part_no_hub"] = parts_no_hub

    hard = sum(len(v) for v in H.values())
    soft = sum(len(v) for v in W.values())
    print(f"skills={len(names)} edges={sum(len(v) for v in edges.values())} "
          f"hard={hard} warnings={soft}")
    for k, v in H.items():
        if v:
            print(f"H {k}: {len(v)}")
            for x in v[:12]:
                print("   ", x)
    for k, v in W.items():
        if v:
            print(f"W {k}: {len(v)}")
            for x in v[:12]:
                print("   ", x)

    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"hard": H, "warnings": W, "edges": edges}, fh, indent=2)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
