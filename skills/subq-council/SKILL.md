---
name: subq-council
part: triager-audit
description: "Run the SubQ council on the whole campaign: the SubQ Savant 1.4 (4M-context chat model) reads the canonical snapshot of the entire Brain/HUB/vault/graph/state and the 188-skill catalogue to identify candidate leads - chainable, escalateable, evidence gaps and missing graph edges - then the SubQ Snap 1.3 (decision model) scores the top 10 candidates and picks which one to pursue next with calibrated probabilities. Use on the hourly tick, on operator request ('subq tick'), after a new confirmed finding, or before choosing the next move in a campaign."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# subq-council: the two-model brain council

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$HOME/arsenal-skills}"`, then
> `python3 "$AIYZEN_ROOT"/scripts/subq_sync.py --project <campaign dir>` (the tick) and
> `python3 "$AIYZEN_ROOT"/scripts/subq_snapshot.py --project <campaign dir> --write` (snapshot only).
> Models: `subq/subq-savant-1.4` (chat, 4M context) and `subq/subq-snap-1.3` (decision).

## MISSION

Put the two official SubQ models in synchronization over the WHOLE campaign so the engine
always sees its situation clearly before it picks the next move:

1. **Savant 1.4** (long-context analyst, 4M) reads the **canonical snapshot** - every state file,
   the whole vault (Brain notes, Work Hub, Targets, Leads, Findings, Chains, Escalation, Root
   Causes, Sessions), the graph and the full skill catalogue - and proposes an ordered list of
   candidates: chainable leads, escalateable leads/findings, evidence gaps that block a kill,
   and missing graph edges. Every candidate carries source ids, evidence refs, a single-premise
   next test, a falsify condition, expected impact, the owning skill and a confidence.
2. **Snap 1.3** (decision model) receives the **top 10** candidates from that same snapshot
   (`snapshot_id` links both) and answers three calibrated questions: which candidate to
   pursue next (probability distribution over the 10 + none), which is most likely to convert
   to Critical/P1, and whether the top candidate is ready to act now.
3. The engine records the decision and routes the winner to its owning skill. The models
   advise; the deterministic scripts own the snapshot, the ids, the numbers and the state.

The council is one tiny skill in front of all 187+ skills: every skill's mandatory handoff
feeds the hub/brain/state the snapshot reads, and the snapshot carries the full catalogue so
the Savant names the exact skill for every candidate.

## WHEN TO RUN

- the **hourly tick** (automation prompt, like the loop tick);
- the operator says **"subq tick"** / "run the council" (`--now` forces a fresh round);
- a new confirmed finding or chain edge lands (the next tick sees the changed snapshot);
- before choosing the next move when several leads compete.

A tick whose snapshot hash equals the last decision's is a **no-op** and makes no model call.

## INPUTS — collect before the council

| Source | Take | Why |
| state dir | `state/` or `07_state/`: `leads.jsonl`, `findings.jsonl`, `escalations.jsonl`, `chains.jsonl`, `lead_graph.json`, `lead_status.jsonl`, directions, scope | the canonical campaign truth the models reason over |
| vault | `Brain/` (`TOP.md`, Findings, Escalation Gaps, Blast Radius, Chain Candidates, Coverage Gaps, What Did I Miss), `Work Hub.md`, `Targets/`, `Leads/`, `Findings/`, `Chains/`, `Escalation/`, `Root Causes/`, `Sessions/` | the readable graph mirror with provenance |
| skill catalogue | `categories.json` + each SKILL.md description | the Savant must name an exact owning skill for every candidate |
| snapshot | `<state>/subq/snapshot.json` (`snapshot_id` sha256) + `snapshot.txt` | the ONE text both models see; the hash is the cache gate |
| last state | `<state>/subq/last.json` | unchanged snapshot => skip, no model cost |
| model config | provider `subq`: `subq/subq-savant-1.4` and `subq/subq-snap-1.3` (decision package set) | identity is checked on every call |
| operator | "subq tick" / `--now` | forces a fresh round when the snapshot has not changed |

## THE COUNCIL LOOP

```bash
python3 "$AIYZEN_ROOT/scripts/subq_sync.py" --project "$PWD"                 # hourly tick
python3 "$AIYZEN_ROOT/scripts/subq_sync.py" --project "$PWD" --now           # force
python3 "$AIYZEN_ROOT/scripts/subq_sync.py" --project "$PWD" --json          # machine summary
```

Steps the tick performs (all in one script, idempotent):

1. `subq_snapshot.py` builds the canonical snapshot and its `snapshot_id` (state + vault +
   graph + skill catalogue), writes `<state>/subq/snapshot.txt|json`.
2. If `snapshot_id` equals `last.json` and `--now` is not given: print one no-change line, exit 0.
   **No model call.**
3. `subq_survey.py` attaches the snapshot to `opencode run --standalone -m subq/subq-savant-1.4
   --agent subq-advisor --file snapshot.txt`, verifies the model from the session record, parses
   the JSON candidate list, validates ids / relative evidence refs / skill names, writes
   `<state>/subq/surveys/survey-<round>.json`.
4. `subq_decide.py` sends the top 10 candidates (+ `snapshot_id`) to the decision endpoint
   `POST /api/experimental/generate/decisions` with model `subq/subq-snap-1.3` (`pursue_next`,
   `escalate_best`, `top_ready`) and returns the probability distribution.
5. `subq_sync.py` appends the decision to `<state>/subq/decisions.jsonl`, updates `last.json`,
   appends `tick.log`, writes the vault-Brain note `Brain/SubQ Council.md`, and prints the
   tick block.

## IRON RULES

1. **Same snapshot, same hash for both models.** The Savant reads `snapshot.txt`; the Snap
   receives the shortlist from that snapshot with the same `snapshot_id`. Never mix snapshots.
2. **No invented ids or refs.** A candidate citing a source id or path that is not in the
   snapshot is rejected; `evidence_refs` are project-relative paths from the snapshot.
3. **The models advise, the engine decides in code.** The council writes candidate rows and a
   decision row; state transitions happen only in the deterministic scripts and the owning skill.
4. **No repeats of closed work** unless the snapshot holds new evidence, which the candidate
   must cite.
5. **One premise per next test.** `next_test` is one concrete test with a `falsify_if`.
6. **Identity proven.** The Savant session record must read `subq/subq-savant-1.4`; the Snap
   answer's `native` model must be `subq-snap-1.3`. A wrong model fails the round.
7. **Cheap when idle.** Unchanged snapshot hash = skip, zero model calls. `--now` only on
   operator request.
8. **Disk first, hub second.** Decisions go to `decisions.jsonl` + `Brain/SubQ Council.md`
   before any handoff; nothing lives only in chat.
9. **The operator files.** The council never submits, sends or publishes.
10. **Project separation (hard).** The snapshot reads only THIS project's state and vault (paths resolved inside the project; symlinks that resolve outside are skipped) plus the shared read-only skill catalogue. Every output lives under this project's `<state>/subq/` and `<vault>/Brain/`. Never mix another campaign's files, vault or state.

## DEPTH CONTRACT

- **C1 snapshot**: build canonical snapshot, hash it; unchanged => skip.
- **C2 survey**: Savant reads the whole snapshot, returns up to 20 validated candidates.
- **C3 decide**: Snap scores the top 10, returns `pursue_next` distribution, `escalate_best`,
  `top_ready`.
- **C4 persist**: decisions.jsonl + last.json + tick.log + `Brain/SubQ Council.md`.
- **C5 route**: the winning candidate's `skill` is loaded by the agent and its `next_test` runs;
  `escalation_log.py` records the premise as the engine's own attempt.
- **C6 verify**: the handoff above lands in the hub/vault; the next tick's snapshot sees the new
  state and changes hash.
- Exhaustion: survey valid or failed loudly (exit non-zero, state untouched); decision
  recorded with `none` when no candidate is ready.

## GATES

| Gate | Pass condition | Otherwise |
|---|---|---|
| Snapshot | state dir found, snapshot written, `snapshot_id` sha256 | stop; report the missing state dir |
| Change | snapshot hash differs from `last.json`, or `--now` given | no-op line, exit 0, no model call |
| Savant identity | session record `subq/subq-savant-1.4`, valid JSON candidates | fail round; last.json unchanged; retry next tick |
| Candidate validation | ids unique, refs project-relative, skill in catalogue, 0..1 confidence | drop the bad candidate; never pass invented refs to Snap |
| Snap identity | decision response from `subq-snap-1.3` (native model) and `pursue_next` choice present | fail round; last.json unchanged |
| Persistence | decision row appended, `last.json` updated, Brain note written | treat the tick as failed until on disk |
| Severity | the engine's severity follows the evidence, never the model's word | council output is a lead, not a finding |

## OUTPUT

```
<state>/subq/snapshot.json          snapshot metadata + snapshot_id
<state>/subq/snapshot.txt           the canonical text both models see
<state>/subq/surveys/survey-<n>.json Savant round: situation + candidates[]
<state>/subq/decisions.jsonl        one row per Snap decision (probabilities, chosen, escalate, top_ready)
<state>/subq/last.json              snapshot hash, round, chosen (unchanged-snapshot gate)
<state>/subq/tick.log               one line per run
<vault>/Brain/SubQ Council.md       readable latest decision + ranking table (provenance)
```

Tick block format (printed to the terminal, like the loop tick):

```text
===== SUBQ COUNCIL TICK <ts> =====
snapshot <id12> changed (<files> files, <chars> chars) -> round <n>
survey: <k> candidates (top <m> to Snap)
SNAP DECISION: pursue <id> (p=<p>, conf=<c>) - <title>
  kind: <kind> | impact: <impact> | skill: <skill>
  next: <next_test>
  evidence: <refs>
escalate pick: <id> (p=<p>) | top_ready: <p>
saved: <state>/subq/decisions.jsonl
brain: <vault>/Brain/SubQ Council.md
```

## ROUTING AND BOUNDARY

**This skill owns:** the council tick - canonical snapshot, Savant survey, Snap decision,
decision persistence and the Brain council note.

**It does not:** run the test, escalate a finding, write a report or change campaign state.
The winning candidate leaves here immediately to its owning skill.

| If you need | Load |
| the winning candidate is an escalation move | `escalation-on-landing` |
| the winning candidate is a chain | `chain-hunt` |
| the campaign needs one path to an asset | `total-kill` |
| a candidate needs formal proof | `verification-gate` |
| coverage doubt surfaced by the survey | `what-did-imiss` |
| too many weak leads to rank, outside the council | `impact-first` |
| the decision must land in the hub/vault | `obsidian-memory` |

## Planner output

**Planner output:** `<state>/subq/decisions.jsonl` — one row per decision with `round`,
`snapshot_id`, `chosen`, `chosen_probability`, `confidence`, `ranking`, `escalate_best`,
`top_ready`, `chosen_detail` (next_test, skill, evidence_refs, falsify_if), and
`next_skill` = the winning candidate's skill (or `campaign-autopilot` when none).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
