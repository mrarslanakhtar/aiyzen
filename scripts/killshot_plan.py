#!/usr/bin/env python3
"""killshot_plan.py - derive the next high-impact leads from the vault and state.

Reads the Obsidian target notes (Analysis, Findings, Reports, Dead Ends) and the
recon gaps, ranks open leads by reachable impact, dedupes against the shot
ledger, and writes a ranked plan plus a vault note. The model executes the plan;
this script only produces the queue so the same shots are not re-derived by hand.

Usage:
  python3 scripts/killshot_plan.py --target rapyd --base /home/arslan
  python3 scripts/killshot_plan.py --target rapyd --base /home/arslan --vault ~/rapyd/rapyd_obsidian_vault
"""
import argparse
import json
import os
import re
from datetime import datetime, timezone

SKILL_MAP = [
    (r"sso|postmessage|javascript:|xss|iframe|innerhtml|event\.detail|dom", "hunt-xss"),
    (r"token|session|logout|revoke|replay|persist", "hunt-session"),
    (r"idor|ticket|tenant|switch-session|set-organization|object", "hunt-idor"),
    (r"api[- ]?key|credential|mass[- ]?assign|privilege", "hunt-api-misconfig"),
    (r"forgot|reset", "hunt-forgot-password"),
    (r"spray|otp|brute|rate", "hunt-brute-force"),
    (r"spoof|spf|dmarc|dkim", "hunt-tls-network"),
    (r"redirect", "hunt-open-redirect"),
    (r"ssrf|internal|192\.168|metadata", "hunt-ssrf"),
    (r"portal matrix|authenticated matrix|switch-session|set-organization|api matrix", "hunt-idor"),
    (r"source-map|sourcemap|bundle|route mining|hidden route|chunk", "js-endpoint-mining"),
    (r"pre-2fa|2fa|otp|mfa", "hunt-mfa-bypass"),
    (r"upload|file", "hunt-file-upload"),
]

RANK = {"P1": 0, "P2": 1, "P3": 2, "P4": 3, "P0": -1}


def skill_for(text):
    low = text.lower()
    for pat, skill in SKILL_MAP:
        if re.search(pat, low):
            return skill
    return "escalation-attempts"


def rank_for(text):
    m = re.search(r"\b(P[0-4])\b", text)
    return m.group(1) if m else "P3"


def read(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def extract(path, source):
    rows = []
    for line in read(path).splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(("-", "*")) or re.match(r"^\d+\.", s):
            body = s.lstrip("-*0123456789. ").replace("**", "").strip()
            body = re.sub(r"^\(?P[0-4]\)?[:\s]+", "", body)
            if len(body) < 12:
                continue
            if re.match(r"^(follow-up tasks|meaningful gaps|p[0-4]:\s*\d)", body, re.I):
                continue
            low = body.lower()
            if any(k in low for k in ("gap", "untested", "not tested", "pending", "upgrade", "lead", "next", "todo", "open", "p1", "p2", "candidate")):
                rows.append({"lead": body, "source": source, "rank": rank_for(body)})
    return rows


def main():
    ap = argparse.ArgumentParser(description="derive the next kill shots")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--vault", default="")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        raise SystemExit(f"target dir not found: {d}")
    vault = os.path.expanduser(args.vault) if args.vault else ""
    tdir = os.path.join(vault, "Targets", args.target) if vault else ""
    analysis_dirs = [p for p in (os.path.join(tdir, "Analysis"), os.path.join(d, "20_analysis"), os.path.join(d, "audit")) if p and os.path.isdir(p)]

    leads = []
    for ad in analysis_dirs:
        for name in sorted(os.listdir(ad)):
            if name.endswith(".md"):
                leads += extract(os.path.join(ad, name), f"analysis/{name}")
    for name in ("GAP_AUDIT.md", "ESCALATION.md", "ESCALATION_PASS2.md", "SMS_GATE.md", "FINISH.md"):
        p = os.path.join(d, "20_analysis", name)
        if os.path.isfile(p):
            leads += extract(p, f"20_analysis/{name}")
    for name in ("Dead Ends.md", "Decisions.md"):
        p = os.path.join(tdir, name)
        if os.path.isfile(p):
            leads += extract(p, name)

    # recon gaps
    for gp in (os.path.join(d, "state", "gaps.tsv"), os.path.join(d, "gaps.tsv")):
        if os.path.isfile(gp):
            for line in read(gp).splitlines():
                if line.strip():
                    leads.append({"lead": line.strip(), "source": "recon/gaps", "rank": "P3"})

    # findings without chain
    fdir = os.path.join(tdir, "Findings")
    if os.path.isdir(fdir):
        for name in sorted(os.listdir(fdir)):
            body = read(os.path.join(fdir, name))
            if "chain:" not in body.lower() and "status: confirmed" in body.lower():
                leads.append({"lead": f"no chain recorded: {name[:-3]}", "source": "findings", "rank": rank_for(body)})

    # dedupe by first 60 chars
    seen = set()
    uniq = []
    for l in leads:
        key = re.sub(r"\W+", " ", l["lead"].lower())[:60]
        if key in seen:
            continue
        seen.add(key)
        l["skill"] = skill_for(l["lead"])
        uniq.append(l)
    uniq.sort(key=lambda x: RANK.get(x["rank"], 9))

    # shot ledger
    state_dir = os.path.join(d, "state")
    os.makedirs(state_dir, exist_ok=True)
    ledger = os.path.join(state_dir, "kill_shots.jsonl")
    tried = set()
    existing = set()
    if os.path.isfile(ledger):
        for line in read(ledger).splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            existing.add(row.get("key", ""))
            if row.get("status") in ("confirmed", "falsified", "chained", "blocked"):
                tried.add(row.get("key", ""))

    out = []
    for i, l in enumerate(uniq[:25], 1):
        key = re.sub(r"\W+", " ", l["lead"].lower())[:60]
        if key in tried:
            continue
        out.append((i, l, key))

    tsv = os.path.join(d, "audit", "kill_shots.tsv")
    os.makedirs(os.path.dirname(tsv), exist_ok=True)
    with open(tsv, "w", encoding="utf-8") as fh:
        fh.write("rank\tlead\tskill\tsource\tstatus\n")
        for i, l, key in out:
            fh.write(f"{l['rank']}\t{l['lead']}\t{l['skill']}\t{l['source']}\topen\n")
    # Append only leads not already in the ledger, in a single write, so open
    # leads are not re-appended on every run (the ledger must not grow without
    # bound or lie about attempt counts).
    new_rows = [(l, key) for _i, l, key in out if key not in existing]
    if new_rows:
        with open(ledger, "a", encoding="utf-8") as lg:
            for l, key in new_rows:
                lg.write(json.dumps({"key": key, "lead": l["lead"], "rank": l["rank"], "skill": l["skill"], "status": "open", "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")

    if tdir:
        note = ["---", f"target: {args.target}", "type: kill-shots", "tags: [kill-shot, plan]", "---", "",
                f"# Kill shots: {args.target}", "",
                f"Generated {datetime.now(timezone.utc).isoformat(timespec='seconds')}. Target: [[Targets/{args.target}/Overview|{args.target}]].", "",
                "Ranked open leads. Take the top three, run the mapped skill, record the outcome in `state/kill_shots.jsonl`, and re-run the planner.", "",
                "| Rank | Lead | Skill | Source |", "|---|---|---|---|"]
        for i, l, key in out:
            note.append(f"| {l['rank']} | {l['lead'][:140]} | [[Skills/{l['skill']}]] | {l['source']} |")
        with open(os.path.join(tdir, "Kill Shots.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(note) + "\n")

    print(f"leads={len(out)} tsv={tsv}")
    for i, l, key in out[:10]:
        print(f"{l['rank']}\t{l['skill']}\t{l['lead'][:120]}")


if __name__ == "__main__":
    main()
