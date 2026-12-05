---
name: js-endpoint-mining
description: "Aggressive endpoint, parameter and secret mining from JavaScript and repositories with the installed 14-tool arsenal (jsluice, jsmine, LinkFinder, SecretFinder, xnLinkFinder, mantra, JSA, trufflehog, gitleaks, gitjacker, git-dumper, apkleaks, noseyparker, shhgit). Use after url-js-harvest produced JS URLs, when hunting hidden APIs, hardcoded keys, internal hosts, admin routes, or exposed .git/APK artifacts. 中文触发词：JS分析、接口挖掘、密钥泄露、源码泄露、隐藏参数、敏感信息"
version: 1.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-endpoint-mining

A JS bundle is a **route table plus credentials**, shipped to every visitor. Your job is to read it faster than the app's own developers did.

## IRON RULES

1. **One bundle at a time, then fan out.** Mining 500 bundles with 5 tools simultaneously produces 5 identical truncated lists.
2. **Every endpoint must be proven reachable** before it enters the report: request it, keep the status/length/body-hash.
3. **A secret is not a finding until it authenticates.** `trufflehog --only-verified` or replay it yourself. Unverifiable high-entropy strings are noise; report them as leads, never as impact.
4. **`.git` beats every JS trick.** Check `/.git/HEAD` first — 30-second check, total repo compromise.
5. **Timebox:** 2 min per bundle for extraction, 1 min per unique endpoint for liveness. 30 endpoints with proof beats 900 without.
6. **Kill rule:** endpoint returns the SPA shell (`<div id="root">`) for every path → it is a catch-all router, not an API. Drop it.

## TOOL MAP (verified flags on this host)

| Tool | Verified invocation | Use |
|---|---|---|
| jsluice | `jsluice urls bundle.js` / `jsluice secrets bundle.js` | AST-accurate, best signal/noise |
| jsmine | `jsmine -u https://D/app.js -o out.json` / `-f local.js` | endpoints + 40 secret types, JSON report |
| LinkFinder | `LinkFinder -i bundle.js -o cli` | classic regex endpoints |
| SecretFinder | `SecretFinder -i bundle.js -o cli` | 90+ regexes, JS-beautified |
| xnLinkFinder | `xnLinkFinder -i https://D -sf D -o cli -d 1` | **`-sf` is mandatory** |
| mantra | `mantra https://D/app.js -s` | regex pack over JS, positional URL |
| JSA | `JSA -v -f https://D/app.js` | 2nd/3rd-level JS discovery; needs TTY or stdin |
| trufflehog | `trufflehog filesystem . --only-verified` | verified secrets in files/git |
| gitleaks | `gitleaks detect -s . -v` | git history + working tree |
| gitjacker | `gitjacker https://D -o outdir` | downloads exposed `.git` |
| git-dumper | `git-dumper https://D/.git outdir` | rebuild repo from `.git` |
| apkleaks | `apkleaks -f app.apk -o out.txt` | mobile endpoints/secrets |
| noseyparker | `noseyparker scan . && noseyparker report` | fast corpus secret scan |
| shhgit | `shhgit -config-path .` | live-repo secret watch (needs config/token) |

## PIPELINE

```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/mine
# 0 the 30-second repo check
curl -s -o /dev/null -w '%{http_code}\n' https://$D/.git/HEAD   # 200 => gitjacker/git-dumper now
# 1 download bundles once
while read -r u; do f=$O/mine/$(echo "$u" | md5sum | cut -c1-8).js; curl -sL "$u" -o "$f"; done < $O/urls/js.txt
# 2 extract (union, then dedupe)
for f in $O/mine/*.js; do
  jsluice urls "$f"      >> $O/mine/urls.raw 2>/dev/null
  LinkFinder -i "$f" -o cli >> $O/mine/urls.raw 2>/dev/null
  jsmine -f "$f" -o "$f.json" >/dev/null 2>&1
done
jq -r '.findings[]?.value' $O/mine/*.json | sort -u >> $O/mine/urls.raw
sort -u $O/mine/urls.raw | grep -E '^(/|https?://)' > $O/mine/urls.txt
# 3 secrets on the corpus, twice with different engines
cat $O/mine/*.js > $O/mine/all.js
noseyparker scan $O/mine && noseyparker report
SecretFinder -i $O/mine/all.js -o cli 2>/dev/null
# 4 repo artefacts
gitjacker https://$D -o $O/mine/git && gitleaks detect -s $O/mine/git -v
trufflehog filesystem $O/mine/git --only-verified
# 5 liveness proof for every endpoint
awk '{print "https://'"$D"'"$0}' $O/mine/urls.txt | grep -v 'http.*http' > $O/mine/candidates.txt
while read -r u; do
  printf '%s %s\n' "$u" "$(curl -sk -o /dev/null -w '%{http_code} %{size_download}' "$u")"
done < $O/mine/candidates.txt > $O/mine/proof.txt
```

## DECISION GATES

- **Gate A:** same endpoint set from 3 tools → stop extracting, start proving. Diminishing returns are measurable.
- **Gate B:** `200` + identical body length across unrelated paths → catch-all; require a JSON content-type or a body diff to accept.
- **Gate C:** secret appears in 2+ independent bundles and `--only-verified` fails → it is a public key/analytics id. Downgrade to informational.
- **Gate D:** `.git` reachable → all JS extraction is now secondary; the repo usually contains config, CI secrets, and test credentials.
- **Gate E:** endpoint requires a JWT you do not have → try it with an anonymous token and with another account's token before calling it IDOR; document both.

## PITFALLS (measured here)

- `xnLinkFinder` **refuses to run** without `-sf` (scope filter) — mandatory since v8.
- `JSA` checks `sys.stdin.isatty()` first: in a pipe it reads stdin and ignores `-f`. Use a TTY, or feed it the JS URL list on stdin.
- `jsmine` uses `--help`, not `-h` (click CLI).
- `mantra` flags only adjust output; the target URL is positional.
- `unwebpack`/`sourcemapper` belong to `js-deobfuscation`; do not inline them here.
- `gitleaks detect -s .` on a 10k-file repo takes minutes — scope `-s` to the artefact dir.
- A secret in a sourcemap counts twice (source + map). Dedupe by secret value, not by file.

## OUTPUT CONTRACT

```
$O/mine/urls.txt      unique candidate endpoints
$O/mine/proof.txt     URL status length  (the only accepted evidence)
$O/mine/*.json        jsmine structured findings
$O/mine/git/          recovered repository (if any)
```

Escalate to a web-bug skill only with `proof.txt` lines showing non-200 or size anomalies. Everything else stays a lead.
