#!/usr/bin/env python3
"""asset_graph.py - the asset half of the dual graph (what exists).

Pairs with intent_plan.py (the exploration half: what we are trying to prove).
This builds a lightweight asset graph from the recon artifacts and ties findings
to the assets they touch (anchors). No database: JSON + a markdown view, which is
the right weight for a CLI agent.

Nodes: root_domain -> subdomain -> service (host:port) -> endpoint.
Anchors: finding -> the endpoint/subdomain it was found on.

Writes state/asset_graph.json and state/asset_graph.md, prints a coverage summary.

Usage:
  python3 scripts/asset_graph.py --target acme
  python3 scripts/asset_graph.py --target acme --json
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urlsplit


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


def root_domain(host):
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def build(d):
    nodes, anchors = {}, []
    live = read_lines(os.path.join(d, "state", "live.txt")) or read_lines(os.path.join(d, "hosts.txt"))
    ports = read_lines(os.path.join(d, "state", "ports.txt"))
    urls = read_lines(os.path.join(d, "urls", "clean.txt")) or read_lines(os.path.join(d, "mine", "urls.txt"))

    def node(nid, ntype, value, parent):
        nodes.setdefault(nid, {"id": nid, "type": ntype, "value": value, "parent": parent})

    for host in live:
        host = host.split("://")[-1].split("/")[0].split(":")[0].lower()
        if not host or "." not in host:
            continue
        rd = root_domain(host)
        node(f"d:{rd}", "root_domain", rd, None)
        node(f"h:{host}", "subdomain", host, f"d:{rd}")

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

    for f in read_jsonl(os.path.join(d, "state", "findings.jsonl")):
        ep = str(f.get("endpoint") or "")
        host = str(f.get("host") or "").lower()
        eid = None
        for nid, n in nodes.items():
            if n["type"] == "endpoint" and (ep and ep in n["value"]):
                eid = nid
                break
        if not eid and host:
            eid = f"h:{host}" if f"h:{host}" in nodes else None
        if eid:
            anchors.append({"finding": f.get("id"), "node": eid, "class": f.get("class"), "status": f.get("status")})

    return list(nodes.values()), anchors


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
    nodes, anchors = build(d)
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    with open(os.path.join(d, "state", "asset_graph.json"), "w", encoding="utf-8") as fh:
        json.dump({"nodes": nodes, "anchors": anchors}, fh, indent=2, sort_keys=True)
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
          f"- findings anchored: {len(anchored)} / {len(findings)}"]
    if unanchored:
        md.append(f"- findings with no asset anchor: {', '.join(unanchored[:20])}")
    md += ["", "## Services / endpoints (sample)"]
    for n in nodes:
        if n["type"] in ("service", "endpoint"):
            md.append(f"- {n['value']}")
            if len(md) > 200:
                md.append("- ...")
                break
    with open(os.path.join(d, "state", "asset_graph.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    if args.json:
        print(json.dumps({"nodes": len(nodes), "by_type": by_type, "anchors": len(anchors),
                          "unanchored": unanchored}, indent=2, sort_keys=True))
    else:
        print(f"asset graph: {len(nodes)} nodes ({by_type}); findings anchored {len(anchored)}/{len(findings)}")
        if unanchored:
            print(f"unanchored findings (map them to an asset): {', '.join(unanchored[:10])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())