#!/usr/bin/env python3
"""Build and validate the engagement vault graph.

The vault is only useful if a node carries its provenance. This tool reads every
note, extracts frontmatter and wikilinks, enforces the graph invariants, and
writes two machine artifacts the audit consumes:

    vault-graph.json   nodes, edges, degrees
    vault-gaps.tsv     structural defects with an owning skill

Usage:
    python3 vault_graph.py --vault <path> [--json out] [--gaps out] [--check]

Exit 0 always unless --check is given, in which case gaps make it exit 1.
"""
import argparse
import json
import os
import re
import sys

NODE_TYPES = {"hub", "target", "finding", "report", "root-cause", "chain",
              "evidence", "identity", "session", "part", "skill", "thinking", "external",
              "index", "analysis", "moc", "setup", "part-index",
              # lead-graph nodes (hub_leads.py lead_graph / vault Leads notes)
              "lead", "brain", "health",
              # asset-surface nodes (asset_graph.py -> obsidian_sync.py write_assets)
              "asset", "host", "service", "endpoint", "tech", "auth-surface",
              "data-class", "app", "api", "cloud",
              # subagent test notes (obsidian_sync.py Tests Index / per-test notes)
              "test", "test-index"}
REPORTED = {"confirmed", "ready", "reported", "submitted", "paid"}


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    block = text[3:end]
    out = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if v.startswith("[") and v.endswith("]"):
            out[k] = [x.strip().strip('"').strip("'") for x in v[1:-1].split(",") if x.strip()]
        else:
            out[k] = v.strip('"').strip("'")
    return out


def links(text):
    # In Obsidian tables the alias separator is written "\|" to escape the
    # table pipe; the trailing backslash is not part of the link target.
    return [m.rstrip("\\") for m in re.findall(r"\[\[([^\]|#]+)", text)]


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--gaps", default=None)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.vault)
    nodes = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for fn in filenames:
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, root)
            key = rel[:-3]
            text = open(p, encoding="utf-8", errors="replace").read()
            fm = frontmatter(text)
            # Legacy vaults often carry no type. Infer it from the path so the
            # node is still audited instead of silently escaping every invariant.
            typ = fm.get("type", "")
            if not typ:
                low = "/" + rel.lower()
                for needle, guess in (("/findings/", "finding"), ("/reports/", "report"),
                                      ("/root causes/", "root-cause"), ("/root-causes/", "root-cause"),
                                      ("/chains/", "chain"), ("/evidence/", "evidence"),
                                      ("/identities/", "identity"), ("/sessions/", "session"),
                                      ("/analysis/", "analysis")):
                    if needle in low:
                        typ = guess
                        break
            nodes[key] = {
                "key": key,
                "file": rel,
                "type": typ,
                "status": fm.get("status", ""),
                "engine_id": fm.get("engine_id", ""),
                "source": fm.get("source", ""),
                "evidence": fm.get("evidence", ""),
                "report": fm.get("report", ""),
                "root_cause": fm.get("root_cause", ""),
                "chain": fm.get("chain", ""),
                "findings": fm.get("findings", []),
                "links": links(text),
            }

    by_slug = {}
    for k in nodes:
        by_slug.setdefault(os.path.basename(k).lower(), []).append(k)

    edges = []
    for k, n in list(nodes.items()):
        for l in n["links"]:
            target = l.strip()
            hit = nodes.get(target)
            if hit is None:
                base = os.path.basename(target).lower()
                cands = by_slug.get(base) or []
                hit = nodes[cands[0]] if len(cands) == 1 else None
            if hit is None:
                # a link may point at a hub note that lives above this target
                # folder (Work Hub.md). Walking up three levels keeps the graph
                # honest without forcing every target into its own vault.
                probe = os.path.basename(target).strip()
                ancestor = root
                for _ in range(3):
                    ancestor = os.path.dirname(ancestor)
                    if not ancestor or ancestor == "/":
                        break
                    for ext in (".md", ""):
                        cand = os.path.join(ancestor, probe + ext)
                        if os.path.isfile(cand):
                            hit = {"key": probe}
                            break
                    if hit:
                        break
                    if os.path.isdir(ancestor):
                        for entry in os.listdir(ancestor):
                            stem = entry[:-3] if entry.endswith(".md") else entry
                            if stem.lower() == probe.lower():
                                hit = {"key": stem}
                                break
                    if hit:
                        break
            if hit and hit["key"] not in nodes:
                # an ancestor note (a shared Work Hub) is a real target but sits
                # outside this folder's scan; register it so degree math holds
                nodes[hit["key"]] = {"key": hit["key"], "file": hit["key"],
                                     "type": "external", "status": "", "engine_id": "",
                                     "source": "", "evidence": "", "report": "",
                                     "root_cause": "", "chain": "", "findings": [], "links": []}
            edges.append({"from": k, "to": hit["key"] if hit else target, "resolved": bool(hit)})

    indeg = {k: 0 for k in nodes}
    outdeg = {k: 0 for k in nodes}
    for e in edges:
        if e["from"] not in outdeg:
            outdeg[e["from"]] = 0; indeg[e["from"]] = 0
        if e["to"] not in indeg:
            indeg[e["to"]] = 0; outdeg[e["to"]] = 0
        outdeg[e["from"]] += 1
        if e["resolved"]:
            indeg[e["to"]] += 1

    gaps = []
    def gap(kind, node, detail, owner, fix):
        gaps.append({"kind": kind, "node": node, "detail": detail, "owner": owner, "fix": fix})

    for k, n in nodes.items():
        t = n["type"]
        if t and t not in NODE_TYPES:
            gap("unknown-type", k, f"type={t}", "obsidian-memory", "use a type from the schema")
        if t in ("finding", "report", "root-cause", "chain") and indeg[k] == 0 and outdeg[k] == 0:
            gap("orphan", k, "no inbound and no outbound links", "obsidian-memory", "link it to its target, evidence and root cause")
        if t == "finding":
            if not n["source"]:
                gap("finding-no-source", k, "no source artifact", "obsidian-memory", "add source: <path to capture/state row>")
            if not n["evidence"]:
                gap("finding-no-evidence", k, "no evidence path", "obsidian-memory", "add evidence: <path> and link the Evidence Index")
            if not n["root_cause"]:
                gap("finding-no-root-cause", k, "no root cause link", "obsidian-memory", "add root_cause: [[...]]")
            if not n["engine_id"]:
                gap("finding-no-engine-id", k, "no engine finding id", "obsidian-memory", "add engine_id so the audit can join graph and DB")
            if str(n["status"]).lower() in REPORTED and not n["report"]:
                gap("reported-without-report", k, f"status={n['status']} but no report link", "obsidian-memory", "link the report node")
        if t == "report":
            if not n["findings"]:
                gap("report-without-findings", k, "report node lists no findings", "obsidian-memory", "a report is a leaf: it must link the findings it covers")
        if t == "root-cause" and indeg[k] == 0:
            gap("root-cause-without-findings", k, "no finding links this root cause", "what-did-imiss", "find the missing finding or merge the root cause")

    dangling = [e for e in edges if not e["resolved"]]
    for e in dangling[:50]:
        gap("dangling-link", e["from"], f"link target not found: {e['to']}", "obsidian-memory", "create the note or fix the link")

    graph = {
        "vault": root,
        "nodes": len(nodes),
        "edges": len(edges),
        "by_type": {t: sum(1 for n in nodes.values() if n["type"] == t) for t in sorted(NODE_TYPES)},
        "orphans": [k for k in nodes if indeg[k] == 0 and outdeg[k] == 0],
        "dangling": len(dangling),
        "gaps": len(gaps),
        "graph": {"nodes": [{"key": k, "type": n["type"], "file": n["file"],
                             "in": indeg[k], "out": outdeg[k]} for k, n in nodes.items()],
                  "edges": edges},
    }

    js = a.json or os.path.join(root, "vault-graph.json")
    ts = a.gaps or os.path.join(root, "vault-gaps.tsv")
    with open(js, "w", encoding="utf-8") as fh:
        json.dump(graph, fh, indent=2)
    with open(ts, "w", encoding="utf-8") as fh:
        fh.write("kind\tnode\tdetail\towner\tfix\n")
        for g in gaps:
            fh.write(f"{g['kind']}\t{g['node']}\t{g['detail']}\t{g['owner']}\t{g['fix']}\n")

    print(f"vault={root}")
    print(f"nodes={graph['nodes']} edges={graph['edges']} dangling={graph['dangling']} "
          f"orphans={len(graph['orphans'])} gaps={graph['gaps']}")
    for t, c in graph["by_type"].items():
        if c:
            print(f"  {t}: {c}")
    if gaps:
        by = {}
        for g in gaps:
            by[g["kind"]] = by.get(g["kind"], 0) + 1
        for kind, c in sorted(by.items(), key=lambda x: -x[1]):
            print(f"  gap {kind}: {c}")
    if a.check and gaps:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
