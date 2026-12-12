#!/usr/bin/env python3
"""report_pack.py - build a self-contained report package and checksum it.

Usage:
  python3 scripts/report_pack.py pack --report 10_reports/03_tenant-idor-invoices_p2/tenant-idor-invoices_p2.md --platform hackerone \
      --out dist/acme-idor --poc poc --evidence evidence --screenshots screenshots
  python3 scripts/report_pack.py lint --report 10_reports/03_tenant-idor-invoices_p2/tenant-idor-invoices_p2.md --platform hackerone
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = {
    "hackerone": os.path.join(REPO, "skills", "hackerone-report"),
    "bugcrowd": os.path.join(REPO, "skills", "bugcrowd-report"),
}
README = """# Report package

This package is self-contained. Start with the main report named after the vulnerability. The reproduction steps
embed or create everything they need; no external path is required.

Layout:
- <slug>_p<sev>.md: the main report and submission body (never REPORT.md)
- poc/: scripts and sources used by the steps
- logs/: raw command output
- evidence/: artifacts cited outside the steps
- screenshots/: rendered excerpts
- SHA256SUMS.txt: checksum of every file in this package

To verify: sha256sum -c SHA256SUMS.txt
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_pack(args):
    if not os.path.exists(args.report):
        print(f"report not found: {args.report}", file=sys.stderr)
        return 3
    base = os.path.basename(args.report)
    forbidden = {"report.md", "submission.md", "description.md", "full-report.md", "quick-report.md"}
    if base.lower() in forbidden or not re.search(r"_p[1-5]\.md$", base):
        print(f"refusing {base}: name the report <slug>_p<1-5>.md (see scripts/report_naming.py)",
              file=sys.stderr)
        return 2
    if os.path.exists(args.out):
        # Guard the only destructive call: never wipe a directory that looks
        # like a live campaign (state/campaign.json present).
        if os.path.exists(os.path.join(args.out, "state", "campaign.json")):
            print(f"refusing to remove {args.out}: it contains state/campaign.json "
                  "(looks like a live campaign). Choose a different --out.", file=sys.stderr)
            return 3
        shutil.rmtree(args.out)
    os.makedirs(args.out, exist_ok=True)
    shutil.copy2(args.report, os.path.join(args.out, base))
    with open(os.path.join(args.out, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(README)
    for name in ("poc", "evidence", "logs", "screenshots", "attachments"):
        src = getattr(args, name, None)
        if src and os.path.exists(src):
            dst = os.path.join(args.out, name)
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                os.makedirs(dst, exist_ok=True)
                shutil.copy2(src, dst)
    lines = []
    for root, _, files in os.walk(args.out):
        for name in sorted(files):
            if name == "SHA256SUMS.txt":
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, args.out)
            lines.append(f"{sha256(path)}  {rel}")
    with open(os.path.join(args.out, "SHA256SUMS.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"packed {args.out}: {len(lines)} files")
    return 0


def cmd_lint(args):
    skill = SKILLS.get(args.platform)
    if not skill:
        print(f"unknown platform: {args.platform}", file=sys.stderr)
        return 3
    checker = os.path.join(skill, "scripts", "check_report.py")
    if not os.path.exists(checker):
        print(f"checker not found: {checker}", file=sys.stderr)
        return 3
    cmd = [sys.executable, checker, args.report]
    if args.package:
        cmd += ["--package", args.package]
    if args.tier:
        cmd += ["--tier", args.tier]
    return subprocess.run(cmd).returncode


def main():
    ap = argparse.ArgumentParser(description="report package builder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack")
    p.add_argument("--report", required=True)
    p.add_argument("--platform", choices=["hackerone", "bugcrowd"], default="hackerone")
    p.add_argument("--out", required=True)
    p.add_argument("--poc")
    p.add_argument("--evidence")
    p.add_argument("--logs")
    p.add_argument("--screenshots")
    p.add_argument("--attachments")
    p.set_defaults(func=cmd_pack)
    p = sub.add_parser("lint")
    p.add_argument("--report", required=True)
    p.add_argument("--platform", choices=["hackerone", "bugcrowd"], default="hackerone")
    p.add_argument("--package")
    p.add_argument("--tier", choices=["quick", "full"])
    p.set_defaults(func=cmd_lint)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
