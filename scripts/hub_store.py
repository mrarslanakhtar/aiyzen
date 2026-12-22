#!/usr/bin/env python3
"""hub_store.py - the per-project BRAIN DB, stored inside that project's vault.

Vault-scoped (every project separate): <vault>/Brain/hub.kuzu + hub.duckdb.
Symlinked into state/ for tooling. Refreshed on every handoff / hub feed.
Bulk CSV + COPY so a 200k-lead rebuild is fast; flock so concurrent feeds never clash.

Tables: leads, edges, findings, escalation_gaps, blast_radius, chain_candidates,
coverage_gaps, what_did_i_miss. Notes render into <vault>/Brain/*.md.

    python3 hub_store.py --target acme [--stats|--sql Q|--cypher Q]
"""
import argparse
import csv
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
import time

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
    t0 = target or os.path.basename(os.path.realpath(campaign))
    real = os.path.realpath(campaign)
    # project-local vault wins: an explicit --base campaign must never write into
    # another same-target campaign's vault.
    for v in (os.path.join(os.path.dirname(real), "03_vaults", t0 + "_obsidian_vault"),
              os.path.join(real, "03_vaults", t0 + "_obsidian_vault"),
              os.path.join(real, t0 + "_obsidian_vault")):
        if os.path.isdir(v):
            return v
    _default_base = os.path.join(os.path.expanduser("~"), "recon")
    if os.path.dirname(real) == _default_base or real.startswith(_default_base + os.sep):
        try:
            import skill_sync as _ss
            v = _ss.discover().get(t0, {}).get("vault")
            if v and os.path.isdir(v):
                return v
        except Exception:
            pass
    proj = os.path.dirname(real)
    t = target or os.path.basename(real)
    for v in (os.path.join(proj, "03_vaults", t + "_obsidian_vault"),
              os.path.join(real, "03_vaults", t + "_obsidian_vault"),
              os.path.join(real, t + "_obsidian_vault"),
              os.path.join(real, "vault")):
        if os.path.isdir(v):
            return v
    return os.path.join(real, "vault")


def collect_findings(st, vault, target):
    out = {}
    _known = set()
    for _f in jl(os.path.join(st, "findings.jsonl")):
        _k = _f.get("fid") or _f.get("id")
        if _k:
            _known.add(str(_k))
    fdir = os.path.join(vault, "Targets", target, "Findings")
    if os.path.isdir(fdir):
        for fn in sorted(os.listdir(fdir)):
            if not fn.endswith(".md"):
                continue
            _stem = fn[:-3]
            # a known fid wins over regex guessing: "CB-1-idor" starts with fid CB-1
            _km = [f for f in _known if _stem == f or _stem.startswith(f + "-") or _stem.startswith(f + "_")]
            m = re.match(r"^([A-Za-z]+-[A-Za-z0-9]+-\d+)[-\s]+(.+)$", _stem)
            fid = max(_km, key=len) if _km else (m.group(1) if m else _stem)
            txt = open(os.path.join(fdir, fn), encoding="utf-8", errors="replace").read()[:4000]
            sev = re.search(r"^severity:\s*(\S+)", txt, re.M)
            cls = re.search(r"^class:\s*(\S+)", txt, re.M)
            host = re.search(r"^host:[ \t]*(\S+)", txt, re.M)
            h = host.group(1) if host else ""
            if h.endswith(":") or h in ("", "null", "none", "~"):
                h = ""
            if not h:
                hm = re.search(r"https?://([A-Za-z0-9._-]+)", txt)
                h = hm.group(1) if hm else ""
            title = (m.group(2) if m else fn[:-3]).replace("-", " ")
            out[fid] = {"fid": fid, "title": title, "severity": sev.group(1) if sev else "?",
                        "class": cls.group(1) if cls else "?", "host": h, "status": "open", "value": 0}
    for f in jl(os.path.join(st, "findings.jsonl")):
        fid = f.get("fid") or f.get("id")
        if not fid:
            continue
        base = out.get(fid, {})
        out[fid] = {"fid": fid, "title": f.get("title") or base.get("title") or f.get("class", ""),
                    "severity": f.get("severity") or base.get("severity") or "?",
                    "class": f.get("class") or base.get("class") or "?",
                    "host": f.get("host") or base.get("host") or "", "status": f.get("status", "open"),
                    "value": f.get("value", 0)}
    return list(out.values())


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def inputs_signature(st, vault, target):
    h = hashlib.sha1()
    files = [os.path.join(st, f) for f in ("leads.jsonl", "lead_categories.jsonl", "lead_directions.jsonl",
                                           "findings.jsonl", "thinking.jsonl", "asset_graph.json",
                                           "values.jsonl", "scope.json", "escalations.jsonl", "escalation_queue.jsonl")]
    fdir = os.path.join(vault, "Targets", target, "Findings")
    if os.path.isdir(fdir):
        files += [os.path.join(fdir, x) for x in sorted(os.listdir(fdir)) if x.endswith(".md")]
    files.append(os.path.join(os.path.dirname(os.path.realpath(st)), "recon", "gaps.tsv"))
    tdir_sig = os.path.join(st, "tests")
    if os.path.isdir(tdir_sig):
        for root, dirs, fs in os.walk(tdir_sig):
            dirs[:] = [x for x in dirs if x != "raw" and not x.startswith(".")]
            for fn in fs:
                if fn in ("report.md", "report.json"):  # state/tests/<name>/ report files (allowed naming)
                    files.append(os.path.join(root, fn))
    for f in files:
        try:
            s = os.stat(f)
            h.update(f"{os.path.basename(f)}:{s.st_size}:{int(s.st_mtime)}".encode())
            if s.st_size < 2_000_000:
                h.update(open(f, "rb").read())
        except OSError:
            pass
    return h.hexdigest()


def lock_wait(path, timeout=20):
    fh = open(path, "a+")
    end = time.time() + timeout
    while True:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fh
        except BlockingIOError:
            if time.time() > end:
                fh.close()
                return None
            time.sleep(0.5)


def build(target, base, cap, force=False):
    campaign = os.path.join(os.path.expanduser(base), target)
    st = os.path.join(campaign, "state")
    lp = os.path.join(st, "leads.jsonl")
    if not os.path.isfile(lp):
        print("no leads.jsonl"); return 2
    vault = find_vault(campaign, target)
    bdir = os.path.join(vault, "Brain")
    os.makedirs(bdir, exist_ok=True)
    lk = lock_wait(os.path.join(bdir, ".brain.lock"), timeout=60)
    if lk is None:
        print(f"brain[{target}]: another build holds the lock after 60s")
        return 4
    try:
        sig = inputs_signature(st, vault, target)
        sigf = os.path.join(bdir, ".signature")
        have = open(sigf).read().strip() if os.path.isfile(sigf) else ""
        ok = all(os.path.exists(os.path.join(bdir, f)) for f in ("hub.duckdb", "hub.kuzu", "hub.sqlite"))
        if not force and ok and have == sig:
            print(f"brain[{target}]: unchanged, skipped ({bdir})")
            return 0
        rc = _build_locked(target, st, vault, bdir, lp, cap)
        if rc == 0:
            open(sigf, "w").write(sig)
        return rc
    finally:
        try:
            fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
        except Exception:
            pass


def _build_locked(target, st, vault, bdir, lp, cap):
    leads = jl(lp, cap)
    cats = {r.get("id"): r for r in jl(os.path.join(st, "lead_categories.jsonl"), cap)}
    dirs = {r.get("id"): r for r in jl(os.path.join(st, "lead_directions.jsonl"), cap)}
    findings = collect_findings(st, vault, target)
    thinking = jl(os.path.join(st, "thinking.jsonl"))
    esc_log = jl(os.path.join(st, "escalations.jsonl"))
    esc_by = {}
    for r in esc_log:
        esc_by.setdefault(str(r.get("id")), []).append(r)
    for f in findings:
        rows_f = esc_by.get(f["fid"], [])
        f["end_state"] = "open"
        if rows_f:
            f["attempts"] = len(rows_f)
            f["premises"] = sorted({str(r.get("premise")) for r in rows_f})
            f["last_gate"] = rows_f[-1].get("gate", "")
            f["end_state"] = rows_f[-1].get("end_state") or "open"
            if f["end_state"] == "proven_p1":
                f["total_kill"] = True
                f["severity"] = "Critical"
    asset_graph = {}
    agp = os.path.join(st, "asset_graph.json")
    if os.path.isfile(agp):
        try:
            asset_graph = json.load(open(agp))
        except Exception:
            asset_graph = {}
    gaps = []
    gp = None
    for _cand in (os.path.join(os.path.dirname(os.path.realpath(st)), "recon", "gaps.tsv"),
                  os.path.join(os.path.dirname(st), "recon", "gaps.tsv"),
                  os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(st))), "recon", "gaps.tsv")):
        if os.path.isfile(_cand):
            gp = _cand
            break
    if gp and os.path.isfile(gp):
        _seen_g = set()
        for row in csv.DictReader(open(gp, encoding="utf-8"), delimiter="\t"):
            k = re.sub(r"\s*\[[^\]]*\]", "", row.get("asset", "")).strip().lower()
            k = re.sub(r":\d+$", "", k)
            if k in _seen_g:
                continue
            _seen_g.add(k)
            gaps.append(row)

    seen = set()
    rows = []
    for l in leads:
        i = l.get("id")
        if not i or i in seen:
            continue
        seen.add(i)
        c = cats.get(i, {})
        def _int(v):
            try:
                return int(v)
            except Exception:
                return 0
        def _clean(v, dflt):
            s = str(v or "").replace("\n", " ").replace("\r", " ").strip()
            return s or dflt
        rows.append((str(i), _clean(l.get("value", ""), "(empty)")[:500], _clean(l.get("kind", ""), "asset"),
                     _int(l.get("priority", 0)), _clean(c.get("category", "other"), "other"),
                     _clean((dirs.get(i) or {}).get("direction", c.get("direction", "")), "triage"),
                     _clean(l.get("owner", ""), "unowned")))

    # ---- brain analysis ----
    lenses = {}
    for t in thinking:
        lenses.setdefault(str(t.get("id")), set()).add(t.get("lens", "?"))
    values = {str(r.get("id")): r for r in jl(os.path.join(st, "values.jsonl"))}
    scope = {}
    try:
        scope = json.load(open(os.path.join(st, "scope.json")))
    except Exception:
        pass
    bar = (scope.get("impact_contract") or {}).get("min_value", 15)
    esc = []
    for f in findings:
        tried = lenses.get(f["fid"], set())
        missing = [l for l in ("iterate", "escalate", "chain") if l not in tried]
        v = values.get(f["fid"], {})
        val = v.get("value")
        state_f = f.get("end_state", "open")
        done = state_f == "proven_p1"
        if state_f == "closed_negative":
            continue
        if not done or missing or (val is not None and val < bar):
            att = len(esc_by.get(f["fid"], [])) if esc_by.get(f["fid"]) else 0
            if state_f == "hard_gate":
                note = f"HARD GATE: {f.get('last_gate') or 'named gate'} (reopen when the gate clears)"
            else:
                note = ",".join(missing) if missing else (f"below P1 (severity {f.get('severity')})" if not done else f"value {val} < bar {bar}")
            note += f" | attempts {att}/2 premises {','.join(f.get('premises') or []) or '-'}"
            if f.get("last_gate"):
                note += f" | gate {f.get('last_gate')}"
            esc.append((f["fid"], f["severity"], f["class"], "total-kill pending: " + note))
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
    chains = []
    for i in range(len(findings)):
        for j in range(i + 1, len(findings)):
            a, b = findings[i], findings[j]
            if a.get("host") and a.get("host") == b.get("host"):
                chains.append((a["fid"], b["fid"], a["host"]))
            elif a.get("host") in adj.get(b.get("host", ""), set()) or b.get("host") in adj.get(a.get("host", ""), set()):
                chains.append((a["fid"], b["fid"], a.get("host", "") + "~" + b.get("host", "")))
    for f in findings:
        v = values.get(f["fid"], {})
        if v:
            f["value"] = v.get("value", f.get("value", 0))
            if v.get("reportable") is not None:
                f["reportable"] = v.get("reportable")
    by_cat = {}
    for r in rows:
        by_cat[r[4]] = by_cat.get(r[4], 0) + 1
    tested_classes = {str(f.get("class", "")).lower() for f in findings}
    tested_cats = set()
    import glob as _glob
    _skill_cat = {"idor": "idor", "sqli": "sqli", "ssrf": "ssrf", "xss": "xss", "auth": "auth",
                  "jwt": "auth", "oauth": "auth", "mfa": "auth", "api": "api", "cloud": "cloud",
                  "secrets": "secrets", "file": "file", "upload": "file", "injection": "injection",
                  "ai": "ai", "mcp": "ai", "mobile": "mobile", "graphql": "api", "redirect": "ssrf"}
    tested_hosts = set()
    tested_skills = set()
    for rp in _glob.glob(os.path.join(st, "tests", "*", "results.jsonl")):
        skill = os.path.basename(os.path.dirname(rp))
        tested_skills.add(skill)
        for part in re.split(r"[-_]", skill):
            if part in _skill_cat:
                tested_cats.add(_skill_cat[part])
        for r in jl(rp, 50000):
            c = str(r.get("class") or r.get("category") or "").lower()
            if c:
                tested_cats.add(c)
            h = str(r.get("host") or r.get("url") or "")
            if h:
                m2 = re.search(r"([A-Za-z0-9.-]+\.[A-Za-z]{2,})", h)
                if m2:
                    tested_hosts.add(m2.group(1).lower())
    missed = [("category", c, n, "confirmed" if c.lower() in tested_classes else
               ("tested" if c.lower() in tested_cats else "no test run"))
              for c, n in sorted(by_cat.items(), key=lambda x: -x[1])
              if c in ("auth", "idor", "sqli", "ssrf", "api", "cloud", "injection", "ai", "mobile", "file", "secrets", "other")]
    missed = [(k, s, n, ("triage bucket: rank by host family before testing" if s == "other" else nt)) for k, s, n, nt in missed]
    missed += [("endpoint", g.get("asset", ""), 1, g.get("closure", "")) for g in gaps[:200]]

    # ---- CSVs ----
    td = os.path.join(bdir, ".tmp_csv")
    shutil.rmtree(td, ignore_errors=True)
    os.makedirs(td, exist_ok=True)
    write_csv(os.path.join(td, "leads.csv"), ["id", "value", "kind", "priority", "category", "direction", "owner"], rows)
    uniq_cat = {r[4] for r in rows}
    uniq_dir = {r[5] for r in rows}
    uniq_own = {r[6] for r in rows}
    write_csv(os.path.join(td, "categories.csv"), ["name"], [(c,) for c in uniq_cat])
    write_csv(os.path.join(td, "directions.csv"), ["name"], [(c,) for c in uniq_dir])
    write_csv(os.path.join(td, "owners.csv"), ["name"], [(c,) for c in uniq_own])
    write_csv(os.path.join(td, "rel_cat.csv"), ["from", "to"], [(r[0], r[4]) for r in rows])
    write_csv(os.path.join(td, "rel_dir.csv"), ["from", "to"], [(r[0], r[5]) for r in rows])
    write_csv(os.path.join(td, "rel_owner.csv"), ["from", "to"], [(r[0], r[6]) for r in rows])
    eg = [(str(e.get("from")), str(e.get("to")), str(e.get("rel", ""))) for e in asset_graph.get("edges", [])[:400000]]
    write_csv(os.path.join(td, "edges.csv"), ["src", "dst", "rel"], eg)
    write_csv(os.path.join(td, "findings.csv"), ["fid", "title", "severity", "class", "host", "status", "value"],
              [(f["fid"], f["title"], f["severity"], f["class"], f.get("host", ""), f["status"],
                (lambda v: v if isinstance(v, int) else (int(v) if str(v).strip().isdigit() else 0))(f.get("value", 0) or 0)) for f in findings])
    write_csv(os.path.join(td, "findings5.csv"), ["fid", "title", "severity", "class", "host"],
              [(f["fid"], f["title"], f["severity"], f["class"], f.get("host", "")) for f in findings])
    write_csv(os.path.join(td, "esc.csv"), ["finding", "severity", "class", "missing_lenses"], esc)
    write_csv(os.path.join(td, "blast.csv"), ["finding", "reachable_assets"], blast)
    write_csv(os.path.join(td, "chains.csv"), ["a", "b", "link"], chains)
    write_csv(os.path.join(td, "gaps.csv"), ["asset", "kind", "state", "owner", "closure"],
              [(g.get("asset", ""), g.get("kind", ""), g.get("state", ""), g.get("owner", ""), g.get("closure", "")) for g in gaps[:100000]])
    write_csv(os.path.join(td, "miss.csv"), ["kind", "subject", "count", "note"], missed)
    write_csv(os.path.join(td, "chains_rel.csv"), ["from", "to"], [(a, b) for a, b, _ in chains])

    res = {"leads": len(rows), "findings": len(findings), "nohost": sum(1 for f in findings if not f.get("host")), "esc": len(esc), "blast": len(blast),
           "chains": len(chains), "gaps": len(gaps), "duckdb": 0, "kuzu": 0, "sqlite": 0}

    # ---- DuckDB ----
    dpath = os.path.join(bdir, "hub.duckdb")
    tmp = dpath + ".tmp"
    for f in (tmp, tmp + ".wal"):
        if os.path.exists(f):
            os.remove(f)
    try:
        import duckdb
        con = duckdb.connect(tmp)
        tables = {
            "leads": "id VARCHAR PRIMARY KEY, value VARCHAR, kind VARCHAR, priority BIGINT, category VARCHAR, direction VARCHAR, owner VARCHAR",
            "edges": "src VARCHAR, dst VARCHAR, rel VARCHAR",
            "findings": "fid VARCHAR PRIMARY KEY, title VARCHAR, severity VARCHAR, class VARCHAR, host VARCHAR, status VARCHAR, value BIGINT",
            "escalation_gaps": "finding VARCHAR, severity VARCHAR, class VARCHAR, missing_lenses VARCHAR",
            "blast_radius": "finding VARCHAR, reachable_assets BIGINT",
            "chain_candidates": "a VARCHAR, b VARCHAR, link VARCHAR",
            "coverage_gaps": "asset VARCHAR, kind VARCHAR, state VARCHAR, owner VARCHAR, closure VARCHAR",
            "what_did_i_miss": "kind VARCHAR, subject VARCHAR, count BIGINT, note VARCHAR",
        }
        for tb, cols in tables.items():
            con.execute(f"CREATE TABLE {tb}({cols})")
            p = os.path.join(td, {"leads": "leads", "edges": "edges", "findings": "findings",
                                  "escalation_gaps": "esc", "blast_radius": "blast",
                                  "chain_candidates": "chains", "coverage_gaps": "gaps",
                                  "what_did_i_miss": "miss"}[tb] + ".csv")
            con.execute(f"COPY {tb} FROM '{p}' (HEADER, FORMAT csv)")
        con.execute("CREATE TABLE meta(k VARCHAR PRIMARY KEY, v VARCHAR)")
        con.executemany("INSERT INTO meta VALUES (?,?)", [("target", target), ("vault", vault),
                        ("built_epoch", str(int(time.time()))), ("leads", str(len(rows))), ("findings", str(len(findings)))])
        con.close()
        os.replace(tmp, dpath)
        res["duckdb"] = len(rows)
    except Exception as e:
        print("duckdb warn:", str(e)[:200])

    # ---- SQLite (dashboard) ----
    spath = os.path.join(bdir, "hub.sqlite")
    stmp = spath + ".tmp"
    for f in (stmp, stmp + "-wal", stmp + "-shm"):
        if os.path.exists(f):
            os.remove(f)
    try:
        import sqlite3
        con = sqlite3.connect(stmp)
        con.execute("PRAGMA synchronous=OFF")
        con.execute("PRAGMA journal_mode=MEMORY")
        tbls = {
            "leads": ("id TEXT PRIMARY KEY, value TEXT, kind TEXT, priority INTEGER, category TEXT, direction TEXT, owner TEXT", "leads"),
            "edges": ("src TEXT, dst TEXT, rel TEXT", "edges"),
            "findings": ("fid TEXT PRIMARY KEY, title TEXT, severity TEXT, class TEXT, host TEXT, status TEXT, value INTEGER", "findings"),
            "escalation_gaps": ("finding TEXT, severity TEXT, class TEXT, missing_lenses TEXT", "esc"),
            "blast_radius": ("finding TEXT, reachable_assets INTEGER", "blast"),
            "chain_candidates": ("a TEXT, b TEXT, link TEXT", "chains"),
            "coverage_gaps": ("asset TEXT, kind TEXT, state TEXT, owner TEXT, closure TEXT", "gaps"),
            "what_did_i_miss": ("kind TEXT, subject TEXT, count INTEGER, note TEXT", "miss"),
        }
        for tb, (cols, f) in tbls.items():
            con.execute(f"CREATE TABLE {tb}({cols})")
            with open(os.path.join(td, f + ".csv"), newline="", encoding="utf-8") as fh:
                rd = csv.reader(fh); next(rd, None)
                rows_in = [tuple(x) for x in rd]
            if rows_in:
                con.executemany(f"INSERT INTO {tb} VALUES ({','.join(['?'] * len(rows_in[0]))})", rows_in)
        con.execute("CREATE INDEX ix_leads_cat ON leads(category)")
        con.execute("CREATE INDEX ix_leads_pri ON leads(priority)")
        con.execute("CREATE INDEX ix_find_sev ON findings(severity)")
        con.execute("CREATE VIEW v_category_counts AS SELECT category, count(*) AS n FROM leads GROUP BY category ORDER BY n DESC")
        con.execute("CREATE VIEW v_findings AS SELECT * FROM findings ORDER BY severity")
        con.execute("CREATE VIEW v_miss AS SELECT * FROM what_did_i_miss ORDER BY count DESC")
        con.execute("CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT)")
        con.executemany("INSERT INTO meta VALUES (?,?)", [("target", target), ("vault", vault),
                        ("built_epoch", str(int(time.time()))), ("leads", str(len(rows))), ("findings", str(len(findings)))])
        con.commit(); con.close()
        for f in (spath, spath + "-wal", spath + "-shm"):
            if os.path.exists(f):
                os.remove(f)
        os.replace(stmp, spath)
        res["sqlite"] = len(rows)
    except Exception as e:
        print("sqlite warn:", str(e)[:200])

    # ---- Kuzu ----
    kp = os.path.join(bdir, "hub.kuzu")
    tmpk = f"{kp}.new.{os.getpid()}"

    def _rm_path(path):
        """Kuzu stores the DB as a file or a directory depending on version."""
        try:
            if os.path.isdir(path) and not os.path.islink(path):
                shutil.rmtree(path, ignore_errors=True)
            elif os.path.lexists(path):
                os.remove(path)
        except OSError:
            pass

    _rm_path(tmpk)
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
        for tbl, f in (("Lead", "leads"), ("Category", "categories"), ("Direction", "directions"),
                       ("Owner", "owners"), ("Finding", "findings5"), ("HAS_CATEGORY", "rel_cat"),
                       ("HAS_DIRECTION", "rel_dir"), ("OWNED_BY", "rel_owner"), ("CHAINS_WITH", "chains_rel")):
            p = os.path.join(td, f + ".csv")
            if os.path.getsize(p) > 5:
                con.execute(f"COPY {tbl} FROM '{p}' (HEADER=true)")
        del con
        _rm_path(kp)
        os.replace(tmpk, kp)
        res["kuzu"] = len(rows)
    except Exception as e:
        print("kuzu warn:", str(e)[:200])

    for src, dst in ((dpath, os.path.join(st, "hub.duckdb")), (kp, os.path.join(st, "hub.kuzu")),
                     (spath, os.path.join(st, "hub.sqlite"))):
        if os.path.islink(dst):
            os.remove(dst)
        elif os.path.exists(dst):
            os.replace(dst, f"{dst}.bak-{int(time.time())}")
        try:
            os.symlink(src, dst)
        except Exception:
            pass
    shutil.rmtree(td, ignore_errors=True)

    render_notes(bdir, target, findings, esc, blast, chains, gaps, missed)
    build_top(st, bdir, target, findings, esc, chains, gaps, blast, missed)
    render_health(bdir, target, res, inputs_signature(st, vault, target))
    write_brief(st, target, findings, esc, chains, missed, gaps, blast)
    if res["gaps"] == 0 and gp:
        print(f"brain[{target}] WARNING: gaps file present but 0 parsed ({gp})")
    expected = res["leads"]
    if expected and res["kuzu"] == 0:
        print(f"brain[{target}] WARNING: kuzu=0 (graph empty) - check leads category/direction fields")
    print(f"brain[{target}] -> {bdir}: leads={res['leads']} findings={res['findings']} "
          f"esc_gaps={res['esc']} blast={res['blast']} chains={res['chains']} coverage={res['gaps']} "
          f"duckdb={res['duckdb']} kuzu={res['kuzu']} sqlite={res['sqlite']}")
    return 0 if (res["kuzu"] or not expected) else 3


SEV = {"critical": 100, "high": 80, "medium": 45, "low": 20, "info": 5}


def build_top(st, bdir, target, findings, esc, chains, gaps, blast, missed):
    items = []
    esc_ids = {a for a, _, _, _ in esc}
    for f in findings:
        sev = str(f.get("severity", "")).lower()
        state_f = f.get("end_state", "open")
        done = state_f == "proven_p1"
        parked = state_f in ("closed_negative", "hard_gate")
        # doctrine: anything not proven Critical/P1 outranks everything else
        # hard_gate is parked for reporting but still needs the operator -> keep it prominent
        blocked = parked and state_f == "hard_gate"
        score = 30 if done else (70 if blocked else (20 if parked else 95))
        if not done:
            score += SEV.get(sev, 40) // 5
        if f["fid"] in esc_ids:
            score += 10
        if not f.get("host"):
            score += 5
        try:
            val = int(f.get("value", 0) or 0)
        except (TypeError, ValueError):
            val = 0
        if val and val < 15:
            score += 10
        why = f"host={f.get('host','') or '-'} value={val or 'unscored'}"
        if parked:
            why += f" | {state_f}" + (f" gate {f.get('last_gate')}" if f.get("last_gate") else "")
            if blocked:
                why += " | OPERATOR ACTION"
        why += (f" | TOTAL-KILL PENDING (attempts {f.get('attempts', 0)}/2" +
                (f", gate {f.get('last_gate')}" if f.get("last_gate") else "") + ")") if not done else " | total-kill proven"
        items.append({"kind": "finding", "score": score,
                      "title": f"{f['fid']} [{f.get('severity')}/{f.get('class')}] {f.get('title','')}",
                      "why": why,
                      "next": "escalation-on-landing -> total-kill -> chain-hunt" if not done else "report (Critical/High only)"})
    for a, sev, cls, why in esc:
        items.append({"kind": "escalation_gap", "score": 55,
                      "title": f"{a} unfinished: {why}", "why": f"{sev}/{cls}", "next": "escalation-on-landing"})
    for a, b, link in chains[:20]:
        items.append({"kind": "chain", "score": 40, "title": f"chain {a} + {b}", "why": link, "next": "chain-hunt"})
    for k, s, n, note in sorted(missed, key=lambda x: -x[2]):
        if note == "no test run" and k == "category":
            items.append({"kind": "coverage", "score": 25 + min(int(n) // 2000, 15),
                          "title": f"{s} untested ({n} leads)", "why": "no test run", "next": "launch category batch"})
    # urgent leads (category-level urgency from lead_categorizer)
    try:
        urg_rows = []
        for ln in open(os.path.join(st, "lead_categories.jsonl"), encoding="utf-8", errors="replace"):
            if '"urgent": true' in ln:
                try:
                    r = json.loads(ln)
                except Exception:
                    continue
                urg_rows.append(r)
                if len(urg_rows) >= 2000:
                    break
        _su = {}
        for r in urg_rows:
            k = re.sub(r"\s*\[[^\]]*\]", "", str(r.get("value", ""))).strip().lower()
            k = re.sub(r":\d+$", "", k).split("/")[0]
            if k not in _su or (r.get("urgency") or 0) > (_su[k].get("urgency") or 0):
                _su[k] = r
        urg_rows = sorted(_su.values(), key=lambda r: (-(r.get("urgency") or 0), -(r.get("priority") or 0)))
        for r in urg_rows[:10]:
            items.append({"kind": "urgent_lead", "score": 30 + int((r.get("urgency") or 0) / 4),
                          "title": f"URGENT [{r.get('category')}] {str(r.get('value',''))[:70]}",
                          "why": r.get("urgent_why", ""), "next": "open before class buckets"})
    except Exception:
        pass
    risk = ""
    items.sort(key=lambda x: -x["score"])
    top = {"target": target, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "risk": risk, "items": items[:25]}
    os.makedirs(st, exist_ok=True)
    json.dump(top, open(os.path.join(st, "top_issues.json"), "w"), indent=2)
    lines = ["---", f"target: {target}", "type: brain", "section: TOP", "tags: [brain, top, priority]", "---", "",
             f"# TOP - what matters now ({target})", "",
             f"Brain for [[Targets/{target}/Overview|Overview]] | [[Brain/Brain Index|Index]]", ""]
    if risk:
        lines += [f"> **BIGGEST RISK:** {risk}", ""]
    if items:
        lines += ["## URGENT ACTIONS (do these first)", ""]
        for i, it in enumerate(items[:3], 1):
            cmd = "escalation-on-landing"
            if it["kind"] == "finding":
                cmd = f"escalation_log.py --target {target} --finding {it['title'].split()[0]} --premise <p> --test \"...\" --result <r>"
            lines.append(f"{i}. {it['title']}  ")
            lines.append(f"   run: `{cmd}`")
        lines.append("")
    num = {"finding": "FINDING", "escalation_gap": "ESCALATE", "chain": "CHAIN", "coverage": "COVERAGE", "urgent_lead": "URGENT"}
    for i, it in enumerate(items[:25], 1):
        lines.append(f"{i}. {num.get(it['kind'],'')} [score {it['score']}] **{it['title']}**  ")
        lines.append(f"   {it['why']} -> `{it['next']}`")
    open(os.path.join(bdir, "TOP.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return top


def render_health(bdir, target, res, sig):
    ok = all(os.path.exists(os.path.join(bdir, f)) for f in ("hub.duckdb", "hub.kuzu", "hub.sqlite"))
    lines = ["---", f"target: {target}", "type: brain", "section: Health", "tags: [brain, health]", "---", "",
             f"# Brain health ({'OK' if ok else 'DEGRADED'})", "",
             f"| backend | rows |", "|---|---|",
             f"| duckdb | {res.get('duckdb')} |", f"| kuzu | {res.get('kuzu')} |", f"| sqlite | {res.get('sqlite')} |",
             f"| findings | {res.get('findings')} |", f"| findings without host | {res.get('nohost', 0)} |", f"| escalation gaps | {res.get('esc')} |",
             f"| chains | {res.get('chains')} |", f"| coverage gaps | {res.get('gaps')} |", "",
             f"signature: `{sig[:16]}`", "", f"Built: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}", ""]
    open(os.path.join(bdir, "Health.md"), "w", encoding="utf-8").write("\n".join(lines))


def write_brief(st, target, findings, esc, chains, missed, gaps, blast):
    brief = {
        "target": target,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "doctrine": "No finding closes below Critical/P1 unless 2 different-premise loops + named hard gate (total-kill). Medium/Low are unfinished, not reportable.",
        "escalate": [{"finding": a, "severity": b, "class": c, "why": d} for a, b, c, d in esc][:50],
        "chains": [{"a": a, "b": b, "link": l} for a, b, l in chains][:50],
        "miss": [{"kind": k, "subject": s, "count": n, "note": note} for k, s, n, note in
                 sorted(missed, key=lambda x: -x[2]) if note == "no test run"][:50],
        "coverage_sample": [g.get("asset", "") for g in gaps[:50]],
        "blast": [{"finding": a, "reachable": n} for a, n in sorted(blast, key=lambda x: -x[1])][:20],
    }
    os.makedirs(st, exist_ok=True)
    json.dump(brief, open(os.path.join(st, "brain_brief.json"), "w"), indent=2)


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
    _tdir = os.path.join(os.path.dirname(bdir), "Targets", target, "Tests")
    _tlines = []
    if os.path.isdir(_tdir):
        for _fn in sorted(os.listdir(_tdir)):
            if not _fn.endswith(".md") or _fn == "Tests Index.md":
                continue
            try:
                _txt = open(os.path.join(_tdir, _fn), encoding="utf-8", errors="replace").read(800)
            except OSError:
                continue
            _m = re.search(r"(?im)^verdict:\s*(.+)$", _txt)
            _v = re.sub(r"\s+", " ", _m.group(1)).strip()[:140] if _m else ""
            _tlines.append(f"- [[Targets/{target}/Tests/{_fn[:-3]}|{_fn[:-3]}]] {_v}")
    w("Tests", "Subagent test notes", _tlines or ["none recorded"])
    w("Dashboard", "Dashboard (SQLite)", [
        "Open `<vault>/Brain/hub.sqlite` in any SQLite dashboard (Metabase, Grafana SQLite plugin, DB Browser, Datasette).",
        "", "Views:", "- `v_category_counts` (category, n)", "- `v_findings` (severity ordered)",
        "- `v_miss` (what-did-i-miss, count desc)", "",
        "Quick SQL:", "```sql", "SELECT * FROM v_category_counts;", "SELECT * FROM v_findings;",
        "SELECT * FROM v_miss LIMIT 20;", "SELECT severity,count(*) FROM findings GROUP BY 1;", "```"])
    _brain_links = ["- [[Brain/Dashboard|Dashboard (SQLite)]]", "- [[Brain/Findings|Findings]]", "- [[Brain/Escalation Gaps|Escalation gaps]]",
                    "- [[Brain/Blast Radius|Blast radius]]", "- [[Brain/Chain Candidates|Chain candidates]]",
                    "- [[Brain/Coverage Gaps|Coverage gaps]]", "- [[Brain/What Did I Miss|What did I miss]]", "- [[Brain/Tests|Tests]]",
                    "- [[Brain/Health|Health]]"]
    if os.path.exists(os.path.join(bdir, "SubQ Council.md")):
        _brain_links.append("- [[Brain/SubQ Council|SubQ Council]]")
    w("Brain Index", "Brain index", _brain_links)


def _db(target, base, name):
    campaign = os.path.join(os.path.expanduser(base), target)
    return os.path.join(find_vault(campaign, target), "Brain", name)


def _connect(path, factory):
    end = time.time() + 15
    while True:
        try:
            return factory(path)
        except Exception:
            if time.time() > end:
                raise
            time.sleep(0.5)


def stats(target, base):
    p = _db(target, base, "hub.duckdb")
    if not os.path.isfile(p):
        print("no brain db; run build first"); return 2
    import duckdb
    con = _connect(p, lambda x: duckdb.connect(x, read_only=True))
    for tb in ("leads", "edges", "findings", "escalation_gaps", "blast_radius", "chain_candidates", "coverage_gaps", "what_did_i_miss"):
        print(tb, con.execute(f"SELECT count(*) FROM {tb}").fetchone()[0])
    for c, n in con.execute("SELECT category,count(*) FROM leads GROUP BY 1 ORDER BY 2 DESC").fetchall():
        print(f"  {c:12s} {n}")
    con.close()
    try:
        import sqlite3
        sc = sqlite3.connect(_db(target, base, "hub.sqlite"))
        print("sqlite rows:", {tb: sc.execute(f"SELECT count(*) FROM {tb}").fetchone()[0]
              for tb in ("leads", "findings", "escalation_gaps", "blast_radius", "chain_candidates", "coverage_gaps", "what_did_i_miss")})
        sc.close()
    except Exception as e:
        print("sqlite warn:", str(e)[:120])
    try:
        import kuzu
        kc = _connect(_db(target, base, "hub.kuzu"), lambda x: kuzu.Connection(kuzu.Database(x, read_only=True)))
        print("kuzu leads:", kc.execute("MATCH (l:Lead) RETURN count(l)").get_next()[0],
              "| findings:", kc.execute("MATCH (f:Finding) RETURN count(f)").get_next()[0])
    except Exception as e:
        print("kuzu warn:", str(e)[:120])
    return 0


def sql(target, base, q):
    import duckdb
    con = _connect(_db(target, base, "hub.duckdb"), lambda x: duckdb.connect(x, read_only=True))
    for row in con.execute(q).fetchall():
        print("\t".join("" if v is None else str(v) for v in row))
    return 0


def top(target, base):
    p = os.path.join(os.path.join(os.path.expanduser(base), target), "state", "top_issues.json")
    if not os.path.isfile(p):
        print("no top_issues.json; run build first"); return 2
    d = json.load(open(p))
    if d.get("risk"):
        print("BIGGEST RISK:", d["risk"])
    for i, it in enumerate(d.get("items", [])[:25], 1):
        print(f"{i}. [{it['score']}] {it['title']}  ({it['why']}) -> {it['next']}")
    return 0


def sq(target, base, q):
    import sqlite3
    con = _connect(_db(target, base, "hub.sqlite"), lambda x: sqlite3.connect(f"file:{x}?mode=ro", uri=True))
    for row in con.execute(q).fetchall():
        print("\t".join("" if v is None else str(v) for v in row))
    return 0


def cypher(target, base, q):
    import kuzu
    con = _connect(_db(target, base, "hub.kuzu"), lambda x: kuzu.Connection(kuzu.Database(x, read_only=True)))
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
    ap.add_argument("--sq", default=None, help="SQLite (dashboard) query")
    ap.add_argument("--top", action="store_true", help="print the priority queue")
    ap.add_argument("--force", action="store_true", help="rebuild even if inputs unchanged")
    a = ap.parse_args()
    if a.stats:
        return stats(a.target, a.base)
    if a.sql:
        return sql(a.target, a.base, a.sql)
    if a.cypher:
        return cypher(a.target, a.base, a.cypher)
    if a.top:
        return top(a.target, a.base)
    if a.sq:
        return sq(a.target, a.base, a.sq)
    return build(a.target, a.base, a.max, force=a.force)


if __name__ == "__main__":
    sys.exit(main())
