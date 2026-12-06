#!/usr/bin/env python3
"""deep_check.py - decide whether the campaign needs an independent advisor pass.

Reads campaign, findings, chains and audit state. Emits a factual decision, not a
model judgment.

Usage:
  python3 scripts/deep_check.py --target acme
  python3 scripts/deep_check.py --target acme --json
"""
import argparse
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def load_json(path, default):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            return default
    return default


def load_jsonl(path):
    rows = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def main():
    ap = argparse.ArgumentParser(description="advisor trigger")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3

    campaign = load_json(os.path.join(d, "state", "campaign.json"), {})
    findings = load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    confirmed = [f for f in findings if f.get("status") == "confirmed" and f.get("id")]
    nodes = {n for c in chains for n in (c.get("nodes") or [])}
    orphans = [f.get("id") for f in confirmed if f.get("id") not in nodes]
    confirmed_chains = [c for c in chains if c.get("status") == "confirmed"]
    weak_chains = [c for c in chains if c.get("status") in ("candidate", "testing", "inferred")]
    families = {}
    for c in chains:
        fam = c.get("root_cause_family") or "unknown"
        families[fam] = families.get(fam, 0) + 1
    kill = sorted(
        chains,
        key=lambda c: (float(c.get("kill_potential") or 0) * float(c.get("score") or 0)),
        reverse=True,
    )[:3]
    advisor_files = []
    adir = os.path.join(d, "state", "advisor")
    if os.path.isdir(adir):
        advisor_files = sorted(os.listdir(adir))

    reasons = []
    if confirmed and not chains:
        reasons.append("confirmed findings exist but no chain")
    if orphans:
        reasons.append(f"{len(orphans)} confirmed findings are not chain nodes")
    if confirmed_chains and not advisor_files:
        reasons.append("first confirmed chain set has no advisor pass")
    if weak_chains:
        reasons.append(f"{len(weak_chains)} chains are unverified or inferred")
    if len(confirmed) >= 2 and len(chains) == 0:
        reasons.append("multiple confirmed findings are not composed")
    if any(float(c.get("kill_potential") or 0) >= 4 and c.get("status") != "confirmed" for c in chains):
        reasons.append("high kill-potential chain is not confirmed")
    if campaign.get("round", 0) >= 2 and not advisor_files:
        reasons.append("campaign is past round two with no advisor pass")

    reality = {"reality_due": False, "agreement_risk": "low", "flags": []}
    rp = os.path.join(SCRIPT_DIR, "reality_check.py")
    if os.path.isfile(rp):
        r = subprocess.run([sys.executable, rp, "--target", args.target, "--base", args.base, "--json"],
                           capture_output=True, text=True)
        try:
            reality = json.loads(r.stdout)
        except json.JSONDecodeError:
            pass
    reasons.extend(reality.get("flags", []))
    result = {
        "target": args.target,
        "round": campaign.get("round", 0),
        "phase": campaign.get("phase"),
        "confirmed_findings": len(confirmed),
        "chains_total": len(chains),
        "chains_confirmed": len(confirmed_chains),
        "chains_unverified": len(weak_chains),
        "orphan_findings": orphans,
        "root_cause_families": families,
        "top_kill_chains": [
            {"id": c.get("id"), "name": c.get("name"), "status": c.get("status"),
             "score": c.get("score"), "kill_potential": c.get("kill_potential")}
            for c in kill
        ],
        "advisor_artifacts": len(advisor_files),
        "advisor_due": bool(reasons),
        "reasons": reasons,
        "agreement_risk": reality.get("agreement_risk", "low"),
        "reality_due": reality.get("reality_due", False),
    }
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"advisor_due={result['advisor_due']} reasons={'; '.join(reasons) or 'none'}")
        print(f"confirmed={len(confirmed)} chains={len(chains)} confirmed_chains={len(confirmed_chains)} orphans={len(orphans)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
