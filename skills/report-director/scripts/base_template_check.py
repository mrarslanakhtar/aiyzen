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
    "tldr", "technical summary", "timeline", "affected scope", "attack path",
    "root cause", "impact", "business impact by exposure", "severity",
    "requirements", "evidence", "controls", "detection and monitoring",
    "remediation plan", "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]

FLOORS = {
    "tldr": 600, "technical summary": 2200, "timeline": 800, "affected scope": 900,
    "attack path": 1800, "root cause": 1100, "impact": 3200,
    "business impact by exposure": 1400, "severity": 900, "requirements": 700,
    "evidence": 2400, "controls": 1600, "detection and monitoring": 1000,
    "remediation plan": 1300, "regression test specification": 900,
    "indicators of compromise": 700, "cleanup statement": 500,
    "methodology and constraints": 700, "glossary": 450, "source": 250,
}
BACKBONE = ("tldr", "technical summary", "impact")
TOTAL_FLOOR = 30000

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
        mult = 1.0
    else:
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
        prw = W["PRC"][p["PR"]]
        mult = 1.08
    exploitability = 8.22 * W["AV"][p["AV"]] * W["AC"][p["AC"]] * prw * W["UI"][p["UI"]]
    if impact <= 0:
        return 0.0
    # CVSS 3.1: the 1.08 multiplier applies only when Scope is Changed (S:C).
    # For Scope Unchanged (S:U) the base is roundup(min(Impact + Exploitability, 10)).
    mult = 1.08 if p["S"] == "C" else 1.0
    return math.ceil(min(mult * (impact + exploitability), 10) * 10) / 10


def sections(body):
    parts = re.split(r"^##\s+", body, flags=re.M)
    out = {}
    for part in parts[1:]:
        lines = part.split("\n", 1)
        title = lines[0].strip().lower()
        out[title] = lines[1] if len(lines) > 1 else ""
    return out


def shingles(text, n=5):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def overlap(a, b):
    sa, sb = shingles(a), shingles(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / min(len(sa), len(sb))


def repeated_numbers(secs):
    counts = {}
    for name, body in secs.items():
        for tok in set(re.findall(r"\b\d[\d,]{2,}\b", body)):
            plain = tok.replace(",", "")
            if plain.isdigit() and 100 <= int(plain) <= 599:
                continue  # HTTP status codes legitimately recur
            counts.setdefault(tok, set()).add(name)
    return {tok: sorted(v) for tok, v in counts.items() if len(v) > 3}


def check(path):
    body = pathlib.Path(path).read_text()
    secs = sections(body)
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

    total = len(body)
    if total < TOTAL_FLOOR:
        errors.append(f"report is {total} characters, floor is {TOTAL_FLOOR}")

    for name, floor in FLOORS.items():
        got = len(secs.get(name, ""))
        if name in secs and got < floor:
            tag = "BACKBONE " if name in BACKBONE else ""
            errors.append(f"{tag}section '{name}' is {got} characters, floor is {floor}")

    heads = [m.start() for m in re.finditer(r"^##\s+", body, re.M)]
    joined = 0
    for pos in heads[1:]:
        before = body[:pos].rstrip()
        if not before.endswith("---"):
            joined += 1
    if joined:
        errors.append(f"{joined} section(s) run together without a --- separator")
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

    exec_body = secs.get("tldr", "")
    sum_body = secs.get("technical summary", "")
    if exec_body and sum_body:
        ov = overlap(exec_body, sum_body)
        if ov > 0.30:
            errors.append(f"Executive summary restates Summary, {ov:.0%} shared word sequences")
    labels = re.findall(r"\*\*(C-level|Technical)\.\*\*|^\s*(C-level|Technical)\.", body, re.M)
    if labels:
        warnings.append(f"template labels present: {len(labels)} (drop C-level./Technical. in a client deliverable)")
    reps = repeated_numbers(secs)
    if reps:
        sample = ", ".join(list(reps)[:5])
        warnings.append(f"figures repeated in more than three sections: {sample}")

    return {
        "report": str(path),
        "sections_found": len(found),
        "sections_required": len(SECTIONS),
        "mode": "cvss" if cv else ("score" if sc else "none"),
        "summary_overlap": round(overlap(secs.get("tldr", ""), secs.get("technical summary", "")), 2),
        "repeated_figures": len(repeated_numbers(secs)),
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
        for w in result.get("warnings", []):
            print(f"  warn: {w}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
