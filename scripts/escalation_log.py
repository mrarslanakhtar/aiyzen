#!/usr/bin/env python3
"""escalation_log.py - one row per escalation attempt, per finding.

The total-kill doctrine needs a record, not a claim. Every attempt logs the premise
that changed, the test, the result and the gate. `hub_store` reads this ledger to
decide whether a finding is total-killed (Critical/P1 proven) or still unfinished.

    python3 escalation_log.py --target kraken --finding AI-R1-1 \
        --premise identity --test "replay code as account B" --result negative \
        --severity-after high --gate consent-account-required

A close needs two different premises plus a named gate; a total kill needs
--result total_kill or --severity-after critical|p1.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--finding", required=True)
    ap.add_argument("--premise", required=True, help="identity|tenant|endpoint|method|timing|parameter|state|chain")
    ap.add_argument("--test", required=True, help="what was actually executed")
    ap.add_argument("--result", required=True, help="positive|negative|blocked|total_kill")
    ap.add_argument("--severity-after", default="", help="critical|high|medium|low|p1")
    ap.add_argument("--gate", default="", help="named hard gate if blocked/closed")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target)
    if not os.path.isdir(d):
        print(f"no campaign: {d}"); return 2
    row = {"id": a.finding, "premise": a.premise, "test": a.test, "result": a.result,
           "severity_after": a.severity_after.lower(), "gate": a.gate, "note": a.note,
           "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    p = os.path.join(d, "state", "escalations.jsonl")
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    # reflect total_kill back into findings.jsonl when proven
    if a.result == "total_kill" or a.severity_after.lower() in ("critical", "p1"):
        fp = os.path.join(d, "state", "findings.jsonl")
        if os.path.isfile(fp):
            rows = []
            seen = False
            for ln in open(fp, encoding="utf-8", errors="replace"):
                try:
                    r = json.loads(ln)
                except Exception:
                    continue
                if r.get("fid") == a.finding:
                    r["total_kill"] = True
                    if a.severity_after.lower() in ("critical", "p1"):
                        r["severity"] = "Critical"
                    seen = True
                rows.append(r)
            if seen:
                tmp = fp + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    for r in rows:
                        fh.write(json.dumps(r) + "\n")
                os.replace(tmp, fp)
    print(f"escalation logged: {a.finding} premise={a.premise} result={a.result}"
          + (f" gate={a.gate}" if a.gate else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
