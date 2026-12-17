---
name: hunt-oauth-dcr
part: test
description: "Exploit OAuth dynamic client registration and client trust: anonymous client+secret issuance, permissive redirect_uri (userinfo/wildcard/custom-scheme), over-broad default scopes, token_endpoint_auth=none, consent bypass, and code/token delivery to an attacker redirect. Distinct from hunt-oauth (generic flows) and hunt-jwt-crypto (signature) - this owns the client-registry chain."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-oauth-dcr: registry -> redirect -> code

## MISSION
Prove the chain: register a client, register an attacker redirect, get a code delivered to it, exchange for
a token with sensitive scope. Each hop evidenced; stop at the hop the server blocks and record it.

## IRON RULES
1. Register unauth; capture client_id (+ secret if issued) and default scope.
2. Test redirect acceptance: userinfo, suffix, subdomain, wildcard, localhost, custom scheme; record 201/400.
3. Walk authorize -> consent -> code -> token; note where server stops (static shell, 403, login).
4. Token binding: wrong redirect -> 401; unknown client -> error oracle.
5. Scope abuse: request narrow default vs sensitive (`funds/ledger/trades:read|write`).
6. Disk-first; feed hub.

## DEPTH CONTRACT
- L1 register -> L2 redirect matrix -> L3 authorize/consent -> L4 code -> L5 token/scope -> L6 route/feed.
- Exhaustion: matrix done; chain proven to the blocking hop; two passes no new.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | 201 unauth | record client+secret |
| B | evil/userinfo redirect 201 | code theft candidate |
| C | token_endpoint_auth=none | public client |
| D | consent needs login | operator session hop |
| E | token grants scope | escalate |

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| generic flows | `hunt-oauth` |
| token crypto | `hunt-jwt-crypto` |
| consent identity | `hunt-ato`, `identity-impersonation` |
| MCP token | `hunt-mcp-security` |
| confirm | `escalation-on-landing` |
| formal proof before report | `verification-gate` |
| two findings should combine | `chain-hunt` |
| a C1 path from these assets | `total-kill` |

**Planner output:** `state/tests/hunt-oauth-dcr/results.jsonl` rows `surface,test,result,confidence,next_skill`.
## INPUTS
| Source | Take | Why |
|---|---|---|
| recon-oauth-dcr | metadata/clients | targets |
| one session | consent | final hop |

## OUTPUT
```
state/tests/hunt-oauth-dcr/{report.md,report.json,results.jsonl,raw/}
```

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
