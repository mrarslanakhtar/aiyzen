---
name: url-normalization
description: "Dedupe and canonicalize harvested URL sets with 4 tools (uro anew qsreplace unfurl) at every recursion round, with coverage accounting: duplicates are multiplied request budget and fake findings. Use before any fuzzing, parameter discovery, param-stamping for injection, or reporting, and after each new crawl/archive pass. 中文触发词：URL去重、去参、URL规范化、参数替换、覆盖率"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-normalization (v2 — canonicalize at every round)

## MISSION
Keep one canonical URL corpus whose size is honest, so depth work is measured in real requests, not duplicates. Produce the parameter surface map that deeper skills mine.

## IRON RULES
1. **`uro` after every harvest pass**, not once at the end.
2. **`anew` preserves first-seen order**; `sort -u` destroys scan-time correlation.
3. **Never overwrite the pristine list** with `qsreplace`.
4. **Reduction is a signal:** >90% collapse means the crawl saw one template — go back and crawl deeper.
5. **No stop:** re-run after every new host batch; track `urls.total` growth per round.

## DEPTH CONTRACT
- Canonicalization is per **role** of URL: navigation, API, asset, websocket (`ws://`/`wss://` must be split out and kept).
- Keep separate corpora: `clean.txt` (test), `js.txt` (mine), `api.txt` (fuzz deep), `ws.txt` (socket testing).
- Exit: two consecutive rounds where `|clean(n+1)| - |clean(n)| < 1%`.

## TOOL MAP (verified)
| Tool | Command |
|---|---|
| uro | `uro -i all.txt -o clean.txt` / `cat u \| uro` |
| anew | `cat new.txt \| anew all.txt` / `-c` counts |
| qsreplace | `cat u \| qsreplace 'FUZZ'` / `-a` appends |
| unfurl | `cat u \| unfurl keys\|values\|domains\|paths\|'format %d%p'` |

## PIPELINE
```bash
O=~/recon/target.tld
cat $O/urls/*.crawl $O/urls/*.arch | anew $O/urls/all.txt
uro -i $O/urls/all.txt -o $O/urls/clean.txt
# split by role (do not lose sockets)
grep -Ei '\.js(\?|$)' $O/urls/clean.txt | sort -u > $O/urls/js.txt
grep -Ei '/api/|/v[0-9]+/|/graphql|/rest/' $O/urls/clean.txt | sort -u > $O/urls/api.txt
grep -Ei '^wss?://' $O/urls/clean.txt | sort -u > $O/urls/ws.txt
unfurl keys < $O/urls/clean.txt | sort -u > $O/state/params.txt
# coverage accounting
printf '%s total=%s clean=%s js=%s api=%s ws=%s\n' "$(date -Is)" \
  "$(wc -l < $O/urls/all.txt)" "$(wc -l < $O/urls/clean.txt)" \
  "$(wc -l < $O/urls/js.txt)" "$(wc -l < $O/urls/api.txt)" "$(wc -l < $O/urls/ws.txt)" \
  | tee -a $O/state/coverage.tsv
```

## GATES
- **A:** reduction <5% → already canonical; skip.
- **B:** reduction >90% → template crawl; return to `url-js-harvest` with `-jc`.
- **C:** `params.txt` = 3 params on every URL → single-endpoint app; parameter mining pointless, go to auth/logic.
- **D:** `ws.txt` non-empty → sockets are untested by every other skill; queue `hunt-websocket` style checks (Origin, per-message auth).

## PITFALLS (measured)
- `uro` is offline and idempotent — safe in loops, will never invent URLs.
- `qsreplace` mangles already-encoded values; diff 5 lines before mass use.
- `unfurl` stdin only.
- Sorting after `anew` loses first-seen ordering — choose deliberately.

## OUTPUT
```
$O/urls/clean.txt   canonical test corpus
$O/urls/api.txt     API-only corpus (deep fuzz target)
$O/urls/js.txt      bundle corpus
$O/urls/ws.txt      socket corpus
$O/state/params.txt parameter surface
$O/state/coverage.tsv per-round growth
```
