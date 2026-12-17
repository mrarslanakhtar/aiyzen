---
name: lead-file
part: triager-audit
description: "Durable per-finding file on disk, created the moment a hypothesis exists, so state survives compaction, restart and handoff. Encodes a fixed Status/Stage/Claim/Evidence/Dedup/Verdicts/Pipeline-log layout, a ref band per worker, the open/confirmed/ready/submitted plus parked/killed lifecycle, and a reopen condition for every killed lead. Use at first hypothesis, at every stage change, and whenever a campaign restarts or a surface is closed."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# lead-file: state lives on disk, not in a context window

## MISSION

Turn every finding or hypothesis into one durable, greppable file that any agent, or the operator a week later, can pick up cold. The file is written at discovery, not at proof. Anything held only in the context window is lost at the next compaction, restart or handoff; the lead file is not.

The output is a folder of `notes/<REF>-<slug>.md` files, one per finding, with a machine-readable status and a dated pipeline log.

## WHEN TO USE

- The moment a hypothesis exists, before any proof.
- On every stage change (opened, deferred, confirmed, audited, ready, killed).
- When a campaign restarts, compacts, or hands off.
- When a worker is dispatched, to assign its ref band.
- Before `triage-validation`, `steering-gate`, `report-director` or any handoff.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **Written at discovery.** The file exists when the idea exists. Do not wait for proof, and do not hold a lead only in chat.
2. **One finding, one file.** `<WORKSPACE>/notes/<REF>-<slug>.md`. One root cause per file; two fixes means two files with a cross-reference.
3. **Fixed rows, greppable.** `Status` is row 1, `Stage` is row 2, so a single `grep` finds every open lead.
4. **A pipeline-log line on every stage change.** Dated, appended, never rewritten. It is the finding's history and the first thing triage reads.
5. **Dead leads are closed, not deleted.** A killed lead keeps its evidence and states the reopen condition.
6. **Ref band per worker.** Each worker gets a band (`EX10`-`EX19`); two workers never mint the same id.
7. **The one-line decision summary is mandatory.** Plain words, under 35 words, no code references. It is the line read after a week and the line an agent reads when it has room for nothing else.
8. **Status is never set to `submitted` by an agent.** Only the operator sets it after filing.
9. **ASCII only.** The file stays diff-clean and search-reliable.

## DEPTH CONTRACT

### Stage 1: mint the file

At the first hypothesis, create the file with these fixed rows and sections:

```markdown
# <REF> - <short plain-English title of the boundary that breaks>

**Decision summary:** <one line, under 35 words: what this is, where it stands, the next action.>

| Field | Value |
| :--- | :--- |
| **Status:** | open |
| **Stage** | Stage 2 - hypothesis |
| **Program** | <program handle or org/repo> |
| **Target** | <product or component> |
| **Version** | <release/commit or date verified> |
| **Privilege** | <none / low / high, exact role> |
| **Severity** | <none / low / medium / high / critical> |
| **Impact** | <one line: who gets what across which boundary> |

## Claim
## Root cause
## Evidence
## Dedup
## Verdicts
## Hand-off
## Pipeline log
- YYYY-MM-DD - Stage 2 - Opened at discovery by <worker/lens> at <version>.
```

### Stage 2: keep it current

- Every claim carries an evidence tier and an anchor (file, request, row).
- Every rejected line records the request that killed it.
- Every open question gets an owner skill and a next command.
- Append a pipeline-log line; never rewrite an earlier one.

### Stage 3: promote or kill

- `open -> confirmed` when triage returns valid and the reproduction is captured.
- `confirmed -> ready` when the pre-ship audit returns PASS.
- `ready -> submitted` only when the operator files it and says so.
- `open -> parked` on a deliberate hold; the summary names what resumes it.
- `open -> killed` when triage or steering confirms it is dead; the summary names the reopen condition.
- `confirmed`/`ready -> open` when an audit or re-test finds a gap.

### Stage 4: query the shelf

```bash
# every open lead in a workspace (set WORKSPACE to the target folder)
grep -rl --include='*.md' '^| \*\*Status:\*\* | open |' "$WORKSPACE"
# every killed lead and its reopen condition
grep -rl --include='*.md' '^| \*\*Status:\*\* | killed |' "$WORKSPACE"
```

A restart reads the open shelf first, highest severity first, before any new hunt.

## REF BANDS

| Band | Owner |
|---|---|
| `EX10`-`EX19` | worker / hunter A |
| `EX20`-`EX29` | worker / hunter B |
| `EX30`-`EX39` | worker / hunter C |
| `KG10`-`KG19` | re-attack / cross-component |

Assign the band in the brief. A ref outside the worker's band is a collision, not a new finding.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | A hypothesis exists only in chat | mint the lead file now |
| B | Status or Stage not in the fixed rows | rewrite to the standard layout |
| C | A stage change without a pipeline-log line | append the dated line |
| D | A lead is about to be deleted | close it as `killed` with a reopen condition instead |
| E | Two workers share a ref band | reassign a band before dispatch |
| F | `submitted` set by an agent | revert; only the operator sets it |

## OUTPUT

```text
<workspace>/notes/<REF>-<slug>.md     one per finding
<workspace>/notes/hunt-log/YYYY-MM-DD.md   negatives not tied to one finding
```

## HANDOFF

- Validity and severity -> `triage-validation`.
- Clean/closure verdict -> `steering-gate`.
- Report assembly -> `report-director`.
- Coverage gaps -> `what-did-imiss`.
## FILING RULE (hard)

- The agent drafts and records. The operator files.
- Never set `submitted` on your own. Stop at `ready` / READY_FOR_OPERATOR_REVIEW.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| engine state | `state/`, `audit/`, `findings/` | the machine truth |
| vault | `Work Hub.md`, `Targets/`, `Sessions/` | the readable mirror |
| findings | the nodes to write with provenance | what to record |
| graph | `vault-graph.json`, `vault-gaps.tsv` | what is broken |
| prior session | latest session note | where the last run stopped |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the durable per-finding file on disk.

**It does not:** escalate, chain, prove or report.

| If you need | Load |
| the class playbook for a finding | ``escalation-on-landing`` (the escalation that fills it) |
| the finding needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| coverage doubt | `what-did-imiss` |
| the file needs an owner skill | `total-kill` |
| too many weak leads to rank | `impact-first` |

**Planner output:** `state/tests/lead-file/results.jsonl` with `next_skill`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `triage-validation` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
