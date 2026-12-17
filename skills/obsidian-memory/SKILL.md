---
name: obsidian-memory
part: notes
description: "Turn the engagement into a finding-centric Obsidian hub where every node carries its provenance: type, engine id, source artifact, evidence path, root cause, chain and report. Reports are leaves, never substitutes for findings. Emits vault-graph.json and vault-gaps.tsv so what-did-imiss can audit the graph, not just the prose. Machine state stays authoritative; the vault is the readable, low-context mirror."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# obsidian-memory

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION
Keep the engagement understandable after the chat is gone. Every round writes a short, factual note into the vault. A new session or a different operator can read the target overview and the latest session note, then continue from `~/recon/<target>/` without re-reading the whole transcript.

## IRON RULES
1. **One project, one vault, one directory.** A vault belongs to exactly one engagement and lives in its own directory. Never write a target into another project's vault, a parent notes vault, or a shared vault. Parallel projects get parallel vaults: one vault per project, no exceptions. See VAULT ISOLATION below.
2. **Three tiers, one truth.** The engine database wins; `~/recon/<target>/` (state, captures) is next; the vault is the readable mirror. A note that contradicts the database is wrong and must be fixed, never argued.
3. **A finding node is the unit.** Reports are leaves that link findings. A vault where reports exist but findings do not is a defect, not a summary.
4. **Write after every round, not after every request.** One session note entry per round.
5. **Notes are factual.** Counts, decisions, dead ends, next actions. No speculation.
6. **Link, do not duplicate.** Link to `state/loop.jsonl`, `audit/round-N.md`, `findings/`.
7. **No secrets in the vault.** Reference the evidence file; redact tokens, cookies and PII.
8. **A dead end is a result.** Record the killing request, not just "no".
9. **Sync is idempotent.** Re-running updates the overview and appends one session entry.


## DEPTH CONTRACT
- **M1** ensure the vault and target folder exist.
- **M2** write or update `Targets/<target>/Overview.md` with scope, phase, round, host count, findings and latest audit.
- **M3** append one entry to `Sessions/YYYY-MM-DD.md` with round, coverage, top follow-ups and decisions.
- **M4** link the machine artifacts.
- **M5** verify a new reader can answer: what is in scope, what was tested, what was found, what is next.

## VAULT LOCATION

The vault lives in WSL, inside the engagement or project directory, not in a Windows Documents folder.

- **Name:** `<directory_name>_obsidian_vault`, using the name of the project directory it belongs to. A numbered parent inside that project is allowed, for example `<project>/03_vaults/<directory_name>_obsidian_vault`; the vault itself always keeps the exact suffix. `$HOME/wrike` gets `$HOME/wrike/wrike_obsidian_vault`. `$HOME/rapyd` gets `$HOME/rapyd/rapyd_obsidian_vault`. Hyphenated or underscored directory names keep their form: `gartenhaus-2026-001` gets `gartenhaus-2026-001_obsidian_vault`. Never a bare `vault` folder, never a space. The suffix is `_obsidian_vault`, not `-vault`.
- `obsidian_sync.py` defaults `--vault` to `<target_dir>/<basename(target_dir)>_obsidian_vault`, so the folder is named after the project directory and notes land inside it by default.
- Open a WSL vault in Obsidian with `\\wsl.localhost\Ubuntu\home\arslan\...`, not a `/mnt/c` path.
- `obsidian-mcp` must be started with `serve --vault <id>=<absolute-path>`, one pair per vault, maximum ten. A bare `obsidian-mcp` command is the common cause of a dead MCP.
- Every vault needs a `.obsidian` directory. The installer and sync create it, and Obsidian can also initialize it on first open.

## VAULT ISOLATION (hard rule)

A vault is a **project boundary**, not a notebook drawer. When two projects share one vault, four things break at once: the graph merges two targets, a broadcast or sync overwrites the other project's notes, the audit counts one project's gaps as the other's, and two writers race on the same files. One vault per project is therefore mandatory, not a style preference.

**The rule:** one engagement or project directory = one vault directory, named `<directory_name>_obsidian_vault`, created inside that directory. A target note is written only into that project's own vault. It is never written into:

- another project's vault (for example `rapyd_obsidian_vault` while working on wrike),
- a parent personal vault (`~/Documents/Obsidian/Main`),
- a shared engine vault (`~/.aiyzen/aiyzen-vault`) unless the task is engine meta, never a live target,
- a vault that already contains a different `Targets/<other>` folder.

**Parallel projects.** If `wrike`, `rapyd`, and `planet` run at the same time, they get three sibling vaults, one per project directory: `wrike/wrike_obsidian_vault`, `rapyd/rapyd_obsidian_vault`, `planet/planet_obsidian_vault`. Do not open one vault for all three, do not cross-link them, and do not run one sync over several targets. Concurrency inside a single vault is also forbidden: two agents writing one vault will interleave session notes and graph files.

**Registration.** Record the absolute vault path in `<target>/state/vault.txt` so the next session reuses it instead of inventing one. Name the Work Hub with the target so the graph view never has to guess which project it is looking at.

**Check before the first write and on every sync:**

```bash
# VAULT and TARGET are the paths from the two sections above
python3 scripts/check_vault_isolation.py --vault "$VAULT" --target "$TARGET"
```

It fails when the vault is nested inside another vault, when it already holds a different target, or when the path is a known archive/shared vault. `obsidian_sync.py` refuses the same cases unless `--allow-shared` is passed explicitly. A refusal is correct behavior: create the project's own vault, do not widen an existing one.

**Moving work out.** If a target note was written into the wrong vault, move the whole `Targets/<target>` subtree to the project's own vault, fix the links, and delete the stray copy. Do not leave a second copy behind; two copies drift and the audit cannot say which is true.


## MULTI-VAULT REGISTRY (mandatory - prevents drift)

One project one vault is the rule; this section keeps the whole SET valid, visible
and graph-complete with no manual steps, so nothing silently drifts. Run it whenever
a vault is created, moved or renamed, when a new project starts, and before setup is
declared done.

**Executor:** `python3 "$AIYZEN_ROOT"/scripts/vault_registry.py`

```bash
# ensure each project vault has .obsidian + its own graph, register it, validate paths
python3 "$AIYZEN_ROOT"/scripts/vault_registry.py \
  --scan ~/kraken --scan ~/rapyd --scan ~/planethoster --scan ~/carrefouruae --scan ~/wrike \
  --ensure --register

# or validate/rebuild everything already configured in the MCP
python3 "$AIYZEN_ROOT"/scripts/vault_registry.py --from-config --ensure
```

Per vault it enforces:
1. **Isolation** - its own directory, one project, never nested in another vault.
2. **Own graph** - a real `.obsidian/` + `.obsidian/graph.json` AND its own
   `vault-graph.json` + `vault-gaps.tsv` (built by `vault_graph.py --vault`). Every
   project has a SEPARATE graph; no shared graph file.
3. **Registered in MCP** - `--vault id=<abs path>` in the obsidian-mcp command.
4. **Registered in the Obsidian app** - `~/.config/obsidian/obsidian.json` `vaults`
   so ALL vaults appear in the app's vault switcher, deduped by path.
5. **No dead path** - one missing vault path kills the WHOLE MCP server
   (`VAULT_PATH_NOT_FOUND`, zero tools), so every registered path must exist.

**Drift-prevention rules:**
- Never leave a dead path in the MCP config. If a project moves, update the path
  (the script does). A temporary symlink may bridge a running process but must be
  removed once the real path is set.
- Do not delete another project's vault to fix a path; correct the path, keep its
  notes. Anything beyond a path fix needs the operator.
- **Duplicates:** if one project has two vault dirs, keep the richest (most notes),
  move the subset to `09_archives/` (recoverable), never merge two targets into one
  vault. The script flags duplicates.
- **Naming:** prefer `<directory_name>_obsidian_vault`. A registered vault may keep
  its name; if you rename it, update MCP + obsidian.json in the same change.
- **Restart discipline:** MCP and the Obsidian app read config at startup. After a
  registry change, restart OpenCode (and Obsidian), then verify
  `obsidian-mcp doctor --vault ...` (all `true`) and `obsidian_list_vaults`.

**Gate (hard):** setup is done only when `vault_registry.py --ensure --register`
exits 0 with `problems=0`, every vault has a `vault-graph.json`, and
`obsidian-mcp doctor` reports every vault readable+writable. A dead path, a
duplicate, or a missing `.obsidian` is a FAIL, not a warning.

## AUTOMATIC VAULT SYNC + START GATE (mandatory)

The hub must update itself when a skill ends, and the next run must say so if it
did not. This is mechanical, not remembered.

- **End of a skill -> auto-sync.** `python3 "$AIYZEN_ROOT"/scripts/skill_sync.py --auto`
  writes every dirty campaign's vault and a stamp `state/vault_sync.json`. The
  `vault-autosync` plugin runs it on the `stop` hook and on `session.idle`, so the
  hub updates without being asked.
- **Start of a skill -> gate.** `python3 "$AIYZEN_ROOT"/scripts/vault_guard.py --cwd <workspace>`
  recomputes the state signature; if it differs from the stamp it prints
  `ERROR[vault-stale] ... HINT: run skill_sync.py` and exits 1. The plugin runs it
  once per run before the first tool call, so a skipped sync becomes an error with a
  hint in the NEXT skill run. Scope is the current workspace (`--cwd`); "no stamp
  yet" does not block, only real drift does.
- **Every skill ends with `
## VAULT STRUCTURE

The vault is one interconnected work hub, not a log. Everything links from `Work Hub.md`.

```text
Main/
  Work Hub.md                 map of content, links every part and target
  Parts/
    00 - Parts.md             six lifecycle parts
    01 - Recon.md ... 06 - Triager Audit.md
  Skills/<skill>.md           one note per skill, linked to its part
  Targets/<target>/
    Overview.md               scope, status, links to findings, identities, sessions
    Root Causes/<rc>.md       one note per root cause, links every finding it explains
    Findings/<id title>.md    one note per finding, carries provenance
    Chains/<chain>.md         one note per chain, links findings in order
    Identities/<email>.md     one note per claimed or observed identity
    Evidence/Evidence Index.md
    Reports/<name>.md         LEAF: links the findings it covers, never replaces them
    Sessions/YYYY-MM-DD.md    one entry per round
  .obsidian/graph.json        graph color groups and force settings
  vault-graph.json            machine graph, written by vault_graph.py
  vault-gaps.tsv              structural defects, consumed by what-did-imiss
```


## NODE SCHEMA (required frontmatter)

A note without these fields is a page, not a node. `vault_graph.py` fails the graph when one is missing.

| Type | Required fields | Links out |
|---|---|---|
| `finding` | `type`, `engine_id`, `source`, `evidence`, `root_cause`, `status`, `severity` | target, root cause, chain, evidence index, report |
| `root-cause` | `type`, `status` | every finding it explains |
| `chain` | `type`, `findings`, `status` | findings in order, the asset it reaches |
| `report` | `type`, `findings` | the findings it covers |
| `evidence` | `type`, `path` | the finding it proves |
| `target`, `identity`, `session` | `type` | their findings and sessions |

`source` is the machine artifact: the capture file, the request log, the state row. `evidence` is the human-readable proof. Both are paths. If you cannot fill `source`, the node is not ready and the graph will say so.

### Finding template

```markdown
---
type: finding
engine_id: 64
target: wrike
status: confirmed
severity: medium
source: "findings/64-ssrf.json"
evidence: "evidence/64-req.txt"
root_cause: "[[Root Causes/Preview fetch]]"
chain: "[[Chains/Preview to tenant]]"
report: "[[Targets/wrike/Reports/ssrf-64]]"
---
# 64 previewLink SSRF

Source artifact: `findings/64-ssrf.json`
Evidence: `evidence/64-req.txt` and [[Targets/wrike/Evidence/Evidence Index]]
Root cause: [[Root Causes/Preview fetch]]
Chain: [[Chains/Preview to tenant]]
Report: [[Targets/wrike/Reports/ssrf-64]]
```

## REPORT IS A LEAF

A report node exists so a reader can jump to the filing. It is not a finding and it never replaces one. If a vault shows a report but no finding node, the graph is broken: the report has lost the thing it was written from. `vault_graph.py` flags that as `report-without-findings`.

## GRAPH INVARIANTS

1. Every `finding` has `source`, `evidence`, `root_cause` and `engine_id`.
2. Every `report` lists at least one finding.
3. Every `root-cause` has at least one finding linking to it.
4. No orphan: every node has an inbound and an outbound link, except the hub and part notes.
5. No dangling wikilink.
6. Every finding reachable from `Work Hub` in four hops or fewer.
7. A node whose `status` is confirmed, ready or reported links its report.

Run the graph, do not trust the prose:

```bash
python3 ~/.aiyzen/scripts/vault_graph.py --vault <vault> --check
```

It writes `vault-graph.json` (nodes, edges, degrees) and `vault-gaps.tsv` (kind, node, detail, owner, fix). The owner column is the routing decision: structural gaps go back to this skill, testable gaps go to the `hunt-*` that owns the class, unproven claims go to `escalation-on-landing`.

## HUB-CENTRIC LAYOUT

`Work Hub` → `Target` → `Root Cause` → `Finding` → `Evidence | Chain | Report`.

- The hub links targets and parts only. It stays short.
- The target links its root causes, chains and sessions.
- The root cause groups findings that share one defect. This is the layer that was missing: without it a reader sees fifty findings and no idea which are the same bug.
- The finding is the leaf that carries provenance.
- The evidence, chain and report are attached to the finding, never to the target directly.

## COMMANDS

```bash
# build the per-engagement hub and graph (default vault is the engagement)
aiyzen obsidian --target rapyd --base "$HOME"

# same through the script
python3 ~/.aiyzen/scripts/obsidian_sync.py --target rapyd --base "$HOME"

# explicit vault and base
python3 ~/.aiyzen/scripts/obsidian_sync.py \
  --target gartenhaus-2026-001 \
  --base ~/zenguard_identity/work/outputs \
  --vault ~/zenguard_identity/work/outputs/gartenhaus-2026-001/gartenhaus-2026-001_obsidian_vault
```

With an Obsidian MCP server the same files are available through read, write, search, append and link tools. Direct file writes work without the MCP and survive every session.

## NOTE PROTOCOL
Every session entry answers five questions in order:
1. **Round and phase.** What was the controller doing?
2. **Coverage.** Hosts tested, endpoints proved, parameters queued, bundles processed, cells pending.
3. **Evidence.** New findings, new dead ends, and the files that hold the proof.
4. **Decision.** What changed in the plan and why.
5. **Next.** The top three owned actions with the skill that owns each one.

## GRAPH VIEW

The graph is the second brain. Build it, keep it connected, keep it readable.

1. Open `Work Hub.md`, then Graph View with Ctrl or Cmd + G.
2. Colors come from `.obsidian/graph.json`: targets blue, findings red, identities orange, sessions green, evidence teal, skills grey, parts purple, hub gold.
3. Every note links to its parent and to at least one sibling. Orphans mean a broken note.
4. Use local graph around a finding to see its target, evidence and report in one hop.
5. Tags mirror folders, so a tag search and a folder search return the same set.

Rules:

- One note per thing. A finding, an identity, a session, an artifact.
- Link, never paste. The target note links the finding, the finding links the evidence.
- Keep notes short. The note is an index into `~/recon`, not a copy.
- Unresolved links are allowed only for links you will create this round.

## CONTEXT OFFLOAD

The chat is a workspace, not storage. The vault is storage.

1. When a round produces facts, write them to the target note and the session note, then drop them from working memory.
2. Read back by link, not by re-reading the transcript.
3. A new session starts at `Work Hub.md`, then the target overview, then the latest session.
4. If the transcript is gone, the hub, the overview and the machine state restore the campaign.

## TROUBLESHOOTING

If the Obsidian MCP exposes no tools, or the vault is in the wrong place, fix it here. Full page: `docs/OBSIDIAN.md`.

| Symptom | Cause | Fix |
| MCP loads, no obsidian tools | `obsidian-mcp` started without `serve --vault id=path` | write the full command, restart OpenCode |
| `VAULT_NOT_INITIALIZED` | vault has no `.obsidian` directory | create `.obsidian`, or open the folder once in Obsidian |
| Two projects share one vault | vault opened as a general notebook | split each `Targets/<target>` into its own `<directory_name>_obsidian_vault`; never run two projects in one vault |
| Vault under Windows Documents | old default `~/Documents/Obsidian/Main` | use `<project_dir>/<directory_name>_obsidian_vault` |
| New engagement missing | vault not in the MCP command | rerun the installer, or add `--vault id=path` |
| Edits not persisting | vault on `/mnt/c` or read only | move the vault into WSL |
| More than ten vaults | MCP limit | keep ten or fewer; archive a closed project's vault, never merge projects into one |

Always verify with `obsidian-mcp doctor --vault id=path`. The vault lives in WSL inside the engagement, and the installer writes the correct MCP command plus `.obsidian`.

## RECOVERY
A new session starts with:
```bash
sed -n '1,120p' "$HOME/recon/<target>/audit/round-<N>.md"
cat "$HOME/recon/<target>/audit/followups.jsonl"
# then read the Obsidian overview and the latest session note
```
If the transcript is gone, those three reads restore the campaign. If the vault is gone, the machine state still restores it.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | No vault path | create `<directory_name>_obsidian_vault` inside the project directory, then `Targets/<target>` |
| A2 | Vault is shared, nested, or already holds another target | stop: create the project's own sibling vault, never widen this one |
| B | Overview older than the latest round | re-run the sync |
| C | Session note has a secret | redact and reference the evidence file |
| D | Note contradicts `state/campaign.json` | machine state wins; fix the note |
| E | A round has no entry | append before the next round |
| F | A new reader cannot answer the five questions | rewrite the entry |
| G | a project has no isolated vault | create `<dir>_obsidian_vault` and run `vault_registry.py --ensure --register` |
| H | a registered MCP vault path is missing | whole server dies (`VAULT_PATH_NOT_FOUND`); fix the path (script), restart, re-doctor |
| I | two vault dirs under one project | keep richest, move subset to `09_archives/`, restart; never merge targets |
| J | a vault has no `vault-graph.json` / `.obsidian/graph.json` | run `vault_graph.py --vault <v>` or `vault_registry.py --ensure` |

## OUTPUT

```text
Work Hub.md
Parts/00 - Parts.md and the six part notes
Skills/<skill>.md
Targets/<target>/Overview.md
Targets/<target>/Root Causes/<rc>.md
Targets/<target>/Findings/<id>.md
Targets/<target>/Chains/<chain>.md
Targets/<target>/Identities/<email>.md
Targets/<target>/Evidence/Evidence Index.md
Targets/<target>/Reports/<name>.md
Targets/<target>/Sessions/YYYY-MM-DD.md
.obsidian/graph.json
vault-graph.json
vault-gaps.tsv
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS

The vault is the **output**. These are the inputs it mirrors.

| Source | Take | Why |
| engine database | findings, assets, intents, activity | the authoritative set |
| campaign state | `state/loop.jsonl`, `audit/round-N.md`, `findings/` | what a tool saw |
| graph health | `vault-graph.json`, `vault-gaps.tsv` | what is missing or unproven |
| sessions | the latest session note | where the last run stopped |
| dispatch map | `route-skills`, `categories.json` | what the next session should load |

## ROUTING AND BOUNDARY

**This skill owns:** Turn the whole ongoing engagement into an interconnected Obsidian work hub and graph: Work Hub map of content, one note per target, finding, identity, evidence index, session, part and skill, with wikilinks and graph col.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the graph reports a structural gap | this skill: fix the node, then re-run `vault_graph.py` |
| the graph reports a missing test | `what-did-imiss`, then the owning `hunt-*` |
| the campaign needs a next path | `total-kill` |
| a finding landed | `escalation-on-landing` |
| the chain should be visible in the graph | `chain-hunt` |
| one path to an asset should be a node | `total-kill` |
| a proven claim needs its evidence node | `verification-gate` |
| which findings are worth keeping | `impact-first` |
| a report is filed or decided | `report-lifecycle` |
## AGGRESSION HOOK

Notes are the memory the next session reads. Record the decision and the reason, not the activity.

**Planner output:** `state/notes/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`campaign-autopilot` calls the sync after every audit. `report-director` reads the overview for the case narrative. A human operator reads the overview first. NotebookLM or another research tool may summarize external sources, but it is not the operational memory.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
