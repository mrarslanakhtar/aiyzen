# AIYZEN-HUB — multi-backend lead hub

**One lead set, five synchronized backends.** `AIYZEN-HUB` turns the campaign's leads
into a live, queryable attack-surface graph and keeps every hub view in lock-step:
the Obsidian note mirror, a custom browser graph app, a HackMap offensive workspace,
and a Neo4j graph database with shortest-path / hub queries. It is the application
form of the `hub-lead-nodes` skill.

Part of the **AIYZEN** engine. Authorized bug-bounty / pentest use only.

## Why
A flat host list hides the graph. Attack paths, trust-boundary hubs and shared-root
clusters only appear when leads become nodes and edges. This pack builds that graph
from the campaign's own state and lets you **query** it (Cypher), **see** it (app /
Obsidian / HackMap) and **map** it with two independent AI models so one model's
blind spot is caught.

## Backends (all fed from one `state/leads.jsonl`)
| # | Backend | Output | Purpose |
|---|---|---|---|
| 1 | Obsidian vault | `Targets/<t>/Leads Hub.md` + lead notes | readable, linked note mirror |
| 2 | Custom graph app | `state/lead_hub.html` (Cytoscape) | filters, clusters, click-inspect |
| 3 | HackMap | `state/hackmap_workspace.json` | offensive node map + per-node shell logs |
| 4 | Neo4j | Cypher ingest + `state/neo4j_paths.json` | shortest attack paths, hub degree, bridges |
| — | Lead graph core | `state/lead_graph.json/.graphml` + louvain clusters | the shared data every backend reads |

## Requirements
- Python 3.10+, `git`, Docker (for Neo4j), a browser.
- Python libs: `networkx python-louvain pyvis graphviz neo4j kuzu` (see `install.sh`).
- HackMap checkout (optional): `git clone https://github.com/SquidSec/hackmap`.

## Quickstart
```bash
cp .env.example .env          # set NEO4J_PASSWORD
./install.sh                  # deps + docker compose up + health check
./hubctl all kraken           # build every backend from the campaign state
./hubctl serve kraken         # http://127.0.0.1:8788/lead_hub.html
./hubctl paths kraken         # write state/neo4j_paths.json (attack paths, hubs)
```
Neo4j Browser: `http://127.0.0.1:7474` (user `neo4j`, password from `.env`).

## hubctl
```
hubctl up | down                 # Neo4j container lifecycle
hubctl all <target>              # sync every backend (obsidian, app, hackmap, neo4j) + resync
hubctl sync <target>             # obsidian + lead graph + app + hackmap
hubctl serve <target> [port]     # serve the graph app
hubctl export <target>           # hackmap workspace
hubctl ingest <target>           # push leads into Neo4j
hubctl paths <target>            # attack-path / hub / bridge queries -> json
hubctl gate <target>             # vault guard (stale check)
```
`<target>` is a campaign under `~/recon/<target>` with a vault, e.g. `kraken`.

## Guarantees
- **Synchronized:** `hub_all.py` runs all backends in one pass; the handoff of every
  skill and the 5-round loop call it, so no backend drifts.
- **Provenance:** every lead node keeps its source row and owner skill.
- **Idempotent:** rebuild is safe; graph files are overwritten, notes are stable.
- **Read-only views:** the pack never mutates the target; the operator files.

## Layout
```
apps/aiyzen-hub/
  hubctl              CLI entry (wraps ../scripts/*)
  docker-compose.yml  Neo4j 5 + APOC
  install.sh          deps + stack up + health
  Makefile            make up|down|sync|serve|paths
  .env.example        NEO4J_PASSWORD
  pack.json           pack metadata (engine registration)
  tests/smoke.sh      smoke test
```
Core logic lives in the engine at `scripts/hub_all.py`, `hub_leads.py`,
`hub_graph_app.py`, `hackmap_export.py`, `neo4j_ingest.py`, `neo4j_paths.py`,
`leads_mapper.py`, `ai_mapper.py`.

## Viewing the hub (UX)
Three synchronized views of the same lead set, from a live 3D node field to plain notes:
- **3D connecting-node graph** (closest to hexbrain): `aiyzen-hub serve <t>` → `http://127.0.0.1:8788/lead_hub_3d.html`.
  Glowing nodes colored by kind, animated links, drag/zoom/orbit, hover name, click-to-focus, kind filters, search.
- **2D filterable graph**: `lead_hub.html` (same data, denser, owner/cluster filters).
- **Landing**: `index.html` links 3D, 2D, Neo4j and HackMap.
- **Obsidian** (note mirror): open the vault → `Work Hub` → `Leads Hub` → a lead note; graph view as in Obsidian.
- **Neo4j Browser** (`:7474`, Cypher attack paths) and **HackMap** (`:5000`, import `hackmap_workspace.json`).
Every view is fed by the same `state/leads.jsonl`; none is hand-edited.

## Dual-model mapping
`ai_mapper.py` runs one model, twice (two providers) → `leads_mapper.py --merge A B`
→ consensus + conflict leads. See `docs/MAPPING.md`.

## License
MIT. Neo4j, HackMap, Cytoscape keep their own licenses.
