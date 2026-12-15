#!/usr/bin/env python3
"""asset_graph.py - the asset half of the dual graph (what exists).

Pairs with intent_plan.py (the exploration half: what we are trying to prove).
Builds the asset graph from recon artifacts, ties findings to the assets they
touch (anchors), and - since the engine-hub audit - also emits the three things
the planner/frontier/vault need:

  state/asset_graph.json     nodes + anchors + edges (root->host->service->endpoint,
                             host->tech, host->auth_surface, host->data_class)
  state/recon/assets.jsonl   engine contract rows (id,stage,surface,result,
                             confidence,next_skill,next_test,success,ts)
  state/recon/rank.tsv       C1-priority ranking (host, c1_class, reason, score)
  state/recon/triggers.jsonl re-entry events (new hosts vs previous run)

The contract rows make plan_next.py able to dispatch from recon (it otherwise
has no producer for state/recon/assets.jsonl). The rank rows let the campaign
chase C1 (CVSS 9.0+) surfagce first instead of a flat host list. The triggers
let watchdog/campaign_loop reopen recon on genuinely new surface.

Usage:
  python3 scripts/asset_graph.py --target acme --base ~/recon
  python3 scripts/asset_graph.py --target acme --json
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

# --- C1 (CVSS 9.0+) surface classification -----------------------------------
# Ordered; first match wins. weight feeds the priority score.
C1_RULES = [
    ("money-movement", r"wallet|withdraw|deposit|balance|transfer|fund|payout|payment|pay|order|trade|swap|stake|earn|borrow|ledger|invoice|billing", 40),
    ("auth-bypass/ATO",  r"auth|login|signin|sign-in|sign_in|sso|oauth|oidc|session|token|2fa|mfa|otp|id\.|account|password|reset|register", 38),
    ("admin",            r"admin|backoffice|back-office|manage|internal|dashboard|console|panel|ops", 34),
    ("pii/kyc",          r"kyc|verify|identity|document|profile|user|customer|kyc|personal|address|beneficiar", 30),
    ("api",              r"api|graphql|rest|grpc|/v[0-9]+/|/ws|websocket|rpc", 28),
    ("file/upload",      r"upload|file|attachment|export|import|download|media|image|avatar|doc", 22),
    ("business-logic",   r"invite|referral|coupon|promo|bonus|reward|gift|discount|plan|subscription|tier", 20),
]
AUTH_HINT = re.compile(r"auth|login|signin|sso|oauth|id\.|token|session|2fa|mfa|otp", re.I)
MONEY_HINT = re.compile(r"wallet|withdraw|deposit|balance|transfer|pay|trade|swap|stake|order", re.I)


def read_lines(path):
    if not os.path.isfile(path):
        return []
    return [l.strip() for l in open(path, encoding="utf-8", errors="replace") if l.strip()]


def read_jsonl(path):
    rows = []
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def read_json(path):
    if os.path.isfile(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def root_domain(host):
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def classify(text):
    t = (text or "").lower()
    for cls, pat, weight in C1_RULES:
        if re.search(pat, t):
            return cls, weight
    return "unknown", 5


def emit_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    os.replace(tmp, path)


def build(d, with_edges=False):
    nodes, anchors, edges = {}, [], []
    live = read_lines(os.path.join(d, "state", "live.txt")) or read_lines(os.path.join(d, "hosts.txt"))
    ports = read_lines(os.path.join(d, "state", "ports.txt"))
    urls = (read_lines(os.path.join(d, "urls", "clean.txt"))
            or read_lines(os.path.join(d, "mine", "urls.txt"))
            or read_lines(os.path.join(d, "state", "urls.txt")))

    def node(nid, ntype, value, parent):
        if nid not in nodes:
            nodes[nid] = {"id": nid, "type": ntype, "value": value, "parent": parent}

    def edge(a, b):
        if a and b and a != b:
            edges.append({"from": a, "to": b})

    for host in live:
        host = host.split("://")[-1].split("/")[0].split(":")[0].lower()
        if not host or "." not in host:
            continue
        rd = root_domain(host)
        node(f"d:{rd}", "root_domain", rd, None)
        node(f"h:{host}", "subdomain", host, f"d:{rd}")
        edge(f"d:{rd}", f"h:{host}")

    for hp in ports:
        hp = hp.strip()
        m = re.match(r"^([^:]+)(?::(\d+))?", hp)
        if not m:
            continue
        host = m.group(1).lower()
        port = m.group(2) or "80"
        if "." not in host:
            continue
        node(f"s:{host}:{port}", "service", f"{host}:{port}", f"h:{host}")
        edge(f"h:{host}", f"s:{host}:{port}")

    for url in urls:
        try:
            parts = urlsplit(url if "://" in url else "https://" + url)
        except ValueError:
            continue
        host = (parts.hostname or "").lower()
        path = parts.path or "/"
        if not host:
            continue
        node(f"h:{host}", "subdomain", host, f"d:{root_domain(host)}")
        node(f"e:{host}{path}", "endpoint", f"{host}{path}", f"h:{host}")
        edge(f"h:{host}", f"e:{host}{path}")

    # tech-stack layer (from state/tech.txt "host<TAB>tech,tech" or httpx json)
    for line in read_lines(os.path.join(d, "state", "tech.txt")):
        parts = re.split(r"[\t ]+", line, maxsplit=1)
        if len(parts) != 2:
            continue
        host, techs = parts[0].lower(), parts[1]
        for te in re.split(r"[,;]", techs):
            te = te.strip()
            if not te:
                continue
            tid = f"t:{host}:{te}"
            node(tid, "tech", f"{host}:{te}", f"h:{host}")
            edge(f"h:{host}", tid)
    for row in read_jsonl(os.path.join(d, "state", "httpx.jsonl")):
        host = str(row.get("host") or "").split("://")[-1].split("/")[0].lower()
        for te in (row.get("tech") or []):
            tid = f"t:{host}:{te}"
            node(tid, "tech", f"{host}:{te}", f"h:{host}")
            edge(f"h:{host}", tid)

    # auth-surface + data-class layers, derived from host/path keywords
    for nid, n in list(nodes.items()):
        if n["type"] in ("subdomain", "endpoint", "service"):
            v = n["value"].lower()
            if AUTH_HINT.search(v):
                aid = f"a:{nid}"
                node(aid, "auth_surface", f"auth:{n['value']}", nid)
                edge(nid, aid)
            if MONEY_HINT.search(v):
                cid = f"c:{nid}"
                node(cid, "data_class", f"terminal-asset:{n['value']}", nid)
                edge(nid, cid)

    # explicit terminal assets (state/terminal_assets.json: list of {host,data_class})
    for ta in read_json(os.path.join(d, "state", "terminal_assets.json")) or []:
        host = str(ta.get("host") or "").lower()
        dc = ta.get("data_class") or "terminal-asset"
        if not host:
            continue
        cid = f"c:h:{host}"
        node(cid, "data_class", f"{dc}:{host}", f"h:{host}")
        edge(f"h:{host}", cid)

    # app / api / cloud origin nodes (#8: a C1 born in an app or the API has a node)
    for n in list(nodes.values()):
        if n["type"] == "subdomain" and re.search(r"(^api\.|-api\.|\.api\.|graphql|^rpc|^ws\.|^wss\.|-rpc\.|-ws\.)", n["value"], re.I):
            aid = f"api:{n['value']}"
            node(aid, "api", f"api:{n['value']}", n["id"])
            edge(n["id"], aid)
    apps = read_json(os.path.join(d, "state", "apps.json"))
    if isinstance(apps, dict):
        apps = apps.get("apps") or []
    for app in apps:
        name = app.get("name") or app.get("id")
        if not name:
            continue
        node(f"app:{name}", "app", f"{app.get('platform', 'app')}:{name}", None)
        # wire the app to the surface it originated (#8): hosts + endpoints mined
        # from the bundle, so an app node is never an orphan in the graph.
        for h in app.get("hosts") or []:
            hid = f"h:{str(h).lower()}"
            if hid in nodes:
                edge(f"app:{name}", hid)
        for ep in app.get("endpoints") or []:
            ep = str(ep).strip("/")
            if not ep:
                continue
            eid = f"e:{ep}"
            node(eid, "endpoint", ep, f"app:{name}")
            edge(f"app:{name}", eid)
            host = ep.split("/")[0].lower()
            if f"h:{host}" in nodes:
                edge(f"h:{host}", eid)
    for b in read_lines(os.path.join(d, "state", "buckets.txt")):
        node(f"cloud:{b}", "cloud", b, None)

    # finding anchors -> endpoint/subdomain (unchanged semantics, indexed)
    ep_index = [(nid, n["value"]) for nid, n in nodes.items() if n["type"] == "endpoint"]
    for f in read_jsonl(os.path.join(d, "state", "findings.jsonl")):
        ep = str(f.get("endpoint") or "")
        host = str(f.get("host") or "").lower()
        eid = None
        if ep:
            for nid, val in ep_index:
                if ep in val:
                    eid = nid
                    break
        if not eid and host:
            eid = f"h:{host}" if f"h:{host}" in nodes else None
        if eid:
            anchors.append({"finding": f.get("id"), "node": eid,
                            "class": f.get("class"), "status": f.get("status")})
            edge(f"f:{f.get('id')}", eid)

    ret = (list(nodes.values()), anchors, edges)
    return ret if with_edges else ret[:2]


def emit_contract(d, nodes, anchors):
    """state/recon/assets.jsonl - the row plan_next.py reads to dispatch."""
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = []
    for n in nodes:
        t, v = n["type"], n["value"]
        if t == "endpoint":
            cls, _ = classify(v)
            next_skill = "js-endpoint-mining" if re.search(r"/(api|v[0-9]+|graphql|rest)/", v, re.I) else "url-js-harvest"
            rows.append({"id": n["id"], "stage": "recon", "surface": v,
                         "result": f"endpoint ({cls})", "confidence": "observed",
                         "next_skill": next_skill, "next_test": "mine paths, params, hidden API",
                         "success": "endpoint-and-param coverage for the host", "ts": ts})
        elif t in ("subdomain", "service"):
            cls, weight = classify(v)
            next_skill = "total-kill" if weight >= 30 else "host-coverage"
            rows.append({"id": n["id"], "stage": "recon", "surface": v,
                         "result": f"asset ({cls})", "confidence": "observed",
                         "next_skill": next_skill,
                         "next_test": "build a candidate kill from this asset" if next_skill == "total-kill"
                                      else "test host across the class matrix",
                         "success": "one primary kill with an asset class" if next_skill == "total-kill"
                                    else "every class cell has a result",
                         "ts": ts})
        elif t in ("tech", "auth_surface", "data_class", "app", "api", "cloud"):
            rows.append({"id": n["id"], "stage": "recon", "surface": v,
                         "result": n["type"], "confidence": "derived",
                         "next_skill": "total-kill", "next_test": "map the path to a terminal asset",
                         "success": "path asset->finding->kill proven", "ts": ts})
    emit_jsonl(os.path.join(d, "state", "recon", "assets.jsonl"), rows)
    return rows


def emit_rank(d, nodes):
    """state/recon/rank.tsv - C1-priority surface ranking (impact-first)."""
    ranked = []
    # ids carrying a data_class/auth_surface child (indexed once; the old
    # inner `any(... for x in nodes)` scan made this O(nodes^2) - minutes of
    # pinned CPU on large targets like kraken)
    boosted = {x.get("parent") for x in nodes
               if x.get("type") in ("data_class", "auth_surface") and x.get("parent")}
    for n in nodes:
        if n["type"] not in ("subdomain", "service", "endpoint"):
            continue
        cls, weight = classify(n["value"])
        score = weight
        parent = n.get("parent") or ""
        if MONEY_HINT.search(n["value"]) or MONEY_HINT.search(parent):
            score += 10
        if AUTH_HINT.search(n["value"]):
            score += 8
        # a data_class/auth node attached to this id boosts it
        if n["id"] in boosted:
            score += 6
        ranked.append((score, cls, n["value"], n["type"]))
    ranked.sort(reverse=True)
    path = os.path.join(d, "state", "recon", "rank.tsv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("score\tc1_class\tsurface\ttype\n")
        for score, cls, v, t in ranked:
            fh.write(f"{score}\t{cls}\t{v}\t{t}\n")
    return ranked


def emit_triggers(d, nodes):
    """state/recon/triggers.jsonl - new surface vs the previous asset graph."""
    prev = read_json(os.path.join(d, "state", "asset_graph.json"))
    prev_vals = {x.get("value") for x in (prev.get("nodes") or []) if x.get("type") in ("subdomain",)}
    cur = {n["value"] for n in nodes if n["type"] == "subdomain"}
    new = sorted(cur - prev_vals) if prev_vals else []
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = [{"type": "new_host", "value": h, "source": "asset_graph-diff",
             "owner": "asset-harvest", "ts": ts} for h in new]
    emit_jsonl(os.path.join(d, "state", "recon", "triggers.jsonl"), rows)
    return rows


def main():
    ap = argparse.ArgumentParser(description="asset half of the dual graph")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    nodes, anchors, edges = build(d, with_edges=True)
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    # read previous graph BEFORE overwrite so triggers diff is correct
    contract = emit_contract(d, nodes, anchors)
    rank = emit_rank(d, nodes)
    triggers = emit_triggers(d, nodes)
    with open(os.path.join(d, "state", "asset_graph.json"), "w", encoding="utf-8") as fh:
        json.dump({"nodes": nodes, "anchors": anchors, "edges": edges}, fh, indent=2, sort_keys=True)
        fh.write("\n")
    by_type = {}
    for n in nodes:
        by_type[n["type"]] = by_type.get(n["type"], 0) + 1
    anchored = {a["finding"] for a in anchors}
    findings = [f for f in read_jsonl(os.path.join(d, "state", "findings.jsonl")) if f.get("id")]
    unanchored = [f.get("id") for f in findings if f.get("id") not in anchored]

    md = ["---", f"target: {args.target}", "type: asset-graph", "tags: [asset, graph]", "---", "",
          f"# Assets: {args.target}", "",
          "Asset half of the dual graph (what exists). Exploration half: [[Targets/{0}/Thinking|Thinking]] and intents.".format(args.target), "",
          "## Coverage", f"- nodes: {len(nodes)}  ({', '.join(f'{k}:{v}' for k, v in sorted(by_type.items()))})",
          f"- edges: {len(edges)}",
          f"- findings anchored: {len(anchored)} / {len(findings)}",
          f"- C1-priority surface: {len([r for r in rank if r[0] >= 30])} (score>=30)"]
    if unanchored:
        md.append(f"- findings with no asset anchor: {', '.join(unanchored[:20])}")
    md += ["", "## Top C1 surfaces (rank.tsv)"]
    for score, cls, v, t in rank[:25]:
        md.append(f"- {score}\t{cls}\t{v}\t{t}")
    md += ["", "## Services / endpoints (sample)"]
    for n in nodes:
        if n["type"] in ("service", "endpoint"):
            md.append(f"- {n['value']}")
            if len(md) > 260:
                md.append("- ...")
                break
    with open(os.path.join(d, "state", "asset_graph.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    if args.json:
        print(json.dumps({"nodes": len(nodes), "by_type": by_type, "anchors": len(anchors),
                          "edges": len(edges), "contract_rows": len(contract),
                          "ranked": len(rank), "triggers": len(triggers),
                          "unanchored": unanchored}, indent=2, sort_keys=True))
    else:
        print(f"asset graph: {len(nodes)} nodes ({by_type}), {len(edges)} edges; findings anchored {len(anchored)}/{len(findings)}")
        print(f"wrote state/recon/assets.jsonl ({len(contract)} rows), rank.tsv ({len(rank)}), triggers.jsonl ({len(triggers)})")
        if unanchored:
            print(f"unanchored findings (map them to an asset): {', '.join(unanchored[:10])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
