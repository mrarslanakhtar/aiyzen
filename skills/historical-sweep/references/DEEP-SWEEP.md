# DEEP-SWEEP — world-class historical extension

**PARENT: `skills/historical-sweep/SKILL.md`** (marker — read the parent first; this file is the
deep, recursive extension). Load it when the estate is large, when there are multiple related roots,
or when the target clearly had a previous product/API generation. Nothing here is optional for a
"world-class" sweep; each block is an angle that recovers a different class of forgotten surface.

## WHY (each angle recovers something different)
| Angle | Recovers |
|---|---|
| Multi-archive URLs | endpoints Wayback alone misses (CommonCrawl, urlscan, OTX, archive.today) |
| Multi-root recursion | parent/subsidiary/acquisition/brand surfaces (main-only = defect) |
| Parameter archaeology | removed flags (`debug/test/admin/internal/v`) still accepted |
| Tech-era diff | a retired API generation still served (`/v1`, `/legacy`, `/beta`) |
| JS history | endpoints + secrets from archived bundles |
| Host resurrection | archived subdomains now dangling (takeover) |
| Cert archaeology | expired/old certs naming hosts CT-bruteforce never finds |
| Origin history | pre-CDN origin IPs from old ASN/DNS records |

## TOOL MAP (exact commands)
| Tool | Command | Role |
|---|---|---|
| curl + jq (CDX) | `curl -s "https://web.archive.org/cdx/search/cdx?url=*.ROOT/*&output=json&fl=original,statuscode,mimetype,timestamp&collapse=urlkey&limit=50000"` | URL history + status/mime |
| CDX paginated | add `&showResumeKey=true&limit=5000` then `&resumeKey=NEXT` | unlimited history |
| waymore | `waymore -i ROOT -mode U -oU out.txt` | multi-archive URLs |
| gau | `gau --providers wayback,commoncrawl,otx,urlscan ROOT` | bulk URLs |
| waybackurls | `waybackurls ROOT` | quick wayback |
| waybackpack | `waybackpack ROOT --list` / `-d snaps/` | page snapshots (rendered) |
| CommonCrawl index | `curl "https://index.commoncrawl.org/CC-MAIN-2025-30-index?url=*.ROOT/*&output=json"` | extra URLs |
| urlscan.io | `curl "https://urlscan.io/api/v1/search/?q=domain:ROOT"` | scans, DOM, requests |
| OTX | `curl "https://otx.alienvault.com/api/v1/indicators/domain/ROOT/url_list?limit=500"` | URL + host history |
| archive.today | `curl -s "https://archive.ph/newest/https://ROOT/"` | removed pages |
| crt.sh (all) | `curl "https://crt.sh/?q=%25.ROOT&output=json"` (incl expired) | cert host history |
| tlsx SAN | `tlsx -l hosts.txt -san -cn -silent` | live SAN feedback |
| subjs/cariddi | `subjs -i urls.txt` / `cariddi -intensive -s` | JS + secrets from history |
| unfurl/uro/qsreplace | `cat urls.txt \| unfurl keys` / `uro` / `qsreplace FUZZ` | params, dedupe, fuzz seed |
| httpx | `httpx -l historical.txt -sc -title -td -json` | live vs dead classification |
| dnsx | `dnsx -l archived_hosts.txt -a -cname -resp` | resurrection + dangling |
| asnmap/cdncheck | `asnmap -d ROOT` / `cdncheck -i ips.txt` | origin vs edge history |

## RECURSIVE ALGORITHM (per root, then per host, then per path family)
```bash
ROOT_LIST="kraken.com payward.com bcmtoday.com ninjatrader.com cryptowat.ch ..."   # from relation graph
for ROOT in $ROOT_LIST; do
  # 1 all archives
  curl -s "https://web.archive.org/cdx/search/cdx?url=*.$ROOT/*&output=json&fl=original,statuscode,mimetype,timestamp&collapse=urlkey&limit=50000" | jq -r '.[1:][]|.[0]' >> urls/historical.txt
  waymore -i "$ROOT" -mode U -oU - >> urls/historical.txt
  gau --providers wayback,commoncrawl,otx,urlscan "$ROOT" >> urls/historical.txt
  # 2 every archived host is a new root
  unfurl domains < urls/historical.txt | grep -E "\.$ROOT$" | sort -u >> state/hist_hosts.txt
  # 3 every path family recurses into url-js-harvest
  grep -E '/(api|v[0-9]+|legacy|old|internal|beta|graphql|admin)/' urls/historical.txt | sort -u >> urls/historical_api.txt
done
sort -u urls/historical.txt -o urls/historical.txt
cat urls/historical.txt | unfurl keys | sort -u > urls/historical_params.txt
```

## PARAMETER ARCHAEOLOGY
```bash
# every historical param the live crawl never exposed
comm -23 urls/historical_params.txt <(cat urls/clean.txt | unfurl keys | sort -u) > urls/removed_params.txt
# hidden flags worth replaying on live endpoints
grep -iE '^(debug|test|admin|internal|v|format|lang|redirect|next|callback|proxy|url|file|path)$' urls/removed_params.txt
```
Removed param that still answers on a live endpoint -> `url-normalization` (type it) then `hunt-*`.

## TECH-ERA DIFF
```bash
# group CDX by year + mimetype -> detect product generations
jq -r '.[1:][]|[(.[3][0:4]), .[2]]|@tsv' cdx.json | sort | uniq -c | sort -rn > state/hist_tech_eras.tsv
# old generation still served?
for p in v1 v2 legacy old beta m api/old rest internal; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "https://$ROOT/$p/"); echo "$p $code";
done
```
Old generation 200/401/403 on a live host -> `hunt-shadow-api`.

## JS HISTORY
```bash
# archived bundles per era -> mine endpoints/secrets
grep -E '\.js(\?|$)' urls/historical.txt | sort -u > urls/historical_js.txt
subjs -i urls/historical_js.txt >> urls/historical_js.txt 2>/dev/null
cariddi -intensive -s -e -info -i urls/historical_js.txt 2>/dev/null > state/hist_js_secrets.txt
# feed js-endpoint-mining for endpoints; info-disclosure for secrets
```

## HOST RESURRECTION + TAKEOVER
```bash
dnsx -l state/hist_hosts.txt -a -cname -resp -silent > state/hist_dns.txt
awk '{print $1}' state/hist_dns.txt | sort -u > state/hist_live.txt
comm -23 <(sort -u state/hist_hosts.txt) state/hist_live.txt > state/hist_dead.txt   # dead -> takeover scan
# dangling provider CNAMEs (github.io, herokuapp, s3, azure, vercel, netlify, tally, hubspot...)
grep -iE 'github\.io|herokuapp|s3.*amazonaws|azure|vercel|netlify|tally|hubspot|fastly|surge\.sh' state/hist_dns.txt
```

## COVERAGE EQUATION (exhaustion)
Every related root swept; every archive source recorded (zero is recorded, not assumed absent);
every archived host re-resolved; every removed param diffed; two full passes add <1% new URLs.
Record the bound: `roots × sources × hosts × params` with the counts.

## OUTPUT
```
urls/historical.txt        all archived URLs (deduped)
urls/historical_api.txt    archived API/path-family URLs
urls/historical_params.txt every historical query param
urls/removed_params.txt    params live no longer exposes
urls/historical_js.txt     archived JS bundles
state/hist_tech_eras.tsv   year -> tech/mimetype clusters
state/hist_hosts.txt       archived hosts
state/hist_dns.txt         current DNS state per archived host
state/hist_dead.txt        dead archived hosts (takeover candidates)
state/hist_js_secrets.txt  secrets mined from archived JS
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | only main root swept | defect; sweep the relation graph too |
| B | CDX empty | check collapse/limit/HTTPS; try commoncrawl/urlscan/archive.today |
| C | removed param still answers | live lead -> url-normalization |
| D | archived host now dead | takeover -> hunt-subdomain |
| E | old API generation served | route to hunt-shadow-api |
| F | archived JS has secret | info-disclosure / escalation |
| G | two passes <1% new | record bound; hand off |

## HANDOFF
Recovered URLs -> `url-js-harvest`; hosts -> `asset-harvest`; removed params -> `url-normalization`;
old generation -> `hunt-shadow-api`; dead hosts -> `hunt-subdomain`; secrets -> `info-disclosure`;
then `aiyzen-hub feed <t>` so the hub + vault carry the historical leads.

**MARKER -> PARENT:** return to `skills/historical-sweep/SKILL.md` and run its HANDOFF (mandatory).
