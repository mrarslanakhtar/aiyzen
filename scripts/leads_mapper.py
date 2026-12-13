#!/usr/bin/env python3
"""leads_mapper.py - map leads onto the graph with two independent model opinions.

Two different free models each act as a leads mapper: each emits a map that assigns
every lead a node_type, owner skill and edges (on_asset / owned_by / in_target /
same_root_cause / chain_with) with a confidence. This script merges the two maps:
agreement becomes the consensus map, disagreement becomes a conflict row for a third
opinion. It also has a heuristic mapper (no model needed) for the baseline graph.

Schema (both model files): {"map":[{"id","node_type","owner","edges":[{"rel","to"}],"confidence"}]}

    python3 leads_mapper.py --target kraken --heuristic          # baseline map
    python3 leads_mapper.py --target kraken --merge state/mapA.json state/mapB.json
"""
import argparse
import json
import os
import sys

NODE_TYPES = {"asset", "host", "endpoint", "api", "app", "cloud", "auth-surface",
              "data-class", "finding", "root-cause", "chain", "identity"}
OWNER_OK = {"total-kill", "escalation-on-landing", "hunt-idor", "hunt-auth-bypass",
            "hunt-oauth", "hunt-shadow-api", "hunt-mcp-security", "hunt-cloud-misconfig",
            "hunt-api-misconfig", "hunt-graphql", "hunt-grpc", "url-js-harvest",
            "js-endpoint-mining", "info-disclosure", "identity-impersonation",
            "host-coverage", "asset-harvest", "what-did-imiss", "campaign-autopilot",
            "hunt-business-logic", "hunt-jwt-crypto", "hunt-ssrf", "hunt-cors", "hunt-xss"}


def read_jsonl(p):
    out = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def heuristic(d):
    mapping = []
    for l in read_jsonl(os.path.join(d, "state", "leads.jsonl")):
        kind = l.get("kind", "")
        nt = {"c1-surface": "asset", "surface": "host", "app-url": "endpoint",
              "deeplink": "auth-surface", "panel": "auth-surface", "spec": "api",
              "spec-gap": "api", "favicon-cluster": "host", "finding": "finding",
              "followup": "finding", "graph-gap": "root-cause", "frontier": "host",
              "re-entry": "host", "intent": "endpoint"}.get(kind, "asset")
        mapping.append({"id": l["id"], "node_type": nt, "owner": l.get("owner", ""),
                        "edges": [{"rel": "owned_by", "to": l.get("owner", "")}],
                        "confidence": 0.6})
    out = os.path.join(d, "state", "lead_map_heuristic.json")
    json.dump({"map": mapping}, open(out, "w"), indent=2)
    print(f"heuristic map: {len(mapping)} leads -> {out}")
    return 0


def load(p, d=None):
    if d and not os.path.isabs(p): p = os.path.join(d, p)
    try:
        return {r["id"]: r for r in json.load(open(p)).get("map", []) if r.get("id")}
    except Exception:
        return {}


def merge(d, pa, pb):
    A, B = load(pa, d), load(pb, d)
    ids = sorted(set(A) | set(B))
    consensus, conflicts = [], []
    agree = 0
    for i in ids:
        a, b = A.get(i), B.get(i)
        if a and b and a.get("node_type") == b.get("node_type") and a.get("owner") == b.get("owner"):
            agree += 1
            consensus.append(a)
        elif a and b:
            conflicts.append({"id": i, "a": a, "b": b,
                              "reason": "node_type/owner disagree"})
        else:
            consensus.append(a or b)
    json.dump({"map": consensus}, open(os.path.join(d, "state", "lead_map.json"), "w"), indent=2)
    with open(os.path.join(d, "state", "lead_conflicts.jsonl"), "w", encoding="utf-8") as fh:
        for c in conflicts:
            fh.write(json.dumps(c, sort_keys=True) + "\n")
    pct = (100 * agree // len(ids)) if ids else 0
    print(f"merge: {len(ids)} leads, agree={agree} ({pct}%), conflicts={len(conflicts)} -> state/lead_map.json + lead_conflicts.jsonl")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--heuristic", action="store_true")
    ap.add_argument("--merge", nargs=2, metavar=("MAP_A", "MAP_B"))
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target)
    if not os.path.isdir(os.path.join(d, "state")):
        print(f"no state for {d}", file=sys.stderr)
        return 2
    if a.heuristic:
        return heuristic(d)
    if a.merge:
        return merge(d, a.merge[0], a.merge[1])
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
