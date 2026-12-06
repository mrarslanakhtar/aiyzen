#!/usr/bin/env python3
"""obsidian_sync.py - mirror campaign state into an Obsidian vault.

The machine state in ~/recon/<target>/ stays authoritative. This writes the
human-readable mirror: one overview note per target and one session note per day.

Usage:
  python3 scripts/obsidian_sync.py --target acme
  python3 scripts/obsidian_sync.py --target acme --vault ~/Documents/Obsidian/Main --base ~/recon
"""
import argparse
import json
import os
import re
from datetime import date, datetime, timezone


def read_json(path):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def read_lines(path):
    if not os.path.exists(path):
        return []
    return [line.rstrip("\n") for line in open(path, encoding="utf-8", errors="replace") if line.strip()]


def extract_section(md, title):
    pattern = re.compile(rf"^#+\s+{re.escape(title)}\s*$(.*?)(?=^#+\s|\Z)", re.M | re.S | re.I)
    match = pattern.search(md)
    return match.group(1).strip() if match else ""


def main():
    ap = argparse.ArgumentParser(description="mirror campaign state to Obsidian")
    ap.add_argument("--target", required=True)
    ap.add_argument("--vault", default=os.path.expanduser("~/Documents/Obsidian/Main"))
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--date")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    campaign_path = os.path.join(d, "state", "campaign.json")
    if not os.path.isdir(d):
        raise SystemExit(f"target dir not found: {d}")
    state = read_json(campaign_path)

    today = args.date or date.today().isoformat()
    target_dir = os.path.join(os.path.expanduser(args.vault), "Targets", args.target)
    sessions = os.path.join(target_dir, "Sessions")
    os.makedirs(sessions, exist_ok=True)

    findings = []
    fpath = os.path.join(d, "state", "findings.jsonl")
    if os.path.exists(fpath):
        for line in open(fpath, encoding="utf-8"):
            try:
                findings.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    audit_files = sorted(
        [f for f in os.listdir(os.path.join(d, "audit")) if f.startswith("round-") and f.endswith(".md")],
        key=lambda x: int(re.search(r"round-(\d+)", x).group(1)) if re.search(r"round-(\d+)", x) else 0,
    ) if os.path.isdir(os.path.join(d, "audit")) else []
    latest_audit = ""
    if audit_files:
        latest_audit = open(os.path.join(d, "audit", audit_files[-1]), encoding="utf-8", errors="replace").read()

    scope = state.get("scope", {})
    hosts = read_lines(os.path.join(d, "hosts.txt"))
    overview = [
        "---",
        f"target: {args.target}",
        f"phase: {state.get('phase', 'unknown')}",
        f"round: {state.get('round', 0)}",
        f"updated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "tags: [target, pentest]",
        "---",
        "",
        f"# {args.target}",
        "",
        f"Status: {state.get('phase', 'unknown')}, round {state.get('round', 0)}.",
        "",
        "## Scope",
        "",
        "In scope: " + (", ".join(f"`{x}`" for x in scope.get("in_scope", [])) or "not recorded"),
        "",
        "Out of scope: " + (", ".join(f"`{x}`" for x in scope.get("out_of_scope", [])) or "none recorded"),
        "",
        f"Hosts discovered: {len(hosts)}.",
        "",
        "## Findings",
        "",
    ]
    if findings:
        for f in findings[-50:]:
            overview.append(f"- `{f.get('id', '?')}` {f.get('severity', '?')} {f.get('class', '?')} at `{f.get('endpoint', '?')}`")
    else:
        overview.append("No findings recorded yet.")
    overview += ["", "## Latest audit", ""]
    coverage = extract_section(latest_audit, "Coverage") if latest_audit else ""
    overview.append(coverage or "No audit yet.")
    overview += ["", "## Links", "", f"- Machine state: `{d}`", "- Sessions: [[Sessions]]", ""]

    with open(os.path.join(target_dir, "Overview.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(overview))

    session_path = os.path.join(sessions, f"{today}.md")
    if not os.path.exists(session_path):
        with open(session_path, "w", encoding="utf-8") as fh:
            fh.write(f"# {args.target} session {today}\n\n")
    entry = [
        f"## Round {state.get('round', 0)} at {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        f"Phase: {state.get('phase', 'unknown')}.",
        f"Hosts: {len(hosts)}.",
        f"Findings recorded: {len(findings)}.",
        "",
    ]
    if latest_audit:
        entry.append("Audit counts:")
        entry.append("")
        for line in latest_audit.splitlines():
            if line.startswith("- "):
                entry.append(line)
        entry.append("")
    with open(session_path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(entry) + "\n")

    print(f"wrote {os.path.join(target_dir, 'Overview.md')}")
    print(f"appended {session_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
