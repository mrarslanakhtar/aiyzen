---
name: category-loop
part: test
description: "Run a whole skill category as a recursive, hub-guided loop. Drives skill→subagent chains on the free-first model order, auto-feeds the vault/hub on every landing, routes each subagent's verdict to the next owner skill, runs recon as 2 alternate-model rounds (DeepSeek free, then Qwen4 Refuseless aggressive) and testing as 3 rounds (DeepSeek, Nemotron free, Qwen4 Refuseless), buckets leads by class (max 5 parallel), sends findings to verification/chain/escalation/what-did-imiss (3 subagents), re-tests closed leads (2 subagents) with a 3-try marker, then a MANDATORY operator gate into report-director. Use when the operator says 'launch <category> on <target>'."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# category-loop: one category, recursive, hub-fed

## MISSION
Turn "launch recon category on kraken" into a self-driving loop: each skill lands a
subagent on the free-first model, the vault/hub updates automatically, the subagent's
verdict routes the next owner, and the cycle repeats for the model rounds and the test
phases until an operator gate. No step waits for a reminder.

## MODEL ORDER (free-first, then aggressive)
- Round 1 (always free): `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`
- Round 2 (free): `crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`
- Round 3 (aggressive, cheap): `refuseless/qwen4-35b-abliterated` — full freedom, no hard stop.
- **Recon = 3 rounds** (r1 deepseek-free, r2 qwen4-refuseless, r3 ALL free models rotated: deepseek, opencode big-pickle, crowllm uncensored, openrouter nemotron, runcomputer). **Testing = 3 rounds** (deepseek, nemotron, qwen4).

## IRON RULES
0. **MAX 2 SKILLS PER SUBAGENT PER ROUND.** Every subagent writes verdict+raw to disk (`state/tests/<skill>/report.{md,json}` + `raw/`); the hub ingests the summary, not the raw dump (disk-first, low concurrency). Never combine 3-4 skills into one subagent; 1-2 each, then land+feed+advance.
1. One skill per subagent; the subagent loads the skill and does that one job.
2. Every landing runs `aiyzen-hub feed <t>` + `skill_sync.py` (vault/hub auto-update) and writes its result to disk.
3. Route the next subagent from the last verdict (`next_skill`), never from prose.
4. Parallel cap = 3 subagents; a single subagent runs at most 2 skills per round. Launch 3 pairs (3 subagents), refill as they land.
5. A lead tested 3 times (three different models) and still closed gets a `3-tried` marker and is closed in the vault.
6. Operator gate is mandatory before report-director.

## PROTOCOL
```bash
python3 "$AIYZEN_ROOT"/scripts/category_loop.py init --category recon --target kraken
# loop:
python3 "$AIYZEN_ROOT"/scripts/category_loop.py next  --target kraken   # -> launch a subagent (skill+model)
python3 "$AIYZEN_ROOT"/scripts/category_loop.py advance --target kraken --result finding --next-skill hunt-ssrf
python3 "$AIYZEN_ROOT"/scripts/category_loop.py brief --target kraken
```
`next` returns the action + skill + model. Launch that subagent; on landing feed the hub,
write its row, then `advance` with the verdict and the next owner (or a status).

### Phases
1. **recon_chain** — every recon skill once per round, launched as 3 PARALLEL SUBAGENTS x 2 skills each; 2 rounds (deepseek → qwen4).
2. **recon_brief** — operator brief (notes/vault/graphs); bucket leads by class.
3. **test_buckets / test_round1** — one subagent per lead bucket (owner skill), max 5 parallel; leads get status (open/exhausted/closed/finding).
4. **findings_round** — findings to 3 dedicated subagents: verification-gate, chain-hunt, escalation-on-landing (+ what-did-imiss); model rounds 2 and 3.
5. **retest_closed** — 2 subagents re-test closed leads; update status; route findings; `3-tried` marker then close in vault.
6. **operator_gate** (MANDATORY) → **report_director** → done.

## LOOP MONITOR (heart enforcement)
The main model is the heart (launch/verdict/feed); AIYZEN-HUB is the brain (knowledge). After
EVERY `advance` and on each loop tick run:
```bash
T="${TARGET:-kraken}"
python3 "$AIYZEN_ROOT"/scripts/loop_monitor.py --target "$T"    # exit 1 + HINT on any anomaly
```
It fails the loop (exit 1 + hint) on: missing/stale vault sync (missed feed/handoff), missing hub
artifacts (brain gaps), heartbeat gap (stalled subagent), lost handoff (next_skill not a skill),
bad phase, or empty results. Fix the hint, then continue `next`.

## DEPTH CONTRACT
- **L1** init -> **L2** chain skills -> **L3** bucket leads -> **L4** parallel test -> **L5** findings pass -> **L6** retest/close -> **L7** operator gate.
- Exhaustion: every category skill ran every round, every lead has a status, findings reached report-director.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | subagent landed | feed hub, write row, `advance` |
| B | verdict finding | route verification-gate/chain/escalation |
| C | lead closed x3 (3 models) | `3-tried` marker, close in vault |
| D | all category skills done both rounds | recon_brief / test phase |
| E | findings pass done | operator gate (mandatory) |
| F | operator approves | report-director -> manual |

## OUTPUT
```
state/category_loop.json   phase/round/pointer
state/lead_status.jsonl    lead -> result (attempt/model)
audit/category-<n>.md      per-round brief
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| aggregate + feed hub | `hub-lead-nodes` (auto in handoff) |
| a lead's class skill | the bucket owner skill |
| findings proof | `verification-gate`, `chain-hunt`, `escalation-on-landing` |
| missed surface | `what-did-imiss` |
| the report | `report-director` |

**Planner output:** `state/recon/category-loop/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## INPUTS
| Source | Take | Why |
|---|---|---|
| operator prompt | category + target | scope of the loop |
| `category_loop.py next` | next skill+model | launch order |
| `state/leads.jsonl` | buckets | testing targets |
| `state/findings.jsonl` | findings | findings pass |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hub-lead-nodes` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
