#!/usr/bin/env python3
"""hub_leads.py - aggregate every lead into one Leads Hub, and drive the 5-round loop.

Reads everything a campaign produces (recon assets + rank + triggers, specs + gaps,
tech + favicon clusters, app urls + deeplinks, tests, findings, audit followups,
vault graph gaps, frontier) and folds it into:
  - state/leads.jsonl        one row per deduped lead {id,kind,value,owner,priority,source,ts}
  - <vault>/Targets/<t>/Leads Hub.md   the readable hub that links Work Hub + target
  - state/hub_digest.json    counts by kind/owner, top C1

It also owns the round counter (state/rounds.json) and the every-5-rounds trigger:
`--round-bump` increments, `--auto` rebuilds the hub when rounds % 5 == 0 (or --force).

    python3 hub_leads.py --target acme --force
    python3 hub_leads.py --target acme --round-bump
    python3 hub_leads.py --auto
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
import skill_sync as ss  # discover(), signature()

PRI = {"c1-surface": 100, "finding": 95, "panel": 80, "deeplink": 75, "app-url": 70,
       "spec": 65, "spec-gap": 55, "favicon-cluster": 50, "surface": 45,
       "re-entry": 45, "frontier": 40, "followup": 60, "intent": 50,
       "graph-gap": 55, "auth-wall": 70, "map-conflict": 58, "verdict": 62}


def read_lines(p):
    if not os.path.isfile(p):
        return []
    return [l.rstrip("\n") for l in open(p, encoding="utf-8", errors="replace") if l.strip()]


def read_jsonl(p):
    rows = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def slug(s):
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", str(s))[:80] or "lead"


def unique_id(raw, value, used):
    base = slug(raw)
    if base not in used or used[base] == value:
        used[base] = value
        return base
    import hashlib
    h = hashlib.sha1(str(value).encode()).hexdigest()[:8]
    cand = f"{base[:71]}-{h}"
    n = 1
    while cand in used and used[cand] != value:
        cand = f"{base[:68]}-{h}-{n}"; n += 1
    used[cand] = value
    return cand


_REPO_SKILLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")
_SKILLS = {x for x in os.listdir(_REPO_SKILLS) if os.path.isfile(os.path.join(_REPO_SKILLS, x, "SKILL.md"))}
_BAD_OWNERS = set()
_USED_IDS = {}


def _read_report_json(p):
    """Read a subagent report.json. Some are JSONL or concatenated objects, so
    fall back to raw_decode and take the first parseable object."""
    if not os.path.isfile(p):
        return None
    try:
        txt = open(p, encoding="utf-8", errors="replace").read().strip()
    except OSError:
        return None
    if not txt:
        return None
    try:
        d = json.loads(txt)
        if isinstance(d, dict):
            return d
    except Exception:
        pass
    dec = json.JSONDecoder()
    i = 0
    while i < len(txt):
        try:
            d, j = dec.raw_decode(txt, i)
            if isinstance(d, dict):
                return d
            i = j
        except Exception:
            i += 1
    return None


def _p1_truthy(p1):
    """p1 may be a bool OR a string like "NO"/"yes" - "NO" is truthy in Python,
    so never test it directly."""
    if isinstance(p1, bool):
        return p1
    return str(p1).strip().lower() in ("yes", "true", "1", "p1")


def _verdict_text(rep):
    v = rep.get("verdict")
    p1 = rep.get("p1")
    gate = rep.get("gate")
    if isinstance(v, dict):
        gate = gate or v.get("gate")
        if p1 is None:
            p1 = v.get("p1")
        v = v.get("summary") or v.get("verdict") or v.get("text") or ""
        if not v and p1 is not None:
            v = "P1 " + ("YES" if _p1_truthy(p1) else "NO")
    v = str(v or "").strip()
    if not v:
        if rep.get("total_kill") is True:
            v = "P1 YES"
        elif p1 is not None:
            v = "P1 " + ("YES" if _p1_truthy(p1) else "NO")
    if isinstance(gate, (list, tuple)):
        gate = ", ".join(str(x) for x in gate if x)
    gs = str(gate or "").strip()
    out = " - ".join(x for x in (v, ("gate: " + gs) if gs else "") if x)
    return out[:240]


def build_leads(d):
    leads = {}

    def add(kind, value, owner, source, priority=None):
        value = str(value).strip()
        if not value:
            return
        key = f"{kind}|{value}"
        if key in leads:
            return
        owner = owner or "campaign-autopilot"
        if owner not in _SKILLS:
            _BAD_OWNERS.add(owner)
            owner = "route-skills"
        leads[key] = {"id": unique_id(f"{kind}-{value}", value, _USED_IDS), "kind": kind, "value": value,
                      "owner": owner,
                      "priority": priority if priority is not None else PRI.get(kind, 40),
                      "source": source, "status": "open",
                      "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}

    # C1 ranked surfaces
    rk = os.path.join(d, "state", "recon", "rank.tsv")
    for line in read_lines(rk)[1:]:
        parts = line.split("\t")
        if len(parts) >= 3:
            score = int(parts[0]) if parts[0].isdigit() else 0
            add("c1-surface", parts[2], "total-kill", "rank.tsv", max(score, 30))
    # recon assets (next_skill)
    for r in read_jsonl(os.path.join(d, "state", "recon", "assets.jsonl")):
        add("surface", r.get("surface"), r.get("next_skill"), "assets.jsonl")
    # re-entry triggers
    for r in read_jsonl(os.path.join(d, "state", "recon", "triggers.jsonl")):
        add("re-entry", r.get("value"), r.get("owner"), "triggers.jsonl")
    # rotation leads (deduped by recon_rotate.ingest; multi-model consensus kept)
    for r in read_jsonl(os.path.join(d, "state", "rot_leads.jsonl")):
        add("rot-lead", r.get("value"), (r.get("next_skills") or ["route-skills"])[0],
            "rot_leads.jsonl", 35 + 5 * min(len(r.get("models") or []), 8))
    # frontier
    for r in read_jsonl(os.path.join(d, "state", "frontier.jsonl")):
        add("frontier", r.get("host"), "host-coverage", "frontier.jsonl")
    # specs
    for u in read_lines(os.path.join(d, "urls", "specs.txt")):
        add("spec", u, "api-spec-recon", "urls/specs.txt")
    gaps = os.path.join(d, "state", "specs", "gaps.md")
    if os.path.isfile(gaps):
        for line in read_lines(gaps):
            if line.startswith("- ") and "zero HTTP 200" not in line:
                add("spec-gap", line[2:], "api-spec-recon", "specs/gaps.md")
    # visual / tech
    for fav in read_lines(os.path.join(d, "state", "favicon_dupes.txt")):
        add("favicon-cluster", fav, "visual-tech-recon", "favicon_dupes.txt")
    for r in read_jsonl(os.path.join(d, "state", "panels.jsonl")):
        add("panel", r.get("host") or r.get("url"), "hunt-auth-bypass", "panels.jsonl")
    # mobile
    apps_dir = os.path.join(d, "state", "apps")
    if os.path.isdir(apps_dir):
        for app in os.listdir(apps_dir):
            ap = os.path.join(apps_dir, app)
            for u in read_lines(os.path.join(ap, "urls.txt"))[:300]:
                add("app-url", u, "url-js-harvest", f"apps/{app}/urls.txt")
            for dl in read_lines(os.path.join(ap, "deeplinks_schemes.txt")):
                add("deeplink", dl, "hunt-oauth", f"apps/{app}/deeplinks")
    # tests: results rows + worker verdicts (state/tests/**/report.json). Every
    # subagent report becomes a deduped verdict lead so a landing reaches the hub.
    tdir = os.path.join(d, "state", "tests")
    if os.path.isdir(tdir):
        for root, dirs, files in os.walk(tdir):
            dirs[:] = sorted(x for x in dirs if x != "raw" and not x.startswith("."))
            rel = os.path.relpath(root, tdir).replace(os.sep, "/")
            if "results.jsonl" in files:
                for r in read_jsonl(os.path.join(root, "results.jsonl")):
                    if isinstance(r, dict):
                        add("intent", r.get("surface") or r.get("host") or r.get("url"),
                            r.get("next_skill"), f"tests/{rel}/results.jsonl")
            if "report.json" in files:
                rep = _read_report_json(os.path.join(root, "report.json"))
                if rep:
                    fid = rep.get("finding") or rep.get("fid") or ""
                    if isinstance(fid, (list, tuple)):
                        fid = ",".join(str(x) for x in fid)
                    vtxt = _verdict_text(rep)
                    owner = rep.get("next_skill") or rep.get("owner") or "escalation-on-landing"
                    if not isinstance(owner, str):
                        owner = "escalation-on-landing"
                    value = rel + (f" [{fid}]" if fid else "") + (f": {vtxt}" if vtxt else "")
                    add("verdict", value, owner, f"tests/{rel}/report.json")
    for r in read_jsonl(os.path.join(d, "state", "findings.jsonl")):
        add("finding", f"{r.get('id')} {r.get('title') or r.get('class')}", "escalation-on-landing", "findings.jsonl")
    for r in read_jsonl(os.path.join(d, "audit", "followups.jsonl")):
        add("followup", r.get("text") or r.get("id"), r.get("owner") or "what-did-imiss", "audit/followups")
    for c in read_jsonl(os.path.join(d, "state", "lead_conflicts.jsonl")):
        add("map-conflict", c.get("id"), "hub-lead-nodes", "lead_conflicts.jsonl")
    for r in read_jsonl(os.path.join(d, "state", "loop.jsonl")):
        if str(r.get("status", "")).lower() in ("open", "", "lead", "pending"):
            add("intent", r.get("surface") or r.get("host"), r.get("next_skill"), "loop.jsonl")

    return sorted(leads.values(), key=lambda x: (-x["priority"], x["kind"], x["value"]))


def _host(value):
    v = str(value)
    m = re.search(r"([a-z0-9-]+\.)+[a-z]{2,}", v.lower())
    return m.group(0) if m else ""


def map_graph(d, target, vault, leads, want_html=False):
    """Map leads onto the graph: lead->owner, lead->asset(host), lead->target,
    cluster with louvain, write json/graphml(/html) + vault lead notes."""
    top = leads[:800]
    nodes, edges = {}, []
    nodes[f"t:{target}"] = {"id": f"t:{target}", "kind": "target", "label": target}

    def add_node(nid, kind, label, pri=0):
        if nid not in nodes:
            nodes[nid] = {"id": nid, "kind": kind, "label": label, "priority": pri}

    for l in top:
        nid = f"lead:{l['id']}"
        add_node(nid, "lead", l["value"], l["priority"])
        own = f"owner:{l['owner']}"
        add_node(own, "owner", l["owner"])
        edges.append({"from": nid, "to": own, "rel": "owned_by"})
        h = _host(l["value"])
        if h:
            hid = f"asset:{h}"
            add_node(hid, "asset", h)
            edges.append({"from": nid, "to": hid, "rel": "on_asset"})
        edges.append({"from": nid, "to": f"t:{target}", "rel": "in_target"})

    # cluster (louvain) on an undirected copy
    clusters = {}
    try:
        import networkx as nx
        import community as community_louvain
        g = nx.Graph()
        for nid in nodes:
            g.add_node(nid)
        for e in edges:
            g.add_edge(e["from"], e["to"])
        part = community_louvain.best_partition(g)
        clusters = {nid: c for nid, c in part.items() if nid.startswith("lead:")}
        for l in top:
            nodes[f"lead:{l['id']}"]["cluster"] = clusters.get(f"lead:{l['id']}", 0)
        try:
            gml = nx.DiGraph()
            for e in edges:
                gml.add_edge(e["from"], e["to"], rel=e["rel"])
            nx.write_graphml(gml, os.path.join(d, "state", "lead_graph.graphml"))
        except Exception:
            pass
    except Exception:
        pass
    json.dump({"nodes": list(nodes.values()), "edges": edges},
              open(os.path.join(d, "state", "lead_graph.json"), "w"), indent=2)
    json.dump({"target": target, "clusters": clusters},
              open(os.path.join(d, "state", "lead_clusters.json"), "w"), indent=2)
    if want_html:
        try:
            from pyvis.network import Network
            net = Network(height="900px", width="100%", directed=True, notebook=False)
            for n in nodes.values():
                col = {"lead": "#e74c3c", "owner": "#7f8c8d", "asset": "#2e6da4", "target": "#d4ac0d"}.get(n["kind"], "#95a5a6")
                net.add_node(n["id"], label=(n["label"] or "")[:40], color=col, title=n["kind"])
            for e in edges:
                net.add_edge(e["from"], e["to"], title=e["rel"])
            net.write_html(os.path.join(d, "state", "lead_graph.html"), notebook=False)
        except Exception:
            pass
    # vault lead notes for the top 300 so the Obsidian graph shows them as nodes
    ldir = os.path.join(vault, "Targets", target, "Leads")
    os.makedirs(ldir, exist_ok=True)
    cat = {}
    _cp = os.path.join(d, "state", "lead_categories.jsonl")
    if os.path.isfile(_cp):
        for _ln in open(_cp, encoding="utf-8", errors="replace"):
            try:
                _r = json.loads(_ln); cat[_r["id"]] = _r
            except Exception:
                pass
    for l in (view[:300] if 'view' in dir() else top[:300]):
        _c = cat.get(l["id"], {})
        body = ["---", f"target: {target}", "type: lead", f"kind: {l['kind']}",
                f"owner: {l['owner']}", f"priority: {l['priority']}",
                f"category: {_c.get('category', 'other')}", f"marker: cat/{_c.get('category', 'other')}",
                f"direction: {_c.get('direction', '')}",
                f"cluster: {clusters.get('lead:'+l['id'], 0)}", "tags: [lead, type/lead]", "---", "",
                f"# {l['kind']}: {l['value']}", "",
                f"Target: [[Targets/{target}/Overview|Overview]] | [[Work Hub]] | [[Targets/{target}/Leads Categories|Categories]]",
                f"Owner: `{l['owner']}` | priority {l['priority']} | source `{l['source']}`", "",
                f"Category: `cat/{_c.get('category', 'other')}`  ", f"Direction: {_c.get('direction', 'triage')}", "",
                "Status: open"]
        open(os.path.join(ldir, l["id"] + ".md"), "w", encoding="utf-8").write("\n".join(body) + "\n")
    idx = ["---", f"target: {target}", "type: index", "tags: [lead, index]", "---", "",
           f"# {target} leads", "", f"Target: [[Targets/{target}/Overview|Overview]] | [[Work Hub]]", "",
           f"Clusters: {len(set(clusters.values()))} | top leads:"]
    for l in (view[:300] if 'view' in dir() else top[:300]):
        idx.append(f"- [[Targets/{target}/Leads/{l['id']}|{l['kind']}: {l['value']}]] -> {l['owner']}")
    open(os.path.join(ldir, "Leads Index.md"), "w", encoding="utf-8").write("\n".join(idx) + "\n")
    return len(set(clusters.values())), len(nodes), len(edges)


def write_hub(campaign, target, vault, leads, want_html=False):
    os.makedirs(os.path.join(campaign, "state"), exist_ok=True)
    _u, _s = [], set()
    for _l in leads:
        if _l["id"] in _s:
            continue
        _s.add(_l["id"]); _u.append(_l)
    leads = _u
    _tmp = os.path.join(campaign, "state", "leads.jsonl.tmp")
    with open(_tmp, "w", encoding="utf-8") as fh:
        for l in leads:
            fh.write(json.dumps(l, sort_keys=True) + "\n")
    os.replace(_tmp, os.path.join(campaign, "state", "leads.jsonl"))
    if _BAD_OWNERS:
        print(f"  owner remap: {len(_BAD_OWNERS)} unknown owner(s) -> route-skills: {', '.join(sorted(_BAD_OWNERS)[:8])}")
    by_kind, by_owner = {}, {}
    for l in leads:
        by_kind[l["kind"]] = by_kind.get(l["kind"], 0) + 1
        by_owner[l["owner"]] = by_owner.get(l["owner"], 0) + 1
    try:
        import hub_filter
        filtered = hub_filter.select(leads)
        if filtered and len(filtered) < len(leads):
            print("  " + hub_filter.stats(len(leads), len(filtered)))
        view = filtered
    except Exception:
        view = leads
    ncl, nnodes, nedges = map_graph(campaign, target, vault, view, want_html)
    digest = {"target": target, "total": len(view), "raw_total": len(leads), "by_kind": by_kind,
              "by_owner": by_owner, "clusters": ncl, "graph_nodes": nnodes,
              "graph_edges": nedges, "top": leads[:40],
              "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    json.dump(digest, open(os.path.join(campaign, "state", "hub_digest.json"), "w"), indent=2)
    tdir = os.path.join(vault, "Targets", target)
    os.makedirs(tdir, exist_ok=True)
    lines = ["---", f"target: {target}", "type: index", "tags: [leads, hub, moc]", "---", "",
             f"# {target} Leads Hub", "",
             f"Target: [[Targets/{target}/Overview|Overview]] | [[Work Hub]] | [[Targets/{target}/Leads/Leads Index|Leads Index]]", "",
             f"Total leads: **{len(leads)}** in **{ncl}** clusters (graph: {nnodes} nodes / {nedges} edges).", "",
             "## By kind", ""]
    for k, c in sorted(by_kind.items(), key=lambda x: -x[1]):
        lines.append(f"- {k}: {c}")
    lines += ["", "## Top leads (map: [[Targets/%s/Leads/Leads Index|full index]])" % target, ""]
    for l in leads[:300]:
        lines.append(f"- [{l['priority']}] [[Targets/{target}/Leads/{l['id']}|{l['kind']}: {l['value']}]] -> {l['owner']}")
    for l in leads[300:600]:
        lines.append(f"- [{l['priority']}] {l['kind']}: `{l['value']}` -> {l['owner']}")
    open(os.path.join(tdir, "Leads Hub.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return digest


def rounds_path(d):
    return os.path.join(d, "state", "rounds.json")


def get_rounds(d):
    try:
        return int(json.load(open(rounds_path(d))).get("rounds", 0))
    except Exception:
        return 0


def bump_rounds(d):
    n = get_rounds(d) + 1
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    json.dump({"rounds": n}, open(rounds_path(d), "w"))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--vault")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--round-bump", action="store_true")
    ap.add_argument("--graph", action="store_true", help="also write the interactive pyvis HTML graph")
    ap.add_argument("--every", type=int, default=5)
    a = ap.parse_args()

    camps = ss.discover()
    _explicit = a.target and os.path.isdir(os.path.join(os.path.expanduser(a.base), a.target, "state"))
    if _explicit:
        _d = os.path.join(os.path.expanduser(a.base), a.target)
        _disc = camps.get(a.target, {})
        _v = _disc.get("vault") or ""
        if not (_v and os.path.realpath(_v).startswith(os.path.dirname(os.path.realpath(_d)) + os.sep)):
            _cands = [os.path.join(os.path.dirname(os.path.realpath(_d)), "03_vaults", a.target + "_obsidian_vault"),
                      os.path.join(os.path.realpath(_d), "03_vaults", a.target + "_obsidian_vault"),
                      os.path.join(os.path.realpath(_d), a.target + "_obsidian_vault")]
            _v = next((c for c in _cands if os.path.isdir(c)), _v)
        camps = {a.target: {"campaign": _d, "base": os.path.expanduser(a.base), "target": a.target,
                            "vault": _v or os.path.join(os.path.realpath(_d), a.target + "_obsidian_vault")}}
    elif a.target and a.target in camps:
        camps = {a.target: camps[a.target]}
    elif a.target:
        # build a campaign entry from base/target + vault guess
        d = os.path.join(os.path.expanduser(a.base), a.target)
        if a.vault:
            vault = os.path.expanduser(a.vault)
        else:
            _real = os.path.realpath(d); _proj = os.path.dirname(_real)
            _canon = os.path.join(_proj, "03_vaults", a.target + "_obsidian_vault")
            vault = _canon if os.path.isdir(_canon) else d + f"/{a.target}_obsidian_vault"
        camps = {a.target: {"campaign": d, "base": os.path.expanduser(a.base), "target": a.target, "vault": vault}}

    total = 0
    for t, c in camps.items():
        d = c["campaign"]
        if a.round_bump:
            n = bump_rounds(d)
            print(f"{t}: round {n}")
            continue
        due = a.force or (get_rounds(d) % a.every == 0)
        if a.auto and not due:
            continue
        leads = build_leads(d)
        dig = write_hub(d, t, c["vault"], leads, a.graph)
        total += len(leads)
        print(f"{t}: {len(leads)} leads ({', '.join(f'{k}:{v}' for k,v in sorted(dig['by_kind'].items()))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
