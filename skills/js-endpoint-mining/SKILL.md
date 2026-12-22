---
name: js-endpoint-mining
part: recon
description: "Aggressive recursive mining of every JS bundle on every host: endpoints, route strings, parameters, GraphQL operations, websocket and cloud URLs, source maps, secrets with live verification, exposed .git and APKs. 14 tools. Mine, prove, then recurse into each discovered API root. Use when bundles exist and hidden APIs, admin routes or hardcoded credentials must be reached."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# js-endpoint-mining: mine, prove, recurse

## MISSION
Turn every bundle into five artifacts: endpoints, route families, parameters, GraphQL operations and verified credentials. Then recurse: every endpoint becomes a deeper enumeration root, every recovered source becomes a new bundle, every secret becomes a live capability or a documented dead end.

## AGGRESSION DOCTRINE
1. **Per bundle, four engines minimum** (jsluice + LinkFinder + jsmine + xnLinkFinder). One engine misses 30-50% of paths.
2. **A string is a candidate; a response is evidence.** Every endpoint gets `status size hash content-type` before it is called real.
3. **A secret is a lead until it answers an API.** Verify or downgrade; never report "possible key".
4. **Repository check precedes mining** because a leaked `.git` is a total compromise in 30 seconds.
5. **Recurse into roots:** `/api/`, `/internal/`, `/v2/`, `/graphql`, `/admin` are new hosts for enumeration purposes.
6. **No early exit:** every bundle mined, every candidate probed in three auth states, every API root fuzzed, two passes with no new endpoint.
7. **Bundles hide bundles:** chunks, workers, source maps and CSS references are inputs, not decoration.

## IRON RULES
1. Download each bundle once, hash it, and never re-fetch unless the hash changes.
2. Normalize extracted strings before counting: absolute, relative, protocol-relative, template-literal fragments.
3. Probe every candidate against every host that could serve it, not just the origin bundle host.
4. Method matters: `GET` 404 with `POST` 200 is a finding, not a miss.
5. Auth matters: replay the proof matrix as `anon`, `user` and `admin` where accounts exist.
6. Secrets are verified against their issuing service; a format match alone is informational.
7. Everything mined feeds `url-normalization` so duplicate work is not repeated downstream.

## DEPTH CONTRACT
- **L2** bundle → **L3** endpoint → **L4** parameter/role → **L5** second-order (stored value rendered elsewhere, uploaded file parsed, webhook fetched) → **L6** new API root or new host.
- Every endpoint family (`/api/admin/*`, `/internal/*`, `/v2/*`) is enumerated with its own wordlist, not merely listed.
- **Exhaustion:** `state/mine.tsv` shows every JS file `mined=done proved=done`, every root fuzzed, two passes with no new endpoint.
- **Re-entry:** new bundle, new chunk, new source map, new host, new parameter, new API version.

## TOOL MAP (verified)
| Tool | Command | Output |
|---|---|---|
| jsluice | `jsluice urls f.js` / `jsluice secrets f.js` | paths, secrets |
| jsmine | `jsmine -f local.js -o out.json` / `jsmine -u URL -o out.json` | structured findings |
| LinkFinder | `LinkFinder -i f.js -o cli` | relative paths |
| SecretFinder | `SecretFinder -i f.js -o cli` | secret patterns |
| xnLinkFinder | `xnLinkFinder -i https://H -sf H -o cli -d 1` | deep links |
| mantra | `mantra https://H/app.js -s` | secrets/endpoints |
| JSA | `JSA -v -f https://H/app.js` (TTY) | unpacked JS |
| trufflehog | `trufflehog filesystem . --only-verified` | verified secrets |
| gitleaks | `gitleaks detect -s . -v` | repo secrets |
| gitjacker | `gitjacker https://H -o out` | repo dump |
| git-dumper | `git-dumper https://H/.git out` | repo dump |
| apkleaks | `apkleaks -f app.apk -o out.txt` | mobile strings |
| noseyparker | `noseyparker scan . && noseyparker report` | corpus secrets |
| shhgit | `shhgit -config-path .` | repo secrets |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/mine" "$O/state"

# 0 repository check on EVERY host, parallel track from here on
while read -r H; do
  [ -z "$H" ] && continue
  code=$(curl -sk -o /dev/null -m 8 -w '%{http_code}' "https://$H/.git/HEAD")
  [ "$code" = "200" ] && echo "$H git-exposed" | tee -a "$O/state/git.txt"
done < "$O/hosts.txt"

# 1 download every bundle once, keyed by content hash
while read -r u; do
  [ -z "$u" ] && continue
  f="$O/mine/$(echo "$u" | md5sum | cut -c1-8).js"
  [ -s "$f" ] || curl -skL --max-time 30 "$u" -o "$f"
done < "$O/urls/js.txt"

# 2 multi-engine extraction
: > "$O/mine/raw.txt"
for f in "$O"/mine/*.js; do
  [ -s "$f" ] || continue
  jsluice urls "$f" >> "$O/mine/raw.txt" 2>/dev/null
  jsluice secrets "$f" >> "$O/mine/secrets.raw" 2>/dev/null
  LinkFinder -i "$f" -o cli >> "$O/mine/raw.txt" 2>/dev/null
  jsmine -f "$f" -o "$f.json" >/dev/null 2>&1
done
jq -r '.findings[]?.value' "$O"/mine/*.json 2>/dev/null >> "$O/mine/raw.txt"
sort -u "$O/mine/raw.txt" | grep -E '^(/|https?://|wss?://)' > "$O/mine/urls.txt"

# 3 route strings, params, graphql ops, cloud endpoints
cat "$O"/mine/*.js 2>/dev/null > "$O/mine/all.js"
grep -oE '"/[a-zA-Z0-9_./{}$:-]{2,}"' "$O/mine/all.js" | tr -d '"' | sort -u >> "$O/mine/urls.txt"
grep -oE '[?&][a-zA-Z0-9_]{2,}=' "$O/mine/all.js" | tr -d '?&=' | sort -u > "$O/mine/params.txt"
grep -oE '(query|mutation)[[:space:]]+[A-Za-z0-9_]+' "$O/mine/all.js" | sort -u > "$O/mine/graphql_ops.txt"
grep -oE '(https?|wss?)://[^"'"'"' <>]+' "$O/mine/all.js" | sort -u > "$O/mine/external.txt"

# 4 secrets: corpus-wide engines
noseyparker scan "$O/mine" --datastore "$O/mine/np.db" >/dev/null 2>&1
noseyparker report --datastore "$O/mine/np.db" > "$O/mine/secrets.txt" 2>/dev/null
trufflehog filesystem "$O/mine" --only-verified >> "$O/mine/secrets.txt" 2>/dev/null
gitleaks detect -s "$O/mine" -v >> "$O/mine/secrets.txt" 2>/dev/null

# 5 proof matrix: GET/POST/OPTIONS x hosts x auth states (where available)
: > "$O/mine/proof.tsv"
while read -r p; do
  [ -z "$p" ] && continue
  case "$p" in /*) : ;; *) continue ;; esac
  for base in "https://$D" $(head -5 "$O/hosts.txt" 2>/dev/null | sed 's|^|https://|'); do
    for m in GET POST OPTIONS; do
      out=$(curl -sk -m 10 -X "$m" -o /dev/null -w '%{http_code} %{size_download} %{content_type}' "$base$p")
      printf '%s\t%s\t%s\t%s\n' "$m" "$base$p" "$out" "$(curl -sk -m 10 "$base$p" | md5sum | cut -c1-8)" >> "$O/mine/proof.tsv"
    done
  done
done < "$O/mine/urls.txt"

# 6 repos and APKs when present
while read -r H; do
  [ -z "$H" ] && continue
  gitjacker "https://$H" -o "$O/mine/git_$H" >/dev/null 2>&1
done < <(cut -d' ' -f1 "$O/state/git.txt" 2>/dev/null)
find "$O/mine" -name '*.apk' -exec apkleaks -f {} -o {}.txt \; 2>/dev/null
```

## SECRET VERIFICATION
A secret is promoted only when it answers its issuing API. One command per class, output stored in `$O/mine/verified.tsv`.

| Class | Verification |
|---|---|
| AWS | `aws sts get-caller-identity` with `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` |
| GitHub | `curl -s -H "Authorization: token $T" https://api.github.com/user` |
| GitLab | `curl -s -H "PRIVATE-TOKEN: $T" https://gitlab.com/api/v4/user` |
| Slack | `curl -s -H "Authorization: Bearer $T" https://slack.com/api/auth.test` |
| Stripe | `curl -s -u "$T:" https://api.stripe.com/v1/balance` |
| SendGrid | `curl -s -H "Authorization: Bearer $T" https://api.sendgrid.com/v3/scopes` |
| Google | `curl -s "https://www.googleapis.com/oauth2/v1/tokeninfo?access_token=$T"` |
| Twilio | `curl -s -u "$SID:$T" "https://api.twilio.com/2010-04-01/Accounts/$SID.json"` |
| JWT | `cut -d. -f2 \| base64 -d 2>/dev/null \| jq .` (check `exp`, `aud`, `role`) |
| Firebase | `curl -s "https://identitytoolkit.googleapis.com/v1/projects?key=$T"` |

Verification mapping is a capability statement: what the key can read, write, or spend. A verified read-only key beats ten unverified format matches.

## RECURSION
```bash
# API roots -> deep enumeration per family
grep -E '/(api|internal|admin|v[0-9]+|graphql|rest)/' "$O/mine/urls.txt" 2>/dev/null \
  | awk -F/ '{print "/"$2"/"$3"/"}' | sort -u > "$O/state/api_roots.txt"
while read -r R; do
  [ -z "$R" ] && continue
  feroxbuster -u "https://$D$R" -w api_words.txt -d 2 -C 404 -o "$O/mine/deep_$(echo "$R" | tr '/' '_').txt" 2>/dev/null
done < "$O/state/api_roots.txt"

# GraphQL: introspect, then mine operations for arguments
curl -sk -X POST "https://$D/graphql" -H 'Content-Type: application/json' \
  --data '{"query":"{__schema{types{name fields{name args{name type{name kind}}}}}}"}' > "$O/mine/graphql_schema.json" 2>/dev/null

# recovered source maps are new bundles -> re-mine
find "$O/deob" -name '*.js' -type f 2>/dev/null -exec jsluice urls {} \; >> "$O/mine/raw2.txt"
sort -u "$O/mine/raw2.txt" | grep -E '^(/|https?://)' >> "$O/mine/urls.txt"

# chunk graph: strings that look like hashed bundles
grep -oE '[a-zA-Z0-9_-]{6,}\.(js|mjs)' "$O/mine/all.js" 2>/dev/null | sort -u > "$O/state/chunks.txt"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | three engines return identical lists | extraction saturated; shift budget to proof matrix + params + auth diff |
| B | 200 with identical body on unrelated paths | catch-all router; require JSON content-type or body diff |
| C | `.git` recovered | clone and mine history in parallel; JS mining continues |
| D | secret matches format but verification fails | demote to informational, keep in `secrets.raw` for pattern re-use |
| E | secret verifies | record capability, then replay it against every host and API root |
| F | endpoint 404 on GET but 200 on POST | method-specific route; add to fuzz matrix with the working method |
| G | endpoint differs anon vs user vs admin | authorization surface; queue IDOR/authz tests with the exact diff |
| H | zero verified findings after full pass | pivot: parameter fuzz, auth diff, sibling host, mobile APK, source recovery |
| I | two passes add no endpoint | hand off; keep re-entry armed for new bundles/hosts |

## FORCED PIVOTS (when mining looks empty)
1. **Parameter fuzzing** on every proofed endpoint using `mine/params.txt` as the seed.
2. **Auth diff:** same endpoint with two accounts; body size and field differences are leads.
3. **Sibling hosts:** replay the endpoint list against every host, not just the bundle origin.
4. **Version drift:** swap `/v1` ↔ `/v2` ↔ `/v3`; old versions often lack new auth checks.
5. **Mobile parity:** APK strings frequently expose endpoints removed from web bundles.
6. **Source recovery:** a source map turns minified strings into named routes and env keys.
7. **GraphQL:** introspect, then test every mutation with a low-priv token and cross-tenant ids.
8. **Cloud URLs:** S3/GCS/Firebase endpoints from bundles are data stores, not links.

## PITFALLS (measured)
- `xnLinkFinder` refuses to run without `-sf`.
- `JSA` uses stdin when not a TTY; `-f` is ignored in pipes.
- `jsmine` uses `--help` (not `-h`); output is JSON only with `-o`.
- `SecretFinder` is slow on a 5 MB combined file; split per host.
- `gitleaks detect -s` scans history only in a git repo; bare dumps need `--no-git`.
- Template-literal paths (`/api/${v}/users`) must be normalized before fuzzing.
- Proof by status alone is weak; hash and content-type separate routers from endpoints.

## OUTPUT
```
$O/mine/urls.txt        candidate endpoints + route strings
$O/mine/proof.tsv       method URL status size type hash
$O/mine/params.txt      parameter surface
$O/mine/secrets.txt     raw secret hits
$O/mine/verified.tsv    verified secret + capability
$O/mine/graphql_ops.txt named operations
$O/mine/external.txt    external/cloud/socket URLs
$O/state/api_roots.txt  deep-enumeration frontier
$O/state/git.txt        hosts with exposed .git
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

**This skill owns:** Aggressive recursive mining of every JS bundle on every host: endpoints, route strings, parameters, GraphQL operations, websocket and cloud URLs, source maps, secrets with live verification, exposed .git and APKs.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |

## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
Endpoints → `url-normalization` then fuzzing; parameters → injection skills; verified secrets → `info-disclosure` blast-radius; source maps → `js-deobfuscation`; exposed repos → credential testing; API roots → `expansion-loop` matrix. Every new endpoint re-enters this skill through `mine/raw2.txt`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `total-kill` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
