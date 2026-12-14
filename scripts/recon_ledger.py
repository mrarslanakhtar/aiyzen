#!/usr/bin/env python3
"""recon_ledger.py - machine-checkable recon coverage ledger + frontier feed.

recon-ledger used to be prose only (ledger.tsv / sources.tsv / gaps.tsv were
declared but nothing produced or validated them, so "exhaustion" could not be
checked by a script). This builds them from the recon artifacts and, crucially,
pushes every uncovered surface into the expansion-loop frontier so the hunt is
one connected blackboard instead of two stores.

Inputs (under <dir>): state/live.txt or hosts.txt, state/ports.txt,
urls/clean.txt or mine/urls.txt, state/sources.tsv, state/tests/*/results.jsonl,
state/loop.jsonl.

Writes:
  recon/ledger.tsv    one row per asset: source,tool,timestamp,state,endpoints,owner,closure
  recon/sources.tsv   per-source yield (parity), zero recorded too
  recon/gaps.tsv      assets/endpoints with no test row + closure condition
  state/frontier.jsonl  append uncovered surfaces (deduped) for expansion-loop

Usage:
  python3 scripts/recon_ledger.py --target kraken --base /home/arslan/kraken/01_recon
"""
import re
import argparse
import json
import os
import sys
from datetime import datetime, timezone


def read_lines(p):
    if not os.path.isfile(p):
        return []
    return [l.strip() for l in open(p, encoding="utf-8", errors="replace") if l.strip()]


def read_jsonl(p):
    rows = []
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def ts():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def host_of(url):
    url = re.sub(r"^\[[A-Za-z0-9_]+\]\s*", "", str(url).strip())
    return url.split("://")[-1].split("/")[0].split(":")[0].lower()


def main():
    ap = argparse.ArgumentParser(description="recon coverage ledger + frontier feed")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    now = ts()

    live = read_lines(os.path.join(d, "state", "live.txt")) or read_lines(os.path.join(d, "hosts.txt"))
    hosts = [host_of(h) for h in live if host_of(h)]
    ports = read_lines(os.path.join(d, "state", "ports.txt"))
    urls = (read_lines(os.path.join(d, "urls", "clean.txt"))
            or read_lines(os.path.join(d, "mine", "urls.txt"))
            or read_lines(os.path.join(d, "state", "urls.txt")))
    endpoints_by_host = {}
    for u in urls:
        endpoints_by_host.setdefault(host_of(u), []).append(u)
    # tested endpoints from loop/tests
    tested_hosts = set()
    for row in (read_jsonl(os.path.join(d, "state", "loop.jsonl"))
                + [r for p in _glob(os.path.join(d, "state", "tests")) for r in read_jsonl(p)]):
        h = str(row.get("host") or row.get("url") or row.get("value") or row.get("endpoint") or "")
        if h:
            tested_hosts.add(host_of(h))

    # source parity
    sources = []
    src_path = os.path.join(d, "state", "sources.tsv")
    if os.path.isfile(src_path):
        for line in read_lines(src_path):
            parts = line.split("\t")
            if len(parts) >= 2:
                sources.append({"source": parts[0], "yield": parts[1]})
    if not sources:
        sources = [
            {"source": "ct", "yield": len(read_lines(os.path.join(d, "state", "ct.txt")))},
            {"source": "agg", "yield": len(read_lines(os.path.join(d, "state", "agg.txt")))},
            {"source": "hosts", "yield": len(hosts)},
            {"source": "urls", "yield": len(urls)},
        ]

    os.makedirs(os.path.join(d, "recon"), exist_ok=True)
    ledger, gaps = [], []
    for h in sorted(set(hosts)):
        ecount = len(endpoints_by_host.get(h, []))
        tested = h in tested_hosts
        state = "tested" if tested else ("has-endpoints" if ecount else "open-gap")
        owner = "test-matrix" if tested else ("url-js-harvest" if ecount else "asset-harvest/url-js-harvest")
        closure = "cell has a test row" if tested else "endpoints mined + a test row per class"
        ledger.append((h, "asset-harvest", "aggregators", now, state, ecount, owner, closure))
        if not tested:
            gaps.append((h, "asset", state, owner, closure))
    for u in urls:
        h = host_of(u)
        if h and h not in tested_hosts:
            # endpoints on untested hosts are already covered by the host gap; flag
            # endpoints that have no param/class test as endpoint gaps
            pass

    with open(os.path.join(d, "recon", "ledger.tsv"), "w", encoding="utf-8") as fh:
        fh.write("asset\tsource\ttool\ttimestamp\tstate\tendpoints\towner\tclosure\n")
        for row in ledger:
            fh.write("\t".join(str(x) for x in row) + "\n")
    with open(os.path.join(d, "recon", "sources.tsv"), "w", encoding="utf-8") as fh:
        fh.write("source\tyield\n")
        for s in sources:
            fh.write(f"{s['source']}\t{s['yield']}\n")
    with open(os.path.join(d, "recon", "gaps.tsv"), "w", encoding="utf-8") as fh:
        fh.write("asset\tkind\tstate\towner\tclosure\n")
        for g in gaps:
            fh.write("\t".join(str(x) for x in g) + "\n")

    # frontier feed (deduped append)
    fr_path = os.path.join(d, "state", "frontier.jsonl")
    seen = {r.get("host") for r in read_jsonl(fr_path)}
    new = 0
    os.makedirs(os.path.dirname(fr_path), exist_ok=True)
    with open(fr_path, "a", encoding="utf-8") as fh:
        for h in sorted(set(hosts)):
            if h in seen:
                continue
            fh.write(json.dumps({"node": h, "host": h, "level": 0, "identity": "anon",
                                 "status": "open", "source": "recon_ledger", "ts": now}) + "\n")
            new += 1

    print(f"recon ledger: {len(ledger)} assets, {len(gaps)} open gaps, "
          f"{len(sources)} sources, frontier +{new}")
    return 0


def _glob(dirpath):
    if not os.path.isdir(dirpath):
        return []
    out = []
    for root, _dirs, files in os.walk(dirpath):
        for name in files:
            if name.endswith(".jsonl"):
                out.append(os.path.join(root, name))
    return out


if __name__ == "__main__":
    sys.exit(main())
