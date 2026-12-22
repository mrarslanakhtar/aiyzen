---
name: cloud-recon
part: recon
description: "Discover the target's cloud storage and static hosting: S3, GCS, Azure Blob, DigitalOcean Spaces, Backblaze, R2 and Firebase Storage, from brand/subdomain permutations and JS/config leaks, then check each one's permission with read-only requests (list, object read, write probe that never writes). Records public exposure with proof. Use whenever a brand has many products, a JS bundle names a bucket, or a host serves static assets."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# cloud-recon: buckets, proven

## MISSION
Find every storage bucket the target owns and say exactly what it allows: public list, public object read, or nothing. Read-only proofs only; never upload, overwrite or delete.

## WHEN TO USE
- Estate has multiple brands/products (bucket names follow them).
- JS, config or mobile app names an S3/GCS/Azure/Firebase bucket.
- A host serves static assets from a CDN origin.

## IRON RULES
1. **Read-only.** GET list/object only. A write check is a signed, reversible probe with the operator's written approval - otherwise it is a hypothesis, not a test.
2. **Ownership proof first.** A bucket name matching a brand is a candidate until content or CNAME/TLS proves it belongs to the target.
3. **Never download bulk data.** One object plus a count, redacted.
4. **Record the exact permission**: list denied/allowed, object read, region, headers.
5. **No credential abuse.** Keys found in JS are validated with a single read-only call, never used to modify.
6. **Disk first.**

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| K1 seeds | brand/product/tenant permutations + JS-derived bucket names | candidate list |
| K2 resolve | S3/GCS/Azure/DO/R2/Firebase endpoints per candidate | endpoint per row |
| K3 permission | list, object read (one), headers | permission matrix |
| K4 ownership | content/CNAME/cert correlation | owned yes/no/unknown |
| K5 exposure | classify public-list > public-read > private | evidence |
| K6 feed | leads + estate | nothing only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/osint/cloud"; mkdir -p "$O/raw"
# K1: names from brands + JS
grep -hoE '[a-z0-9.-]*(s3|storage|cdn|assets|static|media|backup)[a-z0-9.-]*' "$C"/state/tests/*/endpoints.tsv 2>/dev/null | sort -u > "$O/names.txt"
# K2/K3: bounded read-only checks
while read -r b; do
  for url in "https://$b.s3.amazonaws.com/" "https://storage.googleapis.com/$b" "https://$b.blob.core.windows.net/"; do
    curl -sS -m 10 -o "$O/raw/$(echo "$url" | sha1sum | cut -c1-10)" -w "%{http_code} $url\n" "$url" >> "$O/probe.tsv"; sleep 1
  done
done < <(head -200 "$O/names.txt")
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| state/estate.json | brands/domains | seed names |
| JS endpoints (endpoints.tsv) | bucket hosts | real names |
| host-coverage CNAMEs | storage edges | ownership |
| mobile apps | firebase config | storage targets |
| scope.json | boundary | only the target's buckets |

## OUTPUT
```text
osint/cloud/names.txt       candidates
osint/cloud/probe.tsv       status per endpoint
osint/cloud/permissions.tsv list/read/region per owned bucket
osint/cloud/raw/            one response per endpoint
state/tests/cloud-recon/{report.md,report.json,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | ownership unproven | keep as candidate, do not download |
| B | public list | one object + count, then stop |
| C | public read | one object, redact |
| D | write looks possible | hypothesis only; operator approval + signed probe |
| E | key found in JS | one read-only call, record, do not modify |

## ROUTING AND BOUNDARY
**Owns:** cloud storage discovery and permission proof.
**Does not:** modify buckets, use credentials beyond one read, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| leaked keys | `recon-secrets-config`, `hunt-secrets-config` |
| SSRF into metadata | `hunt-ssrf` (ARTEX) |
| API surface on storage | `api-recon` |
| app config | `mobile-recon`, `recon-binary-apps` |

**Planner output:** `state/recon/cloud-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- Public buckets -> `escalation-on-landing`, then `hunt-cloud-misconfig` (ARTEX).
- Found keys -> `recon-secrets-config`. New hosts -> `asset-harvest`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
