---
name: state-log
part: triager-audit
description: "Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labels and evidence paths. Makes coverage, audit and resume possible across native and imported hunt skills."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# state-log

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION
Give every skill one place to record what it tested and what it found, in a shape that `what-did-imiss`, `what-did-imiss`, `campaign-autopilot` and a future session can read without asking the model to remember. No test is counted unless it has a row.

## IRON RULES
1. **One test, one row.** Repeat the row for each identity, method and version.
2. **Identity is explicit.** Use `anon`, `user_a`, `user_b`, `admin`, `staff`, `tenant_b`, or a named role.
3. **Result includes the status code or a short outcome.** `200`, `403`, `timeout`, `oob`.
4. **Evidence is a path.** A finding row points to a file with request, response and impact.
5. **Class is a skill class.** `idor`, `ssrf`, `auth`, `logic`, `disclosure`, and so on.
6. **Do not overwrite rows.** Append only.
7. **Do not store secrets in the ledger.** Reference the evidence file.
8. **A finding without a row is invisible.** Log before you celebrate.

## DEPTH CONTRACT
- **D1** initialize the target state.
- **D2** append a row for every endpoint, identity and class tested.
- **D3** append a finding row for every candidate and confirmed finding.
- **D4** summarize and reconcile with the audit counts.
- **D5** keep the ledger append-only; rotate only with `state/ledger.<n>.jsonl` and a note.

## COMMANDS
```bash
T=target.tld

# initialize directories and empty ledgers
python3 ~/.aiyzen/scripts/state_log.py init --target "$T"

# one test row
python3 ~/.aiyzen/scripts/state_log.py append \
  --target "$T" --host api.target.tld --endpoint /api/v2/users \
  --class idor --identity user_b --result 200 --level L3 --score 12 \
  --evidence findings/idor-001.md

# one finding row
python3 ~/.aiyzen/scripts/state_log.py finding \
  --target "$T" --id idor-001 --class idor --host api.target.tld \
  --endpoint /api/v2/users --identity user_b --severity high \
  --status candidate --evidence findings/idor-001.md

# coverage summary
python3 ~/.aiyzen/scripts/state_log.py summary --target "$T"
```

## ROW FORMAT
`state/loop.jsonl` is tab separated (machine readers also accept one JSON object per line):

| Field | Example | Meaning |
|---|---|---|
| ts | 2026-12-06T10:00:00+00:00 | UTC timestamp |
| level | L3 | depth level |
| host | api.target.tld | asset |
| family | idor | class or path family |
| endpoint | /api/v2/users | path with query stripped for counting |
| identity | user_b | role used |
| result | 200 | status or outcome |
| score | 12 | priority score |

`state/findings.jsonl` is one JSON object per finding: id, class, host, endpoint, identity, severity, status, evidence, ts.

## SUBMISSION ROWS

Filed reports have a platform-side truth as well as a local one. `06_state/submissions.jsonl`
holds one JSON object per platform check, appended by
`~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py snapshot <id>`:

| Field | Meaning |
|---|---|
| id | platform submission id |
| engagement_id | program engagement |
| title, severity, vrt_id | what the platform actually recorded |
| state | `new`, `triaged`, `accepted`, `duplicate`, `informational`, `closed` |
| needs_your_action | platform flag |
| submitted_at, updated_at | platform timestamps |
| checked_at | when the harness read it |
| source | the endpoint that was read |

The local lifecycle record (`LIFECYCLE.json`) stays authoritative for the folder move. The
snapshot row is an observation and never overwrites it. A platform state is not a verdict
until the operator confirms it.

## CHAIN ROWS

Chains live in `state/chains.jsonl` and are written by `scripts/chain_log.py`:

```bash
python3 ~/.aiyzen/scripts/chain_log.py add --target "$T" --id C1   --name "leak to access" --nodes F1,F2 --edges "F1>F2" --status candidate
python3 ~/.aiyzen/scripts/chain_log.py update --target "$T" --id C1   --status confirmed --transition "F1 token is accepted by F2"
python3 ~/.aiyzen/scripts/chain_log.py summary --target "$T"
```

A chain row is a test row for a transition, not a replacement for the component rows.

## CHALLENGE ROWS

A counter-hypothesis is a first-class row:

```bash
python3 ~/.aiyzen/scripts/state_log.py challenge --target "$T" \
  --claim "tenant A can read tenant B invoices" \
  --counter "the filter is applied at the gateway, not the API" \
  --test "request with tenant B id and tenant A token" \
  --result "200 with tenant B invoice" --status refuted --evidence findings/F2.md
```

`state/challenges.jsonl` feeds `reality_check.py`. A confirmed finding without a challenge row is an untested belief.

## IDENTITY LADDER
Always replay in this order where accounts exist:
```
anon -> user_a -> user_b -> staff -> admin -> tenant_b
```
A row for one identity is one test. The audit counts the missing identities as gaps.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | A test happened but no row | append it immediately |
| B | Identity missing | replay in the next identity before closing the endpoint |
| C | Evidence path empty on a finding | create the file or demote the finding |
| D | Duplicate row | merge, keep the stronger evidence |
| E | Ledger grows but audit does not | reconcile fields and paths |
| F | Secret in the ledger | move it to evidence and redact the row |

## OUTPUT
```
state/loop.jsonl        test rows
state/findings.jsonl    finding rows
state/gaps.tsv          pending cells
state/rounds.tsv        round counters
state/chains.jsonl      chain and transition rows
state/challenges.jsonl  counter-hypothesis and disconfirming test rows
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

## ROUTING AND BOUNDARY

**This skill owns:** Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labels and evidence paths.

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

## SCOPE AND RATE

- Authorized engagements only, inside declared scope.
- No denial of service, stress or volumetric testing.
- Space requests; record throttling rather than fighting it.
- Test only with accounts we own.
- Stop and record on repeated 5xx.

## HANDOFF
Every native and imported `hunt-*` skill writes here. `what-did-imiss` reads it. `campaign-autopilot` uses it to decide the next round. `report-director` reads the finding rows to build the evidence index.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `what-did-imiss` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
