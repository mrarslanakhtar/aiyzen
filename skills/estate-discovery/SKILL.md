---
name: estate-discovery
part: recon
description: "Step 0 of every campaign: turn the scope file into the full target estate before any other skill runs. Parses the scope contract, builds the company graph (aliases, subsidiaries, acquisitions, parent companies, brands, legal entities), expands ASNs and IP ranges, does wildcard algebra per namespace, and unions every asset source (CT, aggregators, archives, JS, packages, app stores) into one ranked corpus. No scope hard caps: an out-of-scope label is an expansion trigger, not a stop. Feeds asset-harvest, host-coverage and url-js-harvest, and writes state/estate.json."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# estate-discovery: know the target before you touch it

## MISSION
Convert `state/scope.json` plus every on-disk clue into the complete target estate: companies, brands, domains, wildcards, ASNs, IPs, apps and packages. Every later skill tests against this corpus, so a missing asset here is a missing finding forever. The operator owns scope judgment; this skill never drops an asset because a file calls it out of scope.

## WHEN TO USE
- First skill of any campaign, before asset-harvest, host-coverage, url-js-harvest or any hunt.
- Whenever scope changes, a new affiliate is proven, or a new product name appears in JS, OIDC scopes, mail records or certificates.
- When a corpus feels thin: a root with zero hosts, an ASN with no PTR, a brand with no domain.

## IRON RULES
1. **Everything associated is in scope.** Wildcards, aliases, subsidiaries, acquisitions, parents, ASNs, IPs, customer-facing and shared infrastructure all enter the bucket. An out-of-scope label triggers expansion and is recorded with its reason.
2. **Association needs proof, not assumption.** Record the proof (cert SAN, mail record, footer, WHOIS registrant, shared origin, same favicon, same tracking id, registry entry) next to every asset. Unproven is `pending-proof`, never dropped.
3. **No data possession.** Map interfaces and keys existence; if real user data is touched, one record plus a count, redacted, then stop.
4. **Every source records its yield, including zeros.** A source that returned nothing is a row, not silence.
5. **Disk first.** Every response, list and certificate lands in `raw/` before it is summarized.
6. **Bounded requests.** One request per second per host. No DoS, no destructive action. Aggression is in breadth and depth, not in flooding.
7. **Deterministic output.** `state/estate.json` is generated, never hand-edited, so the next round can diff it.

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| E0 scope parse | read scope.md/scope.json; classify each token: domain, wildcard, apex, CIDR, IP, path, regex, app, package | every token has a row and a kind |
| E1 company graph | legal entity, brands, aliases, parents, subsidiaries, acquisitions; registry + web + package + app-store OSINT | each company node has domains or an explicit zero |
| E2 network | ASN per IP, CIDR per ASN, PTR sweep, reverse-IP, vhost candidates | each IP has an ASN or a recorded gap; each ASN has its ranges |
| E3 namespaces | wildcard algebra per namespace (2 random labels), CT recursion, permutations, brute on a small list | wildcard yes/no per namespace; every name is real or artifact |
| E4 asset union | merge CT, aggregators, archives, JS-derived hosts, mail, packages, apps | one deduped corpus with source per row |
| E5 classify | live/dead/parked/takeover-candidate, tech, auth surface, owner skill, closure condition | ledger rows for everything |
| E6 emit | estate.json, ledger.tsv, gaps.tsv, leads.jsonl, hub feed | downstream skills have a target list |

## PROTOCOL
```bash
T="${AIYZEN_TARGET:-$(basename "$PWD")}"; C="${AIYZEN_CAMPAIGN:-$PWD}"
M="$HOME/.aiyzen/scripts"

# E0: deterministic estate map from scope + everything on disk
python3 "$C/01_working/loop/estate_map.py" --campaign "$C"

# E0b: resilient multi-source harvest (cache + fallback + retry queue):
# a source outage returns its last good answer instead of nothing.
python3 "$C/01_working/loop/source_fetch.py" --campaign "$C" harvest --domain example.com --out osint/harvest
python3 "$C/01_working/loop/source_fetch.py" --campaign "$C" reverse --ip 203.0.113.99 --out osint/revip
python3 "$C/01_working/loop/source_fetch.py" --campaign "$C" health

# E1: company graph sources (record each yield in raw/sources.tsv)
whois example.com; curl -s "https://rdap.org/domain/example.com"
curl -s "https://api.certspotter.com/v1/issuances?domain=example.com&include_subdomains=true&expand=dns_names"
subfinder -d example.com -all -silent
theHarvester -d example.com -b all -l 300

# E2: ASN -> CIDR -> PTR (only ranges that belong to or directly serve the target)
asnmap -ip 203.0.113.99 -silent
echo 203.0.113.99/24 | mapcidr -silent | dnsx -ptr -resp-only -silent

# E3: wildcard algebra (two random labels per namespace)
for ns in example.com example.net example.edu example.io; do
  for r in $(head -c6 /dev/urandom | base32); do dig +short "$r.$ns" A | head -1; done | sed "s/^/$ns wildcard: /"
done
dnsgen urls/subs_all.txt | alterx -silent -d example.com | puredns resolve - -r /usr/share/seclists/Miscellaneous/dns-resolvers.txt -q

# E4: archives + JS + packages
waymore -i example.com -mode U -oU urls/waymore.txt
gau example.com --threads 1 >> urls/archive.txt
cat urls/archive.txt | unfurl domains | anew urls/hosts_from_archive.txt
getJS --url https://web.example.com --complete | jsluice urls -

# E5: resolve + fingerprint
cat urls/subs_all.txt | dnsx -a -resp -silent | httpx -silent -title -tech-detect -status-code -json -o state/httpx.jsonl
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| scope | scope.md, state/scope.json, program page | the seed set and its rules |
| registry | WHOIS/RDAP, Firmenbuch/northdata, VIES | legal entity, parents, subsidiaries |
| CT | crt.sh, CertSpotter, TLS SAN | names nobody links |
| DNS | A/AAAA/CNAME/MX/TXT/NS/SRV/PTR | the real infrastructure |
| ASN | asnmap, whois, BGP data | netblocks the company owns
| archives | wayback, OTX, urlscan, waymore, gau | legacy and deleted assets |
| JS | getJS, jsluice, subjs | internal hosts and API bases |
| packages/apps | npm, PyPI, GitHub, Play, App Store, APK/IPA | client and SDK surface |
| mail | MX, SPF, DMARC, autoconfig | the mail estate and its tenants |
| disk | state/estate.json, urls/, recon/, previous reports | what is already known |

## OUTPUT
```text
state/estate.json            companies, domains, wildcards, IPs, ASNs, apps, gaps
urls/subs_all.txt            deduped names
urls/hosts_from_js.txt       hosts only JS revealed
state/httpx.jsonl            live fingerprint
recon/ledger.tsv             one row per asset (source, tool, state, owner, closure)
recon/gaps.tsv               every asset without a test row
state/tests/estate-discovery/{report.md,report.json,raw/,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | scope token with no estate row | create the row before anything else |
| B | company node with no domain | record an explicit zero and the source that failed |
| C | IP with no ASN | run asnmap/whois, else record the gap |
| D | wildcard unknown | two random-label probes per namespace, always |
| E | a source returned zero | write the zero row; never assume absence |
| F | asset without proof of association | mark pending-proof, keep it, ask osint-footprint |
| G | host with no test row after one round | escalate to what-did-imiss |

## ROUTING AND BOUNDARY
**This skill owns:** the target estate inventory and its provenance.
**It does not:** test vulnerabilities, decide scope, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| deeper name discovery | `asset-harvest` |
| resolve/vhost/wildcard detail | `host-coverage` |
| archived and legacy assets | `historical-sweep` |
| JS-derived endpoints | `url-js-harvest`, `js-endpoint-mining` |
| company identity | `osint-footprint` |
| ownership questions | `recon-scope-triage`, `scope-policy` |
| a spec for an API found here | `api-recon`, `api-spec-recon` |
| mobile/desktop apps | `mobile-recon`, `recon-binary-apps` |

**Planner output:** `state/recon/estate-discovery/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## AGGRESSION HOOK
A corpus that did not grow is a claim that needs proof: name every source, every zero and every unproven association. If a root has zero hosts, the work is not done; find the record that proves it is empty or find the hosts.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-21): tracking-id pivots (backlog C4)

Analytics and error-SDK ids are the company's fingerprints: one id on two brands proves one operator behind both.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/tracking_ids.py" --campaign "$C"
# -> state/tracking_ids.tsv     host, id_type, id, source(live|js)
# -> state/tracking_groups.json id_type:id -> hosts
# -> state/tracking_dorks.md    Google + GitHub code-search URL per id
```

Rules:
- A shared id (GA/GTM/pixel/Hotjar/Segment/Sentry/HubSpot/Mixpanel/Amplitude/Intercom/PostHog) across two brands is a proven association: add both roots to the estate graph with that proof.
- Id classes are case-sensitive; matching "gtm-script" as a GTM id is a false positive.
- A Sentry DSN also names the ingest host: record it as an asset.
- The dork URLs are for the operator or for a later search-capable run; never paste an id as a "secret".


## AYZEN EXPANSION (2026-12-21): cookie scope pivots (backlog C5)

A `Set-Cookie` with `Domain=.sibling.example` is the app itself naming a sibling; a distinctive cookie name across two roots is one login system.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/cookie_scope.py" --campaign "$C" --paths /,/login
# -> state/cookie_scope.tsv   host, cookie, domain_attr, path_attr, flags
# -> state/cookie_pivots.json domain_attr -> hosts, cookie names shared across domains
```

Rules:
- Every `Domain=` attribute that names a host outside the current root is an estate candidate with proof: record it before testing.
- A host-only cookie (`Domain` absent) is normal; the absence of shared domains is a real negative, write it down.
- `Secure`/`HttpOnly`/`SameSite` flags feed session analysis, not scope.
- Never send a cookie you did not receive; no credential use here.


## Executor (2026-12-21): `01_working/loop/saas_surface.py` (backlog C20)

A company rents the same SaaS twice: status page, support desk, wiki, docs workspace. Each tenant is its own attack surface.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/saas_surface.py" --campaign "$C" --brands 20
# -> state/saas_surface.tsv   brand, provider, url, status, exists, evidence
```

Providers: zendesk, statuspage, atlassian, freshdesk, servicenow, postman (host pattern + body marker).

Rules:
- **A control brand decides**: if a random brand answers with the same status and title, the provider's page is generic and the row is `none`. Without the control this tool reported 60 false tenants.
- A tenant is only recorded when it differs from the control AND carries the provider marker.
- No login, no credential use, GET only, 1 request/second per host.
- Measured 2026-12-21: 120 probes, controls generic for zendesk/postman/atlassian/statuspage, 3 statuspage rows left (lefty.statuspage.io active, example-spy inactive, one bogus "com").


## Executor (2026-12-21): `01_working/loop/ns_mx_neighbors.py` (backlog C34)

Domains sharing a nameserver pair or a mail exchanger are one operational family.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/ns_mx_neighbors.py" --campaign "$C"
# -> state/ns_mx.tsv           domain, kind(NS|MX|SPF|MX_PTR), value
# -> state/ns_mx_groups.json   shared_ns / shared_mx groups
```

Rules:
- A shared MX host is a mail-estate edge: record it, then check the tenants with `hunt-tls-network`.
- A shared NS pair can be a hosting provider (Cloudflare, IONOS) - label it provider vs operator before calling it an association.
- The grouping covers the known estate plus resolved mail hosts; a true reverse-NS database is not available here (recorded gap).
- Measured 2026-12-21: 26 domains, 3 shared NS groups, 2 shared MX hosts (careandeducation/example-health and example-dw/example-app/example-io both mail through mail.example.io).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
