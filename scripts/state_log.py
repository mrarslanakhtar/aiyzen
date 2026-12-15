#!/usr/bin/env python3
"""state_log.py - shared state logger for AIYZEN skills.

Every test, from any hunt-* skill, writes one row here so coverage and the
post-hunt audit can see it.

Usage:
  python3 scripts/state_log.py init --target acme
  python3 scripts/state_log.py append --target acme --host api.acme.com \
      --endpoint /api/v2/users --class idor --identity user_b --result 200 \
      --level L3 --score 12 --evidence findings/idor-001.md
  python3 scripts/state_log.py finding --target acme --id idor-001 \
      --class idor --host api.acme.com --endpoint /api/v2/users \
      --severity high --status candidate --evidence findings/idor-001.md
  python3 scripts/state_log.py challenge --target acme --claim "..." --counter "..." --test "..."
  python3 scripts/state_log.py summary --target acme

Rows are tab separated and match what expansion-loop and what-did-imiss read:
  ts  level  host  family  endpoint  identity  result  score
"""
import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

FIELDS = ["ts", "level", "host", "family", "endpoint", "identity", "result", "score"]


def target_dir(base, target):
    return os.path.join(os.path.expanduser(base), target)


def ensure(path):
    os.makedirs(path, exist_ok=True)
    os.makedirs(os.path.join(path, "state"), exist_ok=True)
    os.makedirs(os.path.join(path, "findings"), exist_ok=True)


def cmd_init(args):
    d = target_dir(args.base, args.target)
    ensure(d)
    for name in ("loop.jsonl", "gaps.tsv", "rounds.tsv", "findings.jsonl"):
        p = os.path.join(d, "state", name)
        if not os.path.exists(p):
            open(p, "a", encoding="utf-8").close()
    print(d)
    return 0


def cmd_append(args):
    d = target_dir(args.base, args.target)
    ensure(d)
    row = [
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        args.level,
        args.host,
        args.klass or args.family or args.endpoint.split("?")[0].rsplit("/", 1)[0] or "/",
        args.endpoint,
        args.identity,
        str(args.result),
        str(args.score),
    ]
    if any("\t" in field for field in row):
        print("error: fields may not contain tabs", file=sys.stderr)
        return 3
    with open(os.path.join(d, "state", "loop.jsonl"), "a", encoding="utf-8") as fh:
        fh.write("\t".join(row) + "\n")
    print("\t".join(row))
    return 0


def _findings_lock(path):
    import fcntl
    fh = open(path + ".lock", "a+")
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def cmd_finding(args):
    d = target_dir(args.base, args.target)
    ensure(d)
    row = {
        "id": args.id,
        "class": args.klass,
        "host": args.host,
        "endpoint": args.endpoint,
        "identity": args.identity,
        "severity": args.severity,
        "status": args.status,
        "evidence": args.evidence,
        "preconditions": getattr(args, "preconditions", 0),
        "proof": getattr(args, "proof", "") or "",
        "novelty": getattr(args, "novelty", "") or "new",
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    fp = os.path.join(d, "state", "findings.jsonl")
    lk = _findings_lock(fp)
    try:
        with open(fp, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    finally:
        import fcntl
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    print(json.dumps(row, sort_keys=True))
    return 0


def cmd_close(args):
    """Close a finding in place (bounded exhaustion / kill-weak-fast)."""
    d = target_dir(args.base, args.target)
    path = os.path.join(d, "state", "findings.jsonl")
    if not os.path.exists(path):
        print("no findings to close", file=sys.stderr)
        return 3
    lk = _findings_lock(path)
    rows, found = [], False
    for line in open(path, encoding="utf-8"):
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            rows.append(line.rstrip("\n"))  # never drop malformed lines
            continue
        if row.get("id") == args.id:
            row["status"] = "closed"
            row["close_reason"] = args.reason
            found = True
        rows.append(row)
    if not found:
        import fcntl
        fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
        print(f"finding not found: {args.id}", file=sys.stderr)
        return 3
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write((row if isinstance(row, str) else json.dumps(row, sort_keys=True)) + "\n")
    os.replace(tmp, path)
    import fcntl
    fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    print(f"closed {args.id}: {args.reason}")
    return 0


def cmd_approve(args):
    d = target_dir(args.base, args.target)
    ensure(d)
    row = {"action": args.action, "by": args.by, "note": args.note,
           "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(os.path.join(d, "state", "approvals.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True))
    return 0


def cmd_challenge(args):
    d = target_dir(args.base, args.target)
    ensure(d)
    row = {
        "claim": args.claim,
        "counter_hypothesis": args.counter,
        "test": args.test,
        "result": args.result,
        "status": args.status,
        "evidence": args.evidence,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    with open(os.path.join(d, "state", "challenges.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True))
    return 0


def cmd_summary(args):
    d = target_dir(args.base, args.target)
    loop = os.path.join(d, "state", "loop.jsonl")
    rows = []
    if os.path.exists(loop):
        for line in open(loop, encoding="utf-8"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 8:
                rows.append(dict(zip(FIELDS, parts)))
    if not rows:
        print(f"no rows in {loop}")
        return 0
    print(f"target={args.target} rows={len(rows)}")
    print("by identity:", dict(Counter(r["identity"] for r in rows)))
    print("by result:", dict(Counter(r["result"] for r in rows)))
    print("by family:", dict(Counter(r["family"] for r in rows).most_common(10)))
    print("hosts:", len({r["host"] for r in rows}))
    print("endpoints:", len({r["endpoint"] for r in rows}))
    return 0


def main():
    ap = argparse.ArgumentParser(description="AIYZEN shared state logger")
    ap.add_argument("--base", default="~/recon", help="campaign base (default ~/recon)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("append")
    p.add_argument("--target", required=True)
    p.add_argument("--host", required=True)
    p.add_argument("--endpoint", required=True)
    p.add_argument("--family")
    p.add_argument("--class", dest="klass", default="")
    p.add_argument("--identity", default="anon")
    p.add_argument("--result", default="200")
    p.add_argument("--level", default="L3")
    p.add_argument("--score", type=float, default=0)
    p.add_argument("--evidence", default="")
    p.set_defaults(func=cmd_append)

    p = sub.add_parser("finding")
    p.add_argument("--target", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--class", dest="klass", required=True)
    p.add_argument("--host", required=True)
    p.add_argument("--endpoint", required=True)
    p.add_argument("--identity", default="anon")
    p.add_argument("--severity", default="medium")
    p.add_argument("--status", default="candidate")
    p.add_argument("--evidence", default="")
    p.add_argument("--preconditions", type=int, default=0)
    p.add_argument("--proof", default="")
    p.add_argument("--novelty", default="new")
    p.set_defaults(func=cmd_finding)

    p = sub.add_parser("challenge")
    p.add_argument("--target", required=True)
    p.add_argument("--claim", required=True)
    p.add_argument("--counter", required=True)
    p.add_argument("--test", required=True)
    p.add_argument("--result", default="open")
    p.add_argument("--status", default="open")
    p.add_argument("--evidence", default="")
    p.set_defaults(func=cmd_challenge)

    p = sub.add_parser("summary")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("close")
    p.add_argument("--target", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--reason", default="no_impact",
                   help="duplicate|weak|no_impact|dead|falsified")
    p.set_defaults(func=cmd_close)

    p = sub.add_parser("approve")
    p.add_argument("--target", required=True)
    p.add_argument("--action", required=True)
    p.add_argument("--by", default="operator")
    p.add_argument("--note", default="")
    p.set_defaults(func=cmd_approve)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
