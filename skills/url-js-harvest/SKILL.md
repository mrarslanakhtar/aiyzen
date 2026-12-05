---
name: url-js-harvest
description: "Aggressive URL and JavaScript discovery with the installed 14-tool arsenal (gau, waybackurls, waymore, waybackpack, subjs, getJS, katana, hakrawler, gospider, cariddi, meg, feroxbuster, gobuster, dirsearch). Use when you have live hosts and need every reachable URL and JS bundle, when a target is an SPA, when archives may hold deleted endpoints, or before any endpoint/secret mining. 中文触发词：URL收集、JS收集、爬虫、目录扫描、历史存档、攻击面"
version: 1.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-js-harvest

Goal: every URL a browser can reach and every `.js` it can load. Not "some". Archives answer for the past, crawlers answer for now, fuzzers answer for what nobody linked.

## IRON RULES

1. **Archives before crawling.** Passive history costs no target requests and finds dead endpoints that return 200 today.
2. **Crawl with JS execution** (katana `-jc`) or you miss SPA routes entirely.
3. **Fuzz only after crawl+archive.** Otherwise you fuzz names the app already told you.
4. **Every fuzzer needs a status filter.** Unfiltered output is 95% 404s.
5. **Timebox:** 10 min archives, 10 min crawl, 10 min fuzz per host, then move.
6. **Kill rule:** a `200` that is the CDN default page, a soft-404, or a WAF block is not a URL — dedupe by body hash, not status code.

## TOOL MAP (verified flags on this host)

| Tool | Verified invocation | Note |
|---|---|---|
| gau | `gau --threads 5 --providers wayback,commoncrawl,otx,urlscan D` | multi-provider history |
| waybackurls | `waybackurls D` | stdin domain, zero config |
| waymore | `waymore -i D -mode U -oU $O/waymore.txt` | modes U/R/B |
| waybackpack | `waybackpack D --list` / `waybackpack D -d out/` | download snapshots |
| subjs | `subjs -i urls.txt -c 10` | extract JS refs from pages |
| getJS | `getJS --url https://D --complete` | depth-1 JS scraper |
| katana | `katana -u https://D -jc -d 3 -silent` | headless JS crawl |
| hakrawler | `echo https://D \| hakrawler -d 2 -subs` | fast link spider |
| gospider | `gospider -s https://D -d 3 --js --robots` | robots+sitemap aware |
| cariddi | `cat urls.txt \| cariddi -cache -e -err -s` | stdin only, no `-l` |
| meg | `meg paths.txt hosts.txt out` | **paths first**, hosts need `https://` |
| feroxbuster | `feroxbuster -u https://D -w words.txt -x js,json -d 2` | recursive, smart filters |
| gobuster | `gobuster dir -u https://D -w words.txt -x js` | stateless fallback |
| dirsearch | `dirsearch -u https://D -e js,json -r` | recursive, slower |

## PIPELINE

```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/urls
# 1 history (no target traffic)
gau --threads 5 D                    > $O/urls/gau.txt
waybackurls D                        >> $O/urls/gau.txt
waymore -i D -mode U -oU $O/urls/waymore.txt
# 2 live crawl (JS executed)
katana -u https://D -jc -d 3 -silent > $O/urls/katana.txt
echo https://D | hakrawler -d 2 -subs >> $O/urls/katana.txt
gospider -s https://D -d 3 --js --robots -q >> $O/urls/katana.txt
# 3 normalize, then extract JS
cat $O/urls/*.txt | grep -E '^https?://' | sort -u > $O/urls/all.txt
grep -Ei '\.js(\?|$)' $O/urls/all.txt | sort -u > $O/urls/js.txt
subjs -i $O/urls/all.txt -c 10       >> $O/urls/js.txt
getJS --url https://D --complete     >> $O/urls/js.txt
sort -u $O/urls/js.txt -o $O/urls/js.txt
# 4 content discovery on the surviving hosts
feroxbuster -u https://D -w words.txt -x js,json -d 2 -C 404 -o $O/urls/ferox.txt
# 5 mass path probe across many hosts (paths first, scheme in hosts)
printf 'https://a.D\nhttps://b.D\n' > $O/urls/hosts.txt
printf '/robots.txt\n/sitemap.xml\n/.well-known/security.txt\n' > $O/urls/paths.txt
meg $O/urls/paths.txt $O/urls/hosts.txt $O/megout
```

## DECISION GATES

- **Gate A (after step 1):** zero archive URLs on a 5+ year-old domain = the provider list is wrong (gau `--providers`), not a rare target.
- **Gate B (after step 2):** katana output has no `.js` and page source does → you ran without `-jc`.
- **Gate C (before fuzzing):** dedupe by `uro` first (see `url-normalization`); fuzzing duplicates multiplies requests, not findings.
- **Gate D (after step 4):** every hit identical length/body → soft-404. Re-run with `-C 200 --filter-lines N` or stop.
- **Gate E:** a JS file that 403s through the CDN but 200s with a direct origin Host header → pivot to the origin, do not give up on the bundle.

## PITFALLS (measured here)

- `meg` takes **paths file first**, and host entries must include the scheme (`https://D`); a bare hostname yields `unsupported protocol scheme ""`.
- `cariddi` reads targets from stdin; there is no `-l` flag in the installed build.
- `waybackpack D --list` prints snapshot URLs, it does not download — use `-d dir`.
- `dirsearch` and `feroxbuster` both follow redirects by default; on a login-gated host that means every hit is the login page. Add `-C 302`.
- `getJS --complete` rewrites `/x.js` to absolute; without it you get unusable relative paths.

## OUTPUT CONTRACT

```
$O/urls/all.txt   unique URLs (post-uro)
$O/urls/js.txt    unique JS bundle URLs
$O/urls/ferox.txt discovered paths
$O/megout/        raw saved responses
```

Hand `js.txt` to `js-endpoint-mining`. Hand `all.txt` to `url-normalization` before any fuzz/param work.
