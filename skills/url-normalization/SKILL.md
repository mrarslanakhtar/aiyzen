---
name: url-normalization
part: recon
description: "Aggressive URL canonicalization and parameter-surface mapping at every recursion round: role split, socket preservation, parameter typing, path templating, injectable-parameter queue, duplicate-budget accounting and growth ledgers. 4 tools. Use before any fuzzing, parameter discovery or reporting, and after every harvest pass."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# url-normalization: canonicalize every round

## MISSION
Keep one canonical URL corpus whose size is honest, so depth work is measured in real requests rather than duplicates, and produce the parameter and path surface that deeper skills mine. Normalization is not cleanup; it is attack-surface compression.

## AGGRESSION DOCTRINE
1. **`uro` after every harvest pass**, not once at the end.
2. **`anew` preserves first-seen order**; `sort -u` destroys scan-time correlation. Choose deliberately.
3. **Never overwrite the pristine list** with `qsreplace`.
4. **Reduction is a signal:** >90% collapse means the crawl saw one template; go back and crawl deeper.
5. **Sockets and non-HTTP schemes are first-class**, not discarded by `http` filters.
6. **Split by role, method and host**, then dedupe within each role; a global dedupe hides API routes behind navigation duplicates.
7. **No skip:** a small change still runs the full split, because role counts are the coverage signal.

## IRON RULES
1. One pristine append-only list (`all.txt`); every derived list is disposable and regenerable.
2. Keep `clean`, `api`, `js`, `ws`, `upload`, `auth` and `graphql` corpora separate.
3. Parameter names are extracted per role; an API parameter and a marketing parameter are not the same surface.
4. Path dynamic segments are templated (`/users/123` → `/users/{id}`) before dedupe, never after.
5. Numeric, UUID, slug and base64 segments get different placeholders; they imply different fuzz strategies.
6. Every round appends a coverage row; growth is read from the ledger, not guessed.
7. A parameter is only "untested" until it is stamped into the injection queue; then it is a task.

## DEPTH CONTRACT
- Canonicalization runs per **role**: navigation, API, asset, websocket, upload, auth, graphql, static-doc.
- **Exhaustion:** two consecutive rounds where `|clean(n+1)| - |clean(n)| < 1%` **and** every role list regenerated **and** every new parameter enqueued.
- **Re-entry:** new host batch, new crawl pass, new API version, new websocket, new parameter discovered by any skill.
- **Coverage accounting:** `total = unique + duplicates + role-overlap`; report the number so budget claims are honest.

## TOOL MAP (verified)
| Tool | Command | Use |
|---|---|---|
| uro | `uro -i all.txt -o clean.txt` / `cat u \| uro` | dedupe |
| anew | `cat new.txt \| anew all.txt` / `-c` counts | append-only union |
| qsreplace | `cat u \| qsreplace 'FUZZ'` / `-a` appends | param stamping |
| unfurl | `cat u \| unfurl keys\|values\|domains\|paths\|'format %d%p'` | surface extraction |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/urls" "$O/state"

# 1 append-only union from every producer
cat "$O"/urls/*.crawl "$O"/urls/*.arch "$O"/urls/*.ferox "$O"/urls/*.meta 2>/dev/null | anew "$O/urls/all.txt" >/dev/null

# 2 canonical set
uro -i "$O/urls/all.txt" -o "$O/urls/clean.txt" 2>/dev/null

# 3 role split (nothing is thrown away)
grep -Ei '\.(js|mjs|jsx|ts)(\?|$)' "$O/urls/clean.txt" | sort -u > "$O/urls/js.txt"
grep -Ei '/api/|/v[0-9]+/|/rest/|/graphql' "$O/urls/clean.txt" | sort -u > "$O/urls/api.txt"
grep -Ei '^wss?://' "$O/urls/clean.txt" | sort -u > "$O/urls/ws.txt"
grep -Ei '/(upload|import|attach|avatar|file)' "$O/urls/clean.txt" | sort -u > "$O/urls/upload.txt"
grep -Ei '/(login|signin|signup|register|auth|oauth|sso|password|reset|verify)' "$O/urls/clean.txt" | sort -u > "$O/urls/auth.txt"
grep -Ei '/graphql' "$O/urls/clean.txt" | sort -u > "$O/urls/graphql.txt"

# 4 parameter surface, split by role
unfurl keys < "$O/urls/clean.txt" 2>/dev/null | sort -u > "$O/state/params.txt"
unfurl keys < "$O/urls/api.txt" 2>/dev/null | sort -u > "$O/state/params_api.txt"
unfurl values < "$O/urls/clean.txt" 2>/dev/null | sort -u > "$O/state/values.txt"

# 5 path templating: collapse dynamic segments before counting
sed -E 's#/[0-9]{2,}#/{num}#g; s#/[0-9a-f]{8}-[0-9a-f-]{27}#/{uuid}#g; s#/[A-Za-z0-9_-]{20,}#/{token}#g' \
  "$O/urls/clean.txt" 2>/dev/null | sort -u > "$O/state/paths_templated.txt"

# 6 parameter typing: infer type from observed values
while read -r u; do
  [ -z "$u" ] && continue
  q=${u#*\?}; [ "$q" = "$u" ] && continue
  echo "$q" | tr '&' '\n' | while IFS='=' read -r k v; do
    [ -z "$k" ] && continue
    case "$v" in
      ''|*[!0-9]*) t=string ;;
      *) t=number ;;
    esac
    printf '%s\t%s\t%s\n' "$k" "$t" "$v" >> "$O/state/param_types.tsv"
  done
done < "$O/urls/clean.txt" 2>/dev/null

# 7 injection queue: every parameter stamped on its own URL sample
while read -r k; do
  [ -z "$k" ] && continue
  grep -iE "[?&]$k=" "$O/urls/clean.txt" 2>/dev/null | head -1 | qsreplace 'FUZZ' >> "$O/state/inject_queue.txt"
done < "$O/state/params.txt"

# 8 coverage row
printf '%s\ttotal=%s\tclean=%s\tjs=%s\tapi=%s\tws=%s\tparams=%s\n' "$(date -Is)" \
  "$(wc -l < "$O/urls/all.txt")" "$(wc -l < "$O/urls/clean.txt")" "$(wc -l < "$O/urls/js.txt")" \
  "$(wc -l < "$O/urls/api.txt")" "$(wc -l < "$O/urls/ws.txt")" "$(wc -l < "$O/state/params.txt")" \
  >> "$O/state/coverage.tsv"
```

## RECURSION
```bash
# after every new harvest pass: union, re-canonicalize, diff, recount
prev=$(wc -l < "$O/urls/clean.txt" 2>/dev/null || echo 0)
uro -i "$O/urls/all.txt" -o "$O/urls/clean.new" 2>/dev/null
cur=$(wc -l < "$O/urls/clean.new" 2>/dev/null || echo 0)
mv "$O/urls/clean.new" "$O/urls/clean.txt"
printf '%s\tprev=%s\tcur=%s\tdelta=%s\n' "$(date -Is)" "$prev" "$cur" "$((cur - prev))" >> "$O/state/growth.tsv"

# dynamic path families -> family fuzz roots
unfurl paths < "$O/urls/clean.txt" 2>/dev/null | awk -F/ 'NF>2{print "/"$2"/"$3"/"}' | sort -u > "$O/state/families.txt"

# path templating catches parameterized routes that plain dedupe keeps apart
grep -E '/[0-9]{2,}/|/[0-9a-f-]{30,}' "$O/urls/clean.txt" 2>/dev/null | wc -l >> "$O/state/dynamic_paths.count"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | reduction <5% on first run | corpus already canonical; continue the full role split and param typing |
| B | reduction >90% | single-template crawl; return to `url-js-harvest` with `-jc` and alternate ports |
| C | params = 3 on every URL | single-endpoint app; parameter mining is low yield, pivot to auth/logic |
| D | `ws.txt` non-empty | sockets are untested everywhere else; queue Origin + per-message auth |
| E | param type is numeric or UUID | IDOR candidate; enqueue object substitution, not just injection |
| F | repeated values across users/objects | token/identifier surface; sample and compare across identities |
| G | path template count grows | new route family; fuzz that family specifically |
| H | delta <1% two rounds and all roles regenerated | hand off canonical corpora; keep re-entry armed |

## FORCED PIVOTS (when the corpus looks flat)
1. **Alternate schemes:** repeat on `http://` and on websocket URLs.
2. **Method variants:** same path, `POST`/`PUT`/`PATCH` bodies from JS mining.
3. **Header surface:** `X-*`, `Accept`, `Content-Type` and version headers from bundles.
4. **Body parameters:** JSON keys from JS that never appear in query strings.
5. **Path parameters:** templated segments become fuzz positions (`/users/FUZZ`).
6. **GraphQL arguments:** operation arguments are parameters even without query strings.
7. **Cookies and tokens:** names found in JS are injectable surface too.
8. **Encoded duplicates:** `%2f`, `%00`, case variants and trailing dots often bypass dedupe and routing.

## PITFALLS (measured)
- `uro` is offline and idempotent; safe in loops, never invents URLs.
- `qsreplace` mangles already-encoded values; diff 5 lines before mass use.
- `unfurl` is stdin-only.
- Sorting after `anew` loses first-seen order; choose deliberately.
- `grep -i` on paths collapses case-sensitive routes; use case-sensitive counts for API paths.
- Dynamic-segment templating must run before dedupe, otherwise `/users/1` and `/users/2` look unique.

## OUTPUT
```
$O/urls/all.txt              append-only pristine union
$O/urls/clean.txt            canonical test corpus
$O/urls/api.txt              API corpus
$O/urls/js.txt               bundle corpus
$O/urls/ws.txt               socket corpus
$O/urls/auth.txt             auth surface
$O/urls/upload.txt           upload surface
$O/urls/graphql.txt          graphql surface
$O/state/params.txt          parameter surface
$O/state/params_api.txt      API-only parameters
$O/state/param_types.tsv     name, inferred type, sample
$O/state/inject_queue.txt    FUZZ-stamped URLs
$O/state/families.txt        path families
$O/state/coverage.tsv        per-round accounting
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

**This skill owns:** Aggressive URL canonicalization and parameter-surface mapping at every recursion round: role split, socket preservation, parameter typing, path templating, injectable-parameter queue, duplicate-budget accounting and grow.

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
`clean.txt` → crawl/fuzz; `api.txt` → `expansion-loop` matrix; `js.txt` → mining; `ws.txt` → websocket tests; `inject_queue.txt` → injection skills; `param_types.tsv` → IDOR and business-logic candidates.

## ENGINE WIRING (required)

- **Discovery, not only typing.** Run `arjun -u URL`, `xnLinkFinder -url URL`, and `gau H | grep '=' | qsreplace` to FIND hidden parameters, then type them. A parameter the tool never discovered is typed as anything.
- **Ranked output.** Emit every discovered endpoint + parameter into `state/recon/assets.jsonl` via `python3 "$AIYZEN_ROOT"/scripts/asset_graph.py --target "$D"` so the planner dispatches the injectable queue.
- **Graph.** After the pass run `obsidian_sync.py` so endpoints are nodes and the hub can walk param -> endpoint -> finding.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-21): path-normalisation matrix (backlog C8)

WAF and backend can disagree about what a path means: `//admin`, `/admin/.`, `/%2e/admin`, `/admin;`, `/ADMIN`, `/admin%2f`. The matrix asks each protected path for its canonical answer, then every variant, and compares the FINAL response (redirects followed).

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/path_variants.py" --campaign "$C" --hosts 20
# -> state/path_variants.tsv        host, base, variant, status, size, body_sha, baseline_status
# -> state/path_variants_flags.json host+base -> flagged variants
```

Rules:
- Baseline first; only mutate a path whose baseline is 401/403/404/405 (protected-looking).
- Follow redirects and compare the FINAL answer. A 200 that is the login page is NOT a bypass: record the final URL.
- A final 2xx inside the API namespace (not `/login`) is the real signal: escalate with the exact request.
- Same-class size differences are notes, not flags.
- One request at a time per host, 2 hosts in parallel, GET only.


## Executor (2026-12-21): `01_working/loop/redirect_chain.py` (backlog C26)

Every hop is evidence: a redirect that leaves the host, changes the scheme, or lands on a login page tells you where the app really lives.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/redirect_chain.py" --campaign "$C" --hosts 60 --max-hops 8
# -> state/redirect_chains.tsv      host, path, hop, url, status, location, cross_domain
# -> state/redirect_external.txt    unique external domains reached
```

Rules:
- Follow the chain manually, hop by hop (no `-L`): each hop is a row.
- A cross-domain hop is an estate edge: record it, then check the owner with `recon-scope-triage`.
- A loop is flagged, never followed.
- A 302 to `/login?next=...` is a login gate, not a handler (record the final URL).
- 1 request/second per host, 2 hosts in parallel.
- Measured 2026-12-21: 60 hosts, 369 rows, 69 extra hops, 4 cross-domain targets (example-spy demo/apex, example-health test, example-studio www).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `total-kill` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
