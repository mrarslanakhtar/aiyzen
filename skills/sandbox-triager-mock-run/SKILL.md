---
name: sandbox-triager-mock-run
part: triager-audit
description: "Execution engine of the hostile gate. Builds a clean isolated sandbox with zero author context, actually runs the report reproduction steps twice from fresh copies, runs the negative control, verifies package integrity, and emits an evidence bundle plus mechanical verdicts. No judgment here: it produces the facts that hostile-gate-judge answers from. Use before hostile-gate-judge, and whenever a report claims a reproduction that was never run in isolation."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# sandbox-triager-mock-run: the reproduction engine

## MISSION

Turn a report into facts. You are the hands of the hostile gate, not its judgment. Your
only job is to build a clean environment that knows nothing about the author, run the
report's reproduction literally, and hand back evidence: what was executed, what returned,
what matched, what drifted, what is missing.

You produce the evidence bundle. `hostile-gate-judge` consumes it and decides. You do not
decide validity. You do not soften a failure. A step that fails is recorded as failed.

Assume the separate-machine reality: no chat history, no author memory, no cached
credentials, no global state. Only the report file and its package exist.

## IRON RULES

1. **Isolation is mandatory.** Fresh directory or container, clean environment, no author
   paths reachable, only declared dependencies. Record OS, tool versions and date.
2. **Actually run, do not read.** Extract the reproduction steps and execute them. Reading
   a `curl` line is not reproducing it. Running it is.
3. **Run twice, from a fresh copy each time.** Two runs must agree. Disagreement is
   evidence of non-determinism, not a nuisance to hide.
4. **Run the negative control.** If the control also succeeds, record that the claim is
   trivially true. The control result is part of the evidence.
5. **Reproduce literally.** Follow the steps as written. Do not fill gaps with your own
   knowledge. A step you had to guess is recorded as a guess.
6. **A missing dependency is a finding, not an obstacle.** If the package lacks a
   credential, fixture, tool or artifact, record it as a self-containment defect.
7. **Never mutate the author tree.** Copy in, run there, clean up. The author's files are
   read-only to you.
8. **A silent pass is the failure mode.** If a step cannot run, mark it `manual-step` or
   `blocked`. Never mark it passed by default.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| S1 isolate | copy report and package into a fresh sandbox, prove no author path is reachable | sandbox has no author state |
| S2 integrity | verify package checksums, resolve every referenced artifact | every listed file present and hashed |
| S3 extract | pull executable steps, expected observations, negative control, declared credentials | step list is explicit |
| S4 execute | run each step in a clean environment, record actual versus expected | every step has a result |
| S5 repeat | run the whole thing a second time from a fresh copy | two independent runs exist |
| S6 control | run the negative control and compare it to the attack | control result recorded |
| S7 bundle | emit evidence bundle plus mechanical verdicts | bundle is machine-readable |
| S8 public counterpart | when the claim is non-public data or behaviour: fetch the same data from the vendor's own public page/docs/API and record whether it matches (public-counterpart control) | counterpart result recorded, or a `public-counterpart-missing` defect |
| S9 precondition inventory | list every precondition the attacker must already hold (session, token, role, victim interaction, second account) and verify each was reproduced in the sandbox, not borrowed from the author | every precondition demonstrated or recorded as assumed (severity cap) |
| S10 CVSS consistency (note only) | parse the report's CVSS vector + claimed score and recompute with `scripts/cvss31.py`; check the claimed band against the demonstrated impact | score matches or a `cvss-mismatch` note (never a reason to reject a genuine finding) |
| S11 live freshness | re-obtain the headline evidence now (not the author's old capture) and record whether the target still behaves the same | fresh capture or a `stale-evidence` defect |
| S12 language and voice scan | run `scripts/report_semantic_scan.py --report <report>` and record hard hits, first-person singular (`I/my/mine/me`), first-person plural (`we/our`), hedges, AI tells and AI-work signals | zero hard hits, zero first-person singular, zero AI-work signals; otherwise a `voice-language` defect (P2) routed to `report-director` |
| S13 triager-facing single document check | grep the report for internal references (`state/tests/`, `01_recon/`, `/home/`, `evidence/`, `F123`, `finding #123`, `PoE`, `binding N`, `ARTEX`, `AIYZEN`, `hostile gate`, `ready_for_operator_review`, `task N`) and external dependencies | zero internal references and every claim verifiable from the report body; otherwise an `internal-reference` defect (P2) routed to `report-director` |

## SANDBOX PROTOCOL

Use the strongest isolation available, in order:

1. a fresh container with the package mounted read-only;
2. a fresh virtual machine with no shared clipboard or home directory;
3. a new temporary directory with a clean shell, clean environment and a fresh browser
   profile.

Requirements:

- copy the package into the sandbox, do not run it from the author's tree;
- unset author environment variables that could hide a dependency;
- install dependencies from the package manifest only;
- allow network only to the target and to declared callback services;
- use a new browser profile, no saved cookies, no extensions;
- record the operating system, tool versions and date;
- run the reproduction twice, from a fresh copy each time.

If the report needs a credential, fixture, account or tenant, the package must contain the
creation step or the exact values. "Use your test account" is a defect, recorded in S3.

## SCRIPT CONTRACT (what your runner must do)

You will write your own sandbox runner. It is not optional and it is not decorative. Your
runner must, at minimum:

1. **isolate** copy the report and package into a fresh sandbox and prove no author path is
   reachable;
2. **verify integrity** check package checksums and that every referenced artifact resolves;
3. **extract** pull the executable steps, the expected observations, the negative control,
   and the declared credentials from the report;
4. **execute** run the steps in a clean environment, recording actual versus expected per
   step, and detect undeclared environment variables or files;
5. **repeat** run the whole thing a second time from a fresh copy and diff the results;
6. **control** run the negative control and compare it to the attack;
7. **report** emit a machine-readable evidence bundle.

If a step cannot be executed automatically, your runner must flag it as `manual-step`
rather than silently pass it.

Safety: auto-run read-only requests plus disposable-object mutations (create, mutate, clean up) in the declared sandbox by default. Irreversible, costly or alert-triggering steps are flagged,
not run, unless the operator explicitly allows mutation. Never touch production state.

## GATES

| Gate | Signal | Action |
| A | No author path is reachable in the sandbox | continue |
| B | Package has no checksums or a file is missing | record P1 integrity defect, continue |
| C | A command references an undeclared variable or file | record P1 self-containment defect |
| D | A step has no expected observation | record ambiguity defect, continue |
| E | A step fails to execute | record P0 reproduction defect |
| F | The two runs disagree | record non-determinism defect |
| G | The negative control also succeeds | record trivial-claim defect |
| H | A step could not run | mark `manual-step`, never silent-pass |
| I | Data-disclosure claim but no public-counterpart request in the bundle | record `public-counterpart-missing` defect (P1) |
| J | A precondition (session/token/role/victim interaction/second account) was assumed, not reproduced in the sandbox | record `precondition-not-demonstrated` defect (P1), cap severity at the demonstrated floor |
| K | CVSS vector does not recompute to the claimed score (or claimed band exceeds demonstrated impact) | record `cvss-mismatch` note (P3 only; never blocks a genuine finding) |
| L | Headline evidence is stale and cannot be re-obtained live | record `stale-evidence` defect (P1) |
| M | Report uses first-person singular (`I/my/mine/me`) or fails the voice/language scan (hedges, AI tells, AI-work signals) | record `voice-language` defect (P2), route to `report-director` |
| N | Report contains internal references or depends on an external file/attachment/link | record `internal-reference` defect (P2), route to `report-director` |

## OUTPUT

```text
audit/sandbox-run-<finding-id>.json    machine evidence bundle
audit/sandbox-run-<finding-id>.md      human-readable run log
```

The evidence bundle contains, at minimum:

```text
fingerprint:   os, tool versions, date
integrity:     ok | defects
steps:         per-step expected, actual, verdict, deviation
cycles:        run 1 and run 2 results, agreement yes | no (alias: runs)
control:       control result, succeeded-as-expected yes | no
defects:       level, code, message
mechanical:    self-contained yes | no, deterministic yes | no, control-proves yes | no
```

This bundle is the input to `hostile-gate-judge`. Do not add a verdict of "valid" or
"invalid" here. Facts only.

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## REPORT AND GATE PIPELINE

One path from proof to delivery. Every skill in it names the next, so a finished draft never sits idle.

```text
evidence -> verification-gate -> triage-validation -> triage-audit -> report-director
  -> platform skill (hackerone-report | bugcrowd-report | redteam-report-template | zendesk-report)
  -> evidence-pack -> hostile-gate-runner -> sandbox-triager-mock-run -> hostile-gate-judge
  -> report-lifecycle -> ready_for_operator_review -> operator files
  -> submitted/open -> operator decision -> submitted/decided
```

| Stage | Owner | Produces |
| proof | `verification-gate` | a claim that survives falsification |
| validity | `triage-validation` | in scope, not a duplicate, worth a report |
| readiness | `triage-audit` | the ranked ready set |
| authoring | `report-director` | the base report, no length limit |
| platform | the platform skill | fields, caps, severity model |
| package | `evidence-pack`, `evidence-hygiene` | a self-contained, redacted zip |
| run | `hostile-gate-runner` | the gate sequenced end to end |
| execute | `sandbox-triager-mock-run` | a clean-room run, twice, plus the control |
| judge | `hostile-gate-judge` | the two verdicts |
| the bundle passed and must enter the operator queue | `report-lifecycle` |
| stop | operator | filing |

Hub linkage: each stage writes a node, not a paragraph. The report is a **leaf** that links the findings it covers (`[[Work Hub]] -> Target -> Report`), the package is an evidence node, and the verdict is recorded against the report. `obsidian-memory` owns the nodes; a report with no finding link is a graph gap.

Planner linkage: every skill here writes its artifact under `state/` and names `next_skill`, so `plan_next.py` can dispatch the next stage without reading prose.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| report | the draft and its exact reproduction steps | what is being tested |
| bundle | evidence package, hashes, captures | what exists to check |
| engine state | gate runs, prior verdicts | what was already run |
| vault | `Reports/`, `Evidence/` | the leaf links |
| gates | operator input needed to run the repro | the unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Execution engine of the hostile gate.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |
| answer the hard questions | `hostile-gate-judge` |
| the gate that sequences this run | `hostile-gate-runner` |
## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## SCOPE AND RATE

- Authorized engagements only, inside declared scope.
- No denial of service, stress or volumetric testing.
- Space requests; record throttling rather than fighting it.
- Test only with accounts we own.
- Stop and record on repeated 5xx.

## HANDOFF

Pass the evidence bundle to `hostile-gate-judge`. If the bundle contains P0 defects, the
mock triager will almost certainly reject; your job is to make the rejection specific, not
to prevent it.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report
  link with the program or any third party.
- This engine runs reproduction only. It does not file, and it does not mutate production
  state.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hostile-gate-judge` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
