---
name: js-deobfuscation
description: "Recover readable source from bundled, minified, obfuscated or sourcemap-carrying JavaScript with the installed 6-tool set (unwebpack-sourcemap, sourcemapper, js-beautify, synchrony, webcrack, retire). Use when a bundle is minified/unreadable, when a .js.map may be exposed, when webpack/vite bundles hide modules, or before reporting version-disclosure and dependency CVEs. 中文触发词：JS反混淆、源码映射、sourcemap、解包、美化、依赖漏洞"
version: 1.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-deobfuscation

Minified code is not a barrier; it is a **sorting problem**. Recover module boundaries first, names second, logic third. Only then read it.

## IRON RULES

1. **Sourcemap first, always.** `//# sourceMappingURL=` at end of file, or `SourceMap:` / `X-SourceMap` header. A map is the whole app's original source.
2. **Beautify before reading.** A 2 MB single-line file hides its own structure; `js-beautify` is the cheapest 10 seconds in this skill.
3. **Unpack before deobfuscate.** Module boundaries tell you which file matters; global renaming on a 2 MB blob produces plausible garbage.
4. **Retire.js last.** Dependency versions are only meaningful once you know the real package names from `package.json`-shaped strings or map sources.
5. **Timebox:** 1 min map probe, 2 min unpack, 5 min read. If the map is gone and the bundle is control-flow-flattened, stop — the ROI is gone.
6. **Kill rule:** obfuscated bundle with no secret, no endpoint and no auth logic → close it. "It is obfuscated" is not a finding.

## TOOL MAP (verified flags on this host)

| Tool | Verified invocation | Use |
|---|---|---|
| unwebpack-sourcemap | `unwebpack-sourcemap -l --make-directory app.js.map out/` | rebuild source tree from a webpack map |
| unwebpack-sourcemap (detect) | `unwebpack-sourcemap -d --make-directory https://D out/` | auto-find maps from HTML scripts |
| sourcemapper | `sourcemapper -jsurl https://D/app.js -output out/` | fetch + expand a live map |
| sourcemapper (bulk) | `sourcemapper -dir maps/ -output out/` | many local `.map` files |
| js-beautify | `js-beautify -o clean.js bundle.js` | de-minify (indent + newlines) |
| synchrony | `synchrony bundle.js --rename` | AST deobfuscation, symbol renaming |
| webcrack | `webcrack bundle.js -o out/` | unminify + unpack + deobfuscate |
| retire | `retire --path .` | known-vulnerable JS libs in a tree |

## PIPELINE

```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/deob
# 1 hunt the map (0) keep a local copy of the bundle first
curl -sL https://D/app.js -o $O/deob/app.js
tail -c 200 $O/deob/app.js | grep -o 'sourceMappingURL=.*'
for m in app.js.map app.js.map?x main.js.map; do
  code=$(curl -sk -o $O/deob/map.json -w '%{http_code}' https://D/$m); echo "$m $code"
  [ "$code" = 200 ] && break
done
# 2 expand it (needs the map file + an output dir; --make-directory for -l mode)
unwebpack-sourcemap -l --make-directory $O/deob/map.json $O/deob/src
# 2b or pull directly from the bundle URL
sourcemapper -jsurl https://D/app.js -output $O/deob/src
# 3 if no map: beautify, then unpack, then deobfuscate
js-beautify -o $O/deob/clean.js $O/deob/app.js
webcrack $O/deob/clean.js -o $O/deob/unpacked
synchrony $O/deob/clean.js --rename > $O/deob/renamed.js 2>/dev/null
# 4 dependency versions
retire --path $O/deob/unpacked
```

## DECISION GATES

- **Gate A:** map returns `200` with JSON body starting `{"version":3` → you own the source tree; skip steps 3-4 entirely.
- **Gate B:** map returns the SPA HTML shell → the server rewrites unknown paths; probe the map with the bundle's exact path + `.map` only.
- **Gate C:** `webcrack` output modules count == 1 → not a webpack bundle (likely esbuild/vite single chunk); go straight to `synchrony`/`js-beautify` and read routes, not modules.
- **Gate D:** `retire` reports a lib but no version string in source → the signature is a false positive on minified shims; confirm with the actual `version` string before reporting.
- **Gate E:** recovered source contains `process.env.*` names → those are the production secrets' *names*; grep the same names in the public bundle for inlined values. That is where real keys leak.

## PITFALLS (measured here)

- `unwebpack-sourcemap -l` **requires the output dir to exist** unless `--make-directory` is passed; without it the run dies with `output_directory does not exist`.
- `unwebpack-sourcemap -h` exits 1 by design (its argv guard runs before argparse); read usage with no args instead.
- `sourcemapper` needs `-output`; forgetting it fails the run.
- `synchrony` is a subcommand CLI (`synchrony <command>`) — pass the file positionally with `--rename` for symbol recovery.
- `retire --path` needs a real directory, not a glob; feed it the unpacked dir.
- A sourcemap that 404s today may be in the Wayback snapshot of the bundle — fetch the archived `.js`, not the live one.

## OUTPUT CONTRACT

```
$O/deob/src/        recovered source tree (best case)
$O/deob/unpacked/   modules from webcrack
$O/deob/clean.js    beautified bundle
$O/deob/renamed.js  symbol-renamed bundle
```

Feed `src/` back into `js-endpoint-mining` — original source has the readable route table, not just string literals.
