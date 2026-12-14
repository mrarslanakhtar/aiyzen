#!/usr/bin/env python3
"""mcp_guard.py - keep the OpenCode MCP section in its working shape.

Why this exists
---------------
On 2026-12-14 a second writer restored an older copy of opencode.json at
16:00, and another edit at 16:02 re-added the dead entries. That reintroduced
`type: "http"` (invalid in OpenCode 2.5.x) plus servers that are gone
(trilium on 37840, silverbullet on 3001). OpenCode silently drops entries it
cannot normalise, so the MCP panel looked broken again.

This guard enforces only the MCP servers we actually run and leaves every
other part of the file untouched. It is idempotent: it writes only when the
MCP block drifted, always after taking a timestamped backup.

Canonical set
-------------
obsidian      local stdio (command list is preserved as-is)
burp          remote http://127.0.0.1:9876/mcp   (under mcp.servers.burp)
silverbullet  remote http://127.0.0.1:3000/.mcp

Removed on purpose
------------------
trilium          MCP disabled in the app, endpoints stale
silverbullet-web duplicate of silverbullet on the same port

Usage
-----
  python3 mcp_guard.py            # repair if drifted
  python3 mcp_guard.py --check    # exit 1 if drifted, write nothing
  python3 mcp_guard.py --status   # print current shape
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from datetime import datetime

CFG = os.environ.get("OPENCODE_CONFIG") or os.path.expanduser("~/.config/opencode/opencode.json")
LOG = os.path.expanduser("~/.local/share/opencode/mcp-guard.log")

BURP = {"type": "remote", "url": "http://127.0.0.1:9876/mcp", "enabled": True}
SILVERBULLET = {"type": "remote", "url": "http://127.0.0.1:3000/.mcp", "enabled": True}
REMOVE = ("trilium", "silverbullet-web")


def enforce(entry: dict, wanted: dict, label: str, notes: list[str]) -> None:
    """Set the fields we own, keep every other key the user may have added."""
    for key, value in wanted.items():
        if entry.get(key) != value:
            notes.append(f"{label}.{key}: {entry.get(key)!r} -> {value!r}")
            entry[key] = value


def log(line: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{stamp} {line}\n")
    except OSError:
        pass


def normalise(data: dict) -> tuple[dict, list[str]]:
    """Return (data, list of human readable drift notes)."""
    notes: list[str] = []
    mcp = data.setdefault("mcp", {})

    # 1. dead entries
    for key in REMOVE:
        if key in mcp:
            mcp.pop(key)
            notes.append(f"removed mcp.{key}")

    # 2. burp: keep the nested placement the server already accepts
    servers = mcp.get("servers")
    if not isinstance(servers, dict):
        servers = {}
        mcp["servers"] = servers
    burp = servers.get("burp")
    if not isinstance(burp, dict):
        servers["burp"] = dict(BURP)
        notes.append(f"mcp.servers.burp created (was {burp!r})")
    else:
        enforce(burp, BURP, "mcp.servers.burp", notes)
    # a top level duplicate would register the same server twice
    if "burp" in mcp:
        mcp.pop("burp")
        notes.append("removed duplicate top level mcp.burp")

    # 3. silverbullet: must be remote on the real port
    sb = mcp.get("silverbullet")
    if not isinstance(sb, dict):
        mcp["silverbullet"] = dict(SILVERBULLET)
        notes.append(f"mcp.silverbullet created (was {sb!r})")
    else:
        enforce(sb, SILVERBULLET, "mcp.silverbullet", notes)

    # 4. obsidian: local, enabled. Never touch its command list (vaults live there)
    obs = mcp.get("obsidian")
    if isinstance(obs, dict):
        if obs.get("type") != "local":
            obs["type"] = "local"
            notes.append("mcp.obsidian type set to local")
        if obs.get("enabled") is not True:
            obs["enabled"] = True
            notes.append("mcp.obsidian enabled")
    else:
        # the guard does not know the current vault list, so it cannot rebuild
        # this entry safely. Say so loudly instead of guessing.
        log("WARN mcp.obsidian is missing; restore it with vault_registry.py")

    return data, notes


def load() -> dict:
    with open(CFG, encoding="utf-8") as fh:
        return json.load(fh)


def main() -> int:
    check = "--check" in sys.argv
    status = "--status" in sys.argv

    if os.path.exists(os.path.expanduser("~/.config/opencode/mcp_guard.disabled")):
        if status:
            print("guard disabled by mcp_guard.disabled")
        return 0

    try:
        original = load()
    except FileNotFoundError:
        log("ERROR opencode.json missing")
        return 2
    except json.JSONDecodeError as exc:
        log(f"ERROR opencode.json is not valid JSON: {exc}")
        return 2

    desired, notes = normalise(json.loads(json.dumps(original)))

    if status:
        mcp = original.get("mcp", {})
        print("servers:", [k for k in mcp if k != "servers"])
        print("nested :", list((mcp.get("servers") or {}).keys()))
        print("drift  :", notes or "none")
        return 0

    if not notes:
        return 0

    if check:
        print("drift detected:", "; ".join(notes))
        return 1

    backup = f"{CFG}.bak-guard-{int(datetime.now().timestamp())}"
    try:
        shutil.copy2(CFG, backup)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(CFG), prefix=".opencode.json.")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(desired, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, CFG)
    except OSError as exc:
        log(f"ERROR could not repair config: {exc}")
        return 2

    log(f"repaired: {'; '.join(notes)} (backup {os.path.basename(backup)})")
    return 0


def watch() -> int:
    """Repair the config the moment another writer touches it (Linux inotify)."""
    import ctypes
    import ctypes.util
    import select
    import signal
    import struct
    import time

    IN_CLOSE_WRITE = 0x00000008
    IN_MOVED_TO = 0x00000080

    pidfile = os.path.expanduser("~/.local/share/opencode/mcp-guard.watch.pid")
    try:
        with open(pidfile, encoding="utf-8") as fh:
            pid = int(fh.read().strip())
        os.kill(pid, 0)
        print(f"watcher already running (pid {pid})")
        return 0
    except (OSError, ValueError):
        pass

    libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if fd < 0:
        log(f"ERROR inotify_init1 failed errno={ctypes.get_errno()}")
        return 2

    directory = os.path.dirname(CFG) or "."
    name = os.path.basename(CFG)
    wd = libc.inotify_add_watch(fd, directory.encode(), IN_CLOSE_WRITE | IN_MOVED_TO)
    if wd < 0:
        log(f"ERROR inotify_add_watch failed errno={ctypes.get_errno()}")
        return 2

    os.makedirs(os.path.dirname(pidfile), exist_ok=True)
    with open(pidfile, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))
    log(f"watcher started on {directory}/{name} (pid {os.getpid()})")

    def bye(*_args):
        try:
            os.unlink(pidfile)
        except OSError:
            pass
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, bye)
    signal.signal(signal.SIGINT, bye)

    while True:
        ready, _, _ = select.select([fd], [], [], 60)
        if not ready:
            continue
        try:
            data = os.read(fd, 4096)
        except BlockingIOError:
            continue
        offset = 0
        touched = False
        while offset + 16 <= len(data):
            _wd, _mask, _cookie, length = struct.unpack_from("iIII", data, offset)
            offset += 16 + length
            raw = data[offset - length:offset].split(b"\x00", 1)[0]
            if raw.decode(errors="replace") == name:
                touched = True
        if touched:
            time.sleep(0.4)  # let the other writer finish its rename/close
            main()


if __name__ == "__main__":
    if "--watch" in sys.argv:
        sys.exit(watch())
    sys.exit(main())
