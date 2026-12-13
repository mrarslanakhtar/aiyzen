#!/usr/bin/env python3
"""Enforce the report-director base template.

Checks a base report for:
  1. the twenty required sections, in the template order
  2. exactly one scoring mode: a CVSS 3.1 line with a vector, or an engagement score line
  3. a CVSS score that recomputes from its vector

Usage:
    python3 scripts/base_template_check.py --report <path> [--json]
"""
import argparse
import json
import math
import pathlib
import re
import sys

SECTIONS = [
    "executive summary", "summary", "timeline", "affected scope", "attack path",
    "root cause", "impact", "business impact by exposure", "severity",
    "requirements", "evidence", "controls", "detection and monitoring",
    "remediation plan", "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]

CVSS = re.compile(
    r"\*\*CVSS 3\.1:\*\*\s*(\d+\.\d)\s*base,\s*`"
    r"(AV:N/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH])`")
SCORE = re.compile(r"\*\*Engagement score:\*\*\s*(\d+(?:\.\d+)?)\s*(?:/ ?10)?")
SCORE_ALT = re.compile(r"\*\*Severity:\*\*[^\n]*score (\d+(?:\.\d+)?)\s*/\s*10")

W = {"AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2},
     "AC": {"L": 0.77, "H": 0.44},
     "PRU": {"N": 0.85, "L": 0.62, "H": 0.27},
     "PRC": {"N": 0.85, "L": 0.68, "H": 0.5},
     "UI": {"N": 0.85, "R": 0.62},
     "CIA": {"H": 0.56, "L": 0.22, "N": 0.0}}


def cvss(vector):
    p = dict(x.split(":") for x in vector.split("/"))
    iss = 1 - ((1 - W["CIA"][p["C"]]) * (1 - W["CIA"][p["I"]]) * (1 - W["CIA"][p["A"]]))
    if p["S"] == "U":
        impact, prw = 6.42 * iss, W["PRU"][p["PR"]]
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
        prw = W["PRC"][p["PR"]]
    exploitability = 8.22 * W["AV"][p["AV"]] * W["AC"][p["AC"]] * prw * W["UI"][p["UI"]]
    if impact <= 0:
        return 0.0
    return math.ceil(min(1.08 * (impact + exploitability), 10) * 10) / 10


def check(path):
    body = pathlib.Path(path).read_text()
    low = body.lower()
    found = re.findall(r"^##\s+(.+?)\s*$", body, re.M)
    found_low = [f.lower() for f in found]

    missing = [s for s in SECTIONS if s not in found_low]
    ordered = [s for s in found_low if s in SECTIONS]
    out_of_order = ordered != [s for s in SECTIONS if s in ordered]
    duplicates = sorted({s for s in found_low if found_low.count(s) > 1 and s in SECTIONS})

    cv = CVSS.search(body)
    sc = SCORE.search(body) or SCORE_ALT.search(body)
    errors, warnings = [], []

    if missing:
        errors.append(f"missing sections: {', '.join(missing)}")
    if out_of_order:
        errors.append("sections out of template order")
    if duplicates:
        errors.append(f"duplicate sections: {', '.join(duplicates)}")
    if cv and sc:
        errors.append("both scoring modes present: keep exactly one")
    if not cv and not sc:
        errors.append("no scoring line: add a CVSS 3.1 vector or an engagement score")
    if cv:
        stated, vector = float(cv.group(1)), cv.group(2)
        calc = cvss(vector)
        if abs(stated - calc) > 0.05:
            errors.append(f"CVSS mismatch: stated {stated}, vector evaluates {calc}")
    if sc:
        value = float(sc.group(1))
        if not 0.0 <= value <= 10.0 and "/10" in body:
            errors.append(f"engagement score out of range: {value}")

    return {
        "report": str(path),
        "sections_found": len(found),
        "sections_required": len(SECTIONS),
        "mode": "cvss" if cv else ("score" if sc else "none"),
        "errors": errors,
        "warnings": warnings,
        "pass": not errors,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    result = check(args.report)
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        print(f"{'PASS' if result['pass'] else 'FAIL'} {result['report']}")
        print(f"  sections {result['sections_found']}/{result['sections_required']}, mode {result['mode']}")
        for e in result["errors"]:
            print(f"  error: {e}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
