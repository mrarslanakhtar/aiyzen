---
name: zendesk-report
description: "Write a Zendesk identity-trust report in the advisory format proven on Handi Quilter, WAA and Gartenhaus. Enforces pre-existing data, the C-level to technical to consequence backbone, a findings table, the attack chain, a CVSS 10.0 justification with TOTP lockout, evidence tables and a reward band. Use after zendesk-hunt has confirmed a finding."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: report
---

# zendesk-report: the advisory format for identity-trust findings

## MISSION

Turn a confirmed Zendesk identity-trust finding into a decision-maker grade advisory. The report is built on one claim: an unverified identity was trusted, real pre-existing data was exposed, and the impact is proven end to end.

This skill owns the report, not the testing. Testing is `zendesk-hunt`.

The output is a complete advisory plus its evidence package.

## WHEN TO USE

- `zendesk-hunt` confirmed identity carry and exposed pre-existing tickets.
- The finding has a real ticket count, real data classes and, where possible, a lockout.
- Before filing.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## DEMONSTRATE, DO NOT HEDGE

Write "done" and "demonstrated", not "can" and "could". But the word is not the proof. Actually do the thing before you write it, then write it.

- Do not dress an assumption in past tense. If you write "read", a real request or response must exist. If you write "downloaded", the file must be on disk. If you write "bypassed", the session must be authenticated. If you write "locked out", the factor must be enrolled and the next login must fail.
- Run the action, capture the output, then write done. Request the endpoint and read the body. Open the ticket and read the thread. Download the attachment and check the size. Enrol the authenticator and fail the next login. Claim the identity and list the tickets.
- If the action was not run, label the claim inferred and keep it out of the headline. Never upgrade an assumption by changing its tense.
- Total kill means every link in the chain was executed end to end, with real output on disk, not a past-tense sentence.

## IRON RULES

1. **Pre-existing data only.** A ticket the registrant created and read back is a mechanism, not a finding.
2. **One root cause, one report.** Alternate paths are sections, not separate reports.
3. **Numbers in the first two sentences.** Ticket count, attachment count, identity count.
4. **No overclaim.** If there is no lockout, do not write 10.0. If there is no admin, say customer scope.
5. **Summary and Impact are the backbone.** C-level, technical, then a navigable remainder.
6. **Every claim has evidence.** A request, a response, a screenshot, or a downloaded file.
7. **No rejection excuse (self-killers).** No duplicate or scope pre-emption, no hedge, no "what is not claimed", no apology, no self-deprecation, no comparison to other findings, no dating metadata. The negative checks stay in the engine.
8. **Amplify Impact.** The Impact section adds what the attacker can do, the missing control, reach, scale, what it unlocks, the worst case. Every line makes the finding bigger; a caveat is a self-killer.

## DEPTH CONTRACT

### Stage 1: gather

- Pull the confirmed finding from `zendesk-hunt`: identity carry, pre-existing tickets, attachment counts, lockout result.
- Load the evidence tree: screenshots, attachments, ticket text.

### Stage 2: structure

- Build the findings table F-01 to F-0n.
- Build the attack chain phases A to F with an evidence column.
- Build the identity table with My requests and CC'd counts.

### Stage 3: write the backbone

- Write Summary and Impact first, in the fixed order.
- Add the at a glance metrics table and the consequence stack.

### Stage 4: prove

- Write the CVSS section and the TOTP lockout section.
- Add the root cause and remediation.

### Stage 5: package

- Produce md, docx and pdf.
- Reference evidence folders.
- Hand to `hostile-gate-runner`.

## THE BACKBONE

Summary and Impact are the two sections that decide the outcome. Both keep the same order.

1. A C-level paragraph, 2 to 4 lines: who loses what, and the worst case.
2. A technical paragraph: the missing control, where it fails, what executed, one or two numbers.
3. A remainder that makes the chain navigable: bullets, numbers or a table from root cause to consequence.

No emojis, no em dashes, no decorative symbols. Humanized wording: use **we/our** for executed work (never `I/my/mine/me/myself`), active voice, neutral and confident, no hedge words (could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically), no AI tell phrases. FIRST SENTENCE of Summary and Impact = the single most powerful sentence. The report is a triager-facing single document: embed every exact request, response, control and number; never reference internal files, internal state, other findings, task/campaign ids or internal process words; no dependency on any external file, attachment or link. Verdict in the first two sentences. At least one number.

## REPORT STRUCTURE

Use this advisory skeleton. It is the format that paid on Handi Quilter, WAA and Gartenhaus.

1. **Cover.** Reference, target, identity provider, support platform, classification, date, CVSS, VRT, reward.
2. **Decision table.** Leadership decision and requested action.
3. **Executive summary.** C-level, technical, the chain in plain terms, at a glance metrics, why the trust boundary is the problem.
4. **Scope.** In scope, method, out of scope.
5. **Findings overview.** Table of F-01 to F-0n with CVSS, severity and role. Combined chain vector.
6. **Attack chain.** Table of phases A to F with an evidence column.
7. **Steps to reproduce.** Numbered steps, with exact URLs and endpoints.
8. **Evidence.** Identities table with My requests and CC'd counts, data classes, real subjects, sensitive attachments, screenshot index.
9. **Impact.** C-level, technical, consequence stack, quantified exposure, who is exposed.
10. **CVSS 10.0 justification.** Each metric explained.
11. **TOTP lockout.** The confirmed 2FA flow and the permanence test.
12. **Root cause.**
13. **Remediation.**
14. **Reward expectation.** Band and rationale.
15. **Filing.** Operator only.

## THE FINDINGS TABLE

```text
#	Finding	CVSS	Severity	Role
F-01	Unverified signup entry	7.5	High	ENTRY POINT
F-02	SSO identity carry	7.5	High	CHAIN
F-03	Pre-existing tickets exposed	8.1	High	PRIMARY EXPOSURE
F-04	Sister domain trusted	7.5	High	WIDENING
F-05	Second factor lockout	9.3	Critical	PRIMARY CHAIN
```

## EVIDENCE DISCIPLINE

- **Pre-existing data only.** A ticket the registrant created and read back proves the mechanism, not the finding. Show history that existed before signup.
- **Counts.** Give the ticket and attachment counts per identity. Thirty plus is stronger than one.
- **Data classes.** Names, addresses, invoices, CVs, logistics, photos, forwarded mail.
- **Attachments.** Prove download with the session, and name one large file and its size.
- **Sister company.** A related brand address that returns its own tickets widens the boundary.
- **Screenshots.** Real captures, separated from attachments, referenced by folder.

### Write the impact like the attacker uses it

Not "user IDs can be changed." Write "anyone with an account can download every customer's invoice in 10 minutes."

One clear attack story, short, with the proof that it works inside scope. Triage does not fix bugs, it fixes risks it can picture. Payers pay risk advisors, not mere hackers, so write as both: the hacker who proved it and the risk advisor who names the loss.

## CVSS 10.0 CONDITIONS

Claim 10.0 only when all of these are shown.

- `AV:N`, `AC:L`, `PR:N`, `UI:N`.
- `S:C`, the identity service changes the support portal and a sister brand.
- `C:H`, tickets and attachments readable.
- `I:H`, the claimed identity can act on tickets.
- `A:H`, the real holder is locked out by a second factor.

Vector: `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H` with the lockout factors up to 10.0. VRT P1.

If there is no lockout, keep the availability impact honest and consider 8.1 High, VRT P2.

## TOTP IS ALWAYS CHECKED

Zendesk MFA sits at `<support-host>/auth/v3/mfa/manage?locale=<lang>`, then `/auth/v3/mfa/setup`. It works even when the customer login is federated. Do not assume it is unavailable. Enrol an authenticator, log out, and show the challenge and the lockout.

## REWARD FRAMING

- Band for P1 data exposure plus lockout: EUR 5,000 to 7,000.
- Anchor with volume, data classes, sister company and the lockout.
- Walk away at 3,500. Floor 2,500.
- State the number once, in the reward section, neutrally.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | only self-created tickets | send back to `zendesk-hunt` for pre-existing history |
| B | no lockout tested | check `/auth/v3/mfa/manage` before claiming 10.0 |
| C | agent panel not tested | record customer versus agent scope honestly |
| D | summary has no number | add the ticket and attachment counts |
| E | impact is generic | rewrite as root cause to consequence |
| F | draft complete | hand to `hostile-gate-runner` |

## OUTPUT

```text
reports/<target>-SEC-<year>-<id>.md
reports/<target>-SEC-<year>-<id>.docx
reports/<target>-SEC-<year>-<id>.pdf
evidence/screenshots/
evidence/attachments/
evidence/tickets/
```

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

**This skill owns:** Write a Zendesk identity-trust report in the advisory format proven on Handi Quilter, WAA and Gartenhaus.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the proof is incomplete | `verification-gate` |
| duplicate or scope doubt | `triage-validation`, `triage-audit` |
| before delivery | `hostile-gate-runner`, `hostile-gate-judge` |
| platform field trimming | `bugcrowd-report` or `hackerone-report` |
| the operator must file | stop at READY_FOR_OPERATOR_REVIEW |
| the base report | `report-director` |
| the advisory must survive the hostile gate | `hostile-gate-runner` |
## AGGRESSION HOOK

The report is not a summary of effort. It is the strongest true claim the evidence supports, with the counter-control that makes it undeniable. Cut anything that does not make the finding bigger or more certain.

**Planner output:** `state/report/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF

- Testing gaps -> `zendesk-hunt`.
- Evidence packaging -> `evidence-pack`.
- Final hostile read -> `hostile-gate-runner`.
- Platform fields -> `hackerone-report` or `bugcrowd-report`.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit, send or publish. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-lifecycle` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
