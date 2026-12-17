---
name: hunt-variant
part: test
description: "Variant analysis: once one bug is confirmed, hunt the same shape everywhere before moving on. Source mode runs a source->sink scan (variant_scan.py) and the model traces each candidate; black-box mode enumerates siblings of the found endpoint, parameter, method and identity and re-applies the same test. Feeds confirmed variants to the matching hunt-* skill. Use after any confirmed finding and whenever source (repo, JS, APK) is in scope."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-variant: one bug is a pattern, not a point

## MISSION

A confirmed bug is rarely alone. The same mistake usually repeats: the same sink fed by a different input, the same check missing on a sibling endpoint, the same authorization gap on another object. Variant analysis turns one finding into its family before the campaign moves on.

Two modes:
- **Source mode** (repo, JS bundle, APK in scope): `variant_scan.py` lists source->sink candidates; you trace each and confirm reachability.
- **Black-box mode** (no source): enumerate the siblings of the confirmed bug (endpoint, parameter, method, identity) and re-apply the same test.

The output is a variant ledger: each sibling tested, confirmed or falsified, with the request that decided it.

## IRON RULES

1. **Every confirmed bug spawns a variant pass.** No confirmed finding is closed as "done" until its siblings are checked.
2. **Same shape, different place.** A variant is the same root cause pattern, not a random new test.
3. **Source mode traces, it does not guess.** A `variant_scan.py` row is a candidate; confirm the input reaches the sink before calling it a bug.
4. **Black-box mode mutates one axis.** Sibling endpoint, parameter, method or identity, one at a time.
5. **A variant gets its own evidence.** Request and response, a negative control.
6. **Feed the family, not just the first.** Confirmed variants go to the matching `hunt-*` skill and to `finding_value`.
7. **Stop at bounded exhaustion.** When siblings for a shape are exhausted, record it and move on.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| V1 shape | describe the confirmed bug as a pattern (source, sink, missing control) | one-line pattern |
| V2 enumerate | source mode: run `variant_scan.py`; black-box: list sibling endpoints/params/methods/identities | sibling list |
| V3 test | trace or replay each sibling literally | each sibling has a result |
| V4 record | write `state/variants_tested.tsv` (variant, result, evidence) | ledger updated |
| V5 escalate | confirmed variants go to `escalation-thinking` and the matching hunt skill | family in the pipeline |

## GATES

| Gate | Signal | Action |
| A | a confirmed finding with no variant pass | run it before closing |
| B | a source->sink row not traced | trace it or mark unreachable |
| C | a sibling exploded or was skipped | record the reason |
| D | every sibling tested | pattern exhausted, move on |

## OUTPUT

```text
state/variants.tsv          source->sink candidates (variant_scan.py)
state/variants_tested.tsv   each sibling: pattern, place, result, evidence
findings/                   one file per confirmed variant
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
| findings | two or more confirmed results with captures | the links |
| engine state | `state/chains.jsonl`, transition attempts | what was already joined |
| vault | `Chains/`, `Root Causes/` | the graph |
| identities | who can perform each step | the actor per edge |
| gates | missing transition, missing tenant, missing capture | the unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## INPUTS

| original finding | the request, response and control in `findings/<id>.md` | the shape to repeat |
| sibling surface | `mine/urls.txt`, `state/params.txt`, route tables | where the same shape may exist |
| ledger | `state/variants.jsonl` | one row per sibling, no second ledger |
| identities | `state/identities.tsv` | a variant may differ only by actor |
| prior tests | `state/loop.jsonl` | do not re-test a sibling already done |

## ROUTING AND BOUNDARY

**This skill owns:** Variant analysis: once one bug is confirmed, hunt the same shape everywhere before moving on.

**It does not:** escalate the original (`escalation-on-landing`), compose findings (`chain-hunt`), or audit coverage (`what-did-imiss`).

| If the gap is | Load |
|---|---|
| found a variant, escalate it | `escalation-on-landing` |
| two variants should combine | `chain-hunt` |
| variant hunting dried up, audit coverage | `what-did-imiss`, `host-coverage` |
| decide whether variants reach an asset | `total-kill` |
| prove a variant | `verification-gate` |

**Planner output:** `state/variants/<finding>.jsonl`, one row per sibling with `surface`, `test`, `result`, `next_skill`.
**Hub rows:** `state/tests/hunt-variant/results.jsonl` — one row per test with `surface`, `test`, `result`, `confidence`, `next_skill` (feeds AIYZEN-HUB).


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF

- Confirmed variant -> matching `hunt-*` skill for depth, then `finding_value.py` to re-score.
- A variant that chains -> `chain-hunt`.
- A family confirmed -> `escalation-thinking` to push the strongest.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## AGGRESSION ENRICHMENT (variant sweep)
A confirmed instance is a seed, not a finish. Sweep every sibling of the same shape until the class is exhausted or bounded.
- **Sibling axes:** same param on other endpoints; same endpoint other methods; same object other owners; same code path other tenants; same sink other sources.
- **Source mode:** run `variant_scan.py`, trace each candidate source->sink, confirm reachability before claiming.
- **Diff mode:** diff bundle versions and API versions; a fixed sibling that is unfixed elsewhere is a finding.
- **Bound:** stop when two full sweeps add no new variant; record the sweep axes in the row.
| Gate | Signal | Action |
|---|---|---|
| two variants confirm the same root cause | group under one root cause, chain | root-cause node |
| a sibling is protected | record control, keep hunting other axes | negative row |

## RECURSIVE HUB LOOP
Each variant -> typed row (`surface`,`test`,`result`,`confidence`,`next_skill`) -> `aiyzen-hub feed`. Re-read `state/leads.jsonl` before the next sweep so crossed variants are not repeated. Escalate to `escalation-on-landing` on any confirm; highest-value variant goes to `total-kill`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
