---
name: asset-harvest
part: recon
description: "Aggressive whole-estate asset acquisition, not the apex: CT logs, crt.sh, CertSpotter, OTX, ASN/CIDR, DNS brute, permutations, certificate SANs, PTR, vhosts, JS-derived hosts, OSINT and breach-derived hostnames. 18 tools, source-parity ledger, recursive to 4+ labels. Use at the start of every engagement and again after every new host is found."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# asset-harvest: the estate, not the apex

## MISSION
Map every name, address and port that belongs to the target before any other skill runs, and keep re-expanding until the discovery graph saturates. A campaign that starts at `www` and ends at `www` has failed before it began.

## AGGRESSION DOCTRINE
1. **The apex is a seed, never a scope.** Scope is every name that resolves to, certifies for, or routes to the target.
2. **Every source is mandatory.** A source returning zero is a broken source until proven otherwise. Parity is checked per source, not in aggregate.
3. **Every discovered name is a new root.** Re-query CT, re-resolve, re-brute, re-permute from it. Recursion is the default action.
4. **SANs, PTR records and vhost behaviour are hostname sources.** Certificates and reverse DNS leak namespaces that brute force never finds.
5. **CDN edges are routing; origin IPs are the target.** Always separate edge from origin and prefer origin for later testing.
6. **No early exit.** Growth below 1% is a signal to mutate the source set, not to close the skill. Close only when every source is `done`, every namespace re-queried, and two consecutive full passes add nothing.
7. **Unfiltered wildcard output is fiction.** Resolve, filter, then count.

## IRON RULES
1. Never test a single host when the certificate history names forty.
2. Union at minimum: CT (crt.sh + CertSpotter), passive DNS (OTX), aggregators (subfinder/amass/assetfinder/chaos/findomain), brute, permutations, SANs, PTR, vhost, JS-derived, OSINT.
3. Recursively enumerate every namespace up to 4 label levels and every PTR-discovered name.
4. Wildcard detection precedes brute; brute without wildcard filtering is wasted requests and fake hosts.
5. Ports belong to assets: a DNS name with a non-HTTP service is still an in-scope host.
6. Every pass appends counters; every host keeps provenance (`source` column) so a bad source can be removed later.
7. Hand off `hosts.txt` only after the coverage algebra in `host-coverage` can close.

## DEPTH CONTRACT
- **L0** apex domain → **L1** host (`api.target.tld`) → **L2** sub-host (`admin.api.target.tld`) → **L3** vhost/port → **L4** alternate origin (ASN, direct IP, non-CDN) → **L5** cloud/third-party names (bucket, app service, CDN alias).
- Every L1..L5 node re-enters the pipeline as a new root, not a dead end.
- **Exhaustion is evidence, not a timer:** all sources `done`, every namespace re-queried, two full passes with `new/total < 0.01`, and no unprocessed `new_hosts.txt` rows.
- **Re-entry triggers:** a new SAN, a new PTR, a new JS-derived host, a new ASN, a new certificate on an existing host, a new OSINT artifact.

## TOOL MAP (verified)
| Tool | Command | Role |
|---|---|---|
| crt.sh | `curl -s "https://crt.sh/?q=%25.D&output=json" \| jq -r '.[].name_value, .[].common_name'` | CT |
| CertSpotter | `curl -s "https://api.certspotter.com/v1/issuances?domain=D&include_subdomains=true&expand=dns_names"` | CT |
| OTX | `curl -s "https://otx.alienvault.com/api/v1/indicators/domain/D/passive_dns" \| jq -r '.passive_dns[].hostname'` | passive DNS |
| subfinder | `subfinder -d D -all -silent` | aggregator |
| amass | `amass enum -passive -d D -o amass.txt` | aggregator |
| assetfinder | `assetfinder --subs-only D` | aggregator |
| chaos | `chaos -d D -silent` | aggregator |
| findomain | `findomain -t D -q` | aggregator |
| dnsgen | `cat subs.txt \| dnsgen -` | permutations |
| alterx | `alterx -l subs.txt -silent` | permutations |
| gotator | `gotator -sub subs.txt -perm /usr/share/gotator/permutations.txt -depth 2 -silent` | permutations |
| cloudlist | `cloudlist -silent` | cloud assets (AWS/GCP/Azure) |
| bbot | `bbot -t D -p subdomain-enum -f D -y` | alternate whole-pipeline recursion |
| puredns | `puredns resolve perm.txt --resolvers resolvers.txt --write resolved.txt` | resolve |
| shuffledns | `shuffledns -d D -w words.txt -r resolvers.txt` | brute |
| massdns | `massdns -r resolvers.txt -t A -o S subs.txt` | mass resolve |
| dnsx | `dnsx -l subs.txt -a -cname -ptr -resp -silent` | DNS intel |
| tlsx | `tlsx -l subs.txt -san -cn -silent` | SAN mining |
| asnmap | `asnmap -d D -silent` | ASN/CIDR |
| mapcidr | `mapcidr -cl 10.0.0.0/24` | CIDR math |
| naabu | `naabu -l live.txt -top-ports 100 -silent` | ports |
| cdncheck | `cdncheck -i live.txt -silent` | edge vs origin |
| uncover | `uncover -q 'ssl:"D"' -silent` | engine sweep |
| urlfinder | `urlfinder -d D -all` | url-derived hosts |

## PIPELINE (run per root, then recurse)
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/state"
: > "$O/state/known.txt"

# pass 1: certificate transparency + passive DNS
{
  curl -s "https://crt.sh/?q=%25.$D&output=json" | jq -r '.[].name_value, .[].common_name' 2>/dev/null
  curl -s "https://api.certspotter.com/v1/issuances?domain=$D&include_subdomains=true&expand=dns_names" | jq -r '.[].dns_names[]' 2>/dev/null
  curl -s "https://otx.alienvault.com/api/v1/indicators/domain/$D/passive_dns" | jq -r '.passive_dns[].hostname' 2>/dev/null
} | tr ',' '\n' | sed 's/\*\.//; s/^ *//; s/ *$//' | grep -E "\.$D$" | sort -u > "$O/state/ct.txt"

# pass 2: aggregators, counted per source
: > "$O/state/agg.txt"
for cmd in "subfinder -d $D -all -silent" "assetfinder --subs-only $D" "findomain -t $D -q" "chaos -d $D -silent"; do
  before=$(wc -l < "$O/state/agg.txt")
  eval "$cmd" >> "$O/state/agg.txt" 2>/dev/null
  after=$(wc -l < "$O/state/agg.txt")
  printf '%s\t%s\n' "$cmd" "$((after - before))" >> "$O/state/sources.tsv"
done
amass enum -passive -d "$D" -o "$O/state/amass.txt" 2>/dev/null

# pass 3: permutations of everything known, resolved before inventory
cat "$O/state/ct.txt" "$O/state/agg.txt" "$O/state/amass.txt" 2>/dev/null | sort -u > "$O/state/known.txt"
alterx -l "$O/state/known.txt" -silent > "$O/state/perm.txt" 2>/dev/null
dnsgen "$O/state/known.txt" >> "$O/state/perm.txt" 2>/dev/null
gotator -sub "$O/state/known.txt" -perm /usr/share/gotator/permutations.txt -depth 2 -silent >> "$O/state/perm.txt" 2>/dev/null
puredns resolve "$O/state/perm.txt" --resolvers resolvers.txt --write "$O/state/resolved.txt" 2>/dev/null

# pass 4: liveness, SAN feedback, PTR feedback
dnsx -l "$O/state/resolved.txt" -a -cname -resp -silent > "$O/state/live.txt"
tlsx -l "$O/state/resolved.txt" -san -cn -silent 2>/dev/null | grep -oE '[a-z0-9*._-]+\.'"$D" >> "$O/state/known.txt"
awk '{print $2}' "$O/state/live.txt" | grep -E '^[0-9.]+$' | sort -u > "$O/state/ips.txt"
dnsx -l "$O/state/ips.txt" -ptr -resp -silent 2>/dev/null | grep -oE '[a-z0-9*._-]+\.'"$D" >> "$O/state/known.txt"

# pass 5: ASN, origin and port surface
asnmap -d "$D" -silent > "$O/state/asn.txt" 2>/dev/null
cloudlist -silent 2>/dev/null | grep -E "$D" >> "$O/state/known.txt" || true
cdncheck -i "$O/state/live.txt" -silent > "$O/state/edge.txt" 2>/dev/null
naabu -l "$O/state/live.txt" -top-ports 100 -silent > "$O/state/ports.txt" 2>/dev/null

# pass 6: DNS and mail surface
{
  dig +short MX "$D"; dig +short NS "$D"; dig +short TXT "$D"; dig +short CAA "$D"
  dig +short TXT _dmarc."$D"; dig +short TXT default._domainkey."$D"
  dig +short SRV _sip._tcp."$D"; dig +short SRV _xmpp-server._tcp."$D"
} >> "$O/state/dns.txt" 2>/dev/null
for ns in $(dig +short NS "$D"); do dig +short AXFR "$D" @"$ns" >> "$O/state/axfr.txt" 2>/dev/null; done

# pass 7: cross-skill feedback (URLs, JS, OSINT, buckets)
cat "$O/urls/all.txt" "$O/urls/js.txt" 2>/dev/null | unfurl domains 2>/dev/null | grep -E "\.$D$" >> "$O/state/known.txt"
cat "$O/osint/emails.txt" 2>/dev/null | cut -d@ -f2 | sort -u >> "$O/state/known.txt"
grep -rhoE '[a-z0-9.-]+\.s3[.-][a-z0-9-]*\.amazonaws\.com' "$O/mine" 2>/dev/null >> "$O/state/known.txt"
# code-host + certificate-org + engine sweeps (names CT never sees)
github-subdomains -d "$D" -t "$GITHUB_TOKEN" 2>/dev/null >> "$O/state/known.txt"
curl -s "https://crt.sh/?q=%25.$D&output=json" >/dev/null 2>&1  # (already in pass 1)
censys search "names: $D" -j 2>/dev/null | jq -r '.results[].names[]?' 2>/dev/null >> "$O/state/known.txt"

# pass 7b: tech-stack + screenshots + API-spec surface (engine iris)
httpx -l "$O/state/live.txt" -tech-detect -json -o "$O/state/httpx.jsonl" 2>/dev/null
httpx -l "$O/state/live.txt" -silent -td -o "$O/state/tech.txt" 2>/dev/null || true
mkdir -p "$O/screens"; gowitness scan file -f "$O/state/live.txt" --screenshot-path "$O/screens" >/dev/null 2>&1 || true
for p in openapi.json swagger.json swagger-ui.html api-docs v3/api-docs .well-known/openapi.json; do
  while read -r h; do
    [ -z "$h" ] && continue
    code=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' "https://$h/$p")
    case "$code" in 200) printf '%s/%s\n' "https://$h" "$p" >> "$O/urls/specs.txt" ;; esac
  done < "$O/hosts.txt"
done

# publish
sed 's/^\*\.//' "$O/state/known.txt" | grep -E "\.$D$" | sort -u > "$O/hosts.txt"

# ENGINE ARTIFACTS (required - do not skip). These turn the host list into the
# engine/hub contract: dispatch rows, C1 rank, re-entry triggers, ledger, vault nodes.
python3 "$AIYZEN_ROOT"/scripts/asset_graph.py  --target "$D"   # state/recon/assets.jsonl + rank.tsv + triggers.jsonl
python3 "$AIYZEN_ROOT"/scripts/recon_ledger.py --target "$D"   # recon/ledger.tsv + gaps.tsv + frontier.jsonl
python3 "$AIYZEN_ROOT"/scripts/obsidian_sync.py --target "$D" >/dev/null 2>&1 || true  # vault asset/host/endpoint nodes
```

## WILDCARD AND VHOST HANDLING
```bash
# wildcard: probe random labels at every namespace level
for ns in "$D" $(awk -F. 'NF>=4{print}' "$O/hosts.txt" | sed -E 's/^[^.]+\.//' | sort -u); do
  rnd=$(head -c 8 /dev/urandom | base64 | tr -d '/+=' | tr 'A-Z' 'a-z')
  rec=$(dnsx -d "$ns" -w <(printf '%s\n' "$rnd") -resp -silent 2>/dev/null)
  [ -n "$rec" ] && printf '%s\t%s\n' "$ns" "$rec" >> "$O/state/wildcard.tsv"
done

# vhost: every known name against every origin IP; a new 200/30x is a new host
while read -r ip; do
  [ -z "$ip" ] && continue
  while read -r name; do
    [ -z "$name" ] && continue
    code=$(curl -sk -o /dev/null -m 5 -w '%{http_code}' -H "Host: $name" "https://$ip/")
    case "$code" in 2*|30*) printf '%s\t%s\t%s\n' "$ip" "$name" "$code" >> "$O/state/vhosts.tsv" ;; esac
  done < "$O/state/known.txt"
done < "$O/state/ips.txt"
```

## RECURSION
```bash
# every multi-label name is itself a namespace -> CT it again
awk -F. 'NF>=4' "$O/state/known.txt" | sed -E 's/^[^.]+\.//' | sort -u > "$O/state/subroots.txt"
while read -r R; do
  curl -s "https://crt.sh/?q=%25.$R&output=json" | jq -r '.[].name_value' 2>/dev/null | tr ',' '\n' | sed 's/\*\.//' >> "$O/state/ct.txt"
  sleep 2
done < "$O/state/subroots.txt"

# pass ledger: growth per pass, per source, per level
printf '%s\tpass=%s\tknown=%s\tlive=%s\n' "$(date -Is)" "$(wc -l < "$O/state/passes.tsv" 2>/dev/null)" "$(wc -l < "$O/state/known.txt")" "$(wc -l < "$O/state/live.txt")" >> "$O/state/expansion.jsonl"

# stop only when two consecutive passes add <1% AND sources.tsv shows every source ran
sort -u "$O/state/known.txt" -o "$O/state/known.txt"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | <20 hosts on a company with certificate history | a source failed silently; fix source parity before brute |
| B | puredns output ≈ input | wildcard DNS; capture the A record, filter, re-run |
| C | host in `edge.txt` with no target SAN | CDN noise; exclude from path testing, keep for takeover/DNS checks |
| D | pass adds ≥1% new hosts | re-enter at permutations with the larger corpus, no handoff yet |
| E | pass adds <1% but a source is `done=0` | source is broken (keys/quota); fix and re-run before closing |
| F | PTR, SAN or vhost produced a new name | new root; re-enter pipeline from pass 3 |
| G | origin IP differs from CDN edge | promote origin to primary test queue, keep edge for routing |
| H | all sources done and two passes <1% | hand to `host-coverage`; schedule passive re-check, do not close permanently |

## FORCED PIVOTS (when the estate looks small)
1. **ASN sweep:** every CIDR from `asnmap` → `mapcidr` → `naabu` → reverse DNS → new names.
2. **Certificate archaeology:** expired and old certs on every host, not just current ones.
3. **Acquisition hunt:** MX/NS for subsidiary domains, brand + country TLDs.
4. **Cloud naming:** bucket and app-service names from brand, product, environment and region permutations.
5. **Third-party embeds:** JS bundles, status pages, docs portals, CDN aliases, support desks.
6. **Mail infrastructure:** SPF includes and redirects, DMARC rua domains, DKIM selectors.
7. **Port-first discovery:** every IP on 80/443/8080/8443/9443 with Host brute from `known.txt`.
8. **Reverse whois / reverse NS:** hosts sharing the target's nameservers or registrant.
9. **Mobile + desktop surface:** if the program lists apps, acquire APK/IPA (apk/ios-redteam-pipeline) and mine them for endpoints, base URLs, secrets, deep-link schemes; add each recovered host to `known.txt` and each app as an `app` node.
10. **Engine/cryptographic SWIFT:** ASN->favicon-hash (Shodan/Censys) for origin IPs behind CDN; cert-org search by company name, not only domain; code-host subdomains (github-subdomains) for internal names.

## PITFALLS (measured)
- `dnsgen`/`alterx` explode on >50k hosts; always resolve before inventory.
- `tlsx` on IPs returns nothing; resolve first.
- `naabu` against CDN ranges is scope noise and yields nothing.
- `uncover`/`chaos` fail silently without API keys; check line counts, not exit codes.
- crt.sh rate-limits hard: 1 request per 5-10 s, cache per host, never loop unbounded.
- `dig AXFR` rarely succeeds; when it does, it is the cheapest complete zone.
- Wildcard filtering must run per namespace; a filter learned at the apex does not apply two levels down.

## OUTPUT
```
$O/hosts.txt              final in-scope hosts (union, filtered)
$O/state/known.txt        all discovered names (append-only, provenance in sources)
$O/state/live.txt         host + A/CNAME
$O/state/ips.txt          unique A records
$O/state/ports.txt       host:port
$O/state/tech.txt        host + tech stack (host->tech edges)
$O/state/httpx.jsonl     httpx tech-detect json
$O/state/screens/        gowitness screenshots (visual clusters)
$O/urls/specs.txt        discovered OpenAPI/Swagger endpoints
$O/state/recon/assets.jsonl  engine contract rows (plan_next dispatch)
$O/state/recon/rank.tsv      C1-priority surface ranking
$O/state/recon/triggers.jsonl re-entry events (new hosts)
$O/recon/ledger.tsv      coverage ledger (asset/source/state/owner/closure)
$O/recon/gaps.tsv        open gaps with closure condition
$O/state/asn.txt          ASN + CIDR
$O/state/edge.txt         CDN/WAF classification
$O/state/dns.txt          MX/NS/TXT/SRV/CAA/DMARC/DKIM
$O/state/axfr.txt         zone transfer output (if any)
$O/state/wildcard.tsv     wildcard per namespace
$O/state/vhosts.tsv       IP + Host + status
$O/state/sources.tsv      per-source yield (parity ledger)
$O/state/expansion.jsonl  per-pass growth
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

**This skill owns:** Aggressive whole-estate asset acquisition, not the apex: CT logs, crt.sh, CertSpotter, OTX, ASN/CIDR, DNS brute, permutations, certificate SANs, PTR, vhosts, JS-derived hosts, OSINT and breach-derived hostnames.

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
| the mapped surface should be a node with provenance | `obsidian-memory` |
## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
Hand `hosts.txt`, `ports.txt`, `edge.txt` and `ips.txt` to `host-coverage` for the completeness audit, then `url-js-harvest`. Any new host discovered by any later skill re-enters this pipeline at pass 3.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-18): sources fail, recon must not

CT search APIs and reverse-IP lookups go down constantly (crt.sh 502, CertSpotter 429, OTX 403, hackertarget quota, threatminer timeout). Never let one source own the answer.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; SF="$C/01_working/loop/source_fetch.py"
python3 "$SF" --campaign "$C" harvest --domain "<root>" --out osint/harvest   # 10 CT/name sources, cached, unioned
python3 "$SF" --campaign "$C" reverse --ip "<origin-ip>" --out osint/revip     # reverse-IP sources + local PTR /24
python3 "$SF" --campaign "$C" netblock --ip "<origin-ip>" --asn "AS<number>"    # ASN -> prefixes (cymru + peeringdb)
python3 "$SF" --campaign "$C" live-ct --domain "<root>" --minutes 10          # live CT stream when every API is down
python3 "$SF" --campaign "$C" health                                         # per-source ok/fail table
python3 "$SF" --campaign "$C" retry                                          # retry the queued failures
```

Rules:
- Every answer is cached 7 days. A source outage returns its last good answer instead of nothing.
- The local PTR sweep (`mapcidr` + `dnsx`) is the strongest fallback for reverse-IP because it depends on no third party. Measured on 203.0.113.99: hackertarget failed, rapiddns 2, Shodan InternetDB 7, local PTR 154 -> 163 unique names.
- The output table must show every source, including zeros. A zero is data.
- Failed sources queue in `state/source_queue.jsonl`; the 6-hour cron retries them.
- Brute and permutation stay local (`puredns`, `alterx`, `gotator`, `dnsgen`) so name discovery never depends on an API.


## Executor (2026-12-21): `01_working/loop/asn_ptr_sweep.py` (backlog C12)

Names on the target's own netblocks without any CT log:

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/asn_ptr_sweep.py" --campaign "$C" --max-ips 512
# -> state/asn_ptr.tsv   ip, asn, prefix, ptr_names
# -> urls/asn_ptr.txt    every name found (feeds host-coverage)
```

How it stays honest and polite:
- ASN and BGP prefix from Team Cymru whois (`asnmap` needs a PDCP key, whois does not).
- One /24 sampled once, every seed IP of that /24 first, then a fair round-robin quota.
- CDN netblocks (Cloudflare, Amazon, Google, Fastly, Akamai) are sampled last: a CDN /24 belongs to the CDN, not the target.
- PTR through `dnsx -rl 50`, bounded by `--max-ips`.

Measured 2026-12-21: 30 seed IPs, 500 PTR targets, 143 names, including `mail.example.com` and `mail.example.io`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `host-coverage` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
