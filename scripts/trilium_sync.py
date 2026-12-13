#!/usr/bin/env python3
"""trilium_sync.py - feed AIYZEN-HUB leads into Trilium (ETAPI).

Needs an ETAPI token (Trilium → Options → ETAPI), env TRILIUM_TOKEN, and
TRILIUM_URL (default http://127.0.0.1:8080). Creates a text note under Today with the
leads digest. Skips gracefully if no token (Trilium still usable manually).

    python3 trilium_sync.py --target kraken
"""
import argparse
import json
import os
import sys
import urllib.request

URL = os.environ.get("TRILIUM_URL", "http://127.0.0.1:8080")
TOKEN = os.environ.get("TRILIUM_TOKEN", "")


def call(path, payload):
    req = urllib.request.Request(URL.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Authorization": TOKEN, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode() or "{}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    a = ap.parse_args()
    if not TOKEN:
        print("trilium: no TRILIUM_TOKEN (skip)")
        return 0
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    p = os.path.join(d, "leads.jsonl")
    leads = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                leads.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    leads.sort(key=lambda l: -l.get("priority", 0))
    body = "\n".join(["<h1>AIYZEN-HUB " + a.target + "</h1>",
                      f"<p>Leads: {len(leads)}</p>"] +
                     [f"<p>[{l['priority']}] {l['kind']}: {l['value']} -&gt; {l['owner']}</p>" for l in leads[:200]])
    try:
        root = call("/etapi/notes/root", {}) if False else None
        day = call("/etapi/notes", {"parentNoteId": "root", "title": f"AIYZEN-HUB {a.target}",
                                    "type": "text", "content": body})
        nid = day.get("note", {}).get("noteId")
        if nid:
            json.dump({"note": nid}, open(os.path.join(d, "trilium_note.json"), "w"))
        print(f"trilium: note {nid} ({len(leads)} leads)")
    except Exception as e:
        print(f"trilium failed: {e}")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
