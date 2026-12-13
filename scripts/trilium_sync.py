#!/usr/bin/env python3
"""trilium_sync.py - mirror the WHOLE target vault into Trilium as a note tree.

Obsidian reads the vault directory; Trilium must get the same tree so its Note Map
builds nodes. Walks the vault (dirs -> book notes, *.md -> text notes with content),
reusing one root book idempotently (children rebuilt, no duplicates).

    python3 trilium_sync.py --target kraken [--max 500] [--with-assets]
Env: TRILIUM_MCP_URL, TRILIUM_TOKEN.
"""
import argparse
import json
import os
import sys
import urllib.request

URL = os.environ.get("TRILIUM_MCP_URL", "http://127.0.0.1:37840/mcp")
TOKEN = os.environ.get("TRILIUM_TOKEN", "VjIvp16CiDKJ_vgpH6BsvzKtYPw301aH3jlYpFjG+3m5t2lcI2btLf2M=")
S = os.path.dirname(os.path.abspath(__file__))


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


def nid(res):
    for c in res.get("content", []) if isinstance(res, dict) else []:
        try:
            v = json.loads(c.get("text", ""))
            return v.get("noteId") or v.get("note", {}).get("noteId") or v.get("id")
        except Exception:
            pass
    return None


def kids(sid, note):
    res = call(sid, "get_child_notes", {"noteId": note}) or {}
    out = []
    for c in res.get("content", []):
        try:
            v = json.loads(c.get("text", ""))
            out.extend(v if isinstance(v, list) else [v])
        except Exception:
            pass
    return out


def vault_of(target, base):
    try:
        import skill_sync as ss
        v = ss.discover().get(target, {}).get("vault")
        if v:
            return v
    except Exception:
        pass
    return os.path.join(os.path.expanduser(base), target, "03_vaults", f"{target}_obsidian_vault")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--max", type=int, default=500)
    ap.add_argument("--with-assets", action="store_true")
    a = ap.parse_args()
    V = vault_of(a.target, a.base)
    if not os.path.isdir(V):
        print(f"vault not found: {V}", file=sys.stderr)
        return 2
    try:
        sid, _ = rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                    "clientInfo": {"name": "aiyzen-hub", "version": "1"}})
        rpc("notifications/initialized", {}, sid, True)
        # reuse root book, delete duplicates, clear children
        root = None
        for n in kids(sid, "root"):
            if (n.get("title") or "") == f"AIYZEN-HUB {a.target}":
                if root:
                    call(sid, "delete_note", {"noteId": n["noteId"]})
                else:
                    root = n["noteId"]
        if not root:
            root = nid(call(sid, "create_note", {"parentNoteId": "root", "title": f"AIYZEN-HUB {a.target}",
                         "type": "book", "content": ""}))
        if not root:
            print("root create failed", file=sys.stderr)
            return 3
        for c in kids(sid, root):
            call(sid, "delete_note", {"noteId": c["noteId"]})

        made = 0

        def make(parent, title, typ, content=""):
            nonlocal made
            if made >= a.max:
                return None
            i = nid(call(sid, "create_note", {"parentNoteId": parent, "title": title[:90],
                                            "type": typ, "content": content}))
            if i:
                made += 1
            return i

        skip = {".obsidian", "__pycache__", ".git", ".trash", "Skills", "Parts", ".obsidian-mcp"}
        if not a.with_assets:
            skip.add("Assets")
        dcache = {".": root}

        def dir_note(rel):
            if rel in dcache:
                return dcache[rel]
            top = os.path.dirname(rel)
            parent = dir_note(top if top else ".")
            n = make(parent, os.path.basename(rel), "book") or parent
            dcache[rel] = n
            return n

        for dirpath, dirnames, files in os.walk(V):
            dirnames[:] = sorted(d for d in dirnames if d not in skip)
            rel = os.path.relpath(dirpath, V)
            parent = dir_note(rel)
            for f in sorted(files):
                if f in skip or not f.endswith(".md"):
                    continue
                try:
                    body = open(os.path.join(dirpath, f), encoding="utf-8", errors="replace").read()
                except OSError:
                    continue
                make(parent, f[:-3], "text", body[:20000])
            if made >= a.max:
                break
        json.dump({"root": root, "notes": made}, open(os.path.join(V, "..", "..", "01_recon", "state", "trilium_note.json"), "w")) if os.path.isdir(os.path.join(V, "..", "..", "01_recon", "state")) else None
        print(f"trilium: vault mirrored root={root} notes={made} from {V}")
        return 0
    except Exception as e:
        print(f"trilium MCP failed: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
