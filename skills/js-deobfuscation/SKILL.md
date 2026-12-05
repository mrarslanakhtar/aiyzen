---
name: js-deobfuscation
description: "Recover readable source from every bundled/minified/obfuscated JS asset, recursively: sourcemap ladder, webpack/vite unpacking, beautify, AST deobfuscation, dependency CVE triage with 6 tools (unwebpack-sourcemap sourcemapper js-beautify synchrony webcrack retire). Use on any unreadable bundle, when a .js.map may be exposed, before version-disclosure or dependency-CVE reporting, or when mining stalled on a single-line blob. 中文触发词：JS反混淆、sourcemap、解包、美化、依赖漏洞"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-deobfuscation (v2 — map ladder, then unpack, then recurse)

## MISSION
Convert opaque bundles into module trees and readable code, per host, then feed recovered source back into `js-endpoint-mining`. One pass per bundle is not enough: maps hide maps.

## IRON RULES
1. **Map ladder before any deobfuscation:** sourceMappingURL → `X-SourceMap`/`SourceMap` header → `.map` probe → archived bundle → CDN cache. Five rungs, in order.
2. **Unpack before deobfuscate.** Renaming a 2 MB blob yields plausible garbage.
3. **Every recovered tree is re-mined** (routes, secrets, env names).
4. **`retire` only after real package names are known.**
5. **No stop while** any bundle in `js.txt` lacks `mapped|unpacked|read` status.

## DEPTH CONTRACT
- **L2** bundle → **L3** map → **L4** module → **L5** dependency/version → **L6** CVE applicability (is the vulnerable function reachable?).
- Exit: `state/deob.tsv` marks every bundle `map=try|hit|miss`, `unpack=done`, and every `retire` hit checked against reachable code.

## TOOL MAP (verified)
| Tool | Command |
|---|---|
| unwebpack-sourcemap | `unwebpack-sourcemap -l --make-directory map.json out/` |
| unwebpack detect | `unwebpack-sourcemap -d --make-directory https://H out/` |
| sourcemapper | `sourcemapper -jsurl https://H/app.js -output out/` |
| sourcemapper bulk | `sourcemapper -dir maps/ -output out/` |
| js-beautify | `js-beautify -o clean.js bundle.js` |
| synchrony | `synchrony bundle.js --rename` |
| webcrack | `webcrack bundle.js -o out/` |
| retire | `retire --path out/` |

## PIPELINE
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/deob
while read -r U; do
  tag=$(echo "$U"|md5sum|cut -c1-8)
  B=$O/deob/$tag.js
  curl -skL "$U" -o "$B"; js-beautify -o $O/deob/$tag.clean.js "$B" 2>/dev/null
  # rung 1: inline map comment
  MAP=$(tail -c 400 "$B" | grep -oE 'sourceMappingURL=[^ ]+' | cut -d= -f2)
  # rung 2: headers
  [ -z "$MAP" ] && MAP=$(curl -sI "$U" | grep -iE '^(x-)?sourcemap:' | tr -d '\r' | awk '{print $2}')
  # rung 3: blind .map probe
  [ -z "$MAP" ] && for m in "$U".map "$(echo "$U"|sed 's/\.js.*/.js.map/')"; do
      [ "$(curl -sk -o /dev/null -w '%{http_code}' "$m")" = 200 ] && MAP="$m" && break; done
  # rung 4: archived bundle map
  [ -z "$MAP" ] && MAP=$(curl -s "http://archive.org/wayback/available?url=$U" | jq -r '.archived_snapshots.closest.url // empty' | sed 's|$|.map|')
  # expand
  if [ -n "$MAP" ]; then
    curl -skL "$MAP" -o $O/deob/$tag.map.json
    unwebpack-sourcemap -l --make-directory $O/deob/$tag.map.json $O/deob/$tag.src
    printf '%s\tmap=hit\t%s\n' "$U" "$MAP" >> $O/state/deob.tsv
  else
    webcrack "$B" -o $O/deob/$tag.unpack
    synchrony $O/deob/$tag.clean.js --rename > $O/deob/$tag.renamed.js 2>/dev/null
    printf '%s\tmap=miss\tunpack=done\n' "$U" >> $O/state/deob.tsv
  fi
done < $O/urls/js.txt
retire --path $O/deob
```

## RECURSION
```bash
# recovered sources are new bundles for mining
find $O/deob -path '*src*' -name '*.js' -exec jsluice urls {} \; >> $O/mine/raw2.txt
find $O/deob -name '*.js' | xargs -r grep -hoE 'process\.env\.[A-Z0-9_]+' | sort -u > $O/state/envnames.txt
# if a map was found, re-run the ladder on every chunk referenced inside it (webpack split points)
grep -oE '"[0-9]+":"[a-z0-9]+"' $O/deob/*/*.js 2>/dev/null | head -50 > $O/state/chunks.txt
```

## GATES
- **A:** map 200 with `{"version":3` → you own source; skip beautify/unpack for that bundle.
- **B:** map returns HTML shell → path rewrite; probe exact bundle path + `.map` only.
- **C:** `webcrack` modules == 1 → not webpack; use synchrony/beautify and read routes.
- **D:** `retire` hit with no version string in source → confirm version before reporting.
- **E:** `process.env.*` names found → grep the public bundle for inlined values of those names; that is where keys leak.
- **F:** no map, no unpack, control-flow flattened → stop; ROI gone, move to a host with a map.

## PITFALLS (measured)
- `unwebpack-sourcemap -l` needs the output dir to exist unless `--make-directory`.
- `unwebpack -h` exits 1 (argv guard); read usage with no args.
- `sourcemapper` requires `-output`.
- `synchrony` is `synchrony <command> file`; `--rename` without a file = no-op.
- `retire --path` needs a directory, not a glob.

## OUTPUT
```
$O/deob/<tag>.src/      recovered source (map hit)
$O/deob/<tag>.unpack/   modules (map miss)
$O/state/deob.tsv       per-bundle status
$O/state/envnames.txt   secret-name surface
```
