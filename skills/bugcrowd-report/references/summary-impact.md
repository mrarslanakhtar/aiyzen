# Summary and Impact: mandatory three-part shape

Apply this operator instruction verbatim to both the Summary and the Impact section. Fill the content from the finding; keep the shape fixed.

```text
SUMMARY IS TOO SHORT AND ALSO CONTAIN LARGE PARAGRPAHS TEXT WHICH IS VERY GENERIC AND ALSO VISUALLY DIFFICULT TO NAVIGATE. MAKE IT MORE CONTENTFULL WITH FOLLOWNG THE TANSITION ROOT CAUSE LEADS TO IMPACT THAT LEADS TO CONSEQUENCES ETC.... (THIS SHOULD ACT AS: FIRST PARAGRAPH OF 2/3 LINES AS A PLAIN EXPLAINATION OF WHOLE ISSUE AND IMPACT IN C-LEVE LANGUAGE, THEN SECOND PARGRAPH A TECHNICAL ONE, THEN MAYBE THIRD ONE OR MAYBE BULLETS/NUMBERS ETC). SAME WITH IMPACT SECTION, MAKE IT FIRST EXPLAIN THE IMPACT IN SIMILAR TRANSITION (PLAIN C-LEVEL IMPACT IN ONE PARRAPH OF 3/4 LINES, THEN TECHNICAL PARGRAPH AND THEN SUBHEADINGS OR MAYBE BULLETS/NUMBERS ETC). THESE BOTH SECTIONS, SUMMARY AND IMPACT, ARE THE BACKBONE OUR REPORT WHICH DECIDES IF WE ARE WINING BOUNTY OR NOT, SO MAKE THEM THE STRONGEST ONES.

ALL THROUGH THE REPORT USE HUMANIZED WORDING/PHRASES/SENTENCES. NO EMOJIS, NO EM-DASHES AND NO SYMBOLS.
```

## Summary

1. **C-level paragraph, 2 to 3 lines.** What is broken, who is affected, what they lose, and the worst case. No function names, no VRT class, no file paths.
2. **Technical paragraph.** The exact control that is missing, where it fails, what the code does instead, and what was executed. Use one or two numbers.
3. **Navigation layer.** Bullets or a short table that show the chain: root cause, impact, consequence, worst case. Then the fix and the priority rationale.

## Impact

1. **C-level paragraph, 3 to 4 lines.** Who loses what, how much, and the worst case, in plain language.
2. **Technical paragraph.** The mechanism and the precondition: what state is reachable, why the control fails, what was executed, and the numbers that make it real.
3. **Consequences.** One subheading or numbered item per consequence, each with actor, amount, repeatability, and precondition. Finish with scale: maximum controllable value, attacker capital, and whether the effect compounds.

## Rules that apply to both

- No paragraph longer than 6 sentences.
- No em dashes, en dashes, arrows, ellipses, emojis, section signs, or decorative symbols.
- Humanized wording: active voice, concrete nouns, short sentences, first person for executed work.
- The structure is fixed; the content is finding-specific.

## Frameworks in Impact Part 3

Choose only the rows the finding supports. Full mapping: `references/frameworks.md`.

- Privacy and data protection: data classes, volume, GDPR or DPDPA obligation.
- Payment and financial: PCI DSS scope, transaction value, settlement exposure.
- Business continuity: revenue, users, workflow, contractual exposure.
- Regulatory and compliance: the rule, the obligation, the evidence.
- Technical blast radius: the next system, tenant, or plane the first success enables.

State the obligation, not a prediction. "The exposure triggers the 72-hour assessment obligation" is neutral. "The regulator will fine the company" is speculation.

## Neutral tone

Neutral means factual. It does not mean cold, and it does not mean defensive. Avoid "unfortunately", "clearly", "obviously", "we believe", "it seems", and "this may possibly". State what was executed, what the system returned, and what that enables. If a claim depends on a precondition, name the precondition in the same paragraph.
