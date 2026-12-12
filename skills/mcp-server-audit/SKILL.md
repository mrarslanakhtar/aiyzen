---
name: mcp-server-audit
part: test
description: "Pointer only. Superseded by `hunt-mcp-security`, which owns this job. Kept so old references resolve: load `hunt-mcp-security` instead."
author: unknown (harness-local), Muhammad Arslan Akhtar (aiyzen wrapper)
license: MIT
platforms: [linux]
upstream: harness-local
superseded_by: hunt-mcp-security
---

# mcp-server-audit: superseded

This skill duplicated `hunt-mcp-security`. It audited the same surface: tool poisoning, over-privileged tools, path traversal in file tools, command injection, SSRF in fetch tools and missing approval gates. `hunt-mcp-security` is the native owner.

## MISSION

Do not use this file as the playbook. Load `hunt-mcp-security`.

## IRON RULES

1. One job, one skill: `hunt-mcp-security` owns it.
2. If a prompt names `mcp-server-audit`, load `hunt-mcp-security` and continue.
3. Do not re-add a second skill for the same job.

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| P1 | recognise this stub | acknowledged |
| P2 | load `hunt-mcp-security` | loaded |
| P3 | follow that skill's router | next skill named |

## SEVERITY

Not defined here. Severity follows the asset reached, per `total-kill`.

## OUTPUT

None. `hunt-mcp-security` defines its own artifacts.
