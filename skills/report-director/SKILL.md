---
name: report-director
part: report
description: "Orchestrate the final report from validated findings: choose HackerOne or Bugcrowd, enforce the C-level, technical, remainder Summary and Impact backbone, route to the platform standard, run the evidence check (duplicate and scope checks stay internal so the report has no self-killers), lint, and build a self-contained package. Use after triage-validation and before operator review."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# report-director

## MISSION
Turn validated findings into submission-ready reports that a triager can verify in one pass and a decision maker can fund without a second meeting. The director does not invent findings; it selects the platform standard, enforces the backbone, and refuses to package a report that fails the gates.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

## IRON RULES
0. **Package the strongest demonstrated finding.** Read `state/values.jsonl` and run `scripts/quality_gate.py`. If the strongest finding is a Medium and it is the ceiling, ship it alone; the value bar gates portfolio choice, not packaging. Send the set back only when no finding is demonstrated at all. The headline is the top row of `values.jsonl`, not the favourite.
1. **One report per root cause.** Two fixes means two reports with a cross-reference.
2. **Summary and Impact are written first and revised last.** Every other section supports them.
3. **Neutral voice.** No aggressive framing, no defensive justification, no marketing language, no emojis, no em dashes, no decorative symbols.
4. **Platform choice is explicit.** HackerOne uses `hackerone-report`; Bugcrowd uses `bugcrowd-report`.
5. **Evidence before prose.** A claim without a request, response, or labeled inference does not enter the report.
6. **No pre-submission inflation.** Severity follows demonstrated impact, not the reward band.
7. **The package must reproduce from itself.** No author-machine paths, no missing files.
8. **The operator files.** The director stops at ready for operator review.
9. **No rejection excuse (self-killers).** The report carries no duplicate or scope pre-emption, no hedge, no "what is not claimed", no apology, no self-deprecation, no comparison to other findings, no dating metadata. The negative checks stay in the engine. A "not" that is not the proven impact is a self-killer.
10. **Amplify Impact.** The Impact section states what the attacker can do, the missing control, who reaches it, the scale, what the first success unlocks, the worst case. The space where caveats used to sit is now strength. If a line does not make the finding bigger, cut it.

## DEPTH CONTRACT
| Phase | Work | Exit condition |
|---|---|---|
| 1 Route | Platform, asset, weakness class, report tier | Standard file loaded, tier chosen |
| 2 Claim | One-sentence claim, actor, precondition, worst case | One root cause |
| 3 Backbone | Summary three parts, Impact three parts | Shape gates pass |
| 4 Mechanics | Root cause, reproduction, severity, fix, what is not claimed | Every section present |
| 5 Falsify | Defender, cold-reader, duplicate and OOS (internal) | Surviving objections recorded |
| 6 Package | PoC, evidence, hashes, README | Clean-sandbox run |
| 7 Lint | `scripts/report_pack.py lint` | No errors, warnings justified |
| 8 Hostile | `hostile-triager` with only the package | PASS or defects owned and fixed |

## PLATFORM ROUTING
| Signal | Standard |
|---|---|
| HackerOne submission, CWE weakness, CVSS severity | `hackerone-report` |
| Bugcrowd submission, VRT category, P1 to P5 | `bugcrowd-report` |
| Both platforms | Write the finding once, map fields twice, keep the root cause identical |
| Internal or client deliverable | Use the same backbone, then adapt the header and confidentiality block |

Load the full standard before drafting. Do not summarize the standard back to the user; execute it.

## BACKBONE ENFORCEMENT

Summary and Impact are the backbone. They are not one fixed paragraph count. Every report keeps the order **C-level paragraph, technical paragraph, remainder**. Choose one Summary pattern and one Impact pattern from the platform standard, name the choice in `audit/report_gate.tsv`, and keep the invariants.

| Finding | Summary | Impact |
|---|---|---|
| IDOR, data exposure, missing auth | Evidence-led or Standard | Quantified table or Consequence stack |
| Auth bypass, SSO, identity | Standard | Consequence stack |
| Chain or multi-step abuse | Path-led | Chain delta |
| Business logic, payments | Decision-led | Scenario walkthrough or Quantified table |
| Privacy, PCI, regulatory | Decision-led | Compliance map |
| Cloud, infrastructure | Evidence-led | Consequence stack |
| Simple low or medium | Minimal | Consequence stack |

Summary patterns: Standard, Evidence-led, Path-led, Decision-led, Minimal. Each keeps C-level, technical, remainder.
Impact patterns: Consequence stack, Scenario walkthrough, Quantified table, Chain delta, Compliance map.

Invariants:
- order: C-level paragraph, technical paragraph, remainder;
- verdict in the first two sentences;
- at least one number, count or concrete scope;
- actor, amount or scope, repeatability and precondition;
- worst case explicit;
- navigable consequence chain;
- no paragraph over 6 sentences;
- neutral voice, no emojis, em dashes, en dashes, arrows, ellipses, section signs or decorative symbols;
- no comprehensive, robust, leverage, seamless, holistic, crucial, utilize.

The pattern must fit the finding. If it does not, change the pattern, not the evidence.

## CHAIN IMPACT

When `chain-hunt` has a confirmed chain, the Impact section gets a second layer.

1. **Standalone impact first.** What each component finding proves on its own.
2. **Compound path.** The ordered nodes, the verified transition between them, and the additional capability the chain creates.
3. **Confirmed versus inferred.** Only the confirmed prefix raises the score. Inferred steps are named separately and never folded into the headline.
4. **One chain per section.** If the report contains two independent chains, use two subsections.

If the chain is not confirmed, do not add a compound impact section. Mention the inferred path in "What is not claimed".

### Write the impact like the attacker uses it

Not "user IDs can be changed." Write "anyone with an account can download every customer's invoice in 10 minutes."

One clear attack story, short, with the proof that it works inside scope. Triage does not fix bugs, it fixes risks it can picture. Payers pay risk advisors, not mere hackers, so write as both: the hacker who proved it and the risk advisor who names the loss.

## DECISION-MAKER CHECK
Before packaging, answer in the report itself:
1. What is broken?
2. Who can reach it, with what prerequisite?
3. What does the attacker gain, measured in data, money, control, or trust?
4. How far and how often does it scale?
5. What is the cost of leaving it unfixed?

If any answer requires the reproduction section, rewrite the Impact section.

## CORPUS-CALIBRATED STRUCTURE
The strongest reports in the seven-year corpus share five traits:
1. An executive summary with the verdict and the number in the first paragraph.
2. An impact section split into technical, financial, and compliance consequences.
3. A short escalation ladder showing what the first success enables next.
4. A reproduction path that runs without the author's machine.
5. Zero self-killers: no duplicate or scope argument, no hedge, no "what is not claimed" paragraph. The skeptical reviewer is answered by evidence, not caveats.

Use those traits without copying the corpus voice. Keep the language plain, specific, and neutral.

## EVIDENCE AND PACKAGE
1. Every claim has a level: theoretical, source-supported, environment-confirmed, controlled reproduction, end-to-end, independently cross-checked.
2. Every reproduction step has an expected observation and a `Proves:` line.
3. Build the package with:

```bash
python3 scripts/report_pack.py pack --report REPORT.md --platform hackerone \
  --out dist/finding-id --poc poc --evidence evidence --logs logs --screenshots screenshots
```

4. Lint before handoff:

```bash
python3 scripts/report_pack.py lint --report REPORT.md --platform hackerone --package dist/finding-id
```

## DUAL-SCRIPT POC GATE

Every validated finding ships two Python scripts, because they have different readers. A package with only one fails the audit.

| | `poc_<ref>.py` | `demo_<ref>.py` |
|---|---|---|
| Purpose | The attachment. A triager runs it to verify. | The recording. The operator runs it once on screen. |
| Style | Minimal and quiet. Exits non-zero when the target is not vulnerable. | Self-contained and readable on screen, short pauses between steps. |
| Output | Just enough to prove the finding. | Three labeled phases: `BEFORE`, `EXPLOIT`, `AFTER`. |

- `BEFORE` shows the legitimate path being refused. `EXPLOIT` shows the same thing succeeding through the flaw. `AFTER` shows the payoff and then the legitimate path still refusing. That is the baseline-first four-beat logic made obvious for a viewer with the sound off.
- **Inert markers only.** A canary string, marker file or marker record. Never destructive content, never more real data than the proof needs.
- **They clean up after themselves**, including when they fail halfway.
- **Two passing runs in a row** from a clean state. One green run proves little; save `run1.log` and `run2.log`.
- **No secrets and no lab addresses in the code.** Host, port and credentials are arguments or environment variables.
- **Run instructions are part of the package.** The hand-off block names the exact host and the copy-paste commands. Missing instructions fail the audit like a missing script.

## STATE AND CLOSURE WIRING

- The finding's durable state is its `lead-file` (`notes/<REF>-<slug>.md`). Read it before drafting; the report must match its claim, evidence and verdicts.
- A surface or finding marked clean or killed must carry a `steering-gate` verdict (`CLOSURE CONFIRMED` plus a reopen condition, or `KEEP HUNTING`). A closure without that verdict is not packaged as done.

## TOTAL KILL AND FORMAL PROOF

Before the hostile gate, answer two questions in the report:

1. **Is this total kill?** If yes, show the confirmed path to control, data or money. If no, name the cap and the strongest missing edge.
2. **Are all chains and claims formally proven end to end?** If not, list each unproven edge and send it back to the tester skill.

A report whose headline depends on an inferred edge is not ready. A report whose total-kill answer is missing is not ready.

## HOSTILE GATE

Before handoff, run `hostile-triager` with the report and package only.

```bash
python3 scripts/hostile_gate.py --report REPORT.md --package dist/finding-id \
  --json-out audit/hostile.json
```

The mechanical script checks package integrity, self-containment, required sections, request evidence, placeholders, banned characters and unresolved paths. The hostile skill then reproduces the report in a clean sandbox and attacks every claim.

- PASS: hand to the operator.
- PASS WITH NOTES: hand to the operator with the notes attached.
- FAIL: route each P0/P1 defect to its owner, fix, rebuild, and gate again from the top.

The report is not delivered before the hostile gate passes.

## GATES (routing, never decorative)
| Gate | Signal | Action |
|---|---|---|
| A | Summary is one paragraph | rewrite in the C-level, technical, remainder order |
| B | Impact has no actor or number | return to evidence and quantify |
| B2 | Confirmed chain is not reflected in Impact | add the compound path section |
| C | Mechanism needs a precondition not stated | add the precondition and the floor |
| D | the report argues duplicates or scope | move that to the engine ledger, keep the report clean |
| D2 | Impact stops at the read | add what the attacker can do, reach, scale, what it unlocks, worst case |
| E | Reproduction references an external path | embed it in the package |
| F | Lint errors | fix and rerun; justify warnings in the handoff |
| G | Platform standard not loaded | load it before writing another sentence |
| H | Hostile gate not run | run `hostile-triager`, then hand off only on PASS |
| I | Hostile gate returns FAIL | route defects to owners and re-gate |
| J | Total-kill answer missing | state YES with path, or NO with the cap |
| K | A chain is not proven end to end | list the defect, send to tester, loop back |
| L | Package has only one PoC script | add the missing `poc_` or `demo_` script and run it twice |
| M | A clean or killed surface has no steering verdict | run `steering-gate`, record `CLOSURE CONFIRMED` with a reopen condition |
| N | Report does not match the lead file | reconcile claim, evidence and verdicts before continuing |

## OUTPUT
```
REPORT.md
README.md
poc_<ref>.py
demo_<ref>.py
logs/
evidence/
screenshots/
SHA256SUMS.txt
audit/report_gate.tsv   # one row per gate: pass, fail, reason
audit/hostile.json      # hostile-triager verdict and defects
```

## HANDOFF
Hand the package to the operator with: title, platform, CVSS or P-level, one-line claim, evidence level, duplicate statement, lint result, hostile verdict, and the exact files in the package. The operator decides submission timing and visibility.

## RELATED
- `hackerone-report`
- `bugcrowd-report`
- `triage-validation`
- `evidence-hygiene`
- `lead-file`
- `steering-gate`

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.
