---
name: escalation-ladders
description: "Pointer only. Superseded by escalation-on-landing, which now owns the per-class escalation ladders, the capability lattice, the recursive loop discipline and the ledger contract. Kept so old references resolve: load escalation-on-landing instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
superseded_by: escalation-on-landing
---

# escalation-ladders: superseded

This skill merged into **`escalation-on-landing`**. The ladders, the loop protocol and the ledger live there now, in one file, so they cannot drift apart.

## MISSION

Do not use this file as the playbook. Load `escalation-on-landing` and follow its class matrix. This stub exists only so that older dispatches, notes and cross-references that name `escalation-ladders` still resolve to a direction.

## IRON RULES

1. One source of truth for escalation: `escalation-on-landing`.
2. Do not copy ladders out of that skill into a new file. Add them there.
3. If you are reading this because a prompt told you to, the correct action is to load `escalation-on-landing` and continue.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| P1 | see this stub is superseded | acknowledged |
| P2 | load `escalation-on-landing` | loaded |
| P3 | run its depth contract E1 to E7 | ledger row set |

## SEVERITY

Not defined here. Severity rules live in `escalation-on-landing`.

## OUTPUT

```text
none — this skill produces no artifacts
```

All outputs are defined by `escalation-on-landing`.

## ROUTING AND BOUNDARY

**This skill owns:** a pointer, not the playbook.

**It does not:** escalate, chain, prove or report.

| If you need | Load |
|---|---|
| the class playbook for a finding | ``escalation-on-landing`` (the per-class matrix, the loop protocol and the ledger) |
| the finding needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| coverage doubt | `what-did-imiss` |
| the file needs an owner skill | `total-kill` |
| too many weak leads to rank | `impact-first` |

**Planner output:** `state/tests/escalation-ladders/results.jsonl` with `next_skill`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
