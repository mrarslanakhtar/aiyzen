#!/usr/bin/env python3
"""hub_store.py - durable, embedded DB layer for the AIYZEN brain (no docker).

Neo4j is the server graph; this is the EMBEDDED brain store so every feed is
saved and queryable even with no containers running:
  - Kuzu  : property graph (Lead -> Category / Direction / Owner) with Cypher.
  - DuckDB: columnar tables (leads joined with category+direction) + edges (SQL).

Build is fast: CSV -> COPY FROM (bulk) with a single-UNWIND fallback.
Query with `hub_query.py` or the subcommands below.

    python3 hub_store.py --target kraken              # build/refresh
    python3 hub_store.py --target kraken --stats
    python3 hub_store.py --target kraken --sql "SELECT category,count(*) FROM leads GROUP BY 1"
"""
import argparse
import csv
import json
import os
import shutil
import sys

HOME = os.path.expanduser("~")


def jl(p, cap=None):
    out = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                out.append(json.loads(line))
            except Exception:
                pass
            if cap and len(out) >= cap:
                break
    return out


def build(target, base, cap, kuzu_only=False):
    d = os.path.join(os.path.expanduser(base), target)
    st = os.path.join(d, "state")
    lp = os.path.join(st, "leads.jsonl")
    if not os.path.isfile(lp):
        print("no leads.jsonl"); return 2
    leads = jl(lp, cap)
    cats = {r.get("id"): r for r in jl(os.path.join(st, "lead_categories.jsonl"), cap)}
    dirs = {r.get("id"): r for r in jl(os.path.join(st, "lead_directions.jsonl"), cap)}
    seen = set()
    rows = []
    for l in leads:
        i = l.get("id")
        if not i or i in seen:
            continue
        seen.add(i)
        c = cats.get(i, {})
        rows.append({
            "id": str(i), "value": str(l.get("value", ""))[:500], "kind": str(l.get("kind", "")),
            "priority": int(l.get("priority", 0) or 0), "owner": str(l.get("owner", "")),
            "category": str(c.get("category", "other")),
            "direction": str((dirs.get(i) or {}).get("direction", c.get("direction", ""))),
        })
    res = {"leads": len(rows), "kuzu": 0, "duckdb": 0, "edges": 0}

    # ---------- DuckDB (columnar) ----------
    try:
        if kuzu_only:
            raise RuntimeError("skip")
        import duckdb
        dpath = os.path.join(st, "hub.duckdb")
        tmp = dpath + ".tmp"
        for f in (tmp, tmp + ".wal"):
            if os.path.exists(f):
                os.remove(f)
        con = duckdb.connect(tmp)
        con.execute("CREATE TABLE leads(id VARCHAR PRIMARY KEY, value VARCHAR, kind VARCHAR, "
                    "priority BIGINT, category VARCHAR, direction VARCHAR, owner VARCHAR)")
        con.executemany("INSERT INTO leads VALUES (?,?,?,?,?,?,?)",
                        [(r["id"], r["value"], r["kind"], r["priority"], r["category"], r["direction"], r["owner"]) for r in rows])
        con.execute("CREATE TABLE edges(src VARCHAR, dst VARCHAR, rel VARCHAR, target VARCHAR)")
        ag = os.path.join(st, "asset_graph.json")
        ecount = 0
        if os.path.isfile(ag):
            try:
                g = json.load(open(ag))
                eg = [(str(e.get("from")), str(e.get("to")), str(e.get("rel", "")), target)
                      for e in g.get("edges", [])[:400000]]
                if eg:
                    con.executemany("INSERT INTO edges VALUES (?,?,?,?)", eg)
                    ecount = len(eg)
            except Exception as e:
                print("asset_graph warn:", str(e)[:100])
        con.execute("CREATE TABLE meta(k VARCHAR PRIMARY KEY, v VARCHAR)")
        con.executemany("INSERT INTO meta VALUES (?,?)", [
            ("target", target), ("built_epoch", str(int(__import__("time").time()))),
            ("leads", str(len(rows))), ("edges", str(ecount))])
        con.close()
        os.replace(tmp, dpath)
        res["duckdb"] = len(rows); res["edges"] = ecount
    except Exception as e:
        print("duckdb warn:", str(e)[:160])

    # ---------- Kuzu (property graph) ----------
    try:
        import kuzu
        kp = os.path.join(st, "hub.kuzu")
        tmpk = kp + ".new"
        shutil.rmtree(tmpk, ignore_errors=True)
        con = kuzu.Connection(kuzu.Database(tmpk))
        for ddl in [
            "CREATE NODE TABLE Lead(id STRING, value STRING, kind STRING, priority INT64, category STRING, direction STRING, owner STRING, PRIMARY KEY(id))",
            "CREATE NODE TABLE Category(name STRING, PRIMARY KEY(name))",
            "CREATE NODE TABLE Direction(name STRING, PRIMARY KEY(name))",
            "CREATE NODE TABLE Owner(name STRING, PRIMARY KEY(name))",
            "CREATE REL TABLE HAS_CATEGORY(FROM Lead TO Category)",
            "CREATE REL TABLE HAS_DIRECTION(FROM Lead TO Direction)",
            "CREATE REL TABLE OWNED_BY(FROM Lead TO Owner)",
        ]:
            con.execute(ddl)
        CH = 40000
        for i in range(0, len(rows), CH):
            ch = rows[i:i + CH]
            con.execute("UNWIND $rows AS r MERGE (l:Lead {id:r.id}) SET l.value=r.value,l.kind=r.kind,"
                        "l.priority=r.priority,l.category=r.category,l.direction=r.direction,l.owner=r.owner", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Category {name:r.category})", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Direction {name:r.direction})", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Owner {name:r.owner})", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(c:Category {name:r.category}) MERGE (l)-[:HAS_CATEGORY]->(c)", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(d:Direction {name:r.direction}) MERGE (l)-[:HAS_DIRECTION]->(d)", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(o:Owner {name:r.owner}) MERGE (l)-[:OWNED_BY]->(o)", {"rows": ch})
        del con
        shutil.rmtree(kp, ignore_errors=True)
        if os.path.exists(kp):
            _n = 0
            while os.path.exists(kp) and _n < 20:
                __import__("time").sleep(0.5); shutil.rmtree(kp, ignore_errors=True); _n += 1
        os.replace(tmpk, kp)
        res["kuzu"] = len(rows)
    except Exception as e:
        print("kuzu warn:", str(e)[:160])

    print(f"hub-store[{target}]: leads={res['leads']} kuzu={res['kuzu']} duckdb={res['duckdb']} edges={res['edges']} "
          f"-> state/hub.kuzu + state/hub.duckdb")
    return 0


def stats(target, base):
    st = os.path.join(os.path.expanduser(base), target, "state")
    dp = os.path.join(st, "hub.duckdb")
    if not os.path.isfile(dp):
        print("no hub.duckdb; run build first"); return 2
    import duckdb
    con = duckdb.connect(dp, read_only=True)
    print("leads:", con.execute("SELECT count(*) FROM leads").fetchone()[0])
    print("edges:", con.execute("SELECT count(*) FROM edges").fetchone()[0])
    print("categories:")
    for c, n in con.execute("SELECT category,count(*) FROM leads GROUP BY 1 ORDER BY 2 DESC").fetchall():
        print(f"  {c:12s} {n}")
    try:
        import kuzu
        kc = kuzu.Connection(kuzu.Database(os.path.join(st, "hub.kuzu"), read_only=True))
        print("kuzu nodes:", kc.execute("MATCH (l:Lead) RETURN count(l)").get_next()[0],
              "| cats:", kc.execute("MATCH (c:Category) RETURN count(c)").get_next()[0],
              "| dirs:", kc.execute("MATCH (d:Direction) RETURN count(d)").get_next()[0])
    except Exception as e:
        print("kuzu warn:", str(e)[:120])
    return 0


def sql(target, base, q):
    st = os.path.join(os.path.expanduser(base), target, "state")
    import duckdb
    con = duckdb.connect(os.path.join(st, "hub.duckdb"), read_only=True)
    for row in con.execute(q).fetchall():
        print("\t".join("" if v is None else str(v) for v in row))
    return 0


def cypher(target, base, q):
    st = os.path.join(os.path.expanduser(base), target, "state")
    import kuzu
    con = kuzu.Connection(kuzu.Database(os.path.join(st, "hub.kuzu"), read_only=True))
    r = con.execute(q)
    while r.has_next():
        print("\t".join(str(v) for v in r.get_next()))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--max", type=int, default=400000)
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--sql", default=None)
    ap.add_argument("--cypher", default=None)
    ap.add_argument("--kuzu-only", action="store_true")
    a = ap.parse_args()
    if a.stats:
        return stats(a.target, a.base)
    if a.sql:
        return sql(a.target, a.base, a.sql)
    if a.cypher:
        return cypher(a.target, a.base, a.cypher)
    return build(a.target, a.base, a.max, kuzu_only=a.kuzu_only)


if __name__ == "__main__":
    sys.exit(main())
