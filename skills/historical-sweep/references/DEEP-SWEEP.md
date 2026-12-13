# DEEP-SWEEP — world-class historical extension

**PARENT: `skills/historical-sweep/SKILL.md`** (marker — read the parent first; this file is the
deep extension). Load this when the parent's base pass is done, when the estate is large, or when
the target clearly had a previous product/API generation.

## WHY THIS EXISTS
Wayback alone is table stakes. World-class historical sweeps combine **many archives**, **many
roots** (parent/subsidiaries/acquisitions/brands), **parameter archaeology**, **tech-era diffs**,
and **JS history** — then feed every recovered surface into the hub so old auth/objects come back.

## ARCHIVE SOURCES (all of them)
| Source | Query | What it adds |
|---|---|---|
| Wayback CDX | `web.archive.org/cdx/search/cdx?url=*.ROOT/*&output=json&collapse=urlkey&fl=original,timestamp,statuscode,mimetype` | full URL history, status + mime (dead endpoints) |
| CommonCrawl | index API for crawl id, then fetch WARC paths | URLs Wayback missed |
| urlscan.io | `search/?q=domain:ROOT` | historical scans, DOM, requests, screenshots |
| OTX | passive_dns + url_list | host + URL history |
| archive.today | page snapshots | removed pages Wayback lacks |
| AlienVault / VT | url + domain history | hostnames, paths |
| waymore | `-mode U -i ROOT` | aggregator of above |
| gau | `--providers wayback,commoncrawl,otx,urlscan` | bulk URLs |
| Wayback screenshots | `web.archive.org/web/*/ROOT*` | UI-era evidence |

## RECURSION OVER ROOTS
1. Build relation graph (parent, subsidiaries, acquisitions, brand TLDs) from RDAP/WHOIS, cert SANs,
   Wikipedia/SEC, press. **Sweep every root**, and recurse into every host discovered per root.
2. For each root: CDX `*.root/*`, commoncrawl, urlscan, OTX, archive.today.
3. Every archived host re-enters asset-harvest pass 3; every archived URL re-enters url-js-harvest.

## PARAMETER ARCHAEOLOGY
- Extract every query param ever seen: `unfurl`/`qsreplace`, dedupe.
- Old params on new endpoints are the gold: `?debug=`, `?admin=`, `?test=`, `?internal=`, `?v=`, `?format=`.
- Diff historical param set vs live param set → **removed params** that still answer = hidden flags.

## TECH-ERA DIFF
- Group CDX by year; map mimetype/status; identify a **product generation** (v1 REST -> v2 GraphQL).
- Old generation paths often still served: `/v1/`, `/api/old`, `/m/`, `/beta`, `/legacy`.
- JS history: fetch archived bundles per year -> js-endpoint-mining; new endpoints appear, old secrets remain.

## HOST RESURRECTION
- Archived subdomains that no longer resolve: re-check DNS + CT (dangling/takeover candidates).
- CNAME history -> dangling providers -> `subdomain-takeover`.
- Old staging/dev hosts from archives (label them OOS if demo/test/dev).

## OUTPUT (extension)
```
urls/historical.txt          all archived URLs (deduped)
urls/historical_params.txt   every historical query param
urls/removed_params.txt      params live no longer exposes
state/hist_tech_eras.tsv     year -> tech/mimetype clusters
state/hist_hosts.txt         archived hosts + current DNS state
state/takeover_hist.txt      dangling archived hosts
```

## GATES (extension)
| Gate | Signal | Action |
|---|---|---|
| A | only main root swept | defect; sweep relations too |
| B | CDX returns nothing | check collapse/limit/HTTPS, try commoncrawl/urlscan |
| C | removed param still answers | live lead -> url-normalization |
| D | archived host now dangling | takeover -> subdomain-takeover |
| E | old API generation served | route to hunt-shadow-api |

## HANDOFF (extension)
Recovered URLs -> `url-js-harvest`; hosts -> `asset-harvest`; removed params -> `url-normalization`;
old generation -> `hunt-shadow-api`; dangling hosts -> `subdomain-takeover`; then
`aiyzen-hub feed` so the hub + vault carry the historical leads.

**MARKER -> PARENT:** return to `skills/historical-sweep/SKILL.md` and run its HANDOFF/mandatory block.
