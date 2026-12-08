---
name: escalation-attempts
description: "Log and drive every escalation attempt for a finding so low and medium bugs are pushed toward their strongest reachable impact before the report. Tracks each attempt, the premise changed, the result, and the next best escalation. Use after a finding is confirmed and before chain-hunt or verification-gate. 中文触发词：升级尝试、提权、影响放大、escalation"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
---

# escalation-attempts: push every finding upward

## MISSION

Turn a confirmed primitive into the strongest evidence-supported impact. A finding is not done when it reproduces. It is done when every credible escalation line has been tried, recorded, and either confirmed or falsified.

The output is a ledger of attempts per finding, with the best reachable impact and the reasoning that closed the weaker lines.

## WHEN TO USE

- A finding is confirmed but the impact looks Low or Medium.
- A chain is suspected but not yet built.
- Before `chain-hunt`, `verification-gate`, or any report.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **One row per attempt.** Every attempt records the premise, the test, the result, and the next question.
2. **Mutate one dimension at a time.** Caller, state, entry point, parameter, timing, role, asset, dependency, order, trust assumption.
3. **Escalate the capability, not the wording.** Read, write, impersonate, privilege, admin, system. Single asset, account, tenant, multi-tenant, global.
4. **No escalation without evidence.** A hypothetical stronger impact is a hypothesis, not a row result.
5. **Stop at bounded exhaustion, not at the first success.** Record why the remaining lines are closed.

## DEPTH CONTRACT

### Stage 1: baseline

- State the current confirmed impact, severity, and the exact primitive.
- List the value dimensions: asset, identity, privilege, tenant, persistence, repeatability.

### Stage 2: escalation lines

For each line, ask and test:

1. **Lower prerequisite.** Can an unprivileged or unauthenticated actor reach the same state?
2. **Broader asset.** Does the primitive reach another object, user, tenant or brand?
3. **Higher privilege.** Does the claimed identity inherit a role or scope?
4. **Alternate entry.** Does another endpoint or method skip the control?
5. **State change.** Can the result be made persistent, repeatable, or self-reinforcing?
6. **Control removal.** Does the primitive disable another control, such as a factor, a check, or a review?
7. **Chain input.** Can the output of this finding be the input of another?

### Stage 3: verdict per line

- `confirmed`, `falsified`, `blocked`, `inferred`.
- Record the evidence path.

### Stage 4: select the strongest

- Write the best reachable impact with the exact evidence.
- Note the one-more-level question that remains open.

## LEDGER

```text
finding_id	line	premise_changed	test	result	evidence	next_question	priority
```

Result values: `confirmed`, `falsified`, `blocked`, `inferred`.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | Finding is Low or Medium | run at least five escalation lines |
| B | A role or scope exists | test privilege inheritance |
| C | A second tenant or brand exists | test cross-boundary reach |
| D | A factor or check exists | test control removal |
| E | A chain partner exists | hand to chain-hunt |
| F | All lines closed | record bounded exhaustion and move to verification |

## OUTPUT

```text
audit/escalation_<finding_id>.tsv
audit/escalation_summary.md
```

## HANDOFF

- Chain construction -> `chain-hunt`.
- Formal proof -> `verification-gate`.
- Report -> `report-director`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.
