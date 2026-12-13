#!/usr/bin/env python3
"""hackmap_export.py - convert our lead graph into a HackMap workspace JSON.

HackMap (https://github.com/SquidSec/hackmap) is a local Flask + Cytoscape offensive
hub: typed nodes (PC/Endpoint/Lock/Person/Skull), edge labels, per-node shell logs,
Owned flags, PDF report, JSON import/export. This maps state/lead_graph.json to its
workspace JSON so our leads appear there with shell-history capable nodes.

    python3 hackmap_export.py --target kraken [--max 400]
    # then start HackMap: python3 ~/tools/HackMap/app.py ; open http://localhost:5000 ; Import
"""
import argparse
import json
import os
import sys

ICON = {"lead": "Endpoint", "asset": "PC", "host": "PC", "endpoint": "Endpoint",
        "api": "Endpoint", "app": "PC", "cloud": "PC", "auth-surface": "Lock",
        "data-class": "Lock", "finding": "Skull", "root-cause": "Skull",
        "chain": "Skull", "identity": "Person", "owner": "Person", "target": "PC"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--max", type=int, default=400)
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    src = os.path.join(d, "lead_graph.json")
    if not os.path.isfile(src):
        print("no lead_graph.json; run hub_leads.py --graph first", file=sys.stderr)
        return 2
    g = json.load(open(src))
    keep, nodes, edges, nid = set(), [], [], 0
    for n in g.get("nodes", []):
        if nid >= a.max:
            break
        icon = ICON.get(n.get("kind"), "Endpoint")
        nodes.append({"group": "nodes", "data": {
            "id": n["id"], "name": (n.get("label") or n["id"])[:80], "icon": icon,
            "notes": f"kind={n.get('kind')} pri={n.get('priority','')} cluster={n.get('cluster','')}",
            "owned": False, "commands": [], "subgraph": {"nodes": [], "edges": []}}})
        keep.add(n["id"]); nid += 1
    for e in g.get("edges", []):
        if e["from"] in keep and e["to"] in keep:
            edges.append({"group": "edges", "data": {"id": f"e{uuid_id(e)}",
                          "source": e["from"], "target": e["to"],
                          "label": e.get("rel", "->"), "color": "#FF9800"}})
    out = os.path.join(d, "hackmap_workspace.json")
    json.dump({"nodes": nodes, "edges": edges}, open(out, "w"), indent=2)
    # auto-load: HackMap serves data/default.json by default, no import needed
    hd = os.path.expanduser("~/tools/HackMap/data")
    if os.path.isdir(hd):
        json.dump({"nodes": nodes, "edges": edges}, open(os.path.join(hd, "default.json"), "w"), indent=2)
        json.dump({"nodes": nodes, "edges": edges}, open(os.path.join(hd, os.path.basename(d.split(os.sep)[-2]) + ".json"), "w"), indent=2)
    print(f"hackmap workspace: {out} ({len(nodes)} nodes / {len(edges)} edges)" +
          (" [seeded data/default.json]" if os.path.isdir(hd) else " [import manually]"))
    return 0


def uuid_id(e):
    return (e["from"] + e["to"] + e.get("rel", ""))[-10:].replace(":", "").replace("/", "")


if __name__ == "__main__":
    sys.exit(main())
