---
name: visual-tech-recon
part: recon
description: "Fingerprint the surface visually and by stack: httpx tech-detect + whatweb stack, gowitness/aquatone screenshots clustered into app families, favicon-hash + Shodan/Censys origin pivot, and login/admin/wall detection. Turns a flat host list into tech-tagged, screenshot-clustered, origin-revealed assets and routes each stack to the right hunt-* skill. Use after asset-harvest, before deep testing."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# visual-tech-recon: know what you are looking at

## MISSION
A host list is not a map. Tag every live host with its stack, cluster look-alike
apps by screenshot, reveal the origin IP behind the CDN by favicon, and flag the
admin panels, login walls, default installs and error pages. The stack decides
which `hunt-*` runs; the screenshot decides which hosts are the same app; the
origin decides where to test.

## WHY IT MATTERS
Without a stack tag, recon routes blind: a Laravel host and a Next.js host need
different skills. Without screenshot clustering, forty hosts look like forty
targets when they are one app behind a proxy. Without the origin, every test hits
the CDN edge, not the app. Favicon hashing is the cheapest origin finder.

## TOOL MAP
| Tool | Command | Role |
|---|---|---|
| httpx | `httpx -l hosts -td -json` | tech + status + title |
| whatweb | `whatweb -i hosts --log-json out.json` | deep stack |
| gowitness | `gowitness scan file -f hosts --screenshot-path screens` | screenshots |
| aquatone | `cat hosts | aquatone -out out/` | screenshot report |
| favicon | sha256 of `/favicon.ico` | origin pivot |
| shodan | `shodan search http.favicon.hash:<h>` | siblings/origin |
| censys | `censys search 'services.http.response.favicons.hash:<h>'` | siblings/origin |
| cdncheck | `cdncheck -i hosts` | edge vs origin |
| imagehash | pHash clustering of screenshots | app families |

## PIPELINE
```bash
D=$1; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/state" "$O/screens"
# 1 tech + status + title
httpx -l "$O/hosts.txt" -td -title -sc -json -o "$O/state/httpx.jsonl" 2>/dev/null
whatweb -i "$O/hosts.txt" --log-json "$O/state/whatweb.json" 2>/dev/null
# 2 screenshots
gowitness scan file -f "$O/hosts.txt" --screenshot-path "$O/screens" 2>/dev/null || \
  (cat "$O/hosts.txt" | aquatone -out "$O/aquatone" 2>/dev/null)
# 3 favicon hash + origin pivot
while read -r h; do
  hh=$(curl -sk -m 5 "https://$h/favicon.ico" | sha256sum | cut -d' ' -f1)
  [ -n "$hh" ] && printf '%s\t%s\n' "$h" "$hh" >> "$O/state/favicon.tsv"
done < "$O/hosts.txt"
sort -u "$O/state/favicon.tsv" | awk -F'\t' '{print $2}' | sort | uniq -d > "$O/state/favicon_dupes.txt"  # same app, many hosts
# 4 stack-focused lead tables
jq -r 'select(.tech)|"\(.host)\t\(.tech|join(","))"' "$O/state/httpx.jsonl" 2>/dev/null > "$O/state/tech.tsv"
grep -iE 'admin|login|signin|dashboard|console|wp-admin|phpmyadmin' "$O/state/httpx.jsonl" > "$O/state/panels.jsonl" 2>/dev/null
```

## STACK -> SKILL ROUTER (what the tag decides)
| Stack signal | Load |
|---|---|
| laravel, /storage/, XSRF cookie | `hunt-laravel` |
| next.js, /_next/, RSC | `hunt-nextjs` |
| nest.js, @nestjs | `hunt-nestjs` |
| node/express/fastify | `hunt-nodejs` |
| spring, /actuator, Whitelabel | `hunt-springboot` |
| ASP.NET, ViewState, .aspx | `hunt-aspnet` |
| GraphQL /graphql | `hunt-graphql`, `hunt-fintech-graphql` |
| firebase, *.firebaseio | `hunt-firebase` |
| supabase | `hunt-supabase` |
| k8s, docker, /metrics | `hunt-k8s`, `hunt-metrics-exposure` |
| IIS/Exchange/SharePoint | `hunt-ntlm-info`, `hunt-sharepoint` |

## EMIT
- `state/tech.txt` (`host<TAB>tech`) -> host->tech edges in `asset_graph.py`.
- `state/httpx.jsonl` -> contract rows + rank.
- favicon-origin pairs -> `asset-harvest` (new host/IP), `hunt-cloud-misconfig`.
- Run `asset_graph.py` then `skill_sync.py`.

## OUTPUT
```
state/httpx.jsonl     host, status, title, tech
state/whatweb.json    deep stack
state/tech.txt        host<TAB>tech (edge feed)
state/favicon.tsv     host<TAB>favicon-sha256
state/favicon_dupes.txt  same app across hosts
state/panels.jsonl    admin/login/console candidates
screens/              gowitness/aquatone screenshots
```

## IRON RULES
1. Every live host gets a tech tag and a screenshot; an untagged host is untriaged.
2. Favicon hash is the origin pivot; identical hash means the same app across hosts.
3. The stack decides the `hunt-*`; never route a host blind.
4. CDN edge is routing; prefer the origin for testing.
5. A screenshot cluster is one app, not N targets; test the app, not each alias.

## DEPTH CONTRACT
- **L1** host -> **L2** tech tag -> **L3** screenshot cluster -> **L4** favicon/origin -> **L5** stack->skill route -> **L6** finding.
- Exhaustion: every live host has httpx tech + a screenshot; favicon hashed for all; dedupe of same-app hosts done.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | host has no tech tag | re-run httpx -td / whatweb |
| B | favicon hash matches another host | same app; cluster and test once |
| C | origin IP differs from edge | promote origin to test queue |
| D | admin/login/console panel seen | route to the matching `hunt-*` |
| E | stack identified | route via the stack->skill table |

## INPUTS
| Source | Take | Why |
|---|---|---|
| `hosts.txt` / `state/live.txt` | live hosts | fingerprint target |
| httpx / whatweb | tech stack | route to hunt-* |
| screenshots | visual clusters | same-app dedupe |
| favicon hash | origin pivot | Shodan/Censys siblings |

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| hosts discovered from pivot | `asset-harvest` |
| endpoints on the stack host | `url-js-harvest`, `js-endpoint-mining` |
| class test for the stack | matching `hunt-*` (router table) |
| origin IP exploitation | `hunt-cloud-misconfig`, `cloud-pentest` |
| a C1 path from these assets | `total-kill` |

**Planner output:** `state/recon/visual-tech-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.


## AYZEN EXPANSION (2026-12-21): body-hash and header-order clustering (backlog C3)

Favicon says "maybe the same"; the normalized body says "the same app", and the header ORDER says "the same proxy/stack" even when the pages differ.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/app_cluster.py" --campaign "$C" --paths /
# -> state/app_clusters.tsv (host, path, status, title, body_sha, hdr_order_sha)
# -> state/app_families.json (multi-host body clusters and header stacks)
```

Rules:
- Two hosts with one body hash are one app family: a sibling host with a different certificate is an origin-sharing lead, not a coincidence.
- One header-order hash across brands means one front proxy: check which IPs and certs sit behind it.
- A singleton body and header is a unique app: spend the deep budget there first.
- The normaliser collapses nonces, CSRF tokens, timestamps, hex ids and digits, so the hash reflects structure, not time.
- 2 hosts in parallel, one request per host (doctrine).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
