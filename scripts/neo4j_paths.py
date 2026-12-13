#!/usr/bin/env python3
"""neo4j_paths.py - attack-path and hub queries over the Neo4j lead graph.

Answers the questions a hub-and-spoke graph is for: which hubs are densest, which
leads sit on a short path to a finding/terminal asset, which nodes bridge owners,
and which are orphans. Writes state/neo4j_paths.json.

    python3 neo4j_paths.py --target kraken
"""
import argparse
import json
import os
import sys

QUERIES = {
    "top_hubs": (
        "MATCH (n) WITH n, COUNT { (n)--() } AS deg WHERE deg>1 RETURN coalesce(n.label,n.id) AS node, labels(n)[0] AS kind, deg ORDER BY deg DESC LIMIT 40"
    ),
    "attack_paths": (
        "MATCH (l:Lead) MATCH (t) WHERE (t:Finding OR t:DataClass OR (t:Host AND t.kind='asset')) "
        "MATCH p=shortestPath((l)-[*..6]-(t)) WHERE l<>t RETURN l.label AS lead, t.label AS target, length(p) AS hops ORDER BY hops ASC LIMIT 40"
    ),
    "owner_bridges": (
        "MATCH (o:Owner)<-[:OWNED_BY]-(l:Lead)-[:ON_ASSET]->(h:Host)<-[:ON_ASSET]-(l2:Lead)<-[:OWNED_BY]-(o2:Owner) "
        "WHERE o<>o2 RETURN h.label AS via_host, o.label AS owner_a, o2.label AS owner_b LIMIT 40"
    ),
    "orphans": ("MATCH (n) WHERE NOT (n)--() RETURN coalesce(n.label,n.id) AS node, labels(n)[0] AS kind LIMIT 40"),
    "c1_by_degree": (
        "MATCH (l:Lead) WHERE l.priority>=60 WITH l, COUNT { (l)--() } AS deg RETURN l.label AS lead, l.priority AS pri, deg ORDER BY deg DESC, pri DESC LIMIT 40"
    ),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--uri", default="bolt://127.0.0.1:7687")
    ap.add_argument("--user", default="neo4j")
    ap.add_argument("--password", default=os.environ.get("NEO4J_PASSWORD", "krakenlab"))
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    from neo4j import GraphDatabase
    drv = GraphDatabase.driver(a.uri, auth=(a.user, a.password))
    out = {}
    with drv.session() as s:
        for name, q in QUERIES.items():
            try:
                out[name] = [dict(r) for r in s.run(q)]
            except Exception as e:
                out[name] = [{"error": str(e)}]
    drv.close()
    p = os.path.join(d, "neo4j_paths.json")
    json.dump(out, open(p, "w"), indent=2)
    for k, v in out.items():
        print(f"{k}: {len(v)} rows")
    print(f"-> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
