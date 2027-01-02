#!/usr/bin/env python3
"""hostile_gate.py - mechanical checks for the hostile-gate-runner gate.

The semantic reproduction is done by the hostile-gate-runner skill. This script
checks the parts a machine can decide: package integrity, self-containment,
required report sections, request/response evidence, placeholders, banned
characters and unresolved paths.

Usage:
  python3 scripts/hostile_gate.py --report "$REPORT" --package dist/<slug>_p<sev>
  python3 scripts/hostile_gate.py --report "$REPORT" --package . --json-out audit/hostile.json
"""
import argparse
import hashlib
import json
import os
import re
import sys

REQUIRED = ["summary", "impact", "root cause", "reproduc", "severity"]
BANNED_CHARS = {"\u2014": "em dash", "\u2013": "en dash", "\u2192": "arrow", "\u2026": "ellipsis"}
PLACEHOLDERS = re.compile(r"\b(TODO|TBD|FIXME|XXX|replace me|insert here)\b", re.I)
REQ_MARK = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\b|HTTP/[0-9]|curl\s", re.M)
HEDGE = re.compile(r"\b(can|could|may|might|possibly|potentially|seems?|appears?|likely|should)\b", re.I)
PROOF = re.compile(r"\b(demonstrated|reproduced|read|downloaded|returned|confirmed|executed|observed|retrieved|accessed|enrolled|created|opened)\b", re.I)
ABS_PATH = re.compile(r"(/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/|[A-Za-z]:\\\\Users\\\\)")
CVSS_VEC = re.compile(r"AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH]")
CVSS_SCORE = re.compile(r"CVSS[: ]*(?:3\.1)?[^0-9\n]{0,25}?(\d+(?:\.\d+)?)", re.I)
CONTROL = re.compile(r"\bcontrol\b", re.I)
FIRST_SINGULAR = re.compile(r"\b(I|I'm|I've|I'll|I'd|my|mine|me|myself)\b")
FIRST_PLURAL = re.compile(r"\b(we|we're|we've|we'll|we'd|our|ours|us|ourselves)\b", re.I)
VOICE_HEDGES = re.compile(r"\b(could|might|may|possibly|probably|seems|appears|arguably|presumably|likely|maybe|perhaps|potentially|somewhat|generally|typically)\b", re.I)
AI_WORK_SIGNALS = {
    "bold-lead opener": r"(?m)^\*\*(?:[^*\n]+\s+){2,}[^*\n]*\.\*\*\s+\S",
    "verbatim label": r"(?i)\bverbatim\b",
    "meta disclaimer": (r"(?i)\b(?:not a condition (?:for|of) disclosure|not a hypothetical exposure"
                         r"|included here|these pages|shown in these pages)\b"),
    "hedged intent inference": r"(?i)\bconsistent with an intended\b",
    "reproducible-from-here": r"(?i)\breproducible from the commands\b",
    "harness label": r"(?i)\bharness\b",
    "expected observation": r"(?i)\bexpected observations?\b",
}
INTERNAL_PATTERNS = {
    "state/tests/": r"state/tests/",
    "01_recon/": r"01_recon/",
    "home_path": r"/home/[A-Za-z0-9._-]+/",
    "evidence/": r"evidence/",
    "finding_Fnnn": r"\bF\d{3}\b",
    "finding_number": r"(?i)\bfinding\s*#?\s*\d+\b",
    "PoE": r"\bPoE\b",
    "binding_number": r"(?i)\bbinding\s+\d+\b",
    "ARTEX": r"\bARTEX\b",
    "AIYZEN": r"\bAIYZEN\b",
    "hostile_gate": r"(?i)hostile[\s-]?gate",
    "ready_for_operator_review": r"ready_for_operator_review",
    "task_number": r"(?i)\btask\s+\d+\b",
}


def prose_only(text):
    """Strip fenced code, inline code, table rows and CVSS vectors before voice checks."""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"`[^`\n]*`", " ", t)
    t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("|"))
    t = re.sub(r"AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH]", " ", t)
    return t

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import cvss31  # canonical CVSS 3.1 calculator
except Exception:  # pragma: no cover
    cvss31 = None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sums(package, defects):
    sums = os.path.join(package, "SHA256SUMS.txt")
    if not os.path.exists(sums):
        defects.append({"level": "P2", "code": "no-sums", "message": "SHA256SUMS.txt missing"})
        return
    for line in open(sums, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        expected, rel = parts
        rel = rel.lstrip("*").strip()
        path = os.path.join(package, rel)
        if not os.path.exists(path):
            defects.append({"level": "P1", "code": "missing-file", "message": f"listed file missing: {rel}"})
            continue
        if sha256(path) != expected:
            defects.append({"level": "P1", "code": "hash-mismatch", "message": f"hash mismatch: {rel}"})


def check_report(report, package, defects):
    text = open(report, encoding="utf-8", errors="replace").read()
    low = text.lower()
    for section in REQUIRED:
        if section not in low:
            defects.append({"level": "P1", "code": "missing-section", "message": f"missing section: {section}"})
    if len(text.split()) < 250:
        defects.append({"level": "P2", "code": "short-report", "message": "report is under 250 words"})
    if not REQ_MARK.search(text):
        defects.append({"level": "P0", "code": "no-request", "message": "no request/response marker in report"})
    for ch, name in BANNED_CHARS.items():
        if ch in text:
            defects.append({"level": "P3", "code": "banned-char", "message": f"{name} present"})
    for match in PLACEHOLDERS.finditer(text):
        defects.append({"level": "P2", "code": "placeholder", "message": f"placeholder: {match.group(0)}"})
    for match in ABS_PATH.finditer(text):
        defects.append({"level": "P2", "code": "absolute-path", "message": f"author path: {match.group(0)}"})

    # relative artifact references in the report must resolve inside the package
    for rel in re.findall(r"`((?:poc|logs|evidence|screenshots|attachments)/[^`\s]+)`", text):
        if not os.path.exists(os.path.join(package, rel)):
            defects.append({"level": "P2", "code": "unresolved-path", "message": f"unresolved path: {rel}"})

    summary = re.search(r"#+\s*summary\b(.*?)(?=\n#+\s|\Z)", text, re.I | re.S)
    impact = re.search(r"#+\s*impact\b(.*?)(?=\n#+\s|\Z)", text, re.I | re.S)
    if summary and len(summary.group(1).split()) < 40:
        defects.append({"level": "P2", "code": "weak-summary", "message": "Summary is under 40 words"})
    if impact and len(impact.group(1).split()) < 55:
        defects.append({"level": "P2", "code": "weak-impact", "message": "Impact is under 55 words"})
    for label, m in (("summary", summary), ("impact", impact)):
        if not m:
            continue
        seg = m.group(1)
        hedges = HEDGE.findall(seg)
        if hedges and not PROOF.search(seg):
            defects.append({"level": "P2", "code": "hedged-claim", "message": f"{label} uses {', '.join(sorted(set(h.lower() for h in hedges))[:4])} without a demonstrated proof verb"})
    if impact and not PROOF.search(impact.group(1)):
        defects.append({"level": "P1", "code": "no-demonstration", "message": "Impact has no demonstrated proof verb (read, downloaded, returned, confirmed)"})
    if impact and not re.search(r"\d", impact.group(1)) and not re.search(r"`[^`]+`|(evidence|attachments|screenshots|tickets)/", impact.group(1)):
        defects.append({"level": "P2", "code": "no-concrete-artifact", "message": "Impact has no number or artifact reference, so the demonstration is not visible"})

    # negative control must be referenced (a finding is a request, a response and a control)
    if not CONTROL.search(text):
        defects.append({"level": "P1", "code": "no-control", "message": "report has no control / negative-control reference"})

    # voice: we/our only, never I/my/mine/me in the report body
    prose = prose_only(text)
    sing = FIRST_SINGULAR.findall(prose)
    plur = FIRST_PLURAL.findall(prose)
    if sing:
        defects.append({"level": "P2", "code": "voice-first-person-singular",
                        "message": f"first-person singular in report body ({len(sing)}): "
                                   + ", ".join(dict.fromkeys(sing))[:80] + " - use we/our"})
    if not plur:
        defects.append({"level": "P3", "code": "voice-no-we",
                        "message": "report body never uses we/our for executed work"})
    hh = len(VOICE_HEDGES.findall(prose))
    if hh:
        defects.append({"level": "P1", "code": "hedge-words",
                        "message": f"{hh} hedge word(s) in report body"})

    # internal references: report must be a triager-facing single document, not an internal memo
    ints = {k: len(re.findall(p, text)) for k, p in INTERNAL_PATTERNS.items() if re.search(p, text)}
    if ints:
        defects.append({"level": "P2", "code": "internal-reference",
                        "message": "internal references present: "
                                   + ", ".join(f"{k}={v}" for k, v in sorted(ints.items()))})

    # AI-work signals: wording that makes a report read like machine-generated work product
    aws = {k: len(re.findall(p, text)) for k, p in AI_WORK_SIGNALS.items() if re.search(p, text)}
    if aws:
        defects.append({"level": "P1", "code": "ai-work-signal",
                        "message": "AI-work signal wording present: "
                                   + ", ".join(f"{k}={v}" for k, v in sorted(aws.items()))})

    # CVSS vector must recompute to the claimed score when a CVSS line is present
    vec = CVSS_VEC.search(text)
    sc = CVSS_SCORE.search(text)
    if vec and sc and cvss31 is not None:
        try:
            claimed = float(sc.group(1))
            computed = cvss31.score(vec.group(0))
            if abs(claimed - computed) > 0.05:
                defects.append({"level": "P3", "code": "cvss-mismatch",
                                "message": f"claimed CVSS {claimed} != recomputed {computed} for {vec.group(0)} (note only)"})
            elif claimed < 9.0 and re.search(r"(?i)\b(critical|p1)\b", prose):
                defects.append({"level": "P3", "code": "severity-label-above-cvss-band",
                                "message": f"CVSS {claimed} ({cvss31.severity(computed)}) but report says Critical/P1"})
        except Exception as exc:
            defects.append({"level": "P2", "code": "cvss-parse-error", "message": f"could not recompute CVSS: {exc}"})


def main():
    ap = argparse.ArgumentParser(description="hostile gate mechanical checks")
    ap.add_argument("--report", required=True)
    ap.add_argument("--package", default=".")
    ap.add_argument("--json-out")
    args = ap.parse_args()

    def emit_fail(code, message):
        result = {"status": "fail", "defects": [{"level": "P0", "code": code, "message": message}],
                  "counts": {"P0": 1, "P1": 0, "P2": 0, "P3": 0}}
        out = json.dumps(result, indent=2, sort_keys=True)
        print(out)
        if args.json_out:
            if os.path.dirname(args.json_out):
                os.makedirs(os.path.dirname(args.json_out), exist_ok=True)
            open(args.json_out, "w", encoding="utf-8").write(out + "\n")
        return 1

    defects = []
    if not os.path.exists(args.report):
        return emit_fail("no-report", "report missing")
    if not os.path.isdir(args.package):
        return emit_fail("no-package", "package missing")
    verify_sums(args.package, defects)
    check_report(args.report, args.package, defects)
    p0 = sum(1 for d in defects if d["level"] == "P0")
    p1 = sum(1 for d in defects if d["level"] == "P1")
    status = "pass" if not defects else ("pass_with_notes" if p0 == 0 and p1 == 0 else "fail")
    result = {
        "status": status,
        "report": os.path.abspath(args.report),
        "package": os.path.abspath(args.package),
        "defects": defects,
        "counts": {"P0": sum(1 for d in defects if d["level"] == "P0"),
                   "P1": sum(1 for d in defects if d["level"] == "P1"),
                   "P2": sum(1 for d in defects if d["level"] == "P2"),
                   "P3": sum(1 for d in defects if d["level"] == "P3")},
    }
    out = json.dumps(result, indent=2, sort_keys=True)
    print(out)
    if args.json_out:
        os.makedirs(os.path.dirname(args.json_out), exist_ok=True) if os.path.dirname(args.json_out) else None
        open(args.json_out, "w", encoding="utf-8").write(out + "\n")
    return 0 if status in ("pass", "pass_with_notes") else 1


if __name__ == "__main__":
    sys.exit(main())
