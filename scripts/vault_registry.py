#!/usr/bin/env python3
"""vault_registry.py - keep the multivault layout from drifting.

One project, one vault is a rule; this makes it mechanical. For every project
vault it (1) ensures a real .obsidian dir + graph.json, (2) builds that vault's
own vault-graph.json + gaps (own graph, not a shared one), (3) registers it in
the obsidian-mcp config AND the Obsidian app registry so ALL vaults show up,
(4) validates that no registered path is dead (a dead path kills the whole MCP
server, not just one vault), and (5) detects duplicate vaults per project.

Usage:
  # ensure + register everything discovered under project roots
  python3 vault_registry.py --scan ~/kraken --scan ~/rapyd --ensure --register

  # explicit list (id=path like obsidian-mcp)
  python3 vault_registry.py --vault kraken=/path/vault --ensure --register

  # read the currently configured MCP vaults and just validate/rebuild graphs
  python3 vault_registry.py --from-config --ensure

Exit 0 when every vault is isolated, has a graph, and every registered path exists.
Exit 1 when a dead path, a duplicate, or a missing .obsidian is found and not fixed.
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
OPENCODE = os.path.expanduser("~/.config/opencode/opencode.json")
OBSIDIAN_APP = os.path.expanduser("~/.config/obsidian/obsidian.json")
GRAPH_TEMPLATE = {
    "colorGroups": [
        {"query": "path:\"Work Hub\"", "color": {"a": 1, "rgb": 0xD4AC0D}},
        {"query": "path:Parts", "color": {"a": 1, "rgb": 0x8E44AD}},
        {"query": "path:Skills", "color": {"a": 1, "rgb": 0x7F8C8D}},
        {"query": "path:\"Root Causes\"", "color": {"a": 1, "rgb": 0xE67E22}},
        {"query": "path:Findings", "color": {"a": 1, "rgb": 0xB03A2E}},
        {"query": "path:Assets", "color": {"a": 1, "rgb": 0x2E6DA4}},
        {"query": "path:Identities", "color": {"a": 1, "rgb": 0xCA6F1E}},
        {"query": "path:Sessions", "color": {"a": 1, "rgb": 0x1E8449}},
        {"query": "path:Evidence", "color": {"a": 1, "rgb": 0x16A085}},
    ],
    "showTags": True, "showArrow": True,
}


def log(m):
    print(m)


def read_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}


def write_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    bak = f"{p}.bak-vaultreg-{int(datetime.now().timestamp())}"
    if os.path.exists(p):
        open(bak, "w", encoding="utf-8").write(open(p, encoding="utf-8").read())
    tmp = p + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), indent=2)
    json.load(open(tmp, encoding="utf-8"))  # validate
    os.replace(tmp, p)
    return bak


def derive_id(path):
    name = os.path.basename(path.rstrip("/"))
    for suf in ("_obsidian_vault", "-vault", "_vault"):
        if name.endswith(suf):
            return name[:-len(suf)]
    return name


def project_dir(path):
    p = os.path.abspath(path)
    parent = os.path.dirname(p)
    if os.path.basename(parent) in ("03_vaults", "vaults"):
        return os.path.dirname(parent)
    return parent


def discover(dirs):
    found = {}
    for root in dirs:
        root = os.path.expanduser(root)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, _ in os.walk(root):
            depth = dirpath[len(root):].count(os.sep)
            if depth > 4:
                dirnames[:] = []
                continue
            base = os.path.basename(dirpath)
            if base in ("node_modules", ".git", "09_archives", "archives", ".stale"):
                dirnames[:] = []
                continue
            if ".obsidian" in dirnames or base.endswith(("_obsidian_vault", "-vault")):
                # a vault is a dir that has .obsidian OR ends with the suffix
                if dirpath != root and (os.path.isdir(os.path.join(dirpath, ".obsidian"))
                                        or os.path.basename(dirpath).endswith(("_obsidian_vault", "-vault"))):
                    found[derive_id(dirpath)] = dirpath
                    dirnames[:] = []  # do not descend into a vault
    return found


def ensure_vault(path):
    ok = True
    if not os.path.isdir(path):
        log(f"  DEAD PATH: {path}")
        return False
    obs = os.path.join(path, ".obsidian")
    if not os.path.isdir(obs):
        os.makedirs(obs, exist_ok=True)
        log(f"  created {obs}")
    app = os.path.join(obs, "app.json")
    if not os.path.exists(app):
        open(app, "w").write("{}\n")
    gj = os.path.join(obs, "graph.json")
    if not os.path.exists(gj):
        json.dump(GRAPH_TEMPLATE, open(gj, "w"), indent=2)
        log(f"  wrote graph template {gj}")
    # build this vault's own graph
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "vault_graph.py"), "--vault", path],
                       capture_output=True, text=True)
    line = [l for l in r.stdout.splitlines() if l.startswith("nodes=")]
    log(f"  graph: {line[0] if line else 'FAILED'}")
    if "dangling=" in (line[0] if line else "") and "gaps=0" not in (line[0] if line else ""):
        ok = True  # gaps are tracked, not fatal here
    name = os.path.basename(path.rstrip("/"))
    if not name.endswith(("_obsidian_vault", "-vault")):
        log(f"  WARN: {name} does not end with _obsidian_vault (registered projects may keep their name)")
    return ok


def mcp_ids(cmd):
    ids = {}
    for i, tok in enumerate(cmd):
        if tok == "--vault" and i + 1 < len(cmd) and "=" in cmd[i + 1]:
            k, v = cmd[i + 1].split("=", 1)
            ids[k] = v
    return ids


def register(vaults, opencode_path=OPENCODE, obsidian_path=OBSIDIAN_APP):
    oc = read_json(opencode_path)
    cmd = (oc.get("mcp", {}).get("obsidian", {}) or {}).get("command", [])
    if not cmd:
        log("register: no obsidian MCP command found; skipping MCP")
        cmd = ["obsidian-mcp", "serve"]
    cur = mcp_ids(cmd)
    changed = False
    for vid, path in vaults.items():
        if vid not in cur:
            cmd += ["--vault", f"{vid}={path}"]
            changed = True
            log(f"  MCP += {vid}")
        elif cur[vid] != path:
            cmd = [f"{vid}={path}" if t == f"{vid}={cur[vid]}" else t for t in cmd]
            changed = True
            log(f"  MCP ~ {vid} -> {path}")
    if changed:
        oc.setdefault("mcp", {}).setdefault("obsidian", {})["command"] = cmd
        oc.setdefault("mcp", {})
        oc["mcp"].setdefault("silverbullet", {"type": "http", "url": "http://127.0.0.1:3000/.mcp", "enabled": True})
        oc["mcp"].setdefault("silverbullet-desktop", {"type": "http", "url": "http://127.0.0.1:3001/.mcp", "enabled": True})
        write_json(opencode_path, oc)
    # Obsidian app registry
    ob = read_json(obsidian_path)
    if ob is not None:
        vaults_map = ob.setdefault("vaults", {})
        ts = int(datetime.now().timestamp() * 1000)
        changed2 = False
        path_to_key = {os.path.abspath(v.get("path", "")): k for k, v in vaults_map.items()}
        for vid, path in vaults.items():
            apath = os.path.abspath(path)
            if apath in path_to_key:
                continue  # already visible in the app under some key
            key = f"{vid}-vault" if not vid.endswith(("-vault", "_vault")) else vid
            if key not in vaults_map:
                vaults_map[key] = {"path": path, "ts": ts}
                path_to_key[apath] = key
                changed2 = True
                log(f"  Obsidian += {key}")
            elif vaults_map[key].get("path") != path:
                vaults_map[key]["path"] = path
                vaults_map[key]["ts"] = ts
                changed2 = True
                log(f"  Obsidian ~ {key} -> {path}")
        if changed2:
            write_json(obsidian_path, ob)
    return cmd


def main():
    ap = argparse.ArgumentParser(description="keep the multivault layout from drifting")
    ap.add_argument("--vault", action="append", default=[], help="id=path (repeatable)")
    ap.add_argument("--scan", action="append", default=[], help="project root to scan (repeatable)")
    ap.add_argument("--from-config", action="store_true")
    ap.add_argument("--ensure", action="store_true", help="create .obsidian/graph + build each project's graph")
    ap.add_argument("--register", action="store_true", help="register in MCP + Obsidian app")
    a = ap.parse_args()

    vaults = {}
    if a.from_config:
        oc = read_json(OPENCODE)
        cmd = (oc.get("mcp", {}).get("obsidian", {}) or {}).get("command", [])
        vaults.update(mcp_ids(cmd))
    for spec in a.vault:
        if "=" in spec:
            k, v = spec.split("=", 1)
            vaults[k] = os.path.expanduser(v)
    vaults.update(discover(a.scan))

    # reconcile: if a discovered path is already registered under another id,
    # keep that id (vault dir name often differs from the MCP id)
    oc0 = read_json(OPENCODE)
    cmd0 = (oc0.get("mcp", {}).get("obsidian", {}) or {}).get("command", [])
    rev = {os.path.abspath(v): k for k, v in mcp_ids(cmd0).items()}
    for vid, path in list(vaults.items()):
        apath = os.path.abspath(path)
        if apath in rev and rev[apath] != vid:
            del vaults[vid]
            vaults[rev[apath]] = path

    if not vaults:
        log("no vaults given (use --vault id=path, --scan DIR, or --from-config)")
        return 2

    problems = 0
    log(f"vaults: {len(vaults)}")
    for vid, path in sorted(vaults.items()):
        log(f"[{vid}] {path}")
        if a.ensure:
            if not ensure_vault(path):
                problems += 1
        else:
            if not os.path.isdir(path):
                log("  DEAD PATH"); problems += 1
            elif not os.path.isdir(os.path.join(path, ".obsidian")):
                log("  no .obsidian"); problems += 1

    # duplicate detection: >1 vault in the same project dir
    byproj = {}
    for vid, path in vaults.items():
        byproj.setdefault(project_dir(path), []).append((vid, path))
    for proj, items in byproj.items():
        if len(items) > 1:
            log(f"DUPLICATE vaults under {proj}: {[v for v,_ in items]}")
            log("  keep the richest, archive the rest (recoverable move), never merge targets")
            problems += 1

    # dead path in current MCP config
    oc = read_json(OPENCODE)
    cmd = (oc.get("mcp", {}).get("obsidian", {}) or {}).get("command", [])
    dead = [f"{k}={v}" for k, v in mcp_ids(cmd).items() if not os.path.isdir(v)]
    if dead:
        log(f"DEAD MCP PATHS (kill the whole server): {dead}")
        problems += 1

    if a.register:
        log("registering:")
        register(vaults)

    log(f"problems={problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
