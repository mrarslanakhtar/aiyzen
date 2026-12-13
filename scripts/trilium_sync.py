#!/usr/bin/env python3
"""trilium_sync.py - mirror the WHOLE lead directory into Trilium (one note per lead).

Obsidian gets per-note files; Trilium must get the same so its Note Map can form
nodes and relations. Creates a parent book, one note per lead, owner notes, and
~owner/~target relations, plus an index. Uses the Trilium MCP.

    python3 trilium_sync.py --target kraken [--maxleads 200]
Env: TRILIUM_MCP_URL (default http://127.0.0.1:37840/mcp), TRILIUM_TOKEN.
"""
import argparse
import json
import os
import sys
import urllib.request

URL = os.environ.get("TRILIUM_MCP_URL", "http://127.0.0.1:37840/mcp")
TOKEN = os.environ.get("TRILIUM_TOKEN", "VjIvp16CiDKJ_vgpH6BsvzKtYPw301aH3jlYpFjG+3m5t2lcI2btLf2M=")


def rpc(method, params=None, sid=None, notify=False):
    body = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        body["params"] = params
    if not notify:
        body["id"] = 1
    h = {"Authorization": TOKEN, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if sid:
        h["Mcp-Session-Id"] = sid
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=h)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.headers.get("Mcp-Session-Id") or sid, r.read().decode(errors="replace")


def call(sid, name, args):
    _, raw = rpc("tools/call", {"name": name, "arguments": args}, sid)
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            line = line[5:].strip()
        if line.startswith("{"):
            try:
                o = json.loads(line)
                if "result" in o:
                    return o["result"]
            except json.JSONDecodeError:
                pass
    return {}


def note_id(res):
    for c in res.get("content", []) if isinstance(res, dict) else []:
        try:
            v = json.loads(c.get("text", ""))
            return v.get("noteId") or v.get("note", {}).get("noteId") or v.get("id")
        except Exception:
            pass
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--maxleads", type=int, default=200)
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    p = os.path.join(d, "leads.jsonl")
    if not os.path.isfile(p):
        print("no leads.jsonl", file=sys.stderr)
        return 2
    leads = []
    for line in open(p, encoding="utf-8", errors="replace"):
        try:
            leads.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    leads.sort(key=lambda l: -l.get("priority", 0))
    leads = leads[:a.maxleads]
    try:
        sid, _ = rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                    "clientInfo": {"name": "aiyzen-hub", "version": "1"}})
        rpc("notifications/initialized", {}, sid, True)
        # target node + parent book
        tnode = note_id(call(sid, "create_note", {"parentNoteId": "root",
                        "title": f"AIYZEN-HUB {a.target}", "type": "text",
                        "content": f"Target hub for {a.target}"}))
        # idempotent: reuse an existing "Leads <t>" book, delete duplicates + children
        parent = None
        kids = (call(sid, "get_child_notes", {"noteId": "root"}) or {})
        cand = []
        for c in (kids.get("content") or []):
            try:
                v = json.loads(c.get("text", ""))
                for n in (v if isinstance(v, list) else [v]):
                    if (n.get("title") or "") == f"Leads {a.target}":
                        cand.append(n.get("noteId"))
            except Exception:
                pass
        if cand:
            parent = cand[0]
            for extra in cand[1:]:
                call(sid, "delete_note", {"noteId": extra})
            ch = call(sid, "get_child_notes", {"noteId": parent}) or {}
            for c in (ch.get("content") or []):
                try:
                    v = json.loads(c.get("text", ""))
                    for n in (v if isinstance(v, list) else [v]):
                        if n.get("noteId"):
                            call(sid, "delete_note", {"noteId": n["noteId"]})
                except Exception:
                    pass
        else:
            parent = note_id(call(sid, "create_note", {"parentNoteId": "root",
                             "title": f"Leads {a.target}", "type": "book", "content": ""}))
        owners = {}
        for o in sorted({l["owner"] for l in leads}):
            owners[o] = note_id(call(sid, "create_note", {"parentNoteId": parent, "title": f"owner: {o}",
                                  "type": "text", "content": "owner skill"}))
        made = 0
        index = [f"# AIYZEN-HUB {a.target}", ""]
        for l in leads:
            nid = note_id(call(sid, "create_note", {"parentNoteId": parent,
                 "title": f"{l['kind']}: {l['value'][:70]}", "type": "text",
                 "content": f"kind {l['kind']}\nowner {l['owner']}\npriority {l['priority']}\nsource {l['source']}"}))
            if not nid:
                continue
            made += 1
            index.append(f"- {l['kind']}: {l['value']} -> {l['owner']}")
            if owners.get(l["owner"]):
                call(sid, "set_attribute", {"noteId": nid, "type": "relation", "name": "owner", "value": owners[l["owner"]]})
            if tnode:
                call(sid, "set_attribute", {"noteId": nid, "type": "relation", "name": "target", "value": tnode})
        call(sid, "create_note", {"parentNoteId": parent, "title": "INDEX", "type": "text",
             "content": "\n".join(index)})
        json.dump({"note": parent, "target": tnode, "leads": made}, open(os.path.join(d, "trilium_note.json"), "w"))
        print(f"trilium: parent={parent} notes={made} owners={len(owners)} (full directory feed)")
        return 0
    except Exception as e:
        print(f"trilium MCP failed: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
