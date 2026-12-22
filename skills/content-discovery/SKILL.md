---
name: content-discovery
part: recon
description: "Find the files nobody links: directories, backups, config and source leftovers, admin panels and virtual hosts on every live host, with a calibrated 404 baseline so a soft-404 or SPA catch-all never counts as a hit. Bounded wordlists, per-host rate, method-aware. Use after host-coverage has a live list and before api-recon, and whenever a host looks empty."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# content-discovery: the surface nobody links

## MISSION
Turn an empty-looking host into a list of real paths and vhosts: hidden panels, backups, source/config leftovers, dev files. Every hit is proven against a calibrated baseline, never just a 200.

## WHEN TO USE
- `host-coverage` produced live hosts.
- A host returns only a shell or 404 on `/`.
- Before api-recon, so the API roots come from evidence.

## IRON RULES
1. **Baseline first.** Measure three random non-existent paths per host (status, size, body hash, title). A response matching the baseline is not a hit.
2. **Bounded.** Small, curated wordlists per host; one request per second per host; concurrency <= 2. No DoS.
3. **Method-aware.** A 403/405/301 is surface; record the method and try GET/HEAD/OPTIONS once.
4. **Evidence per hit.** Status, length, content-type, first 200 bytes, and the baseline it was compared to.
5. **No destructive requests.** GET/HEAD/OPTIONS only during recon; no PUT/DELETE.
6. **Disk first.** Every response body of interest lands in `raw/`.

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| C1 baseline | 3 random paths per host | baseline table |
| C2 quick list | ~60 curated paths (env, git, backups, panels, api roots, docs) | hits vs baseline |
| C3 deep | per-host wordlist by tech (WordPress, Nextcloud, Laravel, Express, Portainer...) | ranked paths |
| C4 vhost | Host-header sweep on the same IP | vhost map |
| C5 methods | OPTIONS/HEAD on every hit | allowed methods |
| C6 feed | leads + estate update | nothing only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/state/tests/content-discovery"; mkdir -p "$O/raw"
while read -r h; do
  base="https://$h"
  ctl=$(curl -sS -m 10 "$base/$(head -c8 /dev/urandom | base32 | tr -d '=' | tr 'A-Z' 'a-z')" -o /dev/null -w '%{http_code}:%{size_download}')
  echo -e "$h\t$ctl" >> "$O/baseline.tsv"
  for w in well-known/security.txt robots.txt sitemap.xml .env .git/HEAD .svn/entries config.json package.json Dockerfile docker-compose.yml actuator/env actuators/env metrics debug health status api api/v1 v1 v2 graphql swagger.json openapi.json api-docs docs admin dashboard login upload files backup.zip backup.sql db.sqlite .DS_Store phpinfo.php server-status; do
    r=$(curl -sS -m 10 -o "$O/raw/${h}__${w//\//_}" -w '%{http_code}:%{size_download}:%{content_type}' "$base/$w")
    case "$r" in "$ctl"|"404:"*|"000:"*) ;; *) printf '%s\t%s\t%s\n' "$h" "$w" "$r" >> "$O/hits.tsv" ;; esac
    sleep 1
  done
done < "$C/state/live.txt"
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| state/live.txt | hosts | the sweep |
| state/tech.txt | stack | which wordlist |
| recon/ledger.tsv | already found | no duplicates |
| state/scope.json | boundary | only the target's hosts |
| hunts from prior rounds | known paths | skip or deepen |

## OUTPUT
```text
state/tests/content-discovery/baseline.tsv   host, control signature
state/tests/content-discovery/hits.tsv       host, path, status:size:type
state/tests/content-discovery/methods.tsv    allowed methods per hit
state/tests/content-discovery/raw/           every interesting response
state/tests/content-discovery/{report.md,report.json,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | baseline missing | do not test |
| B | hit equals baseline | discard |
| C | 403/405 on a path | record as surface, try OPTIONS |
| D | WAF blocks everything | record, back off, do not evade |
| E | host has no hits | record the sweep and the wordlist used (a zero is data) |

## ROUTING AND BOUNDARY
**Owns:** hidden path and vhost discovery with an honest baseline.
**Does not:** exploit, brute force, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| more hosts | `asset-harvest`, `host-coverage` |
| API roots found | `api-recon`, `api-spec-recon` |
| JS-driven paths | `url-js-harvest`, `js-endpoint-mining` |
| a real exposure | `info-disclosure`, `recon-secrets-config` |

**Planner output:** `state/recon/content-discovery/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- API roots -> `api-recon`. Exposures -> `info-disclosure`. New vhosts -> `host-coverage`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `api-recon` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
