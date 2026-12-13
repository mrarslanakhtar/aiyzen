#!/usr/bin/env python3
"""reality_check.py - detect agreement bias and unproven claims.

The engine must not agree with the operator by default. This script flags the
mechanical signs of a yes-man loop: claims without evidence, chains without a
transition, no counter-hypotheses, no rejected ideas, and no independent advisor.

Usage:
  python3 scripts/reality_check.py --target acme
  python3 scripts/reality_check.py --target acme --json
"""
import argparse
import json
import os
import sys


def load_jsonl(path):
    rows = []
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def main():
    ap = argparse.ArgumentParser(description="agreement and proof check")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3

    findings = load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    challenges = load_jsonl(os.path.join(d, "state", "challenges.jsonl"))
    confirmed = [f for f in findings if f.get("status") == "confirmed"]
    dead = [f for f in findings if f.get("status") in ("dead", "rejected", "false_positive")]
    confirmed_chains = [c for c in chains if c.get("status") == "confirmed"]
    adir = os.path.join(d, "state", "advisor")
    advisor_files = sorted(os.listdir(adir)) if os.path.isdir(adir) else []

    import re as _re
    import sys as _sys
    _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import finding_value as _fv
    contract = _fv.load_contract(os.path.join(d, "state", "scope.json"))
    bar = contract.get("min_value") or _fv.BAR
    HIGH_SEV = {"critical", "high", "p1", "p2", "sev1", "sev2"}

    def finding_value(f):
        return _fv.value_of(f, chains, contract)[0]

    def is_high_impact(f):
        # value, not a keyword: a Medium that says "data" is not high impact.
        return finding_value(f) >= bar

    high_impact = [f for f in confirmed if is_high_impact(f)]
    low_medium = [f for f in confirmed if not is_high_impact(f)]

    flags = []
    for f in confirmed:
        if not f.get("evidence"):
            flags.append(f"confirmed finding without evidence: {f.get('id', '?')}")
    for c in confirmed_chains:
        if not c.get("transition"):
            flags.append(f"confirmed chain without transition: {c.get('id', '?')}")
        if not c.get("evidence"):
            flags.append(f"confirmed chain without evidence: {c.get('id', '?')}")
    if confirmed and not challenges:
        flags.append("no counter-hypothesis recorded for any confirmed finding")
    if len(confirmed) >= 2 and not dead:
        flags.append("two or more confirmed findings and no rejected hypothesis")
    if confirmed and not advisor_files:
        flags.append("no independent advisor artifact")
    if confirmed and len(challenges) < max(1, len(confirmed) // 2):
        flags.append("counter-hypothesis coverage is weak")
    if confirmed_chains and len(challenges) == 0:
        flags.append("confirmed chain with no disconfirming test")
    if confirmed and not high_impact:
        flags.append("no high-impact finding: quantity is not quality, hunt for fund loss, PII, auth bypass, gated data, tamper or privilege escalation")
    if len(low_medium) >= 3 and len(high_impact) <= len(low_medium):
        flags.append("too many low and medium findings against few high impact: prefer fewer proven high and critical findings")
    for f in high_impact:
        if str(f.get("proof", f.get("proof_level", ""))).lower() in ("inferred", "assumed", "hypothetical"):
            flags.append(f"high-impact finding is {f.get('proof') or f.get('proof_level')}, not proven: {f.get('id','?')}")

    result = {
        "target": args.target,
        "confirmed_findings": len(confirmed),
        "high_impact_findings": len(high_impact),
        "low_medium_findings": len(low_medium),
        "impact_first": bool(confirmed) and len(high_impact) > 0,
        "confirmed_chains": len(confirmed_chains),
        "dead_findings": len(dead),
        "challenges": len(challenges),
        "advisor_artifacts": len(advisor_files),
        "reality_due": bool(flags),
        "agreement_risk": "high" if len(flags) >= 2 else "medium" if flags else "low",
        "flags": flags,
    }
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"agreement_risk={result['agreement_risk']} reality_due={result['reality_due']} high_impact={result['high_impact_findings']} low_medium={result['low_medium_findings']}")
        for f in flags:
            print(f"- {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
