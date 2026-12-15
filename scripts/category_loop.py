#!/usr/bin/env python3
"""category_loop.py - recursive category runner (recon 2 rounds, test 3 rounds).

A deterministic state machine the agent drives:
  next    -> print the next action (launch a subagent with a skill + model, or brief)
  advance -> record the result and move the pointer (routes by next_skill)
  brief   -> operator brief (leads/vault/graphs/status)

Phases:
  recon_chain (round1 tokenrouter-deepseek, round2 refuseless-qwen4-abliterated)
  recon_brief -> test_buckets (leads grouped by class owner, parallel cap 5)
  test_round1 -> findings_round (validator/chain/escalation/what-did-imiss = 3)
  retest_closed (2 subagents) -> operator_gate -> report_director -> done

Every landing: agent runs `aiyzen-hub feed` + `skill_sync` (vault/hub auto-update).

    python3 category_loop.py init   --category recon --target acme
    python3 category_loop.py next   --target acme
    python3 category_loop.py advance --target acme --result finding --next-skill hunt-ssrf
    python3 category_loop.py brief  --target acme
"""
import argparse
import contextlib
import fcntl
import json
import os
import re
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(S)
PHASES = {"recon_chain", "recon_brief", "test_buckets", "test_round1", "findings_round",
          "retest_closed", "escalation", "operator_gate", "report_director", "done"}
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
try:
    from aiyzen import config as aiyzen_config
except Exception:  # keep the loop usable even if the package cannot be imported
    aiyzen_config = None
MODELS = {
    "recon_r1": "opencode/big-pickle",
    "recon_r2": "opencode-go/subq-savant-1.4-free",
    "test_r1": "opencode/big-pickle",
    "test_r2": "refuseless/deepseek-v4.1-flash-abliterated",
    "test_r3": "opencode-go/deepseek-v4.1-flash",
}
CHAIN_PAIR = [
    "opencode-go/subq-savant-1.4-free",
    "refuseless/deepseek-v4.1-flash-abliterated-fast",
]
# diverse family pool: long-context + aggressive uncensored + a rotating free family
CHAIN_CORE = [
    "opencode-go/subq-savant-1.4-free",                 # long context, synthesis
    "refuseless/deepseek-v4.1-flash-abliterated-fast",  # aggression, proof
    "refuseless/qwen4-35b-abliterated",                 # uncensored, second family
]
ROTATE_FREE = [
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/flint-v1.1-free",
    "opencode/big-pickle",
]
# Round 3 = ALL free models, rotated per pair (opencode free group, TokenRouter free, CrowLLM free)
R3_FREE = [
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/flint-v1.1-free",
    "opencode/hy4-flash-free",
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/subq-savant-1.4-free",
]
RECON = ["asset-harvest", "historical-sweep", "osint-footprint", "host-coverage", "url-js-harvest",
         "js-endpoint-mining", "js-deobfuscation", "info-disclosure", "api-spec-recon", "visual-tech-recon",
         "mobile-recon", "hunt-shadow-api", "hunt-metrics-exposure", "url-normalization", "recon-ledger",
         "recon-scope-triage", "regression-hunting", "supply-chain-attack-recon", "bb-local-toolkit",
         "scope-policy", "redteam-mindset", "hub-lead-nodes", "recon-binary-apps", "recon-secrets-config", "recon-ai-llm", "recon-injection-mapping", "recon-push-notifications", "recon-oauth-dcr"]


def resolve_base(target, base=None):
    """Same order as aiyzen.config.resolve_base: explicit --base, per-target map, ~/<target>, config base, ~/recon."""
    if aiyzen_config is not None:
        return str(aiyzen_config.resolve_base(target, base))
    if base:
        return os.path.expanduser(base)
    return os.path.join(HOME, "recon")


def paths(target, base=None):
    d = os.path.join(resolve_base(target, base), target)
    return d, os.path.join(d, "state", "category_loop.json"), os.path.join(d, "state", "lead_status.jsonl")


def load(p):
    try:
        return json.load(open(p))
    except Exception:
        return {}


def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(o, fh, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, p)


@contextlib.contextmanager
def locked(p):
    """Serialize read-modify-write of the loop state across concurrent next/advance."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lk = open(p + ".lock", "w")
    try:
        fcntl.flock(lk, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(lk, fcntl.LOCK_UN)
        lk.close()


def init(a):
    d, sp, _ = paths(a.target, getattr(a, "base", None))
    st = {"target": a.target, "category": a.category, "phase": "recon_chain", "round": 1,
          "skill_idx": 0, "bucket_idx": 0, "models": MODELS, "ts": datetime.now(timezone.utc).isoformat()}
    save(sp, st)
    print(f"init {a.category}/{a.target}: phase=recon_chain round1 model={MODELS['recon_r1']}")


def top_focus(d):
    import json as _j
    p = os.path.join(d, "state", "top_issues.json")
    try:
        d2 = _j.load(open(p))
    except Exception:
        return []
    out = []
    for it in d2.get("items", [])[:5]:
        nxt = str(it.get("next", ""))
        skill = ""
        for tok in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+", nxt):
            if tok not in ("deep-dive", "chain-hunt"):
                skill = tok
        out.append({"title": it.get("title"), "score": it.get("score"), "next": nxt, "skill": skill or "escalation-on-landing"})
    return out


TERMINAL = ("proven_p1", "closed_negative", "hard_gate")


def open_findings(d):
    import json as _j
    st = {}
    try:
        for ln in open(os.path.join(d, "state", "escalations.jsonl"), encoding="utf-8", errors="replace"):
            try:
                r = _j.loads(ln)
                st[r.get("id")] = r.get("end_state") or "open"
                if r.get("fid"):
                    st[r.get("fid")] = r.get("end_state") or "open"
            except Exception:
                pass
    except OSError:
        pass
    out = []
    try:
        for ln in open(os.path.join(d, "state", "findings.jsonl"), encoding="utf-8", errors="replace"):
            try:
                r = _j.loads(ln)
            except Exception:
                continue
            fid = r.get("fid") or r.get("id")
            if (st.get(fid, st.get(r.get("id"), "open"))) not in TERMINAL:
                out.append(r)
    except OSError:
        pass
    return out


def next_action(a):
    d, sp, _ = paths(a.target, getattr(a, "base", None))
    st = load(sp)
    if not st:
        print("not initialized", file=sys.stderr); return 2
    if os.path.exists(os.path.join(d, "state", "PAUSE_TESTING")):
        print(json.dumps({"action": "paused", "target": a.target,
                          "note": "state/PAUSE_TESTING present; remove it to resume"}))
        return 0
    ph = st["phase"]
    if open_findings(d) and ph in ("operator_gate", "done"):
        st["phase"] = "escalation"; save(sp, st); ph = "escalation"
    import subprocess as _sp
    try:
        _sp.run([sys.executable, os.path.join(S, "escalation_autostart.py"), "--target", a.target, "--base", getattr(a, "base", None) or os.path.join(HOME, "recon")],
                capture_output=True, timeout=60)
    except Exception:
        pass
    opened = open_findings(d)
    focus = top_focus(d)
    if focus:
        print(f"TOP focus: " + " | ".join(f"{f['title']} -> {f['skill']}" for f in focus[:3]), file=sys.stderr)
        print("ESCALATION GATE: no finding closes below Critical/P1 (total-kill); Medium/Low are unfinished.", file=sys.stderr)
    if opened and not getattr(a, "force", False):
        print(f"ESCALATION GATE: {len(opened)} finding(s) not terminal (proven_p1/closed_negative/hard_gate) - report blocked", file=sys.stderr)
        print(json.dumps({"action": "escalate", "phase": ph, "target": a.target,
                          "skill": "escalation-on-landing",
                          "findings": [{"id": r.get("fid"), "severity": r.get("severity"),
                                        "attempts": r.get("attempts", 0), "state": r.get("end_state") or "open"} for r in opened],
                          "focus": focus,
                          "rule": "no report below High; no park without terminal row (2 premises + gate + reopen); use escalation_log.py"}))
        return 0
    if ph == "recon_chain":
        if st["skill_idx"] < len(RECON):
            r = st["round"]
            def model_at(i):
                if r == 1: return MODELS["recon_r1"]
                if r == 2: return MODELS["recon_r2"]
                return R3_FREE[((i // 2) + st.get("round", 3)) % len(R3_FREE)]
            batches = []
            for j in range(5):  # 5 parallel subagents (hard cap)
                i = st["skill_idx"] + j * 2
                grp = RECON[i:i + 2]
                if not grp:
                    break
                batches.append({"skills": grp, "model": model_at(i)})
            st["pending_batch"] = sum(len(b["skills"]) for b in batches)
            st["pending_sizes"] = [len(b["skills"]) for b in batches]
            save(sp, st)
            print(json.dumps({"action": "launch_parallel", "cap": 5, "per_model_cap": 2, "phase": "recon", "round": st["round"],
                              "batches": batches, "target": a.target, "focus": top_focus(d),
                              "note": "up to 5 parallel subagents (hard cap), max 2 per model, max 2 skills each; brief every worker for actual escalation/expansion tests with full brain/nodes/skills access, never a severity argument; each landing: aiyzen-hub feed + skill_sync; consume focus[] first"}))
            return 0
        if st["round"] < 4:
            st.update({"round": st["round"] + 1, "skill_idx": 0}); save(sp, st)
            print(json.dumps({"action": "next_round", "round": st["round"], "target": a.target,
                              "note": "call next again for the parallel batches"}))
            return 0
        st["phase"] = "recon_brief"; save(sp, st)
    if ph in ("recon_brief",):
        print(json.dumps({"action": "brief", "phase": "recon_brief", "target": a.target,
                          "note": "operator brief, then bucket leads by class"})); return 0
    if ph == "test_buckets":
        print(json.dumps({"action": "launch_parallel", "cap": 5, "per_model_cap": 2, "phase": "test_round1",
                          "model": MODELS["test_r1"], "target": a.target,
                          "note": "one subagent per lead class bucket (owner skill), max 5 in parallel, max 2 per model; mission-first briefs with full brain access"})); return 0
    if ph == "test_round1":
        print(json.dumps({"action": "launch", "phase": "findings_round", "concurrency": 5, "target": a.target,
                          "skills": ["verification-gate", "chain-hunt", "escalation-on-landing", "what-did-imiss"],
                          "model": MODELS["test_r2"], "note": "findings + closed-retest(2) with 3rd model"})); return 0
    if ph == "retest_closed":
        print(json.dumps({"action": "launch", "phase": "retest_closed", "concurrency": 5,
                          "model": MODELS["test_r3"], "target": a.target,
                          "note": "re-test closed leads; 3-try marker then close"})); return 0
    if ph == "operator_gate":
        print(json.dumps({"action": "operator_gate", "target": a.target,
                          "note": "MANDATORY: brief operator; findings -> report-director; then manual"})); return 0
    print(json.dumps({"action": "done", "phase": ph, "target": a.target}))
    return 0


def advance(a):
    d, sp, ls = paths(a.target, getattr(a, "base", None))
    st = load(sp)
    if not st: print("not initialized", file=sys.stderr); return 2
    if a.next_skill:
        sdir = os.path.join(ROOT, "skills")
        if os.path.isdir(sdir) and not os.path.isdir(os.path.join(sdir, a.next_skill)):
            print(f"unknown skill: {a.next_skill} (not in the catalogue at {sdir})", file=sys.stderr)
            return 2
    now = datetime.now(timezone.utc).isoformat()
    if a.result:
        open(ls, "a").write(json.dumps({"ts": now, "lead": a.lead or "",
                                        "skill": a.skill or "", "result": a.result, "attempt": a.attempt or 0,
                                        "next_skill": a.next_skill or ""}) + "\n")
    st["last_action"] = now; st["last_result"] = a.result or ""; st["last_next_skill"] = a.next_skill or ""; st["last_skill"] = a.skill or a.next_skill or ""
    st["advances"] = int(st.get("advances", 0)) + 1
    ph = st["phase"]
    opened = open_findings(d)
    if ph == "escalation" and not opened:
        st["phase"] = "operator_gate"; save(sp, st)
        print("escalation cleared (every finding terminal) -> operator_gate")
        return 0
    if opened and ph in ("operator_gate", "done") and not getattr(a, "force", False):
        st["phase"] = "escalation"
        save(sp, st)
        print(f"advance: held at escalation - {len(opened)} finding(s) not terminal (use --force to override)")
        return 0
    import subprocess as _sp
    try:
        _sp.run([sys.executable, os.path.join(S, "escalation_autostart.py"), "--target", a.target, "--base", getattr(a, "base", None) or os.path.join(HOME, "recon")],
                capture_output=True, timeout=60)
    except Exception:
        pass
    opened = open_findings(d)
    focus = top_focus(d)
    if focus:
        print(f"TOP focus: " + " | ".join(f"{f['title']} -> {f['skill']}" for f in focus[:3]), file=sys.stderr)
        print("ESCALATION GATE: no finding closes below Critical/P1 (total-kill); Medium/Low are unfinished.", file=sys.stderr)
    if opened and not getattr(a, "force", False):
        # persist the landing before the gate return, otherwise last_action is
        # silently discarded and loop_monitor reports a stale heartbeat forever
        save(sp, st)
        print(f"ESCALATION GATE: {len(opened)} finding(s) not terminal (proven_p1/closed_negative/hard_gate) - report blocked", file=sys.stderr)
        print(json.dumps({"action": "escalate", "phase": ph, "target": a.target,
                          "skill": "escalation-on-landing",
                          "findings": [{"id": r.get("fid"), "severity": r.get("severity"),
                                        "attempts": r.get("attempts", 0), "state": r.get("end_state") or "open"} for r in opened],
                          "focus": focus,
                          "rule": "no report below High; no park without terminal row (2 premises + gate + reopen); use escalation_log.py"}))
        return 0
    if ph == "recon_chain":
        pend = int(st.get("pending_batch", 0) or 0)
        sizes = st.get("pending_sizes") or []
        if sizes:
            step = int(sizes.pop(0))
            st["pending_sizes"] = sizes
        elif pend > 0:
            # legacy state written before pending_sizes existed
            step = min(int(st.get("pending_per", 2) or 2), pend)
        else:
            step = 1
        if pend > 0:
            st["pending_batch"] = max(0, pend - step)
            if st["pending_batch"] == 0:
                st.pop("pending_per", None)
        st["skill_idx"] += max(1, step)
        if st["skill_idx"] >= len(RECON) and st["round"] >= 4:
            st["phase"] = "recon_brief"
    elif ph == "recon_brief":
        st["phase"] = "test_buckets"
    elif ph == "test_buckets":
        st["phase"] = "test_round1"
    elif ph == "test_round1":
        st["phase"] = "retest_closed"
    elif ph == "retest_closed":
        st["phase"] = "operator_gate"
    elif ph == "operator_gate":
        st["phase"] = "report_director"
    elif ph == "report_director":
        st["phase"] = "done"
    save(sp, st)
    print(f"advanced -> {st['phase']} (round {st.get('round')})")
    return 0


def chain_plan(a):
    """Chain-hunt runs two models in parallel: subq (4M context) + deepseek 1214-fast."""
    d, sp, _ = paths(a.target, getattr(a, "base", None))
    top = top_focus(d)
    open_rows = []
    for ln in (open(os.path.join(d, "state", "escalations.jsonl")) if os.path.isfile(os.path.join(d, "state", "escalations.jsonl")) else []):
        try:
            r = json.loads(ln)
            if (r.get("end_state") or "open") == "open":
                open_rows.append(r.get("id"))
        except Exception:
            pass
    # rotate the free-family worker so the same model is not asked twice in a row
    rotp = os.path.join(d, "state", "chain_rotation.json")
    try:
        rot = int(json.load(open(rotp)).get("i", 0))
    except Exception:
        rot = 0
    free_model = ROTATE_FREE[rot % len(ROTATE_FREE)]
    try:
        json.dump({"i": rot + 1, "last": free_model}, open(rotp, "w"))
    except OSError:
        pass
    lanes = [
        {"skill": "chain-hunt", "model": CHAIN_CORE[0],
         "brief": "long-context chain builder: cross-finding, cross-host, cross-class chains; cite evidence"},
        {"skill": "chain-hunt", "model": CHAIN_CORE[1],
         "brief": "fast independent aggressive chain pass; no shared notes with other workers"},
        {"skill": "chain-hunt", "model": CHAIN_CORE[2],
         "brief": "uncensored second-family chain pass; challenge assumptions, no shared notes"},
        {"skill": "chain-hunt", "model": free_model,
         "brief": "free-family independent pass; rotate so no model is asked twice for the same finding"},
    ]
    print(json.dumps({
        "action": "launch_parallel", "cap": 5, "phase": "chain_hunt", "target": a.target,
        "findings_open": sorted(set(open_rows)),
        "focus": top,
        "lanes": lanes,
        "diversity": {"rule": "never ask the same model twice for the same finding; rotate free family per run", "rotated_free": free_model},
        "paths": {
            "independent": "state/chain_candidates/<model>.jsonl  (each worker writes ONLY its own file, no shared notes)",
            "synthesis": "state/chain_candidates/_synthesis.jsonl  (subq second opinion, still not canonical)",
            "canonical": "state/chains.jsonl  (written only by the MAIN AGENT via chain_merge.py)",
        },
        "consolidation": {
            "owner": "main-agent",
            "command": "python3 scripts/chain_merge.py --target <t> --write",
            "rule": "dedupe by edge+root cause, votes = distinct models, corroborated >= 2, single-model kept as weak; then verification-gate on corroborated rows only",
        },
        "synthesis": {
            "step": 1,
            "model": CHAIN_PAIR[0],
            "skill": "chain-hunt",
            "brief": "second opinion / synthesis: take BOTH candidate sets (yours and deepseek's), reject weak edges, rank cross-finding/cross-class chains, state confidence + the exact evidence each edge needs",
        },
        "verify_aggressive": {
            "step": 2,
            "model": CHAIN_PAIR[1],
            "skill": "chain-hunt",
            "brief": "aggressive proof pass on the synthesised top chains: try to execute each edge, write the request/response or record the negative",
        },
    }))


def brief(a):
    d, sp, ls = paths(a.target, getattr(a, "base", None))
    st = load(sp)
    statuses = {}
    if os.path.isfile(ls):
        for line in open(ls):
            try:
                r = json.loads(line); statuses[r["result"]] = statuses.get(r["result"], 0) + 1
            except Exception:
                pass
    led = os.path.join(d, "state", "leads.jsonl")
    n = sum(1 for _ in open(led)) if os.path.isfile(led) else 0
    print(json.dumps({"target": a.target, "phase": st.get("phase"), "round": st.get("round"),
                      "leads": n, "statuses": statuses,
                      "vault": os.path.join(d, "03_vaults", f"{a.target}_obsidian_vault")}, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["init", "next", "advance", "brief", "chain"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--category", default="recon")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=None)
    ap.add_argument("--result"); ap.add_argument("--next-skill"); ap.add_argument("--lead"); ap.add_argument("--skill")
    ap.add_argument("--attempt", type=int, default=0)
    a = ap.parse_args()
    fn = {"init": init, "next": next_action, "advance": advance, "brief": brief, "chain": chain_plan}[a.cmd]
    if a.cmd in ("init", "next", "advance"):
        _d, sp, _ls = paths(a.target, a.base)
        with locked(sp):
            return fn(a)
    return fn(a)


if __name__ == "__main__":
    sys.exit(main())
