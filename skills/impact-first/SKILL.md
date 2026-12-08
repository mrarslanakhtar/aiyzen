---
name: impact-first
description: "Quality over quantity doctrine for the whole engine. Prefer a few reproducible Critical and High findings with huge proven impact over many questionable Mediums and Lows. Names the impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Use as a standing bias in triage, escalation, chaining, audit and reporting. 中文触发词：质量优先、影响力、impact、质量、少而精"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: triager-audit
---

# impact-first: hunt for huge meaningful impact, not bug counts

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

## HANDOFF

- Next high-impact lead -> `kill-shot`.

- Escalation -> `escalation-attempts`.
- Chaining -> `chain-hunt`.
- Proof -> `verification-gate`.
- Report -> `report-director`, `zendesk-report`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.
