---
name: escalation-thinking
part: escalation
description: "Force the engine to THINK about weak findings again and again. A Medium or Low can usually be made strong by iterating variants, escalating the capability or impact class, or chaining it with another finding, but only if the engine stops and thinks each round instead of killing it early. Maintains a per-finding, per-lens thinking ledger and refuses to let a weak finding close until all three lenses are tried. Use every round for every finding below the value bar."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# escalation-thinking: turn weak into strong by thinking, repeatedly

## Kill-shot mandate — think, execute, prove, demonstrate

Push every mission toward a terminal kill-shot: **mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact**. Do not stop on a route 404 or a single negative probe. Think adversarially about the primitive already on disk, rank hypotheses by expected impact, mutate one premise at a time (actor, carrier, identifier form, method, parameter, state), and execute the actual discriminating test. Prove every claim with a recorded request and response, and demonstrate the whole path from the unprivileged start to the terminal asset. An inferred escalation is a lead, never the deliverable; stop only on a proven kill-shot or a named hard gate with a reopen condition. The engagement scope and authorization rules always win.

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.


**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## MISSION

A finding below the value bar is not a dead end, it is a prompt to think. Most Mediums and Lows can be pushed up by ITERATING variants, ESCALATING the capability or impact class, or CHAINING with another finding. The catch is that this needs deliberate thinking, and the thinking must repeat until the finding is strong or provably exhausted, not happen once and stop.

This skill runs the thinking pass and keeps the ledger. It does not decide the final severity; `verification-gate` and `quality_gate` do. It makes sure the engine actually thought before it closed the lead.

## THE THREE LENSES

For every weak finding, think through all three lenses and record a concrete test for each. Use `scripts/thinking.py --append --id X --lens LENS --hypothesis ... --test ... --result ...`.

### Lens 1: ITERATE (same bug, other variants)

Do not test one instance and stop. Ask:

- **Identity ladder:** does it reproduce as anon, user A, user B, staff/admin, tenant B? A self-only bug that is also cross-user jumps in value.
- **Sibling endpoints:** same controller or resource elsewhere (`/users/1` -> `/orders/1`, `/v1` -> `/v2`, `/api` -> `/internal`).
- **Parameters:** add, remove, swap, duplicate, mass-assign, nested objects, array notation.
- **Methods:** GET vs POST vs PUT vs PATCH vs DELETE; the same path often behaves differently.
- **Versions / channels:** `/v1 /v2 /beta /legacy`, web vs mobile API, GraphQL vs REST.
- **Encodings:** JSON vs form vs multipart vs XML; a filter that blocks one may miss another.
- **Scale:** batch/bulk endpoints, pagination, `?limit=`, export/download, search, filters, sort.

### Lens 2: ESCALATE (raise the capability or the impact class)

Climb the capability lattice and the impact ladder:

- **Capability:** read -> write -> delete -> impersonate -> privilege.
- **Scope:** one object -> many (enumerate) -> all (dump); self -> other user -> all users.
- **Privilege:** user -> staff -> admin -> system; mass-assign a role field.
- **Tenant:** single tenant -> cross tenant.
- **Impact class:** info leak -> PII mass; reflected XSS -> stored -> account takeover; SSRF -> cloud metadata -> IAM; IDOR -> bulk PII; open redirect -> token theft; race -> double spend.
- **Conditionality:** turn a conditional path into an unconditional one; find the floor.

### Lens 3: CHAIN (use it as an input to something stronger)

A weak finding is often the key to a strong one. Ask what its output unlocks:

- token / code leak -> account takeover.
- IDOR -> enumerate a victim id -> read their data or act as them.
- SSRF -> metadata -> cloud credentials -> IAM escalation.
- stored XSS -> CSRF bypass -> state change as the victim.
- file upload -> webshell -> RCE.
- info disclosure -> credentials -> authenticated surface -> new classes.

Hand the confirmed edge to `chain-hunt` and record the transition.

## IRON RULES

1. **Every weak finding gets all three lenses.** iterate, escalate, chain. A missing lens is an unfinished thought, not a closed finding.
2. **Force it every round.** The audit re-surfaces every weak finding whose lenses are not all tried. Thinking is a loop, not a one-time pass.
3. **A lens needs a test, not a wish.** Record a concrete hypothesis and a concrete test per lens. "It might chain" is not a lens.
4. **Bounded exhaustion.** Each lens gets a bounded number of probes (default 3). When they fail, record the falsification and move on. Do not loop forever on the impossible.
5. **Never kill a chain input.** A weak finding that the `chain_multiplier` keeps alive because it unlocks a confirmed chain is not killed by the value bar.
6. **The ledger is the proof of thinking.** No lens row, no credit. `thinking.py` computes the gap; the audit trusts the ledger.
7. **Demonstrate, do not hedge.** When a lens lands, capture the request and response. A thought that was not run is still a thought.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| T1 list | pull every finding below the value bar (`thinking.py`) | gap list built |
| T2 iterate | run the variant ladder for each | each variant has a result |
| T3 escalate | run the capability/impact ladder for each | each climb has a result |
| T4 chain | test whether the finding unlocks another | each edge tested or labelled inferred |
| T5 record | write one ledger row per lens per finding | `thinking.py` gap shrinks |
| T6 judge | strong now (value re-scored) or falsified | finding re-scored or closed |

## GATES

| Gate | Signal | Action |
| A | a weak finding has zero lens rows | force the three lenses now |
| B | a lens has no concrete test | write the test before moving on |
| C | a lens landed | capture evidence and re-score with `finding_value.py` |
| D | all lenses tried and value still below bar | close it (`state_log.py close`) with the reason |
| E | a weak finding is a confirmed chain input | keep it, do not kill |
| F | the same lens retried with no change | count the probe, respect bounded exhaustion |

## SEVERITY

A finding is strong only when its re-scored value is at or above the bar and the impact is demonstrated. Thinking that does not move the value does not inflate the severity.

## OUTPUT

```text
state/thinking.jsonl      one row per (finding, lens, test): id, lens, hypothesis, test, result
state/values.jsonl        re-scored by finding_value.py after each landing
```

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| finding | request, response, control, evidence path | what actually fired |
| engine state | `ESCALATION_LEDGER.md`, `state/thinking.jsonl` | which premises were already mutated |
| vault | `Root Causes/`, `Chains/`, prior escalations | the class and its siblings |
| class matrix | `escalation-on-landing` | the ladder for this class |
| hard gates | what is missing: second tenant, victim capture, owned domain | the exact unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** forcing reconsideration of a weak finding through the three lenses, so it is not killed early.

**It does not:** supply the class ladder (`escalation-on-landing`), execute and log the attempt (`escalation-attempts`), or prove the result (`verification-gate`).

| If the gap is | Load |
|---|---|
| need the concrete moves for this class | `escalation-on-landing` |
| need the attempt executed and recorded | `escalation-attempts` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| decide whether this deserves more loops | `impact-first`, `total-kill` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| ready to prove it | `verification-gate` |

**Planner output:** `state/thinking/<finding>.md` per finding per lens, with `lens`, `hypothesis`, `result`, `next_skill`.


## FORCED PREMISE LADDER (one premise per loop)

`identity -> tenant -> endpoint -> method -> timing -> parameter -> state -> chain`

Each loop changes exactly one premise and names the success oracle BEFORE the test. A premise may not repeat unless new evidence reopens it. Every attempt is a row via `escalation_log.py`; without the row the loop did not happen.

## HANDOFF

- A lift found -> `verification-gate` to prove it, then re-score with `finding_value.py`.
- A chain edge -> `chain-hunt`.
- Exhausted and weak -> `state_log.py close --id X --reason no_impact`, then `total-kill` for the next lead.
- Reporting -> only findings at or above the bar reach `report-director`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `chain-hunt` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
