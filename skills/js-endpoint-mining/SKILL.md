---
name: js-endpoint-mining
description: "Deep, recursive endpoint/parameter/secret mining from every JS bundle of every host with 14 tools (jsluice jsmine LinkFinder SecretFinder xnLinkFinder mantra JSA trufflehog gitleaks gitjacker git-dumper apkleaks noseyparker shhgit). Use when bundles exist and you must reach hidden APIs, admin routes, internal hosts, hardcoded credentials, exposed .git, APKs. Mine -> prove -> recurse into discovered APIs. 中文触发词：JS分析、接口挖掘、隐藏API、密钥泄露、源码泄露、.git"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-endpoint-mining (v2 — mine, prove, recurse)

## MISSION
Turn every bundle into: (a) endpoint list, (b) parameter list, (c) verified credentials, (d) recovered source. Then **recurse**: every endpoint becomes an input to a deeper pass, every recovered source map becomes a new bundle to mine.

## IRON RULES
1. **Per bundle, three engines minimum** (jsluice + LinkFinder + jsmine). Single-engine mining misses 30-50% of paths.
2. **Every endpoint gets proof** (`status size hash`) before it is called a finding.
3. **A secret is a lead until verified.** Verify or downgrade. Never report "possible key".
4. **`.git` check precedes all mining** (30 s, total compromise).
5. **Recurse:** endpoints containing `/api/`, `/internal/`, `/v2/` are new roots — enumerate them like a new host.
6. **No stop until** every bundle is mined, every candidate probed, and 2 consecutive passes add no new endpoint.

## DEPTH CONTRACT
- **L2** bundle → **L3** endpoint → **L4** param/role → **L5** second-order (stored value rendered elsewhere, uploaded file parsed, webhook fetched).
- Every endpoint family (`/api/admin/*`, `/internal/*`) is enumerated with its own wordlist, not just listed.
- Exit: `$O/state/mine.tsv` shows each JS file `mined=done proved=done`, and pass growth <1%.

## TOOL MAP (verified)
| Tool | Command |
|---|---|
| jsluice | `jsluice urls f.js` / `jsluice secrets f.js` |
| jsmine | `jsmine -u URL -o out.json` / `-f local.js` |
| LinkFinder | `LinkFinder -i f.js -o cli` |
| SecretFinder | `SecretFinder -i f.js -o cli` |
| xnLinkFinder | `xnLinkFinder -i https://H -sf H -o cli -d 1` (**-sf required**) |
| mantra | `mantra https://H/app.js -s` |
| JSA | `JSA -v -f https://H/app.js` (TTY) |
| trufflehog | `trufflehog filesystem . --only-verified` |
| gitleaks | `gitleaks detect -s . -v` |
| gitjacker | `gitjacker https://H -o out` |
| git-dumper | `git-dumper https://H/.git out` |
| apkleaks | `apkleaks -f app.apk -o out.txt` |
| noseyparker | `noseyparker scan . && noseyparker report` |
| shhgit | `shhgit -config-path .` |

## PIPELINE
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/mine $O/state
# 0 repository check on EVERY host
while read -r H; do
  code=$(curl -sk -o /dev/null -w '%{http_code}' "https://$H/.git/HEAD")
  [ "$code" = 200 ] && echo "$H git-exposed" | tee -a $O/state/git.txt
done < $O/hosts.txt
# 1 download every bundle once
while read -r u; do f=$O/mine/$(echo "$u"|md5sum|cut -c1-8).js; curl -skL "$u" -o "$f"; done < $O/urls/js.txt
# 2 three-engine extraction
for f in $O/mine/*.js; do
  jsluice urls "$f"        >> $O/mine/raw.txt 2>/dev/null
  LinkFinder -i "$f" -o cli >> $O/mine/raw.txt 2>/dev/null
  jsmine -f "$f" -o "$f.json" >/dev/null 2>&1
done
jq -r '.findings[]?.value' $O/mine/*.json 2>/dev/null >> $O/mine/raw.txt
sort -u $O/mine/raw.txt | grep -E '^(/|https?://)' > $O/mine/urls.txt
# 3 secrets (corpus-wide, two engines)
cat $O/mine/*.js > $O/mine/all.js
noseyparker scan $O/mine >/dev/null && noseyparker report
SecretFinder -i $O/mine/all.js -o cli
# 4 repos/APKs when present
for H in $(cut -d' ' -f1 $O/state/git.txt 2>/dev/null); do gitjacker "https://$H" -o $O/mine/git_$H; done
gitleaks detect -s $O/mine -v; trufflehog filesystem $O/mine --only-verified
# 5 proof for every candidate (this is the only evidence)
while read -r p; do
  for base in https://$D $(head -3 $O/hosts.txt | sed 's|^|https://|'); do
    printf '%s %s\n' "$base$p" "$(curl -sk -o /dev/null -w '%{http_code} %{size_download} %{content_type}' "$base$p")"
  done
done < $O/mine/urls.txt > $O/mine/proof.txt
```

## RECURSION
```bash
# endpoints that look like API roots -> deep enumeration
grep -E '/(api|internal|admin|v[0-9]+)/' $O/mine/urls.txt | awk -F/ '{print "/"$2"/"$3"/"}' | sort -u > $O/state/api_roots.txt
while read -r R; do
  feroxbuster -u "https://$D$R" -w api_words.txt -d 2 -C 404 -o $O/mine/deep_$(echo $R|tr '/' '_').txt
done < $O/state/api_roots.txt
# recovered source maps -> re-mine (js-deobfuscation output)
find $O/deob -name '*.js' 2>/dev/null -exec jsluice urls {} \; >> $O/mine/raw2.txt
```

## GATES
- **A:** 3 engines return identical lists → extraction saturated; switch budget to proof + param discovery.
- **B:** 200 + identical body across unrelated paths → catch-all router; require JSON content-type or body diff.
- **C:** recovered `.git` → stop JS work; the repo usually holds CI secrets, env files, test creds.
- **D:** secret in 2+ bundles but `--only-verified` fails → public key/analytics id; demote to informational.
- **E:** zero verified findings after full pass → mandatory pivots: parameter fuzzing on proofed endpoints, auth-state diff (anon vs user), second host from `hosts.txt`, mobile APK if in scope.

## PITFALLS (measured)
- `xnLinkFinder` refuses to run without `-sf`.
- `JSA` uses stdin when not a TTY — `-f` is ignored in pipes; run under a TTY or pipe the JS list.
- `jsmine` uses `--help` (not `-h`); output is JSON only with `-o`.
- `SecretFinder` on a 5 MB combined file is slow — split per host.
- `gitleaks detect -s` on huge dirs is minutes; scope to `$O/mine`.

## OUTPUT
```
$O/mine/urls.txt   candidate endpoints
$O/mine/proof.txt  URL status size type   <- evidence
$O/mine/all.js     combined corpus for secret engines
$O/state/api_roots.txt deep-enumeration frontier
```
