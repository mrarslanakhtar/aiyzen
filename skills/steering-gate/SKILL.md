---
name: steering-gate
part: verification
description: "Read-only adversarial anti-quit gate. A surface is never marked clean and a hunt is never closed on the finder's own word. For a stalled hunt or a 'clean' surface it returns either KEEP HUNTING with three to five concrete angles (each assigned to a worker lens) or CLOSURE CONFIRMED with the exact condition that would reopen the surface. It also fails any lead whose 'hardened' verdict rests on static reading or one payload. Use when a hunt stalls, before a surface is closed, and on any 'clean' claim."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# steering-gate: a "clean" verdict is a claim too

## MISSION

Stop the two symmetric failure modes that cost the most: giving up too early, and calling a surface clean without proof. An agent that quits early costs as much as one that overclaims, and it is much harder to notice. This gate is the second opinion that must be cleared before any surface, endpoint class or finding is closed as clean.

The output is one verdict: `KEEP HUNTING` with three to five concrete angles, or `CLOSURE CONFIRMED` with a named reopen condition.

## WHEN TO USE

- A hunt has stalled or produced nothing for a round.
- An agent wants to close a surface, endpoint class or object family as clean or hardened.
- A finding or lead is about to be killed.
- Before `triage-validation` closes anything, and before `report-director` finalises a portfolio.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **Read-only.** The gate does not run the target, does not edit the lead, and does not repair the proof it reviews. It only reads and reasons.
2. **A "hardened" claim gets the same scrutiny as a bug.** Static reading or one payload is not a closure.
3. **Check the hunt log against the work.** Listed and never opened, read and never run, tried in one encoding only, tested in one identity only: each is an open angle, not a closure.
4. **Every closure names its reopen condition.** A surface is closed with the exact future change (new release, new endpoint, new tenant, new role) that reopens it.
5. **The finder never approves its own closure.** The orchestrator records this verdict; it does not author it.
6. **Angles are concrete and assigned.** Each angle names a worker lens, the exact test, and the discriminating expected result. No "review it more".
7. **No closure without evidence of exhaustion.** Absence of a finding is not evidence of absence; the gate asks what was actually tried.

## DEPTH CONTRACT

### Stage 1: re-read the actual work

Pull the lead files, hunt log and evidence, not the summary of them. List:
- surfaces listed and never opened;
- endpoints read and never requested;
- payloads tried in one encoding or one identity only;
- assumptions inherited from the brief that were never tested.

### Stage 2: apply the anti-quit test

For each surface, ask:

1. **Identity ladder.** Was it tested anon, user A, user B, staff/admin, tenant B?
2. **Version ladder.** Current, legacy, mobile/API, alternate host or port?
3. **Encoding ladder.** For each input, was more than one encoding tried (raw, encoded, double-encoded, unicode)?
4. **Control location.** Could the control be a different component than assumed?
5. **Closure basis.** Is the "clean" verdict backed by a captured refusal, or by reading?

### Stage 3: verdict

- **KEEP HUNTING** with three to five angles, each: `lens -> test -> expected discriminating result`.
- **CLOSURE CONFIRMED** with: the surfaces actually exhausted, the evidence of exhaustion, and the reopen condition.

### Stage 4: hand back

The orchestrator writes the verdict into the lead or hunt log and, for KEEP HUNTING, dispatches the angles to worker lenses.

## WORKER LENSES (assign angles here)

| Lens | Looks for |
|---|---|
| authz | handlers missing permission, ownership, tenant, CSRF or method checks; role and tenant RBAC; scoped credentials and tokens; OIDC/SAML relays; server-side entitlement |
| source-sink | untrusted-input parsers and their sinks: XXE, deserialization, traversal, symlink, template/expression/command, mass assignment, secrets in exports and logs |
| remoting-chain | RPC and remoting that trust the less privileged side; cluster/HA buses, webhooks; workflow races; chains from a low-privilege leak or CSRF to admin |
| frontier | newly shipped and high-complexity surfaces; multi-component privilege flows; denied-baseline re-checks; re-attacks of previously closed leads |

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | A surface is about to be closed on reading alone | force a captured refusal or KEEP HUNTING |
| B | A hunt stalled for one round | return three to five angles before closure |
| C | One payload or one encoding was tried | open the encoding ladder |
| D | Closure has no reopen condition | refuse CLOSURE CONFIRMED |
| E | Finder writes its own closure | route through this gate |
| F | A finding is about to be killed | test the reopen condition before killing |

## OUTPUT

```text
notes/steering/<surface>.md   verdict, angles, reopen condition
audit/steering.jsonl          one row per verdict: surface, verdict, angles, condition, date
```

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the anti-quit gate. It decides whether a surface may be called clean, and it fails a "hardened" verdict that rests on static reading or one payload.

**It does not:** test the surface (the `hunt-*` owns the class), or prove a finding (`verification-gate`).

| If you need | Load |
|---|---|
| a stalled hunt needs new angles | `lead-watchdog` |
| the worklist needs more leads | `what-did-imiss` |
| an angle needs depth, not breadth | `escalation-on-landing` |
| the campaign should relaunch the angles | `campaign-autopilot` |
| the closure should be a node | `obsidian-memory` |

**Planner output:** `state/steering/<surface>.json` with `verdict`, `angles[]`, `reopen_condition`, `next_skill`.

## HANDOFF

- Angles to run -> the assigned worker lens (via the orchestrator).
- Validated finding -> `triage-validation`.
- Reopened lead -> `lead-file` (status back to `open`).
- Coverage proof -> `what-did-imiss`.
## FILING RULE (hard)

- Read-only and advisory. The orchestrator records the verdict; the operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
|---|---|---|
| engine state | `state/`, `audit/`, `findings/`, coverage ledger | what was actually tested |
| vault | `vault-graph.json`, `vault-gaps.tsv`, `Sessions/` | which claims exist and how they connect |
| database | findings, assets, intents, activity | the authoritative set |
| prior audits | `MISSED.md`, followups | what was already found missing |
| scope | program rules | what counts as a gap |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `triage-validation` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
