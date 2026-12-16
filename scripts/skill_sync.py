#!/usr/bin/env python3
"""skill_sync.py - make the Obsidian vault update itself when a skill ends.

A skill's "## HANDOFF (mandatory)" must update the hub. To make that automatic
(not remembered), this syncs the vault for every campaign whose state changed
since the last sync, and writes a stamp (state/vault_sync.json). The vault-autosync
plugin runs `--auto` on every session idle, so the hub is always fresh without
being asked. `vault_guard.py` reads the stamp to fail the NEXT skill run with a
hint if a sync was ever skipped.

    python3 skill_sync.py --auto                 # sync all dirty campaigns
    python3 skill_sync.py --target acme --base ~/recon --vault /path/to/vault
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SYNC = os.path.join(SCRIPTS, "obsidian_sync.py")
REG = os.path.join(HOME, ".local/share/opencode/vault-sync.json")
STAMP = "vault_sync.json"
SKIP = {STAMP, ".DS_Store", "category_loop.json", "lead_status.jsonl", "rounds.json", "hub_digest.json",
        "brain_brief.json",
        "hub_feeder.log", "hub_feeder.pid", "sync.log", "hub.duckdb", "hub.kuzu", "hub.sqlite",
        "top_issues.json", "leads.jsonl", "lead_graph.json", "lead_clusters.json",
        "hackmap_workspace.json", "neo4j_paths.json", "lead_categories.jsonl",
        "lead_directions.jsonl", "escalations.jsonl", "escalation_queue.jsonl",
        "doctrine.log", "index.html", "dashboard.html", "lead_graph.html", ".hub_all_stamp"}
STATE_SUBS = ("state", "recon", "urls", "mine", "audit", "findings", "evidence", "10_reports", "00_memory")
SIG_SKIP = ("ADVISOR_LIVE.md", "DIRECTION_LOG.md")


def signature(d):
    h = hashlib.sha256()
    for sub in STATE_SUBS:
        base = os.path.join(d, sub)
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            # raw extraction/download trees do not drive vault notes; walking
            # state/apps (134k files) and */raw on every idle cycle was pure
            # I/O + CPU for no content change
            rel = os.path.relpath(root, d)
            if rel == "state/apps" or rel == "raw" or rel.endswith(os.sep + "raw") or (os.sep + "raw" + os.sep) in rel:
                _dirs[:] = []
                continue
            _dirs[:] = [x for x in _dirs if x != "raw" and not (rel == "state" and x == "apps")]
            for f in sorted(files):
                if f in SKIP or f in SIG_SKIP:
                    continue
                p = os.path.join(root, f)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                h.update(f"{p}\0{int(st.st_mtime)}\0{st.st_size}\n".encode())
    for f in ("hosts.txt", "hosts_all.txt"):
        p = os.path.join(d, f)
        if os.path.isfile(p):
            st = os.stat(p)
            h.update(f"{p}\0{int(st.st_mtime)}\0{st.st_size}\n".encode())
    return h.hexdigest()


def stamp_path(d):
    return os.path.join(d, "state", STAMP)


def read_stamp(d):
    try:
        return json.load(open(stamp_path(d), encoding="utf-8"))
    except Exception:
        return {}


def write_stamp(d, target):
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    data = {"target": target, "sig": signature(d),
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    json.dump(data, open(stamp_path(d), "w", encoding="utf-8"), indent=2)
    return data


def discover():
    """Map target -> {campaign, base, target, vault} for every campaign that has a vault."""
    out = {}
    rec = os.path.join(HOME, "recon")
    if os.path.isdir(rec):
        for e in sorted(os.listdir(rec)):
            d = os.path.join(rec, e)
            if not os.path.isdir(d):
                continue
            real = os.path.realpath(d)
            cands = []
            for base in (real, os.path.dirname(real), os.path.dirname(os.path.dirname(real))):
                cands += glob.glob(os.path.join(base, "*_obsidian_vault"))
                cands += glob.glob(os.path.join(base, "03_vaults", "*_obsidian_vault"))
            cands = [c for c in cands if os.path.isdir(os.path.join(c, ".obsidian"))]
            def _rank(c):
                b = os.path.basename(c).lower()
                return (0 if b.startswith(e.lower() + "_") else 1, len(c))
            vault = min(cands, key=_rank) if cands else None
            if vault:
                out[e] = {"campaign": d, "base": rec, "target": e, "vault": vault}
    if os.path.isfile(REG):
        try:
            for k, v in json.load(open(REG, encoding="utf-8")).items():
                if not isinstance(v, dict) or not v.get("campaign"):
                    continue
                v = dict(v)
                v.setdefault("target", k)
                v.setdefault("base", os.path.dirname(os.path.realpath(v["campaign"])))
                v.setdefault("vault", os.path.join(v["campaign"], "03_vaults", f"{k}_obsidian_vault"))
                out[k] = v
        except Exception:
            pass
    return out


def sync_one(c):
    d = c["campaign"]
    vault, target = c["vault"], c["target"]
    base = c.get("base") or os.path.dirname(os.path.realpath(d))
    if not os.path.isdir(os.path.join(d, "state")) and not os.path.isfile(os.path.join(d, "hosts.txt")):
        return "skip"
    before = read_stamp(d).get("sig")
    now = signature(d)
    if before == now:
        return "clean"
    r = subprocess.run([sys.executable, SYNC, "--target", target, "--vault", vault, "--base", base],
                       capture_output=True, text=True)
    if r.returncode == 0:
        write_stamp(d, target)
        return "synced"
    return f"error({r.returncode})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--vault")
    a = ap.parse_args()
    if a.target:
        camp = None
        if a.vault:
            camp = {"campaign": os.path.join(os.path.expanduser(a.base), a.target),
                    "base": os.path.expanduser(a.base), "target": a.target,
                    "vault": os.path.expanduser(a.vault)}
        else:
            _d = os.path.join(os.path.expanduser(a.base), a.target)
            _disc = discover().get(a.target, {})
            _v = _disc.get("vault") or ""
            if os.path.isdir(os.path.join(_d, "state")) and not (
                    _v and os.path.realpath(_v).startswith(os.path.dirname(os.path.realpath(_d)) + os.sep)):
                _cands = [os.path.join(os.path.dirname(os.path.realpath(_d)), "03_vaults", a.target + "_obsidian_vault"),
                          os.path.join(os.path.realpath(_d), "03_vaults", a.target + "_obsidian_vault")]
                _v = next((c for c in _cands if os.path.isdir(c)), _v)
                camp = {"campaign": _d, "base": os.path.expanduser(a.base), "target": a.target,
                        "vault": _v or os.path.join(os.path.realpath(_d), a.target + "_obsidian_vault")}
            else:
                camp = _disc or None
        if not camp:
            print(f"unknown target: {a.target}"); return 2
        res1 = sync_one(camp)
        print(res1)
        return 1 if str(res1).startswith("error") else 0
    camps = discover()
    res = {}
    for t, c in camps.items():
        res[t] = sync_one(c)
    failed = [t for t, r in res.items() if str(r).startswith("error")]
    if failed:
        print(f"skill_sync: {len(failed)} target(s) failed: {', '.join(failed)}")
        return 1
    if not a.auto:
        for t, s in res.items():
            print(f"{t}: {s}")
    dirty = [t for t, s in res.items() if s.startswith("synced") or s.startswith("error")]
    if dirty:
        print(f"vault synced: {', '.join(dirty)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
