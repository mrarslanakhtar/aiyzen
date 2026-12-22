---
name: info-disclosure
part: recon
description: "Aggressive sensitive-data exposure hunt across every host: VCS repos, sourcemaps, backups, env files, CI/IaC, debug and actuator endpoints, API docs, directory listings, logs, cloud buckets, APK keys and support-desk leakage. 12 tools. Veracity-classified, blast-radius quantified, always chained into access."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# info-disclosure: real data, blast radius, chain

## MISSION
Find data the target did not mean to publish, prove it is real rather than placeholder, quantify who is exposed, then chain it into access. A leaked `.env` alone is P3; a leaked `.env` with a working key is P1. The deliverable is a capability, not a file listing.

## AGGRESSION DOCTRINE
1. **Real data or it is not a finding.** Placeholder (`changeme`, `example.com`, `AKIAIOSFODNN7EXAMPLE`) is noise.
2. **Every artifact is classified:** soft-404, SPA shell, placeholder, real, or unknown with evidence.
3. **Redact before reporting.** Prove access, never paste customer PII; use the first records and mask identifiers.
4. **Every leak gets a blast-radius statement:** how many, whose, what next.
5. **Chain or downgrade.** No pivot attempted means the finding is unfinished.
6. **Test every host and every port.** The forgotten `dev-`, `staging-`, `admin-`, `jenkins-` host leaks; the apex does not.
7. **Parallel tracks, not stop signs.** A recovered repo accelerates JS work; it does not end other tests.

## IRON RULES
1. Probe a baseline soft-404 first; compare every hit to it.
2. Fetch and inspect bodies, never trust status codes alone.
3. `.git` beats every other artifact on the same host: clone it first, keep probing others.
4. Secrets are verified against their issuing service before being called live.
5. Directory listings are mined recursively; a listing is a map, not a page.
6. Buckets are checked for list, read, write and versioning separately.
7. Every host gets a path-class status: `repo backup config docs debug log bucket trace` marked.

## DEPTH CONTRACT
- **L2** host → **L3** path class (repo/backup/config/docs/debug/log/bucket) → **L4** artifact → **L5** credential/session → **L6** downstream data access → **L7** new host or service.
- **Exhaustion:** every host has every class marked; every artifact has a veracity verdict; every real secret has a verification attempt; every bucket has read/write/list status.
- **Re-entry:** new host, new path class hit, recovered credential, new bucket name from JS, new document metadata, new repo.

## TOOL MAP (verified)
| Class | Command |
|---|---|
| .git | `gitjacker https://H -o out` / `git-dumper https://H/.git out` |
| secrets | `noseyparker scan . && noseyparker report`; `gitleaks detect -s . -v`; `trufflehog filesystem . --only-verified` |
| sourcemaps | `sourcemapper -jsurl https://H/app.js -output out/` |
| JS secrets | `jsmine -u https://H/app.js -o out.json` |
| S3/GCS | `s3scanner scan --bucket NAME` / `--buckets-file f.txt` |
| multi-cloud | `cloud_enum -k keyword -l out.txt` |
| APK | `apkleaks -f app.apk -o out.txt` |
| deps | `retire --path out/` |
| PDF metadata | `pdfinfo doc.pdf`; `pdftotext doc.pdf -` |
| DNS TXT verify | `dig +short TXT H` |

## ARTIFACT MATRIX (probe order: cheapest first, all classes)
| Class | Paths |
| VCS | `.git/HEAD`, `.git/config`, `.svn/entries`, `.hg/requires`, `.bzr/README` |
| env/config | `.env`, `.env.local`, `.env.prod`, `.env.bak`, `config.json`, `config.php.bak`, `settings.py`, `application.yml` |
| backups | `backup.zip`, `backup.tar.gz`, `backup.sql`, `db.sql`, `dump.sql`, `site.zip`, `www.zip`, `*.old`, `*.save` |
| docs/API | `swagger.json`, `openapi.json`, `api-docs`, `v2/api-docs`, `v3/api-docs`, `graphql`, `redoc` |
| debug | `actuator`, `actuator/env`, `actuator/heapdump`, `actuator/mappings`, `actuator/configprops`, `debug.log`, `logs/error.log`, `phpinfo.php`, `server-status` |
| repo meta | `.DS_Store`, `.idea/workspace.xml`, `.vscode/settings.json`, `.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, `Dockerfile`, `docker-compose.yml`, `k8s/`, `helm/` |
| package | `package.json`, `package-lock.json`, `composer.json`, `requirements.txt`, `pom.xml`, `Gemfile.lock` |
| exports | `/export`, `/download`, `/backup`, `/dump`, `/report`, `/invoice` |
| well-known | `.well-known/security.txt`, `.well-known/openid-configuration`, `sitemap.xml` |
| temp | `*.tmp`, `*.swp`, `*.orig`, `~*`, `.bak`, `.old`, `.zip` appended to a live path |

## PIPELINE (per host, all classes)
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/disclosure" "$O/state"

# baseline soft-404 for honest comparison
mkdir -p "$O/disclosure"
rnd=$(head -c 8 /dev/urandom | base64 | tr -d '/+=' | tr 'A-Z' 'a-z')
curl -sk "https://$D/$rnd" -o "$O/disclosure/baseline.body"
base_sum=$(md5sum "$O/disclosure/baseline.body" | cut -d' ' -f1)

while read -r H; do
  [ -z "$H" ] && continue
  tag=$(echo "$H" | tr '.:' '__')
  : > "$O/disclosure/$tag.paths"
  for p in .git/HEAD .git/config .svn/entries .hg/requires .bzr/README \
           .env .env.local .env.prod .env.bak config.json config.php.bak settings.py application.yml \
           backup.zip backup.tar.gz backup.sql db.sql dump.sql site.zip www.zip \
           swagger.json openapi.json api-docs v2/api-docs v3/api-docs graphql redoc \
           actuator actuator/env actuator/heapdump actuator/mappings actuator/configprops \
           debug.log logs/error.log phpinfo.php server-status \
           .DS_Store .idea/workspace.xml .vscode/settings.json .gitlab-ci.yml Jenkinsfile \
           Dockerfile docker-compose.yml package.json package-lock.json composer.json \
           requirements.txt pom.xml Gemfile.lock .well-known/security.txt \
           .well-known/openid-configuration sitemap.xml; do
    out=$(curl -sk -m 8 -o /dev/null -w '%{http_code} %{size_download} %{content_type}' "https://$H/$p")
    printf '%s\t%s\n' "$p" "$out" >> "$O/disclosure/$tag.paths"
  done

  # fetch candidates that are not the baseline and classify
  awk '$2 ~ /^(200|301|302|401|403)$/ {print $1}' "$O/disclosure/$tag.paths" | while read -r p; do
    b="$O/disclosure/$tag.$(echo "$p" | tr '/' '_').body"
    curl -skL -m 10 "https://$H/$p" -o "$b"
    sum=$(md5sum "$b" | cut -d' ' -f1)
    [ "$sum" = "$base_sum" ] && continue
    cls="unknown"
    grep -qiE 'SQLSTATE|Traceback|stack trace|Exception in thread|root:|password|secret|api[_-]?key|BEGIN (RSA|EC|OPENSSH)' "$b" && cls="real"
    grep -qiE 'changeme|example\.com|AKIAIOSFODNN7EXAMPLE|your[_-]?(key|token)|xxx+' "$b" && cls="placeholder"
    grep -qiE '<html|<!doctype html' "$b" && cls="shell"
    printf '%s\t%s\t%s\t%s\n' "$H" "$p" "$(wc -c < "$b")" "$cls" >> "$O/disclosure/classified.tsv"
  done
done < "$O/hosts.txt"

# repositories: clone every exposed one
while read -r H; do
  [ -z "$H" ] && continue
  gitjacker "https://$H" -o "$O/disclosure/git_$H" >/dev/null 2>&1 || git-dumper "https://$H/.git" "$O/disclosure/git_$H" >/dev/null 2>&1
done < <(awk -F'\t' '$2==".git/HEAD" && $3 ~ /^200/ {print $1}' "$O/disclosure"/*.paths 2>/dev/null | sort -u)

# cloud buckets from keywords, JS and debrided names
cloud_enum -k "${D%%.*}" -l "$O/disclosure/buckets.txt" >/dev/null 2>&1
grep -rhoE '[a-z0-9.-]+\.s3[.-][a-z0-9-]*\.amazonaws\.com' "$O/mine" 2>/dev/null | sort -u | \
  sed -E 's#.*//?([a-z0-9.-]+)\..*#\1#' | while read -r B; do s3scanner scan --bucket "$B"; done

# APK and document metadata
find "$O" -name '*.apk' -exec apkleaks -f {} -o {}.txt \; 2>/dev/null
```

## VERACITY AND BLAST RADIUS
| Verdict | Test | Next action |
|---|---|---|
| `shell` | body matches the SPA baseline | reject; not the artifact |
| `placeholder` | sample keys, docs values, example domains | informational; do not report as live |
| `real` | stack trace, credentials, keys, records, internal paths | count records, classify data, verify secrets |
| `unknown` | body differs but no pattern | open manually; never assume |

Blast radius must state: **record count**, **data classes** (PII, credentials, internal, financial), **access level** (read/write/admin), **who is exposed** (customers, employees, tenants), and **next capability** (login, DB read, cloud write, ticket access).

## RECURSION
```bash
# every recovered repo/env -> search for more credentials -> verify
noseyparker scan "$O/disclosure" --datastore "$O/disclosure/np.db" >/dev/null 2>&1
noseyparker report --datastore "$O/disclosure/np.db" > "$O/disclosure/np.txt" 2>/dev/null
trufflehog filesystem "$O/disclosure" --only-verified >> "$O/disclosure/np.txt" 2>/dev/null
gitleaks detect -s "$O/disclosure/git" --no-git -v >> "$O/disclosure/np.txt" 2>/dev/null

# every bucket found -> list, read, write, versions
while read -r B; do
  s3scanner scan --bucket "$B" >> "$O/disclosure/bucket_scan.txt" 2>/dev/null
done < <(awk '{print $1}' "$O/disclosure/buckets.txt" 2>/dev/null | sort -u)

# directory listings -> recurse one level
grep -l 'Index of /' "$O"/disclosure/*.body 2>/dev/null | while read -r L; do
  grep -oE 'href="[^"?]+/"' "$L" | sed 's/href="//; s/"$//' >> "$O/disclosure/dirs.txt"
done
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | `.git/HEAD` 200 | clone now, mine history, keep other classes running in parallel |
| B | 200 but body is SPA shell for `.env` | soft-404; reject and continue |
| C | secret found | verify with its service; fail = informational |
| D | bucket list works but objects are placeholders | P4; real user data = P1/P2 with count + sample |
| E | debug endpoint exposes env vars | check DB/cloud creds, attempt one read, record capability |
| F | directory listing | recurse one level, enqueue every child path |
| G | ticket/helpdesk data visible | pivot to `identity-impersonation`; highest-value disclosure class |
| H | every host/class marked and every secret verified/attempted | hand off; keep re-entry armed |

## FORCED PIVOTS (when disclosure looks empty)
1. **Backup naming:** `host`, `app`, `www`, `db`, date-stamped, environment-suffixed.
2. **Archive extensions:** `.zip .tar.gz .tgz .rar .7z .sql .bak .old .orig .save`.
3. **Temp files:** editor swap files next to known scripts (`index.php~`, `.index.php.swp`).
4. **CI artifacts:** build logs, coverage reports, test results, artifact directories.
5. **API docs:** Swagger UI often references a hidden spec host or version.
6. **Error-triggered traces:** malformed input reveals framework, ORM and file paths.
7. **Cloud aliases:** `storage.`, `assets.`, `cdn.`, `static.`, `files.` hostnames.
8. **Mobile and desktop clients:** APK/EXE strings carry endpoints and keys absent from web.

## PITFALLS (measured)
- `s3scanner scan --bucket` is read-only unless `--dangerous`; never enable it on production scope.
- `cloud_enum` needs `-l` or output is console-only.
- `apkleaks` requires `-f` and writes plaintext secrets; store output outside the repo.
- `gitleaks detect -s` scans history only in a git repo; bare dumps need `--no-git`.
- `pdfinfo`/`pdftotext` (poppler) are the working metadata path; `metagoofil` upstream is Python 2.
- A 200 on every path means catch-all; baseline comparison is mandatory.
- A large file is not a finding; content class and record count decide severity.

## VRT MAPPING
| Evidence | VRT category | Typical priority |
| repo/env with live creds | Sensitive Data Exposure > Credentials | P1-P2 |
| ticket/helpdesk internal data | Broken Authentication and Session Management | P1 |
| customer PII endpoint | Sensitive Data Exposure > PII | P1-P2 |
| backup/DB dump | Sensitive Data Exposure > Database | P2 |
| sourcemap with secrets | Sensitive Data Exposure > Source Code | P2-P3 |
| stack traces/debug only | Information Disclosure > Path/Stack | P3-P4 |

## OUTPUT
```
$O/disclosure/*.paths        per-host probe results
$O/disclosure/classified.tsv host path size verdict
$O/disclosure/hits.txt       real artifacts only
$O/disclosure/git_*/         recovered repositories
$O/disclosure/buckets.txt    cloud enumeration log
$O/disclosure/bucket_scan.txt bucket access matrix
$O/disclosure/np.txt         verified secrets
$O/disclosure/apk.txt        mobile secrets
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

**This skill owns:** Aggressive sensitive-data exposure hunt across every host: VCS repos, sourcemaps, backups, env files, CI/IaC, debug and actuator endpoints, API docs, directory listings, logs, cloud buckets, APK keys and support-desk lea.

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
Verified credentials → `expansion-loop` (auth cell) and validation ladder; repos → `js-endpoint-mining`; buckets → data-class quantification; paths → `url-js-harvest`; ticket data → `identity-impersonation`; new hosts → `asset-harvest`.

## ENGINE WIRING (required)

- A leaked credential/secret/bucket -> `escalation-on-landing` (it is a capability, not a note). A leaked hostname -> `asset-harvest` pass 3.
- Favicon-hash + Censys/Shodan origin pivot for every live host (reveal origin IPs behind the CDN).
- After a disclosure sweep run `python3 "$AIYZEN_ROOT"/scripts/asset_graph.py --target "$D"` so each disclosure attaches to an asset node and a rank row; then `obsidian_sync.py` to mirror.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## Executor (2026-12-21): `01_working/loop/error_trigger.py` (backlog C24)

Malformed input makes frameworks talk: stack traces, file paths, SQL errors, template names.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/error_trigger.py" --campaign "$C" --hosts 30
# -> state/error_triggers.tsv      host, payload, status, size, indicator
# -> state/error_disclosures.txt   hosts that leaked something
# -> state/tests/error-trigger/raw/ bodies of indicative or 5xx responses
```

Payloads: null byte, array and malformed bracket params, quote, traversal shape, invalid UTF-8, long path, broken JSON/array/XML POST.

Rules:
- Always compare with the normal baseline; a different 200 is not automatically a leak.
- Indicators are language families (python/java/node/php/sql/ruby/dotnet), real filesystem paths and generic stack words. Generic `app/` or `src/` strings in HTML are noise and are not counted.
- 415/400/302 answers are recorded but are not disclosure.
- 1 request/second per host, 2 hosts in parallel, no state change.
- Measured 2026-12-21 on 30 hosts: 154 notable answers, no real stack trace; `api.example-spy.at` returns a generic Apache 500 on broken JSON/XML.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `total-kill` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
