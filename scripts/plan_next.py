#!/usr/bin/env python3
"""Print the next dispatch for a campaign from the state contract.

Reads only the artifacts defined in docs/state-contract.md and prints one JSON
object: {skill, test, success, reason, source}. The planner dispatches that and
nothing else. No dependencies, no network, no writes.
"""
import argparse
import json
import os
import sys

def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None

def load_jsonl(path):
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    except OSError:
        pass
    return rows

def emit(skill, test, success, reason, source, stage):
    print(json.dumps({
        "stage": stage,
        "skill": skill,
        "test": test,
        "success": success,
        "reason": reason,
        "source": source,
    }, indent=2))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="campaign work dir")
    a = ap.parse_args()
    root = os.path.abspath(a.root)

    q = load_json(os.path.join(root, "state/total_kill/kill-queue.json"))
    if q:
        primary = q.get("primary")
        for k in q.get("kills", []):
            if k.get("kill_id") != primary:
                continue
            if k.get("status") in ("confirmed",):
                emit("verification-gate", k.get("next_test"), k.get("success"),
                     "primary kill confirmed; prove it", "kill-queue", "prove")
                return
            if k.get("status") == "open":
                emit(k.get("next_skill") or "total-kill", k.get("next_test"),
                     k.get("success"), "primary kill open", "kill-queue", "kill")
                return

    edges = [e for e in load_jsonl(os.path.join(root, "state/chains.jsonl"))
             if e.get("status") not in ("confirmed", "dead") and e.get("next_skill")]
    if edges:
        e = edges[0]
        emit(e["next_skill"], e.get("next_test"), e.get("success"),
             "unconfirmed chain edge", "chains.jsonl", "chain")
        return

    tries = [r for r in load_jsonl(os.path.join(root, "state/escalations.jsonl"))
             if (r.get("end_state") or "open") == "open"]
    if tries:
        r = tries[-1]
        emit("escalation-on-landing", r.get("next_test"), r.get("next_test") or "response differs from baseline",
             "escalation attempt left open", "escalations.jsonl", "escalate")
        return

    hist = [r for r in load_jsonl(os.path.join(root, "state/historical/leads.jsonl"))
            if r.get("next_skill")]
    if hist:
        hist.sort(key=lambda r: int(r.get("priority") or 9))
        r = hist[0]
        emit(r["next_skill"], r.get("next_test"), r.get("success"),
             "historical lead waiting", "state/historical/leads.jsonl", "recon")
        return

    tests_dir = os.path.join(root, "state/tests")
    if os.path.isdir(tests_dir):
        for name in sorted(os.listdir(tests_dir)):
            rows = [r for r in load_jsonl(os.path.join(tests_dir, name, "results.jsonl"))
                    if r.get("next_skill")]
            if rows:
                r = rows[-1]
                emit(r["next_skill"], r.get("next_test"), r.get("success"),
                     "test result left open", f"tests/{name}", "test")
                return

    if os.path.exists(os.path.join(root, "state/recon/assets.jsonl")):
        emit("total-kill", "build the candidate kill table from the asset inventory",
             "one primary kill with an asset class", "assets present, no kill chosen", "recon", "recon")
        return

    emit("asset-harvest", "map the in-scope surface", "an asset inventory",
         "no state found", "bootstrap", "recon")

if __name__ == "__main__":
    sys.exit(main())
