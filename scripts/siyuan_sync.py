#!/usr/bin/env python3
"""siyuan_sync.py - mirror the WHOLE target vault into SiYuan as a doc tree.

Obsidian reads the vault directory; SiYuan must get the same tree so refs/tree form
nodes. Reuses one notebook (remove+recreate, idempotent), walks the vault, creates one
doc per *.md at the mirrored path (dirs become path segments).

    python3 siyuan_sync.py --target kraken [--max 500] [--with-assets]
Env: SIYUAN_URL, SIYUAN_TOKEN.
"""
import argparse
import json
import os
import ssl
import sys
import time
import urllib.request
from urllib.parse import quote

CTX = ssl._create_unverified_context()


def call(url, token, path, payload):
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Authorization": "Token " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45, context=CTX) as r:
            return json.loads(r.read().decode() or "{}")
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def token_from_container(container="siyuan"):
    try:
        out = os.popen(f"docker exec {container} sh -lc 'cat /siyuan/workspace/conf/conf.json' 2>/dev/null").read()
        return json.loads(out).get("api", {}).get("token", "")
    except Exception:
        return ""


def vault_of(target, base):
    try:
        import skill_sync as ss
        v = ss.discover().get(target, {}).get("vault")
        if v:
            return v
    except Exception:
        pass
    return os.path.join(os.path.expanduser(base), target, "03_vaults", f"{target}_obsidian_vault")


def create_doc(url, token, nb, path, md, tries=3):
    for _ in range(tries):
        r = call(url, token, "/api/filetree/createDocWithMd", {"notebook": nb, "path": path, "markdown": md})
        if r.get("code") == 0:
            return r.get("data")
        time.sleep(0.4)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--url", default=os.environ.get("SIYUAN_URL", "https://127.0.0.1:6807"))
    ap.add_argument("--token", default=os.environ.get("SIYUAN_TOKEN", ""))
    ap.add_argument("--max", type=int, default=500)
    ap.add_argument("--with-assets", action="store_true")
    a = ap.parse_args()
    token = a.token or token_from_container()
    if not token:
        print("no SiYuan token", file=sys.stderr)
        return 2
    V = vault_of(a.target, a.base)
    if not os.path.isdir(V):
        print(f"vault not found: {V}", file=sys.stderr)
        return 2
    name = f"AIYZEN-HUB {a.target}"
    nb = None
    for b in call(a.url, token, "/api/notebook/lsNotebooks", {}).get("data", {}).get("notebooks", []):
        if b.get("name") == name:
            # count existing docs; only replace on a full/equal run, never shrink on --max small
            existing = call(a.url, token, "/api/filetree/listDocsByPath", {"notebook": b["id"], "path": "/"}).get("data", {}).get("files", [])
            if a.max >= len(existing):
                call(a.url, token, "/api/notebook/removeNotebook", {"notebook": b["id"]}); time.sleep(0.5)
            else:
                nb = b["id"]  # partial run: reuse, don't wipe
            break
    if not nb:
        nb = call(a.url, token, "/api/notebook/createNotebook", {"name": name}).get("data", {}).get("notebook", {}).get("id")
    if not nb:
        print("notebook create failed", file=sys.stderr)
        return 3
    time.sleep(1)
    skip = {".obsidian", "__pycache__", ".git", ".trash", "Skills", "Parts", ".obsidian-mcp"}
    if not a.with_assets:
        skip.add("Assets")
    made = 0
    for dirpath, dirnames, files in os.walk(V):
        dirnames[:] = sorted(d for d in dirnames if d not in skip)
        rel = os.path.relpath(dirpath, V)
        for f in sorted(files):
            if made >= a.max:
                break
            if not f.endswith(".md") or f in skip:
                continue
            try:
                body = open(os.path.join(dirpath, f), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            sub = "" if rel == "." else "/" + "/".join(quote(p) for p in rel.split(os.sep))
            if create_doc(a.url, token, nb, f"{sub}/{quote(f[:-3])}", body[:30000]):
                made += 1
        if made >= a.max:
            break
    out = os.path.join(os.path.expanduser(a.base), a.target, "state", "siyuan_doc.json")
    try:
        json.dump({"notebook": nb, "docs": made}, open(out, "w"))
    except Exception:
        pass
    print(f"siyuan: vault mirrored notebook={nb} docs={made} from {V}")
    return 0 if made else 3


if __name__ == "__main__":
    sys.exit(main())
