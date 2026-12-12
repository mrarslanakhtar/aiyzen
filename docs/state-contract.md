# AIYZEN state contract

One pipeline, one artifact per stage. Every skill writes the artifact named here and nothing else; the planner reads only these files, never prose.

## Stages and artifacts

| Stage | Owner skill | Artifact | Written by | Read by |
|---|---|---|---|---|
| Recon | `asset-harvest`, `url-js-harvest`, `host-coverage` | `state/recon/assets.jsonl` | recon skills | `test-matrix`, `total-kill` |
| Test | the `hunt-*` skill for the class | `state/tests/<skill>/results.jsonl` | that skill | `escalation-on-landing`, planner |
| Escalate | `escalation-on-landing`, `escalation-attempts` | `state/escalation_attempts.jsonl` | both | `chain-hunt`, planner |
| Chain | `chain-hunt` | `state/chains.jsonl` | `chain-hunt` | `total-kill` |
| Kill | `total-kill` | `state/total_kill/kill-queue.json` and `state/total_kill/kills.jsonl` | `total-kill` | planner |
| Prove | `verification-gate` | `state/verification/<id>.json` | `verification-gate` | `report-director` |
| Report | `report-director` | `state/reports/<id>/base.md` | `report-director` | platform skill, operator |
| Audit | `what-did-imiss`, `triage-audit` | `state/miss-audit/<round>.md` | both | planner |

## Row schema

Every JSONL row carries the same five fields so the planner can read any stage:

```json
{"id":"...","stage":"test|escalate|chain|kill|prove","surface":"...","result":"...","confidence":"observed|derived|inferred","next_skill":"...","next_test":"...","success":"...","ts":"..."}
```

`next_skill` is the routing decision. `next_test` and `success` are what the planner dispatches. A row without `next_skill` is incomplete.

## Precedence

The planner walks the stages in this order and stops at the first open row:

1. `state/total_kill/kill-queue.json` with `primary` open
2. `state/chains.jsonl` with an unconfirmed, non-dead edge
3. `state/escalation_attempts.jsonl` with a `next_skill`
4. `state/tests/*/results.jsonl` with a `next_skill`
5. `state/recon/assets.jsonl` if no test has run

A confirmed kill pre-empts everything and routes to `verification-gate`.

## Rules

- One writer per artifact. Two skills writing the same file is a defect.
- Append-only for JSONL; rewrite only for the kill queue.
- No prose in state. Prose lives in the vault and the report.
- Every artifact is disposable: deleting `state/` restarts the campaign, it does not lose evidence, because evidence lives with the captures.

## Dispatch

`scripts/plan_next.py --root <work dir>` prints the next dispatch as JSON. That is the only interface the planner needs.
