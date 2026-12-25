---
name: artex-campaign-workflow
part: triager-audit
description: "Canonical end-to-end workflow for any project that combines AIYZEN/ZenGuard recon with ARTEX testing. Covers: AIYZEN/ZenGuard recon and lossless handoff; ARTEX task seeding with [URGENT] policy reward-anchor goals; ARTEX testing, exploitation, verification, escalation and report preparation under our supervision; pulling findings, evidence and records back from ARTEX; automated and manual re-verification with the operator so no false positive survives; the full report pipeline and gates (triage-validation -> verification-gate -> triage-audit -> report-director -> platform derivation -> evidence-pack -> hostile-gate-runner -> report-lifecycle); and the operator-only submission boundary. Use whenever planning, executing, reviewing or handing off any campaign or task, or deciding who owns the next step."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# artex-campaign-workflow

## MISSION

Make the division of labour unambiguous for every campaign, project and new piece of work:

1. **Recon is ours (AIYZEN/ZenGuard).**
2. **ARTEX performs the vulnerability tests, exploitation, verification, escalation and report preparation, under our supervision.**
3. **After ARTEX, the findings, evidence and records come back to us** and are re-verified (automated + manual) with the operator so that no false positive survives: retest, reassemble fresh evidence, correct or strengthen the facts and evidence in the report.
4. **The report pipeline and every gate are our work.**
5. **From `report-lifecycle` operator review onward it is purely the operator's manual work; only the operator submits.**

Never flatten these roles. Never stop at "recon done" when a task exists, and never treat ARTEX output as final without re-verification.

## WHEN TO USE

- Starting, resuming, auditing or handing off any campaign that uses AIYZEN/ZenGuard recon plus ARTEX testing.
- Writing or reviewing task goals, prompts, reports or a handoff bundle.
- Deciding who owns the next step (recon, ARTEX testing, re-verification, report gates, operator review).
- Onboarding a new machine or a new project: this skill is the operating contract.

## CANONICAL PATH CONTRACT (no `/workspace` concept)

The task data directory is **`/app/data/tasks/<task_id>`** on the panel and at the **same canonical path inside the ARTEX sandbox**:

```text
panel:    /app/data/tasks/<task_id>
sandbox:  /app/data/tasks/<task_id>
host:     <ARTEX_ROOT>/data/tasks/<task_id>   (e.g. ~/ARTEX/data/tasks/<task_id>)
```

- The verbatim program policy lives in `/app/data/tasks/<task_id>/uploads/program_policy/` (scope.md, scope.json, program brief, DECISIONS.md).
- Reports live on disk in `/app/data/tasks/<task_id>/reports/` and in the `findings.report` column.
- An internal `/workspace` compatibility alias may exist inside old worker images, but no prompt, tool description, plan line, report or operator instruction may use `/workspace`; always use `/app/data/tasks/<task_id>/...`.

## WORKFLOW AT A GLANCE

| Phase | Owner | Main output |
|---|---|---|
| 0. Scope and policy | Operator + AIYZEN/ZenGuard | Scope contract + exact verbatim policy in `uploads/program_policy/` |
| 1. Recon | AIYZEN/ZenGuard (this session and subagents) | Lossless recon corpus + handoff bundle |
| 2. ARTEX task build | Operator (dispatch) + AIYZEN/ZenGuard (`artex-task-builder`) | Seeded ARTEX task with policy and `[URGENT]` reward-anchor goals |
| 3. Testing | ARTEX under our supervision (we intervene as needed) | Findings, facts, evidence, draft reports |
| 4. Take back and re-verify | Operator + AIYZEN/ZenGuard/OpenCode | Verified facts and fresh evidence; no false positives |
| 5. Report pipeline and gates | Us | Gate-passed, self-contained report bundle at `ready_for_operator_review` |
| 6. Review and submit | Operator only | Manual review, submission, verdict |

---

## PHASE 0: SCOPE AND POLICY (source of truth)

1. Operator provides scope and the program policy (PDF, HTML or text).
2. Store the **verbatim** policy under `/app/data/tasks/<task_id>/uploads/program_policy/`. Never summarise or reformat it in place.
3. Derive the **reward anchors** from the policy itself: every asset, host, app/API, or security mechanism the program names directly (primary domain and its main hosts, listed products/apps/APIs, client-side crypto, zero-knowledge proofs, federation, E2EE, etc.), plus the reward/severity table and Critical/High examples.
4. Every goal and every plan line must name the reward anchor it serves and the exact policy text/asset it comes from.

---

## PHASE 1: RECON (AIYZEN/ZenGuard's job)

Do RECON only: discovery, surface mapping, existence proof, evidence on disk.

1. Collect the estate: subdomains, IPs, ASNs, services, endpoints, JS bundles, API specs, historical URLs, mobile apps, secrets/config leaks, OSINT.
2. Normalise, deduplicate, cluster and rank.
3. Write the task material and hand off through `artex-task-builder`:
   - `CONTEXT.md` (entry point)
   - `GOALS.json` / `GOALS.md`
   - `SCOPE.tsv` / `scope.json` / `state/scope.json`
   - `ASSETS.json`
   - `CHECKPOINT.json`
   - `uploads/program_policy/` (verbatim policy)
4. Handoff is **mandatory and lossless**: every raw URL, parameter, endpoint, JS corpus, raw response, host, app id, finding and lead goes to ARTEX. Size is never a reason to drop anything.
5. Dispatching the task stays with the operator.

---

## PHASE 2: ARTEX TASK BUILD AND SEEDING

Use `artex-task-builder` and follow its `URGENT FOCUS` rule:

1. Read the reward/severity table from the verbatim policy in `uploads/program_policy/`. List every anchor the program actually pays for.
2. For every reward anchor launch a **dedicated goal** whose text starts with the exact marker `[URGENT] ` followed by the verb:
   ```text
   [URGENT] Prove <anchor outcome> on <named surface> with <exact test>, a <benign control>; success = <evidenced outcome>. <DOCTRINE SUFFIX>
   ```
   - Marker is exact: square brackets, uppercase `[URGENT]`, one space, then the verb.
   - One anchor = one goal. Never bundle two anchors.
   - If it cannot be proven now, the goal names the hard gate and reopen condition.
   - After the `[URGENT]` anchor goals, add the remaining goals (per-class tests, coverage, deliverables, chains) in normal form.
   - A task whose reward anchors do not each have a `[URGENT]` goal is incomplete.
3. `lint_goals.py` accepts and verifies the `[URGENT] ` prefix (`URGENT_PREFIX = re.compile(r"^\[URGENT\]\s*")`, stripped before the verb check). Every new task's goal set must pass the lint with `violations=0`.
4. The planner treats `[URGENT]` goals as highest priority and attaches intents to them first, before all non-`[URGENT]` goals.

### ARTEX agents and their jobs

| Agent | Job |
|---|---|
| `goals` (Goal Decomposer) | Turns the task goal and policy into verifiable sub-goals and operation constraints. Prefixes reward-anchor sub-goals with `[URGENT] `. |
| `planner` | The brain. Every round reads graph, goals, findings and coverage, then writes intents (work orders): surface, exact test, oracle, control, owner skill. Reward anchors and `[URGENT]` goals first. Pivots non-anchor findings toward reward anchors. |
| `worker` / `pentest` | Executes intents inside the isolated task sandbox, runs the installed tools, records facts/assets/findings with evidence. |
| `p1enforcer` | Triggered after `report_finding` / a saved report. Splits claims into DEMONSTRATED / OBSERVED / INFERRED / HYPOTHETICAL, opens escalation intents for missing proof, pivots non-anchor findings to reward anchors, stops only at Critical/High proven or a named hard gate + reopen condition. |
| `reporter` | Triggered on `report_finding`. Writes the full triager-facing report disk-first to `/app/data/tasks/<task_id>/reports/F-<id>-<SEVERITY>-<STATUS>-<title>.md`, then saves the same text with `update_finding_report`. |
| `retester` | Re-tests fixed findings and records one verdict per session. |
| `mainagent` | Operator interface and task super-admin: reads state, steers via hints/goals/constraints/intents/`steer_work`, can use `run_shell`, reads/updates reports. It is not the planner or a tester itself. |
| `auto` | Platform dispatch/orchestration: creates tasks, adds goals/constraints, manages platform configuration. |

### Our supervision during ARTEX

We are responsible for keeping ARTEX effective and may intervene wherever needed:

- Fix prompts, tool bindings and tool descriptions (e.g., `[URGENT]` marker, pivot-to-anchor rule, policy path, canonical `/app/data/tasks/<task_id>` paths).
- Fix environment/tooling/sandbox/containers and restart only when required.
- Adjust task state, goals, findings, reports or severity when the evidence requires it.
- Never silently drop a medium/low finding: escalate it or park it with a named hard gate + reopen condition.
- Reward anchors are urgent, but non-anchor findings are not dead ends: pivot them to reward anchors through `cross-company-impact-matrix`, `total-kill`, `chain-hunt`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `bug-chaining`, `what-did-imiss`, `verification-gate` (e.g., shared origin IP/ASN/hosting, shared DNS/Cloudflare/certificates, shared IdP/SSO/OAuth/JWT secret, shared codebase/API/CI-CD, shared DB/storage, parent/subsidiary/partner relationship).

---

## PHASE 3: TAKE BACK FROM ARTEX AND RE-VERIFY (no false positives)

ARTEX output is a lead set, not the final truth. We pull it back:

1. Take all findings, facts, assets, records, raw evidence and reports from ARTEX (DB rows, `/app/data/tasks/<task_id>/`, `reports/`, sandbox traces).
2. With the operator and AIYZEN/ZenGuard/OpenCode re-verify everything, automated and manual:
   - **Retest** each material claim against the live target (bounded requests, 1 req/s per host, concurrency 2).
   - **Reassemble fresh evidence**: exact request, exact observed response, status line, headers, body excerpt, control.
   - **Correct or strengthen** the facts and evidence inside the report; fix wrong numbers, wrong paths, wrong status codes, unproven inferences.
   - Kill or downgrade anything that does not survive independent verification (false positive, not reproducible, environment-specific, duplicate, already-explained).
   - Keep evidence classification explicit: OBSERVED / DERIVED / INFERRED / HYPOTHESIS. Never upgrade a label without evidence.
3. Disk-first: every raw request/response, log, hash and script lives under the campaign/evidence directory before feeding any report or hub.
4. Only Critical/High findings are reportable; Medium/Low stay open until escalated to Critical/High or closed with two different-premise loops + a named hard gate + a reopen condition.

---

## PHASE 4: REPORT PIPELINE AND GATES (our work)

Run in this order. Every gate must pass for the affected report.

```text
triage-validation
  -> verification-gate
  -> triage-audit
  -> report-director
  -> platform derivation (hackerone-report | bugcrowd-report | redteam-report-template | zendesk-report)
  -> evidence-pack (+ evidence-hygiene)
  -> hostile-gate-runner
       -> sandbox-triager-mock-run
       -> hostile-gate-judge
       -> hostile_gate.py (mechanical)
  -> report-lifecycle promotion
  -> ready_for_operator_review
  -> operator files -> submitted/open -> decision -> submitted/decided (or parked)
```

### Gate names and what each proves

| Gate | Owner | Pass condition |
|---|---|---|
| `triage-validation` | reporting engine | 7-Question Gate + 4 pre-submission gates; in scope, not a duplicate, real security impact, reportable |
| `verification-gate` | proof gate | mechanism, reachability, security-property violation, impact, prerequisites, evidence, falsification, duplicate, freshness all demonstrated; returns PASS or defect list |
| `triage-audit` | whole-set audit | deduplicated, ranked, scope/policy checked, evidence complete, severity sanity-checked, ready set produced |
| `report-director` | base author | full platform-agnostic base report following the 20 mandatory sections, exact scoring line and exact evidence; runs `base_template_check.py`, `report_semantic_scan.py`, `report_naming.py --check`, `report_pack.py lint` / `check_report.py` |
| platform derivation | `hackerone-report` / `bugcrowd-report` (or `redteam-report-template` / `zendesk-report`) | platform submission derived from the base without softening claims or losing evidence |
| `evidence-pack` + `evidence-hygiene` | evidence packaging | redacted, self-contained package with request/response pairs, hashes (`SHA256SUMS.txt`) and reproduction that runs without the author's machine |
| `hostile-gate-runner` | final gate orchestrator | sequences the two specialists below and loops back to owners on FAIL |
| `sandbox-triager-mock-run` | reproduction engine | clean isolated sandbox with zero author context; runs the report reproduction twice from fresh copies, runs the negative control, verifies package integrity; emits `audit/sandbox-run-<finding>.json` |
| `hostile-gate-judge` | skeptical triager | answers the hard-question battery; returns two verdicts: `accept_valid` (would the report be accepted as valid) and `reproduce` (can it be reproduced exactly); emits `audit/hostile-<finding>.json` |
| `hostile_gate.py` | mechanical gate | package integrity, self-containment, required sections, request/response evidence, placeholders, banned characters, unresolved paths; emits `audit/hostile.json` with `status` `pass`/`pass_with_notes` and `counts.P0=0`, `counts.P1=0` |
| `steering-gate` | closure gate | any surface/finding marked clean/killed carries `CLOSURE CONFIRMED` + reopen condition (or `KEEP HUNTING` with angles) |
| `report-lifecycle` | lifecycle/promotion gate | `report_lifecycle.py promote` verifies: naming, freshness, validator (`audit/report_gate.tsv` and/or `audit/hostile-gate.tsv`), mechanical (`audit/hostile.json`), judge (`audit/hostile-<finding>.json`), runner (`audit/sandbox-run-<finding>.json`) and moves the bundle to `10_reports/ready_for_operator_review/<bundle>/` |

Supporting gates/scripts: `report_gate.py` (finding must be terminal — `proven_p1`, `closed_negative` or `hard_gate`), `quality_gate.py` (value bar), `check_report.py` (routes base vs platform checker), `report_pack.py` (package and lint), `report_naming.py`, `base_template_check.py`.

### Report-director routing gates A-N

- **A**: Summary is one paragraph -> rewrite in C-level, technical, remainder order.
- **B**: Impact has no actor or number -> quantify from evidence.
- **B2**: Confirmed chain missing from Impact -> add compound path.
- **C**: Unstated precondition -> add precondition and floor.
- **D**: Report argues duplicate/scope -> move to engine ledger.
- **D2**: Impact stops at the read -> add what attacker can do, reach, scale, unlock, worst case.
- **E**: Reproduction references an external path -> embed it.
- **F**: Lint errors -> fix and rerun.
- **G**: Platform derivation without loading its template -> load template, derive from base.
- **H**: Hostile gate not run -> run `hostile-gate-runner`, hand off only on PASS.
- **I**: Hostile gate FAIL -> route defects to owners and re-gate.
- **J**: Total-kill answer missing -> state YES with path or NO with cap.
- **K**: Chain not proven end to end -> send to tester and loop back.
- **L**: Report steps cannot run alone -> embed commands, ids and expected/observed output.
- **M**: Clean/killed surface has no steering verdict -> run `steering-gate`.
- **N**: Report does not match the lead file -> reconcile claim, evidence and verdicts.

### ARTEX report format contract (kept alongside the pipeline)

- Template: `/app/data/report-template.md` (panel) and the task copy `report-template.md`; 20 mandatory sections in exact order, separated by `---`.
- Triager-facing and self-contained: every reproduction step carries the exact request/command AND the verbatim actual observed response/output (status line, headers, body excerpt, command output). No "see file" instead of evidence.
- Length: at least **30,000 characters**; there is **no content upper limit**; the only upper bound is the **100,000-character safety cap** enforced by `base_template_check.py`, the Go `update_finding_report` check, and the live DB trigger `trg_findings_report_cap`.
- Exactly one scoring line (CVSS 3.1 vector that recomputes, or engagement score).
- 20-section base reports are checked with `base_template_check.py --report <file>`; go/no-go is the `PASS` line.

---

## PHASE 5: OPERATOR REVIEW AND SUBMISSION

- When `report-lifecycle` promotion succeeds, the bundle sits in `10_reports/ready_for_operator_review/<bundle>/`.
- From here it is **purely the operator's manual work**: read the report, decide, file it.
- The agent never sends, submits, publishes or emails anything.
- After the operator files it: `submitted/open`; after verdict: `submitted/decided`; if deliberately not filed: `parked`.

---

## DEPTH CONTRACT

| Phase | Work | Exit condition |
|---|---|---|
| 0. Policy | Read verbatim policy from `uploads/program_policy/`; name reward anchors, scope, excluded classes | Policy loaded, anchors listed |
| 1. Recon | AIYZEN/ZenGuard discovery, surface mapping, evidence on disk; lossless handoff bundle | ARTEX task seeded via `artex-task-builder` with `[URGENT]` anchor goals and `lint_goals.py` violations=0 |
| 2. ARTEX run | ARTEX testing/exploitation/verification/escalation/report preparation under our supervision; we intervene where needed | Findings/evidence/records returned; task state tracked |
| 3. Re-verify | Take back findings/evidences/records; retest, reassemble fresh evidence, correct/strengthen facts and evidences with operator + AIYZEN/ZenGuard/OpenCode | No false positive survives; every claim OBSERVED or explicitly inferred |
| 4. Report gates | `triage-validation` -> `verification-gate` -> `triage-audit` -> `report-director` -> platform derivation -> `evidence-pack`/`evidence-hygiene` -> `hostile-gate-runner` (`sandbox-triager-mock-run` + `hostile-gate-judge` + `hostile_gate.py`) -> `report-lifecycle` | All gates PASS; bundle promoted to `10_reports/ready_for_operator_review/<bundle>/` |
| 5. Operator | Operator reviews, files, records verdict | `submitted/open` or `parked`, then `submitted/decided` |

## IRON RULES

1. **Recon only in the recon lane**: do not duplicate ARTEX's testing during recon rounds; after ARTEX returns, re-verification IS our job.
2. **Never fabricate**: no invented request, response, number, control, file or status. Label evidence OBSERVED / DERIVED / INFERRED / HYPOTHESIS.
3. **Reward anchors are urgent**: policy-named assets/surfaces first, with dedicated `[URGENT]` goals and planner priority. Non-anchor findings pivot to anchors, they are not dropped.
4. **Policy is verbatim**: read `uploads/program_policy/`, never memory.
5. **Canonical path**: `/app/data/tasks/<task_id>` everywhere.
6. **Bounded testing**: max 1 request/second per host, concurrency 2; no DoS, no brute force, no destructive writes, minimum proof for real user data, never bulk-extract.
7. **Evidence first, disk first**: raw request/response/logs/hashes on disk before report or hub.
8. **Quality over quantity**: one proven Critical/High beats ten questionable Mediums. Medium/Low are unfinished: escalate or park with a named hard gate + reopen condition.
9. **All gates or no delivery**: a report that fails any gate is not ready for operator review.
10. **Operator-only submission**: stop at `READY_FOR_OPERATOR_REVIEW`.

## OUTPUT

- Workflow state: `state/workflow/<target>/workflow.json` — one row per phase with `phase`, `owner`, `next_skill`, `evidence`, `gate_status`.
- Handoff inputs: task directory `/app/data/tasks/<task_id>/` (`CONTEXT.md`, `GOALS.json`, `SCOPE.tsv`, `ASSETS.json`, `CHECKPOINT.json`, `uploads/program_policy/`).
- ARTEX outputs pulled back: findings, facts, assets, raw evidence and draft reports under `/app/data/tasks/<task_id>/` and ARTEX PostgreSQL.
- Re-verification outputs: fresh request/response evidence, corrected facts, updated reports.
- Gate outputs for each delivered bundle under `10_reports/<bundle>/audit/`: `report_gate.tsv` and/or `hostile-gate.tsv`, `hostile.json`, `hostile-<finding>.json`, `sandbox-run-<finding>.json`; plus `10_reports/ready_for_operator_review/<bundle>/` (and later `submitted/open`, `submitted/decided` or `parked`) with `10_reports/INDEX.md` updated.

## RELATED SKILLS

- `artex-task-builder` — task seeding, goals, `[URGENT]` goals, `lint_goals.py`, policy upload
- `report-director` — base report authoring, template checker, semantic scan, naming
- `verification-gate` — proof element gate before report
- `triage-validation` / `triage-audit` — validity and whole-set triage
- `evidence-pack` / `evidence-hygiene` — redaction and self-contained package
- `hostile-gate-runner` / `sandbox-triager-mock-run` / `hostile-gate-judge` — final hostile gate
- `report-lifecycle` — promotion to `ready_for_operator_review` and submission records
- `hackerone-report` / `bugcrowd-report` — platform derivations
- `campaign-autopilot` — lower-level round/phase controller
- `cross-company-impact-matrix`, `total-kill`, `chain-hunt`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `bug-chaining`, `what-did-imiss` — non-anchor-to-anchor pivots and escalation

---

## INPUTS

| Source | Take | Why |
|---|---|---|
| Policy | `/app/data/tasks/<task_id>/uploads/program_policy/` (verbatim scope.md, scope.json, program brief, DECISIONS.md) | Source of reward anchors, scope and exclusions |
| Recon material | Task directory: `CONTEXT.md`, `GOALS.json`/`GOALS.md`, `SCOPE.tsv`/`scope.json`, `ASSETS.json`, `CHECKPOINT.json` | What was discovered and handed to ARTEX |
| ARTEX state | Findings, facts, assets, intents, worker traces in ARTEX PostgreSQL | What ARTEX tested and what it claims |
| ARTEX evidence | `/app/data/tasks/<task_id>/i*/`, `/app/data/tasks/<task_id>/reports/`, raw request/response captures | Verbatim proof and reproduction material |
| Campaign state | `state/escalations.jsonl`, `state/findings.jsonl`, `state/scope.json`, `10_reports/` | Re-verification ledger and report bundles |

## ROUTING AND BOUNDARY

**This skill owns:** the end-to-end contract between AIYZEN/ZenGuard recon, ARTEX testing under our supervision, pull-back and re-verification, the report pipeline/gates, and the operator-only submission boundary.

**It does not:** replace the specialist skills. Each step is executed by the skill below and its artifact is the handoff.

Planner output: `state/workflow/<target>/workflow.json` (phase, owner, next_skill, evidence refs).

| route | target |
|---|---|
| need to build/repair/seed the ARTEX task, policy upload, `[URGENT]` goals | `artex-task-builder` |
| scope conflict or policy ambiguity | `scope-policy` |
| recon corpus thin / missing hosts, JS, APIs | `asset-harvest`, `host-coverage`, `url-js-harvest`, `api-recon`, `recon-ledger` |
| ARTEX finding needs escalation / reward-anchor pivot | `cross-company-impact-matrix`, `total-kill`, `chain-hunt`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `bug-chaining`, `what-did-imiss` |
| finding proof is incomplete / re-verification | `verification-gate`, `triage-validation`, `evidence-pack`, `evidence-hygiene` |
| write or audit the base report | `report-director` |
| derive platform submission | `hackerone-report`, `bugcrowd-report`, `redteam-report-template`, `zendesk-report` |
| final hostile gate | `hostile-gate-runner`, `sandbox-triager-mock-run`, `hostile-gate-judge` |
| promote to operator review / record filing or verdict | `report-lifecycle` |
| campaign is drifting or needs role clarity | `campaign-autopilot`, `agent-roles`, `advisor-consult` |

---

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `artex-task-builder` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
