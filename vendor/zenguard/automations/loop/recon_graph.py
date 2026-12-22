#!/usr/bin/env python3
"""recon_graph.py - prove the recon skills complement each other.

Each skill names the artifacts it reads (INPUTS) and writes (OUTPUT). This tool
extracts those paths, builds the producer -> consumer graph, and reports:

  orphans      a skill whose inputs nobody produces (it starts from nothing)
  dead_ends    an output nobody consumes (recorded on purpose or a real gap)
  disconnected a skill with no edge at all
  order        a topological order to run them in

    recon_graph.py --check            # exit 1 on a real gap
    recon_graph.py --order            # print the run order
    recon_graph.py --json out.json
"""
import argparse
import glob
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
AIYZEN = os.environ.get("AIYZEN_HOME", os.path.join(HOME, ".aiyzen"))
CATS = os.path.join(AIYZEN, "categories.json")
# artifacts that legitimately have no consumer (operator deliverables)
TERMINAL = ("10_reports", "disclosure", "06_outputs", "handoff_queue", "escalations",
            "findings", "source_queue", "recon_matrix", "model_pool", "feed_state",
            "state/tests", "ledger", "gaps", "leads.jsonl")


_HERE = os.path.dirname(os.path.abspath(__file__))          # <campaign>/01_working/loop
_DEFAULT_CAMP = os.path.dirname(os.path.dirname(_HERE))
CONTRACT = os.path.join(os.environ.get("AIYZEN_CAMPAIGN") or _DEFAULT_CAMP, "state", "skill_contract.json")


def contract():
    try:
        return json.load(open(CONTRACT))
    except (OSError, ValueError):
        return {}


def recon_skills():
    d = json.load(open(CATS))
    for c in d["categories"]:
        if c.get("id") == "recon":
            return c["skills"]
    return []


ROOTED = re.compile(r"(?:^|/)(state|urls|recon|osint|identity|findings|audit|mine|deob)/")
VARS = re.compile(r"^(?:\$[A-Za-z_][A-Za-z0-9_]*|\$\{[^}]*\}|<[^>]+>|\{[^}]*\})/")


def artifacts(text):
    """Campaign artifact paths (rooted at state/, urls/, recon/ ...) from
    single-line backticks. Shell variables are stripped, brace lists cut, and
    a skill's own source files are ignored."""
    out = set()
    for m in re.finditer(r"`([^`\n]+)`", text):
        p = m.group(1).strip()
        while VARS.match(p):
            p = VARS.sub("", p)
        if not ROOTED.search("/" + p) or p.startswith("skills/"):
            continue
        for sep in ("*", "{", " ", ",", "|", "("):
            p = p.split(sep)[0]
        p = p.strip().rstrip("/.,;:")
        if p and ROOTED.search("/" + p):
            out.add(p)
    return out


def section(text, name):
    m = re.search(rf"^##\s+{name}.*?$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def build():
    rows = {}
    c = contract()
    if c:
        for s, r in c.items():
            rows[s] = {"inputs": sorted(r.get("consumes") or []),
                       "outputs": sorted(r.get("produces") or [])}
        return rows
    for s in recon_skills():
        p = os.path.join(AIYZEN, "skills", s, "SKILL.md")
        try:
            text = open(p, errors="replace").read()
        except OSError:
            continue
        rows[s] = {"inputs": sorted(artifacts(section(text, "INPUTS"))),
                   "outputs": sorted(artifacts(section(text, "OUTPUT")))}
    return rows


def analyse(rows):
    c = contract()
    # every skill writes under state/tests/, so that prefix always has a producer
    producers = {"state/tests/": set(rows)}
    for s, r in rows.items():
        for o in r["outputs"]:
            producers.setdefault(o, set()).add(s)
    consumers = {}
    for s, r in rows.items():
        for i in r["inputs"]:
            consumers.setdefault(i, set()).add(s)
    orphans, dead, edges = [], [], []
    for s, r in rows.items():
        for i in r["inputs"]:
            if i not in producers:
                orphans.append({"skill": s, "input": i})
            else:
                for p in producers[i]:
                    if p != s:
                        edges.append({"from": p, "to": s, "artifact": i})
    for o, ps in producers.items():
        if o == "state/tests/":
            continue
        if o not in consumers and not any(t in o for t in TERMINAL):
            for p in ps:
                if (c.get(p) or {}).get("terminal"):
                    continue
                dead.append({"skill": p, "output": o})
    connected = {e["from"] for e in edges} | {e["to"] for e in edges}
    disconnected = sorted(n for n in set(rows) - connected if not (c.get(n) or {}).get("terminal"))
    # topological order: Kahn, stable on the catalogue order
    nodes = list(rows)
    indeg = {n: 0 for n in nodes}
    adj = {n: set() for n in nodes}
    for e in edges:
        if e["to"] not in adj[e["from"]]:
            adj[e["from"]].add(e["to"]); indeg[e["to"]] += 1
    order, ready = [], [n for n in nodes if indeg[n] == 0]
    while ready:
        n = ready.pop(0); order.append(n)
        for m in sorted(adj[n]):
            indeg[m] -= 1
            if indeg[m] == 0:
                ready.append(m)
    order += [n for n in nodes if n not in order]  # cycles keep catalogue order
    ambiguous = sorted(o for o, ps in producers.items() if len(ps) > 1 and o != "state/tests/")
    return {"skills": len(rows), "edges": edges, "orphans": orphans, "dead_ends": dead,
            "disconnected": disconnected, "ambiguous_producers": ambiguous, "order": order}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--order", action="store_true")
    ap.add_argument("--check-order", action="store_true")
    a = ap.parse_args()
    g = analyse(build())
    if a.json:
        json.dump(g, open(a.json, "w"), indent=2)
    if a.order:
        print("\n".join(f"{i+1:2d}. {s}" for i, s in enumerate(g["order"])))
    if not a.order:
        print(f"skills={g['skills']} edges={len(g['edges'])} orphans={len(g['orphans'])} "
              f"dead_ends={len(g['dead_ends'])} disconnected={len(g['disconnected'])} "
              f"ambiguous={len(g['ambiguous_producers'])}")
        for amb in g["ambiguous_producers"]:
            print(f"  ambiguous  {amb} (more than one producer)")
        for o in g["orphans"][:12]:
            print(f"  orphan     {o['skill']:24s} reads {o['input']} (no producer)")
        for d in g["dead_ends"][:12]:
            print(f"  dead-end   {d['skill']:24s} writes {d['output']} (no consumer)")
        for d in g["disconnected"][:12]:
            print(f"  isolated   {d}")
    if a.check_order:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import recon_matrix as RM
        rank = {s: i for i, s in enumerate(RM.DISCOVERY_FIRST)}
        bad = [e for e in g["edges"] if rank.get(e["from"], 10**6) > rank.get(e["to"], 10**6)]
        for e in bad[:10]:
            print(f"  order violation: {e['from']} must run before {e['to']} ({e['artifact']})")
        print(f"order violations: {len(bad)}")
        if bad:
            return 1
    if a.check and (g["orphans"] or g["dead_ends"] or g["disconnected"] or g["ambiguous_producers"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
