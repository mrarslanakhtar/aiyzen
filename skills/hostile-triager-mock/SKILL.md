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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "$AIYZEN_ROOT"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **hub-lead-nodes (auto: ALL hub backends)** - before yielding, run `python3 "$AIYZEN_ROOT"/scripts/hub_all.py --target <t>`. It aggregates leads into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and then synchronizes EVERY hub backend from that one data set: the Obsidian vault mirror, the custom `lead_hub.html` graph app, the HackMap workspace, and the Neo4j ingest+attack-path queries. Every hub stays in sync, none drifts. Every 5 test rounds the loop re-runs it and launches chase subagents; no lead stays only in chat.
3. **Next owner** - `hostile-gate-runner` receives this skill's output as its input. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`) in `state/`, not on prose.
