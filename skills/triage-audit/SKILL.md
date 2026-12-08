---
name: triage-audit
description: "Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decides the ready set. Distinct from hostile-triager, which reads only a report draft; this audits the whole finding set and the campaign state. Use after validation and before report-director. 中文触发词：分流、审计、去重、优先级、triage"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: triager-audit
---

# triage-audit: decide what actually ships

## MISSION

Audit the whole finding set, not one report. Remove duplicates, confirm scope and policy status, check evidence completeness, sanity-check severity, and hand a short ready set to the report stage.

The output is a triage verdict per finding and one ready set.

## WHEN TO USE

- After `verification-gate` passes on several findings.
- Before `report-director` and `hostile-triager`.
- At the end of each campaign round.

## IRON RULES

1. **Root cause first.** Deduplicate by root cause, state transition and affected code path, not by title.
2. **Scope is a gate.** Out-of-scope findings are recorded and dropped, not argued.
3. **Severity after reachability.** Never lock severity before escalation is finished.
4. **Evidence is binary.** Complete or incomplete, never partial.
5. **The ready set is short.** Prefer one Critical over many weak rows.

## DEPTH CONTRACT

### Stage 1: inventory

- Load all findings from the canonical state store.

### Stage 2: dedupe

- Classify each pair: exact, same root cause, different instance, related but distinct, distinct.
- Merge exact and same root cause.

### Stage 3: score

- Scope, policy, reachability, impact, evidence, duplicate risk, freshness.

### Stage 4: decide

- `ready`, `needs-work`, `hold`, `drop`.

## VERDICT

```text
finding_id	duplicate_of	scope	policy	severity	evidence	decision	owner
```

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | same root cause | merge into one finding |
| B | out of scope | record and drop |
| C | incomplete evidence | send to `evidence-pack` |
| D | severity not escalation-checked | send to `escalation-attempts` |
| E | ready | hand to `report-director` |

## OUTPUT

```text
audit/triage_verdict.tsv
audit/ready_set.md
```

## HANDOFF

- Report -> `report-director`.
- Final hostile read -> `hostile-triager`.
- Missed surface -> `what-did-imiss`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.
