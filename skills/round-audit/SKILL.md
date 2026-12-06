---
name: round-audit
description: "Deterministic per-round audit that turns state files into a coverage report and an owned follow-up ledger. Runs after every hunt round, before the next round. Complements what-did-imiss, which is the final adversarial audit. 中文触发词：轮次审计、覆盖、缺口、复盘、followup、每轮"
version: 3.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# round-audit

## MISSION
After every hunt round, compute what was actually covered, what was skipped, and who owns each gap. The model reads the report and chooses within a row; the numbers are deterministic so a confident summary cannot hide a missing test.

## IRON RULES
1. **State files first, prose second.** Read `state/`, `urls/`, `mine/`, `audit/`, `findings/`.
2. **A gap needs an anchor.** Host, endpoint, parameter, bundle, cell, identity, file or tool.
3. **Every gap gets one owner.** No orphan rows.
4. **No duplicate work.** If the same identity and outcome already exist, merge.
5. **No invented coverage.** A crawled URL is not a tested endpoint.
6. **Every round closes with a verdict.** `covered` or `incomplete`, with counts.
7. **The audit is read-only.** It recommends; the owning skill executes.

## DEPTH CONTRACT
- **R1** inventory the artifacts and note missing files.
- **R2** compute hosts, endpoints, parameters, bundles, cells, identities and finding evidence.
- **R3** classify each gap by type and owner.
- **R4** score and sort the ledger.
- **R5** publish `round-N.md`, `round-N.json`, `followups.jsonl`.
- **R6** compare with the previous round; if nothing new, trigger a checkpoint and a pivot, not a stop.

## PIPELINE
```bash
T=target.tld

# deterministic audit for the current round
python3 ~/arsenal-skills/scripts/round_audit.py --target "$T" --round 1

# human report and machine ledger
sed -n '1,120p' "$HOME/recon/$T/audit/round-1.md"
jq '.counts, .by_owner, .verdict' "$HOME/recon/$T/audit/round-1.json"
```

## GAP TYPES
| Type | Anchor | Owner |
|---|---|---|
| `host_untested` | host in `hosts.txt` absent from `loop.jsonl` | `asset-harvest` then `expansion-loop` |
| `endpoint_unproved` | URL in `urls/` or `mine/urls.txt` absent from proof and loop | `url-normalization` |
| `param_unqueued` | parameter in `state/params.txt` absent from `inject_queue.txt` | `url-normalization` |
| `bundle_undone` | JS in `urls/js.txt` absent from `state/deob.tsv` | `js-deobfuscation` |
| `cell_pending` | pending row in `state/gaps.tsv` | `expansion-loop` |
| `identity_pending` | pending account or breach in `state/identities.jsonl` | `identity-impersonation` |
| `evidence_gap` | finding without request or response | `report-director` |
| `tool_gap` | zero source, failed fetch, invalid map | owning harvest skill |

## ROUND COMPARISON
```bash
prev=$(ls "$HOME/recon/$T/audit/"round-*.json 2>/dev/null | sort -V | tail -2 | head -1)
cur=$(ls "$HOME/recon/$T/audit/"round-*.json 2>/dev/null | sort -V | tail -1)
jq -s '.[0].counts as $a | .[1].counts as $b | {delta: ($b | with_entries(.value -= ($a[.key] // 0)))}' "$prev" "$cur"
```
If every delta is zero, the round added no new evidence. Run the forced pivots from `expansion-loop`, then audit again. Do not record a stop.

## GATES (routing, never decorative)
| Gate | Signal | Action |
|---|---|---|
| A | State files missing | audit is limited; list the missing artifact as a gap |
| B | Hosts discovered but untested | `host_untested` rows with a first request |
| C | Endpoints discovered but unproved | method and identity matrix rows |
| D | Parameters never stamped | `param_unqueued` rows |
| E | Bundles without maps | `bundle_undone` rows |
| F | Findings without a request pair | `evidence_gap` rows, reproduce or demote |
| G | All gaps owned and no P1 open | verdict `covered`; hand to final audit |
| H | Two rounds with zero delta | checkpoint and forced pivot |

## OUTPUT
```
audit/round-N.md          human report with counts and top actions
audit/round-N.json        machine report
audit/followups.jsonl     one owned action per line
```

## HANDOFF
`campaign-autopilot` reads `followups.jsonl` to build the next hunt worklist. `what-did-imiss` reads the whole audit trail for the final adversarial pass. `report-director` uses the coverage numbers to support the "what was tested" statement in the report.
