#!/usr/bin/env python3
"""knowledge.py - cross-campaign memory: was this shape tried before?

Indexes every finding across every campaign under the base directory by
(class, endpoint-shape) so the engine does not re-run a dead end it already killed
on another engagement, and so a win on one target teaches the next.

Usage:
  python3 scripts/knowledge.py --base ~/recon                 # summarize the corpus
  python3 scripts/knowledge.py --base ~/recon --class idor --endpoint /api/user/123
  python3 scripts/knowledge.py --base ~/recon --json
"""
import argparse
import glob
import json
import os
import re
import sys


def endpoint_shape(ep):
    ep = str(ep or "")
    ep = re.sub(r"/\d+", "/{id}", ep)
    ep = re.sub(r"/[0-9a-fA-F-]{16,}", "/{uuid}", ep)
    ep = re.sub(r"\?.*$", "", ep)
    return ep or "/"


def load_findings(d):
    rows = []
    p = os.path.join(d, "state", "findings.jsonl")
    if os.path.isfile(p):
        for line in open(p, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def scan(base):
    corpus = []
    for d in glob.glob(os.path.join(os.path.expanduser(base), "*")):
        if not os.path.isdir(d):
            continue
        target = os.path.basename(d)
        for f in load_findings(d):
            corpus.append({
                "target": target,
                "class": f.get("class"),
                "shape": endpoint_shape(f.get("endpoint")),
                "status": f.get("status"),
                "severity": f.get("severity"),
            })
    return corpus


def lookup(corpus, klass=None, endpoint=None):
    shape = endpoint_shape(endpoint) if endpoint else None
    out = []
    for r in corpus:
        if klass and str(r.get("class", "")).lower() != klass.lower():
            continue
        if shape and r.get("shape") != shape:
            continue
        out.append(r)
    return out


def render(base, limit=12):
    corpus = scan(base)
    if not corpus:
        return "PRIOR KNOWLEDGE: none recorded yet."
    # count confirmed vs killed per (class, shape)
    agg = {}
    for r in corpus:
        key = (r.get("class"), r.get("shape"))
        a = agg.setdefault(key, {"confirmed": 0, "killed": 0, "targets": set()})
        if r.get("status") == "confirmed":
            a["confirmed"] += 1
        elif r.get("status") in ("dead", "rejected", "closed"):
            a["killed"] += 1
        a["targets"].add(r.get("target"))
    lines = ["PRIOR KNOWLEDGE (shapes seen across engagements; do not re-run dead ends):"]
    for (cls, shape), a in sorted(agg.items(), key=lambda kv: -(kv[1]["confirmed"] * 2 + kv[1]["killed"]))[:limit]:
        lines.append(f"- {cls} {shape}: {a['confirmed']} confirmed, {a['killed']} killed on {len(a['targets'])} target(s)")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="cross-campaign finding memory")
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--class", dest="klass")
    ap.add_argument("--endpoint")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    corpus = scan(args.base)
    if args.json or args.klass or args.endpoint:
        rows = lookup(corpus, args.klass, args.endpoint)
        print(json.dumps({"count": len(rows), "matches": rows[:50]}, indent=2, sort_keys=True))
    else:
        print(f"corpus: {len(corpus)} findings across campaigns")
        print(render(args.base))
    return 0


if __name__ == "__main__":
    sys.exit(main())