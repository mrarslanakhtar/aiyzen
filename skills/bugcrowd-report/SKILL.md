---
name: bugcrowd-report
part: report
description: "Write, rewrite, audit and package Bugcrowd submissions to a neutral, decision-maker grade standard. The description body follows the operator-authored canonical template at `skills/bugcrowd-report/templates/bugcrowd-description.md`, with the situational adjustments that template permits. Strength-forward: the report argues only our strongest points and hands the triager no caveat. Enforces the C-level, technical, remainder Summary and Impact backbone, VRT selection and P1 to P5 severity rationale, Impact amplification in the space where caveats used to sit (what the attacker can do, missing control, reach, scale, what it unlocks, worst case), humanized prose with no emojis or em dashes, evidence and reproduction discipline, no self-killers (no duplicate/OOS pre-emption, no what-is-not-claimed, no hedge), and a self-contained package."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# Bugcrowd Report Standard

> **Base reports are detected automatically.** `scripts/check_report.py` reads the shape first. A report that starts with `## TLDR` and `## Technical summary` is a report-director base and is checked against the 20-section contract, with no VRT, target/expected/actual or steps requirement. Anything else is treated as a derived submission and checked against this platform's format. Use `--kind base` or `--kind submission` to force it.

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

**Input is the report-director base**, authored from `report-director/templates/private-engagement-base.md`. This skill derives its submission from that base and never re-authors it: no new claim, no softened control, no inflated impact. If a fact is missing, fix the base and re-derive.

## MISSION
Produce one Bugcrowd submission that classifies correctly, reads like an engineer wrote it, and persuades both the triager and the business owner. One root cause per report. A neutral voice. A Summary and Impact section that carry the submission on their own.

## REPORT PHILOSOPHY
1. **The report is the argument.** The title states the claim, the Summary makes it worth reading, the Impact makes it worth prioritizing.
2. **Neutral, not aggressive and not defensive.** State the mechanism, the reachable state, and the cost. Do not argue with the reader and do not soften the evidence.
3. **Two readers, two layers.** Write for the human triager and for the VRT classification layer without sounding like a template.
4. **The VRT is chosen, not guessed.** Exact category first; closest parent only with an explanation.
5. **Every claim is anchored.** Request, response, file, or labeled inference.
7. **One root cause, one report.** Two fixes means two reports and a cross-reference.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.


## CANONICAL DESCRIPTION TEMPLATE (read first)

The Bugcrowd description body must follow the operator-authored template:

```text
skills/bugcrowd-report/templates/bugcrowd-description.md
```

Read that file before writing the description. It is the canonical shape. `templates/full-report.md`, `templates/quick-report.md`, an older copy, or a template invented in the chat is not a substitute for the description body.

What the template fixes:

- Spine order: Summary, The Target (with How It Works), Steps to Reproduce, Impact, Remediation, optional Bounty request, courtesy closing.
- Summary: two paragraphs, regular reader then triager; optional third only when the finding needs it.
- Attack path: 2 to 3 plain lines, then 6 or 7 steps that mix what the attacker does with what it achieves.
- Steps: Mechanism, Setup, numbered steps, real command and output, negative control, and **What This Proves** in every step.
- Impact: C-level paragraph, technical paragraph, What the attacker gets, What was exposed, What is missing, The worst case, Severity, Detection.
- Remediation: minimal, structural, secrets, regression test, detect and rotate.
- Courtesy closing, one or two human lines.

What the template allows:

- Dynamic adjustment. The template says "thori bohat gunjaish": add a section, merge two steps, change a line count, or add a table when the finding demands it. Do not pad to look thorough.
- The optional Bounty request only when the operator explicitly asks for it.
- Bold or italic on the sentences that carry the claim.

What is fixed even when adjusting: the spine order, the Summary and Impact backbone, the end-to-end proof, the negative control, the 25,000 hard character limit, the forbidden sections and the courtesy closing.

**Length, exactly.** The Bugcrowd form HARD LIMIT is 25,000 characters; a paste above it is rejected. The working band is 24,100 to 24,500, kept as a cautionary buffer so manual adjustments can still be made at filing time. Outside the band the linter prints a FLAG for the operator only; the writer agent leaves the file as is unless the operator directs an adjustment. Below 24,100 is never padded with filler. Aim inside the band, and treat 25,000 as the only hard wall. **CVSS never appears in the Bugcrowd copy**: the paste carries VRT and the P-level, while the CVSS score and vector stay in the full/base report.

If the template file cannot be read, stop and report a missing input. Do not invent a different description shape.

## IRON RULES
1. One root cause per report.
2. Title: root cause, target, impact, worst case, 300 characters or fewer.
3. The first 200 words carry the verdict. The Summary starts with the consequence.
4. Summary and Impact keep the order C-level, technical, remainder, with the pattern chosen from the table below.
5. Humanized voice and language (hard): use **we/our** for executed work, never `I/my/mine/me/myself`; direct wording, active voice; neutral and confident (no offensive framing, no defensive justification, no apology, no marketing language); **no hedge words** (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically); no AI tell phrases and no AI-work signals (no bold lead-in paragraph openers, no repeated `verbatim`, no meta disclaimers, no hedged intent inference, no `harness` or `expected observation` labels). No emojis, no em dashes, no arrows, no section signs, no decorative symbols. **Start Summary and Impact with the single most powerful sentence.**
6. Triager-facing single document: one self-contained document with everything embedded - no internal file/state/other-finding references, no dependency on any external file or attachment.
7. Every claim carries an evidence level and an artifact.
8. Impact is actor-specific and numeric: who loses what, how much, how often, under which precondition.
9. Reproduction runs from the package alone, with a negative control and expected output.
10. State the VRT default and your P-level. If they differ, write the rationale.
11. The duplicate and out-of-scope checks happen inside the engine, not in the report. Do not name a sibling or argue scope in the prose; it invites a rejection.
12. Claim only what is proven. Keep "what is not claimed", latent or lab-only caveats and self-doubt out of the report body.
13. Stop at ready for operator review. Filing belongs to the operator.
14. **The description follows the canonical template.** `templates/bugcrowd-description.md` is the operator-authored shape; situational additions are allowed exactly as the template says, but the spine and the backbone are fixed.
15. One bundle folder per finding: `10_reports/<NN>_<slug>_p<sev>/`, with the main report at `<slug>_p<sev>.md` and the pasted body at `bugcrowd_description_<slug>_p<sev>.md`. The slug is the vulnerability title, filler words removed, at most four words. Never name a file `report.md`, `submission.md`, `SUBMISSION.md` or `description.md`. Generate the names with `scripts/report_naming.py`, never by hand.

## NO REJECTION EXCUSE (self-killers)

Nothing in the report should give a triager or program a reason to reject, downgrade or merge. The report states the finding; the negative checks happen inside the engine. Keep these out of the prose:

- **Duplicate pre-emption.** Do not name the nearest sibling or write "this is not a duplicate of X". Comparing in the report hands the triager a duplicate to cite.
- **Out-of-scope pre-emption.** Do not write "this is in scope because...". It reads as doubt. State the asset and move on.
- **What is not claimed.** Do not list what the bug is not (latent, lab-only, unreachable, theoretical). Every "not" is a hook for a rejection. Claim only what is proven.
- **Hedging.** No might, could, possibly, probably, seems, appears, perhaps, maybe, likely, "I think". Write the demonstrated fact.
- **Apology and defence.** No unfortunately, sorry, "I could not", "this may not be a bug", please. State it, do not plead.
- **Self-deprecation.** No minor, "low impact", only, just, "not severe" in the body. Impact argues the real cost.
- **Comparison.** No "similar to", unlike, "different from", "the same as but". It invites a merge.
- **VRT and P-level doubt.** Do not write "this might be a P3". State the VRT default, your P-level and the rationale; keep the uncertainty out.
- **N/A pre-emption.** Do not argue "this is not N/A". Show the impact.
- **Dating metadata.** No CVE, internal ticket id or model name. It dates the report and invites matching.
- **Filler.** No background the decision maker does not need. Summary and Impact carry the report.

A "not" that is not the proven impact is a self-killer.

## IMPACT AMPLIFICATION (the space where caveats used to sit)

The Impact section argues only strength. Finding the weakness is the triager's job; do not hand it to them. Where the old structure wrote "what is not claimed", amplify the Impact instead. Add, positively and without caveats:

- **What the attacker can do:** the concrete actions, in order, not an adjective. This is the amplifier; name it plainly.
- **The missing control:** the one thing the server fails to do, in a sentence.
- **Who reaches it:** anonymous, internet, no account, any account, one request. The easier to reach, the higher the impact; say so.
- **How far and how often:** all users, all tenants, every request, every checkout. Scale is impact; quantify it.
- **What the first success unlocks:** the token it leaks, the admin it reaches, the data it opens, the chain it starts. Point forward.
- **The worst case:** the maximum plausible loss in money, data, control or trust, as the attacker takes it.

Every line makes the finding bigger. Nothing here is a caveat. If a sentence does not make it bigger, cut it.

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

These two sections decide the submission. Write them first, revise them last, and never let another section carry their weight.

### Choose a pattern, not a straitjacket

Every report keeps the same transition: **C-level paragraph, technical paragraph, remainder**. The patterns change the remainder and the length, not the order. Choose one Summary pattern and one Impact pattern, name the choice in `audit/report_gate.tsv`, and keep the invariants.

| Finding | Summary pattern | Impact pattern |
| IDOR, data exposure, missing auth | Evidence-led or Standard | Quantified table or Consequence stack |
| Auth bypass, SSO, identity | Standard | Consequence stack |
| Chain or multi-step abuse | Path-led | Chain delta |
| Business logic, pricing, payments | Decision-led | Scenario walkthrough or Quantified table |
| Privacy, PCI, regulatory | Decision-led | Compliance map |
| Cloud, infrastructure, secrets | Evidence-led | Consequence stack |
| Simple low or medium | Minimal | Consequence stack |

### Summary patterns

- **Standard:** C-level verdict, technical mechanism, navigation chain.
- **Evidence-led:** C-level verdict, technical paragraph with the decisive request and response, evidence bullets.
- **Path-led:** C-level verdict, technical transition, numbered path. Best for chains.
- **Decision-led:** C-level business risk, technical mechanism, proof bullets.
- **Minimal:** short C-level, short technical, three bullets.

Every pattern still answers: what is broken, who is affected, what they lose, worst case, and what proves it.

### Impact patterns

- **Consequence stack:** C-level impact, technical mechanism, one subheading per consequence.
- **Scenario walkthrough:** C-level impact, technical precondition, actor steps and loss.
- **Quantified table:** C-level impact, technical mechanism, table of class, count, actor and value.
- **Chain delta:** C-level compound impact, technical transition, standalone versus compound.
- **Compliance map:** C-level obligation, technical evidence, framework map.

Every pattern still names the actor, the amount or scope, the repeatability and the precondition.

### Write the impact like the attacker uses it

Not "user IDs can be changed." Write "anyone with an account can download every customer's invoice in 10 minutes."

One clear attack story, short, with the proof that it works inside scope. Triage does not fix bugs, it fixes risks it can picture. Payers pay risk advisors, not mere hackers, so write as both: the hacker who proved it and the risk advisor who names the loss.

### Invariants, not paragraph counts

- Verdict in the first two sentences.
- At least one number, count or concrete scope.
- Worst case explicit.
- Consequence chain navigable with bullets, numbers, a table or subheadings.
- No paragraph longer than 6 sentences.
- No emojis, no em dashes, no en dashes, no arrows, no ellipses, no section signs, no decorative symbols.
- No comprehensive, robust, leverage, seamless, holistic, crucial, or utilize.
- Neutral voice: factual, not aggressive and not defensive.

If a pattern does not fit the evidence, change the pattern. Do not change the evidence.

### Shape gate

- Is the pattern named and used consistently?
- Is the order C-level, technical, remainder?
- Do the first two sentences carry the verdict?
- Is the worst case explicit?
- Is there a number or concrete scope?
- Does Impact add something Summary did not already say?
- Does the pattern fit the finding, or was it forced?

Detail and examples: `references/summary-impact.md`.

## DECISION-MAKER LAYER
The Summary and Impact must answer five questions without another section:
1. What is broken?
2. Who can reach it, with what prerequisite?
3. What does the attacker gain, measured in data, money, control, or trust?
4. How often and how far can it scale?
5. What is the cost of leaving it unfixed?

If the reader needs the reproduction section to answer question 3, the Impact section is not finished.

## VOICE
Engineer to engineer, neutral and confident throughout. Short sentences. Active voice (name the actor and the object). Concrete nouns and numbers. Use **we/our** for executed work, never `I/my/mine/me/myself`. No hedge words (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically). No offensive framing, no defensive justification, no apology, no marketing language, no AI tell phrases. One idea per paragraph. **The first sentence of the Summary and of the Impact section is the single most powerful sentence**: the worst concrete consequence or what the attacker walks away with, first. No rhetorical questions, no exclamation marks, no "imagine", no "in today's landscape".

The report is a triager-facing single document: embed every request, response, status line, body excerpt, control and number. Never reference internal files, internal state, other findings, task/campaign ids, internal tools or internal process words, and never depend on an external file, attachment or link.

Build an anchor lexicon of four to eight finding-specific nouns and use them naturally.

## VRT SELECTION
1. Search the VRT for the exact subcategory that names the missing control.
2. If no exact match exists, choose the closest parent and explain the mapping in one sentence.
3. Record the VRT default priority.
4. **Check domain fit and variant property before accepting the priority.** The category must
   describe the product and the object. A dApp category (Marketplace Security, DeFi, Smart
   Contract) does not fit a centralized payments API, and a variant only applies if the
   object has its literal property (iterable ids are iterable, a price or fee is attacker
   controlled). If the fit is weak, either move to the truest category and argue the level,
   or state the mismatch and the closest parent. Never pick a category for its default
   priority.
4. If your P-level differs, write the severity rationale.
5. Do not invent a category. Do not choose a broader category to inflate priority.

Detail: `references/vrt-and-severity.md`.

## SEVERITY AND P-LEVEL
| Level | Typical label | Typical scope |
| P1 | Critical | Broad compromise, high-value asset, low prerequisite |
| P2 | High | Significant impact with a realistic prerequisite |
| P3 | Medium | Bounded impact, compensating controls |
| P4 | Low | Limited security consequence |
| P5 | Informational | Best practice or no demonstrated impact |

Every full report includes the VRT category and default priority, your P-level, a rationale if they differ, and a conditional matrix: assumption, P-level if true, P-level if false. Do not inflate to reach a band.

**No CVSS in the Bugcrowd copy.** Bugcrowd rates with its in-house taxonomy (VRT plus P1 Critical / P2 High / P3 Medium / P4 Low / P5 Informational), not CVSS. The Bugcrowd description and any Bugcrowd-facing field carry the VRT category and the P-level only. A CVSS vector belongs in the base report (and in HackerOne submissions, where the platform uses it), never in the Bugcrowd copy. Keep the CVSS arithmetic in the base so the score stays checkable, and keep the Bugcrowd copy on the P-level.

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
3. **Duplicate and OOS (internal):** compare root cause, transition, prerequisite, asset, and fix against the nearest sibling, and check the OOS clause. Record the verdict in the engine ledger; do not put the comparison in the report.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | Summary is one paragraph or generic | rewrite in the C-level, technical, remainder order before anything else |
| B | Impact has no numbers or actors | return to evidence and quantify |
| C | VRT is guessed or missing | select the exact category or explain the parent |
| D | P-level differs from VRT with no rationale | write the rationale and the conditional matrix |
| E | Claim has no artifact | label it inferred or remove it |
| F | the report argues duplicates or OOS | move it to the engine ledger, keep the report clean |
| G | Lint fails | fix the error; justify every warning |
| H | the HOSTILE PRE-FILING QUESTIONNAIRE (`triage-validation`, 12 questions) is not answered with evidence | answer all 12 in the audit notes, fix every "no", then re-check before drafting |

## OUTPUT AND NAMING

Every finding ships one numbered bundle. The primary file is named after the vulnerability, never `report.md` or `submission.md`.

Generate the names, do not invent them:

```bash
python3 scripts/report_naming.py --title "Cross-tenant IDOR on invoices" --severity 2 --index 3
# folder = 03_cross-tenant-idor-invoices_p2
# main   = cross-tenant-idor-invoices_p2.md
# body   = bugcrowd_description_cross-tenant-idor-invoices_p2.md
```

The slug rule: lowercase, hyphenated, filler words removed, first four words of the title. Severity is `p1` to `p5`. The root is always `<project>/10_reports`, directly under the project directory; never `01_reports` and never a nested reports folder.

```
10_reports/
  03_cross-tenant-idor-invoices_p2/
    cross-tenant-idor-invoices_p2.md                 # main report, full template, no length limit
    bugcrowd_description_cross-tenant-idor-invoices_p2.md   # pasted body, target 24,100-24,500, hard max 25,000 chars
    README.md                                        # Title, Target, VRT, Severity, URL, files
    poc/
    logs/
    evidence/
    screenshots/
    attachments/
    policy.txt
    SHA256SUMS.txt
```

The lifecycle keeps the same numbered folder and changes only its parent:

```
10_reports/ready_for_operator_review/03_cross-tenant-idor-invoices_p2/
10_reports/submitted/open/03_cross-tenant-idor-invoices_p2/
10_reports/submitted/decided/03_cross-tenant-idor-invoices_p2/
10_reports/parked/03_cross-tenant-idor-invoices_p2/
```

`report-lifecycle` owns these moves and refuses `ready` until every gate passes.

Rules:

- The folder and the main file carry the same slug and severity; only the folder has the `NN_` index.
- The Bugcrowd fields live in `README.md`, not in the description body. The description file is the paste field and nothing else.
- A file called `report.md`, `submission.md`, `SUBMISSION.md` or `description.md` is a defect; rename the bundle.
- Validate before handing to the operator: `python3 scripts/report_naming.py --check <bundle> --platform bugcrowd`.


## DESCRIPTION DERIVATION (canonical)

The description is not written from scratch. It is derived from the base report and it is the one file Bugcrowd pastes into the description field.

| Item | Value |
|---|---|
| Input | `<slug>_p<sev>.md` from `report-director`, no length limit |
| Output | `bugcrowd_description_<slug>_p<sev>.md`, target 24,100 to 24,500 chars, hard max 25,000 |
| Template | `templates/bugcrowd-description.md` (the operator's canonical template) |
| Provenance | `references/bugcrowd-description-template-source.md` and the byte-identical original at `references/bugcrowd-description-template-original.md` |
| Trimming | `templates/trimming-guide.md` |
| Linter | `scripts/check_description.py` |

Spine order: Summary, The Target (with How It Works), Steps to Reproduce, Impact, Remediation, optional Bounty request, courtesy closing.

The template shape, in order:

1. Summary: paragraph 1 for regular readers (lead with the win, worst case), paragraph 2 for triagers (the missing control and what was executed), optional third only if the finding needs it.
2. The attack path: 2 to 3 plain lines, then 6 or 7 steps, each mixing what the attacker does with what it achieves.
3. The Target: high-level scope, then what the application does, what data it holds and the owner.
4. How it works: the single line from one request to the final impact.
5. Steps to Reproduce: Mechanism, Setup, then numbered steps with real commands, real output, a negative control and **What This Proves** in every step.
7. Impact: paragraph 1 C-level, paragraph 2 technical, then What the attacker gets, What was exposed, What is missing, The worst case, Severity, Detection.
8. Remediation: minimal, structural, secrets, regression test, detect and rotate.
9. Courtesy closing, one or two human lines.
10. Optional Bounty request only when the operator explicitly asks.

Rules:

- Hard cap 25,000 characters; the working band is 24,100 to 24,500 (cautionary buffer for manual pre-filing edits). Outside the band the linter raises a FLAG for the operator only, and the agent adjusts only on an operator directive. Above 25,000 is rejected. Trim repeated output, internal IDs and anything the base proves twice. Never cut the Summary verdict, Impact backbone, end-to-end proof, negative control or courtesy closing. Never place a CVSS score or vector in this file.
- Forbidden in the body: "What Is Not Claimed", "Duplicate Differentiation", OOS rebuttal. Those stay in the engine ledger and README.
- Important sentences in bold or italic. Assertive proof voice. No emojis, no AI-cliche filler.
- The description stands alone: a triager may never open the zip.
- Lint before the gate:

```bash
BUNDLE="10_reports/03_cross-tenant-idor-invoices_p2"
DESCRIPTION="$BUNDLE/bugcrowd_description_cross-tenant-idor-invoices_p2.md"
python3 scripts/check_description.py "$DESCRIPTION" --package "$BUNDLE"
```

The linter enforces the cap and the forbidden sections. It does not replace a human read.

## HOSTILE GATE

Before handoff, run `hostile-gate-runner` with the report and package only. The report is not delivered until the gate returns PASS or PASS WITH NOTES.

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| findings | the validated set and their evidence | what is reportable |
| engine state | `state/reports/`, triage verdicts | what is ready |
| vault | `Reports/`, `Evidence/`, `Root Causes/` | the narrative and the leaf links |
| canonical template | `skills/bugcrowd-report/templates/bugcrowd-description.md` | the exact description body shape; read it before writing |
| platform rules | scope, severity model, caps, exclusions | the format |
| gate output | `hostile-gate-runner` verdict | whether it may be delivered |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

After the hostile gate passes, the bundle is promoted and recorded by `report-lifecycle`; this skill only derives the platform file.

**This skill owns:** Write, rewrite, audit and package Bugcrowd submissions to a neutral, decision-maker grade standard.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
| the proof is incomplete | `verification-gate` |
| duplicate or scope doubt | `triage-validation`, `triage-audit` |
| before delivery | `hostile-gate-runner`, `hostile-gate-judge` |
| platform field trimming | `bugcrowd-report` or `hackerone-report` |
| the operator must file | stop at READY_FOR_OPERATOR_REVIEW |
| the base report and the package | `report-director` |
| the report must survive the hostile gate | `hostile-gate-runner` |
## AGGRESSION HOOK

The report is not a summary of effort. It is the strongest true claim the evidence supports, with the counter-control that makes it undeniable. Cut anything that does not make the finding bigger or more certain.

**Planner output:** `state/report/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
The report is ready when the claim fits one sentence, the Summary and Impact pass the shape gates, the VRT and P-level are argued, every claim has a level and an artifact, the package reproduces in a clean sandbox, the duplicate and OOS checks are recorded in the engine (not argued in the report), and the linter passes. Then it goes to the operator.

## VERIFY WHAT WAS FILED (Bugcrowd, read-only)

The operator files. Once a submission exists, the harness can read it back instead of
guessing: the Hacker API returns the real state, severity, VRT id and activity history.

`report-lifecycle` owns the script; it resolves the token by itself (environment first,
then `~/.bashrc`) and never prints it. For live program scope, use `scope-policy/references/bugcrowd-live-fetch.md`.

```bash
SCRIPT=~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py
python3 "$SCRIPT" engagements --pages 3
python3 "$SCRIPT" list --json
python3 "$SCRIPT" export --out 06_state/submissions.jsonl --details
python3 "$SCRIPT" show "$SUBMISSION_ID"
python3 "$SCRIPT" check "$BUNDLE"
```

`export --details` is the full submissions section: every submission, its state, severity,
VRT and activity keys. Use it before writing and before filing.

What to do with the answer:

- `state: new` or `triaged` with `needs_action: false` means triage has not started. Nothing to do but wait; do not poke the platform.
- `state: accepted | duplicate | informational | closed` is a decision. Hand it to `report-lifecycle decided`; never write a verdict the platform did not give.
- A `severity` or `vrt_id` that differs from the package means the submission form was filled wrong. Record the delta; a correction is a new submission or an operator message, never an edit of the frozen package.
- The list endpoint is flat and paginated (`limit` 20, `pagination.has_more`); only `show` carries `include=activities`.
- The API detail also returns `needs_your_action`. A submission at `new` with `needs_action: false` is waiting on triage, not on the hunter.
- Full endpoint reference: `report-lifecycle/references/bugcrowd-hacker-api.md`.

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
- `templates/bugcrowd-description.md`
- `references/bugcrowd-description-template-source.md`
- `references/bugcrowd-description-template-original.md`
- `templates/trimming-guide.md`
- `templates/full-report.md`
- `templates/quick-report.md`
- `templates/metadata-block.md`
- `examples/worked-p2.md`
- `scripts/check_report.py`
- `scripts/check_description.py`
- `~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py` (read-only platform status)
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## FORBIDDEN SECTIONS (the standard)
- A report must NOT carry a "what is not claimed" / "not claimed" section or a duplicate-differentiation / dedup section. Those are self-killers: they hand the triager a reason to reject or merge.
- The negative checks (duplicate, OOS, latent) happen inside the engine (triage-validation, verification-gate, hostile-gate-runner), not in the submission prose.
- The linter errors on any heading matching those phrases; phrase-level self-killers remain warnings.
- Keep the impact argument positive: state what the attacker can do, the missing control, the reach, the scale, what it unlocks, the worst case.

## PLATFORM BOUNDARY

This skill and `hackerone-report` share the same spine (C-level, technical, remainder Summary and Impact) and the same evidence bar. They differ in the only places that matter:

| | Bugcrowd (this skill) | HackerOne |
| Severity model | P1 to P5 with VRT class | CVSS 3.1 plus program bands |
| Hard cap | description 25,000 characters (working band 24,100-24,500 as a cautionary buffer), trimmed by `bugcrowd_report_template` | no field cap of that kind |
| Priority field | VRT selection is mandatory, P-level only (no CVSS anywhere in the copy) | CVSS vector and justification |
| Reward ask | optional bounty request section | not part of the submission |

Write the base report once with `report-director`, then derive. Do not maintain two divergent bodies.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
