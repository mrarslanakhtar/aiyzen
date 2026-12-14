#!/usr/bin/env python3
"""hub_store.py - the per-project BRAIN DB, stored inside that project's vault.

Vault-scoped (every project separate): <vault>/Brain/hub.kuzu + hub.duckdb.
Symlinked into state/ for tooling. Refreshed on every handoff / hub feed.

Tables: leads, edges, findings, escalation_gaps, blast_radius, chain_candidates,
coverage_gaps, what_did_i_miss. The analysis tables are the brain's job: what to
escalate, where blast radius expands, which findings chain, what coverage is
missing. Notes are rendered into <vault>/Brain/*.md.

    python3 hub_store.py --target kraken [--stats|--sql Q|--cypher Q]
"""
import argparse
import csv
import json
import os
import re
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


def find_vault(campaign, target=None):
    real = os.path.realpath(campaign)
    proj = os.path.dirname(real)
    t = target or os.path.basename(real)
    for v in (os.path.join(proj, "03_vaults", t + "_obsidian_vault"),
              os.path.join(real, t + "_obsidian_vault"),
              os.path.join(real, "vault")):
        if os.path.isdir(v):
            return v
    return os.path.join(real, "vault")


def collect_findings(st, vault, target):
    """Findings from state findings.jsonl plus vault Findings/*.md frontmatter."""
    out = {}
    for f in jl(os.path.join(st, "findings.jsonl")):
        fid = f.get("fid") or f.get("id")
        if fid:
            out[fid] = {"fid": fid, "title": f.get("title") or f.get("class", ""),
                        "severity": f.get("severity", "?"), "class": f.get("class", "?"),
                        "host": f.get("host", ""), "status": f.get("status", "open"),
                        "value": f.get("value", 0)}
    fdir = os.path.join(vault, "Targets", target, "Findings")
    if os.path.isdir(fdir):
        for fn in sorted(os.listdir(fdir)):
            if not fn.endswith(".md"):
                continue
            m = re.match(r"^([A-Za-z]+-[A-Za-z0-9]+-\d+)-(.+)$", fn[:-3])
            fid = m.group(1) if m else fn[:-3]
            txt = open(os.path.join(fdir, fn), encoding="utf-8", errors="replace").read()[:1500]
            sev = re.search(r"^severity:\s*(\S+)", txt, re.M)
            cls = re.search(r"^class:\s*(\S+)", txt, re.M)
            host = re.search(r"^host:\s*(\S+)", txt, re.M)
            title = (m.group(2) if m else fn[:-3]).replace("-", " ")
            prev = out.get(fid, {})
            out[fid] = {"fid": fid, "title": prev.get("title") or title,
                        "severity": prev.get("severity") or (sev.group(1) if sev else "?"),
                        "class": prev.get("class") or (cls.group(1) if cls else "?"),
                        "host": prev.get("host") or (host.group(1) if host else ""),
                        "status": prev.get("status") or "open", "value": prev.get("value", 0)}
    return list(out.values())


def build(target, base, cap):
    campaign = os.path.join(os.path.expanduser(base), target)
    st = os.path.join(campaign, "state")
    lp = os.path.join(st, "leads.jsonl")
    if not os.path.isfile(lp):
        print("no leads.jsonl"); return 2
    vault = find_vault(campaign, target)
    bdir = os.path.join(vault, "Brain")
    os.makedirs(bdir, exist_ok=True)

    leads = jl(lp, cap)
    cats = {r.get("id"): r for r in jl(os.path.join(st, "lead_categories.jsonl"), cap)}
    dirs = {r.get("id"): r for r in jl(os.path.join(st, "lead_directions.jsonl"), cap)}
    findings = collect_findings(st, vault, target)
    thinking = jl(os.path.join(st, "thinking.jsonl"))
    asset_graph = {}
    agp = os.path.join(st, "asset_graph.json")
    if os.path.isfile(agp):
        try:
            asset_graph = json.load(open(agp))
        except Exception:
            asset_graph = {}
    gaps = []
    gp = os.path.join(campaign, "recon", "gaps.tsv")
    if os.path.isfile(gp):
        for row in csv.DictReader(open(gp, encoding="utf-8"), delimiter="\t"):
            gaps.append(row)

    seen = set()
    rows = []
    for l in leads:
        i = l.get("id")
        if not i or i in seen:
            continue
        seen.add(i)
        c = cats.get(i, {})
        rows.append({"id": str(i), "value": str(l.get("value", ""))[:500], "kind": str(l.get("kind", "")),
                     "priority": int(l.get("priority", 0) or 0), "owner": str(l.get("owner", "")),
                     "category": str(c.get("category", "other")),
                     "direction": str((dirs.get(i) or {}).get("direction", c.get("direction", "")))})

    # ---- brain analysis ----
    # escalation gaps: lenses tried per finding vs required
    lenses = {}
    for t in thinking:
        lenses.setdefault(str(t.get("id")), set()).add(t.get("lens", "?"))
    esc = []
    for f in findings:
        tried = lenses.get(f["fid"], set())
        missing = [l for l in ("iterate", "escalate", "chain") if l not in tried]
        if missing:
            esc.append((f["fid"], f["severity"], f["class"], ",".join(missing)))
    # blast radius: BFS over asset_graph from the finding host (depth 2)
    adj = {}
    for e in asset_graph.get("edges", []):
        adj.setdefault(str(e.get("from")), set()).add(str(e.get("to")))
    blast = []
    for f in findings:
        h = f.get("host") or ""
        if not h:
            continue
        frontier, seenb, depth = {h}, set(), 0
        while frontier and depth < 2:
            nxt = set()
            for n in frontier:
                if n in seenb:
                    continue
                seenb.add(n)
                nxt |= adj.get(n, set())
            frontier = nxt - seenb
            depth += 1
        blast.append((f["fid"], len(seenb)))
    # chain candidates: findings pairs sharing host or a graph neighbour
    chains = []
    for i in range(len(findings)):
        for j in range(i + 1, len(findings)):
            a, b = findings[i], findings[j]
            if a.get("host") and a.get("host") == b.get("host"):
                chains.append((a["fid"], b["fid"], a["host"]))
            elif a.get("host") in adj.get(b.get("host", ""), set()) or b.get("host") in adj.get(a.get("host", ""), set()):
                chains.append((a["fid"], b["fid"], a.get("host", "") + "~" + b.get("host", "")))
    # what did I miss: category leads open (no confirmed finding) + high-priority untested
    fhosts = {f.get("host", "").lower() for f in findings if f.get("host")}
    by_cat = {}
    for r in rows:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + 1
    missed = [("category", c, n, "no test run" if c not in ("other",) else "triage")
              for c, n in sorted(by_cat.items(), key=lambda x: -x[1]) if c in
              ("auth", "idor", "sqli", "ssrf", "api", "cloud", "injection", "ai", "mobile", "file", "secrets")]
    missed += [("endpoint", g.get("asset", ""), 1, g.get("closure", "")) for g in gaps[:200]]

    # ---- DuckDB ----
    res = {"leads": len(rows), "findings": len(findings), "esc": len(esc),
           "blast": len(blast), "chains": len(chains), "gaps": len(gaps), "duckdb": 0, "kuzu": 0}
    dpath = os.path.join(bdir, "hub.duckdb")
    tmp = dpath + ".tmp"
    for f in (tmp, tmp + ".wal"):
        if os.path.exists(f):
            os.remove(f)
    try:
        import duckdb
        con = duckdb.connect(tmp)
        con.execute("CREATE TABLE leads(id VARCHAR PRIMARY KEY, value VARCHAR, kind VARCHAR, priority BIGINT, category VARCHAR, direction VARCHAR, owner VARCHAR)")
        if rows:
            con.executemany("INSERT INTO leads VALUES (?,?,?,?,?,?,?)",
                            [(r["id"], r["value"], r["kind"], r["priority"], r["category"], r["direction"], r["owner"]) for r in rows])
        con.execute("CREATE TABLE edges(src VARCHAR, dst VARCHAR, rel VARCHAR, target VARCHAR)")
        eg = [(str(e.get("from")), str(e.get("to")), str(e.get("rel", "")), target)
              for e in asset_graph.get("edges", [])[:400000]]
        if eg:
            con.executemany("INSERT INTO edges VALUES (?,?,?,?)", eg)
        con.execute("CREATE TABLE findings(fid VARCHAR PRIMARY KEY, title VARCHAR, severity VARCHAR, class VARCHAR, host VARCHAR, status VARCHAR, value BIGINT)")
        if findings:
            con.executemany("INSERT INTO findings VALUES (?,?,?,?,?,?,?)",
                            [(f["fid"], f["title"], f["severity"], f["class"], f.get("host", ""), f["status"], int(f.get("value", 0) or 0)) for f in findings])
        con.execute("CREATE TABLE escalation_gaps(finding VARCHAR, severity VARCHAR, class VARCHAR, missing_lenses VARCHAR)")
        if esc:
            con.executemany("INSERT INTO escalation_gaps VALUES (?,?,?,?)", esc)
        con.execute("CREATE TABLE blast_radius(finding VARCHAR, reachable_assets BIGINT)")
        if blast:
            con.executemany("INSERT INTO blast_radius VALUES (?,?)", blast)
        con.execute("CREATE TABLE chain_candidates(a VARCHAR, b VARCHAR, link VARCHAR)")
        if chains:
            con.executemany("INSERT INTO chain_candidates VALUES (?,?,?)", chains)
        con.execute("CREATE TABLE coverage_gaps(asset VARCHAR, kind VARCHAR, state VARCHAR, owner VARCHAR, closure VARCHAR)")
        if gaps:
            con.executemany("INSERT INTO coverage_gaps VALUES (?,?,?,?,?)",
                            [(g.get("asset", ""), g.get("kind", ""), g.get("state", ""), g.get("owner", ""), g.get("closure", "")) for g in gaps[:100000]])
        con.execute("CREATE TABLE what_did_i_miss(kind VARCHAR, subject VARCHAR, count BIGINT, note VARCHAR)")
        if missed:
            con.executemany("INSERT INTO what_did_i_miss VALUES (?,?,?,?)", [(m[0], m[1], int(m[2]), m[3]) for m in missed])
        con.execute("CREATE TABLE meta(k VARCHAR PRIMARY KEY, v VARCHAR)")
        con.executemany("INSERT INTO meta VALUES (?,?)", [("target", target), ("vault", vault),
                        ("built_epoch", str(int(__import__("time").time()))), ("leads", str(len(rows))),
                        ("findings", str(len(findings)))])
        con.close()
        os.replace(tmp, dpath)
        res["duckdb"] = len(rows)
    except Exception as e:
        print("duckdb warn:", str(e)[:200])

    # ---- Kuzu ----
    kp = os.path.join(bdir, "hub.kuzu")
    tmpk = kp + ".new"
    shutil.rmtree(tmpk, ignore_errors=True)
    try:
        import kuzu
        con = kuzu.Connection(kuzu.Database(tmpk))
        for ddl in [
            "CREATE NODE TABLE Lead(id STRING, value STRING, kind STRING, priority INT64, category STRING, direction STRING, owner STRING, PRIMARY KEY(id))",
            "CREATE NODE TABLE Category(name STRING, PRIMARY KEY(name))",
            "CREATE NODE TABLE Direction(name STRING, PRIMARY KEY(name))",
            "CREATE NODE TABLE Owner(name STRING, PRIMARY KEY(name))",
            "CREATE NODE TABLE Finding(fid STRING, title STRING, severity STRING, class STRING, host STRING, PRIMARY KEY(fid))",
            "CREATE REL TABLE HAS_CATEGORY(FROM Lead TO Category)",
            "CREATE REL TABLE HAS_DIRECTION(FROM Lead TO Direction)",
            "CREATE REL TABLE OWNED_BY(FROM Lead TO Owner)",
            "CREATE REL TABLE CHAINS_WITH(FROM Finding TO Finding)",
        ]:
            con.execute(ddl)
        CH = 40000
        for i in range(0, len(rows), CH):
            ch = rows[i:i + CH]
            con.execute("UNWIND $rows AS r MERGE (l:Lead {id:r.id}) SET l.value=r.value,l.kind=r.kind,l.priority=r.priority,l.category=r.category,l.direction=r.direction,l.owner=r.owner", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Category {name:r.category})", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Direction {name:r.direction})", {"rows": ch})
            con.execute("UNWIND $rows AS r MERGE (:Owner {name:r.owner})", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(c:Category {name:r.category}) MERGE (l)-[:HAS_CATEGORY]->(c)", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(d:Direction {name:r.direction}) MERGE (l)-[:HAS_DIRECTION]->(d)", {"rows": ch})
            con.execute("UNWIND $rows AS r MATCH (l:Lead {id:r.id}),(o:Owner {name:r.owner}) MERGE (l)-[:OWNED_BY]->(o)", {"rows": ch})
        for f in findings:
            con.execute("MERGE (x:Finding {fid:$f}) SET x.title=$t, x.severity=$s, x.class=$c, x.host=$h",
                        {"f": f["fid"], "t": f["title"], "s": f["severity"], "c": f["class"], "h": f.get("host", "")})
        for a, b, _ in chains:
            con.execute("MATCH (x:Finding {fid:$a}),(y:Finding {fid:$b}) MERGE (x)-[:CHAINS_WITH]->(y)", {"a": a, "b": b})
        del con
        shutil.rmtree(kp, ignore_errors=True)
        n = 0
        while os.path.exists(kp) and n < 20:
            __import__("time").sleep(0.5); shutil.rmtree(kp, ignore_errors=True); n += 1
        os.replace(tmpk, kp)
        res["kuzu"] = len(rows)
    except Exception as e:
        print("kuzu warn:", str(e)[:200])

    # state symlinks (tooling reads state/), real files stay in the vault
    for src, dst in ((dpath, os.path.join(st, "hub.duckdb")), (kp, os.path.join(st, "hub.kuzu"))):
        link = dst
        if os.path.lexists(link):
            os.remove(link)
        try:
            os.symlink(src, link)
        except Exception:
            pass

    render_notes(bdir, target, findings, esc, blast, chains, gaps, missed)
    print(f"brain[{target}] -> {bdir}: leads={res['leads']} findings={res['findings']} "
          f"esc_gaps={res['esc']} blast={res['blast']} chains={res['chains']} coverage={res['gaps']} "
          f"duckdb={res['duckdb']} kuzu={res['kuzu']}")
    return 0


def render_notes(bdir, target, findings, esc, blast, chains, gaps, missed):
    def w(name, title, lines):
        body = ["---", f"target: {target}", "type: brain", f"section: {name}", "tags: [brain, ai]", "---", "",
                f"# {title}", "", f"Brain for [[Targets/{target}/Overview|Overview]] | [[Brain/Brain Index|Index]]", ""]
        body += lines + [""]
        open(os.path.join(bdir, name + ".md"), "w", encoding="utf-8").write("\n".join(body))
    w("Findings", "Findings", [f"- **{f['fid']}** {f['severity']} {f['class']} {f['title']} @ `{f.get('host','')}`" for f in findings] or ["none recorded"])
    w("Escalation Gaps", "Escalation gaps (unfinished lenses)", [f"- **{a}** {b} {c}: missing `{d}` -> run escalation-on-landing" for a, b, c, d in esc] or ["none"])
    w("Blast Radius", "Blast radius (assets reachable from a finding)", [f"- **{a}**: {n} reachable assets (depth 2)" for a, n in sorted(blast, key=lambda x: -x[1])] or ["no host-anchored findings"])
    w("Chain Candidates", "Chain candidates (shared host/neighbour)", [f"- **{a}** + **{b}** via `{l}`" for a, b, l in chains] or ["none"])
    w("Coverage Gaps", "Coverage gaps", [f"- `{g.get('asset','')}` {g.get('state','')} -> {g.get('owner','')} ({g.get('closure','')})" for g in gaps[:300]] or ["none"])
    w("What Did I Miss", "What did I miss", [f"- [{k}] {s} ({c}) - {n}" for k, s, c, n in sorted(missed, key=lambda x: -x[2])[:300]] or ["none"])
    w("Brain Index", "Brain index", ["- [[Brain/Findings|Findings]]", "- [[Brain/Escalation Gaps|Escalation gaps]]",
                                    "- [[Brain/Blast Radius|Blast radius]]", "- [[Brain/Chain Candidates|Chain candidates]]",
                                    "- [[Brain/Coverage Gaps|Coverage gaps]]", "- [[Brain/What Did I Miss|What did I miss]]"])


def _db(target, base, name):
    campaign = os.path.join(os.path.expanduser(base), target)
    return os.path.join(find_vault(campaign, target), "Brain", name)


def stats(target, base):
    p = _db(target, base, "hub.duckdb")
    if not os.path.isfile(p):
        print("no brain db; run build first"); return 2
    import duckdb
    con = duckdb.connect(p, read_only=True)
    for tb in ("leads", "edges", "findings", "escalation_gaps", "blast_radius", "chain_candidates", "coverage_gaps", "what_did_i_miss"):
        print(tb, con.execute(f"SELECT count(*) FROM {tb}").fetchone()[0])
    for c, n in con.execute("SELECT category,count(*) FROM leads GROUP BY 1 ORDER BY 2 DESC").fetchall():
        print(f"  {c:12s} {n}")
    try:
        import kuzu
        kc = kuzu.Connection(kuzu.Database(_db(target, base, "hub.kuzu"), read_only=True))
        print("kuzu leads:", kc.execute("MATCH (l:Lead) RETURN count(l)").get_next()[0],
              "| findings:", kc.execute("MATCH (f:Finding) RETURN count(f)").get_next()[0])
    except Exception as e:
        print("kuzu warn:", str(e)[:120])
    return 0


def sql(target, base, q):
    import duckdb
    con = duckdb.connect(_db(target, base, "hub.duckdb"), read_only=True)
    for row in con.execute(q).fetchall():
        print("\t".join("" if v is None else str(v) for v in row))
    return 0


def cypher(target, base, q):
    import kuzu
    con = kuzu.Connection(kuzu.Database(_db(target, base, "hub.kuzu"), read_only=True))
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
    a = ap.parse_args()
    if a.stats:
        return stats(a.target, a.base)
    if a.sql:
        return sql(a.target, a.base, a.sql)
    if a.cypher:
        return cypher(a.target, a.base, a.cypher)
    return build(a.target, a.base, a.max)


if __name__ == "__main__":
    sys.exit(main())
