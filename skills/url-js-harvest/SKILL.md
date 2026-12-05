---
name: url-js-harvest
description: "Recursive URL and JavaScript discovery across EVERY harvested host with 14 tools (gau waybackurls waymore waybackpack subjs getJS katana hakrawler gospider cariddi meg feroxbuster gobuster dirsearch). Use after asset-harvest, when a host is an SPA, when archives may hold deleted endpoints, or when a crawl stopped early. Crawl depth 3+, archive every host, fuzz every surviving path family. 中文触发词：URL收集、JS收集、深层爬取、目录爆破、历史存档"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-js-harvest (v2 — per-host, depth-first, looped)

## MISSION
For **each** host in `$O/hosts.txt`: every reachable URL and every JavaScript bundle, at depth ≥3, from archives + live crawl + fuzz. Then re-queue every new host and every new path family until the frontier drains.

## IRON RULES
1. **Loop over hosts, not the apex.** `while read h; do ... done < hosts.txt` is the default shape of every command here.
2. **Archives first** (no target traffic), **crawl second** (JS executed), **fuzz last** (named paths only).
3. **SPA check is mandatory:** if the HTML has `<div id="root">`/`__NEXT_DATA__`, static crawl is worthless — `katana -jc` or nothing.
4. **New host found mid-crawl → append to `hosts.txt` and queue it.** Breadth expansion is not optional.
5. **No stop until** 3 full host passes add <1% URLs.

## DEPTH CONTRACT
- **L1 host** → **L2 path family** (`/api/v1/`, `/admin/`) → **L3 endpoint** → **L4 param/role** → **L5 second-order** (stored value, uploaded file, webhook).
- Each L2 family gets its own fuzz run with a family-specific wordlist; do not fuzz `/api/` with a generic web wordlist.
- Frontier file: `$O/state/urls.frontier` — append new URLs; a URL leaves the frontier only after crawl + probe.
- Exit: frontier empty **and** every host has `archives=done crawl=done fuzz=done` in `$O/state/hosts.tsv`.

## TOOL MAP (verified)
| Tool | Command |
|---|---|
| gau | `gau --threads 5 --providers wayback,commoncrawl,otx,urlscan H` |
| waybackurls | `waybackurls H` |
| waymore | `waymore -i H -mode U -oU out.txt` |
| waybackpack | `waybackpack H --list` / `-d dir` |
| subjs | `subjs -i urls.txt -c 10` |
| getJS | `getJS --url https://H --complete` |
| katana | `katana -u https://H -jc -d 3 -silent` |
| hakrawler | `echo https://H \| hakrawler -d 2 -subs` |
| gospider | `gospider -s https://H -d 3 --js --robots` |
| cariddi | `cat urls.txt \| cariddi -cache -e -err -s` |
| meg | `meg paths.txt hosts.txt out` (paths first, `https://` in hosts) |
| feroxbuster | `feroxbuster -u https://H -w words.txt -x js,json -d 2 -C 404` |
| gobuster | `gobuster dir -u https://H -w words.txt -x js` |
| dirsearch | `dirsearch -u https://H -e js,json -r` |

## PIPELINE
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/state $O/urls
: > $O/urls/all.txt
while read -r H; do
  [ -z "$H" ] && continue
  tag=$(echo "$H" | tr '.' '_')
  # 1 archives (no target traffic)
  gau --threads 5 --providers wayback,commoncrawl,otx,urlscan "$H"    > $O/urls/$tag.arch
  waybackurls "$H"                                                  >> $O/urls/$tag.arch
  # 2 live crawl, JS executed
  katana -u "https://$H" -jc -d 3 -silent                            > $O/urls/$tag.crawl
  echo "https://$H" | hakrawler -d 2 -subs                          >> $O/urls/$tag.crawl
  gospider -s "https://$H" -d 3 --js --robots -q                    >> $O/urls/$tag.crawl
  # 3 JS set + new hosts (feedback)
  cat $O/urls/$tag.arch $O/urls/$tag.crawl | grep -Ei '\.js(\?|$)' | sort -u > $O/urls/$tag.js
  cat $O/urls/$tag.arch $O/urls/$tag.crawl | unfurl domains | grep "\.$D$" >> $O/state/new_hosts.txt
  # 4 fuzz surviving path families
  feroxbuster -u "https://$H" -w words.txt -x js,json -d 2 -C 404 -o $O/urls/$tag.ferox
  cat $O/urls/$tag.* | grep -E '^https?://'                              >> $O/urls/all.txt
  printf '%s\tarchives=done\tcrawl=done\tfuzz=done\n' "$H"            >> $O/state/hosts.tsv
done < $O/hosts.txt
# 5 global normalize + JS union
uro -i $O/urls/all.txt -o $O/urls/clean.txt
cat $O/urls/*.js | sort -u > $O/urls/js.txt
```

## RECURSION
```bash
# new hosts discovered in URLs -> back to asset-harvest, then this skill
sort -u $O/state/new_hosts.txt >> $O/hosts.txt; sort -u $O/hosts.txt -o $O/hosts.txt
# path families discovered -> family-specific fuzz (deeper, not wider)
unfurl paths < $O/urls/clean.txt | awk -F/ 'NF>2{print "/"$2"/"$3"/"}' | sort -u > $O/state/families.txt
while read -r F; do
  feroxbuster -u "https://$D$F" -w family_words.txt -d 2 -C 404 -o $O/urls/fam_$(echo $F|tr '/' '_').txt
done < $O/state/families.txt
# repeat until: wc -l diff between passes < 1%
```

## GATES
- **A:** host returns 200 but crawl sees no `.js` and page source has `.js` → `-jc` missing.
- **B:** every fuzz hit is 200 with identical length → soft-404; add `-C 404 --filter-lines N` or stop fuzzing that host.
- **C:** katana output has API paths but no HTML links → app is JSON-only; switch to API fuzzing with `kiterunner`/`feroxbuster -x json`.
- **D:** archive set empty on a 5+ year domain → provider list wrong (gau `--providers`), not a clean target.
- **E:** new host ratio ≥1% per pass → queue and loop; do not "finish" the skill.

## PITFALLS (measured)
- `meg`: **paths file first**, host lines with `https://`; bare host → `unsupported protocol scheme ""`; output dir must exist.
- `cariddi` reads stdin only in this build (no `-l`).
- `waybackpack --list` lists snapshots; `-d` downloads.
- `dirsearch -r` + login-gated host = every hit is the login page; add `-C 302`.
- `getJS --complete` required for absolute paths.

## OUTPUT
```
$O/urls/all.txt   every URL seen (pre-dedupe)
$O/urls/clean.txt post-uro unique set
$O/urls/js.txt    every JS bundle URL
$O/state/hosts.tsv per-host pass status
$O/state/new_hosts.txt feedback to asset-harvest
```
