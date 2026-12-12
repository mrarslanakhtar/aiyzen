---
name: jsmax
part: test
description: "Pointer only. Superseded by `js-endpoint-mining`, which owns this job. Kept so old references resolve: load `js-endpoint-mining` instead."
author: unknown (harness-local), Muhammad Arslan Akhtar (aiyzen wrapper)
license: MIT
platforms: [linux]
upstream: harness-local
superseded_by: js-endpoint-mining
---

# jsmax: superseded

This skill duplicated `js-endpoint-mining`. It mined the same artifacts for the same purpose: endpoints, secrets and hidden APIs from JavaScript bundles. `js-endpoint-mining` is the native owner and covers source maps and chunk recursion too.

## MISSION

Do not use this file as the playbook. Load `js-endpoint-mining`.

## IRON RULES

1. One job, one skill: `js-endpoint-mining` owns it.
2. If a prompt names `jsmax`, load `js-endpoint-mining` and continue.
3. Do not re-add a second skill for the same job.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise this stub | acknowledged |
| P2 | load `js-endpoint-mining` | loaded |
| P3 | follow that skill's router | next skill named |

## SEVERITY

Not defined here. Severity follows the asset reached, per `total-kill`.

## OUTPUT

None. `js-endpoint-mining` defines its own artifacts.
