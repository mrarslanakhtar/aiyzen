---
name: regression-hunting
part: recon
description: Use when re-testing a target you've hunted before, on a retainer/continuous-scope program, or any time the question is "what changed since last time?" rather than "what's here?". Diff-based hunting against the deterministic `cbh diff` engine — surfaces new assets, new ranked endpoints, tech-stack drift, status-code flips, and newly flagged secrets since the last recon snapshot, so re-runs find fresh surface instead of re-reading surface already cleared.
sources: community
author: Sachin Sharma (upstream), Muhammad Arslan Akhtar (aiyzen overlay)
license: CC-BY-4.0
platforms: [linux]
upstream: elementalsouls/Claude-BugHunter
upstream_commit: 3174adf
aiyzen: imported
---

<!-- aiyzen-exhaustion-overlay:start -->
## AIYZEN EXHAUSTION OVERLAY (precedence: this section wins)

**Upstream:** `elementalsouls/Claude-BugHunter` · **AIYZEN wrapper:** aggressive exhaustion edition · **Change notice:** an overlay was added; the upstream body below is preserved.

Read this file as an attack surface to exhaust, not a checklist to finish.

### Semantic override
- **"STOP"** in the upstream text kills a **claim**, not the **class**. Kill the claim, keep the surface open.
- **"move on"** moves to the next payload, identity, host or version variant, not to the next skill.
- **"quick", "5-minute", "diminishing returns", "good enough"** and any timebox are diagnostic hints, never exit conditions.
- **A block** (WAF, 401/403, captcha, rate limit, lockout) is data. Record it, change one dimension, resend.
- **A zero result** is a tool, input or filter failure until each is ruled out.

### Identity and version ladders (always)
`anon -> user A -> user B -> staff/admin -> tenant B`
`current web -> legacy web -> mobile/API -> alternate host/port`

An endpoint tested in one state is untested. A finding proven in one state is unproven in the others.

### Method exhaustion contract
Mark this skill done only when:
1. every claim has an evidence tier and an anchor (file, row, request);
2. every rejected finding has the exact request that killed it;
3. coverage axes are marked: breadth (hosts), depth (levels), identity, version, chain;
4. killing a finding is never recorded as killing the engagement;
5. every open question has an owner skill and a next command;
6. the output is usable by another operator without asking a follow-up question.

### Forced pivots when the method feels complete
1. re-read the least-visited artifact class;
2. replay the highest-value endpoint in one new identity or tenant;
3. walk every "next step" sentence and check whether a node exists;
4. compare earliest and latest state rows for drift;
5. re-open every `n/a` and ask what request would decide it;
6. ask what an independent hunter would test first, then check it was tested.

### Handoff
Unresolved coverage -> `what-did-imiss`; open cells -> `expansion-loop`; evidence-ready findings -> `report-director`.
### Evidence contract
- No finding without request + response + reproduction step; blind classes require OOB.
- A pattern match, a status code or a single observation is a lead, not a finding.
- Record capability, not suspicion: what can this identity read, write or spend?
- A dead end without the killing request is an unfinished test.

### FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If this file says submit, send or share, read it as prepare for the operator. Test actions such as registration or receiving mail in a mailbox you control are not filing.
<!-- aiyzen-exhaustion-overlay:end -->

<!-- upstream-body:start -->
# Regression Hunting: Diff-Based Re-Testing

Programs redeploy constantly. A fresh `cbh recon` on a target you tested last month
re-surfaces hundreds of hosts/endpoints you already cleared, burning tokens and time
re-reading dead surface. This skill flips the question from **"what's here?"** (first-run
recon) to **"what changed?"** (every re-run after that) — and the changed set is exactly
where undiscovered bugs concentrate, because it's the surface nobody (including you) has
tested yet.

## Why This Matters

- **New subdomain/endpoint** = genuinely untested surface, not re-covered ground.
- **Tech-stack drift** (nginx → nginx+php, React SPA gains a new API client) = the
  tech-specific skills that didn't apply last time might apply now.
- **Status-code flip** (403 → 200 on the same path) = a fix regressed, an auth gate was
  removed, or a feature flag flipped on. This is one of the highest-signal events in
  continuous bug hunting — it means something a human decided should be blocked is now
  open.
- **New flagged secret** = time-sensitive; verify and report immediately, don't batch it
  with the rest of the hunt.
- **Removed asset** = takeover and DNS lead: resolve it, check the CNAME target, and test whether the service is claimable before closing.

## Deterministic Backing

The diff itself is **not** LLM judgment — it's a pure function over two JSON manifests
(`engine/diff.py`, unit-tested in `engine/test_diff.py`), the same trust model as
`engine/scope.py`. The LLM layer only decides *what to do* with the diff, never whether
something changed.

```bash
cbh diff target.com              # compare current recon/<target>/manifest.json against
                                  # the latest snapshot in recon/<target>/.snapshots/,
                                  # write recon/<target>/REGRESSION.md, save a new snapshot
cbh diff target.com --no-save    # dry run — diff without advancing the baseline
```

First run on a target: there's no prior snapshot, so everything is the baseline (not a
finding) — `cbh diff` says so explicitly and just stores the snapshot. Signal starts
appearing from the second run onward.

## Workflow

1. **Run recon as normal**: `/recon target.com` or `cbh recon target.com` — this
   refreshes `manifest.json` regardless of whether you've hunted this target before.
2. **Diff against history**: `/diff target.com` (or `cbh diff target.com` from a
   terminal). Read `recon/<target>/REGRESSION.md`.
3. **Triage the diff, cheapest-signal first:**
   - New flagged secrets → verify now, before anything else (time-sensitive).
   - Status-code flips (esp. 403/401 → 200) → re-test that exact path immediately; this
     is a regression in someone else's fix, often a quick, high-confidence report.
   - New ranked-surface entries → feed straight into `/hunt target.com --vuln-class
     <bug_classes from the diff>` instead of re-running the full surface.
   - Tech-stack drift → check `engine/skill_map.py`'s `TECH_SKILL` table for a
     newly-applicable tech-specific skill (e.g. target added Next.js → load
     `hunt-nextjs`).
   - New hosts with no ranked surface yet → run `/surface target.com` to rank them, then
     hunt P1.
4. **If the diff shows zero signal** (`cbh diff` reports "No change since the last
   snapshot"): the target hasn't moved. Don't re-run the full hunt — either move to a
   different target or widen recon (new subdomain sources, new crawl depth) before the
   next snapshot.

## Cadence

- **Continuous-scope / retainer programs**: run `/diff` on a schedule (daily/weekly) —
  this is the single highest-value recurring action on a program you've already cleared
  once, because it's nearly free (one recon run) and only ever surfaces genuinely new
  attack surface.
- **One-off bounty targets**: run it before a second hunting session on the same target,
  even a few days later — programs redeploy faster than most hunters re-test.
- **After a disclosed fix**: if a program patches a reported bug, diff right after to see
  if the patch introduced a status-code flip elsewhere (patches regress siblings more
  often than operators expect — see the A→B signal table in `/chain`: "IDOR on `/v2/`" →
  "same IDOR on `/v1/` (missing fix)" is exactly this pattern, caught automatically here).

## Snapshot Hygiene

Snapshots live in `recon/<target>/.snapshots/*.json`, one per `cbh diff` run that didn't
pass `--no-save`. They're just copies of `manifest.json` at a point in time — safe to
delete individually (you lose that comparison point, nothing else) or prune by age. They
contain the same data as `manifest.json` itself (hosts, tech, ranked surface, secrets
metadata) — treat them with the same handling care as recon output (never commit a real
engagement's `recon/` directory to a public repo).

## What This Skill Does NOT Do

- It does not re-test anything itself — it tells you *where* to point `/hunt` next.
- It does not replace `/surface` — new hosts still need ranking; the diff just tells you
  which hosts are new.
- It is not a vulnerability scanner — a status-code flip or tech change is a **lead**,
  not a finding. Still run it through the normal hunt → `/chain` → `/validate` pipeline
  before it becomes a report.
<!-- upstream-body:end -->

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
|---|---|---|
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Use when re-testing a target you've hunted before, on a retainer/continuous-scope program, or any time the question is "what changed since last time?" rather than "what's here?".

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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
