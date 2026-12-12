---
name: escalation-ladders
description: "Pointer only. Superseded by escalation-on-landing, which now owns the per-class escalation ladders, the capability lattice, the recursive loop discipline and the ledger contract. Kept so old references resolve: load escalation-on-landing instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
superseded_by: escalation-on-landing
---

# escalation-ladders: superseded

This skill merged into **`escalation-on-landing`**. The ladders, the loop protocol and the ledger live there now, in one file, so they cannot drift apart.

## MISSION

Do not use this file as the playbook. Load `escalation-on-landing` and follow its class matrix. This stub exists only so that older dispatches, notes and cross-references that name `escalation-ladders` still resolve to a direction.

## IRON RULES

1. One source of truth for escalation: `escalation-on-landing`.
2. Do not copy ladders out of that skill into a new file. Add them there.
3. If you are reading this because a prompt told you to, the correct action is to load `escalation-on-landing` and continue.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| P1 | see this stub is superseded | acknowledged |
| P2 | load `escalation-on-landing` | loaded |
| P3 | run its depth contract E1 to E7 | ledger row set |

## SEVERITY

Not defined here. Severity rules live in `escalation-on-landing`.

## OUTPUT

```text
none — this skill produces no artifacts
```

All outputs are defined by `escalation-on-landing`.
