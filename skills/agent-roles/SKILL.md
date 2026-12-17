---
name: agent-roles
part: triager-audit
description: "Explicit role hierarchy for the campaign so one controller does not try to be everything: a planner decomposes and prioritises, workers execute one intent each, a critic challenges every claim, and the operator owns filing and irreversible approvals (human-in-the-loop). Roles run as OpenCode subagents with a scoped brief, and the dual graph (asset graph + exploration tree) is the shared blackboard they read and write. Use to structure any multi-step run and before any intrusive or irreversible action."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# agent-roles: planner, worker, critic, operator

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION

Run the campaign as a small hierarchy instead of one overloaded agent. Each role has one job, runs as an OpenCode subagent with a scoped brief, and reads and writes the shared dual graph. The operator keeps the two things a machine should not decide alone: filing, and irreversible or intrusive actions.

The point is not more agents for their own sake. It is one decision per role, so the worker is not also its own critic and the planner is not buried in execution.

## THE ROLES

| Role | Job | Skill | Runs as |
|---|---|---|---|
| **Planner** | decompose the goal into intents, prioritise by value, pick the next shot | `campaign-autopilot`, `advisor-consult`, `intent_plan.py` | controller / advisor subagent |
| **Worker** | execute exactly one intent, return one fact with evidence | matching `hunt-*` skill | a scoped subagent per intent |
| **Critic** | challenge every claim, verify proof, block weak findings | `hostile-gate-judge`, `reality_check.py`, `quality_gate.py` | independent subagent, no chat context |
| **Operator** | file reports, approve intrusive/irreversible actions | `report-director` + the human | the human |

The **dual graph** is the blackboard: `asset_graph.py` says *what exists* (domain -> subdomain -> service -> endpoint), `intent_plan.py` says *what we are trying to prove* (goal -> class -> intent -> expected fact). Findings anchor the two.

## IRON RULES

1. **One decision per role.** The worker does not grade its own work; the critic does. The planner does not execute; the worker does.
2. **Spawn with a brief, not the chat.** A worker subagent gets the intent, the asset anchors and the expected fact; it returns a fact plus evidence. No transcript.
3. **The critic is independent.** It runs fresh, reads only the claim and the evidence, and may reject.
4. **The operator owns the irreversible.** Filing, sends, and irreversible/intrusive actions are the human's call.
5. **Read-only by default.** Any state-changing, destructive, rate-heavy or alert-triggering action needs an approval row first (`state_log.py approve`).
6. **Demonstrated, not described.** A worker result without a captured request/response is `inferred`, and the critic sends it back.
7. **The graph is the memory.** Every role writes back to the dual graph (a finding anchors an asset; an intent gets a status). No private state.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| R1 plan | planner builds/refreshes the intent tree and picks the top intent | one intent chosen |
| R2 brief | package the intent + anchors + expected fact | brief ready |
| R3 work | worker subagent executes, returns fact + evidence | one result |
| R4 critic | independent critic verifies proof or rejects | verdict |
| R5 approve | if the next step is intrusive/irreversible, get operator approval | approval row or read-only |
| R6 write back | finding anchors an asset, intent status updates | graph updated |

## HUMAN-IN-THE-LOOP

Before an intrusive or irreversible action, record the approval so it is auditable:

- Intrusive: high-rate scans, account creation at scale, file uploads, state-changing writes, anything that could page an on-call.
- Irreversible: deletes, payments, config changes, sending mail.
- Command: `python3 scripts/state_log.py approve --target <t> --action "<what>" --by operator --note "<why>"`.
- Default when unapproved: read-only probes plus disposable-object mutations in the declared sandbox; require approval only for irreversible, costly or alert-triggering actions.

## GATES

| Gate | Signal | Action |
| A | worker grading its own finding | route to the critic |
| B | worker result has no captured evidence | mark inferred, reject |
| C | an intrusive action with no approval row | stop, get approval |
| D | planner and worker are the same context | still spawn a fresh worker brief |
| E | an intent finished | write the fact + anchor back to the graph |

## OUTPUT

```text
state/intents.jsonl        exploration half (goal -> class -> intent)
state/asset_graph.json     asset half (domain -> ... -> endpoint) + anchors
state/approvals.jsonl      human-in-the-loop approval rows
findings/                  worker facts with evidence
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| scope | `state/scope.json`, program rules | the boundary |
| engine state | `state/loop.jsonl`, `state/rank.tsv`, budget | where the campaign is |
| vault | `Overview.md`, latest `Sessions/` | the state a human can read |
| categories | `categories.json`, `route-skills` | which set to launch |
| gates | budget, stall, operator decision | when to stop |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Explicit role hierarchy for the campaign so one controller does not try to be everything: a planner decomposes and prioritises, workers execute one intent each, a critic challenges every claim, and the operator owns fili.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |

## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## ROUTES

- Plan -> `campaign-autopilot` + `advisor-consult`.
- Work -> matching `hunt-*` skill as a subagent.
- Critique -> `hostile-gate-judge` + `quality_gate.py`.
- File -> `report-director`, then the operator.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
