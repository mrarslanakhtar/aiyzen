# Summary and Impact: the backbone, with room to breathe

The Summary and Impact decide the submission. They are not a fixed paragraph count and not one template forced onto every finding. Choose a pattern that fits the finding, then keep the invariants.

The original operator instruction still applies:

```text
SUMMARY IS TOO SHORT AND ALSO CONTAIN LARGE PARAGRPAHS TEXT WHICH IS VERY GENERIC AND ALSO VISUALLY DIFFICULT TO NAVIGATE. MAKE IT MORE CONTENTFULL WITH FOLLOWNG THE TANSITION ROOT CAUSE LEADS TO IMPACT THAT LEADS TO CONSEQUENCES ETC.... (THIS SHOULD ACT AS: FIRST PARAGRAPH OF 2/3 LINES AS A PLAIN EXPLAINATION OF WHOLE ISSUE AND IMPACT IN C-LEVE LANGUAGE, THEN SECOND PARGRAPH A TECHNICAL ONE, THEN MAYBE THIRD ONE OR MAYBE BULLETS/NUMBERS ETC). SAME WITH IMPACT SECTION, MAKE IT FIRST EXPLAIN THE IMPACT IN SIMILAR TRANSITION (PLAIN C-LEVEL IMPACT IN ONE PARRAPH OF 3/4 LINES, THEN TECHNICAL PARGRAPH AND THEN SUBHEADINGS OR MAYBE BULLETS/NUMBERS ETC). THESE BOTH SECTIONS, SUMMARY AND IMPACT, ARE THE BACKBONE OUR REPORT WHICH DECIDES IF WE ARE WINING BOUNTY OR NOT, SO MAKE THEM THE STRONGEST ONES.

ALL THROUGH THE REPORT USE HUMANIZED WORDING/PHRASES/SENTENCES. NO EMOJIS, NO EM-DASHES AND NO SYMBOLS.
```

## The rule

The transition is fixed:

1. **C-level paragraph.**
2. **Technical paragraph.**
3. **Remainder:** bullets, numbers, a table, subheadings or a short scenario.

The patterns change the remainder and the length, not the order. Do not start with the response, the evidence or the path; the C-level paragraph always comes first. Do not pad a simple finding and do not squeeze a complex finding into one shape. One Summary pattern and one Impact pattern per report. Name the pattern in `audit/report_gate.tsv`.

## Invariants

Every pattern must still answer:

- What is broken?
- Who is affected, and who can reach it?
- What do they lose, and what is the worst realistic case?
- What proves it?
- How much, how often, and under which precondition?

Every pattern must also:

- put the verdict in the first two sentences, and make the very first sentence the single most powerful sentence (worst concrete consequence or what the attacker walks away with);
- use we/our for executed work, active voice, neutral and confident wording, no hedge words, no AI tell phrases;
- include at least one number, count or concrete scope;
- keep the consequence chain navigable with bullets, numbers, a table or subheadings;
- avoid a paragraph longer than 6 sentences;
- avoid emojis, em dashes, en dashes, arrows, ellipses, section signs and decorative symbols;
- avoid comprehensive, robust, leverage, seamless, holistic, crucial, utilize;
- keep the prose neutral, not aggressive and not defensive.

If a pattern does not fit the evidence, change the pattern. Do not change the evidence.

## Summary patterns

| Pattern | Use when | Shape |
|---|---|---|
| **Standard** | default for most web, API and auth findings | C-level verdict, technical mechanism, navigation chain |
| **Evidence-led** | IDOR, data exposure, missing auth, where one response is decisive | C-level verdict, technical with the decisive request and response, evidence bullets |
| **Path-led** | a chain or a multi-step flow | C-level verdict, technical transition, numbered path |
| **Decision-led** | financial, business logic, compliance or executive audience | C-level business risk, technical mechanism, proof bullets |
| **Minimal** | simple low or medium finding with one clear mechanism | short C-level, short technical, three bullets |

### Standard

1. C-level paragraph, 2 to 5 lines: what is broken, who loses what, worst case.
2. Technical paragraph, one short paragraph of 3 to 7 sentences: missing control, where, what was executed, one or two numbers.
3. Remainder: bullets or a table from root cause to impact to consequence to worst case. Close with fix and cost.

### Evidence-led

1. C-level paragraph, 2 to 4 lines: the verdict and the loss.
2. Technical paragraph, 3 to 6 sentences: the decisive request and response, the control that should have stopped it, one or two numbers.
3. Remainder: evidence bullets and the consequence chain.

### Path-led

1. C-level paragraph, 2 to 5 lines: the verdict and the worst case.
2. Technical paragraph, 3 to 6 sentences: the trust failure that makes the path possible.
3. Remainder: numbered steps, each with one line of evidence, then the outcome.

### Decision-led

1. C-level paragraph, 3 to 6 lines: money, data, control or trust at risk.
2. Technical paragraph, 3 to 6 sentences: the mechanism and the precondition.
3. Remainder: proof bullets and the consequence chain.

### Minimal

1. C-level paragraph, 2 to 4 lines.
2. Technical paragraph, 2 to 4 sentences.
3. Three bullets: impact, consequence, worst case. One line for the fix.

## Impact patterns

| Pattern | Use when | Shape |
|---|---|---|
| **Consequence stack** | default | C-level impact, technical mechanism, per-consequence sections |
| **Scenario walkthrough** | business logic, financial flow, multi-step abuse | C-level impact, technical precondition, actor steps and loss |
| **Quantified table** | data exposure, PII, records, money | C-level impact, technical mechanism, table of class, count, actor, value |
| **Chain delta** | confirmed compound path | C-level compound impact, technical transition, standalone versus compound |
| **Compliance map** | privacy, PCI, regulatory, enterprise | C-level obligation, technical evidence, framework map |

### Write the impact like the attacker uses it

Not "user IDs can be changed." Write "anyone with an account can download every customer's invoice in 10 minutes."

One clear attack story, short, with the proof that it works inside scope. Triage does not fix bugs, it fixes risks it can picture. Payers pay risk advisors, not mere hackers, so write as both: the hacker who proved it and the risk advisor who names the loss.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

### Consequence stack

1. C-level impact in 3 to 5 lines: who loses what, how much, worst case.
2. Mechanism: reachable state, precondition, why the control fails, the numbers.
3. One subheading per consequence, each with actor, amount or scope, repeatability and precondition. Add only the frameworks the finding supports.

### Scenario walkthrough

1. C-level impact in 3 to 4 lines.
2. Technical precondition and the actor's starting capability.
3. Remainder: the actor steps, each with a concrete observation, then the loss, amount and repeatability.

### Quantified table

1. C-level impact in 3 to 4 lines.
2. Technical mechanism in one paragraph.
3. Remainder: a table.

| Data class or value | Count | Actor | Precondition |
|---|---|---|---|
| ... | ... | ... | ... |

Close with one paragraph on scale, repeatability and the worst case.

### Chain delta

1. C-level compound impact in 3 to 4 lines.
2. Technical transition that connects the components.
3. Remainder: standalone impact, compound path, confirmed versus inferred, and the score ceiling.

### Compliance map

1. C-level business consequence in 3 to 4 lines.
2. Technical evidence in one paragraph.
3. Remainder: the obligation table, enforcement risk and technical blast radius.

## Selection guide

| Finding | Summary | Impact |
|---|---|---|
| IDOR, data exposure, missing auth | Observation-first or Standard | Quantified table or Consequence stack |
| Auth bypass, SSO, identity | Standard | Consequence stack |
| Chain or multi-step abuse | Path-first | Chain delta |
| Business logic, pricing, payments | Decision-first | Scenario walkthrough or Quantified table |
| Privacy, PCI, regulatory | Decision-first | Compliance map |
| Cloud, infrastructure, secrets | Observation-first | Consequence stack |
| Simple low or medium | Minimal | Consequence stack |

## Shape gate

- Is the pattern named and used consistently?
- Is the order C-level, technical, remainder?
- Do the first two sentences carry the verdict?
- Is the worst case explicit?
- Is there a number, count or concrete scope?
- Does the Impact add something the Summary did not already say?
- Is the consequence chain navigable?
- Does the pattern fit the finding, or was it forced?

A pattern that hides the evidence is wrong even if it follows the template. A pattern that shows the evidence and keeps the invariants is right even if it does not look like the previous report.
