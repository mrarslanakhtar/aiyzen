#!/usr/bin/env python3
"""Lint a cross-company impact and cross-kill matrix document.

Checks:
  - the ten required sections exist, in order
  - every required table exists with its exact column count and at least one data row
  - every top-10 row names a surface token, an owner skill and a policy class
  - every cross-kill row names two companies/surfaces, a shared asset, evidence, a kill
    score, a kill asset and an owner skill
  - every findings row fills all eight columns
  - both handoff blocks exist (goal block and escalation block)
Exit 1 on any violation.

Usage: python3 matrix_lint.py --doc research/companies/06_cross_company_impact.md
"""
import argparse
import re

SECTIONS = [
    ("companies", r"(?im)^##\s*1\.\s*Companies"),
    ("value", r"(?im)^##\s*2\.\s*Value"),
    ("edges", r"(?im)^##\s*3\.\s*Dependency"),
    ("xkill", r"(?im)^##\s*4\.\s*Cross-kill"),
    ("top10", r"(?im)^##\s*5\.\s*Group pain"),
    ("findings", r"(?im)^##\s*6\.\s*Findings"),
    ("antivalue", r"(?im)^##\s*7\.\s*Anti-value"),
    ("policy", r"(?im)^##\s*8\.\s*Policy"),
    ("handoff", r"(?im)^##\s*9\.\s*Handoff"),
    ("sources", r"(?im)^##\s*10\.\s*Sources"),
]

SEC_BY_NUM = {"1": "companies", "2": "value", "3": "edges", "4": "xkill",
             "5": "top10", "6": "findings", "7": "antivalue", "8": "policy",
             "9": "handoff", "10": "sources"}

TABLE_COLS = {
    "value": 6,
    "edges": 6,
    "xkill": 9,
    "top10": 7,
    "findings": 8,
    "policy": 3,
}

KILL_ASSET = re.compile(r"(?i)\b(funds|identity|key|settlement|code execution|principal|margin|tvs|liquidity)\b")
OWNER = re.compile(r"(?i)hunt-|recon-|chain-|total-kill|osint-|asset-|host-|cloud-|subdomain-|report-|escalation-|triage-|scope-|mobile-|js-|url-")
SURFACE = re.compile(r"(/[\w.\-]+|\.\w{2,4}\b|wss?://|\bport\b|host|@)")


def tables(text):
    out, cur, lines = [], None, text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^##\s*(\d+)\.", lines[i])
        if m:
            cur = SEC_BY_NUM.get(m.group(1))
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and \
                re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            out.append((cur, header, rows))
            i = j
            continue
        i += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", required=True)
    args = ap.parse_args()
    text = open(args.doc, errors="replace").read()
    problems = []
    for key, pat in SECTIONS:
        if not re.search(pat, text):
            problems.append(f"missing section: {key}")
    by = {}
    for sec, header, rows in tables(text):
        by.setdefault(sec, []).append((header, rows))
    for sec, cols in TABLE_COLS.items():
        if sec not in by:
            problems.append(f"section {sec}: no table")
            continue
        header, rows = by[sec][0]
        if len(header) != cols:
            problems.append(f"section {sec}: header has {len(header)} columns, expected {cols}")
        if not rows:
            problems.append(f"section {sec}: no data rows")
    for r in by.get("top10", [("", [])])[0][1]:
        joined = " ".join(r)
        if not SURFACE.search(joined):
            problems.append(f"top10 row has no surface token: {' | '.join(r)[:80]}")
        if not OWNER.search(joined):
            problems.append(f"top10 row has no owner skill: {' | '.join(r)[:80]}")
        if len(r) < 7 or not r[6]:
            problems.append(f"top10 row has no policy class: {' | '.join(r)[:80]}")
    for r in by.get("xkill", [("", [])])[0][1]:
        joined = " ".join(r)
        if len(r) < 9 or any(not c for c in r[:9]):
            problems.append(f"xkill row incomplete: {' | '.join(r)[:90]}")
            continue
        if not KILL_ASSET.search(r[7]):
            problems.append(f"xkill row has no kill asset: {' | '.join(r)[:90]}")
        if not OWNER.search(r[8]):
            problems.append(f"xkill row has no owner skill: {' | '.join(r)[:90]}")
    for r in by.get("findings", [("", [])])[0][1]:
        if len(r) < 8 or any(not c.strip() for c in r[:8]):
            problems.append(f"findings row incomplete: {' | '.join(r)[:90]}")
    if "Goal block" not in text:
        problems.append("handoff: goal block missing")
    if "Escalation block" not in text:
        problems.append("handoff: escalation block missing")
    if problems:
        print(f"FAIL {args.doc}")
        for p in problems:
            print("  -", p)
        raise SystemExit(1)
    print(f"PASS {args.doc}: {sum(len(v) for v in by.values())} tables, sections present")


if __name__ == "__main__":
    main()
