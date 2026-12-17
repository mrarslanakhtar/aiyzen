---
name: total-kill
description: "The kill engine. A total kill is a demonstrated, repeatable, end-to-end path from an unprivileged start to a terminal asset with every hop evidenced and no lab-only assumption. This skill defines the terminal-asset taxonomy, the seven kill criteria, the kill score, depth-first sequencing, the kill graph, gate-breaking, the kill ledger, the hostile reproduction gate, and a 40-row gap-to-skill router so a failed hop routes to the exact owning skill instead of drifting. Use whenever the campaign needs a P1 rather than another finding, when a chain is half-assembled, or when the work is drifting into breadth. Supersedes kill-shot."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
supersedes: kill-shot
---

# total-kill: one proven path to the thing that matters

## Kill-shot mandate — think, execute, prove, demonstrate

Push every mission toward a terminal kill-shot: **mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact**. Do not stop on a route 404 or a single negative probe. Think adversarially about the primitive already on disk, rank hypotheses by expected impact, mutate one premise at a time (actor, carrier, identifier form, method, parameter, state), and execute the actual discriminating test. Prove every claim with a recorded request and response, and demonstrate the whole path from the unprivileged start to the terminal asset. An inferred escalation is a lead, never the deliverable; stop only on a proven kill-shot or a named hard gate with a reopen condition. The engagement scope and authorization rules always win.


**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## MISSION

Produce a **total kill**: a demonstrated, repeatable, end-to-end path from an unprivileged starting position to a terminal asset, with every hop evidenced and no assumption that only exists in a lab.

The unit of progress is not a finding. It is a completed kill or a named gate on the shortest path to one.

## WHAT A TOTAL KILL IS

A kill must satisfy all seven criteria. A path missing any one is a lead, not a kill.

| # | Criterion | Test |
|---|---|---|
| C1 | **Unprivileged start** | begins from an anonymous position, or from a normal user of the victim product, not from admin, not from an insider |
| C2 | **Every hop evidenced** | each arrow has a transition request and response, captured, in order |
| C3 | **Terminal asset reached** | the asset is touched, not inferred: the record returned, the shell executed, the fund moved |
| C4 | **No lab-only assumption** | no CDP, no trusted CA, no debug flag, no patched client, no root, no modified shortcut, no custom tenant policy |
| C5 | **Repeatable** | a second run from a clean state reproduces it |
| C6 | **Controlled** | a negative control separates the mechanism from coincidence |
| C7 | **Impact quantified** | records, tenants, dollars, hosts, principals, with the ceiling argued |

C4 is where most campaigns lose the argument. A kill that needs a lab certificate is a demonstration, not a total kill.

## TERMINAL ASSETS

Rank by what a program pays and what a hostile triager cannot argue down.

| Asset class | Examples | Weight |
| Identity | persistent session or credential of a principal we do not own, cross-tenant admin | 10 |
| Money | fund movement, balance or price manipulation, entitlement gain, billing bypass | 10 |
| Data | bulk customer PII, cross-tenant corpus, secrets that unlock a further asset | 9 |
| Control | code execution on a production host, admin plane, CI/CD, cloud account | 9 |
| Integrity | persistent modification of production data or behaviour | 8 |
| Availability | only with explicit authorisation, usually excluded | 3 |

A kill that reaches a data class of weight 9 outscores a cleaner one that reaches weight 5. Weight beats elegance.

## THE SEVEN CRITERIA GATE

Before declaring a kill, answer all seven in the kill record. A "no" anywhere returns the kill to `open` with a named blocker. There is no "mostly done".

## KILL SCORE

```text
K = (asset_weight × reach × depth × repeatability × cleanliness) / cost

reach         1 object = 1 · one account = 2 · one tenant = 4 · multi-tenant = 8
depth         hops from entry to asset; fewer is stronger
repeatability 1 if a clean rerun reproduces, 0 otherwise
cleanliness   1 if C4 holds with no lab dependency, 0.5 if an assumption is disclosed
cost          operator-hours and gate inputs consumed
```

Use the score to compare two candidate kills, never to inflate a report. A kill is yes or no; the score only orders the queue.

## DEPTH-FIRST RULE

The old breadth pattern (rank three, re-plan) produces many shallow results. This skill is depth-first:

1. One kill at a time. Finish it or falsify it.
2. Open a second only when the first is gated on something outside our control, and record the gate.
3. Breadth is a fallback, not a strategy.

## THE KILL GRAPH

```text
START (unprivileged)
  → PRIMITIVE        one bug, one capability
  → CAPABILITY       read / write / impersonate / execute
  → ASSET            the thing with value
  → IMPACT           what the customer loses
```

For each edge: the transition request, the response, and a control. An edge with no capture is a hypothesis and must be drawn dashed.

## VIABILITY CHECK

Before committing hours to a kill, answer five questions cheaply. A kill that fails this check is parked, not started.

1. Does a primitive already exist, or is one hop away?
2. Can the terminal asset be touched from the current capability without a new account, a new tenant, or a victim action?
3. Is the start position genuinely unprivileged (C1), or does it assume admin?
4. Is there a production-equivalent path with no lab dependency (C4), or only a sandbox one?
5. Is the impact quantifiable today (C7), or is it still a story?

Two "no" answers mean the kill is not ready. Record the reason and pick the next candidate. One "no" is allowed if the gate is named.

## THE COMPLETION LADDER

Run this on the current hop, not on the whole campaign.

```text
L1  enumerate the edges out of the current capability
L2  score each edge: cost, information gain, and whether it reaches an asset-class asset
L3  take the cheapest edge with the highest information gain
L4  execute; capture request + response; if negative, mutate ONE premise and retry (two loops)
L5  on success, record the new capability and recurse to L1
L6  on two negative loops, mark the edge DEAD with bounds and take the next edge
```

`escalation-on-landing` owns the mutation axes and the per-class bypass ladders. This skill owns the sequencing and the completion test.

## GATE-BREAKING

A gate is not a stop. It is a named work item with an owner and an unlock.

| Gate class | What it looks like | How it is broken |
| Authentication | 401/403 on the hop | session, token, or a parallel entry point that skips it |
| Step-up | MFA or re-auth prompt | a flow that does not require it, or a race |
| Authorisation | 403 on an object owned by another | method, route, batch, or an alternate object selector |
| Input filter | 400/406 on the payload | encoding ladder from the class matrix |
| Rate limit | 429 or soft throttle | concurrency, distribution, or a different endpoint |
| Lab dependency | needs CDP, trusted CA, debug, root | find the production-equivalent path or the kill fails C4 |
| External input | needs a victim action, mailbox, second tenant | stage it, or record it as a hard gate with the exact input |

If the shortest edge is gated, do not silently switch to a weaker kill. Either break the gate or record it as a hard gate on the primary path.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| findings | confirmed results with evidence | candidate paths |
| engine state | kill queue, chains, coverage | what is open |
| vault | `Chains/`, `Root Causes/`, `Reports/` | what is already composed |
| asset inventory | what counts as terminal for this target | the endpoint of the path |
| gates | what is missing to prove the last hop | the unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | not reachable | record negative, next surface |
| B | one works | vary axis |
| C | impact | `escalation-on-landing` -> chain |
| D | no signal | park with bound |

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## ROUTING AND BOUNDARY

**This skill owns:** sequencing. Which path to pursue, whether it reaches a terminal asset, and when it counts as a kill (C1 to C7).

**It does not:** supply the per-class moves (`escalation-on-landing`), run one attempt (`escalation-attempts`), or join findings (`chain-hunt`).

### GAP DIAGNOSIS

When a hop fails, do not improvise. Diagnose the gap, then route it to the owning skill. This is the section the planner reads.

| Symptom | Diagnosis | Owning skill |
| no primitive at all | surface not mapped | `asset-harvest`, `url-js-harvest`, `js-endpoint-mining`, `host-coverage` |
| surface mapped, no class identified | classification missing | `security-arsenal`, `test-matrix` |
| hidden or undocumented endpoints | inventory incomplete | `hunt-shadow-api`, `hunt-schema-enumeration`, `js-endpoint-mining` |
| a finding exists, needs strength | escalation missing | `escalation-on-landing` |
| the primitive will not fire | execution incomplete | `exploit-completion`, `hunt-variant` |
| input rejected by a filter | bypass missing | `escalation-on-landing` class matrix + the matching `hunt-*` |
| two findings, no chain | composition missing | `chain-hunt` |
| chain has a hole | coverage gap | `what-did-imiss`, `hunt-variant` |
| likely duplicate of a filed item | disposition unclear | `triage-validation`, `triage-audit` |
| cannot prove it cleanly | evidence missing | `verification-gate`, `evidence-pack`, `evidence-hygiene` |
| proof only works in a lab | C4 failure | `exploit-completion`, then re-run the gate table |
| 401/403 on the hop | access control | `401-403-bypass`, `hunt-auth-bypass`, `hunt-write-gap` |
| need a session or identity | auth primitive | `hunt-session`, `identity-impersonation`, `hunt-ato` |
| token or crypto problem | token logic | `hunt-jwt-crypto`, `hunt-oauth`, `hunt-saml` |
| second factor in the way | MFA | `hunt-mfa-bypass` |
| object or tenant boundary | authorization | `hunt-idor`, `hunt-api-misconfig`, `hunt-mass-assignment` |
| server-side fetch | SSRF | `hunt-ssrf` |
| template, query, command, path | injection | `hunt-sqli`, `hunt-nosqli`, `hunt-ssti`, `hunt-crlf`, `hunt-lfi`, `hunt-xxe`, `hunt-rce` |
| upload or document parser | file handling | `hunt-file-upload`, `hunt-deserialization` |
| timing or ordering | race | `hunt-race-condition` |
| cached or shared response | cache | `hunt-cache-poison`, `hunt-cache-deception` |
| front-end and back-end disagree | smuggling | `hunt-http-smuggling`, `hunt-client-desync` |
| browser-side execution | client | `hunt-xss`, `hunt-dom`, `hunt-cors`, `hunt-csrf` |
| money, price, seats, credits | business logic | `hunt-business-logic`, `hunt-fintech-graphql` |
| API shape, batching, schema | API surface | `hunt-graphql`, `hunt-websocket`, `hunt-grpc` |
| cloud identity or storage | cloud | `cloud-iam-deep`, `hunt-cloud-misconfig` |
| container or cluster | infrastructure | `hunt-k8s`, `enterprise-vpn-attack` |
| CI/CD or build supply chain | pipeline | `hunt-cicd`, `supply-chain-attack-recon` |
| mobile app or deep link | mobile | `apk-redteam-pipeline`, `ios-redteam-pipeline`, `hunt-subdomain` |
| LLM, agent or MCP | AI surface | `hunt-llm-ai`, `hunt-mcp-security`, `hunt-rag-vector` |
| identity provider | IdP | `m365-entra-attack`, `okta-attack`, `zendesk-hunt` |
| signed or obfuscated client traffic | client reverse | `js-deobfuscation`, then `hunt-api-misconfig` once the signer is reproduced |
| dangling DNS or takeover | takeover | `hunt-subdomain` |
| secrets in artifacts | disclosure | `info-disclosure`, `js-endpoint-mining` |
| campaign stalled or drifting | orchestration | `campaign-autopilot`, `advisor-consult`, `steering-gate` |
| coverage is thin | breadth | `expansion-loop`, `host-coverage`, `test-matrix`, `recon-ledger` |
| the kill path should be a node in the graph | `obsidian-memory` |


**Naming note.** Every skill named here ships in this repo, including `web2-vuln-classes`, `llm-redteam`, `mcp-server-audit`, `mobile-pentest`, `cloud-pentest`, `jsmax` and `client-reverse`. Three of them are pointers (`jsmax`, `llm-redteam`, `mcp-server-audit`) to the native owner; the router names the owner, not the pointer.

**Planner output:** `state/total_kill/kill-queue.json` (primary, next_edge, next_skill, next_test, success, gate, loop).

**Router rule:** a failed hop must produce one row of this table in the kill record. A hop with no diagnosis is an unexplained failure, and unexplained failures are how campaigns drift.
## DISPATCH BRIEF

Any handoff from this skill carries a brief the receiving skill can act on without re-reading the engagement:

```text
kill:          K<id>, <terminal asset>
start:         <anonymous | normal user | tenant X>
capability:    <what we can do right now, with the capture path>
failed edge:   <the hop that did not fire>
hypothesis:    <the one-line theory>
next test:     <the exact request or check>
success:       <what proves the hop>
stop:          <what falsifies it>
owning skill:  <from the router>
gate:          <the exact unlock if one is needed>
```

A handoff without `next test` and `success` is not a dispatch, it is a wish.

## PLANNER CONTRACT

Write the queue to `state/total_kill/kill-queue.json` so the planner can dispatch without reading prose:

```json
{
  "primary": "K1",
  "kills": [
    {
      "kill_id": "K1",
      "asset": "cross-tenant PII corpus",
      "status": "open",
      "next_edge": "read-capability -> cross-tenant-record",
      "next_skill": "hunt-idor",
      "next_test": "GET /api/v4/folders/{A-id} with tenant-B session",
      "success": "200 with tenant-A body",
      "gate": null,
      "loop": 2
    }
  ]
}
```

The planner reads `primary` and dispatches `next_skill` with `next_test` and `success`. When a hop lands, the controller updates `next_edge`, `loop` and `status` and re-writes the file. One file, one primary, no ambiguity.

## THE KILL LEDGER

One file per engagement, e.g. `<task>/TOTAL_KILL_LEDGER.md`. Machine rows in `state/total_kill/kills.jsonl`.

```json
{
  "kill_id": "K1",
  "start": "anonymous",
  "terminal_asset": "cross-tenant PII corpus",
  "asset_class": "data",
  "hops": [
    {"n": 1, "from": "START", "to": "read-capability", "request": "...", "response": "...", "control": "..."},
    {"n": 2, "from": "read-capability", "to": "cross-tenant-record", "request": "...", "response": "...", "control": "..."}
  ],
  "criteria": {"C1": true, "C2": true, "C3": true, "C4": true, "C5": false, "C6": true, "C7": "12 records, 3 tenants"},
  "score": 9.0,
  "status": "open",
  "blocker": "C5 pending clean rerun"
}
```

Status values: `open`, `confirmed`, `falsified`, `gated`, `duplicate`. Nothing else.

## THE HOSTILE REPRODUCTION GATE

Before a kill is called confirmed, answer this as the triager who has never seen the engagement:

> Given only the write-up and a clean machine, can I reproduce every hop without a lab certificate, a debug build, a modified client, or a privileged account?

If the answer is no, the kill is `gated` on C4 and the report says so. Do not dress a lab path as a production path; that is the failure that cost Advisory 002 its credibility.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
| K1 map | list candidate kills from the vault, state, findings and gaps | candidate table with asset class |
| K2 select | score and pick the primary kill | one primary, others parked with a reason |
| K3 graph | draw entry → primitive → capability → asset with edges | each edge has a capture or is dashed |
| K4 drive | run the completion ladder hop by hop | hops confirmed or DEAD with bounds |
| K5 gate | break the gate or record it | gate named with the exact unlock |
| K6 prove | seven criteria + hostile reproduction | all seven true |
| K7 bank | write the kill record and hand to verification | ledger row `confirmed` |

## IRON RULES

1. **One primary kill.** Everything else is parked and named.
2. **No inferred final hop.** The asset is touched or the kill is open.
3. **C4 is not negotiable.** A lab dependency is a disclosed gate, never a quiet assumption.
4. **A primitive is not a kill.** SSRF, file write, IDOR read, replay: each is a hop.
5. **Breadth is failure in disguise.** More findings is not progress.
6. **A gate is a work item.** "Blocked" without a named unlock is not allowed.
7. **Two loops per edge, then DEAD with bounds.**
8. **Quantify or downgrade.** No number, no terminal-asset claim.
9. **The agent drafts. The operator files.** Stop at READY_FOR_OPERATOR_REVIEW.

## DECISION CLOCK

- **0-30 min:** candidate table, asset classes, primary chosen.
- **30-90 min:** kill graph drawn, first hops executed.
- **90-180 min:** drive to the asset or hit a named gate.
- **180 min+:** either the kill is confirmed, or it is `gated` with the exact unlock, or it is `falsified` with bounds. No silent continuation.

## FAILURE MODES

| Failure | Symptom | Correction |
| Lab illusion | works only with CDP, trusted CA, debug build, root | run C4; find the production-equivalent path or gate it |
| Primitive worship | report stops at "file write" or "SSRF confirmed" | run the completion ladder to an asset |
| Breadth churn | many leads, no asset | revert to one primary kill |
| Inferred hop | "then it would allow..." | capture the hop or dash the edge |
| Single-record proof | one record proves the class but not the scale | add a count or a second tenant |
| Uncontrolled test | no negative control | add the control before claiming |
| Gate avoidance | "blocked" with no name | name the control class and the unlock |
| Severity inflation | score used as a severity | score orders the queue only |
| Duplicate kill | same root cause as a filed item | check the exclusion list first |

## SEVERITY

Assign from the assets actually reached, not from the shape of the chain.

| Level | Kill shape |
|---|---|
| Critical | identity, money, or control asset reached from unprivileged start with C1-C7 all true |
| High | tenant-scoped control or bulk intra-tenant data, or a Critical missing one non-lab criterion |
| Medium | single-object or single-account reach, controlled, reproducible |
| Low | a hop with no reachable asset |

A kill missing C4 is reported one level down and labelled with the gate.

## OUTPUT

```text
state/total_kill/kills.jsonl              machine kill records
<TASK>/TOTAL_KILL_LEDGER.md               human ledger and status board
<TASK>/kill-graph/<kill-id>.md            the graph with captures per edge
<TASK>/kill-endstate/<kill-id>.md         seven criteria, hostile gate, impact
```

If the legacy planner is present (`~/.aiyzen/scripts/killshot_plan.py`), use it to seed the candidate table. It is optional; the ledger is authoritative.


## TOTAL-KILL DOCTRINE (hard, standard)

Escalation never stops at Medium or Low. Every finding is pushed until it reaches **Critical/P1** (a total kill) or it is closed negative after **two different-premise loops** plus a named hard gate. Medium/Low are unfinished work, not deliverables. The operator reports Critical and High only; the engine must keep the loop alive until each finding is either total-killed or provably dead.

- Quality over quantity: one proven Critical beats ten Mediums. A finding that cannot escalate is a lead, not a deliverable.
- Checkpoint each attempt: premise changed -> result -> next best escalation.
- A finding without a `total_kill: true` flag in `state/findings.jsonl` stays on top of `Brain/TOP.md` and `category_loop next`.
- A close needs: two independent premises falsified, a named gate, and a recorded negative.


## FORCED PREMISE LADDER (one premise per loop)

`identity -> tenant -> endpoint -> method -> timing -> parameter -> state -> chain`

Each loop changes exactly one premise and names the success oracle BEFORE the test. A premise may not repeat unless new evidence reopens it. Every attempt is a row via `escalation_log.py`; without the row the loop did not happen.

## HANDOFF

Every handoff uses the dispatch brief above and names the skill from the router. The common routes:

- Per-hop escalation -> `escalation-on-landing`
- Execution that will not fire -> `exploit-completion`
- Multi-finding composition -> `chain-hunt`
- Proof and evidence -> `verification-gate`, `evidence-pack`, `evidence-hygiene`
- Duplicate and scope check -> `triage-validation`, `triage-audit`
- Report -> `report-director`, then the platform skill
- Vault refresh -> `obsidian-memory`

## DEFINITION OF DONE

A kill is done when C1 to C7 are all true, the hostile reproduction gate passes, the ledger row says `confirmed`, and the impact is quantified. Anything less is `open`, `gated` or `falsified`, and it says which.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `verification-gate` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
