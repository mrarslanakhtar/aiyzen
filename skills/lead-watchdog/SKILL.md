---
name: lead-watchdog
part: triager-audit
description: "Continuous watchdog for lost leads. Runs on a timer or at the end of every round, reads the engine's intents and facts (or the campaign state), finds leads with no pursuing intent and intents that tried once and stopped, and emits a launch queue with a forced next angle per lead. This is the automatic version of a human watching the feed: without it a promising lead dies quietly."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# lead-watchdog

## MISSION

No lead dies from neglect. This skill exists because a live campaign lost a candidate for days: an intent probed a lead once, returned, and moved on; a second lead had no intent at all. A human noticed by reading the feed. That is a process defect, and this is the automated fix.

One pass per run. It writes a launch queue; it does not create intents itself.

## WHEN TO USE

- On a timer (every 10 to 15 minutes) during an active campaign.
- At the end of every `campaign-autopilot` round (the round command calls it).
- Whenever the operator says a lead was missed, or asks "is anything stuck".

## DETECTION CLASSES

| Class | Definition | Example |
|---|---|---|
| `orphan-lead` | a fact or lead that no intent references by parent or text | a storefront write surface recorded as a fact, never pursued |
| `single-attempt` | an intent that finished after one try, with no terminal state | an admin probe that saw a role field and stopped |
| `stale-lead` | an open lead with one attempt, per `lead_audit.py` | a role-injection lead closed at the first 403 |
| `dead-branch` | an intent with no child and no finding, on a branch with known siblings | a tenant boundary tested once, not replayed as another tenant |

A conclusive end is `PROVEN`, `CLOSED-NEGATIVE` (two different-premise loops), or `HARD GATE` (the exact unlock named). `done` is not a conclusion; it means the intent stopped, which is what this skill catches.

## INPUTS

| Source | Take | Why |
|---|---|---|
| engine API | `GET /api/exploration/intents?task=<id>`, `/nodes`, `/findings` | intents, facts and results with their state |
| campaign state | `state/loop.jsonl`, `state/facts.jsonl`, `state/intents.jsonl`, `audit/followups.jsonl` | the same, when no engine is reachable |
| lead audit | `audit/stale_leads.tsv` | leads already flagged by `lead_audit.py` |
| findings | `findings/`, engine findings | what already concluded, so it is not relaunched |
| scope | `state/scope.json` | do not relaunch a lead outside scope |

Collector:

```bash
python3 ~/.aiyzen/scripts/watchdog.py --dir ~/recon/TARGET
python3 ~/.aiyzen/scripts/watchdog.py --artex-url http://127.0.0.1:8787 --task 7 --token "$ARTEX_TOKEN"
```

Writes `audit/watchdog.tsv` and `audit/watchdog-launch.jsonl`.

## LAUNCH PROTOCOL

For each row in the queue:

1. One intent per lead. A lead gets one decisive intent, not a survey.
2. State the exact test, the success criterion and the stop condition in the intent text. "Try harder" is not an intent.
3. Mutate the angle the queue gives you; never re-run the premise that already failed.
4. If the lead produces a capability, escalate it with `escalation-on-landing`; if it produces a second finding, chain with `chain-hunt`; if it reaches an asset, sequence with `total-kill`.
5. Record the result. An intent that returns with no request/response is still open.

## IRON RULES

1. **A fact with no intent is a missing lead**, not a note.
2. **One attempt is not a test.** `done` is not a conclusion.
3. **Do not relaunch what already concluded.** Check the findings set first.
4. **One intent per lead**, with a named success and stop.
5. **The queue is the source.** No prose summaries; the next run reads the queue.
6. **Respect scope and rate.** A relaunch is still an authorized request.
7. **A lead that cannot be relaunched is a gate**: name the unlock, do not silently drop it.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| W1 inventory | read intents, facts, findings for the task | counts recorded |
| W2 detect | classify orphan, single-attempt, stale, dead-branch | queue written |
| W3 launch | one intent per row, exact test and stop | queue drained |
| W4 settle | re-run the watchdog; a row that produces a finding or a gate clears | no orphan unattempted |
| W5 audit | hand the remaining rows to `what-did-imiss` | owned |

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | no engine and no state | nothing to watch; confirm the task id or the dir |
| B | queue row already has an intent | drop the row, note why |
| C | lead is outside scope | close with the scope reference |
| D | lead needs an input you do not have | record as hard gate with the exact unlock |
| E | two consecutive runs produce no new launch | stable; report and continue |

## SEVERITY

Not owned here. A relaunched lead inherits the severity of the class it belongs to, and `escalation-on-landing` sets the ceiling.

## OUTPUT

```text
audit/watchdog.tsv              type, lead, angle, owner, reason
audit/watchdog-launch.jsonl     one machine row per intent to create
state/watchdog.json             last run: counts and timestamp
```

## ROUTING AND BOUNDARY

**This skill owns:** continuous detection of leads that lost their pursuer, and the launch queue.

**It does not:** test the lead (the `hunt-*` owns the class), escalate it (`escalation-on-landing`), or prove it (`verification-gate`).

| If you need | Load |
|---|---|
| the lead needs a class test | the matching `hunt-*` from `route-skills` |
| the lead needs escalation | `escalation-on-landing` |
| the lead joins another finding | `chain-hunt` |
| the lead should become one path to an asset | `total-kill` |
| the queue is not draining | `what-did-imiss` |
| the campaign should run without prompts | `campaign-autopilot` |

## AGGRESSION HOOK

A queue that is read and not drained is worse than no queue: it looks like monitoring. Every row ends in one of three states, an intent launched, a scope close, or a named gate.

**Planner output:** `audit/watchdog-launch.jsonl`, one row per intent with `type`, `lead`, `angle`, `owner`, `reason`, `text`.

## HANDOFF

`campaign-autopilot` calls it at the end of every round; `what-did-imiss` consumes the queue as a gap source; `obsidian-memory` records a node when a lead finally concludes.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
