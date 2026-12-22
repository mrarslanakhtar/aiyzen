---
name: historical-sweep
part: recon
description: "Historical and archived asset sweep across every related root, not just the main domain: aliases, parent company, subsidiaries, acquisitions and brand domains are all swept for archived subdomains, legacy endpoints, parameters and JavaScript. Enforces that osint-footprint, asset-harvest, recon-ledger, url-js-harvest and host-coverage have already produced the relation graph and live baseline, then feeds the hub, the planner and the Obsidian vault and emits leads with the owning next skill. Use for archived endpoint discovery, legacy API hunting, pre-acquisition surface mapping, or when the operator says historical sweep, archived endpoints, waymore, wayback or all related domains."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# historical-sweep

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION

Find what the live site no longer links to. Archived URLs, retired APIs and old subdomains are where legacy authentication and object checks are weakest, but only if the sweep covers **every related root**: the main domain, its aliases, the parent company, subsidiaries, acquisitions and brand domains.

A sweep of the main domain alone is a defect, not a result. This skill refuses it.

## WHEN TO USE

- The article's path: `subfinder` plus `waymore` plus `xnLinkFinder` to find a legacy API that the live app no longer advertises.
- Before a deep test round, to recover endpoints missing from the live crawl.
- A new acquisition, subsidiary, parent or brand is added to scope.
- The operator says historical sweep, archived endpoints, wayback, waymore, legacy API or all related domains.

## IRON RULES

1. **Relations first.** No relation graph, no sweep. `osint/relations.jsonl` must exist and contain every alias, parent, subsidiary, acquisition and brand root. Main-only is refused.
2. **Every root gets its own coverage equation.** Per domain: discovered = live + archived + JS + fuzzed, and each term is counted. A domain with one source is not swept.
3. **Archived is a claim, not a finding.** A historical URL is a candidate. It becomes a finding only after a live request, a control and a body diff.
4. **Timestamp and source every URL.** Wayback, Common Crawl, OTX, URLScan and VirusTotal are different witnesses; keep the source and the capture date.
5. **Legacy is the target.** Rank `/wt-api`, `/api/v1`, `/rest`, `/rpc`, `/graphql`, `/internal`, `admin`, `upload`, `publish`, `export` above modern static paths.
6. **One lead, one owner.** Every lead carries `next_skill`, `next_test` and `success`. A lead without an owner is a note, not a lead.
7. **Feed the three consumers.** The hub (`obsidian-memory`), the planner (`state/historical/leads.jsonl`) and the vault must receive the result in the same run.
8. **No filing.** The skill collects and routes; the operator files.

## PREREQUISITE GATE (hard, checked before any request)

The harness must have run these first. If a row is missing, stop and run the owner; do not sweep the main domain as a substitute.

| Artifact | Owner | Why |
|---|---|---|
| `osint/relations.jsonl` | `osint-footprint` | aliases, parent, subsidiaries, acquisitions, brand roots |
| `hosts.txt` | `asset-harvest` | the current in-scope host inventory |
| `recon/ledger.tsv` or `state/sources.tsv` | `recon-ledger` | source parity, so a gap is visible |
| `state/disposition.tsv` | `host-coverage` | every host already dispositioned |
| `urls/clean.txt` | `url-js-harvest` | the live URL baseline to diff against |
| `state/scope.json` | `scope-policy` | which related roots are allowed |

The relation graph is the key one. Schema, one JSON object per line:

```json
{"domain": "acme.com", "related_domain": "acme.co.uk", "relation": "alias|parent|subsidiary|acquisition|brand", "source": "crunchbase", "confidence": "observed|inferred", "evidence": "row or URL"}
```

## RELATION MODEL

| Relation | Question | Sources |
|---|---|---|
| alias | same company, another ccTLD or spelling | RDAP, certificate SANs, DNS, brand pages |
| parent | who owns the target | Wikipedia, SEC filings, Crunchbase, annual report |
| subsidiary | what the target owns | annual report, press releases, job posts, app stores |
| acquisition | old company and its domains | acquisition announcements, archived press pages, Crunchbase |
| brand | product or campaign domains | certificate SANs, GitHub orgs, marketing pages |
| shared infra | ASN, certificate, MX or analytics shared with a sibling | ASN/CIDR, CT, DNS, favicon hash |

A relation is `inferred` until a document or a certificate ties it to the target. `inferred` roots still get swept, but they are labelled.

## TOOL INVENTORY

The machine list is `skills/historical-sweep/tools.json` and is checked by `scripts/historical_sweep.py check-tools`.

| Tool | Role |
|---|---|
| `subfinder` | subdomains for every related root |
| `amass`, `assetfinder`, `chaos` | additional subdomain and org sources |
| `waymore` | archived URLs and response bodies (Wayback, Common Crawl, OTX, URLScan, VirusTotal) |
| `waybackurls`, `waybackpack`, `gau` | Wayback and multi-source URL recovery |
| `katana`, `gospider`, `getJS` | live crawl and JavaScript discovery |
| `jsfetch` | render JavaScript-bearing pages headlessly |
| `xnLinkFinder` | endpoints, parameters and paths from archived responses |
| `httpx`, `dnsx` | resolve and fingerprint historical hosts |
| `anew`, `unfurl`, `qsreplace`, `gf`, `ffuf` | dedupe, split, classify and fuzz |
| `urlscan` | URLScan search and result API (key) |
| `waymore` sources | AlienVault OTX, Common Crawl, VirusTotal, URLScan |
| `maigret`, `holehe` | identity footprint for related orgs |
| Caido | manual proxy replay (desktop; optional) |
| Proxy replay | Replay and mutate a captured request in the configured proxy (Caido CLI at `127.0.0.1:8081`) |

API-key sources are optional. Without `URLSCAN_API_KEY` or `VIRUSTOTAL_API_KEY`, the free sources (Wayback, Common Crawl, OTX) still run; record which sources were unavailable.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| H1 gate | verify relation graph, host inventory, ledger, disposition, live baseline, scope | every prerequisite present |
| H2 domains | list every alias, parent, subsidiary, acquisition and brand root | no main-only set |
| H3 collect | per root: subfinder, waymore, waybackurls, gau, then live crawl | per-root source counts |
| H4 normalize | dedupe, split, drop static, keep source and date | one clean URL set |
| H5 classify | rank legacy and object-bearing endpoints | `historical/legacy.tsv` |
| H6 leads | one row per lead with owner, test and success | `state/historical/leads.jsonl` |
| H7 feed | hub note, vault index, planner file, ledger rows | all three consumers updated |

## PROTOCOL

**H1 gate.**

```bash
python3 scripts/historical_sweep.py gate --dir "$TARGET"
```

**H2 related domains.**

```bash
python3 scripts/historical_sweep.py domains --dir "$TARGET"
```

**H3 plan the sweep.** The planner writes commands; it never executes them.

```bash
python3 scripts/historical_sweep.py plan --dir "$TARGET" --out "$TARGET/historical/plan.sh"
```

The plan runs, per related domain:

```bash
subfinder -d "$DOMAIN" -all -silent
waymore -i "$DOMAIN" -mode B -oU "historical/raw/$DOMAIN.urls.txt" -oR "historical/responses/$DOMAIN/"
waybackurls "$DOMAIN"
gau "$DOMAIN" --threads 5
```

Then against the live set:

```bash
httpx -l historical/subs.txt -silent -o historical/live.txt
katana -list historical/live.txt -jc -silent -o historical/live_urls.txt
xnLinkFinder -i historical/responses/ -o historical/links.txt
```

**H4 normalize.** Dedupe with `anew`, split with `unfurl`, drop static assets, keep the source column.

**H5 classify.** Rank legacy and object-bearing endpoints first: `/wt-api`, `/api/v1`, `/rest`, `/rpc`, `/graphql`, `/internal`, `admin`, `upload`, `publish`, `export`, and any parameter named `id`, `uid`, `rowId`, `tableId`, `portalId`, `account`, `tenant`, `org`.

**H6 leads.** Generate and write the planner file.

```bash
python3 scripts/historical_sweep.py leads --dir "$TARGET" --write
```

**H7 feed.**
- `obsidian-memory`: one `Analysis/Historical Sweep` note plus a `Leads/Historical Leads` index; every lead links the target and its evidence file.
- `plan_next.py`: reads `state/historical/leads.jsonl` and dispatches `next_skill`.
- `recon-ledger`: add the historical sources to the parity table.

## COVERAGE EQUATION

Per related root:

```text
names      = subfinder + amass + assetfinder + chaos + CT + DNS
urls       = wayback + common crawl + otx + urlscan + virustotal
live       = httpx over names
js         = katana + getJS + jsfetch
extracted  = xnLinkFinder + unfurl
```

A root is swept only when all five terms are counted, even when a term is zero. The zero is the finding.

## LEAD CLASSIFICATION

| Signal in the historical endpoint | Owner |
|---|---|
| object id, rowId, tableId, portalId, account, tenant | `hunt-idor` |
| url, redirect, next, callback, webhook | `hunt-ssrf`, `hunt-open-redirect` |
| upload, attach, import, export, file | `hunt-file-upload` |
| login, oauth, saml, sso, token, jwt | `hunt-auth-bypass`, `hunt-jwt-crypto` |
| admin, internal, debug, actuator, console | `hunt-api-misconfig`, `info-disclosure` |
| graphql, gql | `hunt-graphql` |
| old JS bundle or source map | `js-deobfuscation`, `js-endpoint-mining` |

Each lead row:

```json
{"id": "H0001", "endpoint": "https://host/wt-api/x?tableId=1", "class": "object access", "next_skill": "hunt-idor", "next_test": "replay anonymously and with two identities", "success": "a different object or a mutation", "priority": 0}
```

## OUTPUT

```text
$TARGET/historical/domains.txt          related roots with relation and confidence
$TARGET/historical/subs.txt             names from every root
$TARGET/historical/live.txt             resolved historical hosts
$TARGET/historical/raw/*.urls.txt       per-domain archived URLs
$TARGET/historical/responses/<domain>/  archived response bodies
$TARGET/historical/urls.raw.txt         union before dedupe
$TARGET/historical/urls.clean.txt       normalized, source-tagged
$TARGET/historical/links.txt            xnLinkFinder output
$TARGET/historical/legacy.tsv           ranked legacy/object endpoints
$TARGET/historical/sources.tsv          source, domain, count, date
$TARGET/historical/coverage.tsv         per-domain equation
$TARGET/state/historical/leads.jsonl    planner input
$TARGET/state/historical/sweep.json     counts, sources, gaps
```

## INPUTS

| Source | Take | Why |
|---|---|---|
| `osint/relations.jsonl` | every alias, parent, subsidiary, acquisition and brand root | the sweep boundary |
| `hosts.txt`, `state/known.txt` | current host inventory | dedupe and diff |
| `recon/ledger.tsv`, `state/sources.tsv` | source parity | prove a zero is real |
| `urls/clean.txt`, `urls/js.txt` | live baseline | diff live against archived |
| `state/disposition.tsv`, `state/gaps.tsv` | host state | no host is silently skipped |
| `state/scope.json` | allowed roots and exclusions | never sweep an unowned alias |
| `tools.json` | tool list and install command | missing tool is a named gap |

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | relation graph missing or main-only | refuse; run `osint-footprint` |
| B | asset or live baseline missing | refuse; run `asset-harvest`, `url-js-harvest` |
| C | a related root has no coverage row | stop; finish the root before leads |
| D | archived URL failed live replay | record dead, keep the source and date |
| E | a lead has no `next_skill` | drop it or assign the owner |
| F | a source key is missing | record unavailable; do not claim the source ran |
| G | the vault or planner file was not written | the run is incomplete |

## ROUTING AND BOUNDARY

**This skill owns:** the historical layer across all related roots, the archived URL corpus, the legacy ranking and the historical lead file.

**It does not:** confirm a finding, test authentication or file anything.

| If you need | Load |
|---|---|
| the relation graph is missing | `osint-footprint` |
| the live host inventory is stale | `asset-harvest` |
| source parity is unclear | `recon-ledger` |
| a host has no disposition | `host-coverage` |
| the live URL baseline is missing | `url-js-harvest` |
| an endpoint needs an object test | `hunt-idor` |
| an archived route needs an auth test | `hunt-auth-bypass` |
| a lead joins another finding | `chain-hunt` |
| a lead should become one path to an asset | `total-kill` |
| the graph must show the new leads | `obsidian-memory` |

**Planner output:** `state/historical/leads.jsonl`, one row per lead with `next_skill`, `next_test`, `success`, `priority`.

## HANDOFF

`obsidian-memory` writes `Targets/<target>/Analysis/Historical Sweep.md` and `Targets/<target>/Leads/Historical Leads.md`. `plan_next.py` dispatches the top lead by `priority`. `recon-ledger` records the historical sources. The campaign loop reads the lead file every round.
## FILING RULE (hard)

- The agent collects and routes. The operator files.
- Never submit, send or publish anything from the sweep.
- Stop at ready for operator review when a lead is confirmed by the owning hunt skill.

## WORLD-CLASS EXTENSION (marker)
For the deep pass (large estate, multiple roots, previous product generations) load
**`references/DEEP-SWEEP.md`** — the world-class extension (all archives: Wayback CDX,
CommonCrawl, urlscan, OTX, archive.today; parameter archaeology; tech-era diff; host
resurrection). Marker: the extension points back to THIS file.

Base pass is not done until every related root (parent, subsidiaries, acquisitions, brand TLDs)
is swept, not just the main domain. Add these before closing:
- **Archive breadth:** Wayback CDX + CommonCrawl + urlscan + OTX + archive.today (never Wayback alone).
- **Removed-param archaeology:** diff historical params vs live; old flags (`debug/test/admin/internal/v`) that still answer.
- **Tech-era diff:** group CDX by year; old API generation (`/v1`, `/legacy`, `/beta`) that still serves -> hunt-shadow-api.
- **Host resurrection:** archived subdomains now dangling -> subdomain-takeover; every recovered host -> asset-harvest.
- **Feed:** `aiyzen-hub feed` so historical leads land in the hub + vault.


## AYZEN EXPANSION (2026-12-18): archive sources fail too

Wayback CDX answers 000/503 in stretches, Common Crawl is often unreachable, OTX is 403. Use a ladder and record each rung:

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
waymore -i <root> -mode U -oU "$C/urls/waymore.txt"          # wayback + otx + urlscan, skips dead sources
gau <root> --threads 1 >> "$C/urls/gau.txt"                  # multiple archive providers
waybackpack <url> -d "$C/state/historical/waybackpack"       # archived versions of one page when CDX is up
curl -s "https://web.archive.org/cdx/search/cdx?url=<root>&matchType=domain&collapse=urlkey&limit=20000" >> "$C/urls/cdx.txt"
python3 "$C/01_working/loop/source_fetch.py" --campaign "$C" harvest --domain <root> --out osint/harvest   # CT fallback
```

Rules: a rung that returns zero is recorded with its HTTP status in `recon/sources.tsv`; never treat "archive down" as "nothing archived". Retry the failed rungs on the next pass (the source retry queue covers the API sources).


## AYZEN EXPANSION (2026-12-21): passive-DNS history diff (backlog C1)

The archive shows what was PUBLISHED; passive DNS shows what a name POINTED AT over time. A gone value is either an old CDN edge or a former origin IP - both are leads.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/source_fetch.py" --campaign "$C" dns-history --domain example.com --out osint/dns-history
# output: osint/dns-history/history.tsv  value, first_seen, last_seen, occurrences, state(current|GONE)
```

Rules:
- Source: mnemonic passive DNS (free) plus the live resolver. One bounded query; mnemonic rejects `limit` above 1000 with HTTP 412.
- A GONE hostname is a takeover candidate (owner `takeover-recon`); a GONE IP is an origin-history lead (owner `host-coverage`, verify with a Host-header request before claiming).
- A value that is current is not a lead; record it anyway so the next diff is honest.
- Never assume a GONE IP is still the target's: verify the vhost, or keep it as an unproven lead.


## Executor (2026-12-21): `01_working/loop/archive_robots.py` (backlog C13)

Today's robots hides what was once public; the archived copy still lists it.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/archive_robots.py" --campaign "$C" --roots 8 --max-snaps 3
# -> state/robots_history.tsv    host, snapshot_ts, source(archive|live), kind, path
# -> state/robots_new_paths.txt  paths only the archive knows
```

Rules:
- Wayback CDX first (`collapse=digest`), then a bounded number of unique snapshots plus the live copy.
- 1 request/second; never crawl the whole archive.
- An archive-only path is a candidate for `content-discovery`, not a finding.
- Parse `Disallow`, `Allow` and `Sitemap`; keep the snapshot timestamp on every row.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
