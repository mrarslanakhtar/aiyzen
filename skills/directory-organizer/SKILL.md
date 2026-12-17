---
name: directory-organizer
part: notes
description: "Normalize a project directory into a stable numbered layout: content in 00 to 89, archives last, root config files left in place, vaults isolated as <directory_name>_obsidian_vault, and venv shebangs repaired. Dry-run first, then apply with a manifest, git-aware staging and reference updates. Use when a workspace gets messy, before starting a new parallel project, or whenever the operator says arrange, reorganize, number the folders or make the directory professional."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# directory-organizer

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION

Turn a working directory into a layout the next session can read at a glance. Numbers give order, names keep meaning, and nothing that already works is renamed without a record.

This skill exists so the operator does not have to write the same "arrange this directory, number the folders" prompt again.

## WHEN TO USE

- A project directory has grown flat and noisy.
- A new parallel project starts and must not share another project's folders or vault.
- A vault, venv or archive sits in the wrong place.
- Before a handoff, when the receiver must find scope, work, evidence, reports and archive without asking.

## IRON RULES

1. **Numbers are stable.** A directory keeps its number for life. A new one takes the next free number. Never renumber to make room.
2. **Content uses 00 to 89.** `90` and above are reserved. This is why the scheme is `00`, `01`, `02`, not `10`, `20`, `30`. **Numbering is for content only — the vault is the one exception and is NEVER numbered (see VAULT NAMING).**
3. **Root files stay at the root.** `AGENTS.md`, `SOUL.md`, `USER.md`, `IDENTITY.md`, `MEMORY.md`, `README.md` and `PATH-MAP.md` are startup files. Moving them breaks the harness.
4. **Infrastructure is not content.** `.git/` never moves. A local environment moves only into `07_env/`, with its shebangs repaired.
5. **One project, one vault — and the vault is NEVER numbered.** The vault directory MUST be named `<directory_name>_obsidian_vault` (`03_vaults/<directory_name>_obsidian_vault/`, or the layout's vault slot) and its name never changes. `08_vault`, `vault`, `NN_vault` are **invalid** and refused by `check_vault_isolation.py`. The vault never holds another project's target. Run `check_vault_isolation.py` after the move.
6. **Dry run first.** Every move is planned and printed before it happens.
7. **Record the move.** `PATH-MAP.md` gets one old to new row per directory in the same change.
8. **Never rewrite history.** Update live references (`AGENTS.md`, `MEMORY.md`, current docs, scripts). Do not edit archived evidence to match the new names.
9. **Git handles renames, not bulk adds.** A moved tracked directory is staged with `git add -u` on the old prefix plus an explicit path list for the new one. Never `git add -A` over a directory with large untracked content.
10. **Reports root is fixed.** Every project has exactly one reports root: `<project>/10_reports`, directly under the project directory. Never `01_reports`, never `reports`, never a reports folder nested inside another folder. If the operator used another name, rename it to `10_reports`; if it is nested, lift it to the root. This name is a contract other skills and the vault rely on.
11. **Verify, then hand over.** The layout is done when the root listing, the git status and the vault graph all agree.

## NUMBERING SCHEME

| Prefix | Meaning | Examples |
|---|---|---|
| 00 | memory and admin | `00_memory/` |
| 01 | active work | `01_working/` |
| 02 | imported engagement data | `02_artex_task8/` |
| 03 | vaults (wrapper only) | `03_vaults/wrike_obsidian_vault/` — the vault itself is never numbered |
| 04 | separate corpora | `04_neo/` |
| 05 | binaries and tool drops | `05_binary/` |
| 06 | generated deliverables | `06_outputs/` |
| 07 | environments | `07_env/venv/` |
| 08 | free | next content directory |
| 09 | archive | `09_archives/` |
| 10 | reports root (fixed name) | `10_reports/`, always at the project root |

The order is by lifecycle, not by size: memory, active work, imported data, vaults, corpora, tools, outputs, environments, archive.

## CLASSIFICATION

| Kind | Test | Destination |
|---|---|---|
| content | project material read by a human or a skill | numbered `NN_<name>` |
| imported | another tool's export | numbered, name kept |
| vault | has `.obsidian`, ends `_obsidian_vault`, or ends `_vault` | `03_vaults/<directory_name>_obsidian_vault` — **never numbered**, even if found as `08_vault` |
| environment | `pyvenv.cfg` or `bin/python` | `07_env/venv` |
| archive | cold, never edited | `09_archives` |
| reports | `10_reports`, or any other `*_reports` / `reports` name | always `10_reports` at the project root |
| infrastructure | `.git`, dotfiles | never moves |

## DEPTH CONTRACT

| Stage | Work | Exit |
|---|---|---|
| D1 inventory | list top level, sizes, git state, tracked prefixes | counts recorded |
| D2 propose | dry-run plan with moves, collisions, unknown dirs | plan printed |
| D3 resolve | stop on a collision, map or rename by hand | no ambiguous move |
| D4 apply | move, repair venv, update PATH-MAP and live refs, stage renames | filesystem changed |
| D5 verify | root listing, git status, vault isolation and graph | all three agree |
| D6 commit | review staged renames and commit | history recorded |
| D7 handoff | write the map where the next session reads it | reader can navigate |

Never skip D2 or D5. The plan is the safety net; the verification is the proof.

## PROTOCOL

**D1 inventory.** List the top level, sizes and git state.

```bash
ls -la "$WS"
du -sh "$WS"/* | sort -h
git -C "$WS" status --short | head
git -C "$WS" ls-files | cut -d/ -f1 | sort -u
```

**D2 propose.** Run the organizer without `--apply`. It prints every planned move, every collision and every directory it does not recognize.

```bash
python3 scripts/organize_workspace.py --dir "$WS"
```

**D2b reports root.** The organizer treats `01_reports`, `02_reports`, `reports` and `Reports` as the same thing and renames the folder to `10_reports`. A nested reports folder is lifted to the root when no root reports folder exists; if both exist it refuses and names the collision.

**D3 confirm collisions.** A destination that already exists is a stop, not a merge. Resolve it by hand or drop that row from the map.

**D4 apply.** Move, rewrite venv paths, update `PATH-MAP.md` and the live references, then stage tracked renames.

```bash
python3 scripts/organize_workspace.py --dir "$WS" --apply
```

**D5 verify.**

```bash
ls -la "$WS"
du -sh "$WS"/* | sort -h
git -C "$WS" status --short | head
VAULT="$WS/03_vaults/<name>_obsidian_vault"
TARGET="<target>"
python3 scripts/check_vault_isolation.py --vault "$VAULT" --target "$TARGET"
python3 scripts/vault_graph.py --vault "$VAULT" --check
```

**D6 commit.** Review the staged rename list, then commit. If the workspace is not a git repository, keep the manifest and skip this step.

```bash
git -C "$WS" commit -m "workspace: numbered top-level layout"
```

**D7 handoff.** Write the new map into the target's overview or the project README so the next session starts from the layout, not from a prompt.

## SCRIPT

`scripts/organize_workspace.py` is the executor.

| Flag | Effect |
|---|---|
| `--dir <path>` | workspace to organize |
| `--apply` | perform the moves (default is a dry run) |
| `--commit` | commit the tracked renames after staging |
| `--map old=new` | add or override one rule, repeatable |

`10_reports` is not configurable. Any other reports name is normalized, and the script refuses to leave a nested reports folder in place when it can lift it.

Default rules cover `memory`, `working`, `artex-task8`, `neo`, `binary`, `outputs`, `venv`, `archives`, and any `*_obsidian_vault`. An unknown directory is left in place and printed with the exact `--map` line needed to move it. That is deliberate: the tool does not guess what a folder means.

## GIT HANDLING

A plain `mv` is enough on disk; git detects renames from content. Staging is the part that must be explicit:

```bash
git -C "$WS" add -u -- memory working
# new paths that were tracked before the move
git -C "$WS" add --pathspec-from-file=/tmp/newpaths.txt
```

Never run `git add -A` after a move when the directory has large untracked content: it stages gigabytes. The script builds the new-path list from `HEAD` and stages only those.

## VAULT NAMING — HARD RULE (the one exception to numbering)

**Number every content folder sequentially — but NEVER number the vault.** The vault name is a
hard contract with the rest of the engine, not a style choice:

- The vault directory MUST be named **`<directory_name>_obsidian_vault`** — the exact suffix
  `_obsidian_vault`, where `<directory_name>` is the project directory name. No number prefix,
  no `08_vault`, no plain `vault`, no abbreviations.
- It lives at **`03_vaults/<directory_name>_obsidian_vault/`** (a container, not a numbered
  content folder). A vault already at the project root keeps `<directory_name>_obsidian_vault`.
- `scripts/check_vault_isolation.py` **refuses** any vault whose last path segment does not end
  in `_obsidian_vault` (`REFUSED: ... does not follow <directory_name>_obsidian_vault; rename it
  before use`), and also refuses a shared, nested or multi-target vault. The check is the gate:
  a vault that fails it is a defect and must be corrected — never bypassed.
- **If you find a numbered vault (for example `08_vault` or `03_08_vault`), rename it to
  `03_vaults/<directory_name>_obsidian_vault/` and update every reference** (PATH-MAP.md,
  AGENTS.md, symlinks) before anything else. Do not preserve the number to match the other
  folders; the vault is outside the numbering scheme.
- `organize_workspace.py` enforces this: a vault-like directory that carries a number is moved
  to `03_vaults/<directory_name>_obsidian_vault/` on `--apply`, never left numbered.

## VAULT HANDLING

A vault moves to `03_vaults/<directory_name>_obsidian_vault` and **keeps its `<directory_name>_obsidian_vault` name — it is never numbered**; the numbered parent only provides the order. After the move:

- run the isolation check, which refuses a nested, shared or multi-target vault;
- run the vault graph, which must report `dangling=0 orphans=0 gaps=0`;
- tell the operator to reopen the folder in Obsidian, because the vault path changed.

Never put two projects in one vault to save a folder. Parallel projects get parallel vaults.

After ANY vault move/rename/create, the multi-vault registry must be re-run so the
MCP and Obsidian app stay in sync (owner: `obsidian-memory`):

```bash
python3 "$AIYZEN_ROOT"/scripts/vault_registry.py --from-config --ensure --register
```

## ENVIRONMENT HANDLING

A moved venv is repaired by rewriting every `/old/path` inside `bin/` and `activate`, then forcing a bytecode recompile:

```bash
"$WS/07_env/venv/bin/python3" -m compileall -q -f "$WS/07_env/venv/lib"
"$WS/07_env/venv/bin/pip" --version
```

A stale `.pyc` from the old path shows up as `bad marshal data`; the recompile fixes it. Verify both `python3` and `pip` before declaring the move done.

## REFERENCE UPDATES

| File | Update |
|---|---|
| `PATH-MAP.md` | one old to new row per moved directory |
| `AGENTS.md` | memory, daily-note and layout paths |
| `MEMORY.md` | current path prefixes only |
| current docs and scripts | the paths they actually execute |
| archive and evidence | do not edit; the archive is history |

## INPUTS

| Source | Take | Why |
|---|---|---|
| the directory itself | top-level listing, sizes, symlinks | the real inventory |
| git | tracked files, status, repo root | what must be staged as a rename |
| vault | `.obsidian`, target folders | which directories are vaults |
| environments | `pyvenv.cfg`, `bin/python` | which directories are venvs |
| references | `AGENTS.md`, `MEMORY.md`, `PATH-MAP.md`, scripts | what must be updated after the move |
| operator | any number or name they want kept | numbers are stable |

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | destination already exists | stop; resolve by hand, never merge blindly |
| B | a root startup file would move | keep it at the root |
| C | `.git` or `.gitignore` in the move list | remove it; infrastructure never moves |
| D | a tracked directory has large untracked content | stage tracked renames only, never `git add -A` |
| E | a vault would share a folder with another target | split into sibling vaults first |
| E2 | a vault name does not end in `_obsidian_vault` (e.g. `08_vault`, `vault`) | rename to `03_vaults/<directory_name>_obsidian_vault/` first; the isolation check refuses it otherwise |
| F | venv still reports `bad marshal data` | force the bytecode recompile |
| G | `PATH-MAP.md` missing a move | add the row before handoff |
| H | vault graph reports gaps after the move | fix the links, do not ignore them |

## OUTPUT

```text
<workspace>/
  00_memory/
  01_working/
  02_<imported>/
  03_vaults/<directory_name>_obsidian_vault/   # never numbered
  04_<corpus>/
  05_binary/
  06_outputs/
  07_env/venv/
  09_archives/
  AGENTS.md, SOUL.md, USER.md, IDENTITY.md, MEMORY.md, PATH-MAP.md
```

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the physical layout of a project directory, the move plan, the manifest and the reference updates.

**It does not:** organize the contents of a finding, decide scope, or write the report.

| If you need | Load |
|---|---|
| the vault must be verified after the move | `obsidian-memory` |
| the workspace belongs to an active campaign | `campaign-autopilot` |
| the layout change is part of a handoff | `state-log` |
| a moved artifact must be proven before handoff | `verification-gate` |
| the report bundle needs its own numbering | `report-director` |

**Planner output:** `state/organize/<workspace>.json` with `planned[]`, `applied[]`, `skipped[]`, `manifest`, `verify`.

## HANDOFF

The next session reads the root listing, `PATH-MAP.md` and the target overview. If any one of them disagrees with the filesystem, the layout is wrong; fix the file, never the disk.
## FILING RULE (hard)

- The agent drafts and arranges. The operator files.
- Never send, submit or publish anything from an organized workspace.
- Stop at ready for operator review.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `obsidian-memory` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
