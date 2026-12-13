#!/usr/bin/env python3
"""intent_plan.py - turn a flat lead list into a reasoning tree (PentestGPT-style).

The engine already ranks leads; this gives them lineage. Each open lead becomes an
intent under the engagement goal and the impact class it can reach, carrying why we
are testing it, what fact it would prove, and which skill runs it. The tree is the
spine the hunt phase navigates instead of a flat list of follow-ups.

Tree: goal (impact target) -> impact class -> intent (lead) -> expected fact.

Writes state/intents.jsonl and prints the open frontier.

Usage:
  python3 scripts/intent_plan.py --target acme
  python3 scripts/intent_plan.py --target acme --json
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finding_value as fv  # noqa: E402

TARGETS = ["fund_loss", "auth_bypass", "pii_mass", "priv_esc", "gated_data", "tamper"]


def read_jsonl(path):
    return fv.load_jsonl(path)


def classify_lead(text):
    cls = fv.classify({"class": text, "title": text})
    return cls if cls != "other" else "gated_data"


def build(d):
    """Return the intent tree rows for this target."""
    findings = read_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = read_jsonl(os.path.join(d, "state", "chains.jsonl"))
    shots = read_jsonl(os.path.join(d, "state", "kill_shots.jsonl"))
    values = {r.get("id"): r for r in read_jsonl(os.path.join(d, "state", "values.jsonl"))}
    scope = {}
    try:
        with open(os.path.join(d, "state", "scope.json"), encoding="utf-8") as fh:
            scope = json.load(fh)
    except (OSError, json.JSONDecodeError):
        scope = {}
    target = (scope.get("impact_contract") or {}).get("impact_target") or TARGETS
    bar = (scope.get("impact_contract") or {}).get("min_value") or fv.BAR

    intents, seen = [], set()

    def add(cls, lead, why, expected, skill, source):
        key = (cls, lead.strip().lower()[:60])
        if not lead or key in seen:
            return
        seen.add(key)
        intents.append({"id": f"I-{len(intents)+1:03d}", "parent": cls, "goal": f"reach {cls}",
                        "lead": lead, "why": why, "expected_fact": expected, "skill": skill,
                        "status": "open", "source": source})

    for s in shots:
        if s.get("status") == "open" and s.get("lead"):
            add(classify_lead(s.get("lead", "")), s["lead"], "open kill-shot lead",
                "a confirmed fact on this lead", s.get("skill", "kill-shot"), "kill_shot")

    chain_nodes = set()
    for c in chains:
        if c.get("status") == "confirmed":
            chain_nodes.update(c.get("nodes") or [])
    for f in findings:
        if f.get("status") != "confirmed":
            continue
        v = values.get(f.get("id"), {})
        value = v.get("value")
        cls = fv.classify(f)
        if value is not None and value < bar:
            add(cls, f"{f.get('id')} ({f.get('class')})", f"weak ({value} < {bar}), think iterate/escalate/chain",
                "a stronger impact class", "escalation-thinking", "weak")
        elif f.get("id") not in chain_nodes:
            add(cls, f"{f.get('id')} ({f.get('class')})", "confirmed but enables no chain",
                "a chain edge to another finding", "chain-hunt", "chain_orphan")

    order = {c: i for i, c in enumerate(target)}
    intents.sort(key=lambda r: (order.get(r["parent"], len(order)), r["id"]))
    return intents


def build_and_write(d):
    intents = build(d)
    path = os.path.join(d, "state", "intents.jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for r in intents:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return intents


def frontier(d, limit=15):
    rows = [r for r in read_jsonl(os.path.join(d, "state", "intents.jsonl")) if r.get("status") == "open"]
    return rows[:limit]


def render(d, limit=15):
    rows = frontier(d, limit)
    if not rows:
        return "OPEN INTENT TREE: none yet (build it from leads)."
    lines = ["OPEN INTENT TREE (goal -> class -> lead -> expected fact):"]
    for r in rows:
        lines.append(f"- [{r['parent']}] {r['lead']}  | why: {r['why']} | proves: {r['expected_fact']} | skill: {r['skill']}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="reasoning tree over the open leads")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3
    intents = build_and_write(d)
    if args.json:
        print(json.dumps({"count": len(intents), "intents": intents}, indent=2, sort_keys=True))
    else:
        print(f"wrote {len(intents)} intents")
        print(render(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())