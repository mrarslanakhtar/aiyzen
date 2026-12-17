---
name: test-matrix
description: "Per-host, per-vulnerability-class test coverage matrix. One cell per host and bug class, each with status, result, evidence and priority. Computes coverage percentage and a ranked gap queue so no host and no class is silently skipped. Use when testing starts and refresh it after every round."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: test
---

# test-matrix: every host, every class, one cell

## MISSION

Prove that testing was systematic. Each cell answers one question: for this host and this bug class, was it tested, and what happened. Coverage is computed, not claimed.

The output is a matrix, a coverage number, and a ranked gap queue.

## WHEN TO USE

- After `recon-ledger` has live assets and endpoints.
- At the start of testing, and refreshed after every round.
- Before `what-did-imiss` and any report.

## IRON RULES

1. **One cell per host and class.** No cell without an owner and a status.
2. **Empty is a result.** `not-applicable` and `tested-clean` are recorded, not blank.
3. **Evidence or it did not happen.** Every finding cell references a request, a response and a screenshot.
4. **Refresh after every round.** New hosts add columns, new classes add rows.
5. **Coverage is arithmetic.** Tested divided by applicable, shown openly.

## DEPTH CONTRACT

### Stage 1: build the axes

- Rows: live hosts from `recon-ledger`.
- Columns: bug classes from the catalog, for example IDOR, SSRF, XSS, SQLi, auth, upload, logic, cache, smuggling, GraphQL, JS secrets.

### Stage 2: fill cells

Status per cell: `tested-clean`, `tested-finding`, `not-applicable`, `blocked`, `untested`.

### Stage 3: score

- Priority from asset value, reachability and class hit rate.
- Rank untested cells.

### Stage 4: refresh

- After each round, re-open blocked and untested cells.
- Add new hosts and classes.

## MATRIX

```text
host	class	status	result	evidence	priority	next_action
```

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | host with no column | add the host |
| B | class with no row | add the class |
| C | untested high-priority cell | test it or record why not |
| D | blocked cell | name the blocker and owner |
| E | coverage below target | run another round |
| F | all applicable cells closed | hand to `what-did-imiss` |

## OUTPUT

```text
audit/test_matrix.tsv
audit/test_coverage.md
audit/gap_queue.tsv
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request and a response and a control.** Without the control that rules out the benign explanation, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS. Never let an inference inherit the label of an observation.
3. **A 200 is not success.** Parse the body. An error body, a silent discard or an empty list is a failure, and many APIs return 200 with all three.
4. **Minimum proof.** One record plus a count, never a bulk extract, never another tenant's data beyond what proves the class.
5. **No impact, no finding.** If it cannot chain to an asset and cannot demonstrate a consequence, it is a note, and notes do not go in the report.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| payload references | `security-arsenal`, wordlists, gf patterns | what to send |
| engine state | `state/params.txt`, `urls/` | where to send it |
| vault | prior tests and dead ends | do not repeat |
| capture setup | proxy, CA, scope filters | how to record |
| rate rules | program limits | how fast |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Per-host, per-vulnerability-class test coverage matrix.

**It does not:** escalate, chain, prove or report. Those belong to the skills below, and a confirmed result must leave this skill immediately.

| If you need | Load |
|---|---|
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| the same shape should be checked elsewhere | `hunt-variant` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| too many weak leads to rank | `impact-first` |
| something untested is suspected | `what-did-imiss` |

## AGGRESSION HOOK

This skill supplies capability, not findings. Route every result it produces to the test skill that owns the class, and to `escalation-on-landing` the moment a real primitive appears.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/test-matrix/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.

## HANDOFF

- Missing surface -> `recon-ledger`.
- Finding escalation -> `escalation-attempts`.
- Validation -> `triage-validation`.
- Coverage audit -> `what-did-imiss`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish.

## SCOPE AND RATE

- Authorized engagements only, inside the program's declared scope. Gathering may be broad; testing stays inside the boundary.
- No denial of service, no stress, no volumetric testing.
- Space requests. Record throttling rather than fighting it.
- Test only with accounts we own, and record which account produced each result.
- Stop and record on repeated 5xx or service degradation.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `recon-ledger` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
