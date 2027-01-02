# <Finding title: the claim in one line>

- **Finding:** <REF>
- **Affected asset:** <host>, <exact endpoint or channel>
- **Severity:** Critical | High | Medium | Low (<broken access control | SSRF | XXE | session | injection | disclosure | business logic>), business risk on <the asset this actually touches>
- **CVSS 3.1:** <score> base, `<AV:N/AC:L/PR:<N|L|H>/UI:<N|R>/S:<U|C>/C:<H|L|N>/I:<H|L|N>/A:<H|L|N>`
- **Engagement score:** <0.0 to 10.0> on the 0 to 10 business scale, when the engagement uses a score instead of a vector
- **Verification:** <reproduced N times, controls held, and how, in plain words>
- **Report date:** <date>; prepared for <client>, <engagement type>

<!--
METADATA SHAPE. Every metadata field is a Markdown list item on its own line, and the block
has at most 6 bullets. Plain consecutive lines collapse into one paragraph when rendered, so
the triager would see all fields run together. Do not put two **Field:** markers on one line.
Merge the class into Severity and the prepared-for line into Report date.
-->

<!--
SCORING SWITCH. Use exactly one scoring line:
- CVSS mode: keep **CVSS 3.1:** and delete **Engagement score:**. The score must equal the
  vector computed with the CVSS 3.1 formula; never publish a vector the evidence does not carry.
- Score mode: keep **Engagement score:** and delete **CVSS 3.1:**. Justify the score from the
  four dimensions in the Severity section.
Never publish both, and never publish a vector with a score that does not recompute.

VERIFICATION LINE. Write what was done, not an internal metric. "reproduced twice across accounts
with three controls" is right. "PoE 4" is internal bookkeeping and does not belong in a client header.

TWO SUMMARIES, TWO JOBS. The TLDR is the decision-maker brief. The Technical summary is the record. They must not share sentences, figures or mechanism detail. If you can delete the
Executive summary and lose nothing the decision maker needs, it was a restatement: rewrite it.

LENGTH. There is no hard limit on section count, words or characters: the report is as long as
its evidence needs. Length is never a gate; evidence is. Never pad with repetition: raw request and
response excerpts, the full control matrix, the paths that were tested and rejected, per-phase
remediation detail, and the artifact inventory are what add length.

SEPARATORS. Every section is separated from the next by a line containing exactly three hyphens.
The checker fails a report whose sections run together.

INSTRUCTION BLOCKS. The HTML comments in this template are guidance for the author. The checker lives at scripts/base_template_check.py inside this skill. They are removed
or left unrendered in the delivered file; they are never part of the client-facing prose.

VOICE AND LANGUAGE (hard). Use we/our for executed work, never I/my/mine/me/myself. Direct wording,
active voice: name the actor and the object. Neutral and confident: no aggressive framing, no
defensive justification, no apology, no marketing language. No hedge words (could, might, may,
possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially,
somewhat, generally, typically). Humanized language: plain words, varied sentence length, concrete
nouns and numbers; no AI tell phrases (delve, robust, leverage, seamless, comprehensive, holistic,
crucial, pivotal, landscape, tapestry, furthermore, moreover, in conclusion, it is important to
note). Start the TLDR and the Impact section with the single most powerful sentence: the worst
concrete consequence or what the attacker walks away with, first.

NO AI-WORK SIGNALS (hard). The report must read as a human researcher wrote it. Do not use bold
lead-in openers for paragraphs (use plain prose or ### subheadings); do not repeat the word
"verbatim"; do not write meta disclaimers ("not a condition for disclosure", "not a hypothetical
exposure", "included here", "these pages", "consistent with an intended ...", "reproducible from
the commands"); do not write "harness" (as in "reproducible local harness", "harness files",
"embedded harness") or "expected observation". hostile_gate.py raises P1 ai-work-signal for these, report_semantic_scan.py
reports ai_work_signals as a hard violation, and the platform linters warn.

TRIAGER-FACING SINGLE DOCUMENT (hard). This is one self-contained document for a triager who has
never seen our project, chat or files - never an internal memo. Embed every exact request, exact
response (status line, headers, body excerpt), the negative control, the numbers and the
reproduction steps. Never reference internal files, internal state, other findings, task/campaign
ids, internal tools or internal process words (no state/tests/..., 01_recon/..., /home/...,
evidence/..., F123, finding #123, PoE level, binding 1234, ARTEX, AIYZEN, hostile gate,
ready_for_operator_review). No dependency on any external file, attachment or link: if printed
alone, a stranger can verify every claim.
-->

---

## TLDR

<!-- TLDR for a decision maker. 3 to 5 lines.
     FIRST SENTENCE MUST BE THE SINGLE MOST POWERFUL, ATTACKER-FAVOURABLE SENTENCE: the worst
     concrete consequence or what the attacker walks away with, first.
     Answer: what does the client lose, who can reach it, which control is missing, what to fix.
     LANGUAGE: plain C-level English first (no jargon), then a short technical detail where it
     helps. Mixed plain + technical language is expected across the report, always starting plain.
     Do not include endpoint paths, request syntax, hashes, byte counts or mechanism in the TLDR.
     Do not reuse a sentence from Technical summary. Write this section last. -->

<3 to 4 lines. What is lost, who can do it, which control fails, what to fix.>

---

## Technical summary

<!-- OPTIONAL - include only when it adds something. The technical record.
     FIRST SENTENCE is the strongest attacker-favourable consequence in plain C-level language.
     Paragraph 1, 2 to 4 lines: the issue in plain language, the missing control, the consequence.
     Paragraph 2: the exact request, the exact response, the numbers that prove it.
     Then at most 3 bullets: root cause, reach, and one more only if it adds.
     No "C-level." or "Technical." labels. No restatement of the TLDR. -->

<Plain-language paragraph, 2 to 4 lines.>

<Technical paragraph: exact request, exact response, the numbers.>

- Root cause: <one line>
- Reach: <who can do it, with what prerequisite>
- <One more bullet only if it strengthens the claim>

---

## Timeline

<!-- OPTIONAL - include only when it adds something. When it happened, as sequence and date.
     Include the setup, the reproduction, the control run and the confirmation.
     Do not replay the attack mechanics that Attack path owns.
     Put a date range in the intro; leave the per-row date cell out when it repeats. -->

| Sequence | Event | Result |
|---|---|---|
| 1 | <first action> | <observed result> |
| 2 | <second action> | <observed result> |

---

## Affected scope

<!-- The boundary of the finding.
     Product, endpoint or channel, caller requirement, victim requirement, data class, repeatability.
     Extend the table with the affected object class, the identity class and the deployment scope.
     Do not paste a population paragraph that a sibling report also uses. -->

| Dimension | Value |
|---|---|
| Product | <product and surface> |
| Endpoint or channel | <exact path or channel> |
| Caller requirement | <account, role, token, prerequisite> |
| Victim requirement | <what must exist on the victim side> |
| Data exposed or changed | <object class, not a generic CIA phrase> |
| Identity class | <who is affected: employees, customers, tenants> |
| Repeatability | <one shot or repeatable, and the cost per attempt> |

---

## Attack path

<!-- The how, step by step.
     The first sub-heading is ALWAYS `### Attack mechanism in simple words`.
     Each step carries the exact request and the expected observation.
     Split any step over about four lines. Do not restate Timeline rows.
     Include the setup state the attacker must reach and the control that fails at each hop. -->

### Attack mechanism in simple words

<!-- REQUIRED sub-heading at the top of Attack path.
     Two short paragraphs in mixed plain C-level + technical language, then at most 3 bullets:
     - Paragraph 1: the attacker's bare requirement and 2 to 3 standard ways to acquire it. State
       the real cookie / same-site / session preconditions honestly.
     - Paragraph 2: the clearance chain in order: the attacker does X, that gate clears, then Y,
       and so on until funds or data are taken. Say exactly which key or cookie did which hop and
       whether the victim is prompted at any point.
     - Bullets (max 3): the whole requirement, the clearance chain, and any second route.
     Do not repeat the Technical summary tables or exact numbers; the numbered steps below carry them. -->

1. <Step with the exact request or action.>
2. <Step.>

```http
<exact request, redacted of secrets>
```

3. <Step with the exact response or observation.>

---

## Root cause

<!-- Why the control fails, in present tense.
     Name the check that should exist, where it belongs, and why the current code skips it.
     A short numbered list when the defect is compound. No consequence here; Impact owns that. -->

<The missing control, where it is enforced, why it fails, the properties that combine.>

---

## Impact

<!-- THE STRONGEST SECTION IN THE REPORT.
     FIRST SENTENCE MUST BE THE SINGLE MOST POWERFUL SENTENCE: the worst concrete consequence or
     what the attacker walks away with, first.
     Choose one Impact pattern and name it in audit/report_gate.tsv:
       Consequence stack (default): C-level impact in 3 to 5 lines, the mechanism and precondition,
         then one subheading per consequence, each with actor, amount or scope, repeatability and
         precondition.
       Quantified table (data exposure, PII, records, money): C-level impact, mechanism, then a table
         of data class, count, actor, precondition, closing on scale, repeatability and worst case.
       Scenario walkthrough (business logic, money flow): C-level impact, the actor's starting
         capability, then the steps with an observation each, then the loss and repeatability.
       Chain delta (compound path): C-level compound impact, the transition that connects the parts,
         then standalone versus compound and the score ceiling.
     Always answer: what is broken, who is affected and who can reach it, what they lose, the worst
     realistic case, what proves it, how much and how often and under which precondition.
     Add consequence, never restate Technical summary. Every worst-case line traces to a test that
     was run; if none reached it, cut the line. -->

<Consequence paragraph in business terms.>

<Paragraph naming the security property that fails and the mechanics that let it fail.>

| Question | Answer from the evidence |
|---|---|
| What does the attacker get | <...> |
| Who reaches it | <...> |
| How far | <...> |
| What the first success unlocks | <...> |
| Worst case | <...> |

---

## Business impact by exposure

<!-- OPTIONAL - include only when it adds something. Consequences per data class or audience that the Impact prose does not
     state. Each row adds a consequence, not a number from the paragraph above.
     If nothing adds, keep the heading and say in one line why Impact stands alone. -->

| Exposure | Typical content | Consequence |
|---|---|---|
| <data class or audience> | <...> | <...> |

---

## Severity

<!-- The scoring line, a per-metric or per-dimension table, and, when the
     business rating and the CVSS band differ, the one line that reconciles them.
     No justification paragraphs anywhere else in the report. -->

**<score>.** <One line naming the mode.>

| Dimension or metric | Value | Basis |
|---|---|---|
| <metric or dimension> | <value> | <one line> |

---

## Requirements

<!-- What the attacker must hold, stated as fact, one bullet per prerequisite.
     Then the acquisition limit as a limit, never dressed as a mitigation.
     If a prerequisite was tested and closed, say what was tested and what it returned. -->

<What the attacker must hold.>

---

## Evidence

<!-- The proof table plus the raw excerpts that back it.
     Table: artifact, what it proves, hash or count.
     Then the shortest complete request and response pair for the decisive read, in code blocks.
     Then the artifact inventory: every file, its size and its hash prefix.
     One number is printed where it proves something; elsewhere refer to it. -->

| Artifact | What it proves |
|---|---|
| <path or hash> | <the number or bytes it establishes> |

```http
<decisive request>
```

```http
<decisive response, headers and body excerpt>
```

---

## Controls

<!-- OPTIONAL - include only when it adds something. The counter-evidence matrix: what was sent, what was refused, what the
     negative control proved. One row per control, with the exact status and body shape.
     Include the control that should have reproduced the effect and did not.
     Do not replay Timeline rows. -->

| Control | Result |
|---|---|
| <control action> | <status and body shape> |

---

## Detection and monitoring

<!-- OPTIONAL - include only when it adds something. What a defender alerts on, derived from this mechanism only.
     Give the log source, the field pair, the condition and the expected false-positive shape.
     Name the query or measurement instead of inventing numbers. Not the remediation steps. -->

<Detection guidance with the field-level condition.>

---

## Bounty Request and Reward Analysis

<!-- OPTIONAL - use when the program publishes a payout scale or reward bands. Include only when
     it adds something.
     WRITING GUIDE:
     - Make ONE concrete request in USD. Do not give a range unless the operator explicitly asks
       for one.
     - Quote the program policy VERBATIM (character-for-character, exact spacing in a ```text
       block) for the payout scale and the severity definition. Name the public policy URL.
     - Explain the funds-theft / data-theft angle: map the demonstrated result to the policy's
       Critical definition and pay band using the measured impact. Never condition disclosure on
       payment; every detail and the proof of concept are already in the report.
     - Shape: one request line, the verbatim quotes, then one 4 to 5 sentence justification
       paragraph, then at most 2 bullets (requested amount, why this amount).
     - If a program has no bounty scale, delete this section. -->

We request a bounty of USD <amount> for this finding.

The <program name> policy at <public policy URL> publishes this payout scale verbatim:

```text
<verbatim payout scale from the policy>
```

The policy defines <severity> severity verbatim:

```text
<verbatim severity definition from the policy>
```

<4 to 5 sentences: why this finding meets that severity definition, what was executed, what
the attacker steals or reads, and why the requested amount fits the band.>

- **Requested amount:** USD <amount>, inside the published <severity> range of USD <min> to USD <max>.
- **Why this amount:** <one line tying the measured impact to the band.>

---

## Remediation plan

<!-- The fix, phased, with owner and verification per phase.
     This is the only remediation list in the report. No separate prose Remediation section.
     Each phase names the file, endpoint or middleware where the change lands. -->

| Phase | Action | Owner | Verification |
|---|---|---|---|
| 1, hours | <...> | <team> | <test that proves the fix> |
| 2, days | <...> | <team> | <...> |

---

## Regression test specification

<!-- OPTIONAL - include only when it adds something. A distinct test, not the plan's verification column reworded.
     Setup, pre-fix action, post-fix expectation, legitimate-use control.
     If it adds no distinct test, keep the heading and state that the plan covers it in one line. -->

1. <Setup.>
2. <Pre-fix action that reproduces.>
3. <Post-fix expected result.>
4. <Legitimate-use control that must still pass.>

---

## Indicators of compromise

<!-- OPTIONAL - include only when it adds something. Request or artifact patterns a defender can search.
     Give the field, the expected value and the reason it is anomalous. Not the Detection section. -->

- <concrete request or artifact pattern>
- <concrete pattern>

---

## Cleanup statement

<!-- OPTIONAL - include only when it adds something. What test artifacts were created, on which owned assets, what was not
     touched, and that no cookie, token or session value is stored in the bundle. -->

<Cleanup statement.>

---

## Methodology and constraints

<!-- OPTIONAL - include only when it adds something. Accounts, rate, live versus reconstructed, and the acquisition limit as
     a limit. Do not reprint the findings numbers that Summary and Evidence already carry. -->

<Method and constraints.>

---

## Glossary

<!-- OPTIONAL - include only when it adds something. Only terms this report actually uses. Never define PoE, the engagement
     score or other internal bookkeeping. -->

| Term | Meaning |
|---|---|
| <term> | <meaning> |

---

## Source

<!-- OPTIONAL - include only when it adds something. Provenance pointers only. -->

- Finding: <machine row path>
- Verification: <status key>
- Evidence: <index path>
- Report set: <path>
- Gate: <path>

<!--
CORE SPINE (mandatory, in this order):
TLDR, Affected scope, Attack path, Root cause, Impact, Severity, Requirements, Evidence,
Remediation plan.

OPTIONAL MODULES (include only when they add something the core sections do not state):
Technical summary, Timeline, Controls, Business impact by exposure, Detection and monitoring,
Regression test specification, Indicators of compromise, Cleanup statement, Methodology and
constraints, Glossary, Source.

There is no hard limit on section count, words or characters. Length is never a gate; evidence
is. Custom sections are allowed in any order after the core spine. If an optional module adds
nothing, omit it.

THE REPETITION TEST. Read only the first line of every section in order. If two lines say the same
thing, one section is redundant. The common failures: TLDR against Technical summary, Impact
against both, the business-impact table against the paragraph above it, Controls against Timeline,
and Remediation against its own plan.
-->
