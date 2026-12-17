---
name: hunt-binary-apps
part: test
description: "Exploit binary app surfaces recovered by recon-binary-apps: exported Android components + intent injection, iOS URL schemes/universal links, WebView bridges, deep-link auth bypass, hardcoded keys, and pinning bypass for API replay. Use after recon-binary-apps; deep API replay of the recovered endpoints."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-binary-apps: exploit the app, not just read it

## MISSION
Turn recovered app artifacts into findings: an exported activity that takes a URL, a deeplink that
skips auth, a WebView bridge, a hardcoded key that works. Static mine gives leads; runtime + API replay
proves them.

## IRON RULES
1. Static leads first (manifest/plist); confirm on device/emulator or API replay.
2. Exported component = entry point: intent/fragment/args injection.
3. Deeplink that reaches authed screens without login = auth bypass.
4. WebView `addJavascriptInterface` + loadable URL = bridge abuse.
5. Pinning bypass only to replay the API (frida/objection), then test API classes.
6. Evidence to disk + hub.

## DEPTH CONTRACT
- L1 static entry points -> L2 deeplink/exported test -> L3 WebView/bridge -> L4 key/API replay -> L5 impact -> L6 route/feed.
- Exhaustion: every exported component + deeplink tried; API replayed; two passes no new entry.

## TOOL MAP
| Tool | Use |
|---|---|
| adb (device/emulator) | am start, intent injection |
| frida/objection | pinning bypass, hook |
| jadx/apktool | static entry points |
| mitmproxy/Burp | API replay |
| plutil/plist | iOS schemes |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | exported activity takes url | intent injection test |
| B | deeplink -> home without login | auth bypass |
| C | WebView loads attacker URL | bridge/XSS |
| D | key works | hunt-secrets-config |
| E | pinning blocks | frida bypass then API |

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| key exploitation | `hunt-secrets-config` |
| deeplink/OAuth | `hunt-oauth`, `identity-impersonation` |
| mobile API authz | `hunt-mobile-api` |
| runtime workflow | `mobile-pentest`, `apk-redteam-pipeline`, `ios-redteam-pipeline` |
| confirm | `escalation-on-landing`, `chain-hunt` |
| formal proof before report | `verification-gate` |
| a C1 path from these assets | `total-kill` |

**Planner output:** `state/tests/hunt-binary-apps/results.jsonl`, rows `surface,test,result,confidence,next_skill`.
## INPUTS
| Source | Take | Why |
|---|---|---|
| recon-binary-apps | urls/deeplinks/components | entry points |
| device/emulator | runtime | confirm |

## OUTPUT
```
state/tests/hunt-binary-apps/{report.md,report.json,results.jsonl,raw/}
```

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
