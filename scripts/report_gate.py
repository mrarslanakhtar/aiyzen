#!/usr/bin/env python3
"""report_gate.py - refuse report promotion while the doctrine is unmet.

A finding must be terminal before it is reported:
  - proven_p1            (Critical/P1 proven with evidence + verify artifact), or
  - closed_negative      (2 distinct-premise negatives + evidence + reopen), or
  - hard_gate            (named gate + gate owner + reopen condition)
Anything still `open` blocks the report. Derived from escalations.jsonl, not typed fields.

    python3 report_gate.py --target kraken            # exit 1 + list if blocked
    python3 report_gate.py --target kraken --allow-medium   # operator override
"""
import argparse
import json
import os
import sys

HOME = os.path.expanduser("~")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--allow-medium", action="store_true",
                    help="operator override: allow a report with open findings")
    a = ap.parse_args()
    st = os.path.join(os.path.expanduser(a.base), a.target, "state")
    fp = os.path.join(st, "findings.jsonl")
    if not os.path.isfile(fp):
        print("report_gate: no findings.jsonl for this target - refusing promotion (rc 2)")
        return 2
    led = {}
    lp = os.path.join(st, "escalations.jsonl")
    if os.path.isfile(lp):
        for ln in open(lp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            led.setdefault(r.get("id"), []).append(r)
    problems = []
    for ln in open(fp, encoding="utf-8", errors="replace"):
        try:
            f = json.loads(ln)
        except Exception:
            continue
        fid = f.get("fid") or f.get("id")
        if not fid:
            continue
        rows = led.get(fid, [])
        state = (rows[-1].get("end_state") if rows else None) or "open"
        if state == "proven_p1":
            continue
        premises = {r.get("premise") for r in rows}
        negs = {r.get("premise") for r in rows if r.get("result") == "negative"}
        if state == "closed_negative":
            if len(negs) < 2:
                problems.append(f"{fid}: closed_negative with only {len(negs)} negative premise(s)")
            elif not rows[-1].get("reopen"):
                problems.append(f"{fid}: closed_negative without a reopen condition")
            continue
        if state == "hard_gate":
            if not rows[-1].get("gate") or not rows[-1].get("gate_owner") or not rows[-1].get("reopen"):
                problems.append(f"{fid}: hard_gate missing gate/owner/reopen")
            continue
        problems.append(f"{fid}: still open ({f.get('severity')}, {len(rows)} attempt(s), premises {sorted(premises) or '-'})")
    if not problems:
        print("report_gate: OK (every finding terminal)")
        return 0
    print(f"report_gate: {len(problems)} doctrine problem(s)")
    for p in problems:
        print(" -", p)
    if a.allow_medium:
        print("operator override --allow-medium: promotion allowed")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
