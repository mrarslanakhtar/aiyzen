---
name: recon-ledger
description: "Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition. Prevents silent gaps between scope and testing. Use after scope-policy and alongside asset-harvest, url-js-harvest and url-normalization."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: recon
---

# recon-ledger: no asset without a row

## MISSION

Keep one authoritative ledger of what recon found, what it converted into testable surface, and what is still open. The ledger is the source of truth for coverage from scope to the test matrix.

The output is a clean, deduped ledger with every asset accounted for and a visible open-gap queue.

## WHEN TO USE

- After `scope-policy` defines the boundary.
- While `asset-harvest`, `url-js-harvest` and `url-normalization` run.
- Before `test-matrix`, `host-coverage` and `what-did-imiss`.

## IRON RULES

1. **Scope is the spine.** Every row traces to an in-scope token.
2. **Source parity.** Each discovery source is recorded, and a source that returned nothing is recorded too.
3. **No silent dedupe.** Merge duplicates with a pointer, never by deletion.
4. **Open gaps are named.** Every untested asset has a row and a closure condition.
5. **No row without provenance.** Source, tool and timestamp on every asset.

## DEPTH CONTRACT

### Stage 1: seed

- Read the scope contract from `scope-policy`.
- Create the root rows: apex, CIDRs, wildcards, subsidiaries, acquisitions, mobile apps, repos.

### Stage 2: expand

- Run each source: CT, crt.sh, CertSpotter, OTX, ASN, DNS brute, permutations, PTR, vhosts, JS, archives, breach.
- Record the count each source returned.

### Stage 3: classify

- Mark each asset: live, dead, parked, takeover-candidate, duplicate.
- Mark each endpoint: dynamic, static, API, auth, upload, unknown.

### Stage 4: gap queue

- Every asset with no test row becomes a gap.
- Every gap gets an owner skill and a closure condition.

## LEDGER

```text
asset	source	tool	timestamp	state	endpoints	owner	closure
```

State values: `live`, `dead`, `parked`, `takeover`, `duplicate`, `open-gap`.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | scope token with no row | create the root row |
| B | source returned zero | record the zero, do not assume absent |
| C | live asset with no endpoints | hand to `url-js-harvest` |
| D | endpoint with no test row | hand to `test-matrix` |
| E | open gap older than one round | escalate to `what-did-imiss` |

## OUTPUT

```text
recon/ledger.tsv
recon/sources.tsv
recon/gaps.tsv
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
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |
| the mapped surface should be a node with provenance | `obsidian-memory` |
## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF

- Endpoint expansion -> `url-js-harvest`, `url-normalization`.
- Coverage proof -> `host-coverage`.
- Test cells -> `test-matrix`.
- Missed surface -> `what-did-imiss`.

## SCRIPT (required)

`python3 "$AIYZEN_ROOT"/scripts/recon_ledger.py --target <D>` is the executor. It writes the three artifacts this skill only used to describe:

- `recon/ledger.tsv` — one row per asset: source, tool, timestamp, state, endpoints, owner, closure.
- `recon/sources.tsv` — per-source yield (a zero is recorded, not assumed absent).
- `recon/gaps.tsv` — every asset/endpoint with no test row, with its owner and closure condition. Gate E ("open gap older than one round") becomes enforceable by comparing gap age here.
- `state/frontier.jsonl` — every uncovered surface appended (deduped) as the shared `expansion-loop` blackboard, so coverage and the frontier are one store, not two.

Run it after every `asset-harvest` / `url-js-harvest` pass and before `test-matrix`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `total-kill` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
