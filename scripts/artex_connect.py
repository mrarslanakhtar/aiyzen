#!/usr/bin/env python3
"""artex_connect.py - optionally register the ARTEX engine as an MCP server.

AIYZEN can run standalone; with ARTEX present it can also drive it over MCP. This
adds (or removes) a remote `artex` MCP entry in the opencode config, with a backup
and JSON validation. Idempotent.

    python3 artex_connect.py --url http://127.0.0.1:8787/mcp [--token JWT]
    python3 artex_connect.py --remove
"""
import argparse
import json
import os
import time

CFG = os.path.expanduser("~/.config/opencode/opencode.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8787/mcp")
    ap.add_argument("--token", default=os.environ.get("ARTEX_TOKEN", ""))
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    if not os.path.isfile(CFG):
        print(f"no config at {CFG}; run the AIYZEN bootstrap first", flush=True)
        return 2
    bak = f"{CFG}.bak-artex-{int(time.time())}"
    open(bak, "w").write(open(CFG).read())
    cfg = json.load(open(CFG))
    mcp = cfg.setdefault("mcp", {})
    if a.remove:
        mcp.pop("artex", None)
        print("artex MCP removed")
    else:
        entry = {"type": "remote", "url": a.url, "enabled": True}
        if a.token:
            entry["headers"] = {"Authorization": "Bearer " + a.token}
        mcp["artex"] = entry
        print(f"artex MCP registered -> {a.url}")
    tmp = CFG + ".tmp"
    json.dump(cfg, open(tmp, "w"), indent=2)
    json.load(open(tmp))  # validate
    os.replace(tmp, CFG)
    print(f"backup: {bak}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
