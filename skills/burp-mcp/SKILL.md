---
name: burp-mcp
part: test
description: "Use the Burp Suite MCP server (PortSwigger, http://127.0.0.1:9876/mcp) from inside OpenCode: capture real proxy traffic, replay and mutate in Repeater, run active checks, and bind every confirmed finding to the exact request/response Burp recorded. The hands-on evidence layer next to trace.py. Use whenever Burp is running and a test needs a real capture, a replay, or a mutation."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# burp-mcp: the proxy in your pocket

## MISSION

Burp exposes its proxy, Repeater, history and scanner to OpenCode over MCP (tools named
`burp_*`, connected at `http://127.0.0.1:9876/mcp`). Use them to test the way a human
does: watch the real request in proxy history, replay it with one change, and keep the
exact request/response as evidence. This is the capture layer that makes evidence exist
by construction rather than the model retyping it.

## WHEN

- Burp is running with the MCP extension enabled (default `127.0.0.1:9876`).
- `burp_*` tools are available in the session (verify with `opencode mcp list` -> `burp connected`).
- If the connection drops, restart Burp or toggle the MCP `Enabled` checkbox; OpenCode reconnects.

## IRON RULES

1. **Capture, do not paste.** Take the request/response from proxy history; cite it, do
   not retype it.
2. **Replay in Repeater for proof.** A reproduction is a Repeater round trip with the
   expected observation, not a description of one.
3. **Mutate one axis.** Identity, parameter, method, path, or header, one at a time, so the
   delta is attributable.
4. **Mind the approval prompts.** Burp asks before sending a request or reading history;
   keep Burp visible. For unattended runs, enable auto-approve in the MCP tab.
5. **A hung tool is an approval.** If a `burp_*` call hangs, check Burp for a pending
   approval before retrying.
6. **Read-only by default.** Active/intrusive scans only after `scope_check` passes; record
   an operator approval for anything intrusive.
7. **Bind every finding to a Burp request.** The evidence path points at the history entry
   or Repeater round trip.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| B1 capture | send the request through the proxy or find it in history | a captured exchange |
| B2 replay | send to Repeater and reproduce the expected observation | a round trip with the expected result |
| B3 mutate | change one axis and observe the delta | each mutation recorded |
| B4 record | write the finding with the Burp request reference | evidence bound |
| B5 confirm | hand the confirmed exchange to `finding_value` and the critic | value scored |

## GATES

| Gate | Signal | Action |
| A | Burp not connected | toggle MCP enabled, restart, `opencode mcp list` |
| B | a finding cites a paste, not a history entry | re-capture through Burp |
| C | two axes changed at once | split the test |
| D | a `burp_*` call hangs | check Burp approval |
| E | intrusive scan with no approval | get approval first |

## SEVERITY

Severity follows the demonstrated exchange, not the tool that produced it. A clean
Repeater round trip that shows cross-user data is High; the same request without the
cross-user delta is not.

## OUTPUT

```text
findings/<id>.md          the finding, citing the Burp request/response
state/traffic.jsonl       trace.py rows when the agent used the recording proxy too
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
| payload references | `security-arsenal`, wordlists, gf patterns | what to send |
| engine state | `state/params.txt`, `urls/` | where to send it |
| vault | prior tests and dead ends | do not repeat |
| capture setup | proxy, CA, scope filters | how to record |
| rate rules | program limits | how fast |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Use the Burp Suite MCP server (PortSwigger, http://127.0.0.1:9876/mcp) from inside OpenCode: capture real proxy traffic, replay and mutate in Repeater, run active checks, and bind every confirmed finding to the exact req.

**It does not:** escalate, chain, prove or report. Those belong to the skills below, and a confirmed result must leave this skill immediately.

| If you need | Load |
|---|---|
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| the same shape should be checked elsewhere | `hunt-variant` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| too many weak leads to rank | `impact-first` |
| something untested is suspected | `what-did-imiss` |

## AGGRESSION HOOK

This skill supplies capability, not findings. Route every result it produces to the test skill that owns the class, and to `escalation-on-landing` the moment a real primitive appears.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/burp-mcp/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.

## HANDOFF

- Confirmed exchange -> `finding_value.py` (score) and `hostile-gate-judge` (critic).
- Source->sink leads -> `hunt-variant` for the family.
- Weak finding -> `escalation-thinking` (iterate/escalate/chain).
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
