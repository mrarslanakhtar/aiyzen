---
name: hostile-gate-runner
part: triager-audit
description: "Final hostile gate before a draft is delivered, and the orchestrator of the hostile triage pair. It sequences sandbox-triager-mock-run to produce an isolated evidence bundle, then hostile-gate-judge to answer the hard-question battery and return the two headline verdicts: would this report be accepted as valid, and can it be reproduced exactly. A failed gate loops back to the owner and returns to this gate before delivery. Use after report-director and before READY_FOR_OPERATOR_REVIEW."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hostile-gate-runner: the final gate (orchestrator)

## MISSION

Be the reviewer who does not trust the author. This gate does the judgment itself; the
heavy lifting is done by two specialist skills:

- `sandbox-triager-mock-run` builds a clean isolated sandbox and produces the evidence
  bundle: what was run, what returned, what matched, what drifted, what is missing.
- `hostile-gate-judge` consumes that bundle and answers the hard-question battery in a
  skeptical first-person voice, returning the two headline verdicts.

Your job as orchestrator is to run them in order, enforce the loop-back, and stop the draft
at READY_FOR_OPERATOR_REVIEW. You never file.

The gate ends with one question: **Is this total kill?** A report that reaches total
control, total data, or total money gets an unconditional yes, with the path shown.

## IRON RULES

1. **Sequence, do not skip.** Always run `sandbox-triager-mock-run` first. A verdict
   without a sandbox run is a guess.
2. **Evidence before opinion.** The mock triager answers from the bundle, not from the
   author's world.
3. **The two headline questions are mandatory.** H1: would a hostile mock triager accept
   this as valid? H2: can it be reproduced exactly? Both must be answered with evidence.
4. **A clean sandbox is mandatory.** No author caches, no global aliases, only declared
   dependencies.
5. **Reproduce literally, twice, with the negative control.** A guess is a defect.
6. **Severity cannot exceed the demonstrated impact.**
7. **Summary and Impact are the backbone.** If they are weak, the report fails.
8. **Defects are owned.** Every defect names the skill that must fix it.
9. **No PASS on a defect you did not test.** "Looks fine" is not a result.
10. **The operator files.** On PASS the runner calls `report-lifecycle promote`, which moves the bundle to `ready_for_operator_review`; the gate never files and never invents a submission.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| G1 run engine | invoke `sandbox-triager-mock-run`, get the evidence bundle | bundle exists |
| G2 judge | invoke `hostile-gate-judge` on the bundle | battery answered |
| G3 headline | confirm H1 and H2 are answered with evidence | verdicts stated |
| G4 route | PASS: `report-lifecycle promote` and hand over the ready bundle; FAIL: back to the owning skill | every P0/P1 has an owner and a ready bundle exists on PASS |
| G5 re-gate | after fixes, rerun the engine from a fresh sandbox | PASS or repeat |

## GATES

| Gate | Signal | Action |
| 0 | Scope or excluded class not checked | FAIL, quote the scope and the exclusion line before any other gate |
| A | Report cannot be read without the chat | FAIL, self-containment defect |
| B | No sandbox run was performed | FAIL, run `sandbox-triager-mock-run` first |
| C | Package has no checksums or a file is missing | FAIL, `evidence-pack` |
| D | A step has no expected observation | FAIL, owning skill |
| E | Negative control succeeds too | FAIL, evidence does not prove the claim |
| F | Impact is asserted without numbers | FAIL, `report-director` |
| G | Severity exceeds the demonstrated path | FAIL, `report-director` |
| H | Summary or Impact is a wall of text | FAIL, platform standard |
| I | Nearest duplicate is not addressed | FAIL, `report-director` |
| J | H1 or H2 is missing | FAIL, `report-director` |
| K | Any fix touches a claim | re-gate from a fresh sandbox, not from the changed sentence |
| L | A chain or report is not proven end to end | FAIL, proof defect, tester skill |
| M | Every claim is accepted, nothing rejected | run the agreement audit and add a counter-hypothesis |
| N | Only P2/P3 notes remain | PASS WITH NOTES |
| O | Zero P0/P1 and notes resolved or justified | PASS |
| P | Data-disclosure claim has no public-counterpart control (same data on the vendor's own public page/docs/API) | FAIL, route to `sandbox-triager-mock-run` / author: add the public counterpart URL + response and the differential |
| Q | Leaked-credential claim does not show what the credential unlocked (or has no anonymous/bogus-credential control) | FAIL, route to `triage-validation` question 3 |
| R | A precondition the attacker must already hold (session, token, role, victim interaction, second account) is assumed, not demonstrated | FAIL; cap the severity at the demonstrated floor and mark it a chain link, not a standalone report |
| S | The report is not real/genuine: documented or intended behaviour, public-by-design value (public counterpart identical), public client credential, demo/preview fixture, or a claim the evidence does not support | FAIL, route to `triage-validation` HOSTILE PRE-FILING QUESTIONNAIRE and `verification-gate`; fix the claim, not the wording |
| T | CVSS vector/score inconsistency or an inflated band | P3 note only (fix while editing; never the reason to reject a genuine finding) |
| U | Voice/language fails: first-person singular (`I/my/mine/me`), hedge words, passive or defensive framing, AI tell phrases, AI-work signals (bold lead-ins, repeated `verbatim`, meta disclaimers, hedged intent inference, `harness` / `expected observation` labels), or Summary/Impact do not open with the most powerful sentence | FAIL, rewrite with `report-director`; run `report_semantic_scan.py` and `hostile_gate.py` |
| V | Not a triager-facing single document: internal references (`state/tests/...`, `01_recon/...`, `/home/...`, `evidence/...`, `F123`, `finding #123`, `PoE`, `binding`, `ARTEX`, `AIYZEN`, `hostile gate`, `ready_for_operator_review`), internal-memo feel, or any dependency on an external file/attachment/link | FAIL, rewrite with `report-director` with everything embedded |

## SEVERITY

| Level | Meaning |
|---|---|
| P0 | Cannot reproduce |
| P1 | Claim unsupported |
| P2 | Report is not self-contained |
| P3 | Presentation |

A PASS requires zero P0 and zero P1. P2 blocks PASS unless justified. P3 are notes.

## OUTPUT

```text
audit/hostile-<finding-id>.md      human verdict and defects
audit/hostile-<finding-id>.json    machine verdict and defect list
audit/hostile-gate.tsv             one row per gate: pass, fail, reason
```

The headline verdicts (H1 accept as valid, H2 reproduce exactly) come from
`hostile-gate-judge` and are copied into the gate output.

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
| promote | `report-lifecycle` | moves the bundle to `ready_for_operator_review` only when every gate passed |
| stop | operator | filing |

Hub linkage: each stage writes a node, not a paragraph. The report is a **leaf** that links the findings it covers (`[[Work Hub]] -> Target -> Report`), the package is an evidence node, and the verdict is recorded against the report. `obsidian-memory` owns the nodes; a report with no finding link is a graph gap.

Planner linkage: every skill here writes its artifact under `state/` and names `next_skill`, so `plan_next.py` can dispatch the next stage without reading prose.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| report | the draft and its exact reproduction steps | what is being tested |
| bundle | `dist/<finding-id>/` + `SHA256SUMS.txt` | the package to reproduce from |
| sandbox run | `audit/sandbox-run-<finding-id>.json` | the execution this gate sequences |
| gate record | `audit/hostile.json`, `audit/hostile-gate.tsv`, `audit/hostile-<finding>.json` | the verdict trail the lifecycle reads |
| engine state | gate runs, prior verdicts | what was already run |
| vault | `Reports/`, `Evidence/` | the leaf links |
| gates | operator input needed to run the repro | the unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Final hostile gate before a draft is delivered, and the orchestrator of the hostile triage pair.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| coverage gap suspected | `what-did-imiss`, `expansion-loop` |
| ready to write | `report-director` |
| the campaign is stalled or drifting | `total-kill`, `campaign-autopilot` |
| role or orchestration question | `agent-roles` |
| execute the reproduction in isolation | `sandbox-triager-mock-run` |
| judge the bundle | `hostile-gate-judge` |
| the verdict should be a node | `obsidian-memory` |
## AGGRESSION HOOK

An audit that finds nothing is itself a claim requiring evidence. Name what was checked, what was skipped, and why. A clean surface with no test list is a miss.

**Planner output:** `state/audit/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF

A PASS goes to the operator with the package and the hostile report. A FAIL goes to the
owning skill named in the defect row. The author fixes, rebuilds the package, and returns
to `sandbox-triager-mock-run` for a fresh sandbox run. The report is not delivered until
the gate passes.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report
  link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at
  READY_FOR_OPERATOR_REVIEW.
- This gate approves a draft. It does not file it.

## BOUNDARY

Sequences the gate: hands the report to `sandbox-triager-mock-run`, which builds the sandbox and runs the reproduction, then hands its bundle to `hostile-gate-judge`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
