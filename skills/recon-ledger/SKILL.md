---
name: recon-ledger
description: "Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition. Prevents silent gaps between scope and testing. Use after scope-policy and alongside asset-harvest, url-js-harvest and url-normalization."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: recon
---

# recon-ledger: no asset without a row

## MISSION

Keep one authoritative ledger of what recon found, what it converted into testable surface, and what is still open. The ledger is the source of truth for coverage from scope to the test matrix.

The output is a clean, deduped ledger with every asset accounted for and a visible open-gap queue.

## WHEN TO USE

- After `scope-policy` defines the boundary.
- While `asset-harvest`, `url-js-harvest` and `url-normalization` run.
- Before `test-matrix`, `host-coverage` and `what-did-imiss`.

## IRON RULES

1. **Scope is the spine.** Every row traces to an in-scope token.
2. **Source parity.** Each discovery source is recorded, and a source that returned nothing is recorded too.
3. **No silent dedupe.** Merge duplicates with a pointer, never by deletion.
4. **Open gaps are named.** Every untested asset has a row and a closure condition.
5. **No row without provenance.** Source, tool and timestamp on every asset.

## DEPTH CONTRACT

### Stage 1: seed

- Read the scope contract from `scope-policy`.
- Create the root rows: apex, CIDRs, wildcards, subsidiaries, acquisitions, mobile apps, repos.

### Stage 2: expand

- Run each source: CT, crt.sh, CertSpotter, OTX, ASN, DNS brute, permutations, PTR, vhosts, JS, archives, breach.
- Record the count each source returned.

### Stage 3: classify

- Mark each asset: live, dead, parked, takeover-candidate, duplicate.
- Mark each endpoint: dynamic, static, API, auth, upload, unknown.

### Stage 4: gap queue

- Every asset with no test row becomes a gap.
- Every gap gets an owner skill and a closure condition.

## LEDGER

```text
asset	source	tool	timestamp	state	endpoints	owner	closure
```

State values: `live`, `dead`, `parked`, `takeover`, `duplicate`, `open-gap`.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | scope token with no row | create the root row |
| B | source returned zero | record the zero, do not assume absent |
| C | live asset with no endpoints | hand to `url-js-harvest` |
| D | endpoint with no test row | hand to `test-matrix` |
| E | open gap older than one round | escalate to `what-did-imiss` |

## OUTPUT

```text
recon/ledger.tsv
recon/sources.tsv
recon/gaps.tsv
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## ROUTING AND BOUNDARY

**This skill owns:** Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |

## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF

- Endpoint expansion -> `url-js-harvest`, `url-normalization`.
- Coverage proof -> `host-coverage`.
- Test cells -> `test-matrix`.
- Missed surface -> `what-did-imiss`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish.
