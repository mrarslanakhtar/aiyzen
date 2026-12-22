---
name: caido-traffic
part: recon
description: "Capture, read and replay HTTP traffic through the headless Caido instance (127.0.0.1:8081) without a human opening a proxy UI. Use when a test needs a real proxy record: capture a request from curl/ffuf/httpx or the browse browser, read the history, replay and mutate one field, and bind the exact request/response into evidence. The engine's traffic layer; browse drives the browser, Caido records what it sent."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# caido-traffic

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"`, then
> `bash "$AIYZEN_ROOT"/scripts/caido_up.sh` (start + select project + prove capture),
> `python3 "$AIYZEN_ROOT"/scripts/caido_history.py --count|--list`, MCP server `caido` (v4.8.0).

## INPUTS — collect before you capture

| Source | Take | Why |
| campaign state | `state/scope.json`, target hosts | only in-scope traffic is captured |
| proxy env | `CAIDO_URL` (default `http://127.0.0.1:8081`) | the instance the MCP and scripts talk to |
| auth | OAuth token under `~/.caido-mcp/tokens/` | required for GraphQL and the MCP server |
| project | selected project name (default `aizen`) | a Caido instance without a project drops every capture |
| request source | curl/httpx/ffuf line, or a tab the browse skill drove | what to send and what to replay |

If no token exists, the one-time human step is `CAIDO_URL=... caido-mcp-server login`; do not fake it.

## MISSION
Give the engine a proxy it can read and replay with no UI: every interesting request lands in a
queryable history, and the same record becomes the evidence row.

## CONTRACT
| Item | Rule |
|---|---|
| Capture | `curl -x "$CAIDO_URL"`, or `CAIDO_PROXY` exported for httpx/ffuf/nuclei |
| Project | never proxy against an instance with no selected project; run `caido_up.sh` first |
| History | read through GraphQL via `caido_history.py` or the `caido` MCP tools |
| Replay | replay one request, change one field, compare against the baseline |
| Evidence | the request id, method, host, path and the response pair go to `raw/` |
| Provenance | a capture is a record, not a finding; route it to the class skill that owns it |

## WORKFLOW
1. `caido_up.sh` — starts the instance, selects the project, proves capture works.
2. Send the request through the proxy: `curl -x "$CAIDO_URL" ...` or export `CAIDO_PROXY`.
3. `caido_history.py --list --limit 20` (or the MCP `caido` tools) to get the request id.
4. Replay with one mutation; record baseline and mutant side by side.
5. Save the pair under `state/tests/caido-traffic/raw/<id>-{baseline,mutant}.{req,res}`.
6. Route the result to the class skill that owns the finding.

## ROUTING AND BOUNDARY

**This skill owns:** capture, history read, single-premise replay, evidence binding.

**It does not:** classify, escalate, chain or report.

| If you need | Load |
| the captured request needs a class test | the matching `hunt-*` skill |
| the browser must drive a logged-in flow first | `browse-browser` |
| the replay confirmed a vulnerability | `triage-validation` |
| the finding needs to get stronger | `escalation-on-landing` |
| the same shape on other endpoints | `hunt-variant` |
| the capture needs a package | `evidence-pack` |

## IRON RULES
1. No capture against an instance with no selected project; run the setup first.
2. One mutation per replay so the delta is attributable.
3. Prove with the captured request/response pair, never a lone status code.
4. Every associated host is in scope. The proxy record is evidence, not a filter; only availability limits (rate, no DoS) bind.
5. A capture is a record, not a finding; never escalate it here.
6. Disk first, hub second; a capture only in chat does not exist.

## DEPTH CONTRACT
- **L1** instance up and project selected -> **L2** capture one request -> **L3** read it back from history -> **L4** replay one mutation -> **L5** bind the pair as evidence -> **L6** route to the owning class skill.
- Exhaustion: the pair is proven, or blocked with the exact reason (no token, no project, no route).

## GATES
| Gate | Pass condition | Otherwise |
|---|---|---|
| Instance | `caido_up.sh` exits 0 | fix the project/token, do not test blind |
| Capture | history count increases after the request | the request bypassed the proxy; re-send with `-x` |
| Replay | one field changed, both responses saved | repeat with a single premise |
| Scope | host is in `state/scope.json` or associated with the target | record the association; an out-of-scope label expands scope, never stops the test |

## OUTPUT
```
state/tests/caido-traffic/results.jsonl    one row per replay (request_id, host, mutation, baseline, mutant, next_skill)
state/tests/caido-traffic/raw/             baseline and mutant request/response pairs
```

**Planner output:** `state/tests/caido-traffic/results.jsonl`, one row per capture/replay with
`request_id`, `host`, `mutation`, `baseline`, `mutant`, `confidence`, `next_skill`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `triage-validation` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
