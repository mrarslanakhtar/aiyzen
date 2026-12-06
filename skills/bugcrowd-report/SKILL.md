---
name: bugcrowd-report
description: "Write, rewrite, audit and package Bugcrowd submissions to a neutral, decision-maker grade standard. Enforces the three-part Summary and Impact backbone, VRT selection and P1 to P5 severity rationale, humanized prose with no emojis or em dashes, evidence and reproduction discipline, OOS and duplicate pre-emption, and a self-contained package. 中文触发词：Bugcrowd报告、VRT、P级、报告模板、严重性、复现、报告审计"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# Bugcrowd Report Standard

## MISSION
Produce one Bugcrowd submission that classifies correctly, reads like an engineer wrote it, and persuades both the triager and the business owner. One root cause per report. A neutral voice. A Summary and Impact section that carry the submission on their own.

## REPORT PHILOSOPHY
1. **The report is the argument.** The title states the claim, the Summary makes it worth reading, the Impact makes it worth prioritizing.
2. **Neutral, not aggressive and not defensive.** State the mechanism, the reachable state, and the cost. Do not argue with the reader and do not soften the evidence.
3. **Two readers, two layers.** Write for the human triager and for the VRT classification layer without sounding like a template.
4. **The VRT is chosen, not guessed.** Exact category first; closest parent only with an explanation.
5. **Every claim is anchored.** Request, response, file, or labeled inference.
6. **One root cause, one report.** Two fixes means two reports and a cross-reference.

## IRON RULES
1. One root cause per report.
2. Title: root cause, target, impact, worst case, 150 characters or fewer.
3. The first 200 words carry the verdict. The Summary starts with the consequence.
4. Summary and Impact follow the mandatory three-part shape below.
5. Humanized voice. No emojis, no em dashes, no arrows, no section signs, no decorative symbols.
6. Every claim carries an evidence level and an artifact.
7. Impact is actor-specific and numeric: who loses what, how much, how often, under which precondition.
8. Reproduction runs from the package alone, with a negative control and expected output.
9. State the VRT default and your P-level. If they differ, write the rationale.
10. Pre-empt the nearest duplicate and the most likely out-of-scope clause.
11. State what is not claimed.
12. Stop at ready for operator review. Filing belongs to the operator.

## DEPTH CONTRACT
| Phase | Produce | Exit condition |
|---|---|---|
| 0 Claim contract | One sentence; VRT candidate; P-level hypothesis; scope and target check | One root cause, one sentence |
| 1 Evidence plan | Claim, subclaim, evidence, procedure table with a level per row | Every claim anchored |
| 2 Draft | Summary and Impact first, then mechanics | Backbone passes the shape gate |
| 3 Falsify | Defender, cold-reader, duplicate and OOS passes | Surviving objections recorded |
| 4 Package | Self-contained steps, hashes, clean-sandbox run | Package reproduces alone |
| 5 Lint | `scripts/check_report.py` | No errors, warnings justified |

Tier:
- **Quick:** P4 or P5, clear mechanism, no contested VRT.
- **Full:** P1 to P3, severity override, OOS risk, duplicate risk, or multi-component chain.

## THE BACKBONE: SUMMARY AND IMPACT
These two sections decide the submission. Write them first, revise them last.

### Summary: three parts, fixed shape

**Part 1. Plain explanation, 2 or 3 lines.**
The whole issue in C-level language: what is broken, who is affected, what they lose, and the worst realistic case. No file names, no function names, no VRT class, no severity adjectives.

**Part 2. Technical explanation, 3 or 4 lines or a short paragraph.**
The exact control that is missing, where it fails, what the system does instead, and what was executed. Use the system's nouns and one or two numbers.

**Part 3. Navigation layer.**
A bullet list, numbered chain, or compact table that shows the causal transition:

- **Root cause:** the missing or incorrect control.
- **Impact:** the capability gained.
- **Consequence:** the data, money, state, or trust that moves.
- **Worst case:** the largest realistic outcome under stated preconditions.

Close with one sentence on remediation and one on the cost of leaving it unfixed.

### Impact: three parts, fixed shape

**Part 1. C-level impact, 3 or 4 lines.**
Who loses what, how much, how often, and the worst case, in plain language. No code names.

**Part 2. Technical mechanism.**
The reachable state and the precondition. Why the control fails, what was executed, and the numbers that make the loss real. State scale: maximum controllable value, attacker capital, repeatability, compounding.

**Part 3. Consequence sections.**
Subheadings or numbered items, one consequence each, with actor, amount or scope, repeatability, and precondition. Add only the frameworks the finding touches:

- **Privacy and data protection:** personal data classes, volume, GDPR or DPDPA exposure.
- **Payment and financial:** PCI DSS scope, transaction value, settlement or refund exposure.
- **Business continuity:** revenue at risk, customer trust, contractual or SLA exposure.
- **Regulatory and compliance:** sector rules, notification duties, audit findings.
- **Technical blast radius:** systems, tenants, environments, and downstream services reachable next.

### Shape gates for both sections
- Summary Part 1 is 2 or 3 lines; Impact Part 1 is 3 or 4 lines.
- No paragraph longer than 6 sentences.
- Every claim in Part 2 has a request, a file, or a labeled inference.
- Part 3 is navigable: bullets, numbers, or subheadings.
- No emojis, no em dashes, no en dashes, no arrows, no ellipses, no section signs, no decorative symbols.
- Avoid comprehensive, robust, leverage, seamless, holistic, crucial, and utilize in these sections.

## DECISION-MAKER LAYER
The Summary and Impact must answer five questions without another section:
1. What is broken?
2. Who can reach it, with what prerequisite?
3. What does the attacker gain, measured in data, money, control, or trust?
4. How often and how far can it scale?
5. What is the cost of leaving it unfixed?

If the reader needs the reproduction section to answer question 3, the Impact section is not finished.

## VOICE
Engineer to engineer, neutral throughout. Short sentences. Active voice. Concrete nouns and numbers. First person for executed work. One idea per paragraph. No rhetorical questions, no exclamation marks, no "imagine", no "in today's landscape".

Build an anchor lexicon of four to eight finding-specific nouns and use them naturally.

## VRT SELECTION
1. Search the VRT for the exact subcategory that names the missing control.
2. If no exact match exists, choose the closest parent and explain the mapping in one sentence.
3. Record the VRT default priority.
4. If your P-level differs, write the severity rationale.
5. Do not invent a category. Do not choose a broader category to inflate priority.

Detail: `references/vrt-and-severity.md`.

## SEVERITY AND P-LEVEL
| Level | Typical label | Typical scope |
|---|---|---|
| P1 | Critical | Broad compromise, high-value asset, low prerequisite |
| P2 | High | Significant impact with a realistic prerequisite |
| P3 | Medium | Bounded impact, compensating controls |
| P4 | Low | Limited security consequence |
| P5 | Informational | Best practice or no demonstrated impact |

Every full report includes the VRT category and default priority, your P-level and CVSS 3.1 vector, a rationale if they differ, and a conditional matrix: assumption, P-level if true, P-level if false. Do not inflate to reach a band.

## EVIDENCE CONTRACT
| Level | Meaning |
|---|---|
| 0 | Theoretical |
| 1 | Source-supported |
| 2 | Environment-confirmed |
| 3 | Controlled reproduction |
| 4 | End-to-end demonstrated |
| 5 | Independently cross-checked |

Every claim carries a level. Reproduction includes pinned versions, deterministic inputs, expected output, a negative control, and a clean-sandbox run. Detail: `references/evidence-and-repro.md`.

## REPRODUCTION
Number every step. Each step states the action, the expected observation, and a `Proves:` line. Steps must not reference `evidence/`, `logs/`, `poc/`, or `screenshots/`; they embed or create what they need.

## FALSIFICATION, DUPLICATE AND OOS
Run three passes:
1. **Defender:** hidden authorization, upstream validation, compensating control, policy exclusion, environment difference.
2. **Cold reader:** in scope, evidenced, overstated, coherent, triageable. Name the weakest sentence.
3. **Duplicate and OOS:** compare root cause, transition, prerequisite, asset, and fix against the nearest sibling, and pre-empt the OOS clause a triager might apply.

## GATES (routing, never decorative)
| Gate | Signal | Action |
|---|---|---|
| A | Summary is one paragraph or generic | rewrite in the three-part shape before anything else |
| B | Impact has no numbers or actors | return to evidence and quantify |
| C | VRT is guessed or missing | select the exact category or explain the parent |
| D | P-level differs from VRT with no rationale | write the rationale and the conditional matrix |
| E | Claim has no artifact | label it inferred or remove it |
| F | OOS or duplicate not pre-empted | add the paragraph before packaging |
| G | Lint fails | fix the error; justify every warning |

## OUTPUT
```
REPORT.md
README.md
poc/
logs/
evidence/
screenshots/
attachments/
SHA256SUMS.txt
```

## HOSTILE GATE

Before handoff, run `hostile-triager` with the report and package only. The report is not delivered until the gate returns PASS or PASS WITH NOTES.

## HANDOFF
The report is ready when the claim fits one sentence, the Summary and Impact pass the shape gates, the VRT and P-level are argued, every claim has a level and an artifact, the package reproduces in a clean sandbox, the nearest duplicate and likely OOS clause are addressed, and the linter passes. Then it goes to the operator.

## REFERENCES
- `references/spine.md`
- `references/summary-impact.md`
- `references/vrt-and-severity.md`
- `references/evidence-and-repro.md`
- `references/voice-and-ai-triage.md`
- `references/duplicate-and-oos.md`
- `references/submission-fields.md`
- `references/vuln-classes.md`
- `references/frameworks.md`
- `templates/full-report.md`
- `templates/quick-report.md`
- `templates/metadata-block.md`
- `examples/worked-p2.md`
- `scripts/check_report.py`

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.
