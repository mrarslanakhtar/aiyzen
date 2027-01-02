---
name: report-director
part: report
description: "Author the platform-agnostic BASE report from validated findings. The director writes one comprehensive, fully detailed base report per root cause with no length limit and complete freedom over structure and content: it may add any sections, depth, tables, diagrams and evidence it judges necessary. Platform submissions are derived from this base (bugcrowd_report_template derives the Bugcrowd description under the 24,500 cap; hackerone_report_template derives the HackerOne submission). The director runs the evidence check, lint, hostile gate and self-contained package, then stops at READY_FOR_OPERATOR_REVIEW; the operator files."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# report-director

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION
Turn validated findings into the strongest complete report the evidence supports, so a triager can verify it in one pass and a decision maker can fund it without a second meeting. The director does not invent findings. It authors the full base report, refuses to package one that fails the gates, and stops before filing.

## AUTHORITY AND SCOPE: THE PLATFORM-AGNOSTIC BASE REPORT

report-director is the master author. It produces ONE full base report per root cause. That base is the source of truth. Every platform submission is derived from it, never the other way around.

**What the base report is**

- Comprehensive and detailed. Include everything the finding needs to be verified and understood: root cause, exact reproduction, full request and response evidence, impact, escalation, chains, remediation, preconditions, worst case, and anything else that strengthens the case.
- No length limit. There is no word cap, no page cap and no sentence cap on the report as a whole. Length is set by the finding, not by a template.
- Built from the mandatory template. Every base report starts from `templates/private-engagement-base.md`. The twenty sections in that file are required and stay in order; the director adds, splits and invents around them. It never omits a required section, and if a section genuinely does not apply it keeps the heading and states why in one line.
- Complete freedom above the template. Within and around the template the director may add any subsection, table, diagram, appendix or argument it judges necessary. The template is the floor. It never caps depth.
- Platform-agnostic. The base is not written for HackerOne or Bugcrowd. It carries the full truth of the finding. Platform field names, VRT categories, severity bands and length caps are applied downstream, not here.

**The minimum, never the maximum**

The backbone, gate and structure rules in this skill are a FLOOR. They guarantee the report is never weaker than a known-good report. They never cap how far the director extends it. Add depth, evidence, narrative, tables, diagrams and new sections freely. Just do not fall below the floor.

**How platform submissions are derived**

The base is never trimmed by report-director. Derivation is a separate, downstream step:

- `bugcrowd-report` reads the base and derives the Bugcrowd submission: the DESCRIPTION body trimmed to the 24,100 to 24,500 character cap, plus VRT category and P1 to P5 fields.
- `hackerone-report` reads the base and derives the HackerOne submission: title, structured sections, CWE and CVSS.
- A derived submission may drop detail the platform does not need. It may never contradict, soften or inflate the base. If a derivation needs a fact the base lacks, fix the base first, then re-derive.

report-director owns the base and its evidence. The platform templates own the shape of each submission.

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
3. **Voice and language (hard).** Write in the researcher voice: **we/our** for executed work, never `I/my/mine/me/myself`. Direct wording, active voice (name the actor and the object). Neutral and confident: no aggressive framing, no defensive justification, no apology, no marketing language, no emojis, no em dashes, no decorative symbols. **No hedge words** (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically). Humanized language: plain words, varied sentence length, concrete nouns and numbers, no AI tell phrases (delve, robust, leverage, seamless, comprehensive, holistic, crucial, pivotal, landscape, tapestry, furthermore, moreover, in conclusion, it is important to note). **Start the TLDR, the Technical summary and the Impact section with the single most powerful, attacker-favourable sentence**: the worst concrete consequence or what the attacker walks away with, first. **Language mix:** open in plain C-level English, then carry the exact technical record; plain first, technical second.
4. **Base first, platform second.** Author the platform-agnostic base report. Platform submissions (`bugcrowd_report_template`, `hackerone_report_template`) are derived from the base afterward. Never let a platform cap or field list shrink the base.
5. **Evidence before prose.** A claim without a request, response, or labeled inference does not enter the report.
6. **No pre-submission inflation.** Severity follows demonstrated impact, not the reward band.
7. **Triager-facing single document.** The deliverable is ONE self-contained document written for a triager who has never seen our project, chat or files - never an internal memo or handoff note. Embed everything needed to verify every claim: exact request, exact response (status line, headers, body excerpt), the negative control, the numbers and the reproduction steps. **Zero references to internal files, internal state, other findings, task or campaign ids, internal tools or internal process words**: must NOT appear `state/tests/...`, `01_recon/...`, `/home/...`, `evidence/...`, `see F123`, `finding #123`, `PoE level`, `binding 1234`, `ARTEX`, `AIYZEN`, `hostile gate`, `ready_for_operator_review`. **No dependency on any external file, attachment, link or document**: artifacts may exist in the package, but the report body must prove every claim on its own. If printed alone, a stranger can verify every claim without asking a question and without opening another file.
8. **The operator files.** The director stops at ready for operator review.
9. **No rejection excuse (self-killers).** The report carries no duplicate or scope pre-emption, no hedge, no "what is not claimed", no apology, no self-deprecation, no comparison to other findings, no dating metadata. The negative checks stay in the engine. A "not" that is not the proven impact is a self-killer.
10. **One base, bounded derivations, one bundle name.** The base report is `10_reports/<NN>_<slug>_p<sev>/<slug>_p<sev>.md` and is the source of truth. The slug is the vulnerability title with filler words removed, at most four words. Platform files are derived from it: `bugcrowd_description_<slug>_p<sev>.md` and `hackerone_submission_<slug>_p<sev>.md`. Never name a file `report.md`, `submission.md`, `SUBMISSION.md` or `description.md`, and never let a derived file become the source of truth. Names come from `scripts/report_naming.py`.
11. **Amplify Impact.** The Impact section states what the attacker can do, the missing control, who reaches it, the scale, what the first success unlocks, the worst case. The space where caveats used to sit is now strength. If a line does not make the finding bigger, cut it.

### FINAL PRODUCT - DEFINITION OF DONE

After every gate, the deliverable is ONE triager-facing document that is:
1. **Duly vetted and fully verified**: every claim has an embedded request, response and control; no unlabeled inferred step.
2. **Sandboxed and reproducible**: runs from a clean sandbox with no author context, twice, and the negative control holds.
3. **Hostile gate / hostile reviews passed**: H1 accept = YES, H2 reproduce = YES, zero P0/P1 defects.
4. **Truly human-written**: we/our, active voice, neutral and confident, no hedge words, no AI tell phrases, and Summary and Impact open with the single most powerful sentence.
5. **Self-contained single document**: everything embedded, no dependency on any external file, document or attachment, no internal references, no internal-memo feel.

## DEPTH CONTRACT
| Phase | Work | Exit condition |
|---|---|---|
| 1 Frame | Asset, weakness class, audience, what the base must prove | Claim and scope fixed |
| 2 Claim | One-sentence claim, actor, precondition, worst case | One root cause |
| 3 Backbone | Summary and Impact shape met (C-level, technical, remainder) | Shape gates pass |
| 4 Mechanics | Root cause, reproduction, severity, fix, plus any added depth the finding needs | Core spine present, extensions documented |
| 5 Falsify | Defender, cold-reader, duplicate and OOS (internal), plus the live Bugcrowd submission list | Surviving objections recorded, no unfiled duplicate |
| 6 Package | PoC, evidence, hashes, README | Clean-sandbox run |
| 7 Lint | `scripts/report_pack.py lint` | No errors, warnings justified |
| 8 Hostile | `hostile-gate-runner` with only the package | PASS or defects owned and fixed |

## PLATFORM DERIVATION (downstream of the base)

The director writes the platform-agnostic base first. Platform-specific shape is a later, optional derivation. Pick a target only to know what fields and caps the derived file will need; it never constrains the base.

| Target | Derivation owner | What it produces |
| HackerOne | `hackerone_report_template` (`hackerone-report`) | Submission title, structured sections, CWE/CVSS, HackerOne fields, derived from the base |
| Bugcrowd | `bugcrowd_report_template` (`bugcrowd-report`) | DESCRIPTION body trimmed to the 24,100 to 24,500 cap, VRT category, P1 to P5, Bugcrowd fields |
| Both platforms | Both, in sequence | One base, two derivations, identical root cause and evidence |
| Internal or client deliverable | `redteam-report-template` or the base itself | Same base, adapted header and confidentiality block |

Load the platform template only when deriving that platform's submission. Do not let its cap or field list shorten the base. Do not summarize a standard back to the user; execute it.

## BASE TEMPLATE: CORE SPINE + OPTIONAL MODULES

Every base report is authored from `templates/private-engagement-base.md`. The template is a
palette, not a straitjacket: the **core spine is mandatory**, **optional modules are included only
when they add something** the core sections do not state. There is **no hard limit on section
count, words or characters**: the report is as long as its evidence needs. Length is never a gate;
evidence is.

### Core spine (mandatory, in this order)

| # | Section | What it must contain |
|---|---|---|
| 1 | TLDR | the decision-maker brief: worst consequence first, who can reach it, which control fails, what to fix |
| 2 | Affected scope | product, endpoint or channel, caller requirement, victim requirement, data class, repeatability |
| 3 | Attack path | opens with sub-heading `### Attack mechanism in simple words` (2 short mixed plain + technical paragraphs, then at most 3 bullets), then numbered steps with the exact request, exact response and expected observation; a reproduction one-liner first |
| 4 | Root cause | the missing control, where it is enforced, why it fails, the properties that combine |
| 5 | Impact | the strongest section: one named pattern, C-level impact, mechanism, per-consequence detail with actor and scale, worst case |
| 6 | Severity | the scoring line, a per-metric or per-dimension table, and the unconditional floor when impact is conditional |
| 7 | Requirements | what the attacker must hold, stated as fact, never dressed as a mitigation |
| 8 | Evidence | exact captured request/response pairs, response codes, numbers, negative controls |
| 9 | Remediation plan | the fix, phased, with owner and verification per phase |

### Optional modules (include only when they add something)

| Section | What it adds |
|---|---|
| Technical summary | the technical record when the Attack path needs expansion; never repeats the TLDR |
| Timeline | when it happened, as sequence and date |
| Controls | the counter-evidence matrix, when it is not already inside Evidence |
| Business impact by exposure | per-data-class or per-audience consequences the Impact prose does not state |
| Detection and monitoring | what a defender alerts on, derived from this mechanism |
| Bounty Request and Reward Analysis | one USD request (no range unless the operator asks), verbatim policy payout scale and severity definition, funds-theft angle, at most 2 bullets |
| Regression test specification | a distinct test that fails pre-fix and passes post-fix |
| Indicators of compromise | request or artifact patterns a defender can search |
| Cleanup statement | artifacts created, assets used, no customer data, no tokens in the bundle |
| Methodology and constraints | accounts, rate, live versus reconstructed, the acquisition limit |
| Glossary | only the terms this report uses |
| Source | public references only; never internal file paths, task ids or engine bookkeeping |

Always write these fields inside the core sections: a reproduction one-liner at the top of Attack
path; an evidence map (claim to exact capture); the assumptions and limits (assumed precondition,
what was not demonstrated); a quote of the scope line; and the test dates. Custom sections are
allowed in any order after the core spine. The director chooses the final structure.

**The scoring switch.** The template carries two scoring lines. Use exactly one:

- **CVSS mode.** Keep `**CVSS 3.1:**`, delete `**Engagement score:**`. The stated score must recompute from the vector with the CVSS 3.1 formula. A vector the evidence does not carry is never published, whatever the headline wants.
- **Score mode.** Keep `**Engagement score:**`, delete `**CVSS 3.1:**`. Justify the score from the four dimensions in the Severity section. This is the mode for an engagement whose severity is set by the operator on a business scale.

Never publish both lines, and never publish a vector next to a score that does not recompute.

**Enforcement.** Before the package step, run:

```bash
python3 scripts/base_template_check.py --report "$REPORT"
```

The checker fails only on hard defects: a missing core-spine section, core sections out of template
order, sections running together without `---`, duplicate sections, both scoring modes, no scoring
line, or a CVSS score that does not recompute from its vector. Section count, word count and
character count are never errors; length advisories, repeated figures and template labels are
warnings only.

### Standardized writing and structure (hard)

Every base report follows these rules, and `scripts/base_template_check.py` + `scripts/report_pack.py lint --platform bugcrowd` enforce the mechanical parts:

- **Strong opening sentence.** TLDR, Technical summary and Impact each open with the single strongest attacker-favourable sentence: what the attacker gets or what the customer loses.
- **Plain C-level first, then technical.** The first 2 to 3 lines of TLDR and Technical summary are plain English a non-technical executive understands. Exact endpoints, requests, responses and numbers follow.
- **Attacker-favourable, neutral, confident, humanized.** State what the attacker gets and what the victim loses. Do not open with controls or defensive framing; controls live in the Controls and Evidence sections.
- **Attack mechanism in simple words.** `## Attack path` starts with `### Attack mechanism in simple words`: two short paragraphs (bare requirement + 2 to 3 standard acquisition routes, then the clearance chain in order) and at most 3 bullets. No repetition of Technical summary numbers.
- **Metadata block.** Six bullets or fewer, one Markdown list item per line: `Finding`, `Affected asset`, `Severity` (class merged in), `CVSS 3.1` or `Engagement score`, `Verification`, `Report date` (prepared-for merged into this line). `base_template_check.py` fails on plain non-list lines, two fields on one line, missing required fields, or more than 6 field lines.
- **Bounty Request and Reward Analysis.** Include when the program publishes a payout scale: one concrete USD request (no range unless the operator asks), policy payout scale and severity definition quoted verbatim in `text` blocks from the exact policy PDF/text, a 4 to 5 sentence funds-theft justification, at most 2 bullets. Never condition disclosure on payment.
- **No repetition.** Each section has one job. TLDR, Technical summary, Attack mechanism and Impact must not repeat sentences, tables or exact numbers from each other. Use `scripts/report_director_scripts/report_semantic_scan.py` and `scripts/base_template_check.py` before packaging.
- **No AI-work signals (human work only).** The report must read as a human researcher's work. Do not open paragraphs with bold lead-ins (`**The embargo breach is measured.**`); use plain prose or `###` subheadings. Do not repeat `verbatim`; do not write meta disclaimers (`not a condition for disclosure`, `not a hypothetical exposure`, `included here`, `these pages`, `consistent with an intended ...`, `reproducible from the commands`); do not write `harness` (as in `reproducible local harness`, `harness files`, `embedded harness`) or `expected observation`. `report_semantic_scan.py` reports an `ai_work_signals` object as a hard violation, `hostile_gate.py` raises a P1 `ai-work-signal` defect, and both platform linters warn on the same patterns.

### Humanization pass (deterministic scan -> manual rewrite -> cold read)

Every outgoing base report runs this three-step pass before packaging. Full procedure in
`references/humanization-pass.md`.

1. **Deterministic scan (machine):** run `report_semantic_scan.py --json`, `base_template_check.py`,
   `scripts/report_pack.py lint` for bugcrowd and hackerone, and `scripts/hostile_gate.py`. AI-work
   signals are counted in the semantic scan `hard` count, so `hard` must be 0.
2. **Manual rewrite (human):** fix every flagged line by hand. Never run an automated rewriter or
   "humanizer" on the report: Kraken's policy makes automated / AI-generated reports ineligible and an
   automated rewrite can change exact evidence, numbers or request/response bodies.
3. **Cold read (fresh context):** give the report to a fresh-context reader (a fresh subagent, another
   model, or `hostile-gate-judge`) with no chat history. They answer: understandable without chat, in
   scope, adequately evidenced, overstated or understated, TLDR matches the findings, weakest sentence.
   Fix the weakest sentence by hand and repeat.

The `hostile-gate-judge` machine verdict (`accept_valid: true`, `reproduce: "yes"`) is the formal
cold-read gate before `report-lifecycle promote`.

**Derivation.** The platform skills consume this base:

| Target | Skill | What it does |
|---|---|---|
| HackerOne | `hackerone_report_template` (`hackerone-report`) | Submission title, structured sections, CWE/CVSS, HackerOne fields, derived from the base |
| Bugcrowd | `bugcrowd_report_template` (`bugcrowd-report`) | DESCRIPTION body trimmed to the 24,100 to 24,500 cap, VRT category, P1 to P5, Bugcrowd fields |
| Both platforms | Both, in sequence | One base, two derivations, identical root cause and evidence |
| Internal or client deliverable | `redteam-report-template` or the base itself | Same base, adapted header and confidentiality block |

Load the platform template only when deriving that platform's submission. Do not let its cap or field list shorten the base. Do not summarize a standard back to the user; execute it.

## SECTION CONTRACT: ONE JOB PER SECTION, NO REPETITION

A section earns its place by doing a job no other section does. Repetition is the most common defect in a templated report: the TLDR restates the Technical summary, the Impact restates both, the Controls table replays the Timeline, and Remediation, Remediation plan and the regression specification render the same fix three times. The report then doubles in length while adding no fact. This section is binding.

### The two summaries are not the same document

| Section | Reader | Job | Must not contain |
|---|---|---|---|
| TLDR | decision maker, 40 seconds | the short brief: what the client loses, who can reach it, which control is missing, what to fix | endpoint paths, request syntax, mechanism detail, hashes, byte counts, or any sentence that also appears in Technical summary |
| Technical summary | engineer and triager | C-level paragraph of 2 to 4 lines that names the issue and the missing control, then a technical paragraph with the exact request, the exact response and the numbers, then the bullets | a repeat of the Executive summary, or a mechanism paragraph that never states the consequence |

Write the TLDR last, after the Technical summary and Impact exist, and test it by deletion: if removing the TLDR loses nothing a decision maker needs, it was a restatement and must be rewritten. The TLDR answers "what do we lose and what do we fix". The Technical summary answers "how does it work". One is a brief, the other is the record.

Do not label the paragraphs `**C-level.**` or `**Technical.**` in the client deliverable. The labels are template plumbing and read as machine output. Write the paragraphs so their job is obvious from the content.

### Section jobs

| Section | Owns | Never repeats |
|---|---|---|
| Timeline | when things happened, as sequence and date | the attack mechanics already in Attack path |
| Affected scope | the boundary: product, endpoint class, caller prerequisite, victim prerequisite, data class, repeatability | the population paragraph copied into a sibling report |
| Attack path | the step-by-step how, with exact requests and expected observations | timeline rows, reworded |
| Root cause | why the control fails, in present tense | the Impact consequence |
| Impact | what the attacker gets, the missing control, reach, scale, what the first success unlocks, worst case | the Summary paragraphs, verbatim or near-verbatim |
| Business impact by exposure | consequences per data class or audience that the Impact prose does not state | rows that only restate the paragraph above the table |
| Severity | the scoring line, the per-metric justification, and the one line that reconciles a business rating with a different CVSS band | justification paragraphs parked in Attack path or Requirements |
| Requirements | what the attacker must hold, stated as fact | the acquisition limit dressed as a mitigation |
| Evidence | artifact to claim, with hashes and counts | the Controls results |
| Controls | the counter-evidence matrix: what was sent, what was refused, what the negative control proved | Timeline rows, replayed |
| Detection and monitoring | what a defender alerts on, derived from this mechanism | the remediation steps |
| Remediation plan | the fix, phased, with owner and verification | a second prose list of the same fixes |
| Regression test specification | a distinct test that fails pre-fix and passes post-fix | the Remediation plan's verification column, reworded |
| Methodology and constraints | accounts, rate, live versus reconstructed, the acquisition limit | the findings numbers again |
| Indicators of compromise | request or artifact patterns a defender can search | the Detection section, reworded |
| Cleanup statement | what was created, on which owned assets, what was not touched | the methodology |
| Glossary | only the terms this report uses | definitions of internal scoring or of PoE |
| Source | provenance pointers | evidence content |

### Number discipline

A number is printed where it proves something, once. After that the prose refers to it ("the 412-byte read above"), it does not reprint it. One figure appearing in five sections is not five times more convincing, it is five chances for a triager to spot an inconsistency.

### The defect list this rule exists to prevent

Every item below was found by a semantic review of a real report set. Treat each as a named failure:

1. TLDR restates the Technical summary almost sentence for sentence.
2. Impact restates the Technical summary a third time.
3. Business impact table rows restate numbers printed in the paragraph directly above.
4. Controls rows replay Timeline rows.
5. Timeline rows replay Attack path steps with the same IPs and timestamps.
6. Remediation prose, Remediation plan table and the regression specification render one fix three ways.
7. One figure is reprinted in four to six sections.
8. Reader-facing commentary inside a technical section ("The measured numbers in this report come from those artifacts", "The mechanism has three parts", "The vector keeps C:H on the full-read basis").
9. Internal metrics such as `PoE 4` in a client-facing header.
10. An unmeasured assertion inside an otherwise measured report ("which is a common default").
11. Severity justification parked outside the Severity section.
12. A seven or eight-line unbroken paragraph where a decision reader needs three lines and a list.
13. Asterisk bullets in one report and hyphen bullets in the rest of the set.
14. A population or boilerplate paragraph copied verbatim between two sibling reports.
15. A worst-case bullet naming an impact that no test reached.
16. Literal `C-level.` and `Technical.` labels in a client deliverable.

### Enforcement

The template checker enforces the two-summary split and number discipline:

Both tools ship inside this skill, so they resolve wherever the skill is installed:

```bash
SKILL_DIR="${SKILL_DIR:-$HOME/.config/opencode/skills/report-director}"
python3 "$SKILL_DIR/scripts/report_semantic_scan.py" --report "$REPORT"
python3 "$SKILL_DIR/scripts/base_template_check.py" --report "$REPORT"
```

From the AIYZEN repository root the same files are at `skills/report-director/scripts/`.

The scan is the language gate: it returns non-zero on any em dash, en dash, arrow, ellipsis character, section sign, decorative symbol, emoji or hedge word, and reports AI-tell phrases, meta talk, AI-work signals, duplicated sentences and sentences over 45 words. Run it first, then the template check.

The template check fails when the TLDR and Technical summary share too many word sequences, when a heading repeats, when both scoring modes appear, or when a CVSS score does not recompute. It warns when one figure appears in more than three sections, when literal `C-level.` or `Technical.` labels are present, and when a section body is only a restatement.

## BACKBONE ENFORCEMENT (a floor, never a ceiling)

Summary and Impact are the backbone of the base report. They are not one fixed paragraph count. Every base report keeps the order **C-level paragraph, technical paragraph, remainder** and states its verdict and numbers up front. Choose one Summary pattern and one Impact pattern, name the choice in `audit/report_gate.tsv`, and keep the invariants below. This is the minimum shape a report must clear. It does not limit how much more the director adds around it: depth, evidence, appendix tables, diagrams, chain analysis, remediation detail and new sections are all encouraged.

| Finding | Summary | Impact |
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
- no backbone paragraph over 6 sentences (body and appendix sections may run longer where the evidence and story need it);
- neutral voice, no emojis, em dashes, en dashes, arrows, ellipses, section signs or decorative symbols;
- no comprehensive, robust, leverage, seamless, holistic, crucial, utilize.

The pattern must fit the finding. If it does not, change the pattern, not the evidence.

## CHAIN IMPACT

When `chain-hunt` has a confirmed chain, the Impact section gets a second layer.

1. **Standalone impact first.** What each component finding proves on its own.
2. **Compound path.** The ordered nodes, the verified transition between them, and the additional capability the chain creates.
3. **Confirmed versus inferred.** Only the confirmed prefix raises the score. Inferred steps are named separately and never folded into the headline.
4. **One chain per section.** If the report contains two independent chains, use two subsections.

If the chain is not confirmed, do not add a compound impact section. State the inferred path as an explicitly labeled inference in the escalation section, clearly separated from and below the confirmed prefix.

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
# REPORT is the bundle's main file, for example 10_reports/03_tenant-idor-invoices_p2/tenant-idor-invoices_p2.md
python3 scripts/report_pack.py pack --report "$REPORT" --platform hackerone \
  --out "$OUT" --poc poc --evidence evidence --logs logs --screenshots screenshots
```

4. Lint before handoff:

```bash
python3 scripts/report_pack.py lint --report "$REPORT" --platform hackerone --package "$OUT"
```

The `--platform` flag only selects the lint profile and packaging fields. The base report itself stays platform-agnostic; the flag never makes the finding HackerOne-only or Bugcrowd-only.

## SCRIPT GATE

No script is required. The report steps must reproduce from the report alone, and every step carries its own commands, ids and expected output. A script is an optional convenience, added only when one already exists.

When a `poc_<ref>.py` is shipped:

- Minimal and quiet, exits non-zero when not vulnerable and zero when it is.
- Just enough output to prove the finding, inert markers only, and it cleans up after itself.
- Two passing runs in a row from a clean state, saved as `run1.log` and `run2.log`.
- No secrets or lab addresses in the code; host and credentials are arguments.
- Run instructions ride with it.

A missing script never fails the audit. A missing reproduction path does.

## STATE AND CLOSURE WIRING

- The finding's durable state is its `lead-file` at `30_evidence/audit/lead-<REF>.md`. Read it before drafting; the report must match its claim, evidence and verdicts.
- A surface or finding marked clean or killed must carry a `steering-gate` verdict (`CLOSURE CONFIRMED` plus a reopen condition, or `KEEP HUNTING`). A closure without that verdict is not packaged as done.

## TOTAL KILL AND FORMAL PROOF

Before the hostile gate, answer two questions in the report:

1. **Is this total kill?** If yes, show the confirmed path to control, data or money. If no, name the cap and the strongest missing edge.
2. **Are all chains and claims formally proven end to end?** If not, list each unproven edge and send it back to the tester skill.

A report whose headline depends on an inferred edge is not ready. A report whose total-kill answer is missing is not ready.

## HOSTILE GATE

Before handoff, run `hostile-gate-runner` with the report and package only.

```bash
python3 scripts/hostile_gate.py --report "$REPORT" --package "$OUT" \
  --json-out audit/hostile.json
```

The mechanical script checks package integrity, self-containment, required sections, request evidence, placeholders, banned characters and unresolved paths. The hostile skill then reproduces the report in a clean sandbox and attacks every claim.

- PASS: hand to the operator.
- PASS WITH NOTES: hand to the operator with the notes attached.
- FAIL: route each P0/P1 defect to its owner, fix, rebuild, and gate again from the top.

The report is not delivered before the hostile gate passes.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | Summary is one paragraph | rewrite in the C-level, technical, remainder order |
| B | Impact has no actor or number | return to evidence and quantify |
| B2 | Confirmed chain is not reflected in Impact | add the compound path section |
| C | Mechanism needs a precondition not stated | add the precondition and the floor |
| D | the report argues duplicates or scope | move that to the engine ledger, keep the report clean |
| D2 | Impact stops at the read | add what the attacker can do, reach, scale, what it unlocks, worst case |
| E | Reproduction references an external path | embed it in the package |
| F | Lint errors | fix and rerun; justify warnings in the handoff |
| G | A platform derivation was written without its template loaded | load the template, derive from the base, never let its cap shrink the base |
| H | Hostile gate not run | run `hostile-gate-runner`, then hand off only on PASS |
| I | Hostile gate returns FAIL | route defects to owners and re-gate |
| J | Total-kill answer missing | state YES with path, or NO with the cap |
| K | A chain is not proven end to end | list the defect, send to tester, loop back |
| L | The report steps cannot run alone | embed the commands, ids and expected output; a script is optional |
| M | A clean or killed surface has no steering verdict | run `steering-gate`, record `CLOSURE CONFIRMED` with a reopen condition |
| N | Report does not match the lead file | reconcile claim, evidence and verdicts before continuing |
| O | Voice fails: first-person singular (`I/my/mine/me`), hedge words, passive or defensive framing, AI tell phrases, AI-work signals (bold lead-ins, repeated `verbatim`, meta disclaimers, hedged intent inference, `harness` / `expected observation` labels), or Summary/Impact do not open with the most powerful sentence | rewrite the report per the VOICE AND LANGUAGE rule, then re-run `scripts/report_semantic_scan.py` and `scripts/hostile_gate.py` |
| P | Internal references or external dependency: `state/tests/...`, `01_recon/...`, `/home/...`, `evidence/...`, `F123`, `finding #123`, `PoE`, `binding`, `ARTEX`, `AIYZEN`, `hostile gate`, `ready_for_operator_review`, or any claim that needs another file to verify | rewrite as a triager-facing single document with everything embedded |

## OUTPUT AND BUNDLE LAYOUT

The full platform-agnostic base report is the deliverable. It lives in its own numbered bundle and is named after the vulnerability, not `report.md`.

```bash
python3 scripts/report_naming.py --title "Cross-tenant IDOR on invoices" --severity 2 --index 3
# folder = 03_cross-tenant-idor-invoices_p2
# main   = cross-tenant-idor-invoices_p2.md
# bugcrowd = bugcrowd_description_cross-tenant-idor-invoices_p2.md
```

```
10_reports/
  03_cross-tenant-idor-invoices_p2/
    cross-tenant-idor-invoices_p2.md          # FULL base report (source of truth)
    README.md                                 # platform fields, links, package inventory
    poc_<ref>.py                              # optional
    run1.log                                  # only with a script
    run2.log                                  # only with a script
    logs/
    evidence/
    screenshots/
    policy.txt
    SHA256SUMS.txt
    audit/report_gate.tsv                     # one row per gate: pass, fail, reason
    audit/hostile.json                        # hostile-gate-runner verdict and defects

    # derived platform submissions, only when that platform is targeted
    bugcrowd_description_cross-tenant-idor-invoices_p2.md
    hackerone_submission_cross-tenant-idor-invoices_p2.md
```

Rules:

- Reports root: always `<project>/10_reports`, directly under the project directory. Never `01_reports`, never a nested reports folder; the name is a contract other skills and the vault rely on.
- Folder: `<NN>_<slug>_p<sev>`, `NN` is the report index (`01`, `02`, ...), `slug` is the title in at most four words, `sev` is `p1` to `p5`.
- Main file: `<slug>_p<sev>.md`, the same slug and severity without `NN`.
- After every gate passes, `report-lifecycle` moves the bundle to `10_reports/ready_for_operator_review/<bundle>/`; `submitted/open`, `submitted/decided` and `parked` keep the same numbered folder inside them.
- Forbidden names in any bundle: `report.md`, `submission.md`, `SUBMISSION.md`, `description.md`.
- Validate before the hostile gate: `python3 scripts/report_naming.py --check <bundle>`.
- At closure run `python3 scripts/report_lifecycle.py promote --bundle <bundle>`; it refuses while any gate artifact is missing or failing.

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## REPORT AND GATE PIPELINE

One path from proof to delivery. Every skill in it names the next, so a finished draft never sits idle.

```text
evidence -> verification-gate -> triage-validation -> triage-audit -> report-director
  -> platform skill (hackerone-report | bugcrowd-report | redteam-report-template | zendesk-report)
  -> evidence-pack -> hostile-gate-runner -> sandbox-triager-mock-run -> hostile-gate-judge
  -> report-lifecycle -> ready_for_operator_review -> operator files
  -> submitted/open -> operator decision -> submitted/decided
```

| Stage | Owner | Produces |
| proof | `verification-gate` | a claim that survives falsification |
| validity | `triage-validation` | in scope, not a duplicate, worth a report |
| readiness | `triage-audit` | the ranked ready set |
| authoring | `report-director` | the base report, no length limit |
| platform | the platform skill | fields, caps, severity model |
| package | `evidence-pack`, `evidence-hygiene` | a self-contained, redacted zip |
| run | `hostile-gate-runner` | the gate sequenced end to end |
| execute | `sandbox-triager-mock-run` | a clean-room run, twice, plus the control |
| judge | `hostile-gate-judge` | the two verdicts |
| promote | `report-lifecycle` | the bundle in `ready_for_operator_review`, then `submitted/open`, then `submitted/decided` |
| stop | operator | filing |

Hub linkage: each stage writes a node, not a paragraph. The report is a **leaf** that links the findings it covers (`[[Work Hub]] -> Target -> Report`), the package is an evidence node, and the verdict is recorded against the report. `obsidian-memory` owns the nodes; a report with no finding link is a graph gap.

Planner linkage: every skill here writes its artifact under `state/` and names `next_skill`, so `plan_next.py` can dispatch the next stage without reading prose.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| findings | the validated set and their evidence | what is reportable |
| engine state | `state/reports/`, triage verdicts | what is ready |
| vault | `Reports/`, `Evidence/`, `Root Causes/` | the narrative and the leaf links |
| platform rules | scope, severity model, caps, exclusions | the format |
| gate | the hostile verdict is produced **after** this stage, not read here | delivery is gated downstream |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Author the platform-agnostic BASE report from validated findings.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the proof is incomplete | `verification-gate` |
| duplicate or scope doubt | `triage-validation`, `triage-audit` |
| the platform already holds a matching submission | `triage-audit` Stage 2b plus `report-lifecycle/references/bugcrowd-hacker-api.md` (`export --details`, `list --json`) |
| before delivery | `hostile-gate-runner`, `hostile-gate-judge` |
| platform field trimming | `bugcrowd-report` or `hackerone-report` |
| the operator must file | stop at READY_FOR_OPERATOR_REVIEW |
| platform fields and caps | `hackerone-report`, `bugcrowd-report` |
| the package needs custody and a zip | `evidence-pack` |
| before delivery, run the gate | `hostile-gate-runner` |
| the report should be a node in the vault | `obsidian-memory` |
## AGGRESSION HOOK

The report is not a summary of effort. It is the strongest true claim the evidence supports, with the counter-control that makes it undeniable. Cut anything that does not make the finding bigger or more certain.

**Planner output:** `state/report/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.


## TOTAL-KILL DOCTRINE (hard, standard)

**Report gate:** refuse a base report while any finding is non-terminal (`end_state` not in proven_p1/closed_negative/hard_gate). Only Critical/High with a proven kill path are authored.


Escalation never stops at Medium or Low. Every finding is pushed until it reaches **Critical/P1** (a total kill) or it is closed negative after **two different-premise loops** plus a named hard gate. Medium/Low are unfinished work, not deliverables. The operator reports Critical and High only; the engine must keep the loop alive until each finding is either total-killed or provably dead.

- Quality over quantity: one proven Critical beats ten Mediums. A finding that cannot escalate is a lead, not a deliverable.
- Checkpoint each attempt: premise changed -> result -> next best escalation.
- A finding without a `total_kill: true` flag in `state/findings.jsonl` stays on top of `Brain/TOP.md` and `category_loop next`.
- A close needs: two independent premises falsified, a named gate, and a recorded negative.

## HANDOFF
Hand the package to the operator with: title, targeted platform (if any), CVSS or P-level, one-line claim, evidence level, duplicate statement, lint result, hostile verdict, and the exact files in the package. The operator decides submission timing and visibility.

## RELATED
- `hackerone_report_template` (`hackerone-report`): derives the HackerOne submission from the base
- `bugcrowd_report_template` (`bugcrowd-report`): derives the Bugcrowd description (24,500 cap) from the base
- `redteam-report-template`: client-facing adaptation of the same base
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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
