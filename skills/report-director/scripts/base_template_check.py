#!/usr/bin/env python3
"""Check the report-director base report: CORE SPINE + optional modules.

Core spine (required):
  tldr, affected scope, attack path, root cause, impact, severity, requirements,
  evidence, remediation plan

Optional modules (include only when they add something):
  technical summary, timeline, controls, business impact by exposure,
  detection and monitoring, regression test specification,
  indicators of compromise, cleanup statement, methodology and constraints,
  glossary, source

There is no hard limit on section count, words or characters. Length floors are
advisory warnings only; the hard gates are the core spine, the single scoring line
and the CVSS recompute.

Checks a base report for:
  1. every core spine section present, in the template order (optional/custom sections anywhere)
  2. exactly one scoring mode: a CVSS 3.1 line with a vector, or an engagement score line
  3. a CVSS score that recomputes from its vector
  4. the metadata block: required fields, at most 6 bullets, each field a Markdown list
     item on its own line (so every renderer keeps one field per line)

Usage:
    python3 scripts/base_template_check.py --report <path> [--json]
"""
import argparse
import json
import math
import pathlib
import re
import sys

try:
    from cvss31 import score as _cvss_score
except ImportError:  # script run from another directory
    import pathlib as _pathlib
    import sys as _sys
    _sys.path.insert(0, str(_pathlib.Path(__file__).resolve().parent))
    from cvss31 import score as _cvss_score

CORE = [
    "tldr", "affected scope", "attack path", "root cause", "impact",
    "severity", "requirements", "evidence", "remediation plan",
]

OPTIONAL = [
    "technical summary", "timeline", "controls", "business impact by exposure",
    "detection and monitoring", "bounty request and reward analysis",
    "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]

# full template order (core + optional), kept for reporting
SECTIONS = [
    "tldr", "technical summary", "timeline", "affected scope", "attack path",
    "root cause", "impact", "business impact by exposure", "severity",
    "requirements", "evidence", "controls", "detection and monitoring",
    "bounty request and reward analysis",
    "remediation plan", "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]

# Metadata block fields. Each must be a Markdown list item on its own line and the
# block stays at 6 bullets or fewer (merge Class into Severity, Prepared for into
# Report date).
META_FIELDS = (
    "Finding", "Affected asset", "Class", "Severity",
    "CVSS 3.1", "Engagement score", "Verification", "Report date", "Prepared for",
)
META_REQUIRED = ("Finding", "Affected asset", "Severity")

# advisory lengths only (warnings, never errors)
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
TOTAL_FLOOR = 30000  # advisory only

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
    return _cvss_score(vector)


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


def check_metadata(body):
    """Metadata block before the first H2: required fields, one list item per line, max 6 bullets."""
    errors = []
    meta_lines = 0
    seen = set()
    for i, line in enumerate(body.splitlines(), 1):
        if re.match(r"^##\s+", line):
            break
        found = [f for f in META_FIELDS if re.search(rf"\*\*{re.escape(f)}:\*\*", line)]
        if found:
            meta_lines += 1
            seen.update(found)
        if len(found) > 1:
            errors.append(f"line {i}: metadata fields share one line ({', '.join(found)}); put one field per line")
        elif found and not re.match(r"^\s*[-*+]\s+\*\*", line):
            errors.append(f"line {i}: **{found[0]}:** must be a Markdown list item on its own line")
    for field in META_REQUIRED:
        if field not in seen:
            errors.append(f"missing metadata field **{field}:**")
    if meta_lines > 6:
        errors.append(f"metadata block has {meta_lines} field lines; keep to at most 6 bullets (merge Class into Severity and Prepared for into Report date)")
    return errors


def check(path):
    body = pathlib.Path(path).read_text()
    secs = sections(body)
    low = body.lower()
    found = re.findall(r"^##\s+(.+?)\s*$", body, re.M)
    found_low = [f.lower() for f in found]

    missing = [s for s in CORE if s not in found_low]
    ordered_core = [s for s in found_low if s in CORE]
    out_of_order = ordered_core != [s for s in CORE if s in ordered_core]
    duplicates = sorted({s for s in found_low if found_low.count(s) > 1 and s in SECTIONS})

    cv = CVSS.search(body)
    sc = SCORE.search(body) or SCORE_ALT.search(body)
    errors, warnings = [], []

    errors.extend(check_metadata(body))
    if missing:
        errors.append(f"missing core sections: {', '.join(missing)}")

    total = len(body)
    if total < TOTAL_FLOOR:
        warnings.append(f"report is {total} characters (advisory only; length is never a gate)")
    for name, floor in FLOORS.items():
        got = len(secs.get(name, ""))
        if name in secs and got < floor:
            tag = "BACKBONE " if name in BACKBONE else ""
            warnings.append(f"{tag}section '{name}' is {got} characters (advisory floor {floor})")

    heads = [m.start() for m in re.finditer(r"^##\s+", body, re.M)]
    joined = 0
    for pos in heads[1:]:
        before = body[:pos].rstrip()
        if not before.endswith("---"):
            joined += 1
    if joined:
        errors.append(f"{joined} section(s) run together without a --- separator")
    if out_of_order:
        errors.append("core sections out of template order")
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
        "sections_required": len(CORE),
        "sections_found_core": len([s for s in found_low if s in CORE]),
        "sections_found_optional": len([s for s in found_low if s in OPTIONAL]),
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
        print(f"  sections {result['sections_found']} found "
              f"({result['sections_found_core']}/{result['sections_required']} core, "
              f"{result['sections_found_optional']} optional), mode {result['mode']}")
        for e in result["errors"]:
            print(f"  error: {e}")
        for w in result.get("warnings", []):
            print(f"  warn: {w}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
