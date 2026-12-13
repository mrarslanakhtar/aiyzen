#!/usr/bin/env python3
"""Route a report to the checker that matches its format.

Two report shapes exist and their checkers are not interchangeable:

  base report      the report-director source of truth, 20 sections, starts with
                   `## TLDR`, carries a CVSS line or an engagement score
  platform report  a derived submission for Bugcrowd or HackerOne, with that
                   platform's sections and metadata

Running a platform checker on a base report produces false errors (missing
`target`, `expected`, `actual`, `steps to reproduce`, missing VRT). Running the
base checker on a submission produces the mirror-image false errors. This script
detects the shape and calls the right tool.

Usage:
    python3 scripts/check_report.py <report> [--platform bugcrowd|hackerone] [-- extra args]
    python3 scripts/check_report.py --explain <report>

Exit code is the chosen checker's exit code.
"""
import argparse
import pathlib
import subprocess
import sys

BASE_MARKERS = ("## tldr", "## technical summary")


def shape(text):
    low = text.lower()
    if all(m in low for m in BASE_MARKERS):
        return "base"
    return "submission"


def find(script):
    here = pathlib.Path(__file__).resolve().parent
    for cand in (here / script,
                 here.parent / "skills" / "report-director" / "scripts" / script):
        if cand.is_file():
            return str(cand)
    return None


def main(argv):
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("report", type=pathlib.Path)
    ap.add_argument("--platform", choices=("bugcrowd", "hackerone"), default=None)
    ap.add_argument("--explain", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    args = ap.parse_args(argv)

    text = args.report.read_text(errors="ignore")
    kind = shape(text)

    if args.explain:
        print(f"{args.report}: {kind}")
        return 0

    if kind == "base":
        if args.platform:
            print("note: base report detected; the platform flag is ignored and the "
                  "base template checker runs. Derive the submission first.", file=sys.stderr)
        tool = find("base_template_check.py")
        if not tool:
            print("error: base_template_check.py not found", file=sys.stderr)
            return 2
        cmd = [sys.executable, tool, "--report", str(args.report)]
    else:
        if not args.platform:
            print("error: this looks like a platform submission but no --platform was given.\n"
                  "       base reports are detected automatically; a submission needs\n"
                  "       --platform bugcrowd or --platform hackerone.", file=sys.stderr)
            return 2
        tool = find(f"check_report.py")
        if args.platform == "bugcrowd":
            tool = None
            for cand in (pathlib.Path(__file__).resolve().parent.parent / "skills" / "bugcrowd-report" / "scripts" / "check_report.py",):
                if cand.is_file():
                    tool = str(cand)
        elif args.platform == "hackerone":
            tool = None
            for cand in (pathlib.Path(__file__).resolve().parent.parent / "skills" / "hackerone-report" / "scripts" / "check_report.py",):
                if cand.is_file():
                    tool = str(cand)
        if not tool:
            print(f"error: no {args.platform} checker found", file=sys.stderr)
            return 2
        cmd = [sys.executable, tool, str(args.report)] + [a for a in args.rest if a]

    print(f"{kind} report -> {pathlib.Path(cmd[1]).name}", file=sys.stderr)
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
