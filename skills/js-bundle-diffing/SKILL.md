---
name: js-bundle-diffing
part: recon
description: "Diff historical against live JavaScript bundles to recover endpoint, parameter, header and GraphQL drift: routes that left the UI but still exist server-side (zombies), dropped mass-assignment params, removed client-side guards, feature-flagged routes. Content-addressed snapshots, honest live baseline, probe-ranked output. Use after url-js-harvest has a live set, on any SPA with archived bundles, and whenever a target has old JS on disk or in Wayback."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-bundle-diffing: what left the UI but not the server

## MISSION
Turn two JS corpora - historical and live - into a ranked list of differences that matter: zombie endpoints, parameter and header drift, GraphQL operation changes, gated routes. A route removed from the frontend is still a server route until a probe says otherwise.

## WHEN TO USE
- `url-js-harvest` has a live JS set and archives hold older bundles.
- A previous report or snapshot already has old JS bodies on disk.
- Before api-recon on any SPA whose frontend changed.

## IRON RULES
1. **Live first.** A zombie claim needs a complete live baseline: every live host's JS harvested and extracted with the same engine. Unharvested hosts are "unknown", never "zombie".
2. **Same extractor both sides.** Historical and live text go through the identical jsluice/regex version, or the diff is noise.
3. **Content-addressed snapshots.** `state/js/<sha>/` per bundle; a diff records the two shas it compared.
4. **Probe before you claim.** A zombie candidate is a lead until it answers (200/301/302/400/401/403/405/415/422/500). 401/403/405/415/422 = handler alive.
5. **Baseline control.** Every probe round includes a known-404 and an SPA catch-all check.
6. **No blind chunk fuzzing.** Chunk ids come from runtime/manifest tables, not guessing.
7. **Disk first.** Raw bundles, extracted sets and probe responses land in `raw/` before the report.

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| D1 baseline | live JS complete for all live hosts, extracted | coverage table with unknowns |
| D2 snapshots | every historical + live bundle stored by sha | snapshot index |
| D3 extract | same engine on both sets: endpoints, params, headers, graphql ops, flags | per-set TSV |
| D4 diff | set subtraction both ways, param diff, op diff | ranked candidates |
| D5 probe | bounded probe of candidates with a control | status per candidate |
| D6 rank | alive handler > auth-gated > WAF > dead | lead list with owner skill |
| D7 feed | leads into hub, estate, api-recon | no lead only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/state/js-diff"; mkdir -p "$O"/{live,hist,ext,raw}
# D1 live set (reuse the harvest pipeline)
cat "$C/urls/js_urls.txt" | grep -Ei '\.js(\?|$)' | anew "$O/live.txt"
# D2 historical set
waymore -i "$T" -mode U | grep -Ei '\.js(\?|$)' | anew "$O/hist.txt"
# D3 download both, keyed by content hash
while read -r u; do curl -sS -m 30 "$u" | tee >(sha1sum | cut -d' ' -f1 | xargs -I{} mv /dev/null 2>/dev/null) ; done < <(cat "$O/live.txt" "$O/hist.txt") # see raw/ for the exact loop on disk
# D4 extract with ONE engine
jsluice urls "$O/live" -R "." > "$O/ext/live_urls.json"
jsluice urls "$O/hist" -R "." > "$O/ext/hist_urls.json"
jq -r '.url' "$O/ext/live_urls.json" | sort -u > "$O/ext/live_eps.txt"
jq -r '.url' "$O/ext/hist_urls.json" | sort -u > "$O/ext/hist_eps.txt"
# D5 diff
comm -23 "$O/ext/hist_eps.txt" "$O/ext/live_eps.txt" > "$O/zombie_candidates.txt"
# D6 probe with a control
httpx -l "$O/zombie_candidates.txt" -mc 200,201,204,301,302,400,401,403,405,415,422,500 -silent -o "$O/probed.txt"
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| urls/js_urls.txt | live bundles | the baseline |
| urls/*.arch.txt, wayback/waymore | historical bundles | what left the UI |
| state/historical/** | already-downloaded old bodies | no network needed for the first win |
| state/endpoints.tsv | known endpoints | avoid re-claiming |
| state/leads.jsonl | existing leads | no duplicates |
| state/scope.json | hosts | only the target's JS |

## OUTPUT
```text
state/js-diff/snapshots.tsv      sha, url, source(live|hist), host, bytes, fetched
state/js-diff/ext/{live,hist}_eps.txt
state/js-diff/ext/{live,hist}_params.txt
state/js-diff/zombie_candidates.txt
state/js-diff/probed.txt        status per candidate + control result
state/tests/js-bundle-diffing/{report.md,report.json,raw/,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | live coverage incomplete | record unknowns, do not claim zombies |
| B | extractor versions differ | re-run one side |
| C | candidate returns the SPA shell or the control 404 body | discard (soft-404) |
| D | 401/403/405/415/422 | alive handler: escalate |
| E | WAF 403 on all probes | record the block, back off |
| F | bundle > 100 MB or binary | store hash + excerpt, note it |

## ROUTING AND BOUNDARY
**Owns:** historical-vs-live JS drift and its evidence.
**Does not:** exploit, create accounts, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| more live JS | `url-js-harvest`, `js-endpoint-mining` |
| source recovery | `js-deobfuscation` |
| param injection mapping | `recon-injection-mapping` |
| API surface | `api-recon`, `api-spec-recon` |
| zombie as auth bug | `hunt-idor`, `hunt-auth-bypass` (ARTEX) |

**Planner output:** `state/recon/js-bundle-diffing/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- Alive zombie handlers -> `escalation-on-landing` and `api-recon`.
- Missing live JS -> `url-js-harvest`.
- Param drift -> `recon-injection-mapping`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.


## Executor (2026-12-21): `01_working/loop/js_diff.py` (backlog C9)

The stage D1-D4 pipeline is implemented in one script: historical bodies from disk first, live bundles from `urls/js_urls.txt` (or the already-mined corpus), one `jsluice` extractor on both sides, then set subtraction.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/js_diff.py" --campaign "$C"            # no network: disk corpus only
python3 "$C/01_working/loop/js_diff.py" --campaign "$C" --fetch-live --max-live 120
# -> state/js-diff/manifest.tsv
# -> state/js-diff/ext/{live,hist}_{endpoints,params}.txt
# -> state/js-diff/zombie_candidates.txt  and  param_candidates.txt
```

Measured 2026-12-21: 1,200 live bundles vs 115 historical, 3,282 vs 526 endpoints -> 288 zombie candidates and 3 historical-only parameters (e.g. /account/ban, /account/membership, /account/panel).

Rules:
- Regex/template fragments are filtered as noise before the diff; a route must look like a path.
- A zombie is a candidate, never a finding: probe it (stage D5) before claiming anything.
- If live coverage is incomplete for a host, that host's "zombies" are unknown, not real.


## Executor (2026-12-21): `01_working/loop/zombie_probe.py` (backlog C10)

Stage D5 in one script: probe the per-host zombie list with a 404 baseline, then rank.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/zombie_probe.py" --campaign "$C" --limit 200
# -> state/js-diff/probed.tsv        host, endpoint, status, size, sha, class, baseline, final_url
# -> state/js-diff/probed.txt        one line per non-dead result
# -> state/js-diff/ranked_alive.tsv  ALIVE_200, then ALIVE_AUTH, then REDIRECT
```

Classes: ALIVE_200 (real body, not the catch-all), ALIVE_AUTH (401/403/405/415/422 - handler exists), REDIRECT (3xx, record the final URL), DEAD (404/410 or the baseline shell), ERROR.

Rules: a REDIRECT to a login page is not a handler; an ALIVE must carry the exact request that proved it.


## Executor (2026-12-21): `01_working/loop/flag_mine.py` (backlog C11)

No request at all: the bundles already on disk carry the app's own switches.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/flag_mine.py" --campaign "$C"
# -> state/flag_mine.tsv      file, kind(flag|flag_name|sdk|route), value, context
# -> state/gated_routes.txt   route, guard(isAdmin|isAuthenticated|...), bundle
```

Measured 2026-12-21 on 1,315 bundles: 660 routes, 303 guarded (289 isAuthenticated, 6 isAdmin), SDKs posthog/unleash, real flag calls `isEnabled`/`featureFlag`/`FEATURE_FLAGS`.

Rules:
- Only the argument of a real flag call counts; any quoted UI value near the word "feature" is noise.
- A route next to `isAdmin` is a privileged surface: hand it to api-recon with the bundle hash.
- A flag name is a hypothesis ("what happens if enabled?"), never a finding.


## Executor (2026-12-21): `01_working/loop/chunk_manifest.py` (backlog C15)

A lazy chunk that no page links is still on the CDN: the webpack runtime carries the id -> filename map.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/chunk_manifest.py" --campaign "$C"
# -> state/chunks_manifest.tsv   source_sha, kind(runtime|literal|buildManifest), chunk_path
# -> state/chunks_candidates.txt unique /_next/static/chunks/... paths
```

Rules:
- Only runtime/manifest-bearing bundles are parsed (`__webpack_require__.u`, `webpackChunk`, `__BUILD_MANIFEST`).
- Three sources: direct string literals, the id->hash runtime map, the build manifest.
- A reconstructed path is a candidate: fetch a bounded number and confirm with the content type before mining it.
- No chunk-id fuzzing: only ids the runtime itself names.

Measured 2026-12-21 on 1,315 bundles: 195 rows (115 literal, 80 runtime), 176 unique chunk paths.


## Executor (2026-12-21): `01_working/loop/ast_call_diff.py` (backlog C16)

AST-level, not regex: acorn parses both corpora, every HTTP call site (fetch/axios/$http/got/ky/XHR) is extracted with method, URL, header names and body keys, then the signatures are diffed.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/ast_call_diff.py" --campaign "$C"
# -> state/ast_diff.tsv             kind(zombie|header_drift|body_drift), method, url, detail
# -> state/ast_diff_candidates.json  counts, call totals, parse errors
```

Rules:
- Needs node + acorn (`NODE_PATH=~/tools/ast/node_modules`); module mode first, classic-script fallback.
- header_drift = a header the old code sent and the new one does not (auth/interceptor evolution).
- body_drift = a body key the old code sent and the new one does not (mass assignment).
- A call with no URL literal is skipped: unattributable is not a signal.
- Parse failures are counted in the JSON; they are a coverage limit, never silently dropped.
- Measured 2026-12-21: live 203 / hist 4 call sites, 36 unparseable per side, 0 drift rows - the archived bundles are the limiting factor.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
