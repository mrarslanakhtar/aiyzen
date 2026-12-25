#!/usr/bin/env python3
"""campaign_loop.py - end-to-end campaign state machine for AIYZEN.

Phases: recon -> rank -> surface -> hunt -> validate -> chain -> audit -> advisor? -> report -> hostile -> done.
Each round runs hunt, then a deterministic audit; audit gaps become the next
round's hunt input. The controller never files or submits anything.

Usage:
  python3 scripts/campaign_loop.py init --scope engagement.json
  python3 scripts/campaign_loop.py status --target acme
  python3 scripts/campaign_loop.py next --target acme
  python3 scripts/campaign_loop.py round --target acme
  python3 scripts/campaign_loop.py run --target acme --max-rounds 5
  python3 scripts/campaign_loop.py run --target acme --dry-run

Agent command defaults to: opencode run --agent build --auto
Override with --agent-cmd 'opencode run --agent build --auto' or AIYZEN_AGENT_CMD.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from datetime import datetime, timezone

PHASES = ["recon", "rank", "surface", "hunt", "validate", "chain", "audit", "deepen", "advisor", "report", "hostile", "done"]
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def tdir(base, target):
    return os.path.join(os.path.expanduser(base), target)


def state_path(d):
    return os.path.join(d, "state", "campaign.json")


def load_state(d):
    p = state_path(d)
    if not os.path.exists(p):
        # Older engagements may lack campaign.json; bootstrap a minimal state
        # instead of crashing so status/audit keep working on existing dirs.
        return {
            "target": os.path.basename(os.path.normpath(d)),
            "created": now(),
            "updated": now(),
            "phase": "recon",
            "round": 0,
            "max_rounds": 6,
            "history": [],
        }
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def save_state(d, state):
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    with open(state_path(d), "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
        fh.write("\n")


def ensure_dirs(d):
    for sub in ("state", "urls", "mine", "deob", "disclosure", "osint", "identity", "audit", "findings", "evidence", "notes"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)


def read_scope(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_init(args):
    scope = read_scope(args.scope)
    name = args.target or scope.get("name") or "engagement"
    d = tdir(args.base, name)
    ensure_dirs(d)
    with open(os.path.join(d, "state", "scope.json"), "w", encoding="utf-8") as fh:
        json.dump(scope, fh, indent=2, sort_keys=True)
        fh.write("\n")
    state = {
        "target": name,
        "created": now(),
        "updated": now(),
        "phase": "recon",
        "round": 0,
        "max_rounds": args.max_rounds,
        "history": [],
        "stop_reason": None,
        "scope": scope,
        "budget": {"max_minutes": args.max_minutes,
                   "max_calls": getattr(args, "max_calls", 40) or 40,
                   "stall_rounds": getattr(args, "stall_rounds", 3) or 3,
                   "max_interventions": 3, "started": time.time()},
    }
    save_state(d, state)
    print(f"initialized {d} phase=recon round=0")
    return 0


def print_status(state):
    print(f"target={state['target']} phase={state['phase']} round={state['round']} stop={state.get('stop_reason')}")
    print(f"scope: in={len(state.get('scope', {}).get('in_scope', []))} out={len(state.get('scope', {}).get('out_of_scope', []))}")
    budget = state.get("budget", {})
    print(f"budget: max_calls={budget.get('max_calls', state.get('max_calls', 40))} "
          f"max_minutes={budget.get('max_minutes', state.get('max_minutes', 240))} "
          f"stall_rounds={state.get('stall_rounds', budget.get('stall_rounds', 3))}")
    print(f"progress: best_value={state.get('best_value', 0)} flat_rounds={state.get('flat_rounds', 0)} "
          f"interventions={state.get('interventions', 0)} killshot={state.get('killshot', False)} wrap_up={state.get('wrap_up', False)}")
    h = state.get("history", [])
    if h:
        last = h[-1]
        print(f"last: {last.get('phase')} {last.get('status')} {last.get('note', '')}")
    print("history: " + " -> ".join(f"{x['phase']}({x['status']})" for x in h[-8:]))


def read_followups(d, limit=20):
    path = os.path.join(d, "audit", "followups.jsonl")
    rows = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows[:limit]


def build_prompt(state, d):
    target = state["target"]
    phase = state["phase"]
    scope = state.get("scope", {})
    contract = scope.get("impact_contract") or {}
    impact_block = (
        f"IMPACT TARGET: {' > '.join(contract.get('impact_target') or ['fund_loss', 'auth_bypass', 'pii_mass', 'priv_esc', 'gated_data', 'tamper'])}.\n"
        f"MIN REPORT VALUE: {contract.get('min_value') or 15}. MAX MEDIUMS: {contract.get('max_mediums_reported', 1)}. "
        f"P1 DEADLINE: round {contract.get('p1_deadline_round', 2)}.\n"
        "If no confirmed lead reaches the target class by the deadline, redirect to the strongest value lead; never report a field of Mediums.\n"
        "FORCED THINKING: for every finding below the value bar, run escalation-thinking (iterate variants, escalate capability/impact, chain it) and record each lens with\n"
        f"  python3 {SCRIPT_DIR}/thinking.py --append --target {target} --id ID --lens iterate|escalate|chain --hypothesis .. --test .. --result ..\n"
        "Do not close a weak finding until all three lenses have a test.\n"
    )
    rules = scope.get("rules") or {}
    rps = rules.get("max_rps") or rules.get("rate_limit") or 2
    noise_block = (
        f"RATE (low and slow): about {rps} request(s)/second per host, one host at a time. "
        "Back off on 429/503 and honor Retry-After; never raise the rate to meet a deadline. "
        "Dedupe identical in-flight requests and cache small GETs briefly.\n"
    )
    common = (
        f"Target: {target}. Campaign directory: {d}. Round: {state['round']}.\n"
        f"In scope: {', '.join(scope.get('in_scope', [])[:20])}.\n"
        f"Out of scope: {', '.join(scope.get('out_of_scope', [])[:20])}.\n"
        f"Excluded classes: {', '.join(scope.get('excluded_classes', []))}.\n"
        f"POLICY FIRST: read the program's verbatim policy copy - the exact PDF/text the operator was given, never a summary ({d}/02_scope/ plus {d}/state/scope.json). List the program's reward anchors / paid categories and test those anchors and their assets FIRST. In ARTEX tasks the reward-anchor goals carry the marker [URGENT] - find them (GET /api/tasks/<ID>/goals) and pursue them urgently before everything else.\n"
        "Use the AIYZEN skills. Every test must write one row with:\n"
        f"  python3 {SCRIPT_DIR}/state_log.py append --target {target} --host H --endpoint E "
        "--class C --identity anon|user_a|user_b|admin|tenant_b --result CODE --level L3 --score N --evidence PATH\n"
        "Before any request, verify the URL:\n"
        f"  python3 {SCRIPT_DIR}/scope_check.py check URL --scope {d}/state/scope.json\n"
        "Do not test out-of-scope assets. Do not invent findings. Record dead ends with the killing request.\n"
        "OPEN LEADS FIRST: before any new hunt, read the open lead files (notes/*.md with Status: open) and drain them highest severity first (Critical > High > Medium > Low); a half-finished lead beats a fresh hunt. Keep one lead file per finding at notes/<REF>-<slug>.md (see the lead-file skill) and route any surface clean/closure verdict through the steering-gate skill.\n"
    )
    common += impact_block + noise_block
    if phase == "recon":
        return common + (
            "\nPhase RECON. Load asset-harvest, host-coverage, url-js-harvest.\n"
            "1. Expand the estate to saturation: CT, passive DNS, ASN, brute, permutations, SAN, PTR, vhost.\n"
            "2. Write hosts.txt, state/live.txt, state/ports.txt, state/sources.tsv.\n"
            "3. Close the coverage algebra; write state/disposition.tsv and state/gaps.tsv.\n"
            "4. Harvest every URL and JS bundle into urls/.\n"
            "Report: host count, source parity, unresolved gaps."
        )
    if phase == "rank":
        return common + (
            "\nPhase RANK. Read urls/clean.txt, mine/urls.txt, mine/proof.tsv, state/gaps.tsv.\n"
            "Score surfaces by impact, reachability, identity delta and chain potential.\n"
            "Write state/rank.tsv with top 100 endpoints and the hunt class each one needs.\n"
            "Do not start testing in this phase."
        )
    if phase == "surface":
        return common + (
            "\nPhase SURFACE. Load url-normalization, js-endpoint-mining, js-deobfuscation.\n"
            "Mine every bundle, recover source, extract endpoints, parameters, GraphQL ops, sockets and secrets.\n"
            "Verify every secret against its issuing service. Write mine/urls.txt, mine/proof.tsv, state/params.txt, state/inject_queue.txt."
        )
    if phase == "hunt":
        rows = read_followups(d)
        lines = "\n".join(f"- P{r['priority']} {r['owner']}: {r['action']} | {r['anchor']}" for r in rows) or "- no prior audit, start from state/rank.tsv"
        try:
            import sys as _sys
            _sys.path.insert(0, SCRIPT_DIR)
            import intent_plan as _plan
            tree = _plan.render(d)
        except Exception:
            tree = "OPEN INTENT TREE: none yet."
        return common + (
            "\nPhase HUNT. Load the hunt-* skills that match each ranked surface.\n"
            "Test in the identity ladder: anon, user A, user B, staff/admin, tenant B.\n"
            "For every endpoint, run the class bypass ladder and the forced pivots in the skill.\n"
            "Prioritized worklist from the last audit:\n" + lines + "\n"
            + tree + "\n"
            "Navigate the tree top-down; do not re-test a lead marked tried unless its evidence changed.\n"
            "Write every test to state/loop.jsonl. Store findings under findings/ with request, response and impact."
        )
    if phase == "validate":
        return common + (
            "\nPhase VALIDATE. Load triage-validation, evidence-hygiene, report-director.\n"
            "Apply the 7-Question Gate and the evidence contract to every candidate in state/findings.jsonl.\n"
            "Kill weak claims, reproduce the survivors, and write a clean evidence package per finding."
        )
    if phase == "chain":
        return common + (
            "\nPhase CHAIN. Load chain-hunt.\n"
            "Read state/findings.jsonl, state/loop.jsonl, mine/verified.tsv and disclosure/classified.tsv.\n"
            "Create candidate chains in state/chains.jsonl with chain_log.py add: id, name, nodes, edges.\n"
            "For each candidate, test the cheapest transition: show the output of one finding is accepted as the input of the next.\n"
            "Update the chain with chain_log.py update: status, transition, evidence, score.\n"
            "Report confirmed chains, inferred chains and confirmed findings that enable nothing."
        )
    if phase == "deepen":
        return common + (
            "\nPhase DEEPEN (forced intervention). A demonstrated critical/high is NOT yet established. "
            "A medium result is a step, not the end. Take the strongest open value lead and do ALL of:\n"
            "1. escalation-thinking: iterate variants, escalate the capability/impact class, chain it (record each lens with thinking.py).\n"
            "2. chain-hunt: does it unlock or combine with another finding into a stronger path?\n"
            "3. kill-shot: run the next highest-value lead.\n"
            "4. If stuck, spawn advisor-consult for an outside read, then act on its strongest anchor.\n"
            "5. If the current surface is exhausted, open a new surface from state/rank.tsv or recon.\n"
            "Do not stop on a breakthrough; keep escalating until a critical/high impact is demonstrated end to end."
        )
    if phase == "audit":
        return common + (
            "\nPhase AUDIT. Load what-did-imiss and round-audit.\n"
            "Run the deterministic audit, read audit/round-*.md, then challenge its numbers.\n"
            "Confirm every gap has an owner and a concrete next command. Do not leave an unowned gap."
        )
    if phase == "advisor":
        return common + (
            "\nPhase ADVISOR. Load advisor-consult once.\n"
            "Build a factual snapshot: confirmed findings, chains with root cause and transition, "
            "orphan findings, top gaps, dead ends, the total-kill hypothesis and the three weakest assumptions.\n"
            "Spawn an advisor subagent with no inherited chat context, or run a fresh model pass. "
            "Ask what we missed, which findings share one root cause, which edge is forced, "
            "what the strongest edge enables next, and what ten requests would prove.\n"
            "Write state/advisor/<round>-<timestamp>.json and merge only anchored advice into the worklist."
        )
    if phase == "report":
        return common + (
            "\nPhase REPORT. Load report-director, then hackerone-report or bugcrowd-report.\n"
            "Write one report per root cause. Summary and Impact are the backbone and follow the three-part shape.\n"
            "Neutral tone, no emojis, no em dashes, no decorative symbols. Run the report linter and build the package."
        )
    if phase == "hostile":
        return common + (
            "\nPhase HOSTILE. Load hostile-gate-runner.\n"
            "Read only the report and the package. Copy them to a clean sandbox, reproduce every step literally, "
            "run the negative control, then attack the Summary, Impact, evidence, scope, duplicate and severity.\n"
            "Run scripts/hostile_gate.py for the mechanical checks. Write audit/hostile.json and audit/hostile.md.\n"
            "If any P0/P1 defect exists, send it to the owning skill, fix it, then reread from the top and gate again.\n"
            "Do not mark the report ready until the gate passes."
        )
    return common + "\nPhase DONE. Produce the final coverage and findings summary."


def run_deep_check(d):
    cmd = [sys.executable, os.path.join(SCRIPT_DIR, "deep_check.py"), "--target", d, "--json"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"advisor_due": False, "reasons": []}


def run_audit(d, round_no):
    cmd = [sys.executable, os.path.join(SCRIPT_DIR, "round_audit.py"), "--target", d, "--round", str(round_no)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def run_quality_gate(d):
    cmd = [sys.executable, os.path.join(SCRIPT_DIR, "quality_gate.py"), "--target", d, "--json"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"status": "pass", "defects": []}


def cmd_next(args):
    d = tdir(args.base, args.target)
    state = load_state(d)
    prompt = build_prompt(state, d)
    if args.json:
        print(json.dumps({"phase": state["phase"], "round": state["round"], "prompt": prompt}, indent=2))
    else:
        print(prompt)
    return 0


def cmd_status(args):
    d = tdir(args.base, args.target)
    state = load_state(d)
    print_status(state)
    return 0



def find_vault(d, target, override=None):
    """Locate the engagement vault; return None when the campaign has none."""
    if override:
        return override if os.path.isdir(override) else None
    base = os.path.basename(os.path.normpath(d))
    for cand in (os.path.join(d, base + "_obsidian_vault"),
                 os.path.join(d, "vault"),
                 os.path.join(d, target + "-vault"),  # legacy name, read-only fallback
                 os.path.join(d, target + " vault")):
        if os.path.isdir(cand):
            return cand
    return None


def run_vault_graph(vault):
    """Validate the vault graph after a round. Never fatal: a graph gap is a
    work item for obsidian-memory, not a reason to stop the campaign."""
    script = os.path.join(os.path.dirname(__file__), "vault_graph.py")
    if not (vault and os.path.isfile(script)):
        return None
    try:
        r = subprocess.run([sys.executable, script, "--vault", vault, "--check"],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        return {"ok": False, "gaps": -1, "summary": f"vault graph failed: {e}"}
    summary = ""
    for line in r.stdout.splitlines():
        if line.startswith("vault=") or line.startswith("nodes="):
            summary += line + " "
    gaps = 0
    m = re.search(r"gaps=(\d+)", r.stdout)
    if m:
        gaps = int(m.group(1))
    return {"ok": r.returncode == 0, "gaps": gaps, "summary": summary.strip(),
            "path": os.path.join(vault, "vault-gaps.tsv")}



def run_lead_audit(d):
    """No lead dies from one attempt. Flag any open lead with a single try."""
    script = os.path.join(os.path.dirname(__file__), "lead_audit.py")
    if not os.path.isfile(script):
        return None
    try:
        r = subprocess.run([sys.executable, script, "--dir", d],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        return {"stale": -1, "summary": f"lead audit failed: {e}"}
    m = re.search(r"stale leads: (\d+)", r.stdout)
    return {"stale": int(m.group(1)) if m else -1,
            "path": os.path.join(d, "audit", "stale_leads.tsv")}


def run_watchdog(d):
    """Catch leads that lost their pursuer: no intent, or one attempt only."""
    script = os.path.join(os.path.dirname(__file__), "watchdog.py")
    if not os.path.isfile(script):
        return None
    try:
        r = subprocess.run([sys.executable, script, "--dir", d],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        return {"launch": -1, "summary": f"watchdog failed: {e}"}
    m = re.search(r"launch=(\d+)", r.stdout)
    return {"launch": int(m.group(1)) if m else -1,
            "path": os.path.join(d, "audit", "watchdog-launch.jsonl")}


def cmd_round(args):
    d = tdir(args.base, args.target)
    state = load_state(d)
    state["round"] += 1
    state["phase"] = "hunt"
    rc, out = run_audit(d, state["round"])
    state["history"].append({"ts": now(), "phase": "audit", "status": "incomplete" if rc else "covered", "note": out.strip().splitlines()[0] if out.strip() else ""})
    # graph drift check: nodes are claims, edges are proofs. A graph gap after a
    # round means the vault and the work have diverged; route it, do not ignore it.
    la = run_lead_audit(d)
    state["lead_audit"] = {"ts": now(), **(la or {})}
    wd = run_watchdog(d)
    state["watchdog"] = {"ts": now(), **(wd or {})}
    vault = find_vault(d, args.target, getattr(args, "vault", None))
    vg = run_vault_graph(vault)
    state["vault_check"] = {"ts": now(), "vault": vault, **(vg or {})}
    state["updated"] = now()
    save_state(d, state)
    print(out.strip())
    if wd:
        if wd["launch"] == 0:
            print("watchdog: no orphan or single-attempt lead")
        else:
            print(f"watchdog: {wd['launch']} leads need a new intent (see {wd.get('path')})")
    if la:
        if la["stale"] == 0:
            print("stale leads: none (every open lead has more than one attempt)")
        else:
            print(f"stale leads: {la['stale']} -> relaunch with a different premise (see {la.get('path')})")
    if vg:
        if vg["gaps"] == 0:
            print(f"vault graph: ok ({vg['summary']})")
        else:
            print(f"vault graph: {vg['gaps']} gaps -> obsidian-memory (see {vg.get('path')})")
    return 0


def cmd_run(args):
    d = tdir(args.base, args.target)
    state = load_state(d)
    agent_cmd = args.agent_cmd or os.environ.get("AIYZEN_AGENT_CMD") or "opencode run --agent build --auto"
    cmdv = shlex.split(agent_cmd)
    start = time.time()
    continuous = bool(getattr(args, "continuous", False))
    max_rounds = args.max_rounds or (999 if continuous else state.get("max_rounds", 6))
    if continuous:
        # keep going while value rises; stop on the budget ceiling or a long flat run
        state["stall_rounds"] = max(8, int(state.get("stall_rounds") or 3))
    budget = state.get("budget", {})
    max_calls = args.max_calls or state.get("max_calls") or budget.get("max_calls") or 40
    if getattr(args, "stall_rounds", None):
        state["stall_rounds"] = args.stall_rounds
    calls = 0
    while state["phase"] != "done":
        elapsed = (time.time() - start) / 60
        # PRAGMATIC BUDGET: keep going while progress happens, but never go bankrupt.
        # Ceilings on wall-clock and agent calls force a wrap-up that ships the best
        # proven finding (the floor), then stops.
        if not state.get("wrap_up"):
            time_up = bool(args.max_minutes and elapsed > args.max_minutes)
            calls_up = calls >= max_calls
            if time_up or calls_up:
                gate = run_quality_gate(d)
                state["stop_reason"] = "max_minutes" if time_up else "max_calls"
                if gate.get("confirmed", 0) > 0:
                    state["wrap_up"] = True
                    state["phase"] = "report"
                    state["updated"] = now()
                    save_state(d, state)
                else:
                    save_state(d, state)
                    break
        # Soft checkpoint at max_rounds: no kill-shot yet -> bounded deep intervention
        # and extend, instead of stopping.
        if (state["round"] > max_rounds and state.get("last_gate_round") != state["round"]
                and state["phase"] != "deepen" and state.get("interventions", 0) < 3
                and not state.get("wrap_up")):
            gate = run_quality_gate(d)
            if not gate.get("killshot"):
                state["last_gate_round"] = state["round"]
                state["interventions"] = state.get("interventions", 0) + 1
                max_rounds += 3
                state["phase"] = "deepen"
                state["updated"] = now()
                save_state(d, state)
        prompt = build_prompt(state, d)
        print(f"[{now()}] phase={state['phase']} round={state['round']} calls={calls}/{max_calls} best={state.get('best_value',0)} flat={state.get('flat_rounds',0)}")
        if args.dry_run:
            print(prompt)
            print("---")
        else:
            calls += 1
            try:
                p = subprocess.run(cmdv + [prompt], text=True, timeout=args.phase_timeout, cwd=d)
                status = "ok" if p.returncode == 0 else f"exit:{p.returncode}"
            except FileNotFoundError:
                print(f"agent command not found: {agent_cmd}", file=sys.stderr)
                return 3
            except subprocess.TimeoutExpired:
                status = "timeout"
            state["history"].append({"ts": now(), "phase": state["phase"], "status": status, "note": ""})
            state["updated"] = now()
            save_state(d, state)

        # An agent failure in a pre-hunt phase means no work was done. Do not
        # march the campaign forward on an empty phase: retry the same phase
        # once, then stop so the failure is diagnosable instead of silent.
        agent_ok = True if args.dry_run else status == "ok"
        phase = state["phase"]
        if phase in ("recon", "rank", "surface") and not agent_ok:
            state["agent_failures"] = state.get("agent_failures", 0) + 1
            state["updated"] = now()
            save_state(d, state)
            if state["agent_failures"] >= 2:
                state["stop_reason"] = "agent_failure"
                save_state(d, state)
                break
            if args.once:
                break
            continue

        state["agent_failures"] = 0
        if phase in ("recon", "rank", "surface"):
            state["phase"] = "rank" if phase == "recon" else "surface" if phase == "rank" else "hunt"
        elif phase == "hunt":
            state["phase"] = "validate"
        elif phase == "validate":
            state["phase"] = "chain"
        elif phase == "deepen":
            state["phase"] = "hunt"
        elif phase == "chain":
            state["phase"] = "audit"
        elif phase == "audit":
            state["round"] += 1
            rc, out = run_audit(d, state["round"])
            print(out.strip())
            state["history"].append({"ts": now(), "phase": "audit", "status": "incomplete" if rc else "covered", "note": ""})
            gate = run_quality_gate(d)
            state["last_quality"] = gate
            state["killshot"] = bool(gate.get("killshot"))
            # track progress: the best value seen. Flat rounds mean no new impact.
            cur_best = gate.get("max_value", 0.0)
            if cur_best > state.get("best_value", 0.0):
                state["best_value"] = cur_best
                state["flat_rounds"] = 0
            else:
                state["flat_rounds"] = state.get("flat_rounds", 0) + 1
            stall_rounds = state.get("stall_rounds", 3)
            max_interventions = state.get("max_interventions", 3)
            due = run_deep_check(d)
            advisor_now = bool(due.get("advisor_due") and state.get("advised_round") != state["round"])
            if gate.get("killshot"):
                # a demonstrated critical/high exists: allow the report (advisor first)
                if advisor_now:
                    state["phase"] = "advisor"
                    state["advised_round"] = state["round"]
                else:
                    state["phase"] = "report"
            elif state["flat_rounds"] >= stall_rounds:
                # stalled (no new value): pivot a bounded number of times, then wrap up
                if state.get("interventions", 0) < max_interventions:
                    state["interventions"] = state.get("interventions", 0) + 1
                    state["flat_rounds"] = 0
                    state["phase"] = "deepen"
                elif gate.get("confirmed", 0) > 0:
                    state["wrap_up"] = True
                    state["stop_reason"] = "stalled"
                    state["phase"] = "report"
                else:
                    state["stop_reason"] = "stalled_no_findings"
                    save_state(d, state)
                    break
            elif advisor_now:
                state["phase"] = "advisor"
                state["advised_round"] = state["round"]
            elif rc and state["round"] <= max_rounds:
                state["phase"] = "hunt"
            else:
                state["phase"] = "deepen"
        elif phase == "advisor":
            # after the advisor pass: only report if a kill-shot now exists, else deepen
            state["phase"] = "report" if run_quality_gate(d).get("killshot") else "deepen"
        elif phase == "report":
            state["phase"] = "hostile"
        elif phase == "hostile":
            hostile_path = os.path.join(d, "audit", "hostile.json")
            status = "pass"
            if os.path.exists(hostile_path):
                try:
                    status = json.load(open(hostile_path, encoding="utf-8")).get("status", "pass")
                except json.JSONDecodeError:
                    status = "pass"
            state["phase"] = "report" if status == "fail" else "done"
        state["updated"] = now()
        if not args.dry_run:
            save_state(d, state)
        if args.once:
            break

    if state["phase"] == "done" and not state.get("stop_reason"):
        state["stop_reason"] = "completed"
    if not args.dry_run:
        save_state(d, state)
    print_status(state)
    return 0


def main():
    ap = argparse.ArgumentParser(description="end-to-end campaign state machine")
    ap.add_argument("--base", default="~/recon")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--scope", required=True)
    p.add_argument("--target")
    p.add_argument("--max-rounds", type=int, default=6)
    p.add_argument("--max-minutes", type=int, default=0)
    p.add_argument("--max-calls", type=int, default=40)
    p.add_argument("--stall-rounds", type=int, default=3)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("status")
    p.add_argument("--target", required=True)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("next")
    p.add_argument("--target", required=True)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("round")
    p.add_argument("--target", required=True)
    p.add_argument("--vault", default=None, help="engagement vault (default: auto-detect under the target dir)")
    p.set_defaults(func=cmd_round)

    p = sub.add_parser("run")
    p.add_argument("--target", required=True)
    p.add_argument("--max-rounds", type=int)
    p.add_argument("--max-minutes", type=int)
    p.add_argument("--max-calls", type=int)
    p.add_argument("--stall-rounds", type=int)
    p.add_argument("--phase-timeout", type=int, default=3600)
    p.add_argument("--agent-cmd")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--once", action="store_true")
    p.add_argument("--continuous", action="store_true", help="run until the budget ceiling or a long flat run, no manual prompts")
    p.set_defaults(func=cmd_run)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
