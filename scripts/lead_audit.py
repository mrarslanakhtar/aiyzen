#!/usr/bin/env python3
"""Find leads that were tried once and abandoned.

The failure this exists for, from a live campaign: an intent probes a promising
lead once, does not succeed, and moves on. The lead is neither proven nor closed,
and only a human watching the feed notices. That is churn, not testing.

This reads the campaign's own state and writes:

    audit/stale_leads.tsv   one row per abandoned lead, with the next angle
    audit/relaunch.tsv      same rows, ready to become intents

Read-only. No network.

    python3 lead_audit.py --dir <target_dir> [--check]
"""
import argparse
import hashlib
import json
import os
import re
import sys

ANGLES = ["extension", "path construction", "content echo", "encoding", "actor",
          "entry point", "protocol", "host", "state", "timing", "parameter",
          "dependency", "execution order", "trust assumption"]

OPEN = {"", "open", "lead", "candidate", "pending", "untested", "in_progress", "started"}
DONE = {"confirmed", "closed", "dead", "done", "filed", "paid", "reported", "submitted",
        "false-positive", "rejected", "duplicate", "gated", "hard-gate"}

ID_KEYS = ("id", "node", "intent", "intent_id", "lead", "lead_id", "finding", "key")
STATUS_KEYS = ("status", "state", "phase", "verdict")
ATTEMPT_KEYS = ("attempts", "tries", "loops", "count")
PREMISE_KEYS = ("premise", "last_premise", "angle", "mutation")


def rows(path):
    out = []
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                # tolerate a TSV line
                parts = line.split("\t")
                if len(parts) >= 2:
                    out.append({"id": parts[0], "status": parts[1]})
    except OSError:
        pass
    return out


def first(row, keys, default=""):
    for k in keys:
        if k in row and row[k] not in (None, ""):
            return row[k]
    return default


def analyse(d):
    leads = {}
    for rel in ("state/loop.jsonl", "state/intents.jsonl", "audit/followups.jsonl",
                "state/findings.jsonl"):
        for row in rows(os.path.join(d, rel)):
            lid = str(first(row, ID_KEYS, "")).strip()
            if not lid:
                continue
            status = str(first(row, STATUS_KEYS, "")).strip().lower()
            entry = leads.setdefault(lid, {"id": lid, "status": status, "attempts": 0,
                                           "premises": [], "source": rel,
                                           "owner": str(first(row, ("owner", "skill"), ""))})
            if status:
                entry["status"] = status
            n = first(row, ATTEMPT_KEYS, None)
            if isinstance(n, int):
                entry["attempts"] = max(entry["attempts"], n)
            elif isinstance(n, list):
                entry["attempts"] = max(entry["attempts"], len(n))
            else:
                entry["attempts"] += 1
            pr = str(first(row, PREMISE_KEYS, "")).strip()
            if pr and pr not in entry["premises"]:
                entry["premises"].append(pr)

    stale = []
    for lid, e in leads.items():
        if e["status"] in DONE:
            continue
        if e["status"] not in OPEN and e["status"]:
            continue
        if e["attempts"] > 1:
            continue
        h = int(hashlib.sha1(lid.encode()).hexdigest(), 16)
        last = e["premises"][-1] if e["premises"] else ""
        choices = [a for a in ANGLES if a != last]
        e["next_angle"] = choices[h % len(choices)]
        stale.append(e)
    stale.sort(key=lambda x: x["id"])
    return stale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    if not os.path.isdir(d):
        print(f"no such dir: {d}", file=sys.stderr)
        return 2

    stale = analyse(d)
    outdir = os.path.join(d, "audit")
    os.makedirs(outdir, exist_ok=True)
    tsv = os.path.join(outdir, "stale_leads.tsv")
    relaunch = os.path.join(outdir, "relaunch.tsv")
    with open(tsv, "w", encoding="utf-8") as fh:
        fh.write("id\tstatus\tattempts\tlast_premise\tnext_angle\towner\tsource\n")
        for e in stale:
            fh.write(f"{e['id']}\t{e['status']}\t{e['attempts']}\t"
                     f"{e['premises'][-1] if e['premises'] else ''}\t{e['next_angle']}\t"
                     f"{e['owner']}\t{e['source']}\n")
    with open(relaunch, "w", encoding="utf-8") as fh:
        for e in stale:
            fh.write(f"relaunch\t{e['id']}\tmutate {e['next_angle']}\t"
                     f"escalation-on-landing\tone attempt is not a test\n")

    print(f"stale leads: {len(stale)} -> {tsv}")
    for e in stale[:10]:
        print(f"  {e['id']}: tried {e['attempts']}x, next angle {e['next_angle']}")
    if a.check and stale:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
