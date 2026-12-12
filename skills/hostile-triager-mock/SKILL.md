---
name: hostile-triager-mock
part: triager-audit
description: "Pointer only. Renamed to `hostile-gate-judge`: the old name did not say which role it played. Load `hostile-gate-judge` instead."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
superseded_by: hostile-gate-judge
---

# hostile-triager-mock: renamed

The old name buried the role. It is the judge that answers the hard-question battery, so it is now `hostile-gate-judge`.

## MISSION

Load `hostile-gate-judge`. This stub exists so old references still resolve.

## IRON RULES

1. One role, one name: `hostile-gate-judge`.
2. If a prompt names `hostile-triager-mock`, load `hostile-gate-judge` and continue.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise the rename | acknowledged |
| P2 | load `hostile-gate-judge` | loaded |
| P3 | follow its gate | verdict |

## SEVERITY

Not defined here.

## OUTPUT

None. `hostile-gate-judge` defines the verdict artifacts.
