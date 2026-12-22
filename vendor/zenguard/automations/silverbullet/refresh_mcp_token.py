#!/usr/bin/env python3
"""Keep the OpenCode -> SilverBullet MCP bearer fresh.

SilverBullet 3.0 issues a 1 hour access token plus a refresh token. OpenCode's
remote MCP entry uses a static Authorization header, so this script refreshes
the token, rewrites ~/.config/silverbullet/mcp_token, patches the header in both
OpenCode config files, and asks the running service to reload configuration.

Safe to run from cron every 20 minutes. It is idempotent and never restarts the
harness.
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import http.cookiejar

STATE = os.path.expanduser("~/tools/sb2/mcp_oauth.json")
TOKEN_FILE = os.path.expanduser("~/.config/silverbullet/mcp_token")
CONFIGS = [os.path.expanduser("~/.config/opencode/opencode.json"),
           os.path.expanduser("~/.config/opencode/opencode.jsonc")]
URL = "http://127.0.0.1:3000/.auth/mcp/token"


def post(fields):
    body = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "aiyzen-mcp-refresh/1.0",
    })
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def patch_configs(token):
    changed = False
    for path in CONFIGS:
        if not os.path.exists(path):
            continue
        try:
            data = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        mcp = data.get("mcp") or {}
        entry = mcp.get("silverbullet")
        if not isinstance(entry, dict):
            continue
        want = {"type": "remote", "url": "http://127.0.0.1:3000/.mcp",
                "enabled": True, "oauth": False,
                "headers": {"Authorization": f"Bearer {token}"}}
        if entry != {**entry, **want}:
            entry.update(want)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
                fh.write("\n")
            os.replace(tmp, path)
            os.chmod(path, 0o600)
            changed = True
    return changed


def main():
    try:
        state = json.load(open(STATE))
    except (OSError, ValueError):
        print("no oauth state; run sb_oauth.py first", file=sys.stderr)
        return 2
    status, body = post({
        "grant_type": "refresh_token",
        "refresh_token": state["refresh_token"],
        "client_id": state["client_id"],
        "resource": state.get("resource", "http://127.0.0.1:3000/.mcp"),
    })
    if status != 200:
        print(f"refresh failed: {status} {str(body)[:200]}", file=sys.stderr)
        return 1
    token = body["access_token"]
    state.update({
        "access_token": token,
        "refresh_token": body.get("refresh_token") or state["refresh_token"],
        "expires_at": int(time.time()) + int(body.get("expires_in", 3600)),
    })
    with open(STATE, "w") as fh:
        json.dump(state, fh, indent=2)
    os.chmod(STATE, 0o600)
    with open(TOKEN_FILE, "w") as fh:
        fh.write(token)
    os.chmod(TOKEN_FILE, 0o600)
    changed = patch_configs(token)
    print(f"token refreshed, expires_at={state['expires_at']}, config_changed={changed}")
    if changed:
        oc = next((c for c in (os.path.expanduser("~/.opencode/bin/opencode"),
                               "/usr/local/bin/opencode") if os.path.exists(c)),
                  shutil.which("opencode"))
        if oc:
            try:
                subprocess.run([oc, "reload"], capture_output=True, text=True, timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                pass  # the token is already on disk; the next opencode start reads it
    return 0


if __name__ == "__main__":
    sys.exit(main())
