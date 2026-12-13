# <Finding title: the claim in one line>

**Status:** Confirmed | Confirmed; partially reproducible | Confirmed; patched mid-engagement
**Finding:** <REF>
**Affected asset:** <host>, <exact endpoint or channel>
**Class:** <broken access control | SSRF | XXE | session | injection | disclosure | business logic>
**Severity:** Critical | High | Medium | Low, business risk on <the asset this actually touches>
**CVSS 3.1:** <score> base, `<AV:N/AC:L/PR:<N|L|H>/UI:<N|R>/S:<U|C>/C:<H|L|N>/I:<H|L|N>/A:<H|L|N>`
**Engagement score:** <0.0 to 10.0> on the 0 to 10 business scale, when the engagement uses a score instead of a vector
**Verification:** <reproduced N times, controls held, PoE level>
**Report date:** <date>
**Prepared for:** <client>, <engagement type>

<!--
SCORING SWITCH. Use exactly one scoring line:
- CVSS mode: keep **CVSS 3.1:** and delete **Engagement score:**. The score must equal the
  vector computed with the CVSS 3.1 formula; never publish a vector the evidence does not carry.
- Score mode: keep **Engagement score:** and delete **CVSS 3.1:**. Justify the score from the
  four dimensions in the Severity section.
Never publish both, and never publish a vector with a score that does not recompute.
-->

## Executive summary

<4 to 6 lines, C-level. Who loses what, through which surface, and the worst case. No jargon, no hedging.>

## Summary

**C-level.** <2 to 4 lines: the whole issue in plain language, the missing control, and the worst case.>

**Technical.** <The exact request or action, the exact response, and the numbers. Name the endpoint, the object, the tokens and the counts.>

- Root cause: <one line>
- Reach: <who can do it, with what prerequisite>
- Proof: <the strongest measured numbers>
- Controls: <the control results that make the claim undeniable>
- <One more bullet only if it strengthens the claim>

## Timeline

| Sequence | Event | Result |
|---|---|---|
| 1 | <first action> | <observed result> |
| 2 | <second action> | <observed result> |

<Only real dates and observed events. Never invent clock times.>

## Affected scope

| Dimension | Value |
|---|---|
| Product | <product and surface> |
| Endpoint or channel | <exact path or channel> |
| Caller requirement | <account, role, token, prerequisite> |
| Victim requirement | <what must exist on the victim side> |
| Data exposed or changed | <object class, not a generic CIA phrase> |
| Repeatability | <one shot or repeatable, and the cost per attempt> |

## Attack path

1. <Step with the exact request or action.>
2. <Step.>

```http
<exact request, redacted of secrets>
```

3. <Step with the exact response or observation.>

## Root cause

<The missing control, where it is enforced, why it fails, and the two or three properties that combine. Add a numbered list when the defect is compound.>

## Impact

**C-level consequence.** <What the attacker obtains or changes, in business terms, with the worst case.>

**Technical consequence.** <The security property that fails and the mechanics that let it fail.>

| Question | Answer from the evidence |
|---|---|
| What does the attacker get | <...> |
| Who reaches it | <...> |
| How far | <...> |
| What the first success unlocks | <...> |
| Worst case | <...> |

## Business impact by exposure

| Exposure | Typical content | Consequence |
|---|---|---|
| <data class or audience> | <...> | <...> |

<Use the data classes or audiences this finding actually touches. No generic CIA text.>

## Severity

**<score>.** <One line naming the mode: CVSS base or engagement score.>

| Dimension or metric | Value | Basis |
|---|---|---|
| <metric or dimension> | <value> | <one line> |

<When the business rating and the CVSS band diverge, say so in one line with the reason. When a stronger impact is reachable, name the leg and what it would change.>

## Requirements

<What the attacker must hold, stated as fact. Bullets for each prerequisite. Do not dress a prerequisite as a mitigation.>

## Evidence

| Artifact | What it proves |
|---|---|
| <path or hash> | <the number or bytes it establishes> |

<Every artifact path must resolve. Hashes, byte counts and response codes are the proof, not adjectives.>

## Controls

| Control | Result |
|---|---|
| <control action> | <status and body shape> |

<The controls that separate this from a hypothesis. Include the negative control that failed to reproduce the effect.>

## Detection and monitoring

<What a defender can alert on, derived from this mechanism only. Identity, artifact or volume dimension. Name the query or measurement instead of inventing numbers.>

## Remediation plan

| Phase | Action | Owner | Verification |
|---|---|---|---|
| 1, hours | <...> | <team> | <test that proves the fix> |
| 2, days | <...> | <team> | <...> |

## Regression test specification

1. <Setup.>
2. <Pre-fix action that reproduces.>
3. <Post-fix expected result.>
4. <Legitimate-use control that must still pass.>

## Indicators of compromise

- <concrete request or artifact pattern>
- <concrete pattern>

## Cleanup statement

<What test artifacts were created, on which owned assets, and that no customer data was touched. State that tokens are not stored in the bundle.>

## Methodology and constraints

<Accounts, rate, what was captured live versus reconstructed, and the acquisition limit stated as a limit.>

## Glossary

| Term | Meaning |
|---|---|
| <term> | <meaning> |

<Only terms this report actually uses.>

## Source

- Finding: <machine row path>
- Verification: <status key>
- Evidence: <index path>
- Report set: <path>
- Gate: <path>

<!--
MANDATORY SECTION SET, in this order:
Executive summary, Summary, Timeline, Affected scope, Attack path, Root cause, Impact,
Business impact by exposure, Severity, Requirements, Evidence, Controls,
Detection and monitoring, Remediation plan, Regression test specification,
Indicators of compromise, Cleanup statement, Methodology and constraints, Glossary, Source.

Every section is required. Add sections freely; never drop one. If a section genuinely does
not apply, keep the heading and state why in one line instead of deleting it.
-->
