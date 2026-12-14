# Report Standards

## Report engine

Two standards, one backbone.

### HackerOne

`hackerone-report` covers title, severity, evidence, reproduction, duplicate differentiation, field mapping, lint and package. It keeps the C-level, technical, remainder order and a neutral voice.

### Bugcrowd

`bugcrowd-report` adds VRT selection, P1 to P5 severity rationale, override rules, OOS pre-emption and submission mapping without changing the backbone.

### The one question

Every chain, audit and final gate ends with one question:

> **Is this total kill?**

A confirmed path from an external start to total control, total data, or total money is the strongest result. If the answer is no, the report names the cap and the strongest missing edge. A sample is not total kill.

### Formal proof

Every chain and report must also answer:

> **Are all attack-chains and reports formally proven end to end?**

Every node has evidence, every edge has a transition and a negative control, the final impact is demonstrated, and inferred steps are labeled. If not, the defects go back to the tester skills and return to the gate.

### The backbone

Summary and Impact decide the submission. Every report keeps the order **C-level paragraph, technical paragraph, remainder**. They are not one fixed paragraph count and not one template forced onto every finding. Choose one Summary pattern and one Impact pattern, then keep the invariants.

| Finding | Summary | Impact |
|---|---|---|
| IDOR, data exposure, missing auth | Evidence-led or Standard | Quantified table or Consequence stack |
| Auth bypass, SSO, identity | Standard | Consequence stack |
| Chain or multi-step abuse | Path-led | Chain delta |
| Business logic, payments | Decision-led | Scenario walkthrough or Quantified table |
| Privacy, PCI, regulatory | Decision-led | Compliance map |
| Cloud, infrastructure | Evidence-led | Consequence stack |
| Simple low or medium | Minimal | Consequence stack |

Summary patterns: Standard, Evidence-led, Path-led, Decision-led, Minimal. Impact patterns: Consequence stack, Scenario walkthrough, Quantified table, Chain delta, Compliance map. The order stays C-level, technical, remainder.

Invariants:

- order: C-level paragraph, technical paragraph, remainder;
- verdict in the first two sentences;
- at least one number, count or concrete scope;
- actor, amount or scope, repeatability and precondition;
- worst case explicit;
- navigable consequence chain;
- no paragraph over 6 sentences;
- neutral voice, no emojis, em dashes, en dashes, arrows, ellipses, section signs or decorative symbols;
- no filler vocabulary.

The pattern must fit the finding. If it does not, change the pattern, not the evidence.

### Voice rules

- Neutral. Not aggressive, not defensive.
- Humanized. Short sentences, active voice, concrete nouns, numbers.
- No emojis, no em dashes, no en dashes, no arrows, no ellipses, no section signs, no decorative symbols.
- No filler vocabulary: comprehensive, robust, leverage, seamless, holistic, crucial, utilize.
- The verdict appears in the first sentence of the Summary.
- No paragraph longer than 6 sentences.

### Package

```text
REPORT.md
README.md
poc/
logs/
evidence/
screenshots/
attachments/
SHA256SUMS.txt
```

`report_pack.py pack` builds the bundle and hashes every file. `report_pack.py lint` runs the platform checker. A report is ready for operator review when the claim fits one sentence, every claim has a level and an artifact, the package reproduces in a clean sandbox, severity has a vector and a floor, the nearest duplicate is addressed, and the linter passes.

**Hostile gate.** Before handoff, `hostile-gate-runner` orchestrates the hostile triage pair: `sandbox-triager-mock-run` builds a clean isolated sandbox and produces the evidence bundle by running the reproduction twice with the negative control, then `hostile-gate-judge` answers the hard-question battery in a skeptical first-person voice and returns the two headline verdicts (accept as valid, reproduce exactly) plus PASS or a defect list with an owning skill. A failed gate loops back, then returns to the gate before delivery.

**Compound impact.** When two or more findings combine, `chain-hunt` records the ordered nodes and the verified transition. The report shows standalone impact first, then the confirmed compound path, and labels any inferred step separately.

**Filing rule.** The agent drafts. The operator files. The agent never submits a report, sends an email or message, posts a comment, or shares a link. It prepares the package and the exact submission fields, then stops at READY_FOR_OPERATOR_REVIEW.
