---
name: kill-shot
description: "Derive the next total-kill lead automatically from the Obsidian vault and state, instead of waiting for a hand-written prompt. Ranks open gaps, escalations, dead ends and chainless findings by reachable impact, maps each to the owning hunt skill, runs the top shots, records the outcome and re-plans. Use after every round and whenever the campaign feels stuck. 中文触发词：总杀、下一枪、kill shot、线索、自动化"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: triager-audit
---

# kill-shot: derive the next kill, do not ask for it

## MISSION

Keep the campaign pointed at the strongest reachable impact without a human writing a new prompt each time. Read the vault and state, rank open leads, run the top ones with the owning skills, record what happened, and re-plan.

The output is a ranked shot queue plus executed results, not a description.

## IMPACT FIRST

One demonstrated chain to fund loss, PII, auth bypass, gated tenant data or privilege escalation beats another clean P3. Rank by reachable impact, not by count. See `impact-first`.

## IRON RULES

1. **The vault is the source.** Read the target overview, analysis, gaps, dead ends and chainless findings. No lead, no shot.
2. **Dedupe against the shot ledger.** A shot already tried is not re-derived unless new evidence reopens it.
3. **Top three, then re-plan.** Do not fire twenty shallow shots.
4. **Every shot names its owning skill.** A shot without an owner is not executable.
5. **Record the result, including failure.** `confirmed`, `falsified`, `blocked`, with evidence.
6. **Demonstrate.** Real request and response, marker in the target origin. Done, not can.

## DEPTH CONTRACT

### Stage 1: plan

```bash
python3 ~/.aiyzen/scripts/killshot_plan.py --target "<target>" --base "<base>" --vault "<vault>"
```

- Writes `audit/kill_shots.tsv`, appends `state/kill_shots.jsonl`, and refreshes `Targets/<target>/Kill Shots.md`.
- Reads analysis, gaps, dead ends, chainless findings.

### Stage 2: select

- Take the top three by rank.
- If a shot needs a gate (an OTP session, a mailbox, a second tenant), satisfy the gate first or move to the next shot and record why.

### Stage 3: execute

- Run the mapped skill (`hunt-xss`, `hunt-idor`, `hunt-session`, `hunt-api-misconfig`, `hunt-forgot-password`, `hunt-brute-force`, `hunt-tls-network`, `hunt-open-redirect`, `hunt-ssrf`, `escalation-attempts`).
- Capture the request, response and marker.

### Stage 4: score

- `confirmed` -> escalate with `escalation-attempts`, chain with `chain-hunt`.
- `falsified` or `blocked` -> record and close or defer.
- Update the ledger row.

### Stage 5: re-plan

- Re-run the planner. New evidence adds new leads.
- Stop when a total kill is proven or bounded exhaustion is reached.

## SHOT LEDGER

```text
rank	lead	skill	source	status	evidence
```

Status values: `open`, `confirmed`, `falsified`, `blocked`, `chained`.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | no vault or state | run `obsidian-memory` sync first |
| B | top shot needs a gate | satisfy the gate or take the next shot |
| C | shot confirmed | hand to `escalation-attempts` and `chain-hunt` |
| D | three shots all falsified | re-plan before a fourth |
| E | chain reaches a named impact | `verification-gate` then report |
| F | ledger has no open shot | bounded exhaustion, stop |

## OUTPUT

```text
audit/kill_shots.tsv
state/kill_shots.jsonl
Targets/<target>/Kill Shots.md
```

## HANDOFF

- Execution -> the mapped `hunt-*` skill.
- Escalation -> `escalation-attempts`.
- Chaining -> `chain-hunt`.
- Proof -> `verification-gate`.
- Hub refresh -> `obsidian-memory`.
- Report -> `report-director`, `zendesk-report`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.
