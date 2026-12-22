---
name: hub-lead-nodes
part: recon
description: "The hub/leads engine that runs every 5 test rounds and is called at every skill handoff. Aggregates every lead from every source (subagent/worker logs, recon assets, rank, triggers, specs, tech/favicon clusters, app urls/deeplinks, tests, findings, audit followups, vault-graph gaps, frontier) into one state/leads.jsonl and the Targets/<t>/Leads Hub note, audits the graph for missing links (with what-did-imiss), and launches chase subagents on as many free models as possible - one lead per worker. Keeps no lead only in chat."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

**AIYZEN-HUB** is the product name for this whole stack (notes + mapper + grapher + Obsidian + hub app + HackMap + Neo4j). The `aiyzen-hub` CLI and `apps/aiyzen-hub` are its parts.


# hub-lead-nodes: one leads hub, then chase it with workers

## MISSION
Every worker, every recon skill, every graph and every note produces leads. This
skill collects them in one place, proves nothing is missing from the graph, and
then spends the compute: a swarm of free-model subagents, one lead each, chasing
until the lead is confirmed, escalated, chained or closed. It is the loop that
turns scattered output into a chase.

## WHEN TO USE
- Automatically every 5 test rounds (the `hub-lead-nodes` loop in the vault-autosync plugin).
- At every skill handoff (item 2 of `
## IRON RULES
1. One leads hub, one source of truth: `state/leads.jsonl` + `Targets/<t>/Leads Hub.md`. No lead only in chat.
2. Read before launch: subagent/worker logs, `state/recon/*`, `audit/followups.jsonl`, vault-gaps, findings, tests, app urls, specs. A lead is missed only if it was never written.
3. Audit the graph before chasing: `vault_graph.py --check` + `what-did-imiss` find missing links and unowned nodes.
4. One worker per lead, as many as free models allow; parallel, not serial.
5. A lead that cannot be chased is recorded as `parked` with the exact blocker.
6. Weak leads go to `escalation-on-landing` before they are written off.

## DEPTH CONTRACT
- **L1** collect leads -> **L2** dedupe + score -> **L3** graph audit (missing links) -> **L4** launch chase workers -> **L5** merge worker results back into leads -> **L6** re-score, repeat next cycle.
- Exhaustion: every lead is confirmed/escalated/chained/parked with a reason; graph gaps routed; two cycles add no new lead.

## IDEMPOTENT FEED (hard)
Every feed is idempotent so repeated runs never duplicate nodes:
- SiYuan: reuse the target notebook by name, remove stale docs, rebuild; never a second notebook.
- Trilium: reuse the `Leads <t>` parent book, delete its children, rebuild; never a second parent.
- Obsidian: per-file overwrite of the same paths; stable filenames.
- Neo4j: MERGE on stable ids, never CREATE.
A feed that adds a duplicate notebook/book/doc set each run is a defect. Same for HackMap/hub app (overwrite files).

## FULL-DIRECTORY PARITY (hard)
Every skill and the hub have FULL read access to the whole campaign directory -
`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence - never a slice.
The hub feeds the FULL lead directory to EVERY note-taker and graph as PER-NOTE nodes so
each can build its own nodes and interconnect: Obsidian per-file, SiYuan per-doc, Trilium
per-note + `~owner`/`~target` relations, Neo4j ingest + paths, hub app, HackMap. Bounded by
`--maxleads` only for speed, never to a partial class. A note-taker that receives one digest
file instead of the directory is a defect.

## PIPELINE
```bash
T="${TARGET:-kraken}"; S="${AIYZEN_ROOT:-$HOME/arsenal-skills}/scripts"
# 1 aggregate leads AND sync every hub backend (obsidian + hub app + hackmap + neo4j)
python3 "$S"/asset_graph.py --target "$T"
python3 "$S"/hub_all.py --target "$T"
# 2 graph audit + missing links
python3 "$S"/vault_graph.py --vault "$HOME/$T/03_vaults/${T}_obsidian_vault" --check || true
# 3 digest + top leads
jq -r '.top[:40][]|"\(.priority)\t\(.kind)\t\(.value)\t\(.owner)"' "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/hub_digest.json" 2>/dev/null
```

## CHASE SWARM (free models, one lead per worker)
Launch subagents in parallel, each with ONE lead (`value`) and its `owner` skill.
Use free models in this order, spreading leads across them; on 429 move to the next:
`tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`,
`openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`,
`opencode-ai/big-pickle`,
`crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`,
`crowllm/k2-horizon-375b-a23b-uncensored:free`,
`crowllm/gemma-4-31b-uncensored:free`,
`runcomputer/subq-savant-1.4-free` (long-context leads).
Each worker: read the owner skill, chase the single lead to a typed result
(`confirmed|escalated|chained|parked`), append its row to `state/tests/<owner>/results.jsonl`,
then hand its result to `hub_leads.py` on the next cycle. `total-kill` owns any
`c1-surface` lead; `escalation-on-landing` owns every weak `finding`.

## GRAPH MAPPING (dual model, 2 opinions, our own hub app)
Mapping leads to graph nodes is AI work done TWICE by two different models so one
model's blind spot is caught. `hub_leads.py` already writes the structural graph
(`lead -> owner`, `lead -> asset(host)`, `lead -> target`) plus louvain clusters,
GraphML and an optional pyvis HTML. `hub_graph_app.py` turns that into an
Obsidian-like, browser-based HUB (Cytoscape: kind/owner/cluster filters, search,
click-to-inspect) that we own. The dual model adds the CLASSIFICATION opinion and
turns disagreement into conflict leads.

**Two mappers, two providers (A and B), same JSON schema** - run one per provider:
```bash
S="$AIYZEN_ROOT/scripts"; T=kraken
# A (tokenrouter) and B (crowllm) - two independent opinions
python3 "$S"/ai_mapper.py --target "$T" --out state/lead_map_A.json   # default tokenrouter deepseek-free
python3 "$S"/ai_mapper.py --provider crowllm --model nemotron-3-ultra-550b-a55b-uncensored:free --target "$T" --out state/lead_map_B.json
# merge: agreement -> consensus, disagreement -> conflict leads for a third opinion
python3 "$S"/leads_mapper.py --target "$T" --merge state/lead_map_A.json state/lead_map_B.json
python3 "$S"/hub_leads.py --target "$T" --force --graph        # rebuild graph + pyvis HTML
python3 "$S"/hub_graph_app.py --target "$T"                    # build lead_hub.html (our hub app)
```
Schema each mapper returns: `{"map":[{"id","node_type","owner","edges":[{"rel","to"}],"confidence"}]}`;
node_type in asset|host|endpoint|api|app|cloud|auth-surface|data-class|finding|root-cause|chain|identity;
rel in on_asset|owned_by|in_target|same_root_cause|chain_with; owner a real skill.

**No agent available:** the two providers above can instead be two `mapper` subagents
(one per free model) writing the same two files. **Fully local:** `ollama` is optional; the default mapper is the free TokenRouter DeepSeek model (key read from config).
`leads_mapper.py --heuristic` is the zero-model baseline.

**Graph tooling:** `networkx` (paths/analysis), `community`/louvain (clusters),
`graphviz`/`dot` (render lead_graph.graphml), `pyvis` (lead_graph.html),
`cytoscape`/`sigma`/`graphology`/`vis-network` (the hub app), `kuzu` (embedded graph
DB for Cypher path queries), Obsidian vault graph (note mirror). Serve the app:
`python3 "$S"/hub_graph_app.py --target "$T" --serve` -> http://127.0.0.1:8788/lead_hub.html.

Follow-ups: every `map-conflict` lead goes to a THIRD model or `what-did-imiss`; a
consensus `chain_with` edge to `chain-hunt`; a consensus `same_root_cause` edge merges
findings under one root cause. The hub app is read-only; the vault stays the mirror.

## EDGE / LABEL CASE
- Two leads that share a value are one lead (dedupe by kind+value).
- A `graph-gap` lead (missing link in the vault) goes to `what-did-imiss`.
- A `followup` lead goes to its recorded `owner`.
- A `c1-surface` lead is chased by `total-kill`, not by a class hunter.

## OUTPUT
```
state/leads.jsonl        one row per deduped lead
state/hub_digest.json    counts by kind/owner + top leads
state/rounds.json        round counter (loop trigger)
<Targets/<t>/Leads Hub.md  readable hub linked to Work Hub + Overview
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| aggregate + score leads | this skill (hub_leads.py) |
| graph gaps / what was missed | `what-did-imiss` |
| make a weak lead strong | `escalation-on-landing` |
| a C1 path from a surface | `total-kill` |
| chain two leads | `chain-hunt` |
| per-lead class test | the `hunt-*` for that lead's class |
| provenance node for a lead | `obsidian-memory` |

**Planner output:** `state/recon/hub-lead-nodes/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## INPUTS
| Source | Take | Why |
|---|---|---|
| worker/subagent logs | what each worker found | leads live there |
| `state/recon/assets.jsonl` + `rank.tsv` | surfaces + C1 score | priority |
| `state/recon/triggers.jsonl` + `state/frontier.jsonl` | new/untested surface | re-entry |
| `urls/specs.txt` + `state/specs/gaps.md` | API leads + gaps | owner api-spec-recon |
| `state/tech.txt` + `favicon_dupes.txt` + `panels.jsonl` | stack + clusters | owner visual-tech-recon |
| `state/apps/*/urls.txt` + deeplinks | mobile surface | owner url-js-harvest / hunt-oauth |
| `state/findings.jsonl` + `audit/followups.jsonl` | findings + followups | escalation / owners |
| `vault-gaps.tsv` | graph missing links | what-did-imiss |
| Burp proxy history | in-scope captured URLs | `scripts/burp_sync.py` (evidence layer) |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | lead with no owner | assign `campaign-autopilot`, do not drop |
| B | graph gap (dangling/orphan) | route to `what-did-imiss` |
| C | a C1 surface unowned | `total-kill` owns it |
| D | worker returned parked | record blocker, retry next cycle with a new angle |
| E | two cycles add no new lead | surface is exhausted; say so with evidence |
| F | 5 rounds elapsed | auto-rebuild hub + relaunch swarm |
| G | `map-conflict` lead (two mappers disagree) | third model or `what-did-imiss` |
| H | consensus `same_root_cause` edge | merge findings under one root cause |
| I | consensus `chain_with` edge | hand to `chain-hunt` |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `what-did-imiss` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
