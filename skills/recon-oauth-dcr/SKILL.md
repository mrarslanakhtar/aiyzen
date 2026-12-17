---
name: recon-oauth-dcr
part: recon
description: "Map OAuth/OIDC client-registration (DCR) and client surface: authorization-server metadata, dynamic client registration endpoint, redirect_uri validation behaviour, scope catalogue, grant types, PKCE enforcement, client authentication methods, consent handler and token endpoint. Use when an AS advertises registration or an MCP/OAuth integration exists."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# recon-oauth-dcr: the client registry is the weakness

## MISSION
Modern OAuth exposes client registration and rich metadata. Map the registry: can anyone register, what
redirect URIs are accepted, what scopes default, is PKCE/client-auth enforced, where is consent. A permissive
registry + weak redirect validation = code theft / scope abuse.

## IRON RULES
1. Find AS metadata (`.well-known/oauth-authorization-server`, `openid-configuration`, protected-resource).
2. Enumerate registration endpoint; register a probe client; capture client_id/secret if issued.
3. Test redirect_uri acceptance: exact, suffix, subdomain, userinfo, wildcard, localhost, custom scheme, javascript/data.
4. Record default scopes, grant types, PKCE requirement, client auth (none/basic/secret_post).
5. Locate consent + token endpoints; note validation-before-consent behaviour.
6. Disk-first; feed hub (cat/auth, cat/api).

## DEPTH CONTRACT
- L1 metadata -> L2 registration -> L3 redirect matrix -> L4 scope/grants/PKCE -> L5 consent/token -> L6 feed.
- Exhaustion: metadata mapped; registration tested; redirect matrix done; two passes no new.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | registration 201 unauth | record client/secret |
| B | wildcard/userinfo redirect accepted | hunt-oauth-dcr |
| C | broad default scope | scope abuse |
| D | token_endpoint_auth=none | public client issues |
| E | consent static shell | auth hop needed |

## TOOL MAP
`curl` metadata + registration; `jq`; `python` redirect matrix; `curl` token.

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| exploit the chain | `hunt-oauth-dcr` |
| generic oauth | `hunt-oauth`, `hunt-ato` |
| MCP token | `hunt-mcp-security` |
| a C1 path from these assets | `total-kill` |
| confirm | `escalation-on-landing` |

**Planner output:** `state/tests/recon-oauth-dcr/results.jsonl` rows `surface,result,confidence,next_skill`.

## INPUTS
| Source | Take | Why |
|---|---|---|
| AS metadata | endpoints/scopes | map |
| MCP hosts | oauth | client |

## OUTPUT
```
state/oauth/{metadata.json,clients.jsonl,redirect_matrix.tsv,scopes.txt,token_behavior.txt}
state/tests/recon-oauth-dcr/{report.md,report.json,raw/}
```

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hunt-oauth-dcr` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
