---
name: mobile-recon
part: recon
description: "Recon for mobile and desktop apps, not just the web. Acquire Android APK / iOS IPA / desktop bundle, decompile, and mine the API surface (base URLs, endpoints, deep links, websockets), secrets, pinned certs and exported components; feed every recovered host and endpoint back into asset-harvest and the engine as app nodes. Use whenever the program lists mobile or desktop apps, so a C1 born in the app has a node to originate from."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# mobile-recon: the app is attack surface too

## MISSION
Turn every in-scope Android, iOS and desktop app into hostnames, endpoints, deep
links, secrets and a mobile-specific lead list. The web recon stops at HTTP; the
app bundle leaks the API base, the staging host, the hardcoded key and the
deeplink scheme that never appear on the website.

## WHY IT MATTERS
A C1 that lives only in the app (an API the web never calls, a deeplink that skips
auth, a hardcoded token, a pinned-but-bypassable endpoint, an exported activity)
has no origin node unless this skill runs. Six apps in scope means six extra
surfaces.

## TOOL MAP
| Tool | Command | Role |
|---|---|---|
| apktool | `apktool d app.apk -o out/` | decode resources + manifest |
| jadx | `jadx -d out-java app.apk` | java/kotlin source |
| apkleaks | `apkleaks -f app.apk -o leaks.txt` | secrets in APK |
| aapt | `aapt dump badging app.apk` | package, version, sdk |
| apkanalyzer | `apkanalyzer manifest print app.apk` | manifest |
| unzip | `unzip -o app.apk -d raw/` | assets, libs, certs |
| strings | `strings -n 6 lib/**.so` | native lib strings |
| apkpure/apkmirror | web/`gplaycli` | APK acquisition |
| itunes lookup | `curl "https://itunes.apple.com/lookup?bundleId=ID"` | iOS metadata |
| ipatool | `ipatool download -b bundleid` | IPA acquisition |
| plutil | `plutil -p Info.plist` | iOS plist (or `plistutil`) |
| class-dump | `class-dump App` | iOS classes |
| frida / objection | `objection -g PKG explore` | runtime (pinning, storage) |
| asar | `npx asar extract app.asar out/` | Electron desktop |

## PIPELINE (per app)
```bash
APP=kraken; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}/state/apps/$APP"; mkdir -p "$O"
# 1 acquire: APK from apkpure/apkmirror/Play, IPA from ipatool, desktop from installer
# 2 decompile
apktool d "$APP.apk" -o "$O/apktool" 2>/dev/null
jadx -d "$O/jadx" "$APP.apk" 2>/dev/null
# 3 manifest: package, deeplinks, exported components
grep -iE 'intent-filter|android:scheme|android:host|android:exported|deep|deeplink' "$O/apktool/AndroidManifest.xml" > "$O/deeplinks.txt"
# 4 secrets + endpoints + base urls
apkleaks -f "$APP.apk" -o "$O/leaks.txt" 2>/dev/null
grep -rhoE 'https?://[a-zA-Z0-9._~:/?#@!$&*+,;=%-]+' "$O/jadx" 2>/dev/null | sort -u > "$O/urls.txt"
grep -rhiE 'api_key|apikey|secret|token|bearer|client_secret|password|firebaseio|amazonaws|googleapis' "$O/jadx" "$O/apktool" 2>/dev/null | head -200 > "$O/secret_hits.txt"
# 5 native libs + pinned certs
strings -n 6 "$O"/raw/lib/**/*.so 2>/dev/null | grep -E 'https?://|wss?://|\.(com|io|net|cloud)' | sort -u >> "$O/urls.txt"
# 6 feed hosts back
grep -oE '[a-z0-9.-]+\.[a-z]{2,}' "$O/urls.txt" | sort -u >> "${AIYZEN_CAMPAIGN:-$HOME/work/$D}/state/known.txt"
```

## iOS
```bash
plutil -p Payload/App.app/Info.plist > Info.txt        # URL schemes, ATS, associated domains
class-dump Payload/App.app/App > classes.txt 2>/dev/null
grep -rhoE 'https?://[^"]+' Payload/App.app 2>/dev/null | sort -u > urls.txt
```

## DESKTOP (Electron)
```bash
npx asar extract resources/app.asar app/ 2>/dev/null
grep -rhoE 'https?://[^"'"'"']+' app/ | sort -u > urls.txt
```

## DERIVE + EMIT
- Base URLs and endpoints -> `state/known.txt`, `urls/specs.txt`.
- Deeplink schemes + universal links -> `state/deeplinks.txt` (identity-impersonation, OAuth redirect).
- Hardcoded credentials -> `info-disclosure` then `escalation-on-landing`.
- Register each app as an `app` node in `state/apps.json` so the vault has an origin.

## OUTPUT
```
state/apps.json                 app id -> {name, platform, store, version}
state/apps/<app>/urls.txt       recovered endpoints + base urls
state/apps/<app>/deeplinks.txt  schemes + universal links
state/apps/<app>/secret_hits.txt
state/apps/<app>/leaks.txt      apkleaks output
screens/                        optional
```

## IRON RULES
1. Acquire from the official store first (Play, App Store, vendor installer); store the artifact with version.
2. Decompile fully (jadx/apktool/asar); a raw `grep` on the zip is not a mine.
3. Every recovered host goes to `state/known.txt`; every app becomes an `app` node in `state/apps.json`.
4. A secret is capability, not trivia: verify it or route to `info-disclosure`.
5. Deeplinks and universal links are auth surface: route to `hunt-oauth`, `identity-impersonation`.
6. Static wins first; runtime (frida/objection) only when pinning or storage blocks the static path.

## DEPTH CONTRACT
- **L1** app -> **L2** manifest/deeplinks -> **L3** base urls/endpoints -> **L4** secrets -> **L5** live API replay -> **L6** finding.
- Exhaustion: manifest, jadx, strings, apkleaks all mined; every URL deduped; two passes with no new host or secret.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | APK/IPA not obtainable | record the store/source tried as a gap, do not claim absent |
| B | base URL points to staging/dev | still map it, but label OOS if demo/test/dev |
| C | secret found | verify live or hand to `info-disclosure` |
| D | deeplink skips auth | route to `hunt-oauth` / `identity-impersonation` |
| E | new host recovered | re-enter `asset-harvest` pass 3 |

## INPUTS
| Source | Take | Why |
|---|---|---|
| scope / policy | the app list (Android/iOS/desktop) | what to acquire |
| store listing | bundle id, version | acquire the right build |
| prior recon | known hosts | dedupe recovered URLs |

## ROUTING AND BOUNDARY
**Owns:** mobile/desktop acquisition + decompile + surface extraction.
**Does not:** test the API (that is the `hunt-*` for the class).

| If you need | Load |
|---|---|
| recovered hosts mapped like the web | `asset-harvest` |
| endpoints crawled/mined deeper | `url-js-harvest`, `js-endpoint-mining` |
| a secret surfaced | `info-disclosure`, `escalation-on-landing` |
| deeplink / redirect to test | `hunt-oauth`, `identity-impersonation` |
| pinning / runtime | `mobile-pentest` |

**Planner output:** `state/recon/mobile-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
