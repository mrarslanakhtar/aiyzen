---
name: campaign-autopilot
part: triager-audit
description: "End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, audit, advisor, report and hostile gate, run a fresh audit after every round, route gaps back to their owner skills, checkpoint on budget, and resume from state. This is the skill that makes the rest of AIYZEN work as one engine."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# campaign-autopilot

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION
Run the whole engagement as one controlled loop instead of a sequence of unconnected prompts. The controller owns phase order, round count, budget, checkpoints, audit cadence and resume. Skills own their tests. The operator owns filing and external communication.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

The doctrine is now enforced by number, not prose: `scripts/finding_value.py` scores every finding, `scripts/quality_gate.py` blocks the report phase without a demonstrated finding at or above the value bar, and `escalation-thinking` re-surfaces every weak finding each round until its three lenses (iterate / escalate / chain) are tried. A weak finding is a prompt to think, not a verdict.

## BUDGET (pragmatic, never bankrupt)

The loop keeps going while progress happens and stops on a sensible ceiling, never on a single medium breakthrough:

- **Done only on a total-kill.** The campaign reaches `report` only when a demonstrated critical/high exists (`quality_gate.py` killshot). Coverage alone does not end it.
- **Keep going while the best value rises.** Each round re-scores findings; while the best value improves, the loop continues (hunt / deepen).
- **Bounded pivots on stall.** If the best value is flat for `stall_rounds` (default 3), the engine pivots (deepen) up to `max_interventions` (default 3) times. If still flat, it wraps up with the strongest proven finding as a floor.
- **Budget ceilings.** Wall-clock (`max_minutes`) and agent calls (`max_calls`, default 40) are the stop of last resort. At the ceiling it does one wrap-up round: ship the best proven (the floor), then stop. That is what stops it from going bankrupt.

## IRON RULES

1. **An intent closes only at a conclusive end:** PROVEN, CLOSED-NEGATIVE after two different-premise loops, or a HARD GATE with the exact unlock named. "One try then next move" is a defect, and `lead-watchdog` reopens it.
1. **Scope first.** No phase starts without `state/scope.json` and a passing scope check.
2. **One phase at a time.** Each phase produces artifacts before the next begins.
3. **Every hunt round ends with an audit.** No round is closed on a feeling.
4. **Audit gaps become the next round's worklist.** A gap without an owner is not closed.
5. **Checkpoint on budget or risk.** Stop at the configured round, minute, request or token budget.
6. **Resume from state, never from zero.** `state/campaign.json` is the source of truth.
7. **The controller never files.** Reports stop at ready for operator review.
8. **No silent scope drift.** A new asset, exclusion or rule re-enters `scope-policy`.

## DEPTH CONTRACT
```
recon -> rank -> surface -> hunt -> validate -> chain -> audit
                                  ^              |
                                  |              v
                                  +---- gaps ----+
                                           |
                                           v
                                         report -> done
```
| Phase | Owner skills | Exit condition |
|---|---|---|
| recon | `asset-harvest`, `host-coverage`, `url-js-harvest` | sources saturated, coverage algebra closes |
| rank | `expansion-loop` scoring model | top surface ranked with a class per row |
| surface | `url-normalization`, `js-endpoint-mining`, `js-deobfuscation` | endpoints, params, bundles and secrets processed |
| hunt | matching `hunt-*` skills | every ranked item has a row in `state/loop.jsonl` |
| validate | `triage-validation`, `evidence-hygiene` | candidates pass or are killed with a request |
| chain | `chain-hunt` | every edge has evidence or is labeled inferred |
| audit | `what-did-imiss` (per-round mode) | `audit/followups.jsonl` fully owned |
| advisor | `advisor-consult` at a checkpoint | anchored advice merged or closed |
| report | `report-director` plus platform standard | package lints and reproduces |

## COMMANDS
```bash
# 1 scope contract
python3 ~/.aiyzen/scripts/scope_check.py init \
  --input scope.md --name target.tld \
  --out ~/recon/target.tld/state/scope.json

# 2 initialize the campaign
python3 ~/.aiyzen/scripts/campaign_loop.py init \
  --scope ~/recon/target.tld/state/scope.json --target target.tld --max-rounds 6

# 3 inspect and step
python3 ~/.aiyzen/scripts/campaign_loop.py status --target target.tld
python3 ~/.aiyzen/scripts/campaign_loop.py next   --target target.tld

# 4 run with a real agent, one phase at a time or continuously
python3 ~/.aiyzen/scripts/campaign_loop.py run --target target.tld --max-rounds 6
python3 ~/.aiyzen/scripts/campaign_loop.py run --target target.tld --dry-run
python3 ~/.aiyzen/scripts/campaign_loop.py run --target target.tld --once

# 5 manual round and audit
python3 ~/.aiyzen/scripts/campaign_loop.py round --target target.tld
python3 ~/.aiyzen/scripts/chain_log.py summary --target target.tld
python3 ~/.aiyzen/scripts/deep_check.py --target target.tld
python3 ~/.aiyzen/scripts/reality_check.py --target target.tld
python3 ~/.aiyzen/scripts/round_audit.py --target target.tld --round 1
```

Agent command defaults to `opencode run --agent build`. Override:

```bash
python3 ~/.aiyzen/scripts/campaign_loop.py run --target target.tld \
  --agent-cmd 'opencode run --agent build'
```

## ROUND DEFINITION
A round is one `hunt` pass over the current worklist, followed by `validate`, `chain`, then `audit`.

1. Read `audit/followups.jsonl` from the previous round, or `state/rank.tsv` in round one.
2. Group by owner skill: `expansion-loop`, `url-normalization`, `js-deobfuscation`, `identity-impersonation`, `report-director`, `asset-harvest`.
3. Run the highest-score group first. The score is `impact x reachability x weakness / effort`.
4. Every test writes one row with `state_log.py append`.
5. Every candidate finding writes one row with `state_log.py finding`.
6. Every chain writes a row in `state/chains.jsonl` with `chain_log.py`.
7. Close the round by running `what-did-imiss` in per-round mode (`scripts/round_audit.py`), not with a summary sentence.
8. Run `total-kill`: the planner derives the top three open leads from the vault and state, the mapped skills execute them, results go to `state/kill_shots.jsonl`, then re-plan. Do not wait for a hand-written prompt.
9. Run the lead audit: `python3 scripts/lead_audit.py --dir <dir>` (the round command does it automatically). Any open lead with a single attempt appears in `audit/stale_leads.tsv` with a next angle. Relaunch each one as a new intent on that angle, and launch at least two genuinely new aggressive intents per round. A round that adds no new intent is stalled, not finished.
10. Run the graph drift check: `python3 scripts/vault_graph.py --vault <vault> --check` (the round command does it automatically and prints the gap count). `gaps=0` means the vault and the work agree. Any gap is a work item for `obsidian-memory` and its `owner` column says where it goes; hand the file to `what-did-imiss` at the next audit.
11. Sync filed reports with the platform, read-only: `python3 ~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py list` then `check <bundle>` for each bundle in `submitted/open/`. A state change is recorded with `report-lifecycle` (snapshot plus `decided` when the operator confirms). A submission still at `new` with `needs_action: false` is not a checkpoint item.

## CHECKPOINTS
Stop and report to the operator when any of these is true:
- the configured `--max-rounds` is reached;
- the configured `--max-minutes` is reached;
- a P1 candidate needs a state-changing confirmation;
- a new asset or rule changes scope;
- the audit returns `covered` and no P1 follow-up is open;
- two consecutive rounds add no new host, endpoint, parameter, identity or finding.

Before the checkpoint, answer two questions: **is this total kill?** and **are all chains and reports formally proven end to end?** A missing answer is a checkpoint defect.

Checkpoint output: phase, round, coverage counts, top five follow-ups, open P1 candidates, total-kill answer, formal-proof answer, budget used, next action.

## CORRECTIVE PATH
| Audit signal | Corrective action |
|---|---|
| `host_untested` | `asset-harvest` then `expansion-loop` matrix |
| `endpoint_unproved` | `url-normalization`, then method and identity replay |
| `param_unqueued` | stamp the parameter and run the class skill |
| `bundle_undone` | `js-deobfuscation` map and unpack ladder |
| `cell_pending` | mark the cell with a request or a reasoned `n/a` |
| `identity_pending` | `osint-footprint` then `identity-impersonation` |
| `evidence_gap` | reproduce or demote through `report-director` |
| `tool_gap` | rerun with a parity check before accepting zero |
| `no_open_lead` | run `total-kill` planner, then the mapped skill |
| `port_lead_confirmed` | `escalation-attempts`, `chain-hunt`, `verification-gate` |
| `graph_gap` | `obsidian-memory`: fix the node the owner column names, then re-run the graph |
| `graph_orphan` | link the node to its target and root cause; an unlinked claim is invisible next session |

The controller applies the table mechanically. The model only chooses within a row.

## BUDGET
Track and enforce:
- rounds and wall-clock minutes;
- requests per second and concurrency from `state/scope.json`;
- maximum hunts per round and per skill;
- token budget if the harness exposes it;
- a circuit breaker: five consecutive 403, 429 or timeouts on one host pauses that host and logs it.

Budget exhaustion is a checkpoint, not a completed engagement. Resume with the same state file.

## RESUME
```bash
python3 ~/.aiyzen/scripts/campaign_loop.py status --target target.tld
python3 ~/.aiyzen/scripts/campaign_loop.py run --target target.tld
```
If `state/campaign.json` is missing but `state/loop.jsonl` exists, rebuild the campaign with `scope_check.py init` and `campaign_loop.py init`, then continue. Never delete evidence to restart clean.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | No scope contract | run `scope-policy` before anything else |
| B | Phase artifact missing | repeat the phase; do not advance |
| C | Round ends without an audit | run `what-did-imiss` per-round mode before the next round |
| D | Follow-up has no owner | assign one from the corrective table |
| E | Two rounds add nothing | checkpoint; run `advisor-consult` once, then act on anchored advice |
| F | Budget reached | checkpoint and resume from state |
| G | P1 candidate is unvalidated | run `triage-validation` before report |
| H | Confirmed finding is not a chain node | run `chain-hunt` before the audit |
| I | `deep_check.py` says advisor due | run `advisor-consult` before report |
| J | Evidence is accepted without a counter-hypothesis | run `reality_check.py` and record a challenge |
| K | Total-kill or formal-proof answer missing | resolve before the checkpoint |

## OUTPUT
```
state/campaign.json       phase, round, history, stop reason
state/scope.json          scope contract
state/loop.jsonl          every test row
state/findings.jsonl      every candidate
state/chains.jsonl        every chain and transition
audit/round-N.md          human audit
audit/round-N.json        machine audit
audit/followups.jsonl     owned next actions
findings/                 evidence per finding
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

**This skill owns:** End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, audit, advisor, report and hostile gate, run a fresh audit after every round, route gaps back to their owner .

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |

## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`campaign-autopilot` drives; `chain-hunt` proves compound paths; `what-did-imiss` provides the per-round audit and the final adversarial audit; `advisor-consult` challenges the plan; `report-director` produces the package. The operator reviews the checkpoint and decides whether to continue, change scope, or file.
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
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
