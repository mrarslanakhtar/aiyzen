---
name: kill-shot
description: "Pointer only. Superseded by total-kill, which now owns the terminal-asset taxonomy, the seven kill criteria, the kill score, depth-first sequencing, the kill graph, gate-breaking and the hostile reproduction gate. Kept so old references resolve: load total-kill instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: notes
superseded_by: total-kill
---

# kill-shot: superseded

This skill became **`total-kill`**. The old version ranked three leads and re-planned, which produced breadth rather than a proven path. The replacement defines what a kill actually is and drives one path to a terminal asset.

## MISSION

Do not use this file as the playbook. Load `total-kill` and run its depth contract K1 to K7.

## IRON RULES

1. One source of truth for kill work: `total-kill`.
2. A primitive is a hop, not a kill. Do not report an SSRF, a file write or a replay as the end state.
3. If a prompt names `kill-shot`, load `total-kill` and continue.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| P1 | recognise this stub as superseded | acknowledged |
| P2 | load `total-kill` | loaded |
| P3 | run K1 to K7 with the seven criteria | ledger row |

## SEVERITY

Not defined here. Severity follows the asset actually reached, per `total-kill`.

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## ROUTING AND BOUNDARY

**This skill owns:** Pointer only.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the vault needs a refresh | `obsidian-memory` |
| the campaign needs a next path | `total-kill` |
| a finding landed | `escalation-on-landing` |

## AGGRESSION HOOK

Notes are the memory the next session reads. Record the decision and the reason, not the activity.

**Planner output:** `state/notes/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## SCOPE AND RATE

- Authorized engagements only, inside declared scope.
- No denial of service, stress or volumetric testing.
- Space requests; record throttling rather than fighting it.
- Test only with accounts we own.
- Stop and record on repeated 5xx.

## OUTPUT

```text
none — this skill produces no artifacts
```

All outputs are defined by `total-kill`.
