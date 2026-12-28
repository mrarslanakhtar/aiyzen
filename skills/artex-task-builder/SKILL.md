---
name: artex-task-builder
part: triager-audit
description: "Build a fully-seeded ARTEX task for any campaign or project (name, verifiable goal, strong 'Prove ...' goals, scope, assets, transferred evidence, checkpoint) through the real ARTEX API, then unblock it. Generic across projects: every campaign-specific value is an argument or placeholder. Encodes the exact steps and the pitfalls hit in practice (root-owned task dir, bearer token, goal style, leads-vs-assets coverage, thin host lists, OOS/pause blockers, container-root files, absolute symlinks, shell JSON limits). Use whenever work must be handed to ARTEX for testing."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# artex-task-builder: hand any project to ARTEX, fully seeded

## MISSION

Create one ARTEX task that an autonomous tester can start immediately for **any** project: the project's evidence sits inside the task folder, the goal is verifiable, the goal list is strong, scope and assets are registered so coverage measures the real surface, and nothing is blocked by stale exclusion or pause files.

The deliverable is a task id that answers `GET /api/tasks/<id>`, `/goals`, `/scope` and `/coverage` with real data, plus a `CHECKPOINT.json` so later data can be diffed.

Nothing in this skill is specific to one project: substitute `<PROJECT>`, `<CAMPAIGN>`, `<ARTEX_ROOT>`, `<TASK_ID>`.

## WHEN TO USE

- The operator says "give this to ARTEX", "make a task", "hand this to testing".
- Recon evidence must move to active testing.
- An existing ARTEX task needs its goals, scope or assets repaired.

## FEEDERS

| Feeder | What it supplies |
|---|---|
| `cross-company-impact-matrix` | ranked group pain, cross-kill edges and the goal handoff lines per company |
| `total-kill` | terminal-asset candidates, so the strongest goals are written first |
| `escalation-on-landing` | open ladders and named gates, so goals are not blocked on a premise already tried |
| `scope-policy` plus the policy reading note | explicit, catch-all and third-party class per surface |
| `host-coverage`, `asset-harvest`, `recon-ledger` | the real host and route inventory, the source of every surface named in a goal |
| `lead_categorizer` output | per-category urgent leads with host and route |
| `report-director` | which findings already have a report and which need a test goal |

Output feeds: the ARTEX planner (goals), `escalation-on-landing` (goal-shaped premises), and `obsidian-memory` (goal nodes in the vault).

## INPUTS

- `<CAMPAIGN>`: the project/campaign directory with state, notes, scope and evidence.
- ARTEX running: `ARTEX_ROOT` (default `~/ARTEX`), `ARTEX_URL` (default `http://127.0.0.1:8787`), token file (`~/.artex/token`).
- The operator's directive: what is in scope and how aggressive to be.
- Prior audit reports for context.

## IRON RULES

1. **API, not guesses.** Create tasks, goals, scope and assets through the running ARTEX API. Never hand-write rows into postgres when an endpoint exists.
2. **Copy, do not move.** The master campaign stays live; ARTEX gets a snapshot. Never delete master data.
3. **Archive blockers, never delete.** Excluded-scope files, pause markers and old scope rules go to `_archive/` with the reason recorded.
4. **Leads are not assets.** Coverage counts registered assets, not a leads file. If only a small slice is registered, the library is thin: register the real inventory.
5. **Strong goals only.** "Prove <failure> on <surface> with exact request/response, control and owner skill" is a goal. "Sample the next N items" is bookkeeping: delete it.
6. **Checkpoint the transfer.** Counts and sha256 per key file, so new data is diffable later.
7. **One task, one project.** The task folder contains only that project's evidence; no cross-project state.
8. **No secrets.** API keys, tokens and credentials never enter the task folder or git.

## DEPTH CONTRACT

### Stage 0: preflight

```bash
ARTEX_ROOT=${ARTEX_ROOT:-$HOME/ARTEX}
TOK=$(cat ~/.artex/token)
curl -s -H "Authorization: Bearer $TOK" "${ARTEX_URL:-http://127.0.0.1:8787}/api/tasks" | head -c 300   # 401 = token problem
docker ps --format '{{.Names}} {{.Status}}' | grep -i artex                                      # server + postgres up
ls -ld "$ARTEX_ROOT/data/tasks"                                                                  # permissions, see P1
```

### Stage 1: task folder (permissions first)

```bash
ID=${ID:?set the ARTEX task id}; PROJECT=${PROJECT:?set the project name}
BASE=${ARTEX_ROOT:-$HOME/ARTEX}/data/tasks
sudo mkdir -p "$BASE/$ID"
sudo chown "$(id -un):$(id -gn)" "$BASE/$ID"
mkdir -p "$BASE/$ID/$PROJECT"
rsync -a "$CAMPAIGN/" "$BASE/$ID/$PROJECT/"     # snapshot; master untouched
```

Then write in the task root: `CONTEXT.md` (what it is, layout, where to start, rules, known false positives), `GOALS.md` + `GOALS.json`, `CHECKPOINT.json` (per-file `bytes`, `sha256`, `rows` for jsonl), `TRANSFER_MANIFEST.md`, and `UNBLOCKED.md` if blockers were cleared.

### Stage 2: create the task

```bash
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d "{\"name\":\"$PROJECT - SECURITY RESEARCH\",\"description\":\"Read /app/data/tasks/$ID/CONTEXT.md first\",\"goal\":\"Hunt and prove P1/Critical issues across the in-scope estate with evidence.\"}" \
  "${ARTEX_URL:-http://127.0.0.1:8787}/api/tasks"
```

- `id` is auto-increment and `exploration_id == id`; the folder id must match the task id.
- The goal passes `goalGateCheck`: state the testing intent and the success condition explicitly.
- Fields: `name`, `description`, `goal`, optional `llm_profile_id(s)`, `timeout_seconds`, `coverage_enabled`, `target_gate`, `seed_first_intent`.

### Stage 3: goals (the real work list)

```bash
API=${ARTEX_URL:-http://127.0.0.1:8787}
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/goals"
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d "{\"text\":\"Prove ...\",\"vulnclass\":\"hunt-idor\"}" "$API/api/tasks/${ID}/goals"
curl -s -X DELETE -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/goals/${GID}"
```

- Adding or editing a goal notifies the planner and revives the task.
- Read a mature task first (`GET /api/tasks/<other>/goals`) for the house style.
- Delete weak goals you added; keep the operator's original ones.

### Stage 4: scope (the filter)

```bash
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d '{"kind":"root_domain","value":"example.com","reason":"scope contract"}' "$API/api/tasks/${ID}/scope"
```

- Kinds: `company`, `root_domain`, `subdomain`, `ip`, `cidr`, `icp`, `keyword`.
- One call per entry; a unique index dedupes.
- Register every root family and the top hosts; a thin scope makes the tester re-derive.

### Stage 5: assets (the coverage denominator)

```bash
python3 - "$ID" > /tmp/assets.json <<'JSON'
import json, sys
n = int(sys.argv[1])
print(json.dumps({"task_id": n, "assets": [
    {"type": "root_domain", "domain": "example.com"},
    {"type": "subdomain", "domain": "www.example.com"}]}))
JSON
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d @/tmp/assets.json "$API/api/assets"
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/coverage"
```

- Types include `root_domain`, `subdomain`, `service` (http: `url`, `technologies`, `status_code`; other: `port`, `service_name`), `endpoint` (`method`, `params`), `app`, `ip`.
- Send in batches (1,500 works). Coverage percent DROPS when you register the real surface: that is honest, not a regression.

### Stage 6: unblock and go aggressive

- Move excluded-scope files and pause markers to `_archive/` (never delete).
- Scope contract: clear `excluded_classes`, archive `rules`, keep one operator-directive rule.
- Replace a thin host list with the full multi-root inventory (back it up first).
- Write `UNBLOCKED.md` and mention it in `CONTEXT.md`.

### Stage 7: verify

```bash
API=${ARTEX_URL:-http://127.0.0.1:8787}
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}"        | head -c 300
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/goals"  | head -c 300
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/scope"  | head -c 200
curl -s -H "Authorization: Bearer $TOK" "$API/api/tasks/${ID}/coverage"
```

Record: task id, goals count, scope rows, assets, coverage tested/denominator, checkpoint sha256.

## GOAL WRITING (the standard)

A goal is a final, verifiable deliverable, not a to-do note. One goal = one provable outcome.

### GOAL LINT (hard, run before and after seeding)

Every goal must pass all six checks. `scripts/lint_goals.py --task <id>` enforces them and exits non-zero on any violation.

1. **Verb-led**: starts with Prove, Deliver, Triage, Chain, Close, Rebuild, Inventory, Map, Rank, Drive, Build, Normalize, Enumerate, Trace, Replay, Break, Extract, Test. Reward-anchor goals may be prefixed with the exact marker `[URGENT] ` (see URGENT FOCUS below); the verb follows the marker.
2. **Concrete surface**: the text contains a real route, path, parameter, file or port from a lead row (`/api/...`, `?p=`, `.json`, `.apk`, `.ipa`, `/mcp`, `:port`, `wss://host/path`). A host name alone fails this check.
3. **One outcome**: no alternatives ("authz, replay or attestation", "unsigned or replayable", "mass assignment, verb tampering or BOLA"). Pick the single strongest test.
4. **Control**: the text names a benign or owner control ("with a control", "owner control", "without the attacker capability", "benign control").
5. **Oracle**: the text states `success = <observable evidence>` (200 vs 403 with data, differential body, OOB callback, state change).
6. **Skill marker**: `vulnclass` is present and exists in the skill catalogue (`arsenal-skills/skills`, `~/.config/opencode/skills`, `huntai/.claude/skills`). For `[URGENT]` goals, `vulnclass` is the primary owner skill and the text also names additional owner skills (`Owner skills: <primary> (primary), <skill2>, <skill3>`).

### DOCTRINE SUFFIX (hard, every goal)

Every goal text ends with this exact sentence:

> In the end only High/Critical is acceptable for the operator: a Medium/Low result is escalated or parked with a named hard gate and a reopen condition.

- The lint runs on the final text (suffix included): a goal without the suffix is incomplete, not merely weaker.
- A settled goal (state `met`) is immutable through the API: `PATCH` answers 409 "only an open goal can be edited". Rewrite before it settles, never fight the sign-off.
- The generator that seeds goals must add the suffix itself (do not rely on the author remembering it).
- If a goal cannot reach High/Critical, its text names the hard gate and the reopen condition - the suffix already demands both.

### URGENT FOCUS: reward anchors from the program policy PDF (hard, every task build)

Whenever a task's goals are built, the FIRST goals come from the program's own reward anchors/categories, read from the exact verbatim policy copy in `uploads/program_policy/` (the original PDF/text, never a summary):

**IN-SCOPE ASSET = REWARD ANCHOR.** The policy may never literally use the words "reward anchor" - never conclude "there are no reward anchors". A reward anchor is:
- every asset, host, URL, app, API or product in the policy's in-scope / eligible-asset list;
- every security mechanism, feature or surface the policy names directly (e.g. client-side crypto, ZK, federation, E2EE);
- every impact category in the policy's payout scale and severity ratings (highest paying band first).
- **Ownership catch-all:** policies often end the in-scope list with a row such as "any host verified to be owned and maintained by the target" (or "all assets owned by the company"). Every asset verified to be owned, operated or maintained by the target is an anchor with the same priority; cite the ownership evidence (DNS, TLS cert, WHOIS/RDAP, redirect chain, app publisher, parent/subsidiary/acquired relationship).
- **Exclusions apply exactly as written:** a third-party-hosted property excluded unless it leads to a main-website vulnerability is chain-only, never a standalone anchor; state the main-site consequence instead.

1. Read the policy's payout scale / severity ratings (impact categories, the top-band and next-band examples). **Look specifically at the policy's highest-paying examples** - policies often describe them by name (for example "XSS which bypasses CSP", arbitrary code execution, auth bypass, arbitrary database queries, sensitive data access). Every such highest-paying example gets its own DEDICATED, FOCUSED `[URGENT]` goal on the named surface - never fold it into a general goal. Then list every anchor the program actually pays for, ranked highest payout band first (the policy's top-severity examples first, then the next band).
1b. **BOTTOM LINE: every in-scope asset is tested first, urgently.** The whole point of `[URGENT]` is that every in-scope asset and every reward premise the policy names is tested FIRST - before any indirect/affiliate work, and long before any anchor goal is allowed to close.
2. Launch one DEDICATED goal per anchor, with the literal marker `[URGENT]` as the first word of the goal text:

   `[URGENT] Prove <anchor outcome> on <named surface> with <exact test>, a <benign control>; success = <evidenced outcome>. <DOCTRINE SUFFIX>`

3. The marker is exact: `[URGENT] ` - square brackets, capital letters, followed by the verb. The planner reads the goal list; this marker is how it is told to pick these goals first.
4. One anchor = one goal. Never bundle two anchors in one goal, and never skip an anchor because the surface looks hard: when it cannot be proven now, the goal text names the hard gate and the reopen condition (the doctrine suffix already demands both).
4b. **Name MULTIPLE owner skills, not one.** The `vulnclass` field is only the PRIMARY skill; the goal text must also name 2-4 additional owner skills so the planner can switch skill per premise: `Owner skills: <primary> (primary), <skill2>, <skill3>, <skill4>`. A goal with a single skill and a single test is too narrow - the planner has no room to adjust and the goal dies after one negative.
5. **Broad anchor goals, slow to close - a `[URGENT]` goal must never close quickly as a closed-negative.** Write a reward-anchor goal as an UMBRELLA over the WHOLE anchor - every asset, endpoint, parameter, identity, method, state, timing, encoding and host/asset variant the policy names - not one request. Include this breadth line in the goal text: "Broad anchor scope: umbrella goal over the whole anchor - test every asset, endpoint, parameter, identity, method, state, timing, encoding and host/asset variant the policy names; this named test is only the first premise and one negative result never closes the goal." One negative result on one premise NEVER closes an anchor goal: mutate the premise (actor, tenant, parameter, method, endpoint, state, timing, encoding, host/asset) and test again. Every named asset and every premise gets its own attempt before the goal is parked; park it only after at least two distinct-premise loops, a named hard gate, a gate owner and a reopen condition. A closed-negative on a single premise is a defect, not a result.
6. **Non-anchor findings pivot to anchors, never dropped.** Turn each non-anchor finding into a path to a reward anchor through shared infrastructure/identity (origin IP/ASN/hosting, Cloudflare/DNS/certificates, IdP/SSO/OAuth/JWT secret, codebase/API/CI-CD, DB/storage, parent/subsidiary/acquired/partner relationship, any credential/token/session leaked on one asset replayed against an anchor). Record every pivot attempt with link, test, observed result and gate.
7. After the `[URGENT]` anchors, add the remaining goals (per-class tests, coverage, deliverables, chains) in normal form.
8. `lint_goals.py` accepts the `[URGENT] ` prefix before the verb. A task whose reward anchors do not each have a `[URGENT]` goal is an incomplete task build.

Example `[URGENT]` goal shape (note the multiple skills and the breadth line):

`[URGENT] Prove <anchor> returns private account data without a valid token: <exact primary test>; control = <benign control>; success = <evidenced outcome>. Reward anchor: Critical (<policy category>), $A-$B.`
`Broad anchor scope: umbrella goal over the whole anchor - test every asset, endpoint, parameter, identity, method, state, timing, encoding and host/asset variant the policy names; this named test is only the first premise and one negative result never closes the goal. Owner skills: <primary> (primary), <skill2>, <skill3>, <skill4>.`
`In the end only High/Critical is acceptable for the operator: a Medium/Low result is escalated or parked with a named hard gate and a reopen condition.`

**Global prompt enforcement (all agents, all tasks).** The `[URGENT] ` marker is only text until the agents' prompts carry the rule (ARTEX code has no special `[URGENT]` handler). Append the reward-anchor doctrine block (marker `ARTEX-REWARD-ANCHOR-DOCTRINE-V1`, including the ownership catch-all paragraph `ARTEX-REWARD-ANCHOR-OWNERSHIP-CATCHALL-V1`) to ALL enabled agent prompts through the ARTEX API:

```bash
TOK=$(cat ~/.artex/token 2>/dev/null || cat ~/.config/artex/token)
curl -s -H "Authorization: Bearer $TOK" http://localhost:8787/api/agents                 # 13 agents
curl -s -H "Authorization: Bearer $TOK" http://localhost:8787/api/agents/planner/prompts # backup versions first
curl -s -X PUT -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d '{"template":"<old + block>","note":"ARTEX-REWARD-ANCHOR-DOCTRINE-V1"}' \
  http://localhost:8787/api/agents/planner/prompt
```

- The block must be idempotent: skip an agent whose current prompt already contains the marker.
- Templates are Go `text/template` with a variable allowlist: any `{{...}}` in the block fails the PUT with 400.
- Backup every current prompt to disk (version, sha256, text) before editing; record the new version numbers.
- The prompts are GLOBAL (one `agents` table serves every task on the ARTEX install).
- Install a guard (cron, e.g. every 30 min) that checks both markers on every enabled agent prompt and re-appends when missing: a concurrent UI save based on an older version silently drops the appended block.
- Keep the same block at `/app/skill-sync/ARTEX_REWARD_ANCHOR_DOCTRINE.md` with a pointer in `/app/skill-sync/ARTEX_DOCTRINE.md` (host source `$ARTEX_ROOT/skill-sync/`).

**Keep the task context files live (all agents, all tasks).** CONTEXT.md and GOALS.md go stale immediately after task creation (they describe the transfer snapshot). Install a host-side refresh (cron every 5 min) that regenerates, read-only from the task DB:
- a `<!-- LIVE-STATE:BEGIN -->` ... `<!-- LIVE-STATE:END -->` block at the top of CONTEXT.md: findings total + latest id, severity/status counts, goals total/met/open, `[URGENT]` total/met/open + open ids, open/running intents, report file count, latest planner round summary;
- GOALS.md from the live goal list (all goals, `[URGENT]` first, met marked `[x]`), keeping the original transfer snapshot once as `GOALS.md.transfer-snapshot`.
Append a prompt block (`ARTEX-CONTEXT-LIVE-V1`) to all enabled agents telling them: read the LIVE STATE block first every round, never edit it, never treat the transfer snapshot as the goal list, and always trust the DB/API for current state. Reference implementation: `refresh_context.py` (campaign admin), cron `*/5 * * * * python3 refresh_context.py --all` (refreshes every active unpaused task with a CONTEXT.md, each with its own task_id-scoped queries and its own task dir - no cross-task mixing; paused tasks are left untouched), guard re-adds the marker if a UI save drops it.

Banned shapes, all seen in practice:

- `Close or escalate every urgent <class> lead (urgency>=60): each needs a verdict row.` (bookkeeping)
- `Triage the 146k other leads: deliver a ranked table ...` (bookkeeping without an evidenced outcome)
- `Rebuild the coverage ledger honestly: ...` (bookkeeping unless it states a recomputed count and a zero-gap success)
- `Prove XSS on host: the payload executes; success = execution.` (host-only, no route, no control)
- `Prove A, B or C on host ...` (multi-outcome)

Ledger and coverage work is allowed only in Deliver shape with an evidenced outcome, for example: `Deliver the disposition ledger for the in-scope estate: every host carries a disposition row with the test list that proves the call, and the open count recomputed from the file; success = zero hosts without a disposition and the recomputed count matches the ledger.`

### DEPTH CONTRACT (measured)

A detailed goal, not a one-liner. Measured against a mature task (71 goals, average 380 characters, median 330) and a task repaired to that bar (123 goals, average 383, median 370, zero under 200 characters):

- Target length 250 to 450 characters per goal for ordinary goals; `[URGENT]` reward-anchor goals are longer (typically 700-1,100 characters) because they carry the breadth line and the owner-skill list.
- Name the surface with its route, parameter, operation or app artifact.
- Name the exact test: identity, method, payload or sequence.
- Name the oracle precisely: status pair, differential body, schema change, OOB callback, state change.
- Name at least one benign control and what it isolates.
- One outcome per goal; depth comes from precision, not from bundling alternatives.
- For `[URGENT]` goals: name 2-4 owner skills (`Owner skills: <primary> (primary), <skill2>, <skill3>`) and add the broad anchor scope line (umbrella over the whole anchor; one negative premise never closes it).

Exemplar (mature task):

`Prove a hand-picked query-layer injection in DataHub/BI Export asynchronous alias generation or in a structural JSONB/HQL-JPQL/Lucene parameter on DataHub public API, /ui report-grid RPCs or CCC/DAM search, with exact request-response, a benign control and a parser/result oracle (400-vs-500, changed schema, or boolean divergence).`

Exemplar (repaired task):

`Prove path traversal on the blog.kraken.com static route: request the post asset with an encoded traversal in the slug (/post/7450/..%2f..%2f..%2fetc%2fpasswd and a double-encoded variant) and read the response body; success = file content or an out-of-root path echoed in the body, with a benign control = the same request with the traversal stripped returning the normal post page (404 or 200 post HTML).`

Reject a goal under 200 characters unless it is a single-object claim that cannot be longer (for example one takeover host with a marker and an owner control), and rewrite anything that reads like a to-do item.

### Updating a goal in place (API)

```
PATCH /api/tasks/<id>/goals/<gid>   {"text": "<new text>", "vulnclass": "<skill>"}
```

- PATCH requires the FULL body: `text` plus `vulnclass`. Sending only `vulnclass` returns 400. `PUT` returns 405.
- `DELETE /api/tasks/<id>/goals/<gid>` returns 200; ids are strings in GET responses.
- After any delete or rewrite, re-fetch the list and re-run the lint; never trust the pre-edit count.

### Formula

`Prove <specific failure> on <named surface> with <exact test>, a <benign control>, and the owner skill; success = <evidenced outcome>.`

Rules:
1. Name the surface (host, route, app, file), the test (payload/identity/method), the oracle (what response proves it: 200 vs 403 with data, differential body, OOB callback, state change), and the control (the same request without the attacker capability).
2. One outcome per goal. Never "test X and Y and review Z".
3. Verifiable by a machine or a reader: evidence paths, request/response, counts.
4. Tie it to the doctrine: escalate to Critical/P1, or park with a named hard gate and a reopen condition.
5. 30-60 strong goals beat 130 mixed ones. Group them: one overall P1 goal, per-class "Prove ..." goals, coverage/deliverable goals, chain goals.
6. Read a mature task first and copy its voice.

Good: `Prove cross-account read on /api/orders/{id}: user B fetches A's order; success = foreign object body plus a no-auth control; owner hunt-idor.`
Good: `Deliver a coverage table mapping every attempted surface, each with the tests run against it, so no surface is called clean without proof.`
Bad: `sample the next 200 untested leads and give each a verdict row` (no proof, no surface, no oracle).
Bad: `review the hub and improve it` (unverifiable).
Bad: `test idor, auth and sqli` (three outcomes, no evidence spec).

## GOALS TEMPLATE

Every goal record (keep in `GOALS.json`; send only `text`+`vulnclass` to ARTEX):

```json
{
  "id": "G001",
  "family": "auth | idor | sqli | ssrf | api | cloud | secrets | ai | mobile | injection | file | xss | takeover | supply-chain | data | coverage | chain | p1",
  "text": "Prove <specific failure> on <named surface> with <exact test>, a <benign control>; success = <evidenced outcome>.",
  "vulnclass": "<owner skill>",
  "surface": "<host/route/app/file>",
  "oracle": "<what response proves it: 200-vs-403 with data | differential body | OOB callback | state change>",
  "control": "<same request without the attacker capability>",
  "evidence_required": ["request", "response", "reproduction", "owner_control"],
  "gate": "<named hard gate if it cannot be proven now, plus reopen condition>",
  "state": "open"
}
```

Rules for filling it:
1. `text` must be readable alone (it is what ARTEX stores).
2. `surface` from real data (a host, route, app or file actually on disk), never invented.
3. `oracle` must be observable; "looks suspicious" is not an oracle.
4. `control` is mandatory: no finding without it.
5. `gate` is mandatory when blocked; never leave a goal silently stuck.
6. Family coverage: at least one goal per family that the project can support, and never two goals with the same text.
7. Reward-anchor goals (one per anchor: every in-scope asset from the policy's in-scope list, including the ownership catch-all, plus every mechanism and payout band) start with the exact marker `[URGENT] ` in `text`; the planner picks them first. Write them BROAD (the whole anchor - every asset/premise the policy names), name 2-4 owner skills in the text, never one request, so one negative premise does not close them. See URGENT FOCUS above.

Lint before adding:
- starts with a verb (Prove/Deliver/Triage/Close/Rebuild/Chain)?
- one outcome only?
- names surface + test + oracle + control?
- owner skill exists in the catalogue?
- verifiable from evidence paths?
- not a duplicate (exact text or same surface+class)?
- derived from the LIVE goal list (re-fetch after every delete; never assume a deleted goal still exists)?

## WHAT TO TRANSFER (only what ARTEX consumes)

Do not copy the whole campaign directory. Copy the evidence ARTEX reads; archive the rest.

Consumed (typical): the full host list, live/ports, scope contract, leads and per-lead category/direction, deduped multi-model leads plus the duplicate audit, findings and escalation ledger/queue, takeover list, asset graph, API specs/routes, app inventory, the per-run `report.md`/`report.json`/`results.jsonl` (not `raw/`), the knowledge DBs, the notes/vault, scope evidence and the memory/briefs.

Not consumed (archive to `_archive_not_consumed/`, never delete): raw downloads, JS/URL corpora, deobfuscated trees, disclosure bodies, binary/app artifacts, historical dumps, every `tests/*/raw/`.

Reading rules: no absolute symlinks (materialize them as real files); plain host list (one host per line, strip `[..]` annotations and ports); one JSON object per line in `.jsonl`; no duplicated trees; assets live in the DB (`/api/assets`), not in the leads file.

## PROBLEMS HIT IN PRACTICE AND THEIR FIXES

| # | Problem (evidence) | Fix |
|---|---|---|
| P1 | `mkdir <ARTEX_ROOT>/data/tasks/<id>` -> Permission denied (dir is `root:root 755`) | `sudo mkdir` + `sudo chown $USER` for the task dir only |
| P2 | `GET /api/tasks` without auth -> 401 | always send `Authorization: Bearer $(cat ~/.artex/token)` |
| P3 | Free-text goal produced only 2 goals | add the work list explicitly via `/goals` |
| P4 | Weak goals ("sample next N leads") added no proof value | delete; write "Prove ..." goals with control and success criterion |
| P5 | Coverage showed 92 assets against 186k leads | leads != assets; bulk-register the in-scope inventory via `/api/assets` |
| P6 | Host list had 16,550 hosts but only 3 roots | rebuild from the whole corpus and replace (backup) |
| P7 | Scope rules denied dev/uat while the operator said all-in-scope | prepend the operator directive, archive old rules, note precedence |
| P8 | Excluded-scope file / pause marker kept testing conservative | archive under `_archive/` and say so in `UNBLOCKED.md` |
| P9 | Container-created files are root-owned, not editable | do not fight them; `CONTEXT.md` is the entry point |
| P10 | `grep -r` over the data dir -> permission-denied noise, huge output | search source dirs only |
| P11 | Long inline heredoc with nested quotes broke the shell tool JSON | write the script to a file and run it |
| P12 | `git rev-parse` in a tar-copied install root -> no VERSION | stamp from the source checkout before copying |
| P13 | A deploy sync overwrote a deploy-only fix (live is the source) | fix the live file first, then sync |
| P14 | A concurrent session reverted uncommitted edits | commit immediately after editing |
| P15 | Batched subagent calls serialized as text and never launched (harness) | launch one subagent per message and confirm the session id |
| P19 | Goal PATCH sent with only `vulnclass` -> 400; `PUT` -> 405 | PATCH requires the full body (`text` + `vulnclass`); ids are strings in GET |
| P20 | Bookkeeping goals slipped in ("Close or escalate every urgent X lead", "Triage the N leads") and sat in the list looking like work | run `scripts/lint_goals.py --task <id>` before and after seeding; rewrite in Deliver shape with an evidenced outcome |
| P21 | Host-only goals ("Prove XSS on host: success = execution") pass a glance but are untestable | the lint's host-only check requires a concrete route/path/param from a real lead row |
| P22 | One goal bundling three tests ("authz, replay or attestation") produces no verdict | one outcome per goal; the lint flags alternatives without a control |
| P23 | A goal set passed the lint but read as one-liners, well below a mature task's depth (123 goals averaging 120 characters against 380 on the reference task) | apply the DEPTH CONTRACT: 250 to 450 characters, surface with route, exact test, oracle, control; the repaired set reached average 383 and median 370 with zero goals under 200 characters |
| P16 | Whole multi-GB campaign copied; reading budget wasted on raw junk | copy only the consumed set, archive the rest (`TRANSFER_MANIFEST.md`) |
| P17 | Absolute symlinks pointed outside the container -> unreadable | materialize as real files (or relative links inside the task) |
| P18 | Decorated host lists (`host [a] [IP]`) poison ledgers | strip annotations/ports; one plain host per line |

## ATTACK SURFACE = ASSETS (operator rule, hard)

**Every surface is an asset.** ARTEX tests what is registered in `/api/assets`; anything not registered is invisible to the tester no matter how rich the material is. A task with 645 assets against 120k discovered endpoints is a failed transfer, not a thin target.

### The rule

1. **Extract from EVERYTHING, raw included.** Structured state is the floor, not the ceiling: union `urls/*`, specs (`METHOD path`), api-version sweeps, zombie/redirect/JS-mined rows, vault endpoint notes, `results.jsonl`, and every URL-shaped string inside `state/tests/**/raw/*` (bounded per file). One deduplicated set of `host + path`.
2. **Normalize, then dedupe.** `https://host/path` with the path stripped of query and trailing slash; one row per `(host, path)`. Count the result and write it down before registering.
3. **Ownership filter, never silent discard.** Keep hosts that are the target's (`estate.json` domains, `subs_all.txt`, `live.txt`, any subdomain of them). Third-party hosts referenced inside responses (Google, Cloudflare, GitHub, analytics) go to a recorded `third_party_endpoints.txt`, not into the asset library - and never into the bin unseen.
4. **Register in batches of 1,500** (`POST /api/assets {"task_id": N, "assets": [...]}`), services for every live host, IPs, root domains and apps in the same pass. An endpoint with a known method carries it.
5. **Verify the denominator.** Re-fetch `/coverage` and require that it matches the registered inventory (`endpoint + subdomain + service + root_domain + ip`). A denominator smaller than what you sent means silent drops: fix before handing over.
6. **Urgent assets map to goals.** Every asset that is urgent (auth surface, admin plane, token exchange, file sink, money, identity) must appear in at least one goal's `surface`. No urgent asset without a goal.
7. **Top/urgent leads go to `CONTEXT.md`.** A ranked "start here" list (host, route, why, owner skill) so the tester reads the best 20 rows first instead of the 6,940-lead file.
8. **Scope policy goes into the task description** (and `CONTEXT.md` when the API will not accept a description change): in-scope, out-of-scope classes, rate rules, third-party rule, submission rule. The tester must not have to re-derive policy.

### Measured example (example)

| Step | Number |
|---|---:|
| Structured state only | 645 assets |
| Raw evidence scanned (91,828 files) | 120,588 deduplicated host+path |
| After the ownership filter (24 in-scope families) | 24,639 endpoints on 564 hosts |
| Registered denominator | 24,832 |

The 96k drop was third-party references, recorded - not assets of the target.

### Pre-handover checklist

- [ ] endpoint inventory written (`ENDPOINTS.json`) and counted
- [ ] denominator equals the inventory (re-fetched)
- [ ] every live host has a service asset
- [ ] every urgent asset appears in a goal
- [ ] CONTEXT.md has the ranked urgent list
- [ ] policy text in the task description and CONTEXT.md
- [ ] `CHECKPOINT.json` covers the material

## UPLOADS: THE POLICY LIVES IN THE TASK (mandatory)

The tester must never have to guess the policy. Every task carries it inside `/app/data/tasks/<ID>/uploads/program_policy/` (host: `<ARTEX_ROOT>/data/tasks/<ID>/uploads/program_policy/`):

```bash
ID="<task id>"
UP="${ARTEX_ROOT:-$HOME/ARTEX}/data/tasks/$ID/uploads/program_policy"
sudo mkdir -p "$UP" && sudo chown "$(id -un):$(id -gn)" "$UP"
cp "$CAMPAIGN/scope.md"          "$UP/scope.md"           # the human scope
cp "$CAMPAIGN/state/scope.json"  "$UP/scope.json"         # the machine contract
cp "$CAMPAIGN/02_program/"*      "$UP/" 2>/dev/null       # the program brief (txt/pdf)
cp "$CAMPAIGN/00_memory/DECISIONS.md" "$UP/" 2>/dev/null  # the settled operator decisions
# the RAW policy exactly as the operator gave it at kick-off (PDF, HTML, TXT - verbatim)
cp "$CAMPAIGN"/02_program/* "$UP/" 2>/dev/null
cp "$CAMPAIGN"/02_program/raw/* "$UP/" 2>/dev/null
```

Rules:
- Always: `scope.md`, `state/scope.json`, the program brief and `DECISIONS.md` (when present).
- **The raw policy verbatim**: whatever the operator handed over at kick-off (the program page PDF, the policy HTML/text, the engagement letter). Never summarise, never reformat - the tester must read the original words. Keep the original file type and name (`program_brief.pdf` stays a PDF).
- If the raw policy is only a URL, fetch and store it verbatim (`curl -L <url> -o uploads/policy.html`) and note the fetch date.
- Anything else the operator ruled on (exclusions, rate rules, disclosure) goes there too.
- `CONTEXT.md` points to `/app/data/tasks/<ID>/uploads/program_policy/` ("read the policy first").
- Verify from inside the container: `docker exec artex-artex-1 ls -la /app/data/tasks/<ID>/uploads/program_policy/`.
- Keep it in sync: if the scope changes after the task exists, re-copy and say so in `UNBLOCKED.md`.

## AUTOMATIC ENFORCEMENT CHECKLIST (never rely on memory)

Every task build runs these; each line has a command and an expected result.

```bash
API=${ARTEX_URL:-http://127.0.0.1:8787}; ARTEX_ROOT=${ARTEX_ROOT:-$HOME/ARTEX}
TOK=$(cat ~/.artex/token 2>/dev/null || cat ~/.config/artex/token)
ID="<task id>"
```

| # | Check | Command | Expected |
|---|---|---|---|
| 1 | API answers | `curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $TOK" $API/api/tasks` | 200 OK |
| 2 | Task exists | `curl -s -H "Authorization: Bearer $TOK" $API/api/tasks/$ID` | the task JSON |
| 3 | Goals lint | `lint_goals.py --task $ID --url $API --token-file ~/.artex/token` | `violations=0` |
| 4 | Scope + assets registered | `curl -s ... $API/api/tasks/$ID/coverage` | denominator equals the registered inventory |
| 5 | Policy uploaded | `docker exec artex-artex-1 ls /app/data/tasks/$ID/uploads/program_policy/` | scope.md, scope.json, brief, DECISIONS.md |
| 6 | Reports dir writable | `docker exec artex-artex-1 sh -c "mkdir -p /app/data/tasks/$ID/reports && touch /app/data/tasks/$ID/reports/.t && rm /app/data/tasks/$ID/reports/.t"` | no error |
| 7 | Agent tooling | SQL below | every agent `web_search=t`, `interactive_shell=t`, and one `agent_visibility` row for the MCP it needs |
| 8 | Reporter disk-first + template pointer | `select position('/app/data/report-template.md' in template_text) ...` | > 0 |
| 9 | Planner anchor-first | `select position('ANCHOR EXHAUSTION' in template_text) ...` | > 0 |
| 9b | Reward-anchor doctrine in EVERY enabled agent prompt | `docker exec artex-postgres-1 psql -U artex -d artex -t -A -c "select count(*) from agents a join agent_prompts p on p.id=a.current_prompt_id where a.enabled and position('ARTEX-REWARD-ANCHOR-DOCTRINE-V1' in p.template_text)>0 and position('ARTEX-REWARD-ANCHOR-OWNERSHIP-CATCHALL-V1' in p.template_text)>0;"` | equals `select count(*) from agents where enabled;` |
| 9c | `[URGENT] ` goals exist per reward anchor | `curl -s -H "Authorization: Bearer $TOK" $API/api/tasks/$ID/goals` | every reward anchor has a goal whose text starts with `[URGENT] ` |
| 9d | Prompt guard cron installed | `crontab -l | grep ensure_reward_anchor_doctrine` | present (re-appends markers if a UI save/reset drops them) |
| 10 | P1 enforcer armed | `select agent_key, tool_names from agent_triggers;` | `p1enforcer` on `update_finding_report` |
| 11 | Doctor / readiness | `ready.py`, `loop_monitor.py --target <t>` | rc 0 |
| 12 | Checkpoint | `CHECKPOINT.json` with bytes + sha256 | present |

Agent tooling SQL (run in the container DB):

```sql
UPDATE agents SET web_search=true, interactive_shell=true;
INSERT INTO agent_visibility (agent_id, resource_kind, resource_id, mcp_tool_name, enabled)
SELECT a.id, 'mcp', <mcp server id>, '', true FROM agents a ON CONFLICT DO NOTHING;
```

Known platform facts (do not rediscover them):

- The task **description and goal are immutable through the API** (`task_metadata.go`): PATCH accepts name, pinned, plan_quiet_mode, target_gate, turbo. Update the name; if the operator insists on a new description, update the DB row and restart `artex-artex-1`.
- Agent prompts and tool grants are DB-backed: `agents`, `agent_prompts` (versioned; `current_prompt_id`), `agent_triggers`, `tools.agents` (jsonb list of agent keys), `agent_visibility` (MCP per agent). `PUT /api/agents/{key}/prompt` with `{"template","note"}` saves a new version and sets `current_prompt_id`; `POST /api/agents/{key}/prompt/preview` renders it. Prompts are global across tasks.
- Operation constraints: `POST /api/tasks/{id}/constraints` `{"kind":"allow"|"deny","text":"..."}` appends a highest-priority `[Operation constraints ...]` block to the planner system prompt (`constraints_inject_planner` default true; `constraints_inject_worker` default false). They are prompt context only and do not notify the planner.
- `/app/skill-sync` is baked into the image; host source is `$ARTEX_ROOT/skill-sync/`.
- The report template lives at `/app/data/report-template.md` (host `$ARTEX_ROOT/data/report-template.md`), not embedded in the prompt.
- `~/.artex/token` may be absent; the MCP bridge keeps the same token at `~/.config/artex/token`.
- The task directory is root-owned: `sudo mkdir` + `sudo chown $USER` (passwordless sudo on this host).

## GATES

- G1 task row exists and the folder id matches the task id.
- G2 goal list is non-trivial: every goal names a surface, a test and a success condition; no "sample next N" goal remains; every policy highest-paying example has its own dedicated `[URGENT] ` goal and every in-scope asset is covered by an anchor goal.
- G3 scope and assets are registered; `coverage` returns a denominator that includes the real in-scope surface.
- G4 `CONTEXT.md`, `GOALS.md/json`, `CHECKPOINT.json` exist; checkpoint has sha256.
- G5 blockers archived (not deleted) with a recorded reason.
- G6 no secret, API key, or other project's data in the task folder.
- G7 only consumed files in the task tree; bulk archived with a manifest; no absolute symlinks.

## OUTPUT

- `<ARTEX_ROOT>/data/tasks/<ID>/` with the project snapshot, `CONTEXT.md`, `GOALS.md`, `GOALS.json`, `CHECKPOINT.json`, `TRANSFER_MANIFEST.md`, `UNBLOCKED.md` (when relevant), `GOALS_ARTEX_FINAL.md` after goal rewrites.
- One short report to the operator: task id, goals, scope rows, assets, coverage, checkpoint, blockers cleared.
- FINAL PRODUCT after every gate: ONE triager-facing document that is duly vetted and fully verified, sandboxed reproducible, hostile gate/reviews passed, truly human-written (we/our, active, neutral and confident, no hedge words, no AI tells), and self-contained (everything embedded, no internal references, no external dependency, no internal-memo feel).

## ROUTING AND BOUNDARY

Planner output: `state/artex/<task>/transfer.json` (task id, goals, scope, assets, coverage, checkpoint sha).

| route | target |
|---|---|
| corpus too thin or roots missing | `asset-harvest`, `host-coverage` |
| scope conflict | `scope-policy` |
| task needs strong goals | `total-kill`, `escalation-on-landing` |
| goals must follow a group-level priority | `cross-company-impact-matrix` |
| after seeding, start testing | ARTEX task queue, then `report-lifecycle` for results |
| engine defect while building | fix in repo, then `state-log` (record it) and push |

## HANDOFF

Next owner is `report-lifecycle` once ARTEX produces findings, or `scope-policy` if scope is still ambiguous.

## FILING RULE (hard)

- The agent prepares data and drafts. The operator files reports.
- Never submit a report, never send data to a third party, never publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
