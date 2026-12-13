#!/usr/bin/env python3
"""siyuan_sync.py - mirror the WHOLE lead directory into SiYuan (one doc per lead).

Obsidian gets per-note files; SiYuan must get the same so refs/tags form a graph.
Creates a notebook, one doc per lead (tagged by kind/owner), and an index doc of
siyuan:// links. Bounded by --maxleads.

    python3 siyuan_sync.py --target kraken [--maxleads 200]
Env: SIYUAN_URL, SIYUAN_TOKEN.
"""
import argparse
import json
import os
import ssl
import sys
import time
import urllib.request


def call(url, token, path, payload):
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Authorization": "Token " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45, context=ssl._create_unverified_context()) as r:
            return json.loads(r.read().decode() or "{}")
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def token_from_container(container="siyuan"):
    try:
        out = os.popen(f"docker exec {container} sh -lc 'cat /siyuan/workspace/conf/conf.json' 2>/dev/null").read()
        return json.loads(out).get("api", {}).get("token", "")
    except Exception:
        return ""


def create_doc(url, token, nb, path, md, tries=4):
    for _ in range(tries):
        r = call(url, token, "/api/filetree/createDocWithMd", {"notebook": nb, "path": path, "markdown": md})
        if r.get("code") == 0:
            return r.get("data")
        time.sleep(2)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--url", default=os.environ.get("SIYUAN_URL", "https://127.0.0.1:6807"))
    ap.add_argument("--token", default=os.environ.get("SIYUAN_TOKEN", ""))
    ap.add_argument("--maxleads", type=int, default=200)
    a = ap.parse_args()
    token = a.token or token_from_container()
    if not token:
        print("no SiYuan token", file=sys.stderr)
        return 2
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
    name = f"AIYZEN-HUB {a.target}"
    existing = call(a.url, token, "/api/notebook/lsNotebooks", {}).get("data", {}).get("notebooks", [])
    for b in existing:
        if b.get("name") == name:
            call(a.url, token, "/api/notebook/removeNotebook", {"notebook": b["id"]})
            time.sleep(0.5)
    nb = call(a.url, token, "/api/notebook/createNotebook", {"name": name}).get("data", {}).get("notebook", {}).get("id")
    if not nb:
        print("notebook create failed", file=sys.stderr)
        return 3
    time.sleep(1.5)
    stamp = int(time.time())
    links = []
    made = 0
    for i, l in enumerate(leads):
        safe = "".join(ch for ch in l["value"][:50] if ch.isalnum() or ch in "-_.")[:50] or "lead"
        md = (f"kind:: {l['kind']}\nowner:: {l['owner']}\npriority:: {l['priority']}\nsource:: {l['source']}\n\n"
              f"#tags: {l['kind']} {l['owner'].replace('-', '_')}\n\nvalue: `{l['value']}`")
        did = create_doc(a.url, token, nb, f"/{i:04d}-{safe}", md)
        if did:
            made += 1
            links.append(f"- [{l['kind']}: {l['value'][:70]}](siyuan://blocks/{did}) -> {l['owner']}")
    idx = create_doc(a.url, token, nb, f"/INDEX-{stamp}",
                     f"# AIYZEN-HUB {a.target}\n\nleads: {made}\n\n" + "\n".join(links))
    json.dump({"doc": idx, "notebook": nb, "leads": made}, open(os.path.join(d, "siyuan_doc.json"), "w"))
    print(f"siyuan: notebook={nb} docs={made} index={idx} (full directory feed)")
    return 0 if made else 3


if __name__ == "__main__":
    sys.exit(main())
