#!/usr/bin/env python3
"""siyuan_sync.py - feed AIYZEN-HUB leads into SiYuan (Obsidian/Notion-like app).

Creates a notebook per target and one doc per lead cluster from state/leads.jsonl +
state/lead_graph.json, using the SiYuan kernel API with an API token.

    python3 siyuan_sync.py --target kraken [--url http://127.0.0.1:6806 --token TOK]
"""
import argparse
import json
import os
import sys
import time
import urllib.request


def call(url, token, path, payload):
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Authorization": "Token " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.loads(r.read().decode() or "{}")
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def token_from_container(container="siyuan"):
    try:
        out = os.popen(f"docker exec {container} sh -lc 'cat /siyuan/workspace/conf/conf.json' 2>/dev/null").read()
        return json.loads(out).get("api", {}).get("token", "")
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--url", default=os.environ.get("SIYUAN_URL", "http://127.0.0.1:6806"))
    ap.add_argument("--token", default=os.environ.get("SIYUAN_TOKEN", ""))
    a = ap.parse_args()
    token = a.token or token_from_container()
    if not token:
        print("no SiYuan token (set SIYUAN_TOKEN or expose conf)", file=sys.stderr)
        return 2
    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    leads = []
    p = os.path.join(d, "leads.jsonl")
    if not os.path.isfile(p):
        print("no leads.jsonl", file=sys.stderr)
        return 2
    for line in open(p, encoding="utf-8", errors="replace"):
        try:
            leads.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    leads.sort(key=lambda l: -l.get("priority", 0))
    # markdown digest
    by_kind = {}
    for l in leads:
        by_kind[l["kind"]] = by_kind.get(l["kind"], 0) + 1
    md = [f"# AIYZEN-HUB · {a.target}", "", f"Total leads: {len(leads)}", "",
          "## By kind", ""] + [f"- {k}: {v}" for k, v in sorted(by_kind.items(), key=lambda x: -x[1])]
    md += ["", "## Top leads", ""] + [f"- [{l['priority']}] {l['kind']}: `{l['value']}` -> {l['owner']}" for l in leads[:200]]
    nb = call(a.url, token, "/api/notebook/createNotebook", {"name": f"AIYZEN-HUB {a.target}"})
    notebook = nb.get("data", {}).get("notebook", {}).get("id")
    if not notebook:
        print(f"notebook create failed: {nb}", file=sys.stderr)
        return 3
    time.sleep(1.5)
    path = f"/AIYZEN-HUB {a.target} {int(time.time())}"
    r = {}
    for _ in range(4):
        r = call(a.url, token, "/api/filetree/createDocWithMd",
                 {"notebook": notebook, "path": path, "markdown": "\n".join(md)})
        if r.get("code") == 0:
            break
        time.sleep(2)
    try:
        json.dump({"doc": r.get("data"), "notebook": notebook}, open(os.path.join(d, "siyuan_doc.json"), "w"))
    except Exception:
        pass
    print(f"siyuan sync: notebook={notebook} doc_code={r.get('code')} leads={len(leads)} msg={r.get('msg')}")
    return 0 if r.get("code") == 0 else 3


if __name__ == "__main__":
    sys.exit(main())
