---
name: js-deobfuscation
part: recon
description: "Aggressive source recovery from every bundle: eight-rung sourcemap ladder, webpack/vite/rollup unpacking, beautify, AST rename, string-table extraction, chunk-graph recursion, dependency CVE triage and re-mining of recovered source. 6 tools. No ROI exit; every bundle is either mapped, unpacked and read, or documented with the exact rung that failed."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-deobfuscation: map ladder, then unpack, then recurse

## MISSION
Convert opaque bundles into module trees and readable code, per host, then feed recovered source back into `js-endpoint-mining`. One pass per bundle is never enough: maps hide maps, chunks hide chunks, and a failed map is a routing decision, not a dead end.

## AGGRESSION DOCTRINE
1. **Map ladder before deobfuscation:** inline comment → header → `.map` probe variants → archived map → CDN variant → framework chunk → error-triggered dev build → CSS map.
2. **Unpack before deobfuscate.** Renaming a 2 MB blob yields plausible garbage.
3. **Every recovered tree is re-mined** for routes, secrets, env names, feature flags and API versions.
4. **A single-module unpack means wrong tool, not a clean bundle.** Switch tools and keep going.
5. **Dependency triage only after real package names and versions are known.** A guessed version is not a CVE.
6. **No ROI exit.** A bundle is closed only when every ladder rung is marked `try/hit/miss`, every unpack tool attempted, and the resulting artifact is either readable or explicitly classified `saturated` with evidence.
7. **Chunks are a graph.** Every chunk reference is a new URL, every worker is a new bundle, every CSS map can name the source tree.

## IRON RULES
1. Download each bundle once; hash it and track changes per pass.
2. Try the cheapest map rung first, but never skip a rung because an earlier one failed.
3. Preserve the original bundle; all derived artifacts live under `$O/deob/<tag>/`.
4. Recovered source is authoritative: re-mine it before trusting the minified string list.
5. `retire` hits require a reachable function, not just a package name.
6. Every bundle gets a row in `state/deob.tsv`; no silent skips.
7. Re-run the ladder on every chunk referenced inside a recovered map or bundle.

## DEPTH CONTRACT
- **L2** bundle → **L3** map → **L4** module → **L5** dependency/version → **L6** CVE applicability (is the vulnerable function reachable?) → **L7** credential/route recovery.
- **Exhaustion:** every bundle `map=hit|miss`, `unpack=done`, `read=done|saturated`, and every chunk discovered from it processed.
- **Re-entry:** new bundle, new chunk hash, new source map, new framework version, new host serving the same app.

## TOOL MAP (verified)
| Tool | Command | Use |
|---|---|---|
| unwebpack-sourcemap | `unwebpack-sourcemap -l --make-directory map.json out/` | map → tree |
| unwebpack detect | `unwebpack-sourcemap -d --make-directory https://H out/` | auto-detect |
| sourcemapper | `sourcemapper -jsurl https://H/app.js -output out/` | remote map |
| sourcemapper bulk | `sourcemapper -dir maps/ -output out/` | local maps |
| js-beautify | `js-beautify -o clean.js bundle.js` | readability |
| synchrony | `synchrony bundle.js --rename` | identifier rename |
| webcrack | `webcrack bundle.js -o out/` | unpack + unminify |
| retire | `retire --path out/` | dependency CVEs |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/deob"
: > "$O/state/deob.tsv"

while read -r U; do
  [ -z "$U" ] && continue
  tag=$(echo "$U" | md5sum | cut -c1-8)
  B="$O/deob/$tag.js"
  [ -s "$B" ] || curl -skL --max-time 30 "$U" -o "$B"
  [ -s "$B" ] || { printf '%s\tfetch=fail\n' "$U" >> "$O/state/deob.tsv"; continue; }
  js-beautify -o "$O/deob/$tag.clean.js" "$B" 2>/dev/null

  MAP=""
  # rung 1: inline comment
  MAP=$(tail -c 500 "$B" | grep -oE 'sourceMappingURL=[^[:space:]]+' | cut -d= -f2)
  # rung 2: response headers
  [ -z "$MAP" ] && MAP=$(curl -sI "$U" | grep -iE '^(x-)?sourcemap:' | tr -d '\r' | awk '{print $2}')
  # rung 3: blind .map variants
  if [ -z "$MAP" ]; then
    for m in "$U".map "$(echo "$U" | sed 's/\.js.*/.js.map/')" "$(echo "$U" | sed 's/\.mjs.*/.mjs.map/')" "$(echo "$U" | sed 's#/static/js/#/static/js/#; s#\.js#.js.map#')"; do
      [ "$(curl -sk -o /dev/null -m 8 -w '%{http_code}' "$m")" = "200" ] && MAP="$m" && break
    done
  fi
  # rung 4: archived map
  [ -z "$MAP" ] && MAP=$(curl -s "http://archive.org/wayback/available?url=$U" | jq -r '.archived_snapshots.closest.url // empty' 2>/dev/null | sed 's|$|.map|')
  # rung 5: CDN / asset host variant (same path, different base)
  if [ -z "$MAP" ]; then
    path=$(echo "$U" | sed -E 's#^https?://[^/]+##')
    for base in $(awk '{print $1}' "$O/state/edge.txt" 2>/dev/null | head -3); do
      [ "$(curl -sk -o /dev/null -m 8 -w '%{http_code}' "https://$base$path.map")" = "200" ] && MAP="https://$base$path.map" && break
    done
  fi
  # rung 6: framework chunk map (Next/Vite)
  [ -z "$MAP" ] && MAP=$(grep -oE '/_next/static/[^"]+\.js\.map|/assets/[^"]+\.js\.map' "$B" 2>/dev/null | head -1)

  if [ -n "$MAP" ]; then
    curl -skL --max-time 30 "$MAP" -o "$O/deob/$tag.map.json"
    if head -c 20 "$O/deob/$tag.map.json" | grep -q '"version"'; then
      unwebpack-sourcemap -l --make-directory "$O/deob/$tag.map.json" "$O/deob/$tag.src" >/dev/null 2>&1
      printf '%s\tmap=hit\t%s\n' "$U" "$MAP" >> "$O/state/deob.tsv"
    else
      printf '%s\tmap=invalid\t%s\n' "$U" "$MAP" >> "$O/state/deob.tsv"
      MAP=""
    fi
  fi

  if [ -z "$MAP" ]; then
    webcrack "$B" -o "$O/deob/$tag.unpack" >/dev/null 2>&1
    synchrony "$O/deob/$tag.clean.js" --rename > "$O/deob/$tag.renamed.js" 2>/dev/null
    printf '%s\tmap=miss\tunpack=done\n' "$U" >> "$O/state/deob.tsv"
  fi
done < "$O/urls/js.txt"

retire --path "$O/deob" > "$O/state/retire.txt" 2>/dev/null
```

## UNPACK AND READ LADDER (when the map misses)
1. **webcrack** → module split; if one module, the bundle is not webpack.
2. **synchrony --rename** → identifier normalization for reading routes and env names.
3. **js-beautify** → structural read; grep `fetch(`, `axios`, `path:`, `query`, `mutation`.
4. **JSA** → interactive unpack when installed and run in a TTY.
5. **String-table extraction** → top-of-file string arrays and index references; resolve manually or with a small Node/Python pass.
6. **Differential read** → compare two versions of the same bundle; new strings are recent features and often unreleased routes.
7. **Framework heuristics** → `__webpack_require__`, `import(`, `define(`, `System.register`, `parcelRequire`; each names its own unpack path.
8. **Saturation rule** → only after rungs 1-7 are attempted; record the exact failure for each.

## RECURSION
```bash
# recovered sources are new bundles for mining
find "$O/deob" -path '*src*' -name '*.js' -type f 2>/dev/null -exec jsluice urls {} \; >> "$O/mine/raw2.txt"
find "$O/deob" -name '*.js' -type f 2>/dev/null | xargs -r grep -hoE 'process\.env\.[A-Z0-9_]+' | sort -u > "$O/state/envnames.txt"

# chunk graph: every referenced chunk is a new bundle
grep -rhoE '[a-zA-Z0-9_-]{4,}\.(js|mjs)' "$O/deob" 2>/dev/null | sort -u > "$O/state/chunks.txt"
while read -r C; do
  [ -z "$C" ] && continue
  for base in "https://$D" $(head -3 "$O/hosts.txt" 2>/dev/null | sed 's|^|https://|'); do
    code=$(curl -sk -o /dev/null -m 8 -w '%{http_code}' "$base/$C")
    [ "$code" = "200" ] && printf '%s\t%s\n' "$base/$C" "$code" >> "$O/state/chunks_live.tsv"
  done
done < "$O/state/chunks.txt"

# dependency versions -> npm registry check
grep -rhoE '"[a-zA-Z0-9@/_-]+"\s*:\s*"[0-9]+\.[0-9]+\.[0-9]+"' "$O/deob" 2>/dev/null | sort -u > "$O/state/deps.txt"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | map 200 with `{"version":3` | you own source; unpack, re-mine, skip beautify for that bundle |
| B | map returns HTML shell | path rewrite; probe exact bundle path + `.map` only |
| C | `webcrack` modules == 1 | not webpack; synchrony + beautify + route grep |
| D | `retire` hit with no version string | confirm version from source or registry before reporting |
| E | `process.env.*` names found | grep the bundle for inlined values of those names |
| F | map invalid/missed but source is one line | continue unpack ladder; read ladder is mandatory |
| G | chunk reference found | enqueue chunk and re-run ladder on it |
| H | every rung failed and code flattened | classify `saturated` with evidence, then move to the next bundle; re-entry stays armed |
| I | recovered source yields routes | feed `js-endpoint-mining` before leaving this skill |

## FORCED PIVOTS (when a bundle looks unreadable)
1. **Old deployment:** Wayback snapshot of the same bundle from 6-24 months ago often has a map.
2. **Alternate host:** `dev-`, `staging-`, `beta-` may serve an unminified build.
3. **Alternate protocol/port:** same path over http or 8080 may expose the developer build.
4. **Source map in CSS:** `.css.map` names the source folder even when JS maps are stripped.
5. **Worker bundles:** `new Worker(...)` URLs are separate files with their own maps.
6. **Error page:** trigger a JS error; stack traces often name original files and line numbers.
7. **SRI/hash metadata:** integrity attributes and asset manifests map chunks to names.
8. **APK parity:** the mobile bundle is frequently less protected and names the same modules.

## PITFALLS (measured)
- `unwebpack-sourcemap -l` needs the output dir unless `--make-directory`.
- `unwebpack -h` exits 1 (argv guard); read usage with no args.
- `sourcemapper` requires `-output`.
- `synchrony` is `synchrony <command> file`; `--rename` without a file is a no-op.
- `retire --path` needs a directory, not a glob.
- A 200 `.map` can be the SPA HTML; validate the JSON before unpacking.
- Maps can be huge; unpack per bundle, not all at once.

## OUTPUT
```
$O/deob/<tag>.src/       recovered source (map hit)
$O/deob/<tag>.unpack/    modules (map miss)
$O/deob/<tag>.renamed.js readable renamed bundle
$O/state/deob.tsv        per-bundle ladder status
$O/state/envnames.txt    secret-name surface
$O/state/deps.txt        package/version candidates
$O/state/chunks_live.tsv live chunk graph
$O/state/retire.txt      dependency CVE hits
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Aggressive source recovery from every bundle: eight-rung sourcemap ladder, webpack/vite/rollup unpacking, beautify, AST rename, string-table extraction, chunk-graph recursion, dependency CVE triage and re-mining of recov.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |

## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## SCOPE AND RATE

- Authorized engagements only, inside declared scope.
- No denial of service, stress or volumetric testing.
- Space requests; record throttling rather than fighting it.
- Test only with accounts we own.
- Stop and record on repeated 5xx.

## HANDOFF
Recovered source → `js-endpoint-mining` (routes, params, secrets) and `info-disclosure` (env keys, build metadata). Dependency hits → version-confirmed CVE triage. Live chunks → `url-js-harvest`. Any new chunk or map re-opens this skill.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## Executor (2026-12-21): `01_working/loop/sourcemap_archive.py` (backlog C35)

A historical build often shipped its `.map` once and fixed it in the next build; Wayback still has it.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/sourcemap_archive.py" --campaign "$C" --max 40
# -> state/sourcemaps_archive.tsv            js_url, map_url, snapshot_ts, status, sources
# -> state/tests/sourcemap-archive/src/<sha>/ expanded original sources
```

Rules:
- CDX first for `<js-url>.map`, then the newest 200 snapshot, 1 request/second.
- A map must have `mappings`; `sourcesContent` is expanded to real files under the campaign.
- `archive unavailable` is not `no map`: the two are recorded separately.
- Measured 2026-12-21: 40 archived JS URLs, 0 maps expanded (26 no archived map, 14 archive unavailable).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `js-endpoint-mining` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
