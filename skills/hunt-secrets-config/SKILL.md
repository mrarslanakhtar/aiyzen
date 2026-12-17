---
name: hunt-secrets-config
part: test
description: "Exploit leaked secrets/config/data: turn a found .env/config.json/.db/service-account/JWKS/terraform-state into demonstrated access. Verify provider keys (AWS/GCP/Azure/Stripe/SendGrid/Twilio/OpenAI/Firebase/Supabase/DB DSN), open the db/sqlite dump, use IaC state for infra, and prove blast radius. Use after recon-secrets-config surfaces real files."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-secrets-config: from leak to access

## MISSION
A leaked file is a lead, not a finding. Prove what the key opens: call the provider, read the db, list
the bucket, or reach the internal service. One verified capability per key; UNVERIFIED with reason if
not callable.

## IRON RULES
1. Classify each key by provider; test the cheapest read call.
2. A db/sqlite/dump: open it, list tables, count rows, prove one record class (PII/money), never bulk.
3. Service-account JSON: enumerate IAM, one list call per service.
4. terraform-state: extract resource names/ARNs -> asset-harvest, keys -> cloud.
5. Public-by-design keys (Stripe pk_, reCAPTCHA, statsig, Sentry DSN) are NOT findings.
6. Disk-first evidence (redact PII), then feed hub.

## DEPTH CONTRACT
- L1 key type -> L2 provider verify -> L3 capability list -> L4 blast radius -> L5 evidence -> L6 route/feed.
- Exhaustion: every key verified or bounded; db opened; two passes no new capability.

## TOOL MAP
| Tool | Use |
|---|---|
| aws/gcloud/az | cloud key verify |
| curl | provider API (Stripe/SendGrid/Slack/OpenAI/HubSpot) |
| sqlite3/psql | open db/dump |
| jq | JSON config/state parse |
| jq + curl | JWKS/SA introspection |
| python | DSN connect (psycopg/mysql) |

## PIPELINE
```bash
O=state/secrets/exploit; mkdir -p "$O/raw"
# cloud key
AWS_ACCESS_KEY_ID=.. AWS_SECRET_ACCESS_KEY=.. aws sts get-caller-identity > "$O/raw/aws.json" 2>&1
gcloud auth activate-service-account --key-file=sa.json && gcloud projects list > "$O/raw/gcp.txt" 2>&1
# db
sqlite3 app.db '.tables' > "$O/raw/db_tables.txt"; sqlite3 app.db 'select count(*) from users;' > "$O/raw/db_users.txt"
# provider key
curl -s -H "Authorization: Bearer $KEY" https://api.stripe.com/v1/charges?limit=1 > "$O/raw/stripe.json"
```

## OUTPUT
```
state/secrets/exploit/verified.tsv    key -> provider -> capability -> blast
state/secrets/exploit/raw/            provider responses, db table lists
state/tests/hunt-secrets-config/{report.md,report.json,results.jsonl,raw/}
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| cloud key escalation | `cloud-iam-deep` |
| bucket access | `hunt-cloud-misconfig` |
| PII data proof | `hunt-idor`, `info-disclosure` |
| confirmed access | `escalation-on-landing` |
| chain to asset | `chain-hunt`, `total-kill` |

| formal proof before report | `verification-gate` |
**Planner output:** `state/tests/hunt-secrets-config/results.jsonl` with `surface`,`test`,`result`,`confidence`,`next_skill`.
## INPUTS
| Source | Take | Why |
|---|---|---|
| recon-secrets-config | hits/verified.tsv | keys+files |
| host configs | provider hints | verify |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | public-by-design key | not a finding |
| B | key verify 200 with data | capability proven |
| C | db opens with rows | data class proven |
| D | SA lists projects/resources | IAM escalate |
| E | key dead | UNVERIFIED, park |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
