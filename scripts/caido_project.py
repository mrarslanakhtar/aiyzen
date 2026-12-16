#!/usr/bin/env python3
"""caido_project.py - ensure the Caido instance has a selected project.

A headless Caido instance with no project answers proxy requests with
"Could not acquire a connection to the database", and the MCP server can only
read history from a selected project. This makes the instance usable without a
human opening the UI.

Usage:
  python3 caido_project.py [--url http://127.0.0.1:8081] [--name aizen] [--json]

Auth: reads the OAuth token saved by `caido-mcp-server login` under
~/.caido-mcp/tokens/. That token is also what the MCP server uses.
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
    pattern = os.path.join(HOME, ".caido-mcp", "tokens", f"{host}-*.json")
    for path in sorted(glob.glob(pattern)):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        tok = data.get("accessToken") or data.get("access_token")
        if tok:
            return tok
    env = os.environ.get("CAIDO_ACCESS_TOKEN")
    return env or None


def gql(url: str, token: str, query: str) -> dict:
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
    ap.add_argument("--name", default=os.environ.get("CAIDO_PROJECT", "aizen"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    token = token_for(a.url)
    if not token:
        print("no Caido token: run `caido-mcp-server login` with CAIDO_URL first", file=sys.stderr)
        return 2

    projects = gql(a.url, token, "{ projects { id name } }").get("projects") or []
    match = next((p for p in projects if p["name"] == a.name), None)
    created = False
    if not match:
        data = gql(a.url, token,
                   f'mutation {{ createProject(input:{{name:"{a.name}", temporary:false, compressed:false}}) '
                   f'{{ project {{ id name }} }} }}')
        match = data["createProject"]["project"]
        created = True
    gql(a.url, token, f'mutation {{ selectProject(id:"{match["id"]}") {{ __typename }} }}')

    out = {"project": match, "created": created, "selected": True,
           "projects": [p["name"] for p in projects] + ([a.name] if created else [])}
    print(json.dumps(out) if a.json else f"caido project: {match['name']} ({match['id']}) selected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
