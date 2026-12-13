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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "$AIYZEN_ROOT"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **hub-lead-nodes (auto: ALL hub backends)** - before yielding, run `python3 "$AIYZEN_ROOT"/scripts/hub_all.py --target <t>`. It aggregates leads into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and then synchronizes EVERY hub backend from that one data set: the Obsidian vault mirror, the custom `lead_hub.html` graph app, the HackMap workspace, and the Neo4j ingest+attack-path queries. Every hub stays in sync, none drifts. Every 5 test rounds the loop re-runs it and launches chase subagents; no lead stays only in chat.
3. **Next owner** - `js-endpoint-mining` receives this skill's output as its input. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`) in `state/`, not on prose.
