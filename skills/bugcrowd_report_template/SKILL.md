---
name: bugcrowd_report_template
part: report
superseded_by: bugcrowd-report
description: "Pointer only. Merged into `bugcrowd-report`, which now owns the Bugcrowd description template, the trimming guide and the 24,500 cap linter. Kept so old references resolve: load `bugcrowd-report` instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# bugcrowd_report_template: superseded

This skill became **`bugcrowd-report`**. It was a separate native copy of the same workflow, and two copies drifted. The operator-authored description template now lives in the skill that owns the whole Bugcrowd path.

## MISSION

Do not use this file as the playbook. Load `bugcrowd-report` and run its description derivation.

## IRON RULES

1. One source of truth for Bugcrowd: `bugcrowd-report`.
2. The operator-authored template is `bugcrowd-report/templates/bugcrowd-description.md`; the original reference is `bugcrowd-report/references/bugcrowd-description-template-original.md`.
3. If a prompt names `bugcrowd_report_template`, load `bugcrowd-report` and continue.
4. Do not recreate a second template here.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise this stub as superseded | acknowledged |
| P2 | load `bugcrowd-report` | loaded |
| P3 | derive the description from the base report | `bugcrowd_description_<slug>_p<sev>.md` |
| P4 | lint at the 24,500 cap | zero errors |


## GATES

| Gate | Signal | Action |
|---|---|---|
| A | a prompt names `bugcrowd_report_template` | load `bugcrowd-report` and continue |
| B | a second template would be created here | stop; the template lives in `bugcrowd-report` |
| C | the description is over 24,500 | run the linter in `bugcrowd-report` |

## SEVERITY

Not defined here. `bugcrowd-report` owns the VRT category and the P1 to P5 rationale.

## ROUTING AND BOUNDARY

**This skill owns:** nothing; it is a pointer.

**It does not:** write, trim or lint the report. Those belong to `bugcrowd-report`.

| If you need | Load |
|---|---|
| the description template and cap linter | `bugcrowd-report` |
| the base report before derivation | `report-director` |
| the filing and decision record | `report-lifecycle` |
| the vault note | `obsidian-memory` |
| the claim needs proof before filing | `verification-gate` |

**Planner output:** none; `bugcrowd-report` writes `state/reports/<slug>.json`.

## OUTPUT

```text
none - this skill produces no artifacts
```

All outputs are defined by `bugcrowd-report`.
## AGGRESSION
Do not stop at the first result: drive the underlying skill until it escalates, chains or parks with a reason; push weaker leads through `escalation-on-landing` before writing them off.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `bugcrowd-report` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
