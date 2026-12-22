---
name: graphql-ws-grpc-recon
part: recon
description: "Map the non-REST API surface: GraphQL (introspection, schema from JS operations, field suggestions), WebSocket endpoints (handshake, subprotocols, message schemas), and gRPC (server reflection, proto leaks, grpc-web transcoding). Produces operations, fields, subscriptions and endpoints for api-recon and the matching hunt skills. Use whenever a bundle contains graphql/ws/wss/grpc strings, a host serves /graphql or /ws, or a spec is absent."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# graphql-ws-grpc-recon: the API that is not REST

## MISSION
Recover the GraphQL operation set, the WebSocket surface and the gRPC service list of every host, with evidence, so testing has a real API map instead of guessed paths.

## WHEN TO USE
- JS contains `graphql`, `query`, `mutation`, `subscription`, `__typename`, `ws://`, `wss://`, `grpc`.
- `/graphql`, `/api/graphql`, `/ws`, `:50051`, `/grpc.*` paths appear.
- api-spec-recon found no OpenAPI.

## IRON RULES
1. **Read-only queries**: introspection and a single benign query; no mutations during recon.
2. **One request per second per host**; bounded depth and batching.
3. **Record the exact operation and response shape** for every claim.
4. **Never cause load**: no batching DoS, no recursive queries, no subscription spam.
5. **Authenticated surface only if the operator provided accounts** (D7); otherwise record the auth wall.
6. **Disk first.**

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| Q1 find | endpoints from JS/crawler/proxy | candidate list |
| Q2 GraphQL | introspection, suggestions, schema | operations + fields |
| Q3 WS | handshake, subprotocol, first messages | ws endpoints + schema |
| Q4 gRPC | reflection, grpc-web paths, proto files | services + methods |
| Q5 merge | one surface per host | api map |
| Q6 feed | leads + api-recon | nothing only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/state/tests/graphql-ws-grpc-recon"; mkdir -p "$O/raw"
# Q2 GraphQL introspection (single query)
curl -sS -m 20 "$U/graphql" -H 'Content-Type: application/json' \
  -d '{"query":"{__schema{queryType{name} mutationType{name} types{name kind fields{name args{name type{name kind ofType{name}}}}}}}"}' > "$O/raw/graphql_intro.json"
# field suggestion when introspection is disabled
curl -sS -m 20 "$U/graphql" -H 'Content-Type: application/json' -d '{"query":"{ user { pas } }"}' >> "$O/raw/graphql_err.txt"
# Q3 WebSocket handshake
curl -sS -m 10 -i "$U/ws" -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' > "$O/raw/ws_hs.txt"
# Q4 gRPC reflection
grpcurl -plaintext "$H:50051" list > "$O/raw/grpc_list.txt" 2>&1 || true
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| urls/js_urls.txt | graphql/ws strings | endpoints |
| state/endpoints.tsv | candidate paths | merge |
| caido-traffic | observed ws/graphql calls | real shapes |
| state/specs | existing schemas | no duplicates |
| scope.json | boundary | target hosts only |

## OUTPUT
```text
state/tests/graphql-ws-grpc-recon/raw/
  graphql_intro.json  graphql_err.txt  ws_hs.txt  grpc_list.txt
state/graphql_surface.tsv    host, path, type, operations/fields/services
state/ws_surface.tsv        host, path, subprotocol, sample message
state/grpc_surface.tsv      host:port, service, method
state/tests/graphql-ws-grpc-recon/{report.md,report.json,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | introspection disabled | use field suggestions and JS operations |
| B | auth wall | record, hand to ARTEX with accounts |
| C | mutation suspected | never send it in recon |
| D | ws requires token | record handshake only |
| E | grpc reflection off | grpc-web path + proto leak from JS |

## ROUTING AND BOUNDARY
**Owns:** GraphQL/WS/gRPC surface mapping.
**Does not:** send mutations, stress the server, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| REST surface | `api-recon`, `api-spec-recon` |
| JS operations | `js-endpoint-mining` |
| real traffic | `caido-traffic`, `browse-browser` |
| testing | `graphql-audit`, `hunt-graphql`, `hunt-websocket` (ARTEX) |

**Planner output:** `state/recon/graphql-ws-grpc-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- Operations/fields -> `api-recon` and `hunt-graphql` (ARTEX). WS -> `hunt-websocket`. gRPC -> `hunt-grpc`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.


## Executor (2026-12-21): `01_working/loop/graphql_ops.py` (backlog C17)

Introspection is often disabled, but the client carries every operation it can run.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/graphql_ops.py" --campaign "$C"
# -> state/graphql_ops.tsv   file, kind(template|string|typename), op_type, op_name, fields, vars
# -> state/graphql_ops.json  operations, persisted ids, by_name map
```

Rules:
- Sources: `gql`/`graphql` tagged templates, `"query Name"` strings, persisted-query ids, `__typename` hits.
- A reconstructed operation is a hypothesis: confirm against the live endpoint (Q2) before testing it.
- Never send a mutation during recon.
- Measured 2026-12-21: 19 operations (ChangePassword, EmailVerification, ForgotPassword, ForgotPasswordChange, SetAuthMail, SaveAuthMail...), 6 persisted ids.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `api-recon` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
