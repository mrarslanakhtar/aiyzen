---
name: hunt-cache-deception
part: test
description: "Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user. Tests path confusion, encoded slashes, suffix tricks and cache rules, then confirms with a second identity."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-cache-deception: private response in a public cache

## MISSION
Make the cache store a response that belongs to one user, then retrieve it as another user or anonymously. The finding is not a cached page; it is another identity's data served from the cache.

## IRON RULES
1. Use an authenticated page with unique per-user data.
2. Append static-looking suffixes: `.css`, `.js`, `.png`, `.json`, `;`, `%2f`, `..;`.
3. Check whether the response is cached (`X-Cache`, `Age`, `CF-Cache-Status`).
4. Fetch the same URL without the session and compare the body.
5. A public page cached is not a finding; the private marker must survive.
6. Test the origin and the CDN independently.
7. Clear the cache between attempts or use a unique query key.

## DEPTH CONTRACT
- **L1** private page → **L2** static suffix accepted → **L3** response cached → **L4** anonymous retrieval → **L5** cross-user or cross-tenant data.
- Exhaustion: every cache rule, suffix, separator and encoding.
- Re-entry: new CDN rule, new route, new static extension.

## PAYLOADS
```text
/account/profile.css
/account/profile.js
/account/profile%2f.css
/account/profile;.css
/account/profile/..;/
/account/profile.json
/account/profile%00.css
```

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; C="$O/cache-deception"; mkdir -p "$C"
for p in "/account/profile.css" "/account/profile%2f.css" "/account/profile;.css"; do
  curl -sk -b "$C/jar" -D "$C/auth.h" -o "$C/auth.b" "https://$T$p"
  curl -sk -D "$C/anon.h" -o "$C/anon.b" "https://$T$p"
  printf '%s\t%s\t%s\n' "$p" "$(md5sum "$C/auth.b" | cut -d' ' -f1)" "$(md5sum "$C/anon.b" | cut -d' ' -f1)" >> "$C/compare.tsv"
done
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | both bodies same | add a unique marker to the private page |
| B | no cache header | try origin, alternate CDN, different extension |
| C | cached but public | verify the private marker |
| D | cache key includes cookie | try `Vary` and cookie-less path |
| E | second user gets data | capture both identities and the cache header |

## OUTPUT
```
$O/cache-deception/compare.tsv
$O/cache-deception/auth.b
$O/cache-deception/anon.b
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request and a response and a control.** Without the control that rules out the benign explanation, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS. Never let an inference inherit the label of an observation.
3. **A 200 is not success.** Parse the body. An error body, a silent discard or an empty list is a failure, and many APIs return 200 with all three.
4. **Minimum proof.** One record plus a count, never a bulk extract, never another tenant's data beyond what proves the class.
5. **No impact, no finding.** If it cannot chain to an asset and cannot demonstrate a consequence, it is a note, and notes do not go in the report.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| engine state | `recon/`, host matrix, `state/scope.json` | hosts, ports, protocols in scope |
| vault | `Overview.md`, `Chains/`, prior protocol findings | what was concluded |
| headers and config | CDN, cache, CORS, HSTS, certificate chain | the front-end behaviour |
| DNS and CT | CNAME, SAN, PTR | origins and names behind the edge |
| proxy notes | request smuggling and cache tests already run | avoid repeating a failed parser test |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user.

**It does not:** escalate, chain, prove or report. Those belong to the skills below, and a confirmed result must leave this skill immediately.

| If you need | Load |
|---|---|
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| the same shape should be checked elsewhere | `hunt-variant` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| too many weak leads to rank | `impact-first` |
| something untested is suspected | `what-did-imiss` |

## AGGRESSION HOOK

A poisoned response is a waypoint. Push until a second, clean client receives it. A parser differential is a waypoint to cache poison, auth bypass or credential capture. A dangling record is a waypoint to cookie scope, OAuth redirect or CSP, not a report on its own.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/hunt-cache-deception/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF
Cache key confusion -> `hunt-cache-poison`; PII -> `info-disclosure`; report -> `report-director`.
## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

## AGGRESSION ENRICHMENT (path confusion)
- **Tricks:** static suffix (`.css`,`.js`,`.jpg`), encoded slash `%2f`,`%2e%2e`, path params `;.css`, double extension, trailing dot/space, case, `%00`.
- **Rule discovery:** which paths are cached (headers `x-cache`,`cf-cache-status`,`age`), size threshold.
- **Confirm:** fetch authed as attacker, then unauth and read victim-specific data; compare a control non-deceptive path.
| Gate | Signal | Action |
|---|---|---|
| authed body cached under static path | deception | prove unauth read |
| some suffixes only | map cache rules | record matrix |
| CDN normalizes trick | try encoded/semicolon variants | keep |

## RECURSIVE HUB LOOP
Each trick -> row -> `aiyzen-hub feed`; re-read leads before the next suffix. Escalate to data class reached (PII/money) and chain to `hunt-idor`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
