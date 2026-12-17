---
name: report-lifecycle
part: report
description: "Move a report bundle through its real lifecycle only on evidence: draft, ready_for_operator_review after every gate passes, submitted/open after the operator files it, submitted/decided after the verdict. Owns the folder moves, the submission record, the decision record, 10_reports/INDEX.md and the note append. Use when the report director or hostile gate finishes a bundle, or when the operator says promote, put it in operator review, ready for review, filed, submitted, decided, duplicate, N/A or paid."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# report-lifecycle

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## TOOLS

| Script | Path | Purpose |
|---|---|---|
| `report_lifecycle.py` | `skills/report-lifecycle/scripts/report_lifecycle.py` | `status`, `promote`, `filed`, `decided`, `park`; owns the folder moves and `10_reports/INDEX.md` |
| `bugcrowd_submissions.py` | `skills/report-lifecycle/scripts/bugcrowd_submissions.py` | read-only Bugcrowd submission state for the operator record |

Both ship inside this skill and are executable. From the skill directory:

```bash
python3 scripts/report_lifecycle.py --reports-root <project>/10_reports status
python3 scripts/bugcrowd_submissions.py list
```

From the AIYZEN root the same tools are at `skills/report-lifecycle/scripts/`. A copy also exists at the root `scripts/` for older callers; the skill-local path is the one that ships.

## MISSION

A report is not finished when the prose is done. It is finished when it has passed every gate, sat in a queue the operator can read, been filed, and received a verdict. This skill owns that path and the paper trail on it.

The operator says one short sentence. The harness does the filing bookkeeping.

## WHEN TO USE

- `report-director` finishes a base report and its gates pass.
- `hostile-gate-runner` and `hostile-gate-judge` return a pass.
- The operator says any of: "filed", "submitted", "daal diya", "report id is X".
- The operator says any of: "decided", "accepted", "duplicate", "N/A", "paid", "closed".
- Anyone asks "what is pending, what is filed, what is decided".

## IRON RULES

1. **The gate decides readiness, not the author.** A bundle enters `ready_for_operator_review` only when the naming check, the validator, the mechanical gate, the judge and the sandbox run all pass. A missing artifact is a refusal, not a warning.
2. **The operator files.** This skill never submits, sends or publishes. It records what the operator did.
3. **A move is a state change, and every state change is written.** `LIFECYCLE.json`, `10_reports/INDEX.md` and the session note are updated in the same command.
4. **Refuse on a collision.** If the destination exists, stop. Never overwrite a bundle, never merge two reports.
5. **No silent reopen.** A decided bundle moves to `submitted/decided` and stays there. Reopening is an explicit new transition with a note.
6. **One folder name for life.** `<NN>_<slug>_p<sev>` never changes between states. Only its parent changes.
7. **No secrets in records.** A submission reference, URL and verdict are recorded. Cookies, tokens and PII are not.
8. **The reports root is fixed.** Every project uses `<project>/10_reports`, directly under the project directory. Never `01_reports`, never `reports`, never a reports folder nested inside another folder. The script refuses any other root; `directory-organizer` renames it.
9. **Idempotent.** Re-running `promote` on a ready bundle, or `filed` on an open bundle, is a no-op with a message.

## STATE MACHINE

```text
draft
  -> ready_for_operator_review     only when every gate passes
  -> submitted/open                operator filed it
  -> submitted/decided             verdict recorded, slot freed
  -> parked                        deliberately not filed (any time before filing)
```

Folders under `<project>/10_reports/` (the root is always this exact path):

```text
10_reports/
  <NN>_<slug>_p<sev>/                      draft, still being written
  ready_for_operator_review/<NN>_.../      gates passed, waiting for the operator
  submitted/open/<NN>_.../                 filed, decision pending
  submitted/decided/<NN>_.../              decision recorded
  parked/<NN>_.../                         not filing
  INDEX.md                                 generated state table
```

A bundle keeps everything it had: the main `<slug>_p<sev>.md`, the platform description, `README.md`, `poc/`, `logs/`, `evidence/`, `policy.txt`, `SHA256SUMS.txt`, `audit/`.

## GATE CONTRACT (promotion is refused unless all pass)

| Gate | Artifact | Pass condition |
|---|---|---|
| naming | the bundle itself | folder `<NN>_<slug>_p<1-5>`, main `<slug>_p<sev>.md`, no forbidden name |
| freshness | every gate artifact | newer than the main report; an old verdict is stale |
| validator | `audit/report_gate.tsv` and/or `audit/hostile-gate.tsv` | at least one exists and no row reports a failure |
| mechanical | `audit/hostile.json` | `status` is `pass` or `pass_with_notes`, `counts.P0` and `counts.P1` are `0` |
| judge | `audit/hostile-<finding>.json` | `accept_valid` is `true` and `reproduce` is `yes` |
| runner | `audit/sandbox-run-<finding>.json` | at least two `cycles` (alias `runs`), integrity ok, control succeeded, mechanical checks yes |

The judge writes its machine verdict in exactly that shape. A human-only verdict does not move the bundle.

## OPERATOR SHORTCUTS

| The operator says | Command |
|---|---|
| "ready" / "gate passed" | `promote --bundle <bundle>` |
| "filed H1-123 on bugcrowd" | `filed --bundle <bundle> --platform bugcrowd --ref H1-123` |
| "filed, url is ..." | same with `--url` |
| "accepted, $500" | `decided --bundle <bundle> --verdict accepted --reward "$500"` |
| "duplicate" / "N/A" / "closed" | `decided --verdict duplicate|na|closed` |
| "park it" / "do not file" | `park --bundle <bundle> --reason "..."` |
| "status" / "what is pending" | run report_lifecycle.py status |
| "check Bugcrowd" / "what is filed" | `bugcrowd_submissions.py list` |
| "what did the triager do" | `bugcrowd_submissions.py show <id>` |
| "is it still open" | `bugcrowd_submissions.py check <bundle>` |

The bundle can be the folder path or its name; the script resolves it under `10_reports/`. In a multi-target engagement add `--target <target>` so the session note lands on the right target.

## PLATFORM STATUS (read-only, Hacker API)

The lifecycle record says what the harness believes. The platform says what is true. Read the platform, record it, never act on it without the operator.

`scripts/bugcrowd_submissions.py` reads the operator's Bugcrowd Hacker API and needs no arguments beyond the command, because the token is resolved for it:

1. `HACKER_API_TOKEN`, then `BUGCROWD_API_TOKEN` from the environment.
2. Otherwise the same variables from `~/.bashrc`, `~/.bash_profile` or `~/.profile`, where the value already starts with `Token `.

The token is never printed and no request leaves the read-only endpoints. Base URL defaults to `https://hacker-api.bugcrowd.com`; set `BUGCROWD_API_URL` for the EU platform.

```bash
# confirm the token and map engagement ids to names
python3 scripts/bugcrowd_submissions.py engagements --pages 3

# every submission on the account, paginated, with state, severity and action flag
python3 scripts/bugcrowd_submissions.py list
python3 scripts/bugcrowd_submissions.py list --engagement "$ENGAGEMENT_ID"
python3 scripts/bugcrowd_submissions.py list --state new --severity p1_critical
python3 scripts/bugcrowd_submissions.py list --needs-action

# one submission with its activity history
python3 scripts/bugcrowd_submissions.py show "$SUBMISSION_ID"

# full snapshot for duplicate checks and dashboards
python3 scripts/bugcrowd_submissions.py export --out 06_state/submissions.jsonl --details

# verify the bundle's LIFECYCLE ref against the platform
python3 scripts/bugcrowd_submissions.py check "$BUNDLE"

# append a status snapshot to 06_state/submissions.jsonl
python3 scripts/bugcrowd_submissions.py snapshot "$SUBMISSION_ID"

# map a platform state to a lifecycle verdict (prints, never applies)
python3 scripts/bugcrowd_submissions.py verdict "$SUBMISSION_ID"
```

Deep reference: `references/bugcrowd-hacker-api.md` (endpoints, pagination, state map, failure handling).

Rules:

- `list` returns flat records (`id`, `engagement_id`, `title`, `state`, `severity`, `needs_action`, `last_activity_at`), 20 per page with `pagination.has_more`. The engagement filter in the script is applied client-side because the API ignores `filter[engagement_id]`.
- `show` is the only call that carries `include=activities`; use it for status, not the list.
- `export --details` is the one command that gives the full submissions section: every submission, its state, severity, VRT and activity keys. Use it for the duplicate check and the operator dashboard.
- A platform state of `new`, `triaged` or `unresolved` is not a verdict. Run `decided` only when the operator says the decision.
- `snapshot` rows go to `06_state/submissions.jsonl`; they are observations with a `checked_at`, not state transitions.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| L1 status | read the queue: draft, ready, open, decided, parked | counts recorded |
| L2 promote | check naming, validator, mechanical, judge and runner artifacts | bundle in `ready_for_operator_review` |
| L3 filed | record platform, reference, URL and date after the operator files | bundle in `submitted/open` |
| L3b platform | read the submission back from the platform and record its state | snapshot row, state confirmed |
| L4 decided | record verdict, reward and note after the decision | bundle in `submitted/decided` |
| L4b park | record the reason and move a bundle that will not be filed | bundle in `parked` |
| L5 verify | index, lifecycle JSON and session note agree | all three updated |

Never skip L2. A bundle that skips the gate queue is a report with no proof.

## PROTOCOL

**L1 status.** Show the queue before changing it.

```bash
python3 scripts/report_lifecycle.py --reports-root "$REPORTS" status
```

**L2 promote.** Run only after the director or runner reports a pass. Dry-run first when the artifacts are new.

```bash
python3 scripts/report_lifecycle.py --reports-root "$REPORTS" promote --bundle "$BUNDLE" --dry-run
python3 scripts/report_lifecycle.py --reports-root "$REPORTS" promote --bundle "$BUNDLE"
```

**L3 filed.** Requires `--ref`; there is no filed report without a submission id or URL.

```bash
python3 scripts/report_lifecycle.py --reports-root "$REPORTS" filed \
  --bundle "$BUNDLE" --platform bugcrowd --ref H1-123 --url https://platform.invalid/report/123
```

**L3b platform.** After filing, read the submission back. A record that says
`open` while the platform says `not_found` is a bookkeeping bug, not a filing.

```bash
python3 scripts/bugcrowd_submissions.py check "$BUNDLE"
python3 scripts/bugcrowd_submissions.py show "$SUBMISSION_ID"
```

**L4 decided.** Requires a verdict. Reward is optional.

```bash
python3 scripts/report_lifecycle.py --reports-root "$REPORTS" decided \
  --bundle "$BUNDLE" --verdict accepted --reward "$500"
```

**L5 verify.** The index and the folder agree, and the session note has one line for the event.

```bash
sed -n '1,40p' "$REPORTS/INDEX.md"
```

## NOTES THE HARNESS UPDATES

| Artifact | Content |
|---|---|
| `LIFECYCLE.json` | current state, timestamps, transitions, platform, ref, verdict |
| `SUBMISSION_RECORD.md` | platform, reference, URL, filed date, decision, reward |
| `10_reports/INDEX.md` | one row per bundle: state, title, severity, platform, ref, verdict |
| `Targets/<target>/Sessions/<date>.md` | one appended line per transition |

The session note is found from the sibling vault (`03_vaults/*_obsidian_vault` or `*_obsidian_vault`). If no vault exists, the index and the record are still written; the skill reports that the note was skipped rather than inventing a path.

## INPUTS

| Source | Take | Why |
|---|---|---|
| report bundle | `<NN>_<slug>_p<sev>/` with the main report | what is moving |
| gate artifacts | `audit/hostile.json`, `audit/hostile-<finding>.json`, `audit/sandbox-run-*.json`, gate tsv | the evidence that promotion is allowed |
| naming | folder and main file names | a malformed bundle is refused |
| operator | platform, submission ref or URL, verdict, reward | the only source of filing truth |
| vault | sibling `*_obsidian_vault` target session note | where the transition is announced |

## GATES (for this skill)

| Gate | Signal | Action |
|---|---|---|
| A | a gate artifact is missing | refuse promotion and name the missing artifact |
| B | a gate row says fail, or hostile status is fail | refuse; route to the owning gate |
| C | judge `accept_valid` is not true | refuse; the report goes back to the director |
| D | destination folder exists | stop; never overwrite |
| E | `filed` without `--ref` | refuse; a filing needs an id or URL |
| F | `decided` before `open` | refuse; a decision needs a filing |
| G | no vault found | write index and record, report the skipped note |
| H | same command run twice | idempotent no-op |

## OUTPUT

```text
10_reports/INDEX.md
10_reports/ready_for_operator_review/<NN>_<slug>_p<sev>/
10_reports/submitted/open/<NN>_<slug>_p<sev>/
10_reports/submitted/decided/<NN>_<slug>_p<sev>/
<each bundle>/LIFECYCLE.json
<each bundle>/SUBMISSION_RECORD.md
```

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the bundle's state, the folder moves, the submission and decision records, the index and the transition note.

**It does not:** write or fix the report, run the gates, or file anything.

| If you need | Load |
|---|---|
| the report is not ready and needs work | `report-director` |
| the platform body needs trimming | `bugcrowd-report` or `hackerone-report` |
| the gate must be run | `hostile-gate-runner` |
| the reproduction must be executed | `sandbox-triager-mock-run` |
| the verdict must be judged | `hostile-gate-judge` |
| the report is not worth filing | `triage-audit` |
| the claim needs proof before promotion | `verification-gate` |
| the graph must show the new state | `obsidian-memory` |

**Planner output:** `state/reports/<slug>.json` carries `state`, `platform`, `ref`, `verdict`, `updated`, `next_skill`.

## HANDOFF

`report-director` calls `promote` at closure. `hostile-gate-runner` calls it after the judge returns a pass. The operator calls `filed` and `decided` in one line; the harness runs the command and returns the new path.
## FILING RULE (hard)

- The agent prepares and records. The operator files.
- Never submit, send, email or publish a report, and never open a submission form.
- Stop at ready for operator review; move only after the operator states what happened.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
