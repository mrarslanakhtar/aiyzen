---
name: asset-harvest
description: "Aggressive subdomain, asset and network-surface harvesting with the locally installed 18-tool arsenal (subfinder, amass, assetfinder, chaos, findomain, dnsgen, alterx, puredns, shuffledns, massdns, dnsx, tlsx, asnmap, cdncheck, mapcidr, naabu, uncover, urlfinder). Use when starting recon on a domain, expanding a scope, enumerating certificates/DNS/ASN ranges, or when a prior pass returned suspiciously few hosts. 中文触发词：子域名枚举、资产收集、信息收集、攻击面、ASN、端口扫描"
version: 1.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# asset-harvest

You are not building a "nice list". You are building the smallest list that contains every host an attacker could resolve **today**.

## IRON RULES

1. **Passive first, brute second, scan last.** Anything else wastes minutes on hosts DNS already knows.
2. **Never trust one source.** Each of subfinder/chaos/amass/assetfinder/findomain uses a different dataset. Union them or you are guessing.
3. **Wildcard DNS kills results silently.** Run puredns `--wildcard` filtering before you believe a bruteforce.
4. **Timebox:** 10 min passive, 10 min permutations, 5 min TLS/CDN triage, ports only for hosts that answered HTTP.
5. **Kill rule:** a host that resolves to the CDN edge, has no certificate, and returns the CDN default page is noise — drop it, do not enumerate its paths.

## TOOL MAP (verified flags on this host)

| Tool | Verified invocation | Why it exists |
|---|---|---|
| subfinder | `subfinder -d D -all -silent` | best single passive source |
| assetfinder | `assetfinder --subs-only D` | crt.sh + rapid7 aggregation |
| amass | `amass enum -passive -d D -o amass.txt` | historic/OSINT graph, slow but unique |
| chaos | `chaos -d D -silent` | ProjectDiscovery corpus, needs PDCP key |
| findomain | `findomain -t D -q` | certstream + APIs |
| dnsgen | `cat subs.txt \| dnsgen - > perm.txt` | cheap permutations (no `-h` flag) |
| alterx | `alterx -l subs.txt -silent > perm.txt` | DSL permutations, richer than dnsgen |
| puredns | `puredns resolve perm.txt --resolvers resolvers.txt --write resolved.txt` | wildcard-safe mass resolution |
| shuffledns | `shuffledns -d D -w words.txt -r resolvers.txt -o out.txt` | active bruteforce via massdns |
| massdns | `massdns -r resolvers.txt -t A -o S list.txt` | raw backend, use through puredns/shuffledns |
| dnsx | `dnsx -l subs.txt -a -resp -silent` | A/CNAME + status, fast filter |
| tlsx | `tlsx -l subs.txt -san -cn -silent` | cert SANs = new hostnames, not just ports |
| cdncheck | `cdncheck -i hosts.txt -silent` | separates origin from CDN/WAF edge |
| asnmap | `asnmap -d D -silent` | org → CIDR ranges |
| mapcidr | `mapcidr -cl 10.0.0.0/24 -o cidrs.txt` | range math, slicing |
| naabu | `naabu -l hosts.txt -top-ports 100 -silent` | port truth before web probing |
| uncover | `uncover -q 'ssl:"D"' -silent` | Shodan/Censys/FOFA pivot, needs keys |
| urlfinder | `urlfinder -d D -all` | AlienVault/CommonCrawl URLs → hosts |

## PIPELINE

```bash
D=target.tld; O=~/recon/$D; mkdir -p $O
# 1 passive union
subfinder -d $D -all -silent            > $O/subfinder.txt
assetfinder --subs-only $D             >> $O/passive.txt
findomain -t $D -q                     >> $O/passive.txt
chaos -d $D -silent                    >> $O/passive.txt
amass enum -passive -d $D -o $O/amass.txt
cat $O/*.txt | sort -u                 > $O/subs.txt
# 2 permutations + wildcard-safe resolve
cat $O/subs.txt | dnsgen -             > $O/perm.txt
alterx -l $O/subs.txt -silent         >> $O/perm.txt
puredns resolve $O/perm.txt --resolvers resolvers.txt --write $O/resolved.txt
# 3 liveness
dnsx -l $O/resolved.txt -a -resp -silent > $O/live.txt
# 4 cert expansion (feeds back into step 2 once, then stop)
tlsx -l $O/resolved.txt -san -cn -silent | grep -oE '[a-z0-9.-]+\.'$D > $O/san.txt
# 5 edge vs origin
cdncheck -i $O/live.txt -silent > $O/edge.txt
# 6 ranges + ports
asnmap -d $D -silent > $O/cidr.txt
naabu -l $O/live.txt -top-ports 100 -silent > $O/ports.txt
```

## DECISION GATES

- **Gate A (after step 1):** `< 20` unique hosts on a real company → a source is broken (chaos key, amass timeout). Fix the source, do not brute-force to compensate.
- **Gate B (after step 2):** puredns output ≈ perm input → wildcard `*.D` exists. Capture the wildcard IP, filter it, and stop trusting brute results until filtered.
- **Gate C (after step 5):** host appears in `cdncheck` as CDN **and** its cert SANs contain no target domain → drop.
- **Gate D (before ports):** scanning a CDN range is a scope violation and produces nothing. Only `naabu` the origin set.

## PITFALLS (measured here)

- `uncover` and `chaos` fail silently without API keys — check exit output, not just exit code.
- `dnsgen` has no `-h`; it takes a filename argument or `-` for stdin.
- `massdns` panics on a missing resolvers file; always ship `resolvers.txt` (public list) beside it.
- `tlsx` on an IP literal returns nothing — resolve first.
- `subfinder -all` is 3-5x slower; use `-all` only on the apex domain, plain mode on subdomains.

## OUTPUT CONTRACT

```
$O/subs.txt     unique hostnames (no scheme)
$O/live.txt     host + A record
$O/edge.txt     cdn/waf classified
$O/ports.txt    host:port
$O/cidr.txt     asn ranges
```

Hand `live.txt` to `url-js-harvest`. Nothing else leaves this skill.
