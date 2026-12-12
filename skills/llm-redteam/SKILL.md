---
name: llm-redteam
part: test
description: "Pointer only. Superseded by `hunt-llm-ai`, which owns this job. Kept so old references resolve: load `hunt-llm-ai` instead."
author: unknown (harness-local), Muhammad Arslan Akhtar (aiyzen wrapper)
license: MIT
platforms: [linux]
upstream: harness-local
superseded_by: hunt-llm-ai
---

# llm-redteam: superseded

This skill duplicated `hunt-llm-ai`. It covered the same ground: prompt injection, indirect injection, guardrail bypass and system-prompt leak. `hunt-llm-ai` is the native owner and also carries platform-specific agent and MCP cases.

## MISSION

Do not use this file as the playbook. Load `hunt-llm-ai`.

## IRON RULES

1. One job, one skill: `hunt-llm-ai` owns it.
2. If a prompt names `llm-redteam`, load `hunt-llm-ai` and continue.
3. Do not re-add a second skill for the same job.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise this stub | acknowledged |
| P2 | load `hunt-llm-ai` | loaded |
| P3 | follow that skill's router | next skill named |

## SEVERITY

Not defined here. Severity follows the asset reached, per `total-kill`.

## OUTPUT

None. `hunt-llm-ai` defines its own artifacts.
