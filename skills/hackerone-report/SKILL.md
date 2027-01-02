---
name: hackerone-report
part: report
description: "Write, rewrite, audit and package HackerOne reports to a neutral, decision-maker grade standard. Strength-forward: the report argues only our strongest points and hands the triager no caveat. Enforces the C-level, technical, remainder Summary and Impact backbone, Impact amplification in the space where caveats used to sit (what the attacker can do, missing control, reach, scale, what it unlocks, worst case), humanized prose with no emojis or em dashes, evidence and reproduction discipline, title and severity rules, no self-killers (no duplicate/scope pre-emption, no what-is-not-claimed, no hedge), and a self-contained package. Use for any HackerOne submission, report rewrite, severity justification, or pre-submission audit."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# HackerOne Report Standard

> **Base reports are detected automatically.** `scripts/check_report.py` reads the shape first. A report that starts with `## TLDR` and `## Technical summary` is a report-director base and is checked against the 20-section contract, with no VRT, target/expected/actual or steps requirement. Anything else is treated as a derived submission and checked against this platform's format. Use `--kind base` or `--kind submission` to force it.

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

**Input is the report-director base**, authored from `report-director/templates/private-engagement-base.md`. This skill derives its submission from that base and never re-authors it: no new claim, no softened control, no inflated impact. If a fact is missing, fix the base and re-derive.

## MISSION
Produce one report that a busy triager can validate in one pass and a business decision maker can fund without asking a second question. One root cause per report. A neutral voice. A Summary and Impact section strong enough to carry the submission on their own.

## REPORT PHILOSOPHY
1. **The report is the argument.** The title states the claim, the Summary proves it is worth reading, and the Impact proves it is worth paying for.
2. **Neutral, not aggressive and not defensive.** State what happens, where, and what it costs. Do not argue with an imagined reviewer, do not apologize, and do not oversell.
3. **Decision makers read two sections.** Summary and Impact must stand alone for a C-level reader while remaining technically exact for an engineer.
4. **Every claim is anchored.** A request, a response, a file, or a labeled inference. No unlabelled certainty.
5. **The package is the proof.** A triager who never opens the zip must still be convinced; a triager who opens it must be able to run it.
6. **One root cause, one report.** Two fixes means two reports and a cross-reference.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

## IRON RULES
1. One root cause per report. Split mechanisms that need separate fixes.
2. Title: root cause first, affected surface second, impact third, worst case last, 150 characters or fewer.
3. The first 200 words carry the verdict. Summary starts with the consequence, not the background.
4. Summary and Impact keep the order C-level, technical, remainder, with the pattern chosen from the table below. No wall of text.
5. Humanized voice and language (hard): use **we/our** for executed work, never `I/my/mine/me/myself`; direct wording, active voice; neutral and confident (no offensive framing, no defensive justification, no apology, no marketing language); **no hedge words** (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically); no AI tell phrases and no AI-work signals (no bold lead-in paragraph openers, no repeated `verbatim`, no meta disclaimers, no hedged intent inference, no `harness` or `expected observation` labels). No emojis, no em dashes, no arrows, no section signs, no decorative symbols. **Start Summary and Impact with the single most powerful sentence.**
6. Triager-facing single document: one self-contained document with everything embedded - no internal file/state/other-finding references, no dependency on any external file or attachment.
7. Every claim carries an evidence level and an artifact.
8. Impact is actor-specific and numeric: who loses what, how much, how often, under which precondition.
9. Reproduction runs from the package alone, with a negative control and expected output.
10. Severity states the demonstrated vector and the unconditional floor when impact is conditional.
11. The duplicate and out-of-scope checks happen inside the engine, not in the report. Do not name a sibling or argue scope in the prose; it invites a rejection.
12. Claim only what is proven. Keep "what is not claimed", latent or lab-only caveats and self-doubt out of the report body.
13. Stop at ready for operator review. Filing belongs to the operator.

## NO REJECTION EXCUSE (self-killers)

Nothing in the report should give a triager or program a reason to reject, downgrade or merge. The report states the finding; the negative checks happen inside the engine. Keep these out of the prose:

- **Duplicate pre-emption.** Do not name the nearest sibling or write "this is not a duplicate of X". Comparing in the report hands the triager a duplicate to cite.
- **Out-of-scope pre-emption.** Do not write "this is in scope because...". It reads as doubt. State the asset and move on.
- **What is not claimed.** Do not list what the bug is not (latent, lab-only, unreachable, theoretical). Every "not" is a hook for a rejection. Claim only what is proven.
- **Hedging.** No might, could, possibly, probably, seems, appears, perhaps, maybe, likely, "I think". Write the demonstrated fact.
- **Apology and defence.** No unfortunately, sorry, "I could not", "this may not be a bug", please. State it, do not plead.
- **Self-deprecation.** No minor, "low impact", only, just, "not severe" in the body. Impact argues the real cost.
- **Comparison.** No "similar to", unlike, "different from", "the same as but". It invites a merge.
- **N/A pre-emption.** Do not argue "this is not N/A". Show the impact.
- **Severity doubt.** No "this is only a Medium" or "might be low". State the vector and the floor.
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
| 0 Claim contract | One sentence: because X is missing at Y, actor Z can cause W. Scope and policy check. | One root cause, one sentence |
| 1 Evidence plan | Claim, subclaim, evidence, procedure table with a level per row | Every claim anchored or labeled |
| 2 Draft | Summary and Impact first, then mechanics | Backbone passes the shape gate |
| 3 Falsify | Defender, cold-reader and duplicate passes | Surviving objections recorded |
| 4 Package | Self-contained PoC, hashes, clean-sandbox run | Package reproduces alone |
| 5 Lint | `scripts/check_report.py` | No errors, warnings justified |

Choose the tier:
- **Quick:** Low or Medium severity, clear mechanism, no contested precondition.
- **Full:** High or Critical, conditional impact, latent precondition, multi-component chain, or duplicate risk.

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
The Summary and Impact must answer five questions without requiring another section:
1. What exactly is broken?
2. Who can reach it, with what prerequisite?
3. What does the attacker gain, measured in data, money, control, or trust?
4. How often and how far can it scale?
5. What is the cost of leaving it unfixed?

If a decision maker needs the reproduction section to answer question 3, the Impact section is not finished.

## VOICE
Engineer to engineer, neutral and confident throughout. Short sentences. Active voice (name the actor and the object). Concrete nouns and numbers. Use **we/our** for executed work ("We ran", "We observed"), never `I/my/mine/me/myself`. No hedge words (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically). No offensive framing, no defensive justification, no apology, no marketing language, no AI tell phrases. One idea per paragraph. Vary sentence length. **The first sentence of the Summary and of the Impact section is the single most powerful sentence**: the worst concrete consequence or what the attacker walks away with, first. No rhetorical questions, no exclamation marks, no "imagine", no "in today's landscape".

The report is a triager-facing single document: embed every request, response, status line, body excerpt, control and number. Never reference internal files, internal state, other findings, task/campaign ids, internal tools or internal process words, and never depend on an external file, attachment or link.

Build an anchor lexicon: four to eight nouns specific to this finding (a token type, a batch job, a tenant id, a header, a table). Use them naturally so the report cannot be confused with a sibling.

## EVIDENCE CONTRACT
| Level | Meaning |
|---|---|
| 0 | Theoretical |
| 1 | Source-supported |
| 2 | Environment-confirmed |
| 3 | Controlled reproduction |
| 4 | End-to-end demonstrated |
| 5 | Independently cross-checked |

Every claim carries a level. Reproduction includes pinned version or commit, deterministic inputs, expected output with markers, a negative control, and a clean-sandbox run from the package. Detail: `references/evidence-and-repro.md`.

## REPRODUCTION
Number every step. Each step states the action, the expected observation, and a `Proves:` line. The steps must not reference `evidence/`, `logs/`, `poc/`, or `screenshots/`; they embed or create what they need. Everything else may reference artifacts.

## TITLE
Two patterns:
- Root cause in surface: impact, worst case.
- Surface fails to X, letting actor impact.

No severity adjectives, no could or may, no internal ids, no CVE numbers. Detail: `references/title-and-severity.md`.

## SEVERITY
Use CVSS 3.1 and justify each metric in one line. Give the vector, the score, the unconditional floor if the main path depends on an assumption, the program tier in the program's own wording, and a sensitivity table: assumption, score if true, score if false. Do not inflate to reach a tier.

## FALSIFICATION AND DUPLICATE
Run three passes:
1. **Defender:** hidden authorization, upstream validation, compensating control, impossible state, deployment difference, policy exclusion.
2. **Cold reader:** in scope, evidenced, overstated, coherent, triageable. Name the weakest sentence and fix it.
3. **Duplicate (internal):** compare root cause, vulnerable transition, prerequisites, asset, and fix against the nearest sibling. Record the verdict in the engine ledger; do not put the comparison in the report.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | Summary is one paragraph or generic | rewrite in the C-level, technical, remainder order before drafting anything else |
| B | Impact has no numbers or actors | return to evidence and quantify, do not soften language |
| C | A claim has no artifact | label it inferred or remove it |
| D | Reproduction needs an external path | embed it in the package |
| E | Severity assumes an unstated precondition | add the floor and the sensitivity table |
| F | the report argues duplicates or scope | move that argument to the engine ledger, keep the report clean |
| G | Lint fails | fix the error; justify every warning in the handoff |
| H | the HOSTILE PRE-FILING QUESTIONNAIRE (`triage-validation`, 12 questions) is not answered with evidence | answer all 12 in the audit notes, fix every "no", then re-check before drafting |

## OUTPUT

Every finding ships one numbered bundle under the fixed root `<project>/10_reports`, directly under the project directory (never `01_reports`, never nested), and never a file called `REPORT.md` or `submission.md`: `10_reports/<NN>_<slug>_p<sev>/` with the base at `<slug>_p<sev>.md` and the HackerOne body at `hackerone_submission_<slug>_p<sev>.md`. The slug is the title with filler words removed, at most four words. Generate names with `scripts/report_naming.py`.

```
<slug>_p<sev>.md
README.md
poc/
logs/
evidence/
screenshots/
SHA256SUMS.txt
```
Plus `references/` detail files and `templates/` used to produce the report.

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
| platform rules | scope, severity model, caps, exclusions | the format |
| gate output | `hostile-gate-runner` verdict | whether it may be delivered |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

After the hostile gate passes, the bundle is promoted and recorded by `report-lifecycle`; this skill only derives the platform file.

**This skill owns:** Write, rewrite, audit and package HackerOne reports to a neutral, decision-maker grade standard.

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
The report is ready when the claim fits one sentence, the Summary and Impact pass the shape gates, every claim has a level and an artifact, the package reproduces in a clean sandbox, severity has a vector and a floor, the duplicate and scope checks are recorded in the engine (not argued in the report), and the linter passes. Then it goes to the operator. Filing and external communication remain with the operator.

## REFERENCES
- `references/spine.md`
- `references/summary-impact.md`
- `references/title-and-severity.md`
- `references/evidence-and-repro.md`
- `references/voice-and-ai-triage.md`
- `references/duplicate-and-falsify.md`
- `references/h1-fields.md`
- `references/frameworks.md`
- `references/modules/{web2,web3,mobile,llm-ai,cloud-infra,crypto-protocol}.md`
- `templates/full-report.md`
- `templates/quick-report.md`
- `templates/metadata-block.md`
- `examples/worked-critical.md`
- `scripts/check_report.py`
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## PLATFORM BOUNDARY

This skill and `bugcrowd-report` share the same spine (C-level, technical, remainder Summary and Impact) and the same evidence bar. They differ in the only places that matter:

| | HackerOne (this skill) | Bugcrowd |
| Severity model | P1 to P5 with VRT class | CVSS 3.1 plus program bands |
| Hard cap | description 24,500 characters, trimmed by `bugcrowd_report_template` | no field cap of that kind |
| Priority field | VRT selection is mandatory | CVSS vector and justification |
| Reward ask | optional bounty request section | not part of the submission |

Write the base report once with `report-director`, then derive. Do not maintain two divergent bodies.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
