#!/usr/bin/env python3
"""chain_log.py - append-only attack-chain ledger for the arsenal engine.

A chain is a sequence of findings where the output of one finding is the input
of the next. Co-located findings are not a chain.

Usage:
  python3 scripts/chain_log.py init --target acme
  python3 scripts/chain_log.py add --target acme --id C1 --name "info leak to API access" \
      --nodes F1,F2 --edges F1>F2 --status candidate --impact "tenant data read" \
      --evidence findings/F1.md,findings/F2.md
  python3 scripts/chain_log.py update --target acme --id C1 --status confirmed \
      --transition "F1 leaked token is accepted by F2" --evidence findings/F2.md
  python3 scripts/chain_log.py summary --target acme
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

STATUS = {"candidate", "testing", "confirmed", "inferred", "blocked", "dead"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def path(base, target):
    return os.path.join(os.path.expanduser(base), target, "state", "chains.jsonl")


def load(path_):
    rows = []
    if os.path.exists(path_):
        for line in open(path_, encoding="utf-8"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def save(path_, rows):
    os.makedirs(os.path.dirname(path_), exist_ok=True)
    with open(path_, "w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True) + "\n")


def cmd_init(args):
    p = path(args.base, args.target)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "a", encoding="utf-8").close()
    print(p)
    return 0


def cmd_add(args):
    p = path(args.base, args.target)
    rows = load(p)
    if any(r.get("id") == args.id for r in rows):
        print(f"chain id already exists: {args.id}", file=sys.stderr)
        return 3
    nodes = [n.strip() for n in args.nodes.split(",") if n.strip()]
    edges = [e.strip() for e in args.edges.split(",") if e.strip()] if args.edges else []
    for edge in edges:
        if ">" not in edge:
            print(f"edge must look like A>B: {edge}", file=sys.stderr)
            return 3
        a, b = [x.strip() for x in edge.split(">", 1)]
        if a not in nodes or b not in nodes:
            print(f"edge endpoint not in nodes: {edge}", file=sys.stderr)
            return 3
    row = {
        "id": args.id,
        "name": args.name,
        "nodes": nodes,
        "edges": edges,
        "status": args.status,
        "score": args.score,
        "impact": args.impact or "",
        "root_cause": args.root_cause or "",
        "root_cause_family": args.root_cause_family or "",
        "kill_potential": args.kill_potential,
        "next_question": args.next_question or "",
        "transition": args.transition or "",
        "evidence": [x.strip() for x in (args.evidence or "").split(",") if x.strip()],
        "created": now(),
        "updated": now(),
    }
    rows.append(row)
    save(p, rows)
    print(json.dumps(row, sort_keys=True))
    return 0


def cmd_update(args):
    p = path(args.base, args.target)
    rows = load(p)
    found = None
    for row in rows:
        if row.get("id") == args.id:
            found = row
            break
    if not found:
        print(f"chain not found: {args.id}", file=sys.stderr)
        return 3
    for field in ("status", "score", "impact", "transition", "name", "root_cause", "root_cause_family", "kill_potential", "next_question"):
        value = getattr(args, field, None)
        if value is not None:
            found[field] = value
    if args.evidence:
        existing = set(found.get("evidence") or [])
        existing.update(x.strip() for x in args.evidence.split(",") if x.strip())
        found["evidence"] = sorted(existing)
    found["updated"] = now()
    save(p, rows)
    print(json.dumps(found, sort_keys=True))
    return 0


def cmd_summary(args):
    p = path(args.base, args.target)
    rows = load(p)
    counts = {}
    for row in rows:
        counts[row.get("status", "candidate")] = counts.get(row.get("status", "candidate"), 0) + 1
    print(f"target={args.target} chains={len(rows)} status={counts}")
    for row in rows:
        print(f"{row.get('id')} [{row.get('status')}] score={row.get('score')} kill={row.get('kill_potential')} "
              f"{row.get('name')} | root={row.get('root_cause_family')} | {row.get('transition', '')}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="attack-chain ledger")
    ap.add_argument("--base", default="~/recon")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("add")
    p.add_argument("--target", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--nodes", required=True)
    p.add_argument("--edges", default="")
    p.add_argument("--status", choices=sorted(STATUS), default="candidate")
    p.add_argument("--score", type=float, default=0)
    p.add_argument("--impact", default="")
    p.add_argument("--root-cause", default="")
    p.add_argument("--root-cause-family", default="")
    p.add_argument("--kill-potential", type=int, default=0)
    p.add_argument("--next-question", default="")
    p.add_argument("--transition", default="")
    p.add_argument("--evidence", default="")
    p.set_defaults(func=cmd_add)
    p = sub.add_parser("update")
    p.add_argument("--target", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--name")
    p.add_argument("--status", choices=sorted(STATUS))
    p.add_argument("--score", type=float)
    p.add_argument("--impact")
    p.add_argument("--root-cause")
    p.add_argument("--root-cause-family")
    p.add_argument("--kill-potential", type=int)
    p.add_argument("--next-question")
    p.add_argument("--transition")
    p.add_argument("--evidence", default="")
    p.set_defaults(func=cmd_update)
    p = sub.add_parser("summary")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_summary)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
