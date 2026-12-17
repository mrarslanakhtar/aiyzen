---
name: rea
part: test
platforms: [linux]
license: MIT
description: "Reverse-engineer binaries and application packages (ELF, PE, Mach-O, APK, IPA, HAP, WASM, ZIP/JAR containers, JavaScript bundles) through the rea MCP server running on the host. Invoke when a task needs static analysis of a compiled or packaged target: embedded secrets, hardcoded endpoints, native library review, string and constant extraction, managed code structure, or deobfuscation."
mcps: rea
---

# rea: binary and application reverse engineering

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`. This skill drives the **rea MCP server** (tools exposed under the `rea` MCP namespace: open_binary, search_strings, list_strings, search_procedures, inspect_native_*, ...). Read each tool's schema from the MCP catalog before calling it; use the tool that directly answers the question, do not enumerate the whole catalog. If the rea MCP server is not configured in the harness, report that gap and stop — do not simulate its output.

## MISSION

Static reverse engineering of compiled or packaged targets (ELF, PE, Mach-O, APK, IPA, HAP, WASM, ZIP/JAR, JavaScript bundles) through the rea MCP server: embedded secrets, endpoints, native review, strings/constants, managed-code structure and deobfuscation — read-only on authorized targets.

## INPUTS — collect before you analyze

| Source | Take | Why |
|---|---|---|
| campaign scope | `state/scope.json` | only authorized targets |
| target file | the binary/package saved under `recon/rea/<target>/` (a path both the harness and the rea host can see) | rea reads files; it cannot see paths outside its shared mount |
| rea MCP availability | the rea MCP server configured and its tools in the catalog | a missing server is a blocked gate |
| prior findings | `state/findings.jsonl`, `state/tests/*/results.jsonl` | do not duplicate an existing finding |
| file hash | sha256 of the target | evidence provenance |

## 1. File paths: harness view vs host view

rea opens files on its host filesystem. Only files under the shared mount are visible to both sides; the host prefix is deployment-specific (check the MCP config, or ask the operator when unknown).

Rules:
- Save or download every target file under the campaign work dir (`recon/rea/<target>/`) at the shared-mount path so both sides can see it. Files elsewhere may be invisible to rea.
- Always pass the host-side path in rea tool parameters. If open_binary reports the path as missing, you passed a local path: retry with the host-side equivalent of the same mount.
- Verify the file exists on your side (ls) before opening it with rea.

## 2. Session lifecycle

1. `open_binary` with `path` (host path). For native binaries (ELF, PE, Mach-O) set `provider_id: "ghidra"`; if the error lists candidate provider ids, retry with one of them. Packages and bundles (APK, IPA, HAP, zip, JAR, wasm, JavaScript) need no provider.
2. Run analysis tools (`search_strings`, `list_strings`, `search_procedures`, `inspect_native_*`, `project_managed_application_graph`, family-specific graph tools, ...). Results are Evidence objects: they carry an evidence id, a normalized result, and a limitations section. Record anything task-relevant in `recon/rea/<target>/results.jsonl` and cite the evidence id in findings.
3. `close_binary` when done. One open target per session; close before opening another. Never leave a binary open at the end of a run.

## 3. What to use it for (authorized targets only)

- Client-side artifacts fetched from an in-scope target: mobile apps (APK, IPA, HAP), desktop binaries, Electron app archives, obfuscated JavaScript bundles, wasm modules.
- Embedded secrets and configuration: API keys, tokens, endpoints, debug flags, test accounts (`search_strings` with patterns like `key`, `token`, `secret`, `password`, `http`, base64 blobs).
- Fingerprinting: sha256 and component inventories identify the exact build and its third-party libraries.
- Deep dives: strings and constants, imports and exports, procedures, managed type graphs, native API usage.

## 4. Practical notes

- Prefer scoped queries (one string pattern, one procedure) over whole-binary deep passes; some analyses take minutes. If the server is configured with a short request timeout, budget accordingly.
- Large results are truncated to the session output limit with spill to disk; narrow the query instead of paging through huge output.
- If a call fails with `capability_unavailable`, read the message: it usually lists the exact candidate provider ids or the remediation to apply.
- rea reads files only; it never executes the target.
- rea cannot see harness-only paths; do not try to open files outside the shared data mount.

## IRON RULES

1. Authorized targets only; never analyze a file outside the certified scope.
2. rea reads files only; never executes the target.
3. Files must live under the shared mount (`recon/rea/<target>/`); always pass the host-visible path.
4. One open target per session; close it (`close_binary`) before opening another and never leave one open.
5. Cite the evidence id of every tool result you rely on; record the sha256 of the target.
6. Prefer scoped queries over whole-binary deep passes; narrow instead of paging.
7. If a call fails with `capability_unavailable`, use the candidate provider ids it names; do not guess.
8. Never fabricate strings, procedures or evidence; if the tool cannot answer, record the limitation.
9. A secret found in a client artifact is a lead until its validity is proven against an authorized surface.
10. Follow project isolation: work dir is `recon/rea/<target>/` inside this campaign.

## DEPTH CONTRACT

- **L1** verify the target is in scope and hash it -> **L2** open via rea (`open_binary`) -> **L3** scoped string/procedure/graph queries -> **L4** identify secrets, endpoints, libraries or bug signals -> **L5** capture evidence ids and artifacts -> **L6** close the binary, classify and route.

## GATES

| Gate | Pass condition | Otherwise |
|---|---|---|
| Scope | target file in `state/scope.json` | stop |
| MCP | rea MCP tools available | report the gap, stop |
| File | target exists at a path rea can see; sha256 recorded | fix the path or copy into `recon/rea/` |
| Evidence | every claim cites an evidence id and a stored artifact | not evidence |
| Cleanup | `close_binary` called | close before handoff |

## OUTPUT

```
recon/rea/<target>/artifact_hash.txt      sha256 of the target file
recon/rea/<target>/results.jsonl          evidence ids, normalized result summaries, limitations
recon/rea/<target>/artifacts/             exported strings/graphs kept on disk
state/tests/rea/results.jsonl             result row (surface, test, result, confidence, next_skill)
```

**Planner output:** `state/tests/rea/results.jsonl` — one row per target with `surface`, `test`,
`result`, `confidence`, `next_skill`.

## ROUTING AND BOUNDARY

**This skill owns:** rea MCP static reverse engineering of binaries and application packages.

**It does not:** exploit live targets, run the binary, or report.

| If you need | Load |
|---|---|
| the mobile app pipeline end to end | `mobile-pentest` |
| the app's web/API surface | `api-recon` or `js-endpoint-mining` |
| the binary finding is confirmed and needs to get stronger | `escalation-on-landing` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the same pattern on other targets | `hunt-variant` |
| evidence packaging | `evidence-pack` |

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `verification-gate` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
