---
name: expansion-loop
description: "Campaign orchestrator that forbids surface-level testing: breadth (every host) x depth (L0-L5) frontier state machine with per-host test matrix, mandatory vertical (anon->user->admin) and horizontal (user A->user B, tenant A->tenant B) passes, numeric stop gates, and forced pivots when a run finds nothing. Use to drive a whole engagement, resume a stalled hunt, or prove coverage before reporting. 中文触发词：递归测试、深度测试、横向纵向、覆盖率、不停止、漏洞链"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# expansion-loop (no surface-level hunting)

## MISSION
Keep the harness expanding until the state file says the space is exhausted — not until a tool's default depth ran out. Breadth and depth are both mandatory; "main site only" is a protocol violation.

## THE LOOP (state machine)
```
frontier := [(apex, L0)]
while frontier not empty:
    node = pop(frontier)          # FIFO for breadth, LIFO for depth
    children = run_matrix(node)
    frontier += children not seen
    record(node, children) in state/loop.jsonl
    if round_added/total < 0.01 for 3 rounds: break
```
Resume with `tail -1 state/loop.jsonl`; never restart from zero.

## DEPTH CONTRACT (both axes enforced)
**Vertical (same object, rising privilege):**
`anon -> self-registered user -> second user -> admin/tenant-owner -> cross-tenant`
Every endpoint that returns 200/30x must be replayed in all reachable states. An endpoint tested only anonymously is **untested**.

**Horizontal (same privilege, different identity):**
`user A token -> user B token`, `tenant A id -> tenant B id`, `session A cookie -> session B cookie`.
IDOR/authorization bugs live only here; skipping this pass is why hunts return "nothing".

**Levels:** L0 apex → L1 host → L2 path family → L3 endpoint → L4 param/role → L5 second-order (stored→rendered, upload→parsed, webhook→fetched, invite→accepted).

## PER-HOST MATRIX (12 cells, all must be marked)
| Cell | Test | Evidence required |
|---|---|---|
| auth | login bypass, default creds, SSO path | session that should not exist |
| session | fixation, logout invalidation, JWT claims | reused token after logout |
| idor | id substitution across objects | other user's data returned |
| injection | SQLi/NoSQL/SSTI/CRLF/XXE on every param | error diff or OOB callback |
| ssrf | URL params, webhooks, PDF/image import | internal fetch / metadata |
| upload | extension/mime/path, SVG/XXE | executed or served as HTML |
| logic | price, quantity, state machine, race | money/state change |
| disclosure | .git, maps, backups, debug, buckets | real data, not placeholders |
| headers | CORS creds, cache key, host header | cross-origin read / cached poison |
| websocket | Origin check, per-message auth | message acted on without auth |
| mobile/api | old versions, hidden params | version-specific behavior |
| business | tenant isolation, invite flows | cross-tenant artifact |

A cell is `pass`, `fail`, or `n/a` **with a written reason**. Untested cells block reporting.

## STOP GATES (all required)
1. `state/gaps.tsv` empty (every host has all 12 cells marked).
2. Three consecutive loop rounds add <1% new nodes.
3. Every P1/P2 candidate either proven or documented as a dead end **with the exact request that killed it**.
4. If zero P1/P2 after full matrix: run the **forced pivots** below before writing "nothing found".

## FORCED PIVOTS (when the matrix returns nothing)
1. **Second-order:** stored value rendered in admin panel/PDF/email; uploaded file parsed by a worker; webhook fired later.
2. **Version drift:** `/v1` vs `/v2` on the same object; mobile endpoints from `js-endpoint-mining` APK pass.
3. **Identity switch:** same request with `X-Forwarded-For`, `X-Original-URL`, `X-Rewrite-URL`, alternate `Host`.
4. **Chain a low:** open redirect + OAuth `redirect_uri`; self-XSS + CSRF; info leak + IDOR id from leak.
5. **Race:** parallel identical requests on redeem/transfer/invite.
6. **Support-channel identity:** ticket/helpdesk impersonation (see `identity-impersonation`).

## STATE FILES
```bash
O=~/recon/target.tld; mkdir -p $O/state
# node record: level, host, family, endpoint, param, state, result
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" L3 api.target.tld /api/v2/users id anon 200 >> $O/state/loop.jsonl
# gap ledger
printf '%s\t%s\t%s\n' api.target.tld idor pending >> $O/state/gaps.tsv
# round counter
echo "$(wc -l < $O/state/loop.jsonl) $(date +%s)" >> $O/state/rounds.tsv
```

## IRON RULES
1. **A host is done only when its 12 cells are marked.** Not when the crawler stopped.
2. **Never test only the apex.** Iterate `hosts.txt`; if a host is excluded, the reason is in `excluded.tsv`.
3. **Every 200 is a lead.** Replay in all identities before dropping it.
4. **Findings chain.** A P3 (info leak) + P3 (IDOR) is a P1; do not report them separately and stop.
5. **No "could be".** A cell fails only with a request/response pair.

## PITFALLS
- Loop explosion: cap frontier size (e.g. 20k nodes) and store children in SQLite/JSONL, not memory.
- Re-testing the same URL because `uro` was skipped — always normalize first (`url-normalization`).
- Counting `200` from catch-all routers as endpoints — require body/content-type diff.
- Forgetting the second user: create two accounts before the matrix, or half the cells can never be marked.

## OUTPUT
```
$O/state/loop.jsonl   every node, level, identity, result
$O/state/gaps.tsv     unmarked cells (must be empty to report)
$O/state/rounds.tsv   growth per round
$O/findings/          one file per proven finding: request, response, impact
```
