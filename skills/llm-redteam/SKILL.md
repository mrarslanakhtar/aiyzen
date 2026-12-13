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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "$AIYZEN_ROOT"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **hub-lead-nodes (auto: ALL hub backends)** - before yielding, run `python3 "$AIYZEN_ROOT"/scripts/hub_all.py --target <t>`. It aggregates leads into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and then synchronizes EVERY hub backend from that one data set: the Obsidian vault mirror, the custom `lead_hub.html` graph app, the HackMap workspace, and the Neo4j ingest+attack-path queries. Every hub stays in sync, none drifts. Every 5 test rounds the loop re-runs it and launches chase subagents; no lead stays only in chat.
3. **Next owner** - `hunt-llm-ai` receives this skill's output as its input. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`) in `state/`, not on prose.
