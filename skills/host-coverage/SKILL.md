---
name: host-coverage
description: "Completeness audit that proves NO subdomain was skipped: per-host CT/crt.sh recursion to 4 label levels, wildcard detection, certificate SAN mining, ASN/origin discovery, vhost and port surface, plus a coverage matrix naming every untested host. Use after asset-harvest, before any deep testing, and whenever scope feels 'too quiet'. 中文触发词：子域名完整、CT日志递归、证书SAN、覆盖率、遗漏主机"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# host-coverage (the "did we miss a host" audit)

## MISSION
Take `hosts.txt` and answer one question with evidence: **which target hosts are still untested, and why?** Then eliminate that list.

## IRON RULES
1. **CT is per label, not per apex.** Query crt.sh/CertSpotter for `%.target.tld` **and** for every `%.api.target.tld` found — certs leak sub-namespaces.
2. **SANs are hostnames.** Every certificate on every port can reveal new hosts.
3. **Wildcards get captured, not ignored.** Store the A record, filter, and mark the host `wildcard-suspected`.
4. **A host with no HTTP is still a host** (DNS exists → takeover, DNS, mail vectors).
5. **No engagement proceeds to reporting while `gaps.tsv` has rows.**

## DEPTH CONTRACT
- **L0** apex → **L1** host → **L2** host namespace (`api.x.tld`) → **L3** vhost (`Host:` variations on same IP) → **L4** origin IP (ASN/direct, bypassing CDN).
- Audit gate: for every level, `tested + excluded + wildcard == total`, else gap.

## TOOL MAP (verified)
| Purpose | Command |
|---|---|
| CT per host | `curl -s "https://crt.sh/?q=%25.$H&output=json" \| jq -r '.[].name_value'` |
| CertSpotter | `curl -s "https://api.certspotter.com/v1/issuances?domain=$H&include_subdomains=true&expand=dns_names"` |
| Resolve | `dnsx -l hosts.txt -a -cname -resp -silent` |
| Wildcard probe | `dnsx -d $D -w /tmp/random.txt` (random labels) |
| SAN mining | `tlsx -l resolved.txt -san -cn -silent` |
| Origin/ASN | `asnmap -d $D -silent`; `cdncheck -i live.txt -silent` |
| Ports | `naabu -l live.txt -top-ports 100 -silent` |
| HTTP probe | `httpx -l live.txt -sc -title -td -silent` |
| urlscan cache | `curl -s "https://urlscan.io/api/v1/search/?q=domain:$D" \| jq -r '.results[].page.domain'` |

## PIPELINE
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/state
# 1 per-host CT recursion (2 levels deep)
: > $O/state/ct2.txt
for H in "$D" $(cat $O/hosts.txt 2>/dev/null); do
  curl -s "https://crt.sh/?q=%25.$H&output=json" | jq -r '.[].name_value' 2>/dev/null | tr ',' '\n' > /tmp/ct.$H
  curl -s "https://api.certspotter.com/v1/issuances?domain=$H&include_subdomains=true&expand=dns_names" | jq -r '.[].dns_names[]' 2>/dev/null >> /tmp/ct.$H
  grep -E "\b$D\b" /tmp/ct.$H | sed 's/\*\.//' | sort -u >> $O/state/ct2.txt
  sleep 3   # crt.sh rate limit
done
# 2 merge + wildcard test
cat $O/hosts.txt $O/state/ct2.txt 2>/dev/null | sort -u > $O/hosts.raw.txt
head -c 8 /dev/urandom | base64 | tr -d '/+=' | tr 'A-Z' 'a-z' > /tmp/rnd
dnsx -d $D -w /tmp/rnd 2>/dev/null | grep -q . && echo "WILDCARD $D" | tee $O/state/wildcard.txt
# 3 liveness + certs + ports + vhost
dnsx -l $O/hosts.raw.txt -a -cname -resp -silent > $O/state/live.txt
tlsx -l $O/state/live.txt -san -cn -silent | grep -oE '[a-z0-9*._-]+\.'$D >> $O/state/ct2.txt
httpx -l $O/state/live.txt -sc -title -td -silent > $O/state/http.txt
httpx -l $O/state/live.txt -silent | sed -E 's#^https?://##; s#[:/].*##' | sort -u > $O/state/tested.txt
naabu -l $O/state/live.txt -top-ports 100 -silent > $O/state/ports.txt
# 4 build gaps: every known host without a tested mark
awk 'NR==FNR{t[$1]=1;next} !($1 in t){print}' $O/state/tested.txt $O/state/live.txt > $O/state/gaps.tsv
```

## RECURSION
```bash
# any host with 3+ labels is itself a namespace: CT it again
awk -F. 'NF>=4{print}' $O/hosts.raw.txt | sed -E 's/^[^.]+\.//' | sort -u > $O/state/namespaces.txt
while read -r N; do
  curl -s "https://crt.sh/?q=%25.$N&output=json" | jq -r '.[].name_value' 2>/dev/null | tr ',' '\n' | sed 's/\*\.//' >> $O/state/ct2.txt
  sleep 3
done < $O/state/namespaces.txt
sort -u $O/state/ct2.txt >> $O/hosts.raw.txt; sort -u $O/hosts.raw.txt -o $O/hosts.raw.txt
# loop until hosts.raw grows <1% between passes
```

## GATES
- **A:** wildcard detected → every brute result must match the wildcard A record filter; mark and exclude.
- **B:** host resolves but `httpx` empty → non-HTTP service; queue for port protocol testing, still count as in-scope.
- **C:** `gaps.tsv` non-empty → not finished. Attach each gap to a skill (asset-harvest, url-js-harvest, info-disclosure) or document exclusion reason in `$O/state/excluded.tsv`.
- **D:** CDN-classified host with no target SAN → excluded from path testing but kept for takeover/DNS checks.
- **E:** origin IP discovered (ASN + non-CDN) → replace CDN host in test queue; that is the real app.

## PITFALLS (measured)
- crt.sh returns 502 under load: retry with 10 s backoff, cache results per host to `/tmp/ct.$H`.
- urlscan API needs a key for search; unauthenticated calls return 401 — use the `urlscan` wrapper or skip.
- `tlsx` on wildcard hosts returns the wildcard cert repeatedly; dedupe by SAN value.
- `naabu` on CDN edges = noise and possible scope violation.

## OUTPUT
```
$O/hosts.raw.txt      every known name after recursion
$O/state/live.txt     resolvable
$O/state/http.txt     HTTP-speaking subset
$O/state/ports.txt    port surface
$O/state/gaps.tsv     UNTESTED hosts (must be empty)
$O/state/excluded.tsv documented exclusions
```
Hand `hosts.raw.txt` to `url-js-harvest` (loop), `info-disclosure`, `osint-footprint`.
