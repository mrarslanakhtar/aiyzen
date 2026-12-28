---
name: verification-gate
description: "Formal proof gate before a finding is reported. Checks mechanism, reachability, security property violation, impact, prerequisites, evidence, falsification, duplicate and freshness, and returns PASS or a defect list with an owning skill. Use between triage-validation and report-director."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: verification
---

# verification-gate: prove it or send it back

## MISSION

Decide whether a finding is ready for the report. A finding passes only when every proof element is demonstrated, not assumed. A failed element names the skill that must fix it.

The output is a gate result, PASS or a defect list.

## WHEN TO USE

- After `triage-validation` and after `escalation-attempts` / `chain-hunt`.
- Before `report-director` or `hostile-gate-runner`.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

## IRON RULES

1. **Label every claim.** Observed, derived, inferred, hypothetical, unverified.
2. **Proof is separate from confidence.** A high confidence guess is still a guess.
3. **No silent upgrade.** Repetition and documentation do not upgrade evidence.
4. **Every defect names an owner.** No defect without a skill to fix it.
5. **One weak element fails the gate.**

## DEPTH CONTRACT

### Proof elements

| Element | Question | Pass condition |
|---|---|---|
| Mechanism | What fails, exactly? | Reproduced or source-proven |
| Reachability | Can the required actor reach the state? | Request or step shown |
| Property | Which security property breaks? | Named and tied to the control |
| Semantic validity | Does the claim mean what the spec, field or VRT variant says it means? | Field definition, input format, object class and variant property checked against the source |
| Impact | What asset, privilege or tenant is affected? | Demonstrated, not assumed |
| Prerequisites | What must the attacker have? | Classified, unprivileged when claimed |
| Evidence | Request, response, timestamp, environment? | Reproducible from disk |
| Falsification | Was the best refutation attempted? | Attempted and survived |
| Duplicate | Same root cause elsewhere? | Checked against the finding set |
| Freshness | Is the evidence current? | Re-checked at session start |

### Demonstration actions

For each headline claim, run the action and keep the artifact. The word in the report must point to the artifact.

| Claim | Action to run | Artifact |
| Data read | open the view and read the rows | screenshot or saved text |
| Download | fetch the attachment | file on disk with size |
| Bypass | request the protected route without the control | response body |
| Lockout | enrol the factor, log out, log in | failed login capture |
| Identity claim | sign up and list the tickets | identity table |

If the artifact is missing, the claim is inferred, not demonstrated.

### Semantic validity checks (measurement is not interpretation)

A claim can reproduce to the byte and still be wrong because the interpretation is wrong. Before the gate passes, answer these against the source, not from memory:

| Check | Question | Fails when |
| Field definition | Does the spec define the field the way the claim assumes? | `original_amount` called "the requested amount" when the spec says amount including fees or initial before conversion |
| Input validity | Is the input in the format the spec requires? | 25.005 EUR called a rounding bug when amounts carry the currency-exponent decimals (EUR 2) |
| Object class | Is the object a real, freshly created object, not a seeded demo or preview fixture? | An "immortal" page that `preview_tokens` dispenses with `is_demo: true` |
| Variant property | Does the object possess the literal property of the VRT variant? | "Iterable Object Identifiers" used for a random 128-bit bearer |
| Route existence | Does the route exist in the spec, or does a fabricated route return the same error? | A 401 on a guessed route read as an access-control wall |
| True anonymity | Do the "anonymous" probes carry no auth headers? | A signed own-key read framed as anonymous |

If any check is unresolved, the finding is not PASS; it is a defect owned by `bugcrowd-report` (variant and field) or by the hunter (input and object class).


### Gate result

- `PASS`: all elements green.
- `FAIL`: one or more defects.
- Before any PASS, run the **HOSTILE PRE-FILING QUESTIONNAIRE** (12 questions) in `triage-validation`: a finding that cannot answer all 12 with evidence is not PASS.

### Defect format

```text
element	severity	description	owner_skill	next_action
```

## GATES

| Gate | Signal | Action |
| A | a claim is inferred or hypothetical | send to the owner skill to observe it |
| B | impact is stated but not shown | send to `escalation-attempts` |
| C | evidence is stale | re-run and refresh |
| D | same root cause as another finding | merge, keep one |
| E | all elements pass | PASS to report |

## OUTPUT

```text
audit/verification_gate_<finding_id>.tsv
audit/verification_gate_result.md
```

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| claim | finding, request, response, control | what must be proven |
| engine state | `state/verification/`, retest log | what was run |
| vault | `Evidence/`, `Reports/` | the proof on record |
| scope | program rules, exclusions | whether it counts |
| repro | clean run notes, environment delta | reproducibility |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the formal proof gate: mechanism, reachability, security property, impact, prerequisites, evidence, falsification, duplicate and freshness.

**It does not:** escalate (`escalation-on-landing`), chain (`chain-hunt`), or package the evidence (`evidence-pack`).

| If the gap is | Load |
|---|---|
| the mechanism is not yet proven | `escalation-on-landing`, `escalation-attempts` |
| the impact needs a chain | `chain-hunt` |
| proof exists but the evidence package is thin | `evidence-pack`, `evidence-hygiene` |
| duplicate or scope doubt | `triage-validation`, `triage-audit` |
| something untested is undermining the proof | `what-did-imiss` |
| gate passed, write the report | `report-director` |
| the kill is not finished | `total-kill` |
| the proof should be a node with its evidence | `obsidian-memory` |
| the gate passed, write the report | `report-director` |

**Planner output:** `state/verification/<finding>.json` with the nine gate answers and `verdict`, plus `next_skill` when it fails.

## GATE VOCABULARY (single source)

Emit exactly one: `PASS | FAIL-defect | DUPLICATE | OUT-OF-SCOPE | NEEDS-EVIDENCE`, with `{verdict, owner_skill, reopen}`. No other wording; a Medium that cannot escalate routes to parking, not PASS.

## HANDOFF

- Fix mechanism or reachability -> the matching `hunt-*` skill.
- Fix impact -> `escalation-attempts`.
- Fix evidence -> `evidence-pack`.
- Report -> `report-director`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
