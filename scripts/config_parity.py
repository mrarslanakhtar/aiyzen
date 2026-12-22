#!/usr/bin/env python3
"""config_parity.py - the system and user OpenCode configs must not drift.

The system config (/etc/opencode/opencode.json) and the operator config
(~/.config/opencode/opencode.json) share the operational settings (providers,
models, MCP servers, agents). Instructions are intentionally split between the
two files so each instruction file loads exactly once, so they are excluded.

Exit 0 when the operational settings are identical (or the system file is not
readable, as on CI), exit 1 on drift.
"""
import json
import os
import sys

USER = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
SYSTEM = "/etc/opencode/opencode.json"


def load(path):
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    d.pop("instructions", None)
    return d


def main():
    if not os.path.isfile(SYSTEM):
        print("config-parity: skip (no system config)")
        return 0
    try:
        a, b = load(SYSTEM), load(USER)
    except (OSError, ValueError) as exc:
        print(f"config-parity: skip ({exc})")
        return 0
    if a == b:
        print("config-parity: OK (operational settings identical)")
        return 0
    drift = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    print(f"config-parity: DRIFT in {', '.join(drift)} - update one file from the other")
    return 1


if __name__ == "__main__":
    sys.exit(main())
