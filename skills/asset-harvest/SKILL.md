---
name: asset-harvest
description: "Exhaustive host/asset acquisition across the whole estate, not the apex: CT logs, crt.sh, CertSpotter, ASN/CIDR, DNS brute, permutations, JS-derived hosts, OSINT and breach-derived hostnames, 18 tools (subfinder amass assetfinder chaos findomain dnsgen alterx puredns shuffledns massdns dnsx tlsx asnmap cdncheck mapcidr naabu uncover urlfinder). Use at the start of every engagement and again after every new host is found. 中文触发词：子域名枚举、资产收集、CT日志、ASN、攻击面、递归枚举"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# asset-harvest (v2 — recursive, no host left behind)

## MISSION
Produce `hosts.txt` containing **every resolvable host of the target estate**, then keep expanding until the list stops growing. Testing only `www` is a failed engagement.

## IRON RULES
1. **Apex is one host.** Scope expansion is the default action, not an extra step.
2. **Never trust a single source.** Union at minimum: CT (crt.sh/CertSpotter), passive DNS, ASN, brute, permutations, JS-derived, OSINT.
3. **Every discovered host is recursively enumerated** for its own subdomains, up to 4 label levels (`a.b.c.target.tld`).
4. **Wildcard before brute.** Unfiltered results are hallucinated hosts and wasted requests.
5. **No stop while new hosts appear.** Loop until a full pass adds <1%.

## DEPTH CONTRACT
- **L0** apex domain → **L1** host (`api.target.tld`) → **L2** sub-host (`admin.api.target.tld`) → **L3** vhost/port → **L4** alternate origin (ASN, direct IP, non-CDN).
- Each L1..L4 node re-enters this skill's pipeline as a new root (recursive call), not a dead end.
- Exit gate: `state/expansion.jsonl` shows a pass with `new_hosts / total < 0.01` **and** every source marked `done`.

## TOOL MAP (verified)
| Tool | Command |
|---|---|
| crt.sh | `curl -s "https://crt.sh/?q=%25.D&output=json" \| jq -r '.[].name_value'` |
| CertSpotter | `curl -s "https://api.certspotter.com/v1/issuances?domain=D&include_subdomains=true&expand=dns_names"` |
| OTX | `curl -s "https://otx.alienvault.com/api/v1/indicators/domain/D/passive_dns" \| jq -r '.passive_dns[].hostname'` |
| subfinder | `subfinder -d D -all -silent` |
| amass | `amass enum -passive -d D -o amass.txt` |
| assetfinder | `assetfinder --subs-only D` |
| chaos | `chaos -d D -silent` |
| findomain | `findomain -t D -q` |
| dnsgen | `cat subs.txt \| dnsgen -` |
| alterx | `alterx -l subs.txt -silent` |
| puredns | `puredns resolve perm.txt --resolvers resolvers.txt --write resolved.txt` |
| shuffledns | `shuffledns -d D -w words.txt -r resolvers.txt` |
| dnsx | `dnsx -l subs.txt -a -cname -resp -silent` |
| tlsx | `tlsx -l subs.txt -san -cn -silent` |
| asnmap | `asnmap -d D -silent` |
| mapcidr | `mapcidr -cl 10.0.0.0/24` |
| naabu | `naabu -l live.txt -top-ports 100 -silent` |
| cdncheck | `cdncheck -i live.txt -silent` |
| uncover | `uncover -q 'ssl:"D"' -silent` |
| urlfinder | `urlfinder -d D -all` |

## PIPELINE (run per root, then recurse)
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/state
# pass 1: CT + passive DNS (cheapest, highest yield)
{ curl -s "https://crt.sh/?q=%25.$D&output=json" | jq -r '.[].name_value'
  curl -s "https://crt.sh/?q=%25.$D&output=json" | jq -r '.[].common_name'
  curl -s "https://api.certspotter.com/v1/issuances?domain=$D&include_subdomains=true&expand=dns_names" | jq -r '.[].dns_names[]'
  curl -s "https://otx.alienvault.com/api/v1/indicators/domain/$D/passive_dns" | jq -r '.passive_dns[].hostname'
} 2>/dev/null | tr ',' '\n' | sed 's/\*\.//' | grep -E "\.$D$" | sort -u > $O/state/ct.txt
# pass 2: aggregators
subfinder -d $D -all -silent >> $O/state/agg.txt
assetfinder --subs-only $D >> $O/state/agg.txt
findomain -t $D -q >> $O/state/agg.txt
chaos -d $D -silent >> $O/state/agg.txt
amass enum -passive -d $D -o $O/state/amass.txt 2>/dev/null
# pass 3: permutations of everything known (not just apex)
cat $O/state/*.txt | sort -u > $O/state/known.txt
alterx -l $O/state/known.txt -silent > $O/state/perm.txt
cat $O/state/known.txt | dnsgen - >> $O/state/perm.txt
puredns resolve $O/state/perm.txt --resolvers resolvers.txt --write $O/state/resolved.txt
# pass 4: liveness + certificate expansion (SANs feed back into pass 3)
dnsx -l $O/state/resolved.txt -a -cname -resp -silent > $O/state/live.txt
tlsx -l $O/state/resolved.txt -san -cn -silent | grep -oE '[a-z0-9*._-]+\.'$D >> $O/state/known.txt
# pass 5: network surface (origin discovery, not CDN edges)
asnmap -d $D -silent > $O/state/asn.txt
cdncheck -i $O/state/live.txt -silent > $O/state/edge.txt
naabu -l $O/state/live.txt -top-ports 100 -silent > $O/state/ports.txt
# pass 6: OSINT/JS-derived hosts (feeds from other skills)
cat ~/recon/$D/urls/js.txt 2>/dev/null | unfurl domains | grep ".$D$" >> $O/state/known.txt
```

## RECURSION
```bash
# every new host that is itself a namespace (api.x.tld, admin.x.tld) becomes a new root
awk -F. 'NF>=4' $O/state/known.txt | sed -E 's/^[^.]+\.//' | sort -u > $O/state/subroots.txt
while read -r R; do bash -lc "asset-harvest-run $R" ; done < $O/state/subroots.txt   # or re-enter this skill per root
```
Track progress: `printf '%s %s\n' "$(date -Is)" "$(wc -l < $O/state/known.txt)" >> $O/state/expansion.jsonl`

## GATES
- **A:** <20 hosts on a company with a certificate history → a source is failing silently (chaos/uncover need keys) — fix sources, never compensate with brute.
- **B:** puredns output ≈ input → wildcard DNS. Capture wildcard A record, filter, re-run; unfiltered results are fiction.
- **C:** host in `edge.txt` **and** no target SAN in its cert → CDN noise; excluded from testing, kept in scope file as excluded.
- **D:** after pass 6, compute `new/total`; if ≥1% → loop again from pass 3 with the larger `known.txt`.
- **E:** all sources `done` and ratio <1% → hand off to `host-coverage` for the per-host completeness audit, then `url-js-harvest`.

## PITFALLS (measured)
- `dnsgen`/`alterx` output is enormous on >50k hosts — always resolve, never inventory blindly.
- `tlsx` on IPs returns nothing; resolve first.
- `naabu` against CDN ranges is a scope violation and yields nothing.
- `uncover`/`chaos` fail silently without API keys — verify output lines, not exit codes.
- crt.sh rate-limits hard: one request per 5-10 s, cache to `state/ct.txt` and never re-fetch in a loop.

## OUTPUT
```
$O/hosts.txt              final in-scope hosts
$O/state/known.txt        all discovered names (append-only)
$O/state/live.txt         host + A/CNAME
$O/state/ports.txt        host:port
$O/state/edge.txt         CDN/WAF classification
$O/state/expansion.jsonl  per-pass growth counters
```
