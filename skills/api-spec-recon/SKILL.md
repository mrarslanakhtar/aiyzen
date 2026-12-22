---
name: api-spec-recon
part: recon
description: "Discover and pull every API specification an estate exposes - OpenAPI/Swagger (live + wayback), GraphQL introspection, gRPC server reflection, AsyncAPI for websockets - then diff versions and emit endpoints and parameters for the engine. Fills the gap where an API-heavy target has specs but no skill owns finding them. Use on any target with a documented or hidden API, before hunt-shadow-api / hunt-graphql / hunt-grpc / hunt-api-misconfig."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# api-spec-recon: the schema is the map

## MISSION
Every API carries a machine-readable map somewhere: an OpenAPI file, a GraphQL
schema, a gRPC reflection service, an AsyncAPI doc. Collect them all (live and
archived), diff versions, and turn the diff into endpoints, parameters, auth
requirements and stale/undocumented operations. A spec is the cheapest complete
view of the surface; a missing spec is a documented gap, not a clean host.

## WHY IT MATTERS
For an API-first target the spec is worth more than a crawl: it names every
operation, every field, every enum and every deprecated endpoint. A version diff
surfaces endpoints the code removed but the gateway still serves - the classic
IDOR / auth-bypass / mass-assignment entry.

## TOOL MAP
| Tool | Command | Role |
|---|---|---|
| curl | probe spec paths | discovery |
| jq | parse + diff specs | analysis |
| grpcurl | `grpcurl -plaintext host:443 list` | gRPC reflection |
| graphql-cop / inql | introspection + checks | GraphQL |
| waybackurls / gau | archived spec paths | historical spec |
| kiterunner | `kr scan ... -w routes` | route brute |
| openapi-diff | `npx openapi-diff a.json b.json` | version diff |

## DISCOVERY (`spec_paths`)
Probe every live host (align with `asset-harvest` hosts) for:
```
/openapi.json /openapi.yaml /openapi/v3 /swagger.json /swagger.yaml
/swagger/v1/swagger.json /swagger-ui.html /swagger/index.html
/api-docs /api-docs.json /v1/api-docs /v2/api-docs /v3/api-docs
/redoc /.well-known/openapi.json /.well-known/openapi.yaml
/graphql /graphiql /api/graphql /query
/asyncapi.json /ws /socket.io/?EIO=4
```
```bash
while read -r h; do
  for p in openapi.json swagger.json swagger/v1/swagger.json api-docs v3/api-docs \
           .well-known/openapi.json redoc graphql graphiql; do
    code=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' "https://$h/$p")
    [ "$code" = 200 ] && echo "https://$h/$p" >> "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/urls/specs.txt"
  done
done < "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/hosts.txt"
# historical specs (a spec removed from the live site still describes the backend)
gau --threads 5 "$D" 2>/dev/null | grep -iE 'openapi|swagger|api-docs|graphql|asyncapi' >> "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/urls/specs.txt"
sort -u "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/urls/specs.txt" -o "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/urls/specs.txt"
```

## PULL + PARSE
```bash
O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}/state/specs"; mkdir -p "$O"
while read -r u; do
  curl -sk "$u" -o "$O/$(echo "$u" | tr '/:?' '___').json"
done < "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/urls/specs.txt"
# OpenAPI: emit paths + params + auth schemes
jq -r '.paths|to_entries[]|.key as $p|(.value|to_entries[])|"\(.key|ascii_upcase) \($p) params=\((.value.parameters//[])|length) security=\((.value.security//[])|length)"' "$O"/*.json 2>/dev/null | sort -u > "$O/endpoints.txt"
jq -r '.components.securitySchemes // .securityDefinitions // {}' "$O"/*.json 2>/dev/null > "$O/auth.txt"
# GraphQL: introspect
curl -sk -X POST "https://$h/graphql" -H 'content-type: application/json' \
  -d '{"query":"{ __schema{ types{ name fields{ name args{ name } } } } }"}' > "$O/graphql_schema.json" 2>/dev/null
# gRPC: reflection
grpcurl -plaintext "$h:443" list > "$O/grpc_services.txt" 2>/dev/null
```

## DIFF (the payoff)
```bash
# live spec vs wayback spec: removed-but-still-served operations
# and v1 vs v2: auth added on one, missing on the other
npx --yes openapi-diff "$O/old.json" "$O/new.json" > "$O/diff.txt" 2>/dev/null
```
A removed operation that still answers, or an endpoint that lost its `security`
in a newer version, is a direct lead: `hunt-api-misconfig`, `hunt-idor`,
`hunt-shadow-api`.

## EMIT
Every spec path + operation -> `state/recon/assets.jsonl` via `asset_graph.py`
(run it), so the planner dispatches per operation. Spec endpoints the crawl never
found go to `url-js-harvest`.

## OUTPUT
```
urls/specs.txt                  every spec URL (live + wayback)
state/specs/endpoints.txt       METHOD path params security (normalized)
state/specs/auth.txt            security schemes
state/specs/graphql_schema.json
state/specs/grpc_services.txt
state/specs/diff.txt            version diff (removed ops, auth drift)
```

## IRON RULES
1. Live spec first, wayback spec second; a removed spec still describes the backend.
2. Every operation becomes an asset row, never a prose note.
3. Diff versions: a removed-but-still-served operation or an auth-drift is the lead.
4. GraphQL introspection and gRPC reflection are specs too; treat them as first-class.
5. A missing spec is recorded as a gap, not "clean".

## DEPTH CONTRACT
- **L1** host -> **L2** spec path found -> **L3** operations enumerated -> **L4** params/security captured -> **L5** version diff -> **L6** finding routed.
- Exhaustion: every live host probed for spec paths; live + wayback pulled; ops, params and security schemes extracted; diff produced.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | no spec on a host | record gap; try wayback + route brute |
| B | GraphQL endpoint | introspect; hand to `hunt-graphql` |
| C | gRPC reflection | list services; hand to `hunt-grpc` |
| D | version diff shows removed op still served | direct lead to `hunt-shadow-api` |
| E | newer spec lost `security` on an op | auth-drift lead to `hunt-api-misconfig` |

## INPUTS
| Source | Take | Why |
|---|---|---|
| `hosts.txt` | live hosts to probe | spec discovery |
| wayback / gau | archived spec URLs | removed-but-present specs |
| prior specs | previous JSON | version diff |

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| version inventory / behavior diff | `hunt-shadow-api` |
| GraphQL testing | `hunt-graphql`, `hunt-fintech-graphql` |
| gRPC testing | `hunt-grpc` |
| REST misconfig | `hunt-api-misconfig` |
| endpoints crawled deeper | `url-js-harvest`, `url-normalization` |
| a C1 path from these specs | `total-kill` |

**Planner output:** `state/recon/api-spec-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.


## Executor (2026-12-21): `01_working/loop/spec_history_diff.py` (backlog C18)

An operation that existed in an archived spec and is gone from today's is a removed-but-maybe-live candidate.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/spec_history_diff.py" --campaign "$C" --max-snaps 3
# -> state/spec_history.tsv       host, kind, snapshot_ts, state(removed|added|no_snapshots|source_unavailable), op
# -> state/spec_removed_ops.txt   operations only the archive has
```

Rules:
- Targets: `uts.example.net/openapi.json`, `lb.example.app/graphql`, `intranetbackend.example.net/graphql` (only when the current spec is on disk).
- Wayback CDX first, then at most N unique snapshots, 1 request/second.
- **An archive outage is recorded as `source_unavailable`, never as "no snapshots"** - the two were conflated once and fixed.
- GraphQL introspection is a POST; a GET snapshot that has no schema is recorded `unreadable`, never invented.
- Measured 2026-12-21: no archived snapshots for any of the three spec URLs (real zero after the archive came back), 0 removed operations.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hunt-shadow-api` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
