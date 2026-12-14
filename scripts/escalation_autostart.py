#!/usr/bin/env python3
"""escalation_autostart.py - the loop starts escalation the moment a finding lands.

Open findings queue for escalation automatically; those with no ledger row get an
initial `open` row with the next untried premise. Terminal findings are skipped.

    python3 escalation_autostart.py --target kraken
    python3 escalation_autostart.py --auto
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
TERMINAL = ("proven_p1", "closed_negative", "hard_gate")
NEXT = {
    "identity": "replay as account B / token swap",
    "tenant": "cross-tenant object read",
    "endpoint": "alternate handler / argv route",
    "method": "method override / GET vs POST",
    "state": "race the state transition (single-packet)",
    "chain": "chain into custody/vip/ws-auth cluster",
}


def process(target, base):
    st = os.path.join(os.path.expanduser(base), target, "state")
    fp = os.path.join(st, "findings.jsonl")
    if not os.path.isfile(fp):
        return 0
    lp = os.path.join(st, "escalations.jsonl")
    led, premises = set(), {}
    if os.path.isfile(lp):
        for ln in open(lp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            led.add(r.get("id"))
            premises.setdefault(r.get("id"), []).append(r.get("premise"))
    qp = os.path.join(st, "escalation_queue.jsonl")
    queued = set()
    if os.path.isfile(qp):
        for ln in open(qp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
                if not r.get("done"):
                    queued.add(r.get("id"))
            except Exception:
                pass
    opened = 0
    for ln in open(fp, encoding="utf-8", errors="replace"):
        try:
            f = json.loads(ln)
        except Exception:
            continue
        fid = f.get("fid") or f.get("id")
        if not fid or (f.get("end_state") or "open") in TERMINAL:
            continue
        if fid in queued:
            continue
        tried = premises.get(fid, [])
        premise = next((p for p in NEXT if p not in tried), "chain")
        if fid not in led:
            row = {"id": fid, "loop": "auto", "premise": premise, "test": "AUTO-OPEN: escalation pending",
                   "result": "positive", "severity_before": f.get("severity", ""), "severity_after": "",
                   "end_state": "open", "gate": "", "gate_owner": "", "reopen": "",
                   "evidence": "", "owner": "escalation-on-landing", "next_test": NEXT.get(premise, ""),
                   "kill_id": "", "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            with open(lp, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(row) + "\n")
            opened += 1
        with open(qp, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": fid, "premise": premise, "next": NEXT.get(premise, ""),
                                 "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
    return opened


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--auto", action="store_true")
    a = ap.parse_args()
    if a.auto:
        base = os.path.expanduser(a.base)
        n = 0
        for t in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            d = os.path.join(base, t)
            if os.path.isdir(d) and os.path.isfile(os.path.join(d, "state", "findings.jsonl")):
                n += process(t, a.base)
        if n:
            print(f"escalation_autostart: opened {n} finding(s)")
        return 0
    if not a.target:
        ap.error("--target required unless --auto")
    n = process(a.target, a.base)
    if n:
        print(f"escalation_autostart: opened {n} finding(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
