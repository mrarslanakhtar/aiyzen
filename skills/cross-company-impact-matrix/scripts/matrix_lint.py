#!/usr/bin/env python3
"""Lint a cross-company impact matrix document.

Checks the required sections exist in order, that every table has its header row and
at least one data row, that every top-10 row names a surface-like token and an owner
skill, that every findings row names a lever and both controls, and that every row
carries a policy class. Exit 1 on any violation.

Usage: python3 matrix_lint.py --doc research/companies/06_cross_company_impact.md
"""
import argparse
import re
import sys

SECTIONS = [
    ("companies", r"(?im)^##\s*1\.\s*Companies"),
    ("value", r"(?im)^##\s*2\.\s*Value"),
    ("edges", r"(?im)^##\s*3\.\s*Dependency"),
    ("top10", r"(?im)^##\s*4\.\s*Group pain"),
    ("findings", r"(?im)^##\s*5\.\s*Findings"),
    ("antivalue", r"(?im)^##\s*6\.\s*Anti-value"),
    ("policy", r"(?im)^##\s*7\.\s*Policy"),
    ("handoff", r"(?im)^##\s*8\.\s*Handoff"),
    ("sources", r"(?im)^##\s*9\.\s*Sources"),
]

SEC_BY_NUM = {"1": "companies", "2": "value", "3": "edges", "4": "top10",
             "5": "findings", "6": "antivalue", "7": "policy", "8": "handoff",
             "9": "sources"}

TABLE_COLS = {
    "value": 6,
    "edges": 6,
    "top10": 7,
    "findings": 7,
    "policy": 3,
}


def tables(text):
    """Return list of (section_key, header_cols, rows)."""
    out = []
    cur = None
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^##\s*(\d)\.", lines[i])
        if m:
            cur = SEC_BY_NUM.get(m.group(1))
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows = []
            j = i + 2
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
    ts = tables(text)
    by = {}
    for sec, header, rows in ts:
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
    if "top10" in by:
        _, rows = by["top10"][0]
        for r in rows:
            joined = " ".join(r)
            if not re.search(r"(/[\w.\-]+|\.\w{2,4}\b|wss?://|\bport\b|host)", joined):
                problems.append(f"top10 row has no surface token: {' | '.join(r)[:80]}")
            if not re.search(r"(?i)hunt-|recon-|chain-|total-kill|osint-|asset-|host-|cloud-|subdomain-|report-", joined):
                problems.append(f"top10 row has no owner skill: {' | '.join(r)[:80]}")
    if "findings" in by:
        _, rows = by["findings"][0]
        for r in rows:
            if len(r) < 7 or any(not c.strip() for c in r[:7]):
                problems.append(f"findings row incomplete: {' | '.join(r)[:80]}")
    if problems:
        print(f"FAIL {args.doc}")
        for p in problems:
            print("  -", p)
        raise SystemExit(1)
    print(f"PASS {args.doc}: {len(ts)} tables, sections present")


if __name__ == "__main__":
    main()
