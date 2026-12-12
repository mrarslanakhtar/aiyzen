# ESCALATION_LEDGER — <engagement> (<task>)

Permanent operator directive: escalation-on-landing. No finding closes at Medium/Low. One row per finding per attempt.

## Recursive loop protocol
- After each negative, mutate **exactly one** premise and re-run. Never repeat an identical failed test.
- Axes: extension, path construction, content echo, encoding, actor, entry point, protocol, host, state, timing, parameter, dependency, execution order, trust assumption.
- Skills re-loaded every loop: escalation-ladders, escalation-attempts, escalation-thinking, chain-hunt, total-kill, impact-first, verification-gate, hunt-variant, exploit-completion, what-did-imiss (+ class skills when injection-adjacent).
- End states only: **(a)** P1/Critical PROVEN (request + response + control + impact); **(b)** CLOSED-NEGATIVE (two different-premise loops + bounds + closure condition); **(c)** HARD GATE (exact operator input named).
- Report per finding: loop count, mutated premises in order, end state.

## Status board
| Finding | Title | Severity | Loops run | End state |
|---|---|---|---|---|
| <id> | <title> | Medium | 1 | OPEN / (a) / (b) / (c) |

---

## Finding <id> / node <node> — <title> (<class>, Medium)
- **Cannot (stated limit):**
- **Consumer of the artifact:**
- **One hop out:**
- **Hard-gate unlock (if hit):**
| # | Premise mutated | Test | Result | Bound / next |
|---|---|---|---|---|
| L1.1 | none (baseline) | <request> | <response> | |
| L2.1 | <one axis> | <request> | <response> | |
| L2.2 | <one axis> | <request> | <response> | |

## Cross-finding chains (chain-hunt)
| Chain | Edge to prove | Status |
|---|---|---|
| C<n> <finding A> → <finding B> → <impact> | <transition request+response> | UNTESTED / CONFIRMED / DEAD |

## Rules
- Every row needs request+response+control, or the exact killing request.
- Loop N changes exactly one premise; no identical retry.
- Findings stats only via the task-scoped endpoint (`?task=<id>`).
- Never re-file anything in findings/filed-findings.md.
- No report before this ledger has the per-finding end state.
