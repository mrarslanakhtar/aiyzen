---
name: hostile-triager
part: triager-audit
description: "Pointer only. Renamed to `hostile-gate-runner`: the old name did not say which role it played. Load `hostile-gate-runner` instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
superseded_by: hostile-gate-runner
---

# hostile-triager: renamed

The old name described a mock triager; the skill actually runs the gate, so it is now `hostile-gate-runner`.

## MISSION

Load `hostile-gate-runner`. This stub exists so old references still resolve.

## IRON RULES

1. One role, one name: `hostile-gate-runner`.
2. If a prompt names `hostile-triager`, load `hostile-gate-runner` and continue.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise the rename | acknowledged |
| P2 | load `hostile-gate-runner` | loaded |
| P3 | follow its gate | verdict |

## SEVERITY

Not defined here.

## OUTPUT

None. `hostile-gate-runner` defines the verdict artifacts.
