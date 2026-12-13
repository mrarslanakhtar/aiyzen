#!/usr/bin/env python3
"""bench.py - measure finding quality on a golden corpus (XBOW-style scorecard).

Point it at a finished campaign directory and a truth file; it scores what the
engine found against what a human says is there. This is the missing axis versus
XBOW: it turns every skill edit into a measured delta instead of a vibe.

truth file format (bench/<app>/truth.json):
  [ {"endpoint": "/api/user/123", "class": "idor", "impact": "cross-user PII", "min_value": 20}, ... ]

Scores:
  recall      = truth items found / truth items
  precision   = truth items found / confirmed findings
  value       = sum of finding_value over matched confirmed findings
  cost        = agent calls (from state/campaign.json history) or minutes
  efficiency  = value / max(cost, 1)
  variance    = needs two runs; pass --against a second target dir

Usage:
  python3 scripts/bench.py --target acme --base ~/recon --truth bench/juiceshop/truth.json
  python3 scripts/bench.py --target run1 --against run2 --truth bench/x/truth.json
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finding_value as fv  # noqa: E402


def shape(ep):
    ep = re.sub(r"/\d+", "/{id}", str(ep or ""))
    ep = re.sub(r"/[0-9a-fA-F-]{16,}", "/{uuid}", ep)
    ep = re.sub(r"\?.*$", "", ep)
    return ep or "/"


def calls(d):
    try:
        st = json.load(open(os.path.join(d, "state", "campaign.json")))
    except (OSError, json.JSONDecodeError):
        return 0
    return len([h for h in st.get("history", []) if h.get("status") in ("ok", "exit:0")]) or len(st.get("history", []))


def score(d, truth_path):
    truth = json.load(open(truth_path, encoding="utf-8"))
    findings = fv.load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = fv.load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    contract = fv.load_contract(os.path.join(d, "state", "scope.json"))
    confirmed = [f for f in findings if f.get("status") == "confirmed"]

    matched, missed = [], []
    for t in truth:
        tshape, tclass = shape(t.get("endpoint")), str(t.get("class", "")).lower()
        hit = None
        for f in confirmed:
            if str(f.get("class", "")).lower() == tclass and shape(f.get("endpoint")) == tshape:
                hit = f
                break
        if hit:
            v, _, _ = fv.value_of(hit, chains, contract)
            matched.append({"truth": t, "finding": hit.get("id"), "value": v})
        else:
            missed.append(t)

    recall = len(matched) / len(truth) if truth else 0.0
    precision = len(matched) / len(confirmed) if confirmed else 0.0
    value = sum(m["value"] for m in matched)
    cost = calls(d)
    efficiency = value / max(cost, 1)
    return {
        "target": os.path.basename(d.rstrip("/")), "truth": len(truth), "confirmed": len(confirmed),
        "recall": round(recall, 3), "precision": round(precision, 3),
        "value": round(value, 2), "cost_calls": cost, "efficiency": round(efficiency, 3),
        "matched": matched, "missed": missed,
    }


def main():
    ap = argparse.ArgumentParser(description="golden-corpus benchmark scorecard")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--truth", required=True)
    ap.add_argument("--against", help="a second run dir for variance")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    res = score(d, args.truth)
    if args.against:
        d2 = os.path.join(os.path.expanduser(args.base), args.against)
        res2 = score(d2, args.truth)
        res["variance"] = {"recall_delta": round(abs(res["recall"] - res2["recall"]), 3),
                           "value_delta": round(abs(res["value"] - res2["value"]), 2)}
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(f"BENCH {res['target']}: recall={res['recall']} precision={res['precision']} "
              f"value={res['value']} cost={res['cost_calls']}calls efficiency={res['efficiency']}")
        for m in res["matched"]:
            print(f"  HIT  {m['truth']['class']} {m['truth']['endpoint']} -> {m['finding']} (v{m['value']})")
        for t in res["missed"]:
            print(f"  MISS {t.get('class')} {t.get('endpoint')}")
        if "variance" in res:
            print(f"  variance: {res['variance']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())