#!/usr/bin/env python3
"""Deterministic report bundle names.

One finding ships one numbered folder under <project>/10_reports (fixed root, never 01_reports or nested), and the primary file is
named after the vulnerability, never report.md or submission.md.

    <index>_<slug>_p<severity>/                  folder, for example 03_tenant-idor-invoices_p2
      <slug>_p<severity>.md                      main report (base)
      bugcrowd_description_<slug>_p<severity>.md Bugcrowd description body
      hackerone_submission_<slug>_p<severity>.md HackerOne submission body
      README.md, poc/, logs/, policy.txt, SHA256SUMS.txt

The slug is the title with filler words removed, first four words, lowercase,
hyphenated.

Usage:
    python3 scripts/report_naming.py --title "Cross-tenant IDOR on invoices" --severity 2 --index 3
    python3 scripts/report_naming.py --title "..." --severity 2 --index 3 --json
    python3 scripts/report_naming.py --check 10_reports/ready_for_operator_review/03_tenant-idor-invoices_p2 --platform bugcrowd
"""
import argparse
import json
import os
import re
import sys

STOP = {"a", "an", "the", "on", "in", "of", "for", "to", "via", "with", "by",
        "and", "or", "at", "from", "into", "over", "under", "after", "before"}
FOLDER = re.compile(r"^(\d{2})_([a-z0-9]+(?:-[a-z0-9]+){0,3})_p([1-5])$")
FORBIDDEN = {"report.md", "submission.md", "description.md",
             "full-report.md", "quick-report.md"}


def slug(title):
    words = re.findall(r"[a-z0-9]+", title.lower())
    kept = [w for w in words if w not in STOP]
    if not kept:
        kept = words
    return "-".join(kept[:4])


def names(title, severity, index):
    if not 1 <= int(severity) <= 5:
        raise SystemExit("severity must be 1 to 5")
    s = slug(title)
    if not s:
        raise SystemExit("title has no usable words")
    sev = f"p{int(severity)}"
    idx = f"{int(index):02d}"
    return {
        "slug": s,
        "index": idx,
        "severity": sev,
        "folder": f"{idx}_{s}_{sev}",
        "main_report": f"{s}_{sev}.md",
        "bugcrowd_description": f"bugcrowd_description_{s}_{sev}.md",
        "hackerone_submission": f"hackerone_submission_{s}_{sev}.md",
    }


def check(path, platform=""):
    path = os.path.abspath(path)
    name = os.path.basename(path.rstrip(os.sep))
    problems = []
    m = FOLDER.match(name)
    if not m:
        problems.append(f"folder '{name}' must match <NN>_<slug up to 4 words>_p<1-5>")
    else:
        s, sev = m.group(2), "p" + m.group(3)
        main = os.path.join(path, f"{s}_{sev}.md")
        if not os.path.isfile(main):
            problems.append(f"missing main report {os.path.basename(main)}")
        if platform == "bugcrowd":
            d = os.path.join(path, f"bugcrowd_description_{s}_{sev}.md")
            if not os.path.isfile(d):
                problems.append(f"missing {os.path.basename(d)}")
    for fn in sorted(os.listdir(path)) if os.path.isdir(path) else []:
        if fn.lower() in FORBIDDEN:
            problems.append(f"forbidden filename '{fn}': name the report after the vulnerability")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title")
    ap.add_argument("--severity", type=int)
    ap.add_argument("--index", type=int)
    ap.add_argument("--check", default="")
    ap.add_argument("--platform", default="")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.check:
        p = check(a.check, a.platform)
        if a.json:
            print(json.dumps({"path": a.check, "ok": not p, "problems": p}))
        else:
            print(f"path={a.check}")
            for x in p:
                print(f"FAIL: {x}")
            if not p:
                print("layout ok")
        return 1 if p else 0

    if not (a.title and a.severity and a.index):
        ap.error("--title, --severity and --index are required unless --check is used")
    n = names(a.title, a.severity, a.index)
    if a.json:
        print(json.dumps(n))
    else:
        print(f"folder = {n['folder']}")
        print(f"main = {n['main_report']}")
        print(f"bugcrowd = {n['bugcrowd_description']}")
        print(f"hackerone = {n['hackerone_submission']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
