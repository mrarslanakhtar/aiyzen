#!/usr/bin/env python3
"""caido_history.py - read captured traffic from the Caido GraphQL API.

The engine needs a headless way to ask "what did the proxy see" without a human
opening the UI. Uses the OAuth token saved by `caido-mcp-server login`.

Usage:
  python3 caido_history.py --count
  python3 caido_history.py --list --limit 20 [--json]
"""
import argparse
import glob
import json
import os
import sys
import urllib.request

HOME = os.path.expanduser("~")


def token_for(url: str) -> str | None:
    host = url.split("://", 1)[-1].rstrip("/").replace(":", "_").replace("/", "_")
    for path in sorted(glob.glob(os.path.join(HOME, ".caido-mcp", "tokens", f"{host}-*.json"))):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        tok = data.get("accessToken") or data.get("access_token")
        if tok:
            return tok
    return os.environ.get("CAIDO_ACCESS_TOKEN")


def gql(url, token, query):
    req = urllib.request.Request(
        url.rstrip("/") + "/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        body = json.loads(r.read().decode())
    if body.get("errors"):
        raise RuntimeError(body["errors"][0].get("message", "graphql error"))
    return body.get("data") or {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=os.environ.get("CAIDO_URL", "http://127.0.0.1:8081"))
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    token = token_for(a.url)
    if not token:
        print("no Caido token: run `caido-mcp-server login` with CAIDO_URL first", file=sys.stderr)
        return 2

    if a.count:
        data = gql(a.url, token, "{ requests { count { value } } }")
        print(data["requests"]["count"]["value"])
        return 0

    data = gql(a.url, token,
               f"{{ requests(first:{a.limit}) {{ edges {{ node {{ id method host path }} }} }} }}")
    rows = [e["node"] for e in data["requests"]["edges"]]
    if a.json:
        print(json.dumps(rows))
    else:
        for r in rows:
            print(f'{r["id"]}\t{r["method"]}\t{r["host"]}{r["path"]}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
