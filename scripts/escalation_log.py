#!/usr/bin/env python3
"""escalation_log.py - append-only per-finding escalation ledger with enforced rules.

Doctrine: never stop below Critical/P1, but never loop silently. Each attempt is a row;
the writer enforces the rules so no model can talk past them:

  - premise must be NEW for that finding unless --reopen
  - proven_p1   requires --severity-after critical|p1 AND --evidence AND --verify-artifact
  - closed_negative requires 2 distinct-premise negatives AND --evidence AND --reopen
  - blocked     requires --gate AND --gate-owner (terminal hard_gate, reopen condition)
  - otherwise the row stays open, with --owner and --next-test

Derived, never typed: attempts, distinct premises, end_state, total_kill.
"""
import argparse
import fcntl
import json
import os
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")


def rows(p):
    out = []
    if os.path.isfile(p):
        for ln in open(p, encoding="utf-8", errors="replace"):
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--finding", required=True)
    ap.add_argument("--premise", required=True, help="identity|tenant|endpoint|method|timing|parameter|state|chain")
    ap.add_argument("--test", required=True)
    ap.add_argument("--result", required=True, help="positive|negative|blocked|total_kill")
    ap.add_argument("--severity-before", default="")
    ap.add_argument("--severity-after", default="")
    ap.add_argument("--evidence", default="")
    ap.add_argument("--verify-artifact", default="")
    ap.add_argument("--gate", default="")
    ap.add_argument("--gate-owner", default="")
    ap.add_argument("--owner", default="")
    ap.add_argument("--next-test", default="")
    ap.add_argument("--reopen", default="", help="what new evidence reopens a closed/parked finding")
    ap.add_argument("--kill-id", default="")
    ap.add_argument("--loop", default="")
    a = ap.parse_args()

    d = os.path.join(os.path.expanduser(a.base), a.target, "state")
    if not os.path.isdir(d):
        print(f"no state dir: {d}"); return 2
    p = os.path.join(d, "escalations.jsonl")
    lock = open(p + ".lock", "a+")
    fcntl.flock(lock, fcntl.LOCK_EX)
    prior = [r for r in rows(p) if r.get("id") == a.finding]
    premises = {r.get("premise") for r in prior}
    neg_premises = {r.get("premise") for r in prior if r.get("result") == "negative"}
    terminal = any(r.get("end_state") in ("proven_p1", "closed_negative", "hard_gate") for r in prior)
    if a.premise in premises and not a.reopen:
        print(f"REFUSED: premise '{a.premise}' already tried for {a.finding} (prior: {sorted(premises)}). Use another premise or --reopen.")
        return 3

    sev_after = a.severity_after.lower()
    end_state = "open"
    if terminal and not a.reopen:
        print(f"REFUSED: {a.finding} is already terminal ({'proven' if any(r.get('end_state')=='proven_p1' for r in prior) else 'parked'}). Pass --reopen to add a row.")
        return 3
    if a.result == "total_kill" or sev_after in ("critical", "p1"):
        if not a.evidence:
            print("REFUSED: proven_p1 needs --evidence"); return 3
        if not a.verify_artifact:
            print("REFUSED: proven_p1 needs --verify-artifact (verification-gate output)"); return 3
        if not os.path.isfile(a.verify_artifact):
            print(f"REFUSED: verify artifact not found: {a.verify_artifact}"); return 3
        try:
            body = open(a.verify_artifact, encoding="utf-8", errors="replace").read()
        except OSError as exc:
            print(f"REFUSED: verify artifact unreadable: {a.verify_artifact}: {exc}"); return 3
        if len(body.strip()) < 20:
            print(f"REFUSED: verify artifact is empty: {a.verify_artifact}"); return 3
        import re as _re
        verdict = ""
        m = _re.search(r'verdict\s*["\']?\s*[:=]\s*["\']?([A-Za-z_-]+)', body, _re.I)
        if m:
            verdict = m.group(1).lower()
        elif _re.search(r'(?im)^\s*(?:[-*]\s*)?PASS\b', body):
            verdict = "pass"
        if not verdict.startswith("pass"):
            print(f"REFUSED: verify artifact has no PASS verdict (found: {verdict or 'none'}) - a non-empty file is not proof: {a.verify_artifact}")
            return 3
        end_state = "proven_p1"
    elif a.result == "blocked":
        if not a.gate or not a.gate_owner:
            print("REFUSED: blocked needs --gate and --gate-owner"); return 3
        if not a.reopen:
            print("REFUSED: blocked needs a --reopen condition"); return 3
        end_state = "hard_gate"
    elif a.result == "negative":
        if len(neg_premises | {a.premise}) >= 2 and a.evidence and a.reopen:
            end_state = "closed_negative"
        elif not (a.owner and a.next_test):
            pass  # allowed, stays open
    if end_state == "open" and not (a.owner and a.next_test):
        print("note: row stays open; add --owner and --next-test for the next worker")

    row = {"id": a.finding, "loop": a.loop, "premise": a.premise, "test": a.test, "result": a.result,
           "severity_before": a.severity_before.lower(), "severity_after": sev_after,
           "end_state": end_state, "gate": a.gate, "gate_owner": a.gate_owner, "reopen": a.reopen,
           "evidence": a.evidence, "owner": a.owner, "next_test": a.next_test, "kill_id": a.kill_id,
           "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    with open(os.path.join(d, "thinking.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": a.finding, "lens": a.premise, "hypothesis": a.test,
                             "result": a.result, "ts": row["ts"]}) + "\n")

    # reflect derived state into findings.jsonl (same lock as state_log writers)
    fp = os.path.join(d, "findings.jsonl")
    fh_lock = None
    if os.path.isfile(fp):
        fh_lock = open(fp + ".lock", "a+")
        fcntl.flock(fh_lock, fcntl.LOCK_EX)
    if os.path.isfile(fp):
        out, seen = [], False
        for ln in open(fp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("fid") == a.finding:
                r["end_state"] = end_state
                r["total_kill"] = end_state == "proven_p1"
                r["attempts"] = len(prior) + 1
                if end_state == "proven_p1":
                    r["severity"] = "Critical"
                    r["status"] = "proven"
                elif end_state == "closed_negative":
                    r["status"] = "closed_negative"
                elif end_state == "hard_gate":
                    r["status"] = "hard_gate"
                seen = True
            out.append(r)
        if seen:
            tmp = fp + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                for r in out:
                    fh.write(json.dumps(r) + "\n")
            os.replace(tmp, fp)
    if fh_lock:
        fcntl.flock(fh_lock, fcntl.LOCK_UN); fh_lock.close()

    # consume the matching queue entry so the finding is re-evaluated next round
    qp = os.path.join(d, "escalation_queue.jsonl")
    qlock = open(qp + ".lock", "a+")
    fcntl.flock(qlock, fcntl.LOCK_EX)
    if os.path.isfile(qp):
        rows_q = []
        for ln in open(qp, encoding="utf-8", errors="replace"):
            try:
                q = json.loads(ln)
            except Exception:
                continue
            if q.get("id") == a.finding and q.get("premise") == a.premise and not q.get("done"):
                q["done"] = True
                q["done_ts"] = row["ts"]
            rows_q.append(q)
        tmpq = qp + ".tmp"
        with open(tmpq, "w", encoding="utf-8") as fh:
            for q in rows_q:
                fh.write(json.dumps(q) + "\n")
        os.replace(tmpq, qp)
    fcntl.flock(qlock, fcntl.LOCK_UN); qlock.close()
    qp = os.path.join(d, "escalation_queue.jsonl")
    qlock = open(qp + ".lock", "a+")
    fcntl.flock(qlock, fcntl.LOCK_EX)
    if os.path.isfile(qp):
        rows_q = []
        for ln in open(qp, encoding="utf-8", errors="replace"):
            try:
                q = json.loads(ln)
            except Exception:
                continue
            if q.get("id") == a.finding and q.get("premise") == a.premise and not q.get("done"):
                q["done"] = True
                q["done_ts"] = row["ts"]
            rows_q.append(q)
        tmpq = qp + ".tmp"
        with open(tmpq, "w", encoding="utf-8") as fh:
            for q in rows_q:
                fh.write(json.dumps(q) + "\n")
        os.replace(tmpq, qp)
    fcntl.flock(qlock, fcntl.LOCK_UN); qlock.close()
    fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
    print(f"logged {a.finding} premise={a.premise} result={a.result} -> end_state={end_state}"
          + (f" attempts={len(prior)+1}" if prior else " attempt=1"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
