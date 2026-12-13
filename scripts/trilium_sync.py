#!/usr/bin/env python3
"""trilium_sync.py - feed AIYZEN-HUB leads into Trilium over its MCP server.

Creates one text note under root from state/leads.jsonl + saves its id so
`aiyzen-hub app trilium` deep-links to it. Uses the Trilium MCP (HTTP/SSE) with the
configured token.

    python3 trilium_sync.py --target kraken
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
    with urllib.request.urlopen(req, timeout=45) as r:
        return r.headers.get("Mcp-Session-Id") or sid, r.read().decode(errors="replace")


def result_obj(raw):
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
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
    md = [f"# AIYZEN-HUB {a.target}", "", f"Leads: {len(leads)}", "", "## Top leads", ""]
    md += [f"- [{l['priority']}] {l['kind']}: `{l['value']}` -> {l['owner']}" for l in leads[:200]]
    try:
        sid, _ = rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                    "clientInfo": {"name": "aiyzen-hub", "version": "1"}})
        rpc("notifications/initialized", {}, session := sid if False else sid, notify=True) if False else rpc("notifications/initialized", {}, sid, True)
        _, raw = rpc("tools/call", {"name": "create_note", "arguments": {
            "parentNoteId": "root", "title": f"AIYZEN-HUB {a.target} {os.getpid()}",
            "type": "text", "content": "\n".join(md)}}, sid)
        res = result_obj(raw)
        note_id = None
        for c in res.get("content", []) if isinstance(res, dict) else []:
            try:
                v = json.loads(c.get("text", ""))
                note_id = v.get("noteId") or v.get("note", {}).get("noteId") or v.get("id")
            except Exception:
                pass
        if note_id:
            json.dump({"note": note_id}, open(os.path.join(d, "trilium_note.json"), "w"))
        print(f"trilium: note {note_id} ({len(leads)} leads)")
        return 0 if note_id else 3
    except Exception as e:
        print(f"trilium MCP failed: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
