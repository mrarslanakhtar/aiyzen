# <Finding title: the claim in one line>

**Status:** Confirmed | Confirmed; partially reproducible | Confirmed; patched mid-engagement
**Finding:** <REF>
**Affected asset:** <host>, <exact endpoint or channel>
**Class:** <broken access control | SSRF | XXE | session | injection | disclosure | business logic>
**Severity:** Critical | High | Medium | Low, business risk on <the asset this actually touches>
**CVSS 3.1:** <score> base, `<AV:N/AC:L/PR:<N|L|H>/UI:<N|R>/S:<U|C>/C:<H|L|N>/I:<H|L|N>/A:<H|L|N>`
**Engagement score:** <0.0 to 10.0> on the 0 to 10 business scale, when the engagement uses a score instead of a vector
**Verification:** <reproduced N times, controls held, and how, in plain words>
**Report date:** <date>
**Prepared for:** <client>, <engagement type>

<!--
SCORING SWITCH. Use exactly one scoring line:
- CVSS mode: keep **CVSS 3.1:** and delete **Engagement score:**. The score must equal the
  vector computed with the CVSS 3.1 formula; never publish a vector the evidence does not carry.
- Score mode: keep **Engagement score:** and delete **CVSS 3.1:**. Justify the score from the
  four dimensions in the Severity section.
Never publish both, and never publish a vector with a score that does not recompute.

VERIFICATION LINE. Write what was done, not an internal metric. "reproduced twice across accounts
with three controls" is right. "PoE 4" is internal bookkeeping and does not belong in a client header.

TWO SUMMARIES, TWO JOBS. The Executive summary is the TLDR for a decision maker. The Summary is the
technical record. They must not share sentences, figures or mechanism detail. If you can delete the
Executive summary and lose nothing the decision maker needs, it was a restatement: rewrite it.
-->

## Executive summary

<!-- TLDR. 3 to 4 lines. What the client loses, who can reach it, which control is missing, what to fix.
     No endpoint paths. No request syntax. No mechanism. No hashes or byte counts. No sentence that
     also appears in Summary. Write this section last, after Summary and Impact exist. -->

<3 to 4 lines. What is lost, who can do it, which control fails, what to fix.>

## Summary

<!-- The technical record. Paragraph 1: the issue in plain language, 2 to 4 lines, naming the missing
     control and the consequence. Paragraph 2: the exact request, the exact response and the numbers.
     Then four or five bullets: root cause, reach, proof, controls, and one more only if it adds.
     Do not label the paragraphs "C-level." or "Technical." and do not restate the Executive summary. -->

<Plain-language paragraph, 2 to 4 lines. The issue and the missing control.>

<Technical paragraph: the exact request, the exact response, the numbers.>

- Root cause: <one line>
- Reach: <who can do it, with what prerequisite>
- Proof: <the strongest measured numbers>
- Controls: <the control results that make the claim undeniable>
- <One more bullet only if it strengthens the claim>

## Timeline

<!-- When it happened, as sequence and date. Do not replay the attack mechanics that Attack path owns.
     Put a date range in the intro and leave the per-row date cell out when it repeats. -->

| Sequence | Event | Result |
|---|---|---|
| 1 | <first action> | <observed result> |
| 2 | <second action> | <observed result> |

## Affected scope

<!-- The boundary of the finding. Do not paste a population paragraph that a sibling report also uses. -->

| Dimension | Value |
|---|---|
| Product | <product and surface> |
| Endpoint or channel | <exact path or channel> |
| Caller requirement | <account, role, token, prerequisite> |
| Victim requirement | <what must exist on the victim side> |
| Data exposed or changed | <object class, not a generic CIA phrase> |
| Repeatability | <one shot or repeatable, and the cost per attempt> |

## Attack path

<!-- The how, step by step, with exact requests and the expected observation per step.
     Do not restate Timeline rows. Keep any step under about four lines; split the rest. -->

1. <Step with the exact request or action.>
2. <Step.>

```http
<exact request, redacted of secrets>
```

3. <Step with the exact response or observation.>

## Root cause

<!-- Why the control fails, in present tense. Present tense for the flaw, past tense for observations.
     Two to four paragraphs or a short numbered list when the defect is compound. No consequence here. -->

<The missing control, where it is enforced, why it fails, and the two or three properties that combine.>

## Impact

<!-- What the attacker gets, the missing control, reach, scale, what the first success unlocks, worst
     case. Must add consequence, not restate Summary. Every worst-case line must trace to a test that
     was run; if no test reached it, cut the line. -->

<Consequence paragraph in business terms.>

<Paragraph naming the security property that fails and the mechanics that let it fail.>

| Question | Answer from the evidence |
|---|---|
| What does the attacker get | <...> |
| Who reaches it | <...> |
| How far | <...> |
| What the first success unlocks | <...> |
| Worst case | <...> |

## Business impact by exposure

<!-- Only rows that add a consequence the Impact prose does not state. If every row restates the
     paragraph above, drop the table and say in one line why the Impact section stands alone. -->

| Exposure | Typical content | Consequence |
|---|---|---|
| <data class or audience> | <...> | <...> |

## Severity

<!-- The scoring line, a per-metric or per-dimension table, and, when the business rating and the CVSS
     band differ, one line that says why. No justification paragraphs elsewhere in the report. -->

**<score>.** <One line naming the mode: CVSS base or engagement score.>

| Dimension or metric | Value | Basis |
|---|---|---|
| <metric or dimension> | <value> | <one line> |

## Requirements

<!-- What the attacker must hold, stated as fact. Bullets per prerequisite. The acquisition limit is a
     limit, never dressed as a mitigation. -->

<What the attacker must hold.>

## Evidence

<!-- Artifact to claim, with hashes, byte counts and response codes. This is the proof table, not a
     control matrix. Each number appears here and in Summary, and then is referenced, not reprinted. -->

| Artifact | What it proves |
|---|---|
| <path or hash> | <the number or bytes it establishes> |

## Controls

<!-- The counter-evidence matrix: what was sent, what was refused, what the negative control proved.
     Do not replay Timeline rows here. -->

| Control | Result |
|---|---|
| <control action> | <status and body shape> |

## Detection and monitoring

<!-- What a defender alerts on, derived from this mechanism only. Identity, artifact or volume
     dimension. Name the query or measurement instead of inventing numbers. Not the remediation steps. -->

<Detection guidance.>

## Remediation plan

<!-- The fix, phased, with owner and verification per phase. This is the only remediation list in the
     report: no separate prose "Remediation" section repeating it. -->

| Phase | Action | Owner | Verification |
|---|---|---|---|
| 1, hours | <...> | <team> | <test that proves the fix> |
| 2, days | <...> | <team> | <...> |

## Regression test specification

<!-- A distinct test, not the plan's verification column reworded. If it adds no test, keep the heading
     and write one line saying the plan's verification covers it. -->

1. <Setup.>
2. <Pre-fix action that reproduces.>
3. <Post-fix expected result.>
4. <Legitimate-use control that must still pass.>

## Indicators of compromise

<!-- Request or artifact patterns a defender can search. Not the Detection section, reworded. -->

- <concrete request or artifact pattern>
- <concrete pattern>

## Cleanup statement

<!-- What test artifacts were created, on which owned assets, that no customer data was touched, and
     that tokens are not stored in the bundle. -->

<Cleanup statement.>

## Methodology and constraints

<!-- Accounts, rate, live versus reconstructed, and the acquisition limit as a limit. Do not reprint
     the findings numbers that Summary and Evidence already carry. -->

<Method and constraints.>

## Glossary

<!-- Only terms this report actually uses. Never define PoE, the engagement score or other internal
     bookkeeping. -->

| Term | Meaning |
|---|---|
| <term> | <meaning> |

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

THE REPETITION TEST. Read only the first line of every section in order. If two lines say the same
thing, one of the two sections is redundant. The most common failures: Executive summary against
Summary, Impact against both, the business-impact table against the Impact paragraph above it, the
Controls table against Timeline, and Remediation against its own plan.
-->
