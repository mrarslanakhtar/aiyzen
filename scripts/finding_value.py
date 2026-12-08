#!/usr/bin/env python3
"""finding_value.py - the value score the impact-first doctrine needs.

The engine knows what matters in prose; this gives it a number. Every finding is
scored so the campaign can rank by reachable impact, enforce a quality bar, and
stop writing reports for findings nobody pays for.

    value = impact_weight[class] * reachability * evidence_level * novelty
            * chain_multiplier * payout_weight / proof_cost

- impact_weight: RCE/auth/fund/ATO outrank stored-XSS/redirect/info-disc.
- reachability: anonymous attacker worth more than an admin-only path.
- evidence_level: demonstrated (L3+) worth more than inferred (L1).
- novelty: a new bug worth more than a known/duplicate one.
- chain_multiplier: a Medium that is the input to a confirmed chain keeps weight.
- payout_weight: from the program's reward range (Bugcrowd), when available.

Writes state/values.jsonl and prints a ranked table.

Usage:
  python3 scripts/finding_value.py --target acme
  python3 scripts/finding_value.py --target acme --json
  python3 scripts/finding_value.py --target acme --bar 15
"""
import argparse
import json
import os
import sys

BAR = 15.0  # value at or above this is "reportable"; below is appendix/closed

IMPACT_WEIGHT = {
    "rce": 10, "auth_bypass": 10, "fund_loss": 10, "ato": 9, "pii_mass": 8,
    "priv_esc": 8, "ssrf_cloud": 8, "gated_data": 7, "idor_write": 6, "tamper": 6,
    "idor_read": 4, "xss_stored": 4, "open_redirect": 2, "info_disc": 1,
}
DEFAULT_WEIGHT = 3

# class -> keywords, longest match wins
ALIASES = {
    "rce": ["remote code execution", "command injection", "cmd injection", "code execution", "deserialization", "ssti", "rce"],
    "auth_bypass": ["authentication bypass", "auth bypass", "auth-bypass", "jwt", "saml", "oauth", "sso", "auth_bypass"],
    "fund_loss": ["fund loss", "double spend", "financial", "payment", "checkout", "billing", "coupon", "price", "refund", "fund"],
    "ato": ["account takeover", "takeover", "ato"],
    "pii_mass": ["pii mass", "personal data", "data leak", "mass", "bulk", "enumeration", "pii", "exposure", "leak"],
    "priv_esc": ["privilege escalation", "priv esc", "priv_esc", "role", "mass assignment", "admin"],
    "ssrf_cloud": ["ssrf", "metadata", "imds", "cloud"],
    "gated_data": ["cross-tenant", "gated", "private", "bola", "tenant"],
    "idor_write": ["idor write", "write idor", "write"],
    "tamper": ["tamper", "integrity", "business logic", "logic"],
    "idor_read": ["idor", "object reference", "bola"],
    "xss_stored": ["stored xss", "xss", "csrf"],
    "open_redirect": ["open redirect", "redirect"],
    "info_disc": ["information disclosure", "info disclosure", "info leak", "info_disc"],
}

REACHABILITY = {
    "anon": 3, "unauth": 3, "public": 3,
    "low_priv": 2, "user": 2, "user_a": 2, "user_b": 2, "auth": 2, "tenant_b": 2,
    "admin": 1, "staff": 1,
}
EVIDENCE = {"l0": 0.2, "l1": 0.5, "l2": 0.8, "l3": 1.0, "l4": 1.2}
NOVELTY = {"new": 1.0, "known": 0.5, "duplicate": 0.2, "dup": 0.2}
HIGH_SEV = {"critical", "high", "p1", "p2", "sev1", "sev2"}


def classify(f):
    text = " ".join(str(f.get(k, "")) for k in ("class", "impact", "title", "summary", "description")).lower()
    best, best_len = None, 0
    for cls, keys in ALIASES.items():
        for k in keys:
            if k in text and len(k) > best_len:
                best, best_len = cls, len(k)
    return best or "other"


def reach(f):
    return REACHABILITY.get(str(f.get("identity", "")).lower(), 2)


def evidence_level(f):
    proof = str(f.get("proof", f.get("proof_level", ""))).lower()
    lvl = str(f.get("level", "")).lower()
    for key, val in EVIDENCE.items():
        if proof == key or lvl == key:
            return val
    if f.get("status") == "confirmed" and f.get("evidence"):
        return 1.0
    return 0.5


def novelty(f):
    return NOVELTY.get(str(f.get("novelty", "")).lower(), 1.0)


def chain_multiplier(f, chains):
    fid = f.get("id")
    if not fid:
        return 1.0
    edges = 0
    for c in chains:
        nodes = c.get("nodes") or []
        if fid in nodes and c.get("status") == "confirmed":
            edges += 1
    return min(2.5, 1 + 0.5 * edges)


def value_of(f, chains=None, contract=None):
    """Return (value, class, breakdown) for one finding."""
    chains = chains or []
    contract = contract or {}
    cls = classify(f)
    w = IMPACT_WEIGHT.get(cls, DEFAULT_WEIGHT)
    r = reach(f)
    e = evidence_level(f)
    n = novelty(f)
    c = chain_multiplier(f, chains)
    payout = ((contract.get("payout_weights") or {}).get(cls)) or 1.0
    try:
        cost = float(f.get("proof_cost", 1) or 1)
    except (TypeError, ValueError):
        cost = 1.0
    try:
        repro = float(f.get("reproducibility", 1) or 1)
    except (TypeError, ValueError):
        repro = 1.0
    value = w * r * e * n * c * payout * repro / max(cost, 0.1)
    return round(value, 2), cls, {"impact_weight": w, "reachability": r, "evidence": e,
                                  "novelty": n, "chain": c, "payout": payout, "cost": cost,
                                  "reproducibility": repro}


def load_jsonl(path):
    rows = []
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def load_contract(scope_path):
    if os.path.isfile(scope_path):
        try:
            return json.load(open(scope_path, encoding="utf-8")).get("impact_contract") or {}
        except json.JSONDecodeError:
            return {}
    return {}


def compute_all(d, bar=BAR):
    findings = load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    contract = load_contract(os.path.join(d, "state", "scope.json"))
    rows = []
    for f in findings:
        value, cls, breakdown = value_of(f, chains, contract)
        rows.append({
            "id": f.get("id"), "class": cls, "raw_class": f.get("class"),
            "severity": f.get("severity"), "status": f.get("status"),
            "value": value, "reportable": value >= bar, "breakdown": breakdown,
        })
    return rows, contract


def write_ledger(d, rows):
    path = os.path.join(d, "state", "values.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return path


def main():
    ap = argparse.ArgumentParser(description="score findings by value (impact-first)")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--bar", type=float, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    bar = args.bar if args.bar is not None else (load_contract(os.path.join(d, "state", "scope.json")).get("min_value") or BAR)
    rows, contract = compute_all(d, bar)
    path = write_ledger(d, rows)
    ranked = sorted(rows, key=lambda r: -r["value"])
    reportable = [r for r in rows if r["reportable"] and r["status"] == "confirmed"]

    if args.json:
        print(json.dumps({"bar": bar, "ledger": path, "rows": ranked,
                          "reportable": len(reportable)}, indent=2, sort_keys=True))
        return 0
    print(f"value ledger -> {path}   bar={bar}   reportable(confirmed)={len(reportable)}")
    print(f"{'value':>7}  {'sev':<8} {'class':<12} {'status':<10} id")
    for r in ranked:
        print(f"{r['value']:>7}  {str(r['severity']):<8} {r['class']:<12} {str(r['status']):<10} {r['id']}")
    if rows and not reportable:
        print("\nNO CONFIRMED FINDING AT OR ABOVE THE BAR: go deeper on the top-value lead before writing a report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())