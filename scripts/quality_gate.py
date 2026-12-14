#!/usr/bin/env python3
"""quality_gate.py - the hard bar that blocks report generation for weak findings.

The impact-first doctrine bites only if the campaign cannot reach the report phase
without a demonstrated, high-value finding. This gate reads the findings, the value
ledger and the chains and returns PASS or FAIL:

  FAIL  no confirmed finding at or above the value bar.
  FAIL  a confirmed High/Critical is not demonstrated (evidence below L3).
  FAIL  more medium/low findings than the contract allows (default 1).

On PASS it names the single headline finding; the report must open with it.

Usage:
  python3 scripts/quality_gate.py --target acme
  python3 scripts/quality_gate.py --target acme --json
Exit: 0 = PASS, 1 = FAIL.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finding_value as fv  # noqa: E402


def evaluate(d, bar=None, max_mediums=None):
    contract = fv.load_contract(os.path.join(d, "state", "scope.json"))
    bar = bar if bar is not None else (contract.get("min_value") or fv.BAR)
    max_mediums = max_mediums if max_mediums is not None else contract.get("max_mediums_reported", 1)

    findings = fv.load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = fv.load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    confirmed = [f for f in findings if f.get("status") in ("confirmed", "proven") or f.get("total_kill")]

    valued = []
    for f in confirmed:
        value, cls, bd = fv.value_of(f, chains, contract)
        valued.append({"id": f.get("id"), "severity": str(f.get("severity", "")).lower(),
                       "value": value, "class": cls, "breakdown": bd})
    valued.sort(key=lambda r: -r["value"])
    reportable = [r for r in valued if r["value"] >= bar]

    defects = []
    if not reportable:
        defects.append({"code": "no-reportable", "message": f"no confirmed finding at or above value {bar}"})
    for r in valued:
        if r["severity"] in fv.HIGH_SEV and r["breakdown"]["evidence"] < 1.0:
            defects.append({"code": "not-demonstrated",
                            "message": f"{r['id']} is {r['severity']} but evidence is below L3"})
    mediums = [r for r in valued if r["severity"] not in fv.HIGH_SEV and r["breakdown"]["chain"] <= 1.0]
    if len(mediums) > max_mediums:
        defects.append({"code": "too-many-mediums",
                        "message": f"{len(mediums)} medium/low findings vs max {max_mediums}"})

    headline = reportable[0] if reportable else None
    max_value = max((r["value"] for r in valued), default=0.0)
    # killshot = a proven, high-value finding exists (the terminal signal).
    killshot = any(r["value"] >= bar and r["breakdown"]["evidence"] >= 1.0 for r in valued)
    return {
        "status": "pass" if not defects else "fail",
        "bar": bar,
        "max_mediums": max_mediums,
        "confirmed": len(confirmed),
        "reportable": len(reportable),
        "max_value": max_value,
        "killshot": killshot,
        "headline": headline,
        "defects": defects,
    }


def main():
    ap = argparse.ArgumentParser(description="block reporting without a demonstrated high-value finding")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--bar", type=float, default=None)
    ap.add_argument("--max-mediums", type=int, default=None)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    res = evaluate(d, args.bar, args.max_mediums)
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(f"quality_gate={res['status']} bar={res['bar']} confirmed={res['confirmed']} reportable={res['reportable']}")
        if res["headline"]:
            print(f"headline: {res['headline']['id']} (value {res['headline']['value']}, {res['headline']['class']})")
        for dft in res["defects"]:
            print(f"- {dft['code']}: {dft['message']}")
    return 0 if res["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())