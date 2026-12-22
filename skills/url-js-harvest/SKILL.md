---
name: url-js-harvest
part: recon
description: "Aggressive recursive URL and JavaScript discovery across EVERY host and port: archives, live crawl with JS execution, sitemap/robots/well-known, forms, websockets, API docs, path-family fuzzing, zero-yield diagnosis and per-host ledgers. 14 tools. Use after asset-harvest, on any SPA, when archives may hold deleted endpoints, or when a crawl ended early."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-js-harvest: every host, every protocol, every pass

## MISSION
For **each** live host and port in scope, collect every reachable URL and every JavaScript asset at depth ≥3 from archives + crawl + metadata + fuzz, then re-queue every new host and path family until the frontier drains. A host with zero URLs is a diagnostic, not a completion.

## AGGRESSION DOCTRINE
1. **Loop over hosts, not the apex.** Every command is `while read H` shaped.
2. **Protocols and ports are part of the host.** `http`, `https`, 8080, 8443 and every open port from `ports.txt` get their own pass.
3. **Archives first, crawl second, fuzz third, but run them per host in one pass.** Ordering is priority, not a gate.
4. **SPA detection is mandatory:** `<div id="root">`, `__NEXT_DATA__`, `ng-version`, `data-reactroot` means static crawl is worthless without `-jc`/render.
5. **New host or new family mid-pass → append and queue immediately.** Breadth is never deferred.
6. **Zero yield triggers diagnosis, not closure.** Empty archives, empty crawl and empty fuzz are three different bugs with three different fixes.
7. **No early exit:** three full host passes adding <1% URLs, every host ledger `done`, and every family fuzzed once.

## IRON RULES
1. Resolve the URL set against the live host before fuzzing; dead hosts waste the budget.
2. Download JS from every origin, including chunks referenced inside other JS.
3. Keep role-separated corpora: navigation, API, asset, websocket, upload, auth.
4. Respect soft-404: identical length/body 200s are not endpoints.
5. Every discovered form is a parameter seed; every discovered script is a mining seed.
6. Archive coverage includes deleted endpoints, old API versions and pre-migration paths.
7. Every host gets a ledger row: `arch`, `crawl`, `fuzz`, `js`, `forms`, `ws`, `yield`.

## DEPTH CONTRACT
- **L1** host/port → **L2** path family (`/api/v1/`, `/admin/`) → **L3** endpoint → **L4** parameter/role → **L5** second-order (stored value, uploaded file, webhook, socket message) → **L6** new host/API root discovered from an endpoint.
- Each L2 family gets its own wordlist: `/api/` with API names, `/admin/` with admin names, `/assets/` with file extensions.
- **Exhaustion:** `state/urls.frontier` empty, every host `arch=done crawl=done fuzz=done`, two passes <1% growth.
- **Re-entry:** new host, new script, new path family, new API version, new form, new websocket, any later skill finding an unharvested path.

## TOOL MAP (verified)
| Tool | Command | Use |
|---|---|---|
| gau | `gau --threads 5 --providers wayback,commoncrawl,otx,urlscan H` | archives |
| waybackurls | `waybackurls H` | archives |
| waymore | `waymore -i H -mode U -oU out.txt` | archives + crawl |
| waybackpack | `waybackpack H --list` / `-d dir` | snapshots |
| subjs | `subjs -i urls.txt -c 10` | JS extraction |
| getJS | `getJS --url https://H --complete` | JS URLs |
| katana | `katana -u https://H -jc -d 3 -silent` | crawl + JS |
| hakrawler | `echo https://H \| hakrawler -d 2 -subs` | crawl |
| gospider | `gospider -s https://H -d 3 --js --robots --sitemap -q` | crawl |
| cariddi | `cat urls.txt \| cariddi -cache -e -err -s` | secrets/endpoints |
| meg | `meg paths.txt hosts.txt out` | batch probe |
| feroxbuster | `feroxbuster -u https://H -w words.txt -x js,json -d 2 -C 404` | fuzz |
| gobuster | `gobuster dir -u https://H -w words.txt -x js` | fuzz |
| dirsearch | `dirsearch -u https://H -e js,json -r` | fuzz |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/state" "$O/urls"
: > "$O/urls/all.txt"; : > "$O/state/hosts.tsv"; : > "$O/state/new_hosts.txt"

# build the host:port list from every surface
{
  cat "$O/hosts.txt" 2>/dev/null
  awk -F: '{print $1":"$2}' "$O/state/ports.txt" 2>/dev/null
} | sort -u > "$O/state/surfaces.txt"

while read -r H; do
  [ -z "$H" ] && continue
  tag=$(echo "$H" | tr '.:' '__')
  # 1 archives
  gau --threads 5 --providers wayback,commoncrawl,otx,urlscan "$H" > "$O/urls/$tag.arch" 2>/dev/null
  waybackurls "$H" >> "$O/urls/$tag.arch" 2>/dev/null
  # 2 metadata: robots, sitemap, well-known
  for p in robots.txt sitemap.xml sitemap_index.xml .well-known/security.txt .well-known/openid-configuration; do
    curl -skL --max-time 10 "https://$H/$p" >> "$O/urls/$tag.meta" 2>/dev/null
  done
  # 3 live crawl with JS execution
  katana -u "https://$H" -jc -d 3 -silent > "$O/urls/$tag.crawl" 2>/dev/null
  echo "https://$H" | hakrawler -d 2 -subs >> "$O/urls/$tag.crawl" 2>/dev/null
  gospider -s "https://$H" -d 3 --js --robots --sitemap -q >> "$O/urls/$tag.crawl" 2>/dev/null
  # 4 JS corpus (all extensions and chunks)
  cat "$O/urls/$tag.arch" "$O/urls/$tag.crawl" 2>/dev/null | grep -Ei '\.(js|mjs|jsx|ts)(\?|$)' | sort -u > "$O/urls/$tag.js"
  # 5 forms and sockets are first-class endpoints
  grep -oiE '<form[^>]+action="[^"]+"' "$O/urls/$tag.crawl" 2>/dev/null > "$O/urls/$tag.forms"
  grep -oE 'wss?://[^"'"'"' <>]+' "$O/urls/$tag.arch" "$O/urls/$tag.crawl" 2>/dev/null | sort -u > "$O/urls/$tag.ws"
  # 6 new hosts feed breadth immediately
  cat "$O/urls/$tag.arch" "$O/urls/$tag.crawl" 2>/dev/null | unfurl domains 2>/dev/null | grep -E "\.$D$" >> "$O/state/new_hosts.txt"
  # 7 fuzz surviving families
  feroxbuster -u "https://$H" -w words.txt -x js,json -d 2 -C 404 -o "$O/urls/$tag.ferox" 2>/dev/null
  # 8 ledger
  printf '%s\tarch=%s\tcrawl=%s\tfuzz=%s\tjs=%s\tws=%s\n' "$H" \
    "$(wc -l < "$O/urls/$tag.arch" 2>/dev/null)" "$(wc -l < "$O/urls/$tag.crawl" 2>/dev/null)" \
    "$(wc -l < "$O/urls/$tag.ferox" 2>/dev/null)" "$(wc -l < "$O/urls/$tag.js" 2>/dev/null)" \
    "$(wc -l < "$O/urls/$tag.ws" 2>/dev/null)" >> "$O/state/hosts.tsv"
  cat "$O/urls/$tag."* 2>/dev/null | grep -E '^https?://' >> "$O/urls/all.txt"
done < "$O/state/surfaces.txt"

# global normalize + JS union
uro -i "$O/urls/all.txt" -o "$O/urls/clean.txt" 2>/dev/null
cat "$O"/urls/*.js 2>/dev/null | sort -u > "$O/urls/js.txt"
```

## RECURSION
```bash
# new hosts discovered in URLs -> back to asset-harvest, then this skill
sort -u "$O/state/new_hosts.txt" >> "$O/hosts.txt"
sort -u "$O/hosts.txt" -o "$O/hosts.txt"

# path families -> family-specific fuzz, deeper not wider
unfurl paths < "$O/urls/clean.txt" 2>/dev/null | awk -F/ 'NF>2{print "/"$2"/"$3"/"}' | sort -u > "$O/state/families.txt"
while read -r F; do
  [ -z "$F" ] && continue
  feroxbuster -u "https://$D$F" -w family_words.txt -d 2 -C 404 -o "$O/urls/fam_$(echo "$F" | tr '/' '_').txt" 2>/dev/null
done < "$O/state/families.txt"

# JS-referenced chunks are new JS; loop until the chunk graph closes
grep -rhoE '"[^"]+\.(js|mjs|css)"' "$O/urls/clean.txt" 2>/dev/null | tr -d '"' | sort -u > "$O/state/chunks.txt"
comm -13 "$O/urls/js.txt" "$O/state/chunks.txt" >> "$O/urls/js.txt"

# growth ledger; two passes with <1% new URLs closes the skill
printf '%s\turls=%s\tjs=%s\thosts=%s\n' "$(date -Is)" "$(wc -l < "$O/urls/clean.txt")" "$(wc -l < "$O/urls/js.txt")" "$(wc -l < "$O/hosts.txt")" >> "$O/state/growth.tsv"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | 200 page source has `.js` but crawl sees none | render mode missing; re-crawl with `-jc`, check inline scripts |
| B | every fuzz hit is 200 with identical length | soft-404; add `-C 404 --filter-lines` and re-fuzz |
| C | katana returns API paths but no links | JSON-only app; switch to API wordlists and JS mining |
| D | archive set empty on a 5+ year domain | wrong providers or blocked; try waymore + waybackpack + urlscan before closing |
| E | crawl yield zero but `httpx` shows 200 | bot block or JS-only render; add UA, cookies, `-jc`, headless pass |
| F | new host ratio ≥1% | queue and loop; do not hand off |
| G | new family discovered | family fuzz before global fuzz; deeper beats wider |
| H | all hosts ledger done and two passes <1% | hand `clean.txt`, `js.txt`, `ws.txt` to mining/normalization; keep re-entry armed |

## FORCED PIVOTS (when the URL set looks thin)
1. **Alternate ports:** repeat crawl on 8080/8443/8000/3000/5000/9000 surfaces.
2. **HTTP vs HTTPS:** a host may serve different apps on each scheme.
3. **Wayback timeline:** download snapshots at 3 different years; old paths expose retired APIs.
4. **CommonCrawl index:** query the index directly for the domain, not only through gau.
5. **JS-only routes:** mine `path:` strings from bundles, then request them.
6. **Form actions and redirects:** follow every `action=`, `Location:` and meta-refresh.
7. **Sitemap/robots/OpenAPI:** parse all three before fuzzing; they name real routes.
8. **Mobile strings:** APK endpoints from `identity-impersonation`/JS skills are URL seeds.

## PITFALLS (measured)
- `meg`: **paths file first**, host lines with `https://`; output dir must exist.
- `cariddi` reads stdin only in this build (no `-l`).
- `waybackpack --list` lists snapshots; `-d` downloads.
- `dirsearch -r` behind a login returns the login page for every hit; add `-C 302`.
- `getJS --complete` is required for absolute paths.
- katana without `-jc` misses every SPA route.
- `gospider` output is noisy; dedupe with `uro` before counting.

## OUTPUT
```
$O/urls/all.txt       every URL seen (pre-dedupe)
$O/urls/clean.txt     post-uro unique set
$O/urls/js.txt        every JS bundle URL
$O/urls/ws.txt        websocket URLs
$O/urls/*.forms       form actions per host
$O/state/hosts.tsv    per-host arch/crawl/fuzz/js/ws ledger
$O/state/families.txt path families
$O/state/new_hosts.txt feedback to asset-harvest
$O/state/growth.tsv   per-pass growth
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Aggressive recursive URL and JavaScript discovery across EVERY host and port: archives, live crawl with JS execution, sitemap/robots/well-known, forms, websockets, API docs, path-family fuzzing, zero-yield diagnosis and .

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |
| the surface is mapped and the class needs tests | `test-matrix` |
## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`clean.txt` → `url-normalization`; `js.txt` → `js-endpoint-mining` and `js-deobfuscation`; `ws.txt` → websocket testing; `new_hosts.txt` → `asset-harvest`; `families.txt` → deeper fuzz. Any later skill that finds a path absent from `clean.txt` re-opens this skill for that host.

## ENGINE WIRING (required)

The harvest is not a file drop; it feeds the engine/hub so the chase continues by itself.

- **Tech layer:** `httpx -td` on every live host -> `state/tech.txt` (host -> tech edges in asset_graph).
- **API specs:** probe `openapi.json`, `swagger.json`, `swagger-ui.html`, `api-docs`, `v3/api-docs`, `.well-known/openapi.json`, `/graphql` (introspect); save hits to `urls/specs.txt`; hand spec diffing to `hunt-shadow-api`.
- **Params:** every dynamic endpoint goes to `url-normalization` for arjun/xnLinkFinder discovery (typing is not discovery).
- **Visual:** `gowitness` screenshots -> cluster app families, admin panels, login walls.
- **Emit + mirror:** `python3 "$AIYZEN_ROOT"/scripts/asset_graph.py --target "$D"; python3 "$AIYZEN_ROOT"/scripts/recon_ledger.py --target "$D"; python3 "$AIYZEN_ROOT"/scripts/obsidian_sync.py --target "$D"` so endpoints land in `state/recon/assets.jsonl`, rank.tsv and the vault as endpoint nodes.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-18): the full JS ladder, ruthlessly

One pass over one bundle is not harvesting. The ladder below runs top to bottom on every host, and a rung is only skipped when it is written down as a miss.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/state/tests/url-js-harvest/raw"; mkdir -p "$O/js" "$O/maps"
# 1 archives (union, then dedupe)
waymore -i "$T" -mode U -oU "$O/waymore.txt"
gau "$T" --threads 1 >> "$O/gau.txt"
cat "$O"/*.txt | unfurl -u path,domain | anew "$O/archive_urls.txt"
# 2 live crawl (JS executed, forms, websockets)
katana -list "$C/state/live.txt" -jc -d 3 -rl 5 -kf all -o "$O/katana.txt"
# 3 JS urls + download
cat "$O/katana.txt" "$O/archive_urls.txt" | grep -Ei '\.js(\?|$)' | anew "$O/js_urls.txt"
while read -r u; do n=$(echo "$u" | sha1sum | cut -c1-12); curl -sS -m 20 "$u" -o "$O/js/$n.js"; done < "$O/js_urls.txt"
# 4 mine: endpoints, params, secrets, cloud, ws, graphql
jsluice urls "$O/js" -R "." > "$O/jsluice_urls.json"
jsluice secrets "$O/js" -R "." > "$O/jsluice_secrets.json"
trufflehog filesystem "$O/js" --json > "$O/trufflehog.json" 2>/dev/null || true
gitleaks detect --source "$O/js" -r "$O/gitleaks.json" --no-git 2>/dev/null || true
# 5 sourcemaps (recover the original tree)
grep -rhoE 'sourceMappingURL=[^ */]+' "$O/js" | sed 's/sourceMappingURL=//' | sort -u | while read -r m; do
  base=$(grep -rl "$m" "$O/js" | head -1); url="$(dirname "$(cat "$O/js_urls.txt" | grep -F "$(basename "$base" .js)")")/$m"
  curl -sS -m 30 "$url" -o "$O/maps/$(basename "$m")"; done
sourcemapper -url <map-url> -output "$O/src" 2>/dev/null || true
# 6 unpack minified bundles when no map exists
npx --yes webcrack "$O/js"/*.js -o "$O/unpacked" 2>/dev/null || true
# 7 normalize the endpoint surface
cat "$O"/jsluice_urls.json | jq -r '.url' 2>/dev/null | sort -u > "$O/urls_from_js.txt"
```

### What to extract into endpoints.tsv
`host, path, method (if known), params, auth hint (bearer/cookie/none), source file, confidence`.
Every `/api/`, `/v1/`, `/v2/`, graphql, ws/wss, s3/gcs, firebase, supabase, internal host and feature flag gets a row. A host that only appears in JS gets a `hosts_from_js.txt` row and goes to `asset-harvest`.

### Iron rules
- Sourcemap 200 is the jackpot: recover, then re-mine the recovered source, not the minified file.
- A secret pattern is a lead until verified with one live call. Never paste a key into a report unverified and unredacted.
- Demo/mock values (`demo-token`, `vienna.example.com`, RFC 1918 IPs) are recorded as fixtures, not findings.
- No count cap: keep crawling while the frontier grows.


## Executor (2026-12-21): `01_working/loop/csp_hosts.py` (backlog C22)

A CSP and its report endpoints name hosts the app talks to but never links.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/csp_hosts.py" --campaign "$C"
# -> state/csp_hosts.tsv   host, source(header|meta|report-to), directive, value
# -> state/csp_hosts.txt   unique hosts named by a policy
```

Rules:
- Directives that matter: report-uri, report-to, connect-src, frame-src, form-action, script-src, img-src, worker-src.
- `Report-To:` is JSON and names its own endpoints; parse it too.
- A named host is a lead: a first-party one goes to `host-coverage`, a third party is recorded as an integration.
- 1 request/second per host, 2 hosts in parallel.
- Measured 2026-12-21: 218 hosts, 78 unique hosts; report endpoints are Cloudflare NEL; first-party names include account.example.com, cs.example.org, editor.nova.example.org; integrations include Stripe, Chargebee, Revolut, FriendlyCaptcha, Vimeo, OpenProject.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `js-endpoint-mining` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
