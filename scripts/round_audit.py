#!/usr/bin/env python3
"""round_audit.py - deterministic per-round coverage audit.

Runs after every hunt round and turns state files into a gap ledger plus owned
follow-ups. The model reads the report, but the numbers are computed here so the
audit cannot be talked out of them.

Usage:
  python3 scripts/round_audit.py --target acme --round 3
  python3 scripts/round_audit.py --target acme --round 3 --json

Outputs under ~/recon/<target>/audit/:
  round-<n>.json      machine report
  round-<n>.md        human report
  followups.jsonl     one owned action per line (regenerated each round)
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

REQ = re.compile(r"^(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\b|HTTP/[0-9]|curl\s", re.M)


def read_lines(path):
    if not os.path.isfile(path):
        return []
    return [line.rstrip("\n") for line in open(path, encoding="utf-8", errors="replace") if line.strip()]


def read_tsv(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    for line in open(path, encoding="utf-8", errors="replace"):
        parts = line.rstrip("\n").split("\t")
        if parts and any(parts):
            rows.append(parts)
    return rows


def read_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows


def norm_url(value):
    value = value.strip()
    value = re.sub(r"^https?://[^/]+", "", value)
    return value.split("?")[0] or "/"


def main():
    ap = argparse.ArgumentParser(description="per-round coverage audit")
    ap.add_argument("--target", required=True)
    ap.add_argument("--round", type=int, default=0)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    t = os.path.expanduser(args.target)
    root = os.path.expanduser(args.base)
    d = os.path.join(root, t) if not os.path.isabs(t) else t
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3

    hosts = sorted(set(read_lines(os.path.join(d, "hosts.txt"))))
    loop = read_tsv(os.path.join(d, "state", "loop.jsonl"))
    loop_hosts = {r[2] for r in loop if len(r) >= 8}
    loop_endpoints = {norm_url(r[4]) for r in loop if len(r) >= 8}
    hosts_untested = [h for h in hosts if h not in loop_hosts]

    endpoints = sorted({norm_url(u) for u in read_lines(os.path.join(d, "mine", "urls.txt"))})
    proofs = read_tsv(os.path.join(d, "mine", "proof.tsv"))
    proved = {norm_url(r[1]) for r in proofs if len(r) >= 2}
    endpoints_unproved = [e for e in endpoints if e not in proved and e not in loop_endpoints]

    params = sorted(set(read_lines(os.path.join(d, "state", "params.txt"))))
    queued = {p for p in re.findall(r"[?&]([A-Za-z0-9_]+)=", "\n".join(read_lines(os.path.join(d, "state", "inject_queue.txt"))))}
    params_unqueued = [p for p in params if p not in queued]

    js = read_lines(os.path.join(d, "urls", "js.txt"))
    deob = read_tsv(os.path.join(d, "state", "deob.tsv"))
    deob_done = {r[0] for r in deob if len(r) >= 2 and ("map=hit" in "\t".join(r) or "unpack=done" in "\t".join(r))}
    js_undone = [u for u in js if u not in deob_done]

    gaps = [r for r in read_tsv(os.path.join(d, "state", "gaps.tsv")) if len(r) >= 3 and r[2] == "pending"]
    identities_pending = []
    for line in read_lines(os.path.join(d, "state", "identities.jsonl")):
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("accounts") == "pending" or obj.get("breach") == "pending":
            identities_pending.append(obj.get("email", "?"))

    weak = []
    fdir = os.path.join(d, "findings")
    if os.path.isdir(fdir):
        for name in sorted(os.listdir(fdir)):
            path = os.path.join(fdir, name)
            if os.path.isfile(path) and path.endswith((".md", ".txt")):
                text = open(path, encoding="utf-8", errors="replace").read()
                if not REQ.search(text):
                    weak.append(os.path.relpath(path, d))

    tool_fail = []
    for r in read_tsv(os.path.join(d, "state", "sources.tsv")):
        if len(r) >= 2:
            try:
                if float(r[1]) == 0:
                    tool_fail.append({"kind": "source-zero", "anchor": r[0]})
            except ValueError:
                pass
    for r in deob:
        joined = "\t".join(r)
        if "fetch=fail" in joined or "map=invalid" in joined:
            tool_fail.append({"kind": "bundle", "anchor": r[0]})

    chains = read_jsonl(os.path.join(d, "state", "chains.jsonl"))
    chain_nodes = set()
    for c in chains:
        chain_nodes.update(c.get("nodes") or [])
    chain_unverified = [
        c for c in chains
        if c.get("status") in ("candidate", "testing", "inferred")
        or (c.get("edges") and not c.get("transition"))
    ]
    findings_log = read_jsonl(os.path.join(d, "state", "findings.jsonl"))
    confirmed_findings = [f.get("id") for f in findings_log if f.get("status") == "confirmed" and f.get("id")]
    chain_orphans = [fid for fid in confirmed_findings if fid not in chain_nodes]

    followups = []

    def add(ftype, anchor, action, owner, priority=2, effort=1):
        score = {1: 6, 2: 12, 3: 27, 4: 60}[priority] / effort
        followups.append({
            "type": ftype, "anchor": anchor, "action": action,
            "owner": owner, "priority": priority, "score": round(score, 2),
            "status": "open",
        })

    for h in hosts_untested[:200]:
        add("host_untested", h, "resolve, fingerprint and run the 21-cell matrix", "expansion-loop", 3)
    for e in endpoints_unproved[:200]:
        add("endpoint_unproved", e, "probe method x host, then replay in two identities", "url-normalization", 2)
    for p in params_unqueued[:200]:
        add("param_unqueued", p, "stamp FUZZ and fuzz the parameter", "url-normalization", 2)
    for j in js_undone[:100]:
        add("bundle_undone", j, "run the map/unpack/read ladder", "js-deobfuscation", 1)
    for g in gaps[:200]:
        add("cell_pending", f"{g[0]}/{g[1]}", "mark the cell with request/response or n/a with evidence", "expansion-loop", 2)
    for e in identities_pending[:100]:
        add("identity_pending", e, "finish accounts and breach checks, then replay the session", "identity-impersonation", 2)
    for w in weak[:100]:
        add("evidence_gap", w, "reproduce and capture request/response, or demote the claim", "report-director", 3, 2)
    for f in tool_fail[:100]:
        add("tool_gap", f["anchor"], "rerun with parity check before accepting a zero", "asset-harvest", 2)
    for fid in chain_orphans[:100]:
        add("chain_orphan", fid, "test whether this finding enables another confirmed finding", "chain-hunt", 2)
    for c in chain_unverified[:100]:
        add("chain_unverified", c.get("id", "?"), "prove the transition or mark it inferred", "chain-hunt", 2)

    # FORCED THINKING: every weak finding (below the value bar) with an un-tried
    # lens is re-surfaced every round until it is thought out. This is what makes
    # the engine iterate/escalate/chain weak findings instead of killing them early.
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import thinking as _think
        tstatus, _tbar = _think.lens_status(d)
    except Exception:
        tstatus = []
    thinking_gap = [s for s in tstatus if not s.get("thought_out")]
    for s in thinking_gap[:100]:
        pending = "/".join(s.get("lenses_pending", []))
        add("think_deepen", s.get("id", "?"),
            f"THINK {pending}: iterate variants, escalate capability/impact, chain it; record each lens",
            "escalation-thinking", 3)

    # VARIANT PASS: every confirmed strong finding must spawn a sibling hunt.
    hero = []
    try:
        import sys as _vsys
        _vsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import finding_value as _fv
        vchains = read_jsonl(os.path.join(d, "state", "chains.jsonl"))
        vcontract = _fv.load_contract(os.path.join(d, "state", "scope.json"))
        vbar = vcontract.get("min_value") or _fv.BAR
        for f in findings_log:
            if f.get("status") == "confirmed" and _fv.value_of(f, vchains, vcontract)[0] >= vbar:
                hero.append(f.get("id"))
    except Exception:
        hero = []
    tested = set()
    vt = os.path.join(d, "state", "variants_tested.tsv")
    if os.path.isfile(vt):
        blob = open(vt, encoding="utf-8", errors="replace").read()
        tested = {h for h in hero if h and h in blob}
    for hid in hero[:50]:
        if hid and hid not in tested:
            add("variant_pass", hid, "found the pattern once; hunt its siblings (source scan or black-box)",
                "hunt-variant", 2)

    followups.sort(key=lambda x: (-x["score"], x["owner"], x["anchor"]))
    counts = {
        "hosts_total": len(hosts), "hosts_tested": len(hosts) - len(hosts_untested),
        "hosts_untested": len(hosts_untested),
        "endpoints_discovered": len(endpoints), "endpoints_unproved": len(endpoints_unproved),
        "params_total": len(params), "params_unqueued": len(params_unqueued),
        "js_total": len(js), "js_undone": len(js_undone),
        "cells_pending": len(gaps), "identities_pending": len(identities_pending),
        "findings_weak": len(weak), "tool_failures": len(tool_fail),
        "chains_total": len(chains), "chains_confirmed": len([c for c in chains if c.get("status") == "confirmed"]),
        "chain_unverified": len(chain_unverified), "chain_orphans": len(chain_orphans),
    }
    verdict = "incomplete" if any([hosts_untested, endpoints_unproved, params_unqueued, gaps, js_undone]) else "covered"

    report = {
        "target": t, "round": args.round, "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "counts": counts, "verdict": verdict,
        "followups": followups,
        "by_owner": dict(Counter(f["owner"] for f in followups)),
        "by_type": dict(Counter(f["type"] for f in followups)),
    }

    adir = os.path.join(d, "audit")
    os.makedirs(adir, exist_ok=True)
    with open(os.path.join(adir, f"round-{args.round}.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
        fh.write("\n")
    with open(os.path.join(adir, "followups.jsonl"), "w", encoding="utf-8") as fh:
        for f in followups:
            fh.write(json.dumps(f, sort_keys=True) + "\n")

    # rebuild the reasoning tree (goal -> class -> intent -> expected fact)
    try:
        import sys as _sys
        _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import intent_plan as _plan
        _plan.build_and_write(d)
    except Exception:
        pass

    lines = [
        f"# Round {args.round} audit: {t}",
        "",
        f"Generated: {report['generated']}",
        f"Verdict: **{verdict}**",
        "",
        "## Coverage",
        "",
        f"- Hosts: {counts['hosts_tested']}/{counts['hosts_total']} tested, {counts['hosts_untested']} untested",
        f"- Endpoints: {counts['endpoints_discovered']} discovered, {counts['endpoints_unproved']} unproved",
        f"- Parameters: {counts['params_total']} total, {counts['params_unqueued']} unqueued",
        f"- JS bundles: {counts['js_total']} total, {counts['js_undone']} without map or unpack",
        f"- Matrix cells pending: {counts['cells_pending']}",
        f"- Identities pending: {counts['identities_pending']}",
        f"- Findings without request/response: {counts['findings_weak']}",
        f"- Tool failures: {counts['tool_failures']}",
        f"- Chains: {counts['chains_total']} total, {counts['chains_confirmed']} confirmed, {counts['chain_unverified']} unverified",
        f"- Confirmed findings not in a chain: {counts['chain_orphans']}",
        "",
        "## Follow-ups by owner",
        "",
    ]
    for owner, n in report["by_owner"].items():
        lines.append(f"- {owner}: {n}")
    lines += ["", "## Top actions", ""]
    for f in followups[:30]:
        lines.append(f"- P{f['priority']} `{f['owner']}` {f['action']} | anchor: `{f['anchor']}`")
    lines += ["", "Machine ledger: `audit/followups.jsonl`", ""]
    with open(os.path.join(adir, f"round-{args.round}.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"round={args.round} verdict={verdict} followups={len(followups)}")
        for k, v in counts.items():
            print(f"  {k}={v}")
    return 0 if verdict != "incomplete" else 1


if __name__ == "__main__":
    sys.exit(main())
