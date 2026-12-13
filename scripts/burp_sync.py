#!/usr/bin/env python3
"""burp_sync.py - feed Burp proxy history into AIYZEN-HUB as leads.

Burp Suite exposes proxy history over its MCP server (default http://127.0.0.1:9876/mcp).
This pulls recent HTTP history, keeps only in-scope hosts, writes the raw entries and
unique URLs under the campaign, then feeds AIYZEN-HUB (leads -> graph -> hubs).

    python3 burp_sync.py --target kraken --scope kraken.com --max 400
    python3 burp_sync.py --target kraken --auto      # scope from scope list, run every round

Enable auto-approve in Burp's MCP tab for unattended runs.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request

MCP = os.environ.get("BURP_MCP", "http://127.0.0.1:9876/mcp")
S = os.path.dirname(os.path.abspath(__file__))


def rpc(method, params=None, session=None, notify=False):
    body = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        body["params"] = params
    if not notify:
        body["id"] = 1
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        headers["Mcp-Session-Id"] = session
    req = urllib.request.Request(MCP, data=json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        sid = r.headers.get("Mcp-Session-Id") or session
        raw = r.read().decode(errors="replace")
    return sid, raw


def parse_result(raw):
    # response may be one JSON-RPC object (possibly multi-line), or SSE lines
    objs = []
    whole = raw.strip()
    if whole.startswith("{"):
        try:
            objs.append(json.loads(whole))
        except json.JSONDecodeError:
            pass
    if not objs:
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                line = line[5:].strip()
            if not line.startswith("{"):
                continue
            try:
                objs.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    out = []
    dec = json.JSONDecoder()
    for o in objs:
        res = o.get("result", {})
        for c in (res.get("content", []) if isinstance(res, dict) else []):
            txt = c.get("text", "").strip()
            try:
                v = json.loads(txt)
                out.extend(v if isinstance(v, list) else [v])
                continue
            except Exception:
                pass
            i = 0
            while i < len(txt):
                while i < len(txt) and txt[i] in " \r\n\t,":
                    i += 1
                if i >= len(txt):
                    break
                try:
                    v, i = dec.raw_decode(txt, i)
                    out.extend(v if isinstance(v, list) else [v])
                except Exception:
                    i += 1
    return out


def host_of(entry):
    req = entry.get("request", "")
    m = re.search(r"^Host:\s*([^\r\n]+)", req, re.M | re.I)
    line = req.split("\r\n", 1)[0] if req else ""
    path = line.split(" ")[1] if " " in line else ""
    host = (m.group(1).split(":")[0].strip().lower() if m else "")
    return host, path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--scope", required=True, help="comma list of in-scope domains")
    ap.add_argument("--max", type=int, default=400)
    ap.add_argument("--feed", action="store_true", help="run hub feed after syncing")
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target)
    scopes = [s.strip().lower() for s in a.scope.split(",") if s.strip()]
    if not os.path.isdir(d):
        print(f"no campaign {d}", file=sys.stderr)
        return 2
    try:
        sid, _ = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                   "clientInfo": {"name": "aiyzen-hub", "version": "1"}})
        rpc("notifications/initialized", {}, session=sid, notify=True)
    except Exception as e:
        print(f"MCP init failed: {e}", file=sys.stderr)
        return 3
    raw_dir = os.path.join(d, "state", "burp", "raw")
    os.makedirs(raw_dir, exist_ok=True)
    urls_file = os.path.join(d, "urls", "clean.txt")
    os.makedirs(os.path.dirname(urls_file), exist_ok=True)
    seen = set()
    if os.path.isfile(urls_file):
        seen = {l.strip() for l in open(urls_file, encoding="utf-8", errors="replace")}
    got = kept = 0
    for off in range(0, a.max, 100):
        try:
            _, raw = rpc("tools/call", {"name": "get_proxy_http_history",
                                        "arguments": {"count": 100, "offset": off}}, session=sid)
        except Exception as e:
            print(f"history page {off} failed: {e}", file=sys.stderr)
            break
        batch = parse_result(raw)
        if not batch:
            break
        for e in batch:
            got += 1
            host, path = host_of(e)
            if not any(host == s or host.endswith("." + s) for s in scopes):
                continue
            url = f"https://{host}{path}"
            json.dump(e, open(os.path.join(raw_dir, re.sub(r"[^a-z0-9]+", "_", url.lower())[:120] + ".json"), "w"), indent=2)
            if url not in seen:
                seen.add(url)
                with open(urls_file, "a", encoding="utf-8") as fh:
                    fh.write(url + "\n")
                kept += 1
    print(f"burp sync: scanned {got}, new in-scope urls {kept}")
    if a.feed and kept:
        subprocess.run([sys.executable, os.path.join(S, "hub_leads.py"), "--target", a.target, "--force"], capture_output=True)
        subprocess.run([sys.executable, os.path.join(S, "hub_all.py"), "--target", a.target], capture_output=True)
        print("hub fed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
