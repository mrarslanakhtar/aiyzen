---
name: test-matrix
description: "Per-host, per-vulnerability-class test coverage matrix. One cell per host and bug class, each with status, result, evidence and priority. Computes coverage percentage and a ranked gap queue so no host and no class is silently skipped. Use when testing starts and refresh it after every round. 中文触发词：测试矩阵、覆盖、类目、缺口、test"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: test
---

# test-matrix: every host, every class, one cell

## MISSION

Prove that testing was systematic. Each cell answers one question: for this host and this bug class, was it tested, and what happened. Coverage is computed, not claimed.

The output is a matrix, a coverage number, and a ranked gap queue.

## WHEN TO USE

- After `recon-ledger` has live assets and endpoints.
- At the start of testing, and refreshed after every round.
- Before `what-did-imiss` and any report.

## IRON RULES

1. **One cell per host and class.** No cell without an owner and a status.
2. **Empty is a result.** `not-applicable` and `tested-clean` are recorded, not blank.
3. **Evidence or it did not happen.** Every finding cell references a request, a response and a screenshot.
4. **Refresh after every round.** New hosts add columns, new classes add rows.
5. **Coverage is arithmetic.** Tested divided by applicable, shown openly.

## DEPTH CONTRACT

### Stage 1: build the axes

- Rows: live hosts from `recon-ledger`.
- Columns: bug classes from the catalog, for example IDOR, SSRF, XSS, SQLi, auth, upload, logic, cache, smuggling, GraphQL, JS secrets.

### Stage 2: fill cells

Status per cell: `tested-clean`, `tested-finding`, `not-applicable`, `blocked`, `untested`.

### Stage 3: score

- Priority from asset value, reachability and class hit rate.
- Rank untested cells.

### Stage 4: refresh

- After each round, re-open blocked and untested cells.
- Add new hosts and classes.

## MATRIX

```text
host	class	status	result	evidence	priority	next_action
```

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | host with no column | add the host |
| B | class with no row | add the class |
| C | untested high-priority cell | test it or record why not |
| D | blocked cell | name the blocker and owner |
| E | coverage below target | run another round |
| F | all applicable cells closed | hand to `what-did-imiss` |

## OUTPUT

```text
audit/test_matrix.tsv
audit/test_coverage.md
audit/gap_queue.tsv
```

## HANDOFF

- Missing surface -> `recon-ledger`.
- Finding escalation -> `escalation-attempts`.
- Validation -> `triage-validation`.
- Coverage audit -> `what-did-imiss`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish.
