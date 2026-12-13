#!/usr/bin/env python3
"""Watchdog: find leads that lost their pursuer, and say what to launch next.

The failure it exists for: a fact lands (a lead), no intent ever picks it up, or
an intent probes once and stops. Nothing automatic notices, so the lead dies and
only a human watching the feed saves it.

One pass per run, so cron or a loop can call it. Read-only by default: it writes
a launch queue, it does not create intents.

    python3 watchdog.py --dir <target_dir>
    python3 watchdog.py --artex-url http://127.0.0.1:8787 --task 7 --token <jwt>
    python3 watchdog.py --dir <dir> --check
"""
import argparse
import json
import os
import re
import sys
import urllib.request

ANGLES = ["extension", "path construction", "content echo", "encoding", "actor",
          "entry point", "protocol", "host", "state", "timing", "parameter",
          "dependency", "execution order", "trust assumption"]
OPEN = {"", "open", "lead", "candidate", "pending", "untested", "in_progress", "started", "running"}
# A conclusive end, not merely a finished run. "done" means the intent stopped,
# which is exactly what this tool must catch when it stopped after one attempt.
DONE = {"confirmed", "closed", "dead", "filed", "paid", "reported", "submitted",
        "false-positive", "rejected", "duplicate", "gated", "hard-gate"}
ID_KEYS = ("id", "intent_id", "node_id", "fact_id", "lead_id", "key", "value")
STATUS_KEYS = ("status", "state", "phase", "verdict")
TEXT_KEYS = ("text", "summary", "title", "description", "content", "payload", "value")
PARENT_KEYS = ("parent_id", "parent", "intent_id", "node_id", "source_id")


def rows(path):
    out = []
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            line = line.strip()
            if line and not line.startswith("#"):
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        out.append({"id": parts[0], "status": parts[1]})
    except OSError:
        pass
    return out


def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode() or "{}")


def from_artex(url, task, token):
    records = []
    for path, kind in (("/api/exploration/intents", "intent"),
                       ("/api/exploration/nodes", "node"),
                       ("/api/exploration/findings", "finding")):
        try:
            data = get(f"{url}{path}?task={task}", token)
        except Exception:
            continue
        items = data if isinstance(data, list) else (data.get("items") or data.get("intents") or data.get("nodes") or [])
        for it in items:
            if isinstance(it, dict):
                it["_kind"] = kind
                records.append(it)
    return records


def from_dir(d):
    records = []
    for rel, kind in (("state/loop.jsonl", "intent"), ("state/intents.jsonl", "intent"),
                      ("state/facts.jsonl", "fact"), ("audit/followups.jsonl", "lead"),
                      ("state/recon/triggers.jsonl", "lead"),
                      ("state/findings.jsonl", "finding")):
        for r in rows(os.path.join(d, rel)):
            r["_kind"] = kind
            r["_source"] = rel
            records.append(r)
    return records


def norm(r):
    def first(keys, default=""):
        for k in keys:
            if r.get(k) not in (None, ""):
                return r[k]
        return default
    return {
        "id": str(first(ID_KEYS, "")).strip(),
        "kind": r.get("_kind", "record"),
        "status": str(first(STATUS_KEYS, "")).strip().lower(),
        "text": str(first(TEXT_KEYS, ""))[:400],
        "parent": str(first(PARENT_KEYS, "")).strip(),
        "attempts": r.get("attempts") if isinstance(r.get("attempts"), int) else None,
        "premise": str(first(("premise", "angle", "mutation"), "")).strip(),
        "source": r.get("_source", "api"),
        "owner": str(r.get("owner") or r.get("_owner") or "").strip(),
    }


def analyse(records):
    rs = [norm(r) for r in records if norm(r)["id"]]
    by_id = {r["id"]: r for r in rs}
    intents = [r for r in rs if r["kind"] == "intent"]
    leads = [r for r in rs if r["kind"] in ("fact", "lead", "node")]

    # which records are named by an intent (parent pointer or text mention)
    referenced = set()
    for i in intents:
        if i["parent"]:
            referenced.add(i["parent"])
        for m in re.findall(r"\b(\d{2,})\b", i["text"]):
            referenced.add(m)

    findings = {r["id"] for r in rs if r["kind"] == "finding"}

    orphans, shallow = [], []
    for l in leads:
        if l["status"] in DONE:
            continue
        if l["id"] not in referenced:
            orphans.append(l)
    for i in intents:
        if i["status"] in DONE:
            continue
        if i["attempts"] is not None and i["attempts"] > 1:
            continue
        # an intent with no attempts recorded is a one-shot too
        if i["id"] in findings:
            continue
        shallow.append(i)

    def angle(seed):
        import hashlib
        h = int(hashlib.sha1(seed.encode()).hexdigest(), 16)
        return ANGLES[h % len(ANGLES)]

    launch = []
    for l in orphans:
        owner = l["owner"] or "escalation-on-landing"
        kind = "recon-reentry" if "triggers" in l.get("source", "") else "orphan-lead"
        launch.append({"type": kind, "lead": l["id"], "angle": angle(l["id"]),
                       "owner": owner,
                       "reason": "new surface with no intent pursuing it",
                       "text": l["text"]})
    for i in shallow:
        launch.append({"type": "single-attempt", "lead": i["id"], "angle": angle(i["id"] + "x"),
                       "owner": "escalation-on-landing",
                       "reason": f"intent tried {i['attempts'] if i['attempts'] is not None else 1}x and stopped",
                       "text": i["text"]})
    return orphans, shallow, launch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None)
    ap.add_argument("--artex-url", default=None)
    ap.add_argument("--task", default=None)
    ap.add_argument("--token", default=os.environ.get("ARTEX_TOKEN", ""))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.dir and not (a.artex_url and a.task):
        print("need --dir or --artex-url + --task", file=sys.stderr)
        return 2

    records = []
    outdir = a.dir or "."
    if a.artex_url:
        records += from_artex(a.artex_url.rstrip("/"), a.task, a.token)
        outdir = os.path.join(a.dir or ".", "audit")
    if a.dir:
        records += from_dir(os.path.abspath(a.dir))
        outdir = os.path.join(os.path.abspath(a.dir), "audit")

    orphans, shallow, launch = analyse(records)
    os.makedirs(outdir, exist_ok=True)
    tsv = os.path.join(outdir, "watchdog.tsv")
    q = os.path.join(outdir, "watchdog-launch.jsonl")
    with open(tsv, "w", encoding="utf-8") as fh:
        fh.write("type\tlead\tangle\towner\treason\n")
        for x in launch:
            fh.write(f"{x['type']}\t{x['lead']}\t{x['angle']}\t{x['owner']}\t{x['reason']}\n")
    with open(q, "w", encoding="utf-8") as fh:
        for x in launch:
            fh.write(json.dumps(x) + "\n")

    print(f"records={len(records)} orphans={len(orphans)} single_attempt={len(shallow)} launch={len(launch)}")
    for x in launch[:10]:
        print(f"  {x['type']} {x['lead']}: mutate {x['angle']} -> {x['owner']}")
    if a.check and launch:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
