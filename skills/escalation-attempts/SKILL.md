---
name: escalation-attempts
description: "Log and drive every escalation attempt for a finding so low and medium bugs are pushed toward their strongest reachable impact before the report. Tracks each attempt, the premise changed, the result, and the next best escalation. Use after a finding is confirmed and before chain-hunt or verification-gate."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
---

# escalation-attempts: push every finding upward

## Kill-shot mandate — think, execute, prove, demonstrate

Push every mission toward a terminal kill-shot: **mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact**. Do not stop on a route 404 or a single negative probe. Think adversarially about the primitive already on disk, rank hypotheses by expected impact, mutate one premise at a time (actor, carrier, identifier form, method, parameter, state), and execute the actual discriminating test. Prove every claim with a recorded request and response, and demonstrate the whole path from the unprivileged start to the terminal asset. An inferred escalation is a lead, never the deliverable; stop only on a proven kill-shot or a named hard gate with a reopen condition. The engagement scope and authorization rules always win.


**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## MISSION

Turn a confirmed primitive into the strongest evidence-supported impact. A finding is not done when it reproduces. It is done when every credible escalation line has been tried, recorded, and either confirmed or falsified.

The output is a ledger of attempts per finding, with the best reachable impact and the reasoning that closed the weaker lines.

## WHEN TO USE

- A finding is confirmed but the impact looks Low or Medium.
- A chain is suspected but not yet built.
- Before `chain-hunt`, `verification-gate`, or any report.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **One row per attempt.** Every attempt records the premise, the test, the result, and the next question.
2. **Mutate one dimension at a time.** Caller, state, entry point, parameter, timing, role, asset, dependency, order, trust assumption.
3. **Escalate the capability, not the wording.** Read, write, impersonate, privilege, admin, system. Single asset, account, tenant, multi-tenant, global.
4. **No escalation without evidence.** A hypothetical stronger impact is a hypothesis, not a row result.
5. **Stop at bounded exhaustion, not at the first success.** Record why the remaining lines are closed.

## DEPTH CONTRACT

### Stage 1: baseline

- State the current confirmed impact, severity, and the exact primitive.
- List the value dimensions: asset, identity, privilege, tenant, persistence, repeatability.

### Stage 2: escalation lines

For each line, ask and test:

1. **Lower prerequisite.** Can an unprivileged or unauthenticated actor reach the same state?
2. **Broader asset.** Does the primitive reach another object, user, tenant or brand?
3. **Higher privilege.** Does the claimed identity inherit a role or scope?
4. **Alternate entry.** Does another endpoint or method skip the control?
5. **State change.** Can the result be made persistent, repeatable, or self-reinforcing?
6. **Control removal.** Does the primitive disable another control, such as a factor, a check, or a review?
7. **Chain input.** Can the output of this finding be the input of another?

### Stage 3: verdict per line

- `confirmed`, `falsified`, `blocked`, `inferred`.
- Record the evidence path.

### Stage 4: select the strongest

- Write the best reachable impact with the exact evidence.
- Note the one-more-level question that remains open.

## LEDGER

```text
finding_id	line	premise_changed	test	result	evidence	next_question	priority
```

Result values: `confirmed`, `falsified`, `blocked`, `inferred`.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | Finding is Low or Medium | run at least five escalation lines |
| B | A role or scope exists | test privilege inheritance |
| C | A second tenant or brand exists | test cross-boundary reach |
| D | A factor or check exists | test control removal |
| E | A chain partner exists | hand to chain-hunt |
| F | All lines closed | record bounded exhaustion and move to verification |

## OUTPUT

```text
audit/escalation_<finding_id>.tsv
audit/escalation_summary.md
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

**This skill owns:** running individual escalation attempts and recording each one honestly.

**It does not:** hold the per-class playbook (that is `escalation-on-landing`), force new thinking (`escalation-thinking`), or sequence a whole kill (`total-kill`).

| If the gap is | Load |
|---|---|
| no ladder for this class | `escalation-on-landing` |
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| the attempt will not fire | `exploit-completion` |
| two findings should combine | `chain-hunt` |
| sequence attempts into one path to a terminal asset | `total-kill` |
| attempt succeeded, needs formal proof | `verification-gate` |
| which finding deserves the next attempt | `impact-first`, `total-kill` |

**Planner output:** `state/escalation_attempts.jsonl`, one row per attempt with `premise`, `test`, `result`, `bound`, and `next_skill`.


## FORCED PREMISE LADDER (one premise per loop)

`identity -> tenant -> endpoint -> method -> timing -> parameter -> state -> chain`

Each loop changes exactly one premise and names the success oracle BEFORE the test. A premise may not repeat unless new evidence reopens it. Every attempt is a row via `escalation_log.py`; without the row the loop did not happen.

## HANDOFF

- Chain construction -> `chain-hunt`.
- Formal proof -> `verification-gate`.
- Report -> `report-director`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `chain-hunt` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
