---
name: impact-first
description: "Quality over quantity doctrine for the whole engine. Prefer a few reproducible Critical and High findings with huge proven impact over many questionable Mediums and Lows. Names the impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Use as a standing bias in triage, escalation, chaining, audit and reporting."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: triager-audit
---

# impact-first: hunt for huge meaningful impact, not bug counts

## Kill-shot mandate — think, execute, prove, demonstrate

Push every mission toward a terminal kill-shot: **mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact**. Do not stop on a route 404 or a single negative probe. Think adversarially about the primitive already on disk, rank hypotheses by expected impact, mutate one premise at a time (actor, carrier, identifier form, method, parameter, state), and execute the actual discriminating test. Prove every claim with a recorded request and response, and demonstrate the whole path from the unprivileged start to the terminal asset. An inferred escalation is a lead, never the deliverable; stop only on a proven kill-shot or a named hard gate with a reopen condition. The engagement scope and authorization rules always win.

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.


**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## MISSION

Keep the engine pointed at impact. A campaign is judged by the strongest proven finding, not by the number of rows. Ten questionable Mediums are worth less than one reproducible Critical with a clear risk story.

The output is a standing bias applied at triage, escalation, chaining, audit and report.

## THE DOCTRINE

I do not hunt for bug counts. I hunt for huge meaningful impact. I do not spend days chasing many Lows and Mediums. I focus on leads that are reproducible Critical or High and carry a huge impact or risk for the program.

These consequences make a vulnerability and a report matter:

1. Fund loss.
2. PII leak.
3. Auth bypass.
4. Real gated data leak.
5. Huge production tampering.
6. Privilege escalation.

Each must be proven, not inferred or assumed.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

## IRON RULES

1. **Impact over count.** One proven Critical beats ten questionable Mediums.
2. **Proven, not assumed.** The impact class must be demonstrated end to end.
3. **Kill the weak early.** A Low that does not escalate is closed, not padded into the report.
4. **Spend budget on leads that can reach a named impact.** Do not spread thin across trivia.
5. **The risk story is the product.** Write the impact as the attacker uses it, as a risk advisor would price it.
6. **Do not stop on a breakthrough.** A medium result is a step, not the end. Escalate, chain and think (via `escalation-thinking`) until a critical/high is demonstrated, bounded by the budget (stall rounds, max agent calls, max minutes) so it never goes bankrupt. A finding that was killed too early was not a failure of the bug, it was a failure of thinking.

## THE VALUE BAR (ruthless)

The doctrine is enforced by a number, not a vibe. `scripts/finding_value.py` scores every finding:

value = impact_weight[class] x reachability x evidence_level x novelty x chain_multiplier x payout_weight / proof_cost

`state/values.jsonl` is the ranking; `scripts/quality_gate.py` is the bar (default value 15). The campaign cannot reach the report phase without a confirmed finding at or above the bar.

- **Value is a ranking and a floor, not a veto.** P1-first orders the budget; the floor rule and the chain multiplier make sure the campaign still banks reachable Highs and keeps its own chain inputs.
- **Floor rule.** If by the P1 deadline no P1 lead exists, ship the two best proven Highs. Do not gamble the whole budget on a maybe.
- **Chain multiplier.** A Medium that is the confirmed input to a Critical keeps its weight; kill-weak only fires when its chain multiplier is 1.
- **Three-strike park.** Three falsified escalation lines on the top lead -> park it, move to the next value lead.
- **Demonstrated only.** A finding is not reportable if its impact is inferred; the evidence must be captured.
- **Forced thinking.** Every weak finding is re-surfaced every round by `escalation-thinking` until all three lenses (iterate / escalate / chain) are tried. Weak is a prompt to think, not a verdict.

## RULES OF THUMB

| Situation | Action |
|---|---|
| A Low or Medium does not escalate | record it, then move to a higher-value lead |
| A lead can reach a named impact class | spend deep time on it |
| A finding is High but impact is generic | escalate it or downgrade the claim |
| Many findings, none high impact | the campaign is not done, redirect |
| One Critical plus many Lows | ship the Critical, keep the Lows as appendix |

## DEPTH CONTRACT

### Stage 1: rank by reachable impact

- For every lead, name the best impact class it could reach.
- Rank by reachable impact and proof cost, not by count.

### Stage 2: cut

- Close leads that cannot reach a named class within budget.
- Record the cut, not a placeholder report.

### Stage 3: deepen

- Spend the budget on the top two or three impact leads.
- Use `escalation-attempts` and `chain-hunt` to push them.

### Stage 4: prove

- Prove the impact end to end with `verification-gate`.
- If the proof is inferred, do not call it proven.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | no high-impact finding in the set | redirect to the strongest impact lead |
| B | more Mediums than Highs | cut or escalate, do not pad |
| C | impact is inferred | send to `escalation-attempts` and prove it |
| D | one proven Critical exists | ship it, stop spreading |
| E | budget spent on trivia | recompute priority |

## OUTPUT

```text
audit/impact_ranking.tsv
audit/impact_decision.md
```

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| claim | finding, request, response, control | what must be proven |
| engine state | `state/verification/`, retest log | what was run |
| vault | `Evidence/`, `Reports/` | the proof on record |
| scope | program rules, exclusions | whether it counts |
| repro | clean run notes, environment delta | reproducibility |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** the doctrine of what is worth chasing: fund loss, PII, auth bypass, gated data, production tampering, privilege escalation.

**It does not:** run the escalation (`escalation-on-landing`), build the chain (`chain-hunt`), or prove it (`verification-gate`).

| If the gap is | Load |
| worth chasing, but no ladder | `escalation-on-landing` |
| worth chasing, needs a sequenced path | `total-kill` |
| worth chasing, needs a second finding | `chain-hunt` |
| not sure what was missed | `what-did-imiss` |
| worth reporting, needs proof | `verification-gate` |
| proof complete, needs a report | `report-director` |

**Planner output:** `state/impact/<finding>.json` with `class`, `reach`, `ceiling`, `worth` and `next_skill`.


## TOTAL-KILL DOCTRINE (hard, standard)

Escalation never stops at Medium or Low. Every finding is pushed until it reaches **Critical/P1** (a total kill) or it is closed negative after **two different-premise loops** plus a named hard gate. Medium/Low are unfinished work, not deliverables. The operator reports Critical and High only; the engine must keep the loop alive until each finding is either total-killed or provably dead.

- Checkpoint each attempt: premise changed -> result -> next best escalation.
- A finding without a `total_kill: true` flag in `state/findings.jsonl` stays on top of `Brain/TOP.md` and `category_loop next`.
- A close needs: two independent premises falsified, a named gate, and a recorded negative.

## HANDOFF

- Next high-impact lead -> `total-kill`.

- Escalation -> `escalation-attempts`.
- Chaining -> `chain-hunt`.
- Proof -> `verification-gate`.
- Report -> `report-director`, `zendesk-report`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `campaign-autopilot` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
