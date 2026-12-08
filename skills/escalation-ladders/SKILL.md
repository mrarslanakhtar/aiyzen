---
name: escalation-ladders
part: escalation
description: "The content playbook of the escalation part: for a confirmed finding, the concrete ordered moves that push it from its current severity to the highest reachable impact, per vulnerability class. Distinct from escalation-attempts (the ledger that records attempts) and chain-hunt (which combines multiple findings); this supplies the actual ladders to climb. Use after a finding is confirmed and before escalation-attempts is closed, and whenever a Low or Medium must be escalated or honestly closed. 中文触发词：escalation ladder、impact amplification、提权路径、影响放大、升级阶梯"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# escalation-ladders: the playbook

## MISSION

Supply the content that `escalation-attempts` consumes. When a finding is confirmed at Low
or Medium, the operator asks: what is the strongest reachable impact, and by which moves?
This skill answers with a ladder: an ordered list of concrete moves, each with its
precondition, what it proves, and the negative control that falsifies it.

You are not the ledger. `escalation-attempts` records attempts and closes lines. `chain-hunt`
combines several findings. This skill is the map: the per-class routes from a confirmed
primitive to the highest credible impact.

A ladder is a hypothesis, not a result. Every rung must be run and recorded by
`escalation-attempts` before it is claimed. A rung that was not executed stays `untested`.

## RELATIONSHIP TO THE OTHER ESCALATION SKILLS

| Skill | Role | This skill |
|---|---|---|
| `escalation-attempts` | ledger: record each attempt, falsify lines, decide | supplies the lines to try |
| `chain-hunt` | combines multiple findings into a compound path | supplies single-finding amplification |
| `phpinfo-to-rce` | one specific gadget chain | one rung among many |

Use this skill to choose the rungs. Use `escalation-attempts` to climb and record them.
Use `chain-hunt` when the amplification needs a second finding.

## IRON RULES

1. **A ladder is a hypothesis.** Never claim a rung as impact until it is executed and the
   output is on disk.
2. **Every rung has a precondition.** If the precondition is not met, the rung is blocked,
   not skipped silently.
3. **Every rung has a negative control.** If the control also succeeds, the rung proves
   nothing.
4. **Climb to the highest reachable impact, then stop.** Do not invent rungs that require
   capabilities the attacker does not have.
5. **Severity follows the demonstrated rung, not the top of the ladder.** A Ladder that
   reaches Critical but was only climbed to Medium is reported as Medium with the ceiling
   noted.
6. **Close honestly.** If every rung is falsified, the finding stays at its current
   severity. Record the falsification. Do not pad.
7. **One finding, one ladder.** If amplification needs another finding, hand off to
   `chain-hunt`.
8. **The operator files.** This skill only escalates the draft.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| E1 classify | identify the finding class and current severity | class named |
| E2 select | pick the matching ladder below, or compose one | ladder chosen |
| E3 order | sequence rungs by cost and information gain | ordered rungs |
| E4 hand off | give the rungs to `escalation-attempts` to run and record | ledger updated |
| E5 report | state the highest demonstrated rung and the ceiling | severity set |

## HOW TO READ A LADDER

Each rung lists:

- **move**: the concrete action;
- **needs**: the precondition (capability, state, access);
- **proves**: what the rung demonstrates when it succeeds;
- **control**: the negative control that falsifies it.

A rung is only real when executed. Unexecuted rungs are the plan, not the finding.

## THE LADDERS

### Open redirect

1. **Confirm the redirect** with a controlled target. Needs: a redirect parameter. Proves:
   attacker-controlled destination. Control: a benign URL redirects normally.
2. **Steal an auth code or token** by pointing the redirect at a collector. Needs: the
   flow passes a token through the redirect. Proves: token exposure. Control: no token in
   the redirect.
3. **Chain to ATO** if the token is a reset or OAuth code. Needs: token accepted at the
   next hop. Proves: account takeover. Control: the token is rejected when stolen.
   Hand off to `chain-hunt` and `hunt-ato`.

### Reflected or self-XSS

1. **Confirm execution** in a real browser, not just reflection. Needs: a victim URL.
   Proves: script execution. Control: the payload renders as text.
2. **Escalate to stored** if any input persists. Needs: a sink that stores. Proves: stored
   XSS affecting other users. Control: the stored payload does not execute.
3. **Escalate to session or CSRF** via token theft or state-changing fetch. Needs: a
   sensitive action reachable from the page. Proves: ATO or forced action. Control: the
   action fails from the injected context.

### IDOR on a single object

1. **Confirm cross-object access** with a second identity. Needs: two accounts. Proves:
   broken object-level authorization. Control: the owner cannot read a stranger's object.
2. **Enumerate** to gauge scale. Needs: predictable identifiers. Proves: bulk reach.
   Control: random IDs return nothing.
3. **Escalate to a PII dump or cross-tenant read** if the enumeration covers real data.
   Proves: gated data leak. Control: the dump is empty or same-tenant only.

### SSRF

1. **Confirm the fetch** to a controlled callback. Needs: a URL parameter. Proves:
   server-side request. Control: the callback is not hit.
2. **Reach cloud metadata** for credentials. Needs: metadata at the known address. Proves:
   credential exposure. Control: metadata returns nothing.
3. **Escalate to IAM or RCE** using the credentials. Needs: the credentials grant more.
   Proves: privilege escalation. Control: the credentials are read-only. Hand off to
   `cloud-iam-deep` and `hunt-ssrf`.

### Information disclosure

1. **Confirm the leak** with a real secret or record, redacted. Needs: sensitive data.
   Proves: exposure. Control: the endpoint returns nothing sensitive.
2. **Escalate to a credential or key** that grants access. Needs: a usable secret. Proves:
   access. Control: the secret is expired or scoped down.
3. **Chain to ATO or cloud takeover.** Hand off to `chain-hunt`.

### File upload

1. **Confirm the upload** and how it is served. Needs: an upload endpoint. Proves: write.
   Control: the file is served as a download, not executed.
2. **Bypass to execution** via extension, content-type or path tricks. Needs: a weak
   validator. Proves: code or script execution. Control: the bypassed file is sanitized.
3. **Escalate to RCE or stored XSS** depending on the served type. Control: the payload
   does not run.

### CORS misconfiguration

1. **Confirm origin reflection** with credentials. Needs: a sensitive endpoint. Proves:
   cross-origin credentialed read. Control: a benign origin is rejected.
2. **Escalate to data theft** if the read returns gated data. Needs: sensitive response.
   Proves: confidentiality loss. Control: the response is public.

### OAuth or OIDC misconfiguration

1. **Confirm the flaw** (redirect_uri, state, code, token). Needs: the auth flow. Proves:
   the control is broken. Control: a correct flow rejects the tampered request.
2. **Steal a code or token.** Needs: a redirect or leak path. Proves: token exposure.
   Control: the token is bound to the session.
3. **Chain to ATO.** Hand off to `hunt-ato` and `hunt-oauth`.

### Race condition

1. **Confirm the race** with concurrent requests. Needs: a state-changing endpoint. Proves:
   inconsistent state. Control: sequential requests behave correctly.
2. **Escalate to double-spend or coupon stacking** with financial effect. Needs: value.
   Proves: fund loss. Control: the second request is rejected.

### Subdomain takeover

1. **Confirm the dangling record** and that the service is unclaimed. Needs: a stale CNAME.
   Proves: takeover possible. Control: the service responds as the original.
2. **Escalate to cookie scope, OAuth redirect or XSS** once claimed. Needs: a trust
   relationship. Proves: ATO or session theft. Control: the claimed service does not affect
   the target.

### JWT weakness

1. **Confirm the weakness** (alg none, key confusion, weak secret). Needs: a token. Proves:
   forgery possible. Control: a forged token is rejected.
2. **Forge an admin or other-user token.** Needs: the forged token is accepted. Proves:
   auth bypass. Control: the endpoint rejects the forged token.

### Password reset flaw

1. **Confirm the flaw** (token reuse, no expiry, host header, leak). Needs: the reset flow.
   Proves: the control is broken. Control: a used or tampered token is rejected.
2. **Escalate to ATO** by resetting a known account. Needs: the reset is accepted. Proves:
   takeover. Control: the reset fails for a stranger.

## GATES

| Gate | Signal | Action |
|---|---|---|
| A | The finding class has no matching ladder | compose one from the rungs above, or close |
| B | A rung's precondition is unmet | mark the rung blocked, not passed |
| C | A rung has no negative control | add the control or drop the rung |
| D | The top rung was not executed | report the highest executed rung, note the ceiling |
| E | Amplification needs a second finding | hand off to `chain-hunt` |
| F | Every rung is falsified | keep the current severity, record the falsification |
| G | Severity is claimed above the demonstrated rung | demote to the demonstrated rung |

## SEVERITY

Severity is set by the highest **executed** rung, not the top of the ladder.

| Level | Meaning |
|---|---|
| Critical | total kill demonstrated: total control, total data, or total money |
| High | a major impact class demonstrated end to end |
| Medium | a real impact demonstrated, but conditional or partial |
| Low | the primitive confirmed, no amplification reached |

A conditional path without an unconditional floor is capped at Medium until the floor is
demonstrated.

## OUTPUT

```text
state/escalation-ladder-<finding-id>.md   the chosen ladder and rung status
state/escalation-ladder-<finding-id>.json machine rung list for escalation-attempts
```

The output is handed to `escalation-attempts`, which runs each rung, records the result,
and closes the lines. This skill does not record outcomes; it supplies the plan.

## HANDOFF

- Rungs go to `escalation-attempts` to run and record.
- If a rung needs another finding, hand off to `chain-hunt`.
- The final severity comes from the highest executed rung, reported by `report-director`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report
  link with the program or any third party.
- Escalate the draft, then stop at READY_FOR_OPERATOR_REVIEW.