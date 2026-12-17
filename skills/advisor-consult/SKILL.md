---
name: advisor-consult
part: triager-audit
description: "Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which findings share a root cause, which chain is forced, what is the total-kill path, and what would you test next. Feeds anchored advice back into the campaign without leaking the chat. Use after the first chain set, after two stagnant rounds, before the report, and before the hostile gate."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# advisor-consult: independent thinking pass

## MISSION

Make the engine stop and think from outside itself. An advisor subagent receives a compact, factual snapshot and answers one question: what is the strongest path to total impact, and what is the team missing?

The advisor is not a cheerleader and not a second author. It is a senior red-team lead with no attachment to the current plan.

## WHEN TO CONSULT

Run one advisor pass:

- after the first confirmed chain set;
- after two rounds with no new host, finding or chain edge;
- before the report is drafted;
- before the hostile gate;
- when every chain is inferred or blocked;
- when the top chain has a high kill potential but a weak edge.

Do not run it every round. One good independent pass beats ten generic ones.

## IRON RULES

1. **Facts only.** Send the state summary, findings, chains, open questions and dead ends. Do not send the chat transcript.
2. **No leading answer.** Ask open questions; do not tell the advisor what conclusion to reach.
3. **Anchor every piece of advice.** A recommendation without an anchor and a next test is an opinion.
4. **Advisor is not evidence.** Merge advice into the ledger only as a hypothesis with an owner.
5. **Conflict is useful.** If the advisor disagrees with `chain-hunt` or `what-did-imiss`, record both and test the cheaper claim.
6. **No scope expansion.** Advice outside the contract is a recommendation, not a task.
7. **One pass, one artifact.** Write the advice to `state/advisor/`; do not leave it in the transcript.
8. **Dissent quota.** Each pass must produce at least one disagreement, or a written reason why none exists. Agreement without a counter-hypothesis is a failed pass.
9. **The operator files.** The advisor never submits, sends or shares anything.

## DEPTH CONTRACT

- **A1 snapshot:** build a compact factual package.
- **A2 isolate:** spawn a subagent with no inherited chat context.
- **A3 ask:** five questions plus the total-kill question.
- **A4 capture:** record every answer with an anchor, owner, confidence and next test.
- **A5 merge:** add only anchored advice to `audit/followups.jsonl` or `state/chains.jsonl`.
- **A6 re-enter:** run the owning skill, then the audit, then re-consult only if the advice changed the map.

## SNAPSHOT

Give the advisor:

```text
scope contract
round and phase
hosts tested / total
confirmed findings with one-line evidence
candidate and confirmed chains with root cause and transition
top five unowned gaps
dead ends with the killing request
the current total-kill hypothesis
the three assumptions most likely to be wrong
```

Do not give it the full `loop.jsonl`. Summarize and cite paths.

## SUBAGENT PROTOCOL

Use the harness subagent or task tool when available:

```text
spawn a subagent named "advisor" with:
  role: senior offensive security lead, hostile but constructive
  input: the snapshot only
  output: JSON rows with question, advice, anchor, owner, confidence, next_test
  constraints: no filing, no scope expansion, no invented evidence
```

If the harness has no subagent tool, run the same prompt as a separate model pass with a fresh context.

## REALITY CHECK

The advisor is not a second yes-man.

- Ask what the current plan is most likely wrong about.
- Ask which claim rests on the operator's preference rather than target behavior.
- Ask what evidence would change the advisor's own mind.
- If the advisor agrees with every point, run one dissent pass before merging.
- Record every disagreement in the advice rows, even when the team keeps the current plan.

## ADVISOR PROMPT

```text
You are a senior offensive security lead reviewing a live campaign. You have no
attachment to the current plan. The snapshot is the only context you receive.

Answer these questions, in order:

1. Which two confirmed findings share one root cause or trust failure but are not
   chained?
2. Which current chain edge is forced, co-located, or merely correlated?
3. What does the strongest confirmed edge enable next that the team has not tested?
4. What is the strongest total-kill path: control, data, money or availability?
5. What would you test first with ten requests, and what would each test prove?
6. Which assumption, if false, changes the total-kill path?
7. What did the team miss that is visible in the snapshot?
8. Are all attack-chains and reports formally proven end to end? Which edge is not?
9. Is this total kill? If not, what caps it?
10. What would change your mind, and where do you disagree with the plan?

Rules:
- Every answer must cite an anchor: finding id, chain id, host, endpoint or file.
- Do not invent findings.
- Separate confirmed, inferred and speculative.
- Do not repeat the existing report.
- If nothing meaningful is missing, say so and explain why.
- You must produce at least one disagreement or a written reason why none exists.
- Do not treat the operator's preference, the plan, or a prior draft as evidence.

Return JSON:
{"advice":[{"question":"...","advice":"...","anchor":"...","owner":"...",
"confidence":"high|medium|low","next_test":"...","disagreement":"..."}],
 "total_kill":"YES|NO","formal_proof":"YES|NO","caps":"..."}
```

## CONSUME ADVICE

For each row:

1. Check the anchor exists.
2. Classify: `new_chain`, `missing_edge`, `forced_edge`, `missing_test`, `assumption`, `dead_end`, `noise`.
3. Assign the owner skill.
4. Add one follow-up with a concrete next test.
5. Re-run `chain-hunt` or the owning hunt skill.
6. Re-run `what-did-imiss`.
7. Re-consult only if the map changed.

Do not paste the advisor's prose into the report. Use it to change the worklist.

## GATES (routing, never decorative)

| Gate | Signal | Action |
|---|---|---|
| A | Snapshot contains chat narrative | strip to facts and cite paths |
| B | Advice has no anchor | mark `noise`, do not act |
| C | Advice repeats an existing task | merge by root cause |
| D | Advice points outside scope | record as recommendation, not task |
| E | Advisor says nothing is missing | record the coverage numbers that support it |
| F | Advisor conflicts with an existing conclusion | test the cheaper claim, record both |
| G | Advice changes the chain map | re-run `chain-hunt`, then the audit |
| H | Advice reaches the report | go through `report-director`, not direct copy |

## OUTPUT

```text
$O/state/advisor/<round>-<timestamp>.md
$O/state/advisor/<round>-<timestamp>.json
$O/audit/followups.jsonl        anchored advisor rows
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

**This skill owns:** Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which findings share a root cause, which chain is forced, what is the total-kill path, and what would you test next.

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


## NO TOOLS (hard)

The advisor is a tool-less reviewer. Pass everything inline in the prompt: the question, the relevant state files content, the finding text, the evidence paths. Never ask it to read files, run commands or verify by tools; treat its answer as advisory judgement.

## HANDOFF

- New chain -> `chain-hunt`.
- Missing coverage -> owning `hunt-*` skill or `expansion-loop`.
- Missing evidence -> `evidence-pack`.
- Report framing -> `report-director`.
- Final challenge -> `hostile-gate-runner`.
- Re-audit -> `what-did-imiss`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
