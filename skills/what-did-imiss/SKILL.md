---
name: what-did-imiss
part: triager-audit
description: "Adversarial audit in three modes. Per-round mode computes deterministic coverage and an owned worklist after every hunt round. Final mode reconstructs what was actually tested, then finds the endpoints, parameters, cells, identities, tool failures, same-root-cause clusters and unfinished chains the hunt skipped. Graph mode audits the Obsidian vault against the engine: findings with no source, reports with no findings, root causes with no findings, phantom nodes, orphaned claims and dangling links. Includes a recursive miss loop, advisor consult, total-kill test and coverage reconciliation."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# what-did-imiss (post-hunt audit)

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION
After a hunt is declared finished, independently answer one question with evidence: **what did we miss, and what is the cheapest test that would prove or kill it?** The audit reconstructs the hunt from its artifacts instead of trusting its summary. It is read-only by default: it produces a gap ledger and prioritized follow-ups, then hands them back to the owning skills.

## AGGRESSION DOCTRINE
1. **The summary is a claim, not evidence.** Rebuild coverage from `state/`, `urls/`, `mine/`, `disclosure/` and `findings/`.
2. **A quiet result is a hypothesis.** Zero-yield tools, empty files and `n/a` cells are audited before they are accepted.
3. **Every gap needs an anchor.** "Could be IDOR" is not a task; "endpoint `/api/v2/invoices/{id}` returned 200 anon but was never replayed as user B" is.
4. **Do not repeat work.** A gap is only real if the existing test was absent, single-state, weakly evidenced, or broken by a tool failure.
5. **Challenge conclusions once, with the exact request.** Attack the evidence, not the author.
6. **No invention.** Every missed opportunity must trace to a discovered artifact or a documented absence.
7. **The audit ends on coverage of the audit, not on a feeling.** Every artifact reviewed, every untested item classified, every follow-up has an owner and a command.

## THE ONE QUESTION

Every audit ends with one question:

> **Is this total kill?**

If yes, name the confirmed path and show why it reaches total control, total data, or total money. If no, name the cap and the strongest missing edge. A sample is not total kill.

## FORMAL PROOF QUESTION

Every audit also answers:

> **Are all attack-chains and reports formally proven end to end?**

If not, list each unproven node or edge as a defect, assign it to the tester skill, and loop back. A report with an inferred edge in its headline is not proven.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES
1. Read the state files before reading any prose report.
2. Cite file and row for every claim (`state/gaps.tsv:14`, `mine/proof.tsv:203`).
3. Separate `not tested` from `tested and failed` from `tested and passed`. These are different gaps.
4. A cell marked `n/a` without a reason and a request is `not tested`.
5. A finding without a request/response pair is a lead, not a result.
6. Do not duplicate an existing follow-up; merge by root cause.
7. Do not propose a test that already exists in `loop.jsonl` with the same identity and outcome.
8. Stay inside the original scope; a scope expansion is a recommendation, not an audit finding.
9. Never paste customer PII into the audit; reference the artifact.
10. The audit does not execute follow-ups except cheap read-only confirmations; execution belongs to the owning skill.

## DEPTH CONTRACT
- **A1 inventory:** every artifact class located and read.
- **A2 coverage:** surface discovered vs surface tested, per host, endpoint, parameter, bundle, identity and cell.
- **A3 evidence:** every finding and every `n/a` checked for a request/response anchor.
- **A4 failures:** every tool/source that returned zero unexpectedly, errored, or was never run is logged.
- **A5 reasoning:** every prior conclusion is tested for a leap (single observation, wrong identity, stale state, version drift).
- **A6 synthesis:** every gap classified, deduplicated, scored, and assigned to one owning skill with the next command.
- **A7 graph:** the vault graph reconciled against the database; missing, phantom, unproven and orphaned nodes each assigned an owner.
- **Exhaustion:** all six stages complete, `audit/gaps_audit.tsv` fully dispositioned, and the final verdict answers coverage, meaningful gaps and follow-up count.
- **Re-entry:** the audit re-opens itself when a follow-up produces a new host, endpoint, identity or token stage.

## INPUT MAP
| Artifact | What it proves | What it does not prove |
|---|---|---|
| `state/loop.jsonl` | which nodes were tested, in which identity, with what result | which cells were skipped |
| `state/gaps.tsv` | which cells are still pending | whether a pending row was silently copied forward |
| `mine/proof.tsv` | endpoint status/size/type/hash | authorization across identities |
| `mine/urls.txt` | discovered endpoints | that any were tested |
| `state/params.txt` | parameter surface | that any parameter was fuzzed |
| `urls/js.txt` + `state/deob.tsv` | bundle corpus and map status | that recovered source was re-mined |
| `disclosure/classified.tsv` | artifact veracity | blast radius or chaining |
| `osint/identities.jsonl` | identity census | that accounts or breaches were checked |
| `identity/registrations.tsv` | identity stages | cross-host replay |
| `findings/` | claimed results | evidence quality |
| `state/sources.tsv` | per-source yield | that a zero is genuine |
| `<vault>/vault-graph.json` | which claims exist and how they connect | that the graph matches the database |
| `<vault>/vault-gaps.tsv` | structural defects the curator already knows | whether a node is a stale copy |

## PER-ROUND MODE
After every hunt round, `campaign-autopilot` calls this skill in per-round mode. The deterministic script runs first, then the model audits its output.

```bash
python3 ~/.aiyzen/scripts/round_audit.py --target target.tld --round 2
```

Read `audit/round-2.md` and `audit/round-2.json`. Verify each count against the named artifact, add judgment rows to `audit/followups.jsonl` only where the script cannot see context, and hand every open row to its owner. The round is closed only when the ledger is fully owned.

Per-round mode differs from the final mode:
- Per-round checks the current round, scores gaps and builds the next worklist.
- Final mode runs the full six-stage audit, challenges prior conclusions and writes `MISSED.md`.
- Graph mode reconciles the vault against the engine and returns structural gaps to `obsidian-memory` and test gaps to the `hunt-*` owners.

Do not skip the final mode because the round audits passed. Do not run the full final mode every round.


## MODE G — GRAPH AUDIT

The vault is a second coverage surface: **nodes are claims, edges are proofs**. A claim with no edge to its source is unproven; a proof with no claim is lost work. This mode audits the graph, then reconciles it with the engine.

```bash
python3 ~/.aiyzen/scripts/vault_graph.py --vault <vault> --check
```

Read `vault-graph.json` and `vault-gaps.tsv`, then answer five reconciliations:

| Check | Defect | Owner |
| an engine fact has no intent pursuing it | orphan lead: work lost between notes | `lead-watchdog` |
| a finding in the engine DB has no vault node | missing node: a result nobody can read | `obsidian-memory` |
| a vault finding has no engine id, or its id is unknown to the DB | phantom node: stale, invented, or mis-typed | `obsidian-memory`, then this skill if the claim is real |
| a finding node has no `source` or no `evidence` | provenance gap: the claim cannot be checked | `obsidian-memory` |
| a report node lists no findings | lost source: the report cannot be traced to what it reports | `obsidian-memory` (and `report-director` if the finding is real) |
| a root cause has no findings, or a finding has no root cause | orphaned class: the grouping is broken | this skill: find the missing finding, or merge the class |

**Orphan leads.** Every fact or lead must be pursued by at least one intent. A lead with no intent is a missing lead, not a note: `scripts/watchdog.py` writes the queue and `lead-watchdog` relaunches it. Run both in this mode.

**Single-attempt leads.** A lead that was probed once and left is neither proven nor closed. `scripts/lead_audit.py` writes `audit/stale_leads.tsv` with the next angle per lead. Every row becomes a new intent on that angle; a lead may only close after two different-premise negatives or a named gate. This is the failure that let a live campaign lose a candidate for days while a human watched the feed.

Graph-derived test gaps (route these to hunt skills, not to the curator):

- a root cause with one finding and many sibling endpoints in the graph means the class was tested once. Send it to `hunt-variant`.
- a chain whose edge points at a node with no evidence is a hypothesis, not a chain. Send the unproven edge to `escalation-on-landing`.
- an identity node with no session or finding attached is an untested actor. Send it to the owning `hunt-*` with a concrete replay.
- a finding reachable from the hub in more than four hops is effectively invisible to a new reader. Send it to `obsidian-memory`.

The graph mode does not edit nodes. It produces rows and owners. The curator writes, the hunt skills test.

## DEEPER LOOPS

The audit is not a single report. It is a loop that keeps asking until the map stops changing.

### 1. Recursive miss loop

After the per-round or final audit:

1. Route every gap to its owner.
2. Run `chain-hunt` on every confirmed finding that is not already a chain node.
3. Run the owning hunt skill for every `surface_gap`, `cell_gap`, `identity_gap`, `tool_gap` and `evidence_gap`.
4. Re-run the audit.
5. Repeat until a full pass adds no new host, endpoint, parameter, identity, finding or chain edge.

A gap that produces no new evidence is closed with the request that killed it. A gap that produces a new node re-opens the audit.

### 2. Same root cause

Before adding a new task, ask whether it shares a root cause with an existing finding:

- unverified identity or domain trust;
- tenant-blind query or missing owner filter;
- unsafe fetch or server-side request;
- client-side trust in a value;
- missing authorization at one layer;
- state machine or accounting error;
- parser differential;
- secret or source exposure.

Findings with the same root cause are one report and one chain family. Do not split them into separate tasks because the paths differ.

### 3. Total kill

Ask the question the report must answer:

> What is the strongest confirmed path from one weakness to total control, total data, or total money for this company?

If the current findings only reach a sample, say so. If a chain reaches control, data or money at company scale, mark it as the top compound candidate and verify the final edge. Do not call a sample "total kill".

### 4. Advisor consult

At final audit, after two stagnant rounds, or when every chain is inferred, load `advisor-consult` once. Give it the snapshot, not the chat. Merge only anchored advice, then re-run the affected skill and the audit.

### 5. Random adversarial sweep

On a final pass, pick one area the threat model or current plan calls safe, low-risk or out of scope and test it without the existing assumptions. Pick randomly from the host or endpoint list; do not choose the comfortable area. This is the deliberate search for the angle the plan excluded.

### 6. Reality check

Do not let the audit become a yes-man for the plan. For every confirmed finding and every confirmed chain:

1. write the strongest counter-hypothesis;
2. name the one test that would disconfirm it;
3. run the test or record why it is blocked;
4. keep at least one rejected hypothesis per class;
5. if the advisor agrees with everything, run a dissent pass and ask what the plan is wrong about.

Record rows with `state_log.py challenge`. If there are no counter-hypotheses, the audit is incomplete even when coverage is complete.

### 7. Coverage reconciliation

Before the verdict, reconcile every coverage row:

- every open row has an owner and a next test;
- every resolved row has the request that resolved it;
- every excluded row has a reason;
- every confirmed finding is in a chain or documented as standalone;
- every inferred chain edge has a stated reason.

An open row sitting next to its own resolution is a defect.

## AUDIT PIPELINE
```bash
D=target.tld; O="$HOME/recon/$D"; A="$O/audit"; mkdir -p "$A"
: > "$A/gaps_audit.tsv"; : > "$A/tool_failures.tsv"

# A1 inventory: what exists, what is missing
find "$O" -maxdepth 3 -type f 2>/dev/null | sed "s#$O/##" | sort > "$A/inventory.txt"
for f in state/loop.jsonl state/gaps.tsv mine/proof.tsv mine/urls.txt state/params.txt \
         urls/js.txt state/deob.tsv disclosure/classified.tsv osint/identities.jsonl \
         identity/registrations.tsv; do
  [ -e "$O/$f" ] && printf 'present\t%s\n' "$f" >> "$A/presence.tsv" || printf 'MISSING\t%s\n' "$f" >> "$A/presence.tsv"
done

# A2a hosts: discovered vs touched vs never tested
sort -u "$O/hosts.txt" 2>/dev/null > "$A/hosts.sorted"
awk -F'\t' 'NF>=3{print $3}' "$O/state/loop.jsonl" 2>/dev/null | sort -u > "$A/hosts.tested"
comm -23 "$A/hosts.sorted" "$A/hosts.tested" > "$A/hosts.untested"
printf 'hosts_total\t%s\nhosts_tested\t%s\nhosts_untested\t%s\n' \
  "$(wc -l < "$A/hosts.sorted")" "$(wc -l < "$A/hosts.tested")" "$(wc -l < "$A/hosts.untested")" > "$A/host_coverage.tsv"

# A2b endpoints: discovered vs proved
sed -E 's#^https?://[^/]+##; s#\?.*##' "$O/mine/urls.txt" 2>/dev/null | sort -u > "$A/endpoints.discovered"
sed -E 's#^https?://[^/]+##; s#\?.*##' "$O/mine/proof.tsv" 2>/dev/null | awk '{print $2}' | sort -u > "$A/endpoints.proved"
comm -23 "$A/endpoints.discovered" "$A/endpoints.proved" > "$A/endpoints.unproved"

# A2c parameters: surface vs inject queue coverage
sort -u "$O/state/params.txt" 2>/dev/null > "$A/params.sorted"
grep -oE '[?&][a-zA-Z0-9_]+=' "$O/state/inject_queue.txt" 2>/dev/null | tr -d '?&=' | sort -u > "$A/params.queued"
comm -23 "$A/params.sorted" "$A/params.queued" > "$A/params.unqueued"

# A2d bundles: corpus vs deobfuscation status
wc -l < "$O/urls/js.txt" 2>/dev/null > "$A/js.total"
grep -c 'map=hit\|unpack=done' "$O/state/deob.tsv" 2>/dev/null > "$A/js.done"

# A3 evidence: findings without a request/response pair
for f in "$O"/findings/*; do
  [ -f "$f" ] || continue
  req=$(grep -cE '^(GET|POST|PUT|PATCH|DELETE|OPTIONS) |HTTP/[0-9]|curl ' "$f" 2>/dev/null)
  [ "$req" -eq 0 ] && printf 'no-request\t%s\n' "$f" >> "$A/findings.weak"
done

# A4 failures: zero-yield sources, failed fetches, missing maps
awk -F'\t' '$2==0{print "source-zero\t"$1}' "$O/state/sources.tsv" 2>/dev/null >> "$A/tool_failures.tsv"
grep -E 'fetch=fail|map=invalid' "$O/state/deob.tsv" 2>/dev/null | cut -f1 | sed 's/^/bundle\t/' >> "$A/tool_failures.tsv"
grep -E '\tpending\t' "$O/state/gaps.tsv" 2>/dev/null | cut -f1,2 | sed 's/^/cell-pending\t/' >> "$A/gaps_audit.tsv"
grep -E '"accounts":"pending"|"breach":"pending"' "$O/state/identities.jsonl" 2>/dev/null | sed 's/^/identity-pending\t/' >> "$A/gaps_audit.tsv"

# A5 reasoning: unmatched discoveries that never entered a test
grep -E '/(admin|internal|debug|private|v[0-9]+)/' "$A/endpoints.unproved" 2>/dev/null | head -50 > "$A/priority_unproved.txt"
```

## GAP TAXONOMY
| Type | Definition | Example anchor |
| `surface_gap` | discovered asset/endpoint/parameter never tested | URL in `mine/urls.txt`, absent from `proof.tsv` |
| `cell_gap` | matrix cell unmarked or `n/a` without evidence | row in `gaps.tsv` |
| `identity_gap` | tested in one state only (anon, user A, one tenant) | endpoint in `loop.jsonl` with one identity |
| `evidence_gap` | conclusion rests on status only, or no response pair | finding without request |
| `tool_gap` | tool failed, timed out, or returned zero unexpectedly | `sources.tsv` zero, `deob.tsv` fetch=fail |
| `chain_gap` | a lead suggested a second step that was never walked | finding mentions a follow-up but no node |
| `root_cause_gap` | several findings share one root cause but are split or unchained | repeated pattern across findings |
| `advisor_gap` | the final audit has no independent pass | no `state/advisor/` artifact |
| `total_kill_gap` | no confirmed path to control, data or money is named | top chain missing or capped at a sample |
| `proof_gap` | a chain or report is not formally proven end to end | inferred edge in headline, missing transition or control |
| `agreement_gap` | claims are accepted without a counter-hypothesis | no `challenges.jsonl` rows, no rejected idea |
| `scope_gap` | exclusion is stale or unsupported | `excluded.tsv` without evidence |

## EVIDENCE STANDARD
Every audit claim carries one label and one anchor:

- `OBSERVED`: reproducible request/response or file row.
- `DERIVED`: deterministic from observed rows (coverage math).
- `INFERRED`: interpretation supported by one or more observations.
- `HYPOTHESIS`: untested opportunity with a concrete trigger.

A missed opportunity is reportable only as `OBSERVED` surface plus `HYPOTHESIS` impact plus a named next test. No anchor, no task.

## RE-TEST GATE
Re-test a path only when at least one is true:

1. **New identity:** a role, tenant or account that did not exist during the test.
2. **New state:** the object changed (paid, approved, archived, expired).
3. **New version/host:** `/v2`, mobile build, sibling host, new port.
4. **Weak evidence:** the original test had no response pair, one status code, or a single observation.
5. **Tool failure:** the original run errored, timed out, or returned zero unexpectedly.
6. **Chain unlocked:** a later finding makes the earlier path reachable.

If none apply, reference the existing node and do not create a duplicate task.

## PRIORITY MODEL
```text
priority = impact(1-5) x reachability(1-5) x evidence_weakness(1-3) / effort(1-3)
```
- `impact`: money, auth, admin, PII, cross-tenant > internal data > content.
- `reachability`: anon > user > staff > admin-only.
- `evidence_weakness`: no test (3), single-state (2), tested with weak proof (1).
- `effort`: one request (1), a small matrix (2), new setup/account (3).

P1 >= 20, P2 10-19, P3 < 10. Round and order within tiers by chain potential.

## ASSUMPTION CHALLENGE (run on every prior conclusion)
For each finding or "nothing found" claim, answer:

1. What is the exact request that supports it?
2. Was it replayed as a second identity and a second tenant?
3. Did any tool in that path return zero or error?
4. Is the conclusion based on one observation, one page, or one role?
5. Was the tested version/host the same as the one users actually use?
6. Did a later discovery change the premises (new host, endpoint, token, role)?
7. If the claim were false, what would the evidence look like? Was that checked?
8. What is the cheapest request that could overturn it?

A claim that fails 2, 3, 4 or 6 becomes a follow-up, not a fact.

## OUTPUT
Write `$O/audit/MISSED.md` in exactly this shape, plus `gaps_audit.tsv` for machine use.

```markdown
# What Did We Miss?

## Audit scope
Artifacts read, date, coverage numbers (hosts, endpoints, params, bundles, identities, cells).
If an artifact is missing, say so and mark the audit `limited`.

## 1. Missed Opportunities
Each item: what was overlooked, the artifact anchor, why it matters, the cheapest next test.
Ordered by priority. No item without a row or URL.

## 2. Untested Areas
Surface gaps, cell gaps, identity gaps. Name the class and the exact untested combination.
No generic vulnerability checklists; only combinations present in the artifacts.

## 3. Suspicious Evidence
Observations that deserve another look: odd status/size, inconsistent auth, unexpected
zero from a tool, a finding with one observation, a chain suggested but not walked.
State what would confirm and what would kill it.

## 4. Recommended Actions
- P1: high-value, concrete command, owning skill, expected signal
- P2: worth investigating
- P3: low-priority, cheap
Each item: `anchor -> action -> owner -> success signal`.

## 5. Final Verdict
- Hunt coverage: Good / Incomplete
- Meaningful gaps: Yes / No
- Follow-up tasks: N (P1 x, P2 y, P3 z)
- Audit confidence: High / Medium / Low (with reason)

## Appendix
Coverage table, tool failures, challenged claims, dedupe log.
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | state files missing or empty | mark audit `limited`; audit the summary and report the missing evidence as a gap |
| B | host in `hosts.txt` absent from `loop.jsonl` | `surface_gap`; assign to `expansion-loop` with a first request |
| C | endpoint in `urls/` or `mine/urls.txt` absent from `proof.tsv` | `surface_gap`; probe method x host, then identity |
| D | parameter in `params.txt` absent from `inject_queue.txt` | `surface_gap`; stamp and fuzz before closing |
| E | cell `n/a` without reason/request | reclassify as `not tested`; reopen the cell |
| F | finding without request pair | `evidence_gap`; reproduce or demote |
| G | source/tool zero or error | `tool_gap`; rerun with parity check before accepting |
| H | one identity only | `identity_gap`; replay with second user/tenant |
| I | every gap dispositioned and no P1 open | verdict; hand off follow-ups; audit complete |
| J | two findings share a root cause but are separate tasks | merge into one report and one chain family |
| K | no total-kill candidate named | run the total-kill question and chain the strongest path |
| L | no advisor pass at final | load `advisor-consult` once and merge anchored advice |
| M | coverage row open but already resolved | reconcile the row before verdict |
| N | no chain/report is proven end to end | list proof defects, hand to tester, loop back |
| O | every claim is accepted and nothing is rejected | run reality check and force a counter-hypothesis |
| P | total-kill answer missing | name the cap or keep searching |

## FORCED PIVOTS (when the hunt looks complete)
1. Read the least-visited artifact class: usually `disclosure/`, `osint/` or `identity/`.
2. Take the highest-score endpoint with the fewest tests and replay it in one new identity.
3. Walk every "next step" sentence in `findings/` and check whether a node exists.
4. Compare the earliest and latest `loop.jsonl` rows for the same endpoint; state drift is a lead.
5. Re-read every `n/a` and ask what request would have decided it.
6. Look for endpoints that returned 200 but never appeared in a matrix cell.
7. Check the newest host: it often has the oldest auth model.
8. Ask what a second, independent hunter would test first, then check if it was tested.

## PITFALLS
- Auditing the report instead of the state files produces confident nonsense.
- Counting a URL in `urls/` as tested because it was crawled.
- Treating `n/a` as coverage.
- Re-running a test that already has the same identity and outcome; merge instead.
- Generating a generic OWASP list; use only combinations the artifacts support.
- Inventing impact to justify a task; anchor first, then score.
- Ignoring tool failures because the rest of the hunt looked productive.
- Turning the audit into a second hunt; it recommends, it does not execute.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| engine state | `state/`, `audit/`, `findings/`, coverage ledger | what was actually tested |
| vault | `vault-graph.json`, `vault-gaps.tsv`, `Sessions/` | which claims exist and how they connect |
| database | findings, assets, intents, activity | the authoritative set |
| prior audits | `MISSED.md`, followups | what was already found missing |
| scope | program rules | what counts as a gap |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | not reachable | record negative, next surface |
| B | one works | vary axis |
| C | impact | `escalation-on-landing` -> chain |
| D | no signal | park with bound |

## ROUTING AND BOUNDARY

**This skill owns:** auditing coverage: which endpoints, parameters, cells, identities, chains and root causes the hunt skipped.

**It does not:** escalate a specific finding (`escalation-on-landing`) or prove one (`verification-gate`).

| If the gap is | Load |
|---|---|
| the miss is a missing ladder | `escalation-on-landing` |
| the miss is an untested hop in a chain | `chain-hunt` |
| the miss is a payload that never landed | `exploit-completion` |
| the miss is a whole vulnerability class | the matching `hunt-*` from the `total-kill` router |
| the miss is proof quality | `verification-gate` |
| too many misses to rank | `impact-first`, `total-kill` |
| the fixed draft must pass the gate | `hostile-gate-runner` |
| the finding set needs disposition, not coverage | `triage-audit` |
| a claim needs a reality check from the log | `state-log` |

**Planner output:** `state/miss-audit/<round>.md` with a ranked gap list, each row naming `owning_skill`.
## HANDOFF

- Next high-impact lead -> `total-kill`.
Each follow-up names one owner:

- surface/cell gaps → `expansion-loop`
- new hosts → `asset-harvest` / `host-coverage`
- unproved endpoints → `url-normalization` then the matching hunt
- unqueued parameters → injection skills
- bundles without maps → `js-deobfuscation`
- unclassified artifacts → `info-disclosure`
- pending identities → `osint-footprint` / `identity-impersonation`
- unexplored chains → `chain-hunt`
- independent challenge → `advisor-consult`

The audit is complete when `MISSED.md`, `gaps_audit.tsv` and the handoff list exist, and the verdict is explicit. If nothing meaningful was missed, say so directly and show the coverage numbers that justify it.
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
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
