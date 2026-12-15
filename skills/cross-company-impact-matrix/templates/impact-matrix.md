# Cross-company impact and cross-kill matrix - <group name> - <date>

## 1. Companies and profile status

| Company | Profile | Hosts | Report | Shared infra families | Gaps |
|---|---|---|---|---|---|

## 2. Value table

| Company | Attacker gain | Who loses | Reversible | Pain (1-10) | Basis |
|---|---|---|---|---|---|

## 3. Dependency and propagation edges

| From | To | Shared asset | Mechanism | Evidence | Confidence |
|---|---|---|---|---|---|

## 4. Cross-kill edges

| From company + surface | To company + surface | Shared asset | Mechanism | Evidence now | Evidence needed | Kill score | Kill asset | Owner |
|---|---|---|---|---|---|---|---|---|

## 5. Group pain top 10

| Rank | Surface | Company | Path | Why it hurts | Owner | Policy class |
|---|---|---|---|---|---|---|

## 6. Findings placement

| Finding | Company | Surface | Ceiling | Lever | Control that failed | Control that held | Cross-company target |
|---|---|---|---|---|---|---|---|

## 7. Anti-value list

| Surface | Why it looks severe | Why it pays little | Evidence |
|---|---|---|---|

## 8. Policy class table

| Surface | Class (explicit / catch-all / third-party) | Clause |
|---|---|---|

## 9. Handoff lines

Goal block for `artex-task-builder`:

- `<surface> | <test> | <oracle> | <control> | owner: <skill>`

Escalation block for `escalation-on-landing` and `total-kill`:

- `<finding> | premise: <edge> | test: <exact test> | expected evidence: <what confirms or kills> | kill asset: <funds|identity|key|settlement|client code execution>`

## 10. Sources and gaps

- Sources:
- Gaps:
