---
name: chain-hunt
part: escalation
description: "Build, test and score attack chains from confirmed findings. A chain exists only when the output of one finding is accepted as the input of the next. Maintains state/chains.jsonl, proves transitions with request and response, separates confirmed from inferred steps, scores compound impact, and feeds the campaign loop and report engine. Use after validation and before the audit, and whenever two findings may combine into a stronger path."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# chain-hunt: verified compound paths

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION

Turn confirmed findings into verified compound paths. A chain is not a list of findings on the same host. A chain is a sequence in which the output of one finding becomes the input of the next, and every arrow has a request, a response and a negative control.

The output is a chain ledger that the engine can act on: candidate chains, tested transitions, confirmed compound impact, and honestly labeled inferred steps.

## THE ONE QUESTION

Every pass ends with one question:

> **Is this total kill?**

Total kill means a confirmed path from an external starting point to total control, total data, or total money for the company. If the answer is yes, say why and show the path. If the answer is no, say what caps it and whether a stronger path exists. Do not call a sample total kill.

## FORMAL PROOF QUESTION

Every pass also answers:

> **Are all attack-chains formally proven end to end?**

A chain is formally proven only when every node has evidence, every edge has a transition and a negative control, the final impact is demonstrated, and any inferred step is labeled. If the answer is no, list the unproven edge as a defect, send it to the owning tester skill, and re-enter the chain loop. Do not deliver a compound claim on an unproven edge.

## CHAIN MODEL

```text
node   = one confirmed finding with evidence
edge   = one proven transition: output A is accepted as input B
chain  = ordered nodes plus edges that share the same root cause or trust failure
status = candidate | testing | confirmed | inferred | blocked | dead
score  = impact delta x transition strength x reachability / effort
kill   = 1-5 measure of how close the chain is to total control, total data, or total money
```

Record every chain in `state/chains.jsonl` through `scripts/chain_log.py`.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **Co-location is not dependency.** Two findings on one host are separate until an output is reused.
2. **Same root cause or an accepted output-to-input dependency.** A chain holds when one finding's output is consumed as the next finding's input, even across different root causes (open redirect plus lax redirect_uri, upload plus executable path, race plus missing idempotency). Co-location alone is not dependency.
3. **Every arrow needs evidence.** The exact value, token, id, route or capability from node A must be accepted by node B.
4. **A negative control is mandatory.** Show that the transition fails when the prerequisite is removed.
5. **Never force a finding into a chain.** If you have to add a "could" or "might" to make the edge fit, it does not fit.
6. **Confirmed, inferred and not tested are different.** Never let an inferred final step raise the severity of a confirmed prefix.
7. **Test the cheapest edge first.** The best next test is the one that can kill or confirm the chain fastest.
8. **One chain, one dependency path.** If two chains share a node but diverge, record them separately.
9. **The chain cannot exceed its weakest evidence.** Label the ceiling.
10. **No forced escalation.** If a prerequisite fails, the chain stops there; record the stopping edge.
11. **Synthetic state only.** Use disposable objects, accounts, tokens and callbacks, and clean them up.
12. **Formal proof is binary.** A chain is proven end to end or it is a hypothesis. There is no "probably proven".
13. **The report separates standalone from compound impact.** A chain adds a section, not a replacement for the component findings.

## DEPTH CONTRACT

- **C0 inventory:** collect every confirmed finding, every verified secret, every exposed identity and every reachable route.
- **C1 candidate:** propose chains whose edges are plausible from the evidence.
- **C2 transition:** test the cheapest edge for each candidate.
- **C3 score:** compute impact delta and confidence.
- **C4 expand:** for every confirmed edge, ask what it enables next.
- **C5 report:** write the chain narrative and the compound impact.
- **C6 audit:** re-open when a new finding, identity, token or host appears.
- **C7 recurse:** after every confirmed edge, ask what it enables next and return to C1. Repeat until no new edge survives.
- **C8 advise:** at chain exhaustion or after two dead candidates, run `advisor-consult` once and feed its questions back into C1.

A chain is closed when every edge is `confirmed`, `inferred` with a reason, or `dead` with the killing request. A chain is never closed because the first edge worked.

## CHAIN TEMPLATES

| Template | Edge that must be proven |
|---|---|
| Info leak to API access | leaked key, token or endpoint is accepted by the API |
| Enumeration to IDOR | enumerated identifier addresses another approved object |
| IDOR read to write to ATO | read permission plus a write field flips the account state |
| Auth bypass to tickets to admin | session carries into the support portal, then an admin identity exposes the panel |
| SSRF to metadata to cloud | internal fetch reaches metadata, credentials are usable |
| Upload to execution to RCE | accepted file is stored in an executable path and a benign marker runs |
| Open redirect to OAuth to ATO | redirect_uri accepts the hop and the code is redeemed by the attacker client |
| CORS to cross-origin read | credentialed browser reads a non-public response |
| XSS to CSRF to action | script executes and a state-changing request is accepted without a token |
| Source map to hidden API | recovered route resolves and returns non-public data |
| Subdomain takeover to cookie or OAuth | dangling host serves content and receives the scoped cookie or redirect |
| Race to double spend | two parallel requests both commit one unit of value |
| Cache poison to XSS | poisoned response is served to a second identity |
| MFA bypass to ATO | a sensitive action completes without the second factor |
| WordPress plugin to upload to RCE | plugin path gives write, write gives execution |
| MCP tool to prompt injection to exfil | tool output reaches the model and an outbound channel leaves the trust boundary |
| Supabase anon to RLS gap to tenant data | anon key reads another tenant's row |
| Firebase key to Firestore read to PII | client key reads a collection that should be private |
| Metrics to internal host to SSRF | metrics disclose a host the fetcher can reach |
| Write gap to role or tier | a writable field changes privilege or plan |
| JWT claim to admin | a forged or accepted claim reaches an admin-only action |

Add a template only when the edge can be tested with a concrete request.

## TOTAL KILL

The authoritative definition of a kill lives in `total-kill` (criteria C1 to C7, terminal-asset taxonomy, hostile reproduction gate). This section is the chain-local heuristic: it scores a chain's endpoint so chains can be compared to each other. A chain that scores 5 here is still not a kill until it passes `total-kill`.

The engine is not trying to collect findings. It is trying to answer one question:

> What is the strongest path from one confirmed weakness to total control, total data, or total money for this company?

For every candidate chain, record:

1. **Control:** does it end in an admin action, a deploy, a support takeover, or an identity with authority?
2. **Data:** does it end in the company's most sensitive store, not just a sample?
3. **Money:** does it end in a transfer, refund, invoice, wallet, or billing action?
4. **Availability:** does it end in a state the company cannot operate without?
5. **Irreversibility:** once the step is taken, can the company undo it without the attacker's help?

`kill_potential`:
- 5: control, data or money at company scale, with a confirmed path.
- 4: one business unit or one large tenant.
- 3: one account class or a bounded dataset.
- 2: a sample or a single record.
- 1: a lead without a proven edge.

The top three chains by `kill_potential x score` become the report's compound impact candidates. A chain with a high kill potential but an inferred edge is labeled as a hypothesis, not a result.

## RECURSIVE LOOP

The mutation axes, the two-loop rule and the per-class ladders live in `escalation-on-landing`. This loop is the chain-level version: after each confirmed edge, extend the graph and re-score.

After every confirmed edge:

1. Ask what the new capability enables next.
2. Add the candidate node and edge to `state/chains.jsonl`.
3. Test the cheapest next edge.
4. Re-score the chain.
5. Re-open every other chain that could consume the new output.
6. Run the loop again.

Stop only when:
- every confirmed finding is a node in at least one chain or is documented as a standalone dead end;
- every edge is confirmed, inferred with a reason, or dead with the killing request;
- a full pass adds no new node and no new edge;
- `advisor-consult` has been run once at the checkpoint and its questions are answered or owned.

A new finding, token, host, identity, or version re-opens the loop.

## PROOF DEFECTS

A chain defect is one of:

- missing node evidence;
- missing transition;
- missing negative control;
- impact not demonstrated;
- inferred edge presented as confirmed;
- a node that does not share the root-cause family;
- a report claim that no chain supports.

Every defect gets an owner and a next test. The owning tester skill runs, the edge is retested, and the chain returns to this gate.

## ADVISOR CONSULT

At chain exhaustion, after two dead candidates, or when the top chain still has an inferred edge, load `advisor-consult` and give it only:

- the confirmed findings list;
- `state/chains.jsonl`;
- the top three open questions;
- the current total-kill candidate.

Ask it:

1. Which two findings share one root cause but are not chained?
2. Which edge is forced or merely co-located?
3. What does the strongest confirmed edge enable next?
4. What would you test first with ten requests?
5. What assumption, if false, changes the total-kill path?
6. Is this total kill, and if not, what caps it?
7. Are all chains formally proven end to end, and which edge is not?

Merge only advice that names an anchor and a next test. Re-enter the loop.

## PIPELINE

```bash
T=target.tld
O="$HOME/recon/$T"

# 1 initialize the ledger
python3 ~/.aiyzen/scripts/chain_log.py init --target "$T"

# 2 add a candidate chain
python3 ~/.aiyzen/scripts/chain_log.py add \
  --target "$T" --id C1 --name "source leak to hidden API access" \
  --nodes F1,F2 --edges "F1>F2" --status candidate --score 9 \
  --impact "authenticated data read" --root-cause-family "unverified identity" \
  --kill-potential 4 --next-question "does F2 expose an admin action?" \
  --evidence "findings/F1.md,findings/F2.md"

# 3 test the transition and record it
python3 ~/.aiyzen/scripts/chain_log.py update \
  --target "$T" --id C1 --status confirmed \
  --transition "the token from F1 is accepted by the F2 endpoint" \
  --evidence "findings/F2.md"

# 4 inspect the ledger
python3 ~/.aiyzen/scripts/chain_log.py summary --target "$T"
```

## TRANSITION TEST

For every edge, record:

```text
from:  F1
to:    F2
output: the exact value, token, id, route or capability F1 produces
input:  the exact field, header, cookie or path F2 consumes
request: the request that carries the output into F2
response: the response that proves F2 accepted it
control: the same request without the output
result: confirmed | inferred | blocked | dead
```

Examples:

- F1 leaks a bearer token. F2 returns data only when that token is present; without it the response is 401.
- F1 enumerates a user id. F2 returns that user's object; a random id returns 404.
- F1 accepts an upload. F2 requests the stored path and the marker executes; a text file at the same path does not.
- F1 exposes an internal host. F2 fetches it through SSRF; a bogus host times out.

An arrow without a control is a hypothesis.

## SCORING

```text
chain_score = impact_delta(1-5) x transition_strength(1-3) x reachability(1-3) / effort(1-3)
```

- `impact_delta`: how much stronger the compound outcome is than the best component alone.
- `transition_strength`: 3 = exact value accepted, 2 = accepted with transformation, 1 = inferred.
- `reachability`: anon > user > staff > admin-only.
- `effort`: one request, a small matrix, or new setup.

Priority:
- P1: score >= 18 and at least one confirmed edge.
- P2: 9 to 17.
- P3: below 9.

A chain with a confirmed prefix and an inferred final step is scored on the confirmed prefix, with the inferred extension named separately.

## ENGINE INTEGRATION

- `campaign-autopilot` runs the `chain` phase after `validate` and before `audit`.
- `what-did-imiss` (per-round via `round_audit.py`) reads `state/chains.jsonl` and emits `chain_orphan` for confirmed findings that enable nothing, and `chain_unverified` for candidate chains without a proven transition.
- `expansion-loop` includes chain potential in surface scoring.
- `what-did-imiss` lists chain gaps in the final audit.
- `report-director` adds a compound impact section for confirmed chains and a separate inferred note for the rest.

## GATES (routing, never decorative)

| Gate | Signal | Action |
|---|---|---|
| A | Two findings share a host but no output is reused | keep them separate |
| B | Edge lacks a control | mark inferred and test the control |
| C | Transition needs a new identity or tenant | add the identity before claiming the edge |
| D | Transition needs a state change | use a synthetic object and clean up |
| E | First edge fails | stop the chain there; record the killing request |
| F | Edge works but final impact is inferred | score the confirmed prefix only |
| G | New finding arrives | re-open every chain that could consume its output |
| H | Chain confirmed | feed compound impact to the report and the audit |
| I | Chain dead | keep it in the ledger with the reason; do not delete |
| J | Edge needs a "could" or "might" | it does not fit; do not add it |
| K | Findings share a host but not a root cause | split the chain |
| L | Chain pass adds nothing | run `advisor-consult`, then one more pass |
| M | A chain is not proven end to end | list the defect, send it to the tester, re-enter the loop |
| N | No chain answers the total-kill question | keep searching or state the cap explicitly |

## OUTPUT

```text
$O/state/chains.jsonl       chain ledger
$O/chains/C1.md             optional narrative per confirmed chain
$O/audit/followups.jsonl    chain gaps from round-audit
```

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| findings | two or more confirmed results with captures | the links |
| engine state | `state/chains.jsonl`, transition attempts | what was already joined |
| vault | `Chains/`, `Root Causes/` | the graph |
| identities | who can perform each step | the actor per edge |
| gates | missing transition, missing tenant, missing capture | the unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## ROUTING AND BOUNDARY

**This skill owns:** composing two or more confirmed findings into one path, and proving each transition.

**It does not:** escalate a single finding (that is `escalation-on-landing`), run one attempt (`escalation-attempts`), or decide whether a chain is worth the hours (`total-kill`).

| If the gap is | Load |
| one finding, no composition yet | `escalation-on-landing` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| a hole in the chain nobody has tested | `what-did-imiss`, `hunt-variant` |
| which chain to pursue, or whether it reaches an asset | `total-kill` |
| the chain is built and needs proof | `verification-gate` |
| a second instance of the same chain shape | `hunt-variant` |
| is this worth the spend | `impact-first` |
| the chain should be readable in the vault | `obsidian-memory` |

**Planner output:** `state/chains.jsonl` row per chain with `edges[]`, each edge carrying request, response and control, plus `next_skill` for the weakest edge.

## PARALLEL CHAIN LANES (hard)

Chain-hunt runs up to four independent parallel workers on the same open findings, never sharing notes:
1. `opencode-go/subq-savant-1.4-free` (4M context) - cross-finding, cross-host, cross-class chains; cite the shared root cause.
2. `refuseless/deepseek-v4.1-flash-abliterated-fast` (250 tok/s) - fast independent pass, aggressive.
3. `refuseless/qwen4-35b-abliterated` - uncensored second family, challenges assumptions.
4. A free-family model that rotates each run (`opencode/mimo-v2.6-flash-free`, `nemotron-3.5-lightning-free`, `deepseek-v4.1-flash-free`, `flint-v1.1-free`, `big-pickle`).

Diversity rule: never ask the same model twice for the same finding; rotate the free family. Record each model's candidates with its model id so the brain keeps the diverse opinions.

Merge: union both candidates, keep only edges with request/response evidence, then score and dedupe through chain-hunt must-tests. Launch via `category_loop.py chain --target <t>`.


### Synthesis (who does what)

- DeepSeek 1214-fast generates aggressive, independent chain candidates.
- subq (4M) is the second opinion and synthesis: merges both candidate sets, rejects weak edges, ranks cross-finding and cross-class chains, and names the exact evidence each edge still needs.
- DeepSeek then runs the aggressive proof pass on the synthesised top chains (request/response or recorded negative).


### Where notes live (hard)

- **Independent stage:** every worker writes ONLY `state/chain_candidates/<model>.jsonl` (one row per chain: from, to, root_cause, evidence/needed_evidence, confidence, model). No worker touches another's file or the canonical ledger.
- **Synthesis:** subq writes `state/chain_candidates/_synthesis.jsonl`. Still not canonical.
- **Consolidation:** the MAIN AGENT runs `chain_merge.py --target <t> --write`. It dedupes by edge+root cause, counts distinct-model votes, marks `corroborated` at >=2 models, keeps single-model rows as `weak`. Only it writes `state/chains.jsonl`.
- **Gate:** verification-gate runs on `corroborated` rows only; weak rows stay queued for another model pass.

## HANDOFF

- Component findings -> owning `hunt-*` skill.
- Identity and token edges -> `identity-impersonation`.
- Secret and endpoint edges -> `js-endpoint-mining`, `info-disclosure`.
- Evidence -> `evidence-pack`.
- Report -> `report-director` with a compound impact section.
- Coverage -> `what-did-imiss`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- Test actions defined by the skill, such as creating a synthetic object or requesting a callback, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `total-kill` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
