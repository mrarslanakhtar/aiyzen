---
name: url-normalization
description: "Canonicalize and dedupe harvested URL sets with the installed 4-tool set (uro, anew, qsreplace, unfurl) before fuzzing, parameter discovery or reporting. Use when URL lists contain duplicates, pagination noise, tracked ids, static assets, or when you must stamp a param value across a corpus for injection testing. 中文触发词：URL去重、去参、URL规范化、参数替换、噪声过滤"
version: 1.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-normalization

Duplicate URLs are not a cosmetic problem: they multiply every downstream fuzzer's request count, corrupt hit-rate math, and make a single finding look like five. This skill is 4 tools and one ordering.

## IRON RULES

1. **`uro` before anything that sends requests.** It is offline, lossless enough, and removes pagination/tracking/static noise.
2. **`anew` for accumulation, never `sort -u`.** `anew` preserves chronological order (first-seen matters when correlating with scan time) and short-circuits memory on huge lists.
3. **Never `qsreplace` your only copy.** It rewrites parameter values; keep the pristine list.
4. **`unfurl` to reason, not to hunt.** Extract keys/domains/paths to build the picture; test against the original URLs.
5. **Kill rule:** a URL list that `uro` collapses by >90% is a crawl that only saw one template — go back to `url-js-harvest`, do not fuzz the remainder.

## TOOL MAP (verified flags on this host)

| Tool | Verified invocation | Effect |
|---|---|---|
| uro | `cat urls.txt \| uro` | drops dups, static assets, pagination, param-value variants |
| uro (file) | `uro -i urls.txt -o clean.txt` | same, file mode |
| anew | `cat new.txt \| anew all.txt` | append unseen lines only |
| anew (count) | `cat new.txt \| anew -c all.txt` | reports how many were new |
| qsreplace | `cat urls.txt \| qsreplace 'FUZZ'` | replace every param value with one payload |
| qsreplace (keep) | `cat urls.txt \| qsreplace -a` | append a new param instead of replacing |
| unfurl | `cat urls.txt \| unfurl keys` | unique parameter names |
| unfurl | `cat urls.txt \| unfurl domains` | hostnames |
| unfurl | `cat urls.txt \| unfurl paths` | path set |
| unfurl | `cat urls.txt \| unfurl 'format %d%p'` | custom output template |

## PIPELINE

```bash
O=~/recon/target.tld
# 1 accumulate across passes, order preserved
cat $O/urls/gau.txt $O/urls/katana.txt | anew $O/urls/all.txt
# 2 canonicalize
uro -i $O/urls/all.txt -o $O/urls/clean.txt
# 3 parameter surface
unfurl keys < $O/urls/clean.txt | sort -u > $O/urls/params.txt
unfurl domains < $O/urls/clean.txt | sort -u > $O/urls/hosts.txt
# 4 injection-ready corpus (work on a copy)
grep '=' $O/urls/clean.txt | qsreplace 'FUZZ' > $O/urls/fuzz.txt   # e.g. for XSS/SSRF payload staging
# 5 verify the reduction is sane
printf 'before=%s after=%s\n' "$(wc -l < $O/urls/all.txt)" "$(wc -l < $O/urls/clean.txt)"
```

## DECISION GATES

- **Gate A:** `uro` reduction <5% → your crawl already deduped; do not spend another pass.
- **Gate B:** reduction >90% → template-only crawl. Re-run `url-js-harvest` with `-jc` and archive providers instead of fuzzing 50 URLs.
- **Gate C:** `unfurl keys` shows the same 3 params on every URL → single-endpoint app; parameter fuzzing is pointless, go to auth/logic testing.
- **Gate D:** `qsreplace` output contains `%3D` or doubled `?` → the URL had an encoded query; re-encode before use or the payload never lands.

## PITFALLS (measured here)

- `uro` is offline and idempotent; running it twice changes nothing — safe to leave in a loop.
- `anew` needs the target file to exist (or it creates it); piping into a path you also read from truncates.
- `qsreplace` mangles URLs whose params are already URL-encoded (`%2F`-style values) — check a diff of 5 lines before mass use.
- `unfurl` reads stdin only; no file flag.
- Sorting after `anew` discards first-seen ordering — decide deliberately which you need.

## OUTPUT CONTRACT

```
$O/urls/all.txt      accumulated, original order
$O/urls/clean.txt    canonical unique set
$O/urls/params.txt   unique parameter names
$O/urls/fuzz.txt     payload-stamped corpus
```

`clean.txt` is the only list downstream fuzzers should consume.
