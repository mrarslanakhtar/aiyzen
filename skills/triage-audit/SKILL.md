---
name: triage-audit
description: "Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decides the ready set. Distinct from hostile-gate-runner, which reads only a report draft; this audits the whole finding set and the campaign state. Use after validation and before report-director."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: triager-audit
---

# triage-audit: decide what actually ships

## MISSION

Audit the whole finding set, not one report. Remove duplicates, confirm scope and policy status, check evidence completeness, sanity-check severity, and hand a short ready set to the report stage.

The output is a triage verdict per finding and one ready set.

## WHEN TO USE

- After `verification-gate` passes on several findings.
- Before `report-director` and `hostile-gate-runner`.
- At the end of each campaign round.

## IRON RULES

1. **Root cause first.** Deduplicate by root cause, state transition and affected code path, not by title.
2. **Scope is a gate.** Out-of-scope findings are recorded and dropped, not argued.
3. **Severity after reachability.** Never lock severity before escalation is finished.
4. **Evidence is binary.** Complete or incomplete, never partial.
5. **The ready set is short.** Prefer one Critical over many weak rows.

## DEPTH CONTRACT

### Stage 1: inventory

- Load all findings from the canonical state store.

### Stage 2: dedupe

- Classify each pair: exact, same root cause, different instance, related but distinct, distinct.
- Merge exact and same root cause.

### Stage 2b: live-submission dedupe (Bugcrowd)

Local dedupe is not enough. The platform already holds what was filed, so read it before
the ready set is locked. This is read-only; the operator files and decides.

```bash
SCRIPT=~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py
python3 "$SCRIPT" export --out 06_state/submissions.jsonl --details
python3 "$SCRIPT" list --json
```

Compare each candidate against the live list by engagement, endpoint, state transition,
VRT and root cause, not by title. A matching root cause already in `new`, `triaged`,
`unresolved` or `resolved` changes the decision: merge, differentiate, or drop. Record the
platform id and the comparison in `audit/triage_verdict.tsv` under `duplicate_of`.

- A token that returns `401` is not an empty platform. Record `DEDUPE_UNVERIFIED`; do not
  claim "no duplicate" without the read.
- `state: informational | not_applicable` is a prior decision, not an open duplicate, but
  it still constrains the claim.
- Full API reference: `report-lifecycle/references/bugcrowd-hacker-api.md`.

### Stage 3: score

- Scope, policy, reachability, impact, evidence, duplicate risk, freshness.

### Stage 4: decide

- `ready`, `needs-work`, `hold`, `drop`.

## VERDICT

```text
finding_id	duplicate_of	scope	policy	severity	evidence	decision	owner
```

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | same root cause | merge into one finding |
| B | out of scope | record and drop |
| C | incomplete evidence | send to `evidence-pack` |
| D | severity not escalation-checked | send to `escalation-attempts` |
| E | ready | hand to `report-director` |
| F | The HOSTILE PRE-FILING QUESTIONNAIRE (`triage-validation`, 10 questions) is not answered for a candidate | hold; run it and resolve every "no" before locking the ready set |

## OUTPUT

```text
audit/triage_verdict.tsv
audit/ready_set.md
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
| engine state | `state/`, `audit/`, `findings/`, coverage ledger | what was actually tested |
| vault | `vault-graph.json`, `vault-gaps.tsv`, `Sessions/` | which claims exist and how they connect |
| database | findings, assets, intents, activity | the authoritative set |
| prior audits | `MISSED.md`, followups | what was already found missing |
| scope | program rules | what counts as a gap |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## INPUTS

| ranked set | `state/values.jsonl` | the top rows are the ready set |
| prior filings | `findings/filed-findings.md` | duplicate and first-reporter risk |
| verification | `state/verification/<id>.json`, `audit/verification_gate_*.tsv` | proof status per finding |
| report state | `state/reports/`, `audit/ready_set.md` | what is already written |
| scope | `state/scope.json` | excluded classes and assets |

## ROUTING AND BOUNDARY

**This skill owns:** Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decides the ready set.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |
| coverage gaps, not just disposition | `what-did-imiss` |
| the draft must survive the adversarial gate | `hostile-gate-runner` |
| write the base report | `report-director` |
| the ready set passed the gate and must enter the operator queue | `report-lifecycle` |
## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.


## GATE VOCABULARY (single source)

Emit exactly one: `PASS | FAIL-defect | DUPLICATE | OUT-OF-SCOPE | NEEDS-EVIDENCE`, with `{verdict, owner_skill, reopen}`. No other wording; a Medium that cannot escalate routes to parking, not PASS.

## HANDOFF

- Report -> `report-director`.
- Final hostile read -> `hostile-gate-runner`.
- Missed surface -> `what-did-imiss`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
