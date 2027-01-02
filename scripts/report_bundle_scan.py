#!/usr/bin/env python3
"""Bundle-wide scan for internal words and unredacted secrets in a report bundle.

Scans the main report and every text file under evidence/ (skips audit/, SHA256SUMS.txt
and binary formats). Exits 1 when any hit is found.

Usage:
  python3 scripts/report_bundle_scan.py --bundle 10_reports/<bundle> [--json]
"""
import argparse
import json
import os
import re
import sys

INTERNAL_PATTERNS = {
    "AIYZEN": r"\bAIYZEN\b",
    "ARTEX": r"\bARTEX\b",
    "/home/<user>/": r"/home/[A-Za-z0-9._-]+/",
    "/app/data": r"/app/data",
    "task N": r"(?i)\btask\s*#?\s*\d+\b",
    "intent N": r"(?i)\bintent\s*#?\s*\d+\b",
    "binding N": r"(?i)\bbinding\s+\d+\b",
    "PoE": r"\bPoE\b",
    "hostile gate": r"(?i)hostile[\s-]?gate",
    "ready_for_operator_review": r"ready_for_operator_review",
    "state/tests/": r"state/tests/",
    "01_recon/": r"01_recon/",
    "subagent": r"(?i)\bsubagent\b",
    "inside artex container": r"(?i)inside\s+artex\s+container",
}
SECRET_PATTERNS = {
    "plaintext SESSID": r"SESSID=[A-Za-z0-9_\-]{30,}",
    "plaintext JWT": r"eyJ[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]{20,}",
    "plaintext ghost_user_token": r"ghost_user_token=[A-Za-z0-9_\-]{20,}",
    "plaintext X-Internal-Auth": r"(?i)X-Internal-Auth:\s*(?!<redacted>)\S+",
    "plaintext Authorization Bearer": r"(?i)Authorization:\s*Bearer\s+(?!<redacted>)[A-Za-z0-9._\-]{20,}",
}
SKIP_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".zip", ".gz", ".tgz",
            ".tar", ".bz2", ".xz", ".deb", ".dll", ".so", ".bin", ".exe", ".woff", ".woff2"}
# The lab's own uppercase execution marker is part of the shipped proof, not an internal reference.
LAB_MARKER_ALLOW = "ARTEX-UPDATER-PROOF"
MAX_BYTES = 20_000_000


def scan_text(path, scope):
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return []
    except OSError:
        return []
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return []
    text = text.replace(LAB_MARKER_ALLOW, "LAB-MARKER")
    rows = []
    for kind, table in (("internal", INTERNAL_PATTERNS), ("secret", SECRET_PATTERNS)):
        for label, pat in table.items():
            hits = re.findall(pat, text)
            if hits:
                rows.append({"file": os.path.relpath(path, scope), "scope": scope,
                             "kind": kind, "label": label, "count": len(hits)})
    return rows


def main():
    ap = argparse.ArgumentParser(description="bundle-wide internal-word and secret scan")
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    bundle = os.path.abspath(args.bundle)
    if not os.path.isdir(bundle):
        print(f"bundle not found: {bundle}", file=sys.stderr)
        return 2

    report = None
    for fn in sorted(os.listdir(bundle)):
        if re.match(r"^[a-z0-9-]+_p[1-5]\.md$", fn):
            report = os.path.join(bundle, fn)
            break

    findings = []
    scanned = 0
    if report:
        findings += scan_text(report, bundle)
        scanned += 1
    evdir = os.path.join(bundle, "evidence")
    if os.path.isdir(evdir):
        for root, dirs, files in os.walk(evdir):
            dirs[:] = [d for d in dirs if d not in ("__pycache__",)]
            for f in files:
                if os.path.splitext(f)[1].lower() in SKIP_EXT:
                    continue
                path = os.path.join(root, f)
                findings += scan_text(path, bundle)
                scanned += 1

    out = {"bundle": bundle, "report": report, "files_scanned": scanned,
           "findings": findings, "status": "pass" if not findings else "fail"}
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"{out['status']}: {len(findings)} finding(s) in {scanned} files scanned")
        for x in findings:
            print(f"  {x['file']}: {x['kind']} {x['label']} x{x['count']}")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
