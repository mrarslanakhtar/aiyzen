#!/usr/bin/env python3
"""neo4j_ingest.py - push the lead graph into Neo4j for Cypher / attack-path work.

Neo4j (Bloom / Cytoscape / Cypher) scales to large hub-and-spoke graphs and answers
shortest-path queries. This reads state/lead_graph.json and MERGEs typed nodes/rels
in batches. Labels come from node kind, rels from the edge rel (upper-cased).

    python3 neo4j_ingest.py --target acme [--uri bolt://127.0.0.1:7687 --user neo4j --password "$NEO4J_PASSWORD"]
"""
import argparse
import json
import os
import sys

LABEL = {"lead": "Lead", "asset": "Host", "host": "Host", "endpoint": "Endpoint",
         "api": "Api", "app": "App", "cloud": "Cloud", "auth-surface": "AuthSurface",
         "data-class": "DataClass", "finding": "Finding", "root-cause": "RootCause",
         "chain": "Chain", "identity": "Identity", "owner": "Owner", "target": "Target"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--uri", default="bolt://127.0.0.1:7687")
    ap.add_argument("--user", default="neo4j")
    ap.add_argument("--password", default=os.environ.get("NEO4J_PASSWORD", "neo4j"))
    ap.add_argument("--max", type=int, default=120000)
    ap.add_argument("--assets", action="store_true", help="also ingest asset_graph.json")
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    g = json.load(open(os.path.join(d, "lead_graph.json")))
    from neo4j import GraphDatabase

    nodes = g.get("nodes", [])[:a.max]
    keep = {n["id"] for n in nodes}
    edges = [e for e in g.get("edges", []) if e["from"] in keep and e["to"] in keep][:a.max * 3]

    drv = GraphDatabase.driver(a.uri, auth=(a.user, a.password))
    with drv.session() as s:
        s.run("CREATE CONSTRAINT lead_id IF NOT EXISTS FOR (n:Lead) REQUIRE n.id IS UNIQUE").consume()
        # batched node MERGE grouped by label
        by_label = {}
        for n in nodes:
            by_label.setdefault(LABEL.get(n.get("kind"), "Node"), []).append(n)
        for lbl, rows in by_label.items():
            s.run(
                f"UNWIND $rows AS r MERGE (n:{lbl} {{id:r.id}}) "
                "SET n.label=r.label, n.priority=r.priority, n.cluster=r.cluster, n.kind=r.kind",
                rows=[{"id": r["id"], "label": r.get("label", ""),
                       "priority": r.get("priority", 0), "cluster": r.get("cluster", 0),
                       "kind": r.get("kind", "")} for r in rows],
            ).consume()
        rels = {}
        for e in edges:
            rels.setdefault((e.get("rel") or "REL").upper().replace("-", "_"), []).append(e)
        for rel, rows in rels.items():
            s.run(
                f"UNWIND $rows AS r MATCH (a {{id:r.a}}),(b {{id:r.b}}) MERGE (a)-[:{rel}]->(b)",
                rows=[{"a": r["from"], "b": r["to"]} for r in rows],
            ).consume()
        if a.assets and os.path.isfile(os.path.join(d, "asset_graph.json")):
            ag = json.load(open(os.path.join(d, "asset_graph.json")))
            an = ag.get("nodes", [])[:a.max]
            akeep = {n.get("id") for n in an}
            aby = {}
            for n in an:
                aby.setdefault(LABEL.get(n.get("kind"), "Asset"), []).append(n)
            for lbl, rows in aby.items():
                s.run(f"UNWIND $rows AS r MERGE (n:{lbl} {{id:r.id}}) SET n.kind=r.kind",
                      rows=[{"id": r["id"], "kind": r.get("kind", "")} for r in rows if r.get("id")]).consume()
            arels = {}
            for ae in ag.get("edges", []):
                if ae.get("from") in akeep and ae.get("to") in akeep:
                    arels.setdefault((ae.get("rel") or "REL").upper().replace("-", "_"), []).append(ae)
            for rel, rows in arels.items():
                s.run(f"UNWIND $rows AS r MATCH (a {{id:r.a}}),(b {{id:r.b}}) MERGE (a)-[:{rel}]->(b)",
                      rows=[{"a": r["from"], "b": r["to"]} for r in rows]).consume()
        c = s.run("MATCH (n) RETURN count(n) AS n").single()["n"]
        e = s.run("MATCH ()-[r]->() RETURN count(r) AS e").single()["e"]
    drv.close()
    print(f"neo4j ingest: nodes={c} rels={e} (uri {a.uri})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
