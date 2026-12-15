---
name: artex-task-builder
part: state
description: "Build a fully-seeded ARTEX task for a campaign (name, goal, 100+ strong 'Prove ...' goals, scope, assets, transferred corpus, checkpoint) through the real ARTEX API, and unblock it. Encodes the exact steps and every problem hit in practice (root-owned task dir, bearer token, goal-gate style, leads-vs-assets coverage confusion, thin hosts.txt, OOS/PAUSE blockers, container-root files, shell JSON limits). Use whenever a campaign must be handed to ARTEX for testing."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# artex-task-builder: hand a campaign to ARTEX, fully seeded

## MISSION

Create one ARTEX task that an autonomous tester can start immediately: the campaign corpus is inside its task folder, the goal is verifiable, the goal list is strong, scope and assets are registered so coverage measures the real surface, and nothing is blocked by stale OOS or pause files. The deliverable is a task id that answers `GET /api/tasks/<id>`, `GET /api/tasks/<id>/goals`, `GET /api/tasks/<id>/scope`, `GET /api/tasks/<id>/coverage` with real data, plus a `CHECKPOINT.json` so later data can be diffed.

## WHEN TO USE

- The operator says "give this to ARTEX", "Task N banao", "ARTEX ko data do", or "ARTEX say testing karwao".
- A campaign has recon data and must move to active testing.
- An existing ARTEX task needs goals/scope/assets repaired.

## IRON RULES

1. **API, not guesses.** Create tasks, goals, scope and assets through the running ARTEX API (`http://127.0.0.1:8787`, Bearer `~/.artex/token`). Never hand-write rows into postgres when an endpoint exists.
2. **Copy, do not move.** The master campaign stays live; ARTEX gets a snapshot. Never delete master data.
3. **Archive blockers, never delete.** `OOS.txt`, `PAUSE_TESTING`, old scope rules go to `_archive/` with the reason recorded.
4. **Leads are not assets.** Coverage counts registered assets, not `leads.jsonl`. If only 92 assets exist for 186k leads, the library is a thin slice: register the real inventory.
5. **Strong goals only.** "Prove <failure> on <surface> with exact request/response, control and owner skill" is a goal. "Sample the next N leads" is bookkeeping: delete it.
6. **Checkpoint the transfer.** Counts and sha256 per key file, so new data is diffable later.
7. **One task, one project.** Task folder contains only that campaign; no cross-project state.
8. **No secrets.** API keys, tokens and credentials never enter the task folder or git.

## DEPTH CONTRACT

### Stage 0: preflight

```bash
TOK=$(cat ~/.artex/token)
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks | head -c 300   # 401 = token/auth problem
docker ps --format '{{.Names}} {{.Status}}' | grep -E 'artex'                              # artex + postgres up
ls -ld ~/ARTEX/data/tasks                                                                # root-owned? see P1
```

### Stage 1: task folder (permissions first)

`~/ARTEX/data/tasks` is usually root-owned (the container runs as root), so a normal `mkdir` fails:

```bash
ID=${ID:?set the ARTEX task id}; PROJECT=${PROJECT:?set the campaign name}
sudo mkdir -p "$HOME/ARTEX/data/tasks/$ID"
sudo chown "$(id -un):$(id -gn)" "$HOME/ARTEX/data/tasks/$ID"
mkdir -p "$HOME/ARTEX/data/tasks/$ID/$PROJECT"
rsync -a "$HOME/$PROJECT/" "$HOME/ARTEX/data/tasks/$ID/$PROJECT/"   # snapshot, master untouched
du -sh "$HOME/ARTEX/data/tasks/$ID/$PROJECT"
```

Then write the handoff docs in the task root: `CONTEXT.md` (what it is, layout, where to start, rules, false-positive classes), `GOALS.md` + `GOALS.json`, `CHECKPOINT.json` (per-file `bytes`, `sha256`, `rows` for jsonl), and `UNBLOCKED.md` if blockers were cleared.

### Stage 2: create the task

```bash
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d "{\"name\":\"$PROJECT - SECURITY RESEARCH - BUG HUNTING\",\"description\":\"Read /app/data/tasks/$ID/CONTEXT.md first\",\"goal\":\"Hunt and prove P1/Critical issues across the in-scope estate with evidence.\"}" \
  http://127.0.0.1:8787/api/tasks
```

- `id` is auto-increment and `exploration_id == id`; the folder id must match the task id.
- The goal passes `goalGateCheck`: state the testing intent and the success condition explicitly.
- Fields: `name`, `description`, `goal`, optional `llm_profile_id(s)`, `timeout_seconds`, `coverage_enabled`, `target_gate`, `seed_first_intent`.

### Stage 3: goals (the real work list)

```bash
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/goals
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d "{\"text\":\"Prove ...\",\"vulnclass\":\"hunt-idor\"}" http://127.0.0.1:8787/api/tasks/${ID}/goals
curl -s -X DELETE -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/goals/${GID}
```

- Adding or editing a goal notifies the planner and revives the task.
- Read a mature task first (`GET /api/tasks/8/goals`) for the house style: one sentence, surface named, control named, success criterion named.
- Delete weak goals you added; keep the operator's original ones.

### Stage 4: scope (the filter)

```bash
curl -s -X POST -H "Authorization: Bearer $TOK" -H 'Content-Type: application/json' \
  -d '{"kind":"root_domain","value":"kraken.com","reason":"scope contract"}' http://127.0.0.1:8787/api/tasks/${ID}/scope
```

- Kinds: `company`, `root_domain`, `subdomain`, `ip`, `cidr`, `icp`, `keyword`.
- One call per entry; unique index dedupes.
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
  -d @/tmp/assets.json http://127.0.0.1:8787/api/assets
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/coverage
```

- Types include `root_domain`, `subdomain`, `service` (http: `url`, `technologies`, `status_code`; other: `port`, `service_name`), `endpoint` (`method`, `params`), `app`, `ip`.
- Send in batches (1,500 works). Coverage percent DROPS when you register the real surface: that is honest, not a regression.

### Stage 6: unblock and go aggressive

- Move `OOS.txt`, `PAUSE_TESTING` to `_archive/` (never delete).
- `scope.json`: clear `excluded_classes`, archive `rules`, keep one operator-directive rule.
- Replace a thin `hosts.txt` with the full multi-root inventory (back it up first).
- Write `UNBLOCKED.md` and mention it in `CONTEXT.md`.

### Stage 7: verify

```bash
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}          | head -c 300
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/goals   | python3 -c 'import json,sys;print(len((json.load(sys.stdin).get("goals") or [])))'
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/scope   | head -c 200
curl -s -H "Authorization: Bearer $TOK" http://127.0.0.1:8787/api/tasks/${ID}/coverage
```

Record: task id, goals count, scope rows, assets, coverage tested/denominator, checkpoint sha256.

## GOAL WRITING (the standard)

A goal is a final, verifiable deliverable, not a to-do note. One goal = one provable outcome.

Formula:
`Prove <specific failure> on <named surface> with <exact test>, a <benign control>, and the owner skill; success = <evidenced outcome>.`

Rules:
1. Name the surface (host, route, app, file), the test (payload/identity/method), the oracle (what response proves it: 200 vs 403 with data, differential body, OOB callback, state change), and the control (the same request without the attacker capability).
2. One outcome per goal. Never "test X and Y and review Z".
3. Verifiable by a machine or a reader: evidence paths, request/response, counts.
4. Tie it to the doctrine: escalate to Critical/P1, or park with a named hard gate and a reopen condition.
5. 30-60 strong goals beat 130 mixed ones. Group them: one overall P1 goal, per-class "Prove ..." goals, coverage/deliverable goals, chain goals.
6. Read a mature task first (`GET /api/tasks/8/goals`) and copy its voice.

Good: `Prove funding BOLA with two owned API keys: account A reads account B's withdrawal object; success = owner-vs-foreign response diff; owner hunt-idor.`
Good: `Deliver a coverage table mapping every attempted surface, each with the tests run against it, so no surface is called clean without proof.`
Bad: `sample the next 200 untested leads and give each a verdict row` (no proof, no surface, no oracle).
Bad: `review the hub and improve it` (unverifiable).
Bad: `test idor, auth and sqli` (three outcomes, no evidence spec).

## WHAT TO TRANSFER (only what ARTEX consumes)

Do not copy the whole campaign directory. Copy the evidence ARTEX reads; archive the rest.

Consumed: `hosts.txt`, `live.txt`, `ports.txt`, `scope.json`, `leads.jsonl`, `lead_categories.jsonl`,
`lead_directions.jsonl`, `rot_leads.jsonl` + `rot_duplicates.jsonl`, `findings.jsonl`, `escalations.jsonl`,
`escalation_queue.jsonl`, `takeover.json/txt`, `asset_graph.json`, `specs/`, `api_routes_pro.txt`,
`apps.json`, `tests/<skill>/{report.md,report.json,results.jsonl}`, brain DBs, the vault, `02_scope/`
evidence and `00_memory/`.

Not consumed (archive to `_archive_not_consumed/`, never delete): raw downloads, JS/URL corpora,
deobfuscated trees, disclosure bodies, binary/APK artifacts, historical dumps, every `tests/*/raw/`.

Reading rules: no absolute symlinks (materialize them as real files); plain `hosts.txt` (one host per
line, strip `[..]` annotations and ports); one JSON object per line in `.jsonl`; no duplicated trees;
assets live in the DB (`/api/assets`), not in `leads.jsonl`.

## PROBLEMS HIT IN PRACTICE AND THEIR FIXES

| # | Problem (evidence) | Fix |
|---|---|---|
| P1 | `mkdir ~/ARTEX/data/tasks/9` -> Permission denied (dir is `root:root 755`) | `sudo mkdir` + `sudo chown $USER` for the task dir only |
| P2 | `GET /api/tasks` without auth -> 401 | always send `Authorization: Bearer $(cat ~/.artex/token)` |
| P3 | Free-text goal produced only 2 goals | add the work list explicitly via `/goals` |
| P4 | Weak goals ("sample next N leads") added no proof value | delete; write "Prove ..." goals with control and success criterion |
| P5 | Coverage showed 92 assets for 186k leads | leads != assets; bulk-register the in-scope inventory via `/api/assets` |
| P6 | `hosts.txt` had 16,550 hosts but only 3 roots | rebuild from the whole corpus (known/raw/live/graph) and replace (backup) |
| P7 | `scope.json` rules denied dev/uat while the operator said all-in-scope | prepend the operator directive, archive old rules, note precedence |
| P8 | `OOS.txt` / `PAUSE_TESTING` kept testing conservative | archive under `_archive/` and say so in `UNBLOCKED.md` |
| P9 | Container-created files (`LEAD_BRAIN_HUB.md`) are root-owned, not editable | do not fight them; `CONTEXT.md` is the entry point |
| P10 | `grep -r` over `data/` -> hundreds of Permission denied + 945-line output | search source dirs only (`server/`, `db/`, `agent/`) |
| P11 | Long inline heredoc with nested quotes broke the shell tool JSON | write the script to a file (`write` tool) and run it |
| P12 | `git rev-parse` in a tar-copied install root -> no VERSION | stamp from the source checkout before copying |
| P13 | `sync_deploy.py` overwrote a deploy-only fix (live is the source) | fix the live file first, then sync |
| P14 | A concurrent session reverted uncommitted edits | commit immediately after editing |
| P15 | Batched subagent calls serialized as text and never launched (harness) | launch one subagent per message and confirm the session id |
| P16 | Whole 5.3 GB campaign copied; ARTEX reading budget wasted on raw junk | copy only the consumed set, archive the rest (`TRANSFER_MANIFEST.md`) |
| P17 | `state/hub.*` absolute symlinks pointed outside the container -> unreadable | materialize as real files (or relative links inside the task) |
| P18 | Decorated host lists (`host [a] [IP]`) poison ledgers | strip annotations/ports; one plain host per line |

## GATES

- G1 task row exists and the folder id matches the task id.
- G2 goal list is non-trivial: every goal names a surface, a test and a success condition; no "sample next N" goal remains.
- G3 scope and assets are registered; `coverage` returns a denominator that includes the real in-scope surface.
- G4 `CONTEXT.md`, `GOALS.md/json`, `CHECKPOINT.json` exist in the task folder; checkpoint has sha256.
- G5 blockers archived (not deleted) with a recorded reason.
- G6 no secret, API key, or other project's data in the task folder.
- G7 only consumed files in the task tree; bulk archived with a manifest; no absolute symlinks.

## OUTPUT

- `<ARTEX>/data/tasks/${ID}/` with `<project>/` snapshot, `CONTEXT.md`, `GOALS.md`, `GOALS.json`, `CHECKPOINT.json`, `UNBLOCKED.md` (when relevant), `GOALS_ARTEX_FINAL.md` after goal rewrites.
- One short report to the operator: task id, goals, scope rows, assets, coverage, checkpoint, blockers cleared.

## INPUTS

- Campaign directory with state, vault and scope.
- ARTEX running (`http://127.0.0.1:8787`) and the bearer token.
- Operator directive on scope/aggressiveness.
- Previous audit reports for defect context.

Planner output: `state/artex/<task>/transfer.json` (task id, goals, scope, assets, coverage, checkpoint sha).

## ROUTING AND BOUNDARY

| route | target |
|---|---|
| corpus too thin or roots missing | `asset-harvest`, `host-coverage` |
| scope conflict | `scope-policy` |
| task needs strong goals | `total-kill`, `escalation-on-landing` |
| after seeding, start testing | ARTEX task UI/queue, then `report-lifecycle` for results |
| engine defect while building | fix in repo, then `state-log` (record it) and push (RULES §32) |

## HANDOFF

Next owner is `report-lifecycle` once ARTEX produces findings, or `scope-policy` if scope is still ambiguous.

## FILING RULE (hard)

- The agent prepares data and drafts. The operator files reports.
- Never submit a report, never send data to a third party, never publish.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
