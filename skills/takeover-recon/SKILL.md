---
name: takeover-recon
part: recon
description: "Find dangling DNS that can be claimed: CNAME/NS/MX records pointing at deprovisioned third-party services, with provider fingerprint matching and claim-proof discipline (never claim a resource, only prove the dangling state and the provider's error page). Covers S3, Azure, GitHub Pages, Heroku, Vercel, Netlify, Shopify, Zendesk, Fastly, CloudFront and more. Use on every estate sweep and whenever a host resolves to a third-party edge."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# takeover-recon: dangling, proven

## MISSION
Find subdomains whose DNS points at a service that no longer exists, match the provider fingerprint, and prove the dangling state with the exact response. Recon never claims the resource; it proves the gap and hands it over.

## WHEN TO USE
- Every estate sweep (`host-coverage` done).
- Any host whose CNAME goes to a SaaS edge.
- After a company graph adds new roots.

## IRON RULES
1. **Resolve every record**: A/AAAA/CNAME/NS/MX/TXT, plus MX and NS of in-scope apexes.
2. **Fingerprint match required**: CNAME target AND the provider's body/status must both fit. A dead CNAME to a live site is not a takeover.
3. **Never claim.** Do not register, create or upload anything on a third-party service. Prove dangling; the operator decides.
4. **Evidence**: full DNS answer, HTTP status/headers/body hash, provider marker.
5. **No wildcard lies**: if the namespace is a wildcard, resolve a random label first and subtract.
6. **Third parties stay leads**: a dangling host on an unrelated provider is authorization-relevant; record it, do not seize it.

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| T1 records | full DNS matrix for every name | records table |
| T2 candidates | CNAME/NS/MX to third-party | candidate list |
| T3 fingerprint | provider page/status match | confidence per row |
| T4 prove | one bounded GET per candidate + control | evidence |
| T5 classify | vulnerable / not / needs-owner-check | status |
| T6 feed | leads with provider and exact record | nothing only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/osint/takeover"; mkdir -p "$O/raw"
while read -r h; do
  echo "## $h" >> "$O/records.txt"; dig +short "$h" CNAME >> "$O/records.txt"; dig +short "$h" A >> "$O/records.txt"
done < "$C/urls/subs_all.txt"
# fingerprint: compare the body against the known provider markers
cat "$O/records.txt" | grep -oE '[a-z0-9.-]+\.(amazonaws\.com|azurewebsites\.net|github\.io|herokuapp\.com|vercel\.dns|netlify\.app|myshopify\.com|zendesk\.com|fastly\.net|cloudfront\.net|wordpress\.com|ghost\.io|surge\.sh|bitbucket\.io|readme\.io|s3\.amazonaws\.com)' | sort -u > "$O/candidates.txt"
while read -r tgt; do
  h=$(grep -B3 "$tgt" "$O/records.txt" | grep '^## ' | tail -1 | cut -c4-)
  curl -sS -m 15 "http://$h" -o "$O/raw/$h.html" -w "$h %{http_code} %{size_download}\n" >> "$O/probe.tsv"
done < "$O/candidates.txt"
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| urls/subs_all.txt | every name | the record matrix |
| state/scope.json | boundary | in-scope hosts |
| host-coverage CNAMEs | already known edges | start there |
| historical-sweep | dead names that may re-resolve | old CNAMEs |

## OUTPUT
```text
osint/takeover/records.txt     every DNS answer
osint/takeover/candidates.txt  third-party edges
osint/takeover/probe.tsv       status/size per candidate
osint/takeover/raw/           provider pages
state/tests/takeover-recon/{report.md,report.json,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | wildcard namespace | subtract a random label first |
| B | CNAME dead but provider page live | not a takeover |
| C | provider error page matches | vulnerable candidate: prove, do not claim |
| D | unrelated third-party provider | authorization-blocked lead |
| E | no candidates | record the sweep and its sources |

## ROUTING AND BOUNDARY
**Owns:** dangling-DNS discovery and proof.
**Does not:** claim resources, exploit, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| more names | `asset-harvest`, `historical-sweep` |
| DNS detail | `host-coverage` |
| ownership | `recon-scope-triage` |
| cookies/email impact | `identity-impersonation` (ARTEX) |

**Planner output:** `state/recon/takeover-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- Vulnerable candidates -> `escalation-on-landing`, then `hunt-subdomain` (ARTEX).
- Dead names -> `historical-sweep`. New CNAMEs -> `host-coverage`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
