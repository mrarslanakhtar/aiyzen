#!/usr/bin/env python3
"""peer_brain_sync.py - bi-directional brain sync between one campaign and an
external peer brain (for example an ARTEX task directory), with per-task
isolation.

Every campaign keeps its own state, vault and brain DBs; this script only ever
reads/writes:
  - inside the campaign of --target (state/, vault/)
  - inside the peer task directory of the SAME target (<peer_dir>/<peer_subdir>/)

Config (per campaign, optional): <campaign>/state/peer_sync.json
  {"peer": "artex",
   "peer_dir": "/home/arslan/ARTEX/data/tasks/9",
   "peer_subdir": "kraken",
   "peer_leads": "lead-brain/lead_db.jsonl",
   "push": true, "pull": true}

Push: state files + vault Targets/ + Brain notes (live DB binaries are never
copied) into the peer snapshot. Pull: peer lead DB delta vs our brain, written
to state/peer_sync/delta_latest.jsonl, and new in-scope hosts appended to
frontier.jsonl (deduped).

    python3 peer_brain_sync.py --target kraken
    python3 peer_brain_sync.py --target kraken --peer-dir /path/to/task --dry-run
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
STATE_FILES = ("leads.jsonl", "findings.jsonl", "escalations.jsonl",
               "escalation_ladder.json", "chains.jsonl", "top_issues.json")
BRAIN_SKIP = {"hub.duckdb", "hub.kuzu", "hub.sqlite", ".tmp_csv", ".brain.lock", ".signature"}


def now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def find_vault(campaign, target):
    for cand in (os.path.join(os.path.dirname(os.path.realpath(campaign)), "03_vaults", target + "_obsidian_vault"),
                 os.path.join(campaign, "03_vaults", target + "_obsidian_vault"),
                 os.path.join(campaign, target + "_obsidian_vault")):
        if os.path.isdir(cand):
            return cand
    return ""


def load_cfg(campaign, target, a):
    p = os.path.join(campaign, "state", "peer_sync.json")
    cfg = {"peer": "peer", "peer_dir": "", "peer_subdir": target,
           "peer_leads": "lead-brain/lead_db.jsonl", "push": True, "pull": True}
    if os.path.isfile(p):
        try:
            cfg.update({k: v for k, v in json.load(open(p)).items() if v not in (None, "")})
        except Exception as e:
            raise SystemExit(f"bad peer_sync.json: {e}")
    if a.peer_dir:
        cfg["peer_dir"] = a.peer_dir
    if a.peer_subdir:
        cfg["peer_subdir"] = a.peer_subdir
    if a.push_only:
        cfg["pull"] = False
    if a.pull_only:
        cfg["push"] = False
    return cfg


def guard(peer_dir, peer_subdir, target):
    """Per-task isolation: the peer dir must exist and the snapshot subdir must
    not escape it or point into another campaign."""
    pd = os.path.realpath(os.path.expanduser(peer_dir))
    if not os.path.isdir(pd):
        raise SystemExit(f"peer dir not found: {pd}")
    sub = os.path.realpath(os.path.join(pd, peer_subdir))
    if not (sub == pd or sub.startswith(pd + os.sep)):
        raise SystemExit(f"peer subdir escapes the peer dir: {sub}")
    recon = os.path.realpath(os.path.join(HOME, "recon"))
    if sub.startswith(recon + os.sep) and os.path.basename(sub) != target:
        raise SystemExit(f"refusing: peer snapshot points at another campaign ({sub})")
    return pd, sub


def rsync(src, dst, dry, excludes=()):
    cmd = ["rsync", "-a"]
    for e in excludes:
        cmd += ["--exclude", e]
    cmd += [src, dst]
    if dry:
        cmd.insert(2, "-n")
    return subprocess.run(cmd, capture_output=True, text=True).returncode


def push(log, campaign, vault, peer_snapshot, dry):
    st = os.path.join(campaign, "state")
    dst_state = os.path.join(peer_snapshot, "01_recon", "state")
    os.makedirs(dst_state, exist_ok=True)
    files = [os.path.join(st, f) for f in STATE_FILES if os.path.isfile(os.path.join(st, f))]
    if files:
        rc = rsync_many(files, dst_state + os.sep, dry)
        log(f"push: state {len(files)} files rc={rc}")
    if vault and os.path.isdir(os.path.join(vault, "Targets")):
        dst_v = os.path.join(peer_snapshot, "03_vaults", os.path.basename(vault), "Targets")
        os.makedirs(dst_v, exist_ok=True)
        rc = rsync(os.path.join(vault, "Targets") + os.sep, dst_v + os.sep, dry)
        log(f"push: vault Targets rc={rc}")
    if vault and os.path.isdir(os.path.join(vault, "Brain")):
        dst_b = os.path.join(peer_snapshot, "03_vaults", os.path.basename(vault), "Brain")
        os.makedirs(dst_b, exist_ok=True)
        rc = rsync(os.path.join(vault, "Brain") + os.sep, dst_b + os.sep, dry, excludes=sorted(BRAIN_SKIP))
        log(f"push: Brain notes rc={rc}")


def rsync_many(files, dst, dry):
    cmd = ["rsync", "-a"] + (["-n"] if dry else []) + files + [dst]
    return subprocess.run(cmd, capture_output=True, text=True).returncode


def pull(log, campaign, peer_dir, cfg, dry):
    st = os.path.join(campaign, "state")
    lp = os.path.join(peer_dir, cfg["peer_leads"])
    if not os.path.isfile(lp):
        log(f"pull: no peer leads at {lp}")
        return
    try:
        scope = json.load(open(os.path.join(st, "scope.json")))
    except Exception:
        scope = {}
    doms = set()

    def walk(x):
        if isinstance(x, (str, int, float)):
            doms.update(re.findall(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", str(x).lower()))
        elif isinstance(x, dict):
            [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
    walk(scope.get("in_scope") or scope)

    ours = set()
    for fn, fields in (("leads.jsonl", ("value",)), ("findings.jsonl", ("host", "id", "fid"))):
        p = os.path.join(st, fn)
        if not os.path.isfile(p):
            continue
        for l in open(p, encoding="utf-8", errors="replace"):
            try:
                d = json.loads(l)
            except Exception:
                continue
            blob = " ".join(str(d.get(f) or "") for f in fields).lower()
            ours.update(re.findall(r"[a-z0-9.-]+\.[a-z]{2,}", blob))
    fp = os.path.join(st, "frontier.jsonl")
    have = set()
    if os.path.isfile(fp):
        for l in open(fp):
            try:
                have.add(json.loads(l).get("host"))
            except Exception:
                pass
    recs = []
    for l in open(lp, encoding="utf-8", errors="replace"):
        try:
            recs.append(json.loads(l))
        except Exception:
            pass
    delta, added = [], []
    ts = now()
    out_fp = None if dry else open(fp, "a")
    try:
        for r in recs:
            blob = (str(r.get("host") or "") + " " + str(r.get("url") or "") + " " + str(r.get("title") or "")).lower()
            hs = set(re.findall(r"[a-z0-9.-]+\.[a-z]{2,}", blob))
            if hs & ours:
                continue
            delta.append(r)
            for h in sorted(hs):
                if h in have:
                    continue
                if any(h == d or h.endswith("." + d) for d in doms):
                    if out_fp:
                        out_fp.write(json.dumps({"host": h, "source": f"{cfg['peer']}-sync", "ts": ts, "next_skill": "host-coverage"}) + "\n")
                    have.add(h)
                    added.append(h)
    finally:
        if out_fp:
            out_fp.close()
    sd = os.path.join(st, "peer_sync")
    os.makedirs(sd, exist_ok=True)
    _dp = os.path.join(sd, "delta_latest.jsonl")
    _txt = "".join(json.dumps(r) + "\n" for r in delta)
    try:
        _same = open(_dp, encoding="utf-8").read() == _txt
    except OSError:
        _same = False
    if not _same:
        with open(_dp, "w") as f:
            f.write(_txt)
    log(f"pull: {len(recs)} peer records, delta {len(delta)}, new in-scope hosts {len(added)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--peer-dir")
    ap.add_argument("--peer-subdir")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--push-only", action="store_true")
    ap.add_argument("--pull-only", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    campaign = os.path.join(os.path.expanduser(a.base), a.target)
    if not os.path.isdir(os.path.join(campaign, "state")):
        raise SystemExit(f"no campaign state at {campaign}")
    vault = find_vault(campaign, a.target)
    cfg = load_cfg(campaign, a.target, a)
    if not cfg["peer_dir"]:
        raise SystemExit("no peer_dir: pass --peer-dir or write state/peer_sync.json")
    peer_dir, peer_snapshot = guard(cfg["peer_dir"], cfg["peer_subdir"], a.target)

    sd = os.path.join(campaign, "state", "peer_sync")
    os.makedirs(sd, exist_ok=True)
    logp = os.path.join(sd, "sync.log")

    def log(msg):
        line = f"{now()} {msg}"
        if not a.dry_run:
            with open(logp, "a") as f:
                f.write(line + "\n")
        if not a.quiet:
            print(line)

    log(f"tick start peer={cfg['peer']} snapshot={peer_snapshot} dry={a.dry_run}")
    if cfg.get("push", True):
        push(log, campaign, vault, peer_snapshot, a.dry_run)
    if cfg.get("pull", True):
        pull(log, campaign, peer_dir, cfg, a.dry_run)
    log("tick complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
