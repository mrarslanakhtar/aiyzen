#!/usr/bin/env python3
"""normalize_handoff.py - every skill ends with two mandatory handoffs.

Requirement: at the END of every skill, a result must hand off to
  (1) the Hub / Obsidian (obsidian-memory), and
  (2) the next skill owner.
This normalizer inserts a standard, machine-checkable block when a skill lacks it.
The next owner is derived from the skill's own HANDOFF / ROUTING table (first known
skill it routes to), else from a lifecycle fallback map. Idempotent: a skill that
already has the marker is skipped.

    python3 normalize_handoff.py            # dry run: report what would change
    python3 normalize_handoff.py --apply    # write the block
"""
import argparse
import os
import re
import sys

SKILLS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")
MARKER = "## HANDOFF (mandatory)"

FALLBACK = [
    ("hunt-", "escalation-on-landing"),
    ("escalation-", "chain-hunt"),
    ("chain-hunt", "total-kill"),
    ("total-kill", "verification-gate"),
    ("verification-gate", "report-director"),
    ("report-", "report-lifecycle"),
    ("hostile-", "report-lifecycle"),
    ("what-did-imiss", "report-director"),
    ("triage-audit", "report-director"),
    ("host-coverage", "total-kill"),
    ("asset-harvest", "total-kill"),
    ("url-js-harvest", "total-kill"),
    ("url-normalization", "total-kill"),
    ("js-endpoint-mining", "total-kill"),
    ("js-deobfuscation", "total-kill"),
    ("info-disclosure", "total-kill"),
    ("osint-footprint", "total-kill"),
    ("recon-ledger", "total-kill"),
    ("recon-scope-triage", "total-kill"),
    ("scope-policy", "asset-harvest"),
]

# lifecycle-correct next owner for specific skills (exact name wins over prefix)
NAME_MAP = {
    "advisor-consult": "campaign-autopilot",
    "agent-roles": "campaign-autopilot",
    "bb-local-toolkit": "campaign-autopilot",
    "asset-harvest": "host-coverage",
    "host-coverage": "url-js-harvest",
    "url-js-harvest": "js-endpoint-mining",
    "js-endpoint-mining": "total-kill",
    "js-deobfuscation": "js-endpoint-mining",
    "url-normalization": "total-kill",
    "info-disclosure": "total-kill",
    "osint-footprint": "asset-harvest",
    "recon-ledger": "total-kill",
    "recon-scope-triage": "asset-harvest",
    "scope-policy": "asset-harvest",
    "campaign-autopilot": "report-director",
    "expansion-loop": "campaign-autopilot",
    "directory-organizer": "obsidian-memory",
    "historical-sweep": "asset-harvest",
    "regression-hunting": "asset-harvest",
    "supply-chain-attack-recon": "asset-harvest",
    "apk-redteam-pipeline": "asset-harvest",
    "ios-redteam-pipeline": "asset-harvest",
    "client-reverse": "hunt-api-misconfig",
    "cloud-iam-deep": "escalation-on-landing",
    "cloud-pentest": "escalation-on-landing",
    "enterprise-vpn-attack": "escalation-on-landing",
    "identity-impersonation": "hunt-ato",
    "impact-first": "campaign-autopilot",
    "meme-coin-audit": "escalation-on-landing",
    "web3-audit": "escalation-on-landing",
    "mobile-pentest": "escalation-on-landing",
    "evidence-hygiene": "report-director",
    "evidence-pack": "report-director",
    "exploit-completion": "escalation-on-landing",
    "bugcrowd-report": "report-lifecycle",
    "hackerone-report": "report-lifecycle",
    "report-director": "report-lifecycle",
    "what-did-imiss": "report-director",
    "triage-audit": "report-director",
    "zendesk-hunt": "zendesk-report",
    "zendesk-report": "report-lifecycle",
    "hostile-gate-runner": "report-lifecycle",
    "hostile-gate-judge": "report-lifecycle",
    "sandbox-triager-mock-run": "hostile-gate-judge",
    "hostile-triager": "hostile-gate-runner",
    "hostile-triager-mock": "hostile-gate-runner",
    "route-skills": "campaign-autopilot",
    "caido-traffic": "triage-validation",
    "subq-council": "campaign-autopilot",
    "api-recon": "api-security",
    "api-security": "escalation-on-landing",
    "bbot-recon": "host-coverage",
    "codeaudit": "verification-gate",
    "edr-bypass-re": "escalation-on-landing",
    "patch-diff": "verification-gate",
    "php2shell": "triage-validation",
    "playwright-cli": "browse-browser",
    "rea": "verification-gate",
    "scopesentry": "asset-harvest",
    "mcp-server-audit": "hunt-mcp-security",
    "bugcrowd_report_template": "bugcrowd-report",
    "escalation-ladders": "escalation-on-landing",
    "llm-redteam": "hunt-llm-ai",
    "llm-redteam": "hunt-llm-ai",
    "jsmax": "js-endpoint-mining",
    "escalation-ladders": "escalation-on-landing",
    "kill-shot": "total-kill",
}


def section(text, title):
    m = re.search(rf"^#+\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    return m.group(1) if m else ""


def derive_next(name, text, ids):
    if name in NAME_MAP:
        return NAME_MAP[name]
    for pref, nxt in FALLBACK:
        if name.startswith(pref) and nxt != name and nxt in ids:
            return nxt
    for title in ("HANDOFF", "ROUTING AND BOUNDARY", "ROUTING"):
        blk = section(text, title)
        if blk:
            for tok in re.findall(r"[a-z0-9][a-z0-9-]{2,}", blk):
                if tok in ids and tok != name:
                    return tok
    return "campaign-autopilot"


def block(next_skill):
    return (
        f"{MARKER}\n\n"
        "1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result "
        "before you yield. Run `python3 \"${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}\"/scripts/skill_sync.py --target <t>` "
        "(the `vault-autosync` plugin also runs it on stop/session-idle, so it updates "
        "without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] "
        "with provenance (source + evidence). If a run ends without this, the NEXT skill's "
        "start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.\n"
        "2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run "
        "`aiyzen-hub feed <t>` (fallback `python3 \"${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}\"/scripts/hub_all.py --target <t>`). "
        "It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and "
        "mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + "
        "SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, "
        "Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can "
        "build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.\n"
        "**MANDATORY on every run (any session, after any restart):** "
        "DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. "
        "LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). "
        "MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. "
        "DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> \"<note>\"` (vault Direction.md) and link leads via `--lead <id>`. "
        "ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.\n"
        f"3. **Next owner** - `{next_skill}` has FULL read access to the whole campaign directory "
        "(`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state "
        "(`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) "
        "before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; "
        "route on the typed row (`next_skill`).\n"
    )


GENERATED = {"route-skills"}  # regenerated by build_routing_index.py; never hand-edited


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    ids = {d for d in os.listdir(SKILLS)
           if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md"))}
    changed, skipped, no_filing = [], [], []
    for name in sorted(ids):
        if name in GENERATED:
            skipped.append(name)
            continue
        p = os.path.join(SKILLS, name, "SKILL.md")
        text = open(p, encoding="utf-8").read()
        nxt = derive_next(name, text, ids)
        blk = block(nxt)
        # strip any existing mandatory block (so it is always the final section)
        m = re.search(rf"\n*{re.escape(MARKER)}.*?(?=\n#+ |\Z)", text, flags=re.S)
        tail = text[m.end():].rstrip() if m else ""
        body = (text[:m.start()] if m else text).rstrip()
        new = body + ("\n\n" + tail if tail else "") + "\n\n" + blk
        if MARKER in text and new.strip() == text.strip():
            skipped.append(name)
            continue
        changed.append((name, nxt))
        if a.apply:
            open(p, "w", encoding="utf-8").write(new)
    print(f"skills={len(ids)} to_change={len(changed)} already_ok={len(skipped)} no_filing={len(no_filing)}")
    for name, nxt in changed:
        print(f"  {name} -> {nxt}")
    if no_filing:
        print("no FILING RULE (skipped, tool skills):", ", ".join(no_filing))
    if not a.apply:
        print("dry run; pass --apply")
    return 0


if __name__ == "__main__":
    sys.exit(main())
