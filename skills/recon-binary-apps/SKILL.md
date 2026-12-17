---
name: recon-binary-apps
part: recon
description: "Acquire and mine EVERY binary app surface - Android APK, iOS IPA, desktop (Electron/Tauri/native). Decompile, extract base URLs, API paths, deeplinks, hardcoded keys/secrets, pinned certs, Firebase/Supabase, deep-link auth hooks, and feed app nodes + endpoints to AIYZEN-HUB. Use whenever the program lists mobile/desktop apps or an APK/IPA/bundle URL surfaces."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# recon-binary-apps: the app is surface too

## MISSION
Turn every binary (APK/IPA/desktop) into endpoints, deeplinks, secrets and app-nodes. The web never
calls the app's `/api/internal`, never exposes the deeplink scheme, never ships the hardcoded key.

## IRON RULES
1. Acquire from the official store first; store artifact + version on disk (`raw/`).
2. Decompile fully (jadx/apktool/asar/plist); raw grep is not a mine.
3. Every base URL + path -> `state/apps/<app>/urls.txt`; every host -> `state/known.txt`.
4. Secrets are capability: verify or route (Firebase/Supabase/Stripe/Google/QuickNode).
5. Deeplinks/universal links are auth surface -> `hunt-oauth`/`identity-impersonation`.
6. Write report+raw to disk; then feed the hub.

## DEPTH CONTRACT
- L1 acquire -> L2 manifest/plist deeplinks -> L3 base urls/paths -> L4 secrets -> L5 SDK/backend graph -> L6 feed.
- Exhaustion: apk/ipa/desktop all mined; every URL deduped; two passes no new host/secret.

## TOOL MAP
| Tool | Use |
|---|---|
| apktool/jadx | APK decode/source |
| apkleaks / pattern scan | secrets (apkleaks can 0-byte; fallback grep) |
| unzip/strings | native libs, assets, certs |
| apkanalyzer/aapt | package, sdk |
| ipatool / itunes lookup | IPA acquire/metadata |
| plutil / plistlib | iOS Info.plist, URL schemes, ATS |
| class-dump / strings | iOS classes |
| asar / npx asar | Electron desktop |
| frida/objection | runtime pinning/storage (optional) |

## PIPELINE (per app)
```bash
A="state/apps/${APP:-app}"; mkdir -p "$A/raw"
apktool d -f app.apk -o "$A/apktool"; jadx -d "$A/jadx" app.apk
grep -rhoE 'https?://[^"'\'' ]+' "$A/jadx" | sort -u > "$A/urls.txt"
grep -riE 'api_key|secret|token|bearer|firebase|supabase|quicknode|amazonaws|AIza' "$A/jadx" "$A/apktool" > "$A/secrets.txt"
grep -iE 'android:scheme|android:host|android:exported' "$A/apktool/AndroidManifest.xml" > "$A/deeplinks.txt"
strings -n 6 "$A"/raw/lib/**/*.so 2>/dev/null | grep -E 'https?://|wss?://' >> "$A/urls.txt"
```

## OUTPUT
```
state/apps/<app>/{urls.txt,secrets.txt,deeplinks.txt,jadx/,apktool/,raw/}
state/apps.json                app nodes (platform,version)
state/tests/recon-binary-apps/{report.md,report.json,raw/}
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| app hosts mapped like web | `asset-harvest` |
| endpoints/params deeper | `url-js-harvest`, `js-endpoint-mining` |
| deeplink/OAuth test | `hunt-oauth`, `identity-impersonation` |
| runtime pinning | `mobile-pentest`, `apk-redteam-pipeline` |
| secrets exploitation | `hunt-secrets-config` |

**Planner output:** `state/tests/recon-binary-apps/results.jsonl`, one row with `surface`,`result`,`confidence`,`next_skill`.
| a C1 path from these assets | `total-kill` |

## INPUTS
| Source | Take | Why |
|---|---|---|
| program apps | package ids | acquire |
| store/APK URL | build | artifact |
| prior recon | known hosts | dedupe |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | APK/IPA unavailable | record sources tried as gap |
| B | base URL staging | map, label OOS if demo/test/dev |
| C | secret found | verify -> hunt-secrets-config |
| D | deeplink skips auth | -> hunt-oauth |
| E | new host | re-enter asset-harvest |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
