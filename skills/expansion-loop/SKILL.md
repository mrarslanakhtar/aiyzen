---
name: expansion-loop
part: triager-audit
description: "Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 21-cell per-host matrix, mandatory vertical (anon-user-admin-tenant) and horizontal (A->B, tenant A->B) passes, priority scoring, forced pivots and re-entry triggers. Growth below 1% mutates the frontier instead of ending the hunt."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# expansion-loop: no surface-level hunting

## MISSION
Keep the campaign expanding until the state file proves exhaustion on both axes, not until a tool's default depth ran out. Breadth and depth are both mandatory; "main site only" is a protocol violation. Thin results are a reason to mutate the frontier, never a reason to close it.

## AGGRESSION DOCTRINE
1. **A host is done only when its cells are marked.** Not when the crawler stopped.
2. **Every 200 is a lead.** Replay it in every identity and on every sibling host before dropping it.
3. **Growth below 1% is a mutation signal.** Change axis, identity, host class or payload family; do not break the loop.
4. **Findings chain.** P3 + P3 can be P1; never report a low alone if it unlocks a higher path.
5. **No "could be".** A cell fails only with a request/response pair.
6. **Depth is cheap compared to a missed Critical.** Spend the budget on the frontier with the highest expected value, not the most comfortable one.
7. **Every discovery re-opens its neighbourhood:** caller, callee, sibling host, alternate role, alternate entry point.

## THE LOOP (state machine)
```text
frontier := priority_queue([(apex, L0, anon)])
seen     := {}
while true:
    if frontier empty:
        frontier := mutate()            # forced pivots, not exit
    node = frontier.pop_highest_score()
    children = run_matrix(node)
    for c in children: if c not in seen: frontier.push(c); seen.add(c)
    record(node, children) in state/loop.jsonl
    if round_added/total < 0.01:
        frontier += mutate()            # axes, identities, hosts, payloads
    if all_axes_saturated() and no_open_high_value_cell():
        break                           # exhaustion is evidence, not a timer
```
Resume with `tail -1 state/loop.jsonl`; never restart from zero.

## DEPTH CONTRACT (both axes enforced)
**Vertical (same object, rising privilege):**
`anon -> self-registered user -> second user -> support/staff -> admin/tenant-owner -> cross-tenant`.

Every endpoint that returns 200/30x is replayed in all reachable states. An endpoint tested only anonymously is **untested**.

**Horizontal (same privilege, different identity):**
`user A token -> user B token`, `tenant A id -> tenant B id`, `session A cookie -> session B cookie`, `org A object -> org B object`.

IDOR and authorization bugs live only here; skipping this pass is why hunts return "nothing".

**Levels:** L0 apex → L1 host → L2 path family → L3 endpoint → L4 param/role → L5 second-order (stored→rendered, upload→parsed, webhook→fetched, invite→accepted) → L6 cross-component (mobile→web, partner→core, admin→tenant).

## PER-HOST MATRIX (21 cells, all must be marked)
| Cell | Test | Evidence required |
|---|---|---|
| auth | login bypass, default creds, SSO path, signup trust | session that should not exist |
| session | fixation, logout invalidation, JWT claims, replay | reused token after logout |
| idor | id substitution across objects, tenants, files | other user's data returned |
| injection | SQLi/NoSQL/SSTI/CRLF/XXE/LDAP on every param | error diff or OOB callback |
| ssrf | URL params, webhooks, PDF/image import, previews | internal fetch / metadata |
| upload | extension/mime/path, SVG/XXE, archive, polyglot | executed or served as HTML |
| logic | price, quantity, state machine, coupons, race | money/state change |
| disclosure | .git, maps, backups, debug, buckets, tickets | real data, not placeholders |
| headers | CORS creds, cache key, host header, method override | cross-origin read / cached poison |
| websocket | Origin check, per-message auth, room join | message acted on without auth |
| mobile/api | old versions, hidden params, mobile-only routes | version-specific behavior |
| business | tenant isolation, invite flows, approvals | cross-tenant artifact |
| graphql | introspection, batching, field authz, aliasing | cross-object data via node() |
| oauth | redirect_uri, state, linking, token audience | code/token accepted by wrong party |
| finance | balance, transfer, refund, rounding, idempotency | value moved or duplicated |
| notify | email/SMS/webhook injection, template, recipient | attacker-controlled delivery |
| parser | PDF/CSV/DOCX/ZIP/image processing | OOB, RCE, or data leak |
| search | autocomplete, filters, sort, pagination | PII or hidden objects |
| admin | privilege boundaries, exports, impersonation | admin action from lower role |
| limits | rate limit, OTP brute, lockout, quota | threshold crossed with proof |
| chain | output of one finding enables another | verified transition, confirmed or inferred label |

A cell is `pass`, `fail`, `n/a` **with a written reason and the request that decided it**. An untested cell blocks reporting; an `n/a` without evidence is untested.

## PRIORITY SCORE (pick the next node by value, not habit)
```text
score = impact_potential(1-5) * reachability(1-5) * identity_delta(1-3) * chain_potential(1-3)
```
- `impact_potential`: money/auth/admin/data > content > cosmetic.
- `reachability`: anon > user > admin-only.
- `identity_delta`: does this node cross a role or tenant boundary?
- `chain_potential`: does success unlock another cell?

Tie-break toward endpoints with parameters, uploads, money, identity, or exports.

## COMPLETION GATES (evidence of exhaustion, not early exits)
1. `state/gaps.tsv` empty: every host has every cell marked.
2. No open cell with `impact_potential >= 4`.
3. Every P1/P2 candidate either proven or documented as a dead end **with the exact request that killed it**.
4. Every chain candidate has been walked one level deeper.
5. Two consecutive mutation rounds produce no new node and no new lead.
6. If all of the above hold, the campaign is exhausted; otherwise keep looping.

## FORCED PIVOTS (run before writing "nothing found")
1. **Second-order:** stored value rendered in admin panel/PDF/email; uploaded file parsed by a worker; webhook fired later.
2. **Version drift:** `/v1` vs `/v2` on the same object; mobile endpoints from the APK pass.
3. **Identity switch:** same request with `X-Forwarded-For`, `X-Original-URL`, `X-Rewrite-URL`, alternate `Host`.
4. **Chain a low:** open redirect + OAuth `redirect_uri`; self-XSS + CSRF; info leak + IDOR id from leak.
5. **Race:** parallel identical requests on redeem/transfer/invite/OTP.
6. **Support-channel identity:** ticket/helpdesk impersonation (`identity-impersonation`).
7. **Method swap:** GET→POST, PUT→PATCH, POST→JSON, form→multipart.
8. **Content-type swap:** `application/json` ↔ `text/plain` ↔ `application/x-www-form-urlencoded`.
9. **Parameter pollution:** duplicate keys, array syntax, nested objects, `__proto__`.
10. **Header tenancy:** tenant/org id in `Host`, `X-Forwarded-Host`, path prefix, cookie, JWT claim.
11. **Export/import:** any CSV/PDF/ZIP feature is an authorization endpoint.
12. **Notification loop:** invite → email → accept → role change; reset → link → session.
13. **Mobile parity:** older app version accepts what web rejects.
14. **Partner path:** integrator/API-key surface usually has weaker checks than the main app.
15. **Error oracle:** malformed input leaks stack, ORM, framework, or internal hostname.

## STATE FILES
```bash
O="$HOME/recon/target.tld"; mkdir -p "$O/state" "$O/findings"
# node record: ts level host family endpoint param identity result score
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" L3 api.target.tld /api/v2/users id anon 200 12 >> "$O/state/loop.jsonl"
# gap ledger
printf '%s\t%s\t%s\t%s\n' api.target.tld idor pending 12 >> "$O/state/gaps.tsv"
# round counter
printf '%s\t%s\n' "$(wc -l < "$O/state/loop.jsonl")" "$(date +%s)" >> "$O/state/rounds.tsv"
# finding stub
printf '%s\t%s\t%s\n' idor api.target.tld "user B object via id" >> "$O/state/candidates.tsv"
```

## RE-ENTRY TRIGGERS (re-open a closed branch)
- New host, new SAN, new port, new vhost.
- New endpoint, parameter, or API version.
- New role, tenant, invite, or partner account.
- New second-order sink (email, PDF, webhook, export).
- Any new finding that shares a root cause with a closed cell.
- A remediation that changes one path but not its siblings.

## IRON RULES
1. Never test only the apex; iterate `hosts.txt`; every exclusion is in `excluded.tsv` with a reason.
2. Two accounts per role before the matrix, or half the cells cannot be marked.
3. `uro` before any replay; duplicate requests produce duplicate "findings".
4. A catch-all 200 is not an endpoint; require body or content-type diff.
5. Every dead end stores the killing request, not a sentence.
6. Every finding links to the node, identity, and request that produced it.

## PITFALLS
- Loop explosion: cap frontier size (20k nodes) and store nodes in SQLite/JSONL, not memory.
- Re-testing the same URL because normalization was skipped.
- Counting a 200 from a catch-all router as an endpoint.
- Forgetting the second user, then marking all IDOR cells `n/a`.
- Treating a rate-limited response as a dead end instead of a throttling lead.
- Letting a single attractive branch consume the budget; compare scores every round.

## OUTPUT
```
$O/state/loop.jsonl       every node, level, identity, score, result
$O/state/gaps.tsv         unmarked cells (must be empty to report)
$O/state/rounds.tsv       growth per round
$O/state/candidates.tsv   proven or likely findings
$O/findings/              one file per proven finding: request, response, impact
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
| engine state | `state/`, `audit/`, `findings/`, coverage ledger | what was actually tested |
| vault | `vault-graph.json`, `vault-gaps.tsv`, `Sessions/` | which claims exist and how they connect |
| database | findings, assets, intents, activity | the authoritative set |
| prior audits | `MISSED.md`, followups | what was already found missing |
| scope | program rules | what counts as a gap |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | not reachable | record negative, next surface |
| B | one works | vary axis |
| C | impact | `escalation-on-landing` -> chain |
| D | no signal | park with bound |

## ROUTING AND BOUNDARY

**This skill owns:** Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 21-cell per-host matrix, mandatory vertical (anon-user-admin-tenant) and horizontal (A->B, tenant A->B) passes,.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |

## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
Candidate → evidence package → falsification → report. Unmarked cells → the owning skill (`url-js-harvest`, `js-endpoint-mining`, `info-disclosure`, `identity-impersonation`, `osint-footprint`). Exhaustion is declared only when the obligations above hold and no re-entry trigger is live.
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
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
