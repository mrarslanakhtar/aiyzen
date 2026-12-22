---
name: recon-secrets-config
part: recon
description: "Hunt high-value secret/config/data leaks that other skills skim: .env, .config, config.json, .db/.sqlite/.sql, .git, backups, terraform state, JWKS, service-account JSON, key material. Verify each hit and quantify blast radius; feed secrets/config leads to AIYZEN-HUB with cat/secrets markers. Use whenever scanning for env/config/db leaks or credential exposure."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# recon-secrets-config: the leaks that matter

## MISSION
Find files that should never be public: `.env`, `config.json`, `.db`/`.sqlite`, dumps, `.git`, IaC
state, JWKS, service-account JSON. A real key opens a backend; a real db opens data. Classify each by
blast radius, not by presence.

## IRON RULES
1. A 200 is not a leak: diff against the host's SPA baseline; a shared body = shell, not a file.
2. Verify every secret live where possible (key -> API call) or mark UNVERIFIED with the reason.
3. Public-by-design keys (Stripe pk_, reCAPTCHA site, statsig client, Sentry DSN) are not findings.
4. `.env`/.db hits -> `raw/` on disk, then route to `hunt-secrets-config`.
5. Cloud buckets by name -> `hunt-cloud-misconfig`; hosting/origin -> `info-disclosure`.
6. Disk-first report; then feed hub with cat/secrets markers.

## DEPTH CONTRACT
- L1 path sweep -> L2 baseline-diff real files -> L3 extract keys -> L4 verify/live -> L5 blast radius -> L6 route/feed.
- Exhaustion: every host x file-family tried; every 200 classified; two passes no new real file.

## FILE FAMILIES
`.env` `.env.*` `config.json` `.config` `*.config.js` `.npmrc` `.git/config` `.git/HEAD` `terraform.tfstate` `*.tfstate` `backup.*` `*.bak` `*.old` `*.zip` `*.tar.gz` `dump.sql` `*.sqlite` `*.db` `jwks.json` `*.pem` `service-account*.json` `firebase.js` `supabase.ts` `swagger.json` `.DS_Store` `server-status` `phpinfo.php` `actuator/env`.

## TOOL MAP
| Tool | Use |
|---|---|
| ffuf/feroxbuster | file-family sweep |
| curl + sha256 | baseline-diff 200s |
| gitleaks/trufflehog | secrets in fetched files/JS |
| jq | config/key extraction |
| aws/gcloud/az | verify cloud keys |
| jq/curl | JWKS/service-account introspection |

## PIPELINE
```bash
O=state/secrets; mkdir -p "$O/raw"
while read -r h; do
  for f in .env .env.local config.json .config .npmrc .git/config .git/HEAD terraform.tfstate jwks.json .DS_Store dump.sql app.db; do
    code=$(curl -sk -o "$O/raw/${h}__$(echo $f|tr / _)" -w '%{http_code}' "https://$h/$f")
    [ "$code" = 200 ] && echo "$h/$f" >> "$O/hits.txt"
  done
done < hosts.txt
# baseline diff: drop bodies shared by >8 hosts
sha256sum "$O/raw"/* | awk '{print $1}' | sort | uniq -c | awk '$1>8{print $2}' > "$O/catchall.txt"
```

## OUTPUT
```
state/secrets/hits.txt            real candidate URLs
state/secrets/verified.tsv        key -> type -> verified/blast
state/secrets/catchall.txt        shared-body hashes (drop)
state/tests/recon-secrets-config/{report.md,report.json,raw/}
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| exploit .env/db | `hunt-secrets-config` |
| bucket/origin | `hunt-cloud-misconfig` |
| key opens cloud | `cloud-iam-deep` |
| verify key | `escalation-on-landing` |

**Planner output:** `state/tests/recon-secrets-config/results.jsonl` with `surface`,`result`,`confidence`,`next_skill`.
| a C1 path from these assets | `total-kill` |

## INPUTS
| Source | Take | Why |
|---|---|---|
| hosts.txt | live hosts | sweep targets |
| JS/APK | config URLs | direct paths |
| prior hits | dedupe | avoid repeat |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | 200 == SPA baseline | drop as shell |
| B | key present | verify live or UNVERIFIED |
| C | .env/.db real | route hunt-secrets-config |
| D | bucket name | hunt-cloud-misconfig |
| E | public-by-design | not a finding |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.


## Executor (2026-12-21): `01_working/loop/sentry_probe.py` (backlog C31)

A Sentry DSN in a bundle is a write capability into the target's error tracker.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/sentry_probe.py" --campaign "$C"
# -> state/sentry_probe.tsv   dsn_host, project, key_last4, status, accepts_events, event_id, source
```

Classes: ACCEPTS_EVENTS (200), KEY_VALID_BAD_PAYLOAD (400), REJECTED (401/403), UNREACHABLE.

Rules:
- One minimal empty event per DSN is the proof; no bulk and no data touched.
- A DSN that accepts events is a lead for `hunt-metrics-exposure`/`hunt-secrets-config` (event injection into the tracker), not a data read.
- Scan the WHOLE corpus (state, osint, urls) - the DSN lived in state/tracking_ids.tsv, not under tests/.
- Measured 2026-12-21: `sen.example.net` project 1 accepts events (200, event id recorded).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hunt-secrets-config` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
