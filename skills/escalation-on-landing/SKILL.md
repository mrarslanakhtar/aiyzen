---
name: escalation-on-landing
description: "The single source for escalation. A finding is not a conclusion: every confirmed Medium/Low triggers an immediate recursive loop that mutates one premise per attempt until P1/Critical is proven, the line is closed-negative after two different-premise loops with recorded bounds, or a named hard gate is hit. Carries the capability lattice, the 30-class escalation matrix (SSRF, file-write, SQLi, NoSQLi, SSTI, XXE, deserialization, LFI, IDOR/BOLA, BFLA, mass assignment, auth/session/JWT, assertion replay, MFA, CSRF, CORS, race, cache, smuggling, prototype pollution, upload, business logic/money, open redirect, host/CRLF/email injection, GraphQL/gRPC/WebSocket, cloud/IAM, takeover, disclosure, XSS/DOM, CSV, LLM/MCP, mobile, container, anti-automation), the ledger contract, payout model, decision clock, and the anti-inflation rules. Load on every confirmed Medium/Low, before any report and before opening a new lead. Supersedes escalation-ladders."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
part: escalation
supersedes: escalation-ladders
---

# escalation-on-landing: a finding is not the end of a line

## Kill-shot mandate — think, execute, prove, demonstrate

Push every mission toward a terminal kill-shot: **mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact**. Do not stop on a route 404 or a single negative probe. Think adversarially about the primitive already on disk, rank hypotheses by expected impact, mutate one premise at a time (actor, carrier, identifier form, method, parameter, state), and execute the actual discriminating test. Prove every claim with a recorded request and response, and demonstrate the whole path from the unprivileged start to the terminal asset. An inferred escalation is a lead, never the deliverable; stop only on a proven kill-shot or a named hard gate with a reopen condition. The engagement scope and authorization rules always win.


**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## MISSION

Convert every confirmed Medium/Low into either the strongest reachable impact with evidence, or an honest bounded ceiling. The deliverable per finding is not a severity label. It is a ledger row set with the loop count, the mutated premises in order, one of three conclusive end states, and an impact statement that a hostile triager cannot walk back.

A Medium is a waypoint. A Low is not a reason to stop. A write primitive is a question about what the write reaches. A blind SSRF is a question about which internal target answered. An IDOR read is a question about the method you have not tried yet.

## WHEN TO USE

- A Medium or Low finding is confirmed.
- A finding "looks capped" at a `.txt`, a 400, a read-only response, a single-tenant replay, or an error string.
- Before writing any report.
- Before opening a new lead while an escalation is still open.
- Whenever a triager would plausibly reply "so what".

## IRON RULES

1. **Escalation starts on landing.** The finding triggers the loop, not the report cycle.
2. **Default to the strongest hypothesis you can test cheaply.** Order rungs by cost, not by comfort.
3. **Treat every cap as an assumption.** A forced extension, a 400, a 403, a rate limit, a "read-only" field: each is a claim to test, not a fact to accept.
4. **Mutate exactly one premise per attempt.** Never repeat an identical failed test.
5. **Escalate the capability, not the wording.** Read to write to impersonate to privilege to admin to tenant to global.
6. **No escalation without evidence.** A stronger hypothetical is a hypothesis, not a ledger row.
7. **A validation error is not a 403.** Work the parameter until accepted or the schema proves rejection.
8. **A 400 on one encoding is not a filter proof.** A first negative internal target does not make an SSRF blind.
9. **Chain before you close.** One finding is the input to the next.
10. **Close only at bounded exhaustion, never at the first success.**
11. **One attempt is not a test.** An intent that fires once and returns is churn: the lead stays open until P1 is proven, two different-premise negatives are recorded, or a hard gate is named. `lead_audit.py` finds these; relaunch them before starting anything new.
11. **Never inflate.** An inferred arrow, a co-location, or an unrun rung never raises severity.

## THE FOUR QUESTIONS

Ask these before the first loop, and again after every negative:

1. What does the primitive **fail** to do, and is that limit real or assumed?
2. Who **consumes** the artifact: what parses the path, the file, the token, the header, the job id, the assertion, the payload?
3. What asset is **one hop out**, and does the current access reach it?
4. What is the **cheapest edge** that proves or kills the next hop?

## CAPABILITY LATTICE

Escalate along both axes, and record which cell the evidence supports.

```text
READ → WRITE → IMPERSONATE → PRIVILEGE → ADMIN_CONTROL → SYSTEM_CONTROL
SINGLE_OBJECT → MANY_OBJECTS → ACCOUNT → TENANT → MULTI_TENANT → GLOBAL
ONE_TIME → REPEATABLE → PERSISTENT → SELF_REINFORCING
```

A finding that only moves right on the first axis is a Medium. Moving down the second axis (account to tenant) or to the third (named to privileged) is where P1s live.

## RECURSIVE LOOP PROTOCOL

After each negative result, mutate **exactly one** premise and re-run.

Premise axes: extension, path construction, content echo, encoding, actor, entry point, protocol, host, state, timing, parameter, dependency, execution order, trust assumption.

Skills re-read on every loop: `escalation-attempts`, `escalation-thinking`, `chain-hunt`, `total-kill`, `impact-first`, `verification-gate`, `hunt-variant`, `exploit-completion`, `what-did-imiss`. For injection-adjacent work add `hunt-rce`, `hunt-sqli`, `hunt-nosqli`, `hunt-ssti`, `hunt-crlf`, `hunt-lfi`, `hunt-xxe`, `hunt-deserialization`, `hunt-file-upload`, `hunt-csv-injection`, `hunt-ldap`, `hunt-xpath`.

### Three conclusive end states

- **(a) PROVEN P1/Critical.** Request, response, owner control, impact statement, and the counter-control that rules out the benign explanation.
- **(b) CLOSED-NEGATIVE.** Two *different-premise* loops both negative, with recorded bounds (what was tried, what responded) and the closure condition (what would reopen it).
- **(c) HARD GATE.** Name the exact operator input that unlocks the next rung.

No fourth state. "No impact found" without the test list is not a closure.

## DEPTH CONTRACT

| Stage | Work | Exit condition |
|---|---|---|
| E1 classify | name the class and the current severity | class named, asset recorded |
| E2 cap | write one sentence: what the primitive cannot do | cap stated |
| E3 consumer | name who parses the artifact and what is one hop out | consumer + hop named |
| E4 select | pick the matrix ladder, or compose one | rungs ordered by cost |
| E5 loop | run rungs, mutate one premise per attempt | ledger rows written |
| E6 chain | test the cheapest edge to the next asset | chain row CONFIRMED or DEAD |
| E7 conclude | assign end state (a)/(b)/(c) and impact | severity set, no open row |

## ESCALATION LEDGER CONTRACT

One ledger per engagement, e.g. `<engagement>/ESCALATION_LEDGER.md`. Template: `templates/ESCALATION_LEDGER.template.md`.

Per finding: title, finding id, severity, **stated cap**, **consumer**, **one hop out**, **hard-gate unlock**, a table `# | premise mutated | test | result | bound / next`, and a status row with loops run and end state.

Report per finding: **loop count, mutated premises in order, end state**. No report may be written before the rows exist.

## THE CLASS MATRIX

A ladder is a hypothesis. Every rung must be executed and recorded before it is claimed. An unrun rung stays `untested`.

### 1. SSRF → internal state / cloud credentials
1. External OOB control (http + https) proves server-side fetch and the egress IP.
2. Internal 200-vs-400 oracle; port timing and error delta.
3. Redirect: public URL that 302s to `169.254.169.254` / `127.0.0.1` / RFC1918.
4. Loopback encodings: `2130706433`, octal, hex, `[::ffff:127.0.0.1]`, `0.0.0.0`, `127.1`.
5. Parser tricks: userinfo `http://127.0.0.1@attacker/`, backslash, fragment, trailing dot, `@`/`%00` confusion, `http:https`.
6. DNS: rebind an owned domain public→private between check and fetch; CNAME to metadata.
7. Protocols: `file`, `gopher`, `dict`, `jar`, `ftp`.
8. Metadata: AWS `/latest/meta-data/iam/security-credentials/` and `/latest/api/token` (IMDSv2); GCP `metadata.google.internal/computeMetadata/v1/`.
9. Reflection: do preview, thumbnail or error bytes return fetched internal content?
10. Second-stage fetch or delayed render.
**Success:** internal state or cloud credentials → Critical.

### 2. File write → webshell → secrets (canonical)
1. Confirm write; note forced extension and app-built path.
2. Mutate **extension** and **path construction**: separator, newline/NUL truncation *before* the forced suffix, traversal.
3. Mutate **content echo**: which second field is written verbatim into the body?
4. Mutate **location**: is the target served or executed?
5. Chain: shell → `.env`/config → keys → DB → customer data.
A "capped" `.txt` write is often one premise away from RCE.

### 3. SQL injection → data / auth / RCE
1. Boolean differential, then time-based; avoid `UNION` until the parser shape is known.
2. Move the payload: query → body → header → cookie → JSON key → ORDER BY / LIMIT / field name.
3. Encoding: case, comments, whitespace, unicode, double-encoding, WAF-specific.
4. Privilege: current user, file read, stacked queries, `COPY … PROGRAM`, `xp_cmdshell`, `INTO OUTFILE`.
5. Second-order: store in one place, trigger in another.
6. Chain: dump → password hashes → reuse → admin.
**Success:** auth bypass, cross-tenant data, file read, or command execution.

### 4. NoSQL injection → auth bypass / dump
1. Operator injection: `$ne`, `$gt`, `$regex`, `$where`, `$exists` in JSON and in bracket notation.
2. Type confusion: string vs array vs object where the driver coerces.
3. Blind: `$where` with a sleep-equivalent, or a regex oracle on a known field.
4. Chain: bypass login → session → data.
**Success:** authentication bypass or object access you should not have.

### 5. SSTI → RCE
1. Detection: `{{7*7}}`, `${7*7}`, `<%= 7*7 %>`, `#{7*7}`, `*{7*7}` across every rendered field.
2. Fingerprint the engine from the error or the evaluation.
3. Read: engine-specific object traversal to config and env.
4. Execute: engine-specific command sink.
5. Blind variant: time delay or OOB.
**Success:** file read, env secrets, or command execution.

### 6. XXE → file read / SSRF / RCE
1. Classic external entity to an OOB listener.
2. Parameter entity for blind and for filter bypass.
3. `php://filter`, `expect://`, `jar:` wrappers; SVG, DOCX, XLSX, SAML, SCIM bodies.
4. Billion-laughs only as a last resort and only where policy permits.
**Success:** local file disclosure, internal fetch, or execution.

### 7. Deserialization → RCE
1. Identify the serializer from cookies, blobs, view state, base64 parameters.
2. Language-appropriate gadget marker; start with a benign class that proves object construction.
3. Build the chain only after the serializer is confirmed.
**Success:** code execution, or a proven object-injection primitive one class from it.

### 8. Path traversal / LFI → RCE
1. `../`, encoded, double-encoded, unicode, and platform separators.
2. Absolute path, wrapper (`php://filter`, `data://`, `zip://`, `phar://`), log poisoning.
3. Read config and keys first; then look for a write or include sink.
**Success:** arbitrary file read of secrets, or execution.

### 9. IDOR / BOLA → mass read, then write
1. Read baseline; record every leaked field.
2. Enumerate: sequential, UUID leak sources, batch and `ids=` bodies.
3. Method ladder: GET → POST → PUT → PATCH → DELETE on the same object.
4. Target ladder: sibling object → another user → another tenant → admin object.
5. Numeric and type edges: zero, negative, max, float, array, duplicate keys.
**Success:** cross-tenant read at scale, or any write.

### 10. BFLA / BFUA → member to admin
1. Record the member-visible response.
2. Enumerate the full sibling method set at the same privilege (`/ui/am_*`, `/ui/account/*`, admin RPCs).
3. Read → write: add, edit, delete, invite, resend, role change, rights change, license change, login-forbid, bill/cost-rate write.
4. Target: self-promotion, another member, an admin, an invitee.
5. State: before and after an invite is accepted or a role changes.
6. Tenant: cross-tenant selector or header dimension.
**Success:** state change, self-promotion, or cross-tenant read.

### 11. Mass assignment / write-gap
1. Send fields the UI never sends: role, is_admin, verified, owner, tenant, price, balance, plan.
2. Write-gap: GET denied, PATCH/POST accepted.
3. Nested and aliased keys: `__proto__`, `constructor`, dotted paths, duplicate JSON keys.
**Success:** privilege or value change from an unprivileged actor.

### 12. Auth bypass / session / JWT
1. Token handling: `alg:none`, key confusion, `kid`/`jku`, weak HMAC secret, audience and issuer checks.
2. Session: fixation, no rotation on login, survives logout, survives password change.
3. Path bypass: trailing slash, case, `..;/`, encoded, `X-Original-URL`, `X-Rewrite-URL`, method override.
4. Chain: forge → impersonate → tenant.
**Success:** a session or token for another principal.

### 13. Assertion replay (SAML / OAuth state / JWT)
1. Same assertion, fresh session (baseline).
2. Cross-tenant, cross-issuer, cross-audience replay.
3. State: after logout, password change, role change, session kill.
4. Parameter: `InResponseTo` absent or altered, audience restriction, `NotOnOrAfter` boundary.
5. Provenance: capture from referrer, log, open redirect, proxy, then replay as another user.
6. Timing: inside vs outside validity; concurrent submission.
**Success:** a session for a user or tenant we do not own.

### 14. MFA / OTP → ATO
1. Same code in two independent pre-auth sessions.
2. Account binding: A's code in B's session.
3. Session binding: replay after the first login completes.
4. State: after password change, lockout, new-device enrolment.
5. Flow: enrolment, disable-factor, recovery codes, missing step-up on sensitive endpoints.
6. Timing: concurrent submission race.
7. Actor: stolen password plus one observed code yields a usable session.
**Success:** a second usable attacker session, or MFA removed without step-up.

### 15. CSRF → state change / ATO
1. Confirm the endpoint accepts a cookie session and a simple content type.
2. Simple request first (no preflight): form, text/plain, `enctype`.
3. Bypass: `SameSite=Lax` sibling-domain, method override, JSON-CSRF, Origin absent, token not bound to session.
4. Impact: email change, password change, OAuth link, payment.
**Success:** a state change on the victim account from an attacker origin.

### 16. CORS → credentialed read
1. Reflect `Origin`, `null`, prefix and suffix matches, unanchored regex.
2. Preflight bypass and `Access-Control-Allow-Credentials` presence.
3. Chain: read tokens, PII, admin endpoints.
**Success:** a credentialed cross-origin read of sensitive data, proven in a browser.

### 17. Race / TOCTOU → double spend, limit bypass
1. Identify the check-then-act window.
2. Single-packet / HTTP/2 concurrent burst; then widen with connection reuse.
3. Prove the invariant break with a count, not a hope.
**Success:** two redemptions, two grants, limit exceeded, or state inconsistency.

### 18. Cache poisoning / deception
1. Unkeyed input: host, `X-Forwarded-Host`, method override, path normalization.
2. Confirm the poisoned response is served to a second, clean client.
3. Deception: private response cached under a static path.
**Success:** another user receives attacker content, or a private response is read.

### 19. Request smuggling / desync
1. CL.TE, TE.CL, H2.CL, H2.TE; confirm with a timing differential before payload work.
2. Then escalate to cache poisoning, auth bypass, or credential capture.
**Success:** a second request is parsed differently than the front end intended.

### 20. Prototype pollution
1. `__proto__`, `constructor.prototype` in JSON merge, query parsing, lodash-style merges.
2. Client: DOM XSS via a polluted sink. Server: RCE via a gadget.
**Success:** a polluted property reaching a sink, with the sink shown.

### 21. File upload
1. Extension ladder: double, case, trailing dot/space, null byte, `.htaccess`.
2. Content: magic bytes, polyglot, SVG with script, HTML, Office with external relationship.
3. Location: is the upload served, parsed, converted, executed?
4. Chain: upload → LFI/RCE, or upload → stored XSS in a privileged origin.
**Success:** execution or stored script in a trusted origin.

### 22. Business logic / money
1. Price, quantity, currency, rounding, coupon, refund, seat, plan, trial.
2. Negative, zero, fractional, overflow, duplicate, reorder.
3. State machine: skip a step, replay a step, reverse the order, repeat a one-time action.
4. Prove the value delta with arithmetic and a before/after balance.
**Success:** fund or entitlement gain, or a free upgrade.

### 23. Open redirect → OAuth / token theft
1. Bypass ladder: `//`, `/\`, `@`, `#`, encoded, allowlisted prefix, javascript/data scheme.
2. Chain only if a token, code, or credential rides the redirect.
**Success:** a code or token delivered to an attacker origin.

### 24. Host header / CRLF / email injection
1. Newline variants: raw, encoded, unicode, double-encoded.
2. Sinks: reset links, absolute URLs in mail, cache keys, routing, `Location`.
3. Prove delivery or a new header/cookie, with a negative control.
**Success:** reset-link poisoning to ATO, cache poison, or injected SMTP recipients.

### 25. GraphQL / gRPC / WebSocket
1. GraphQL: introspection, field suggestion, alias batching, node() IDOR, cost bypass.
2. gRPC: reflection, missing metadata auth, HTTP/2 plaintext.
3. WebSocket: origin check (CSWSH), per-message authz, room/namespace IDOR.
**Success:** cross-tenant data, auth bypass, or a state change.

### 26. Cloud storage / IAM / metadata
1. Anonymous list/read/write on buckets and origins.
2. Write → content injection into a canonical host → XSS/ATO.
3. Metadata → role credentials → `sts:AssumeRole` chains.
**Success:** customer data, or write that reaches a trusted origin.

### 27. Subdomain takeover
1. Resolve every name; fingerprint CNAME/A against provider signatures.
2. Prove claimability, not just a dangling record.
3. Chain: cookie scope, OAuth `redirect_uri`, CSP, email.
**Success:** a claimable name in scope with a named chain.

### 28. Information disclosure → credentials
1. Source maps, `.env`, backups, CI configs, logs, debug endpoints.
2. Live verification of every secret before claiming it.
3. Chain: key → service → data.
**Success:** a live credential with demonstrated access.

### 29. XSS / DOM → ATO
1. Context: HTML, attribute, JS, URL, CSS, template.
2. Bypass: CSP analysis, trusted types, mutation XSS, DOM clobbering.
3. Impact: session, CSRF-token read, admin action, stored in a privileged origin.
**Success:** script execution with an impact path beyond `alert`.

### 30. CSV / formula injection
1. Prefixes: `=`, `+`, `-`, `@`, tab, CR.
2. Payloads: `HYPERLINK`, DDE, `cmd`.
3. Prove execution or exfiltration in the exported file.
**Success:** code or data exfiltration when the export is opened.

### 31. LLM / MCP / agent
1. Direct and indirect prompt injection through content the model reads.
2. System-prompt and secret extraction, tool-call hijack, cross-session memory poisoning.
3. MCP: per-tool authorization, confused deputy, token passthrough.
**Success:** a tool action or data read the caller should not reach.

### 32. Mobile deep links / app trust
1. Universal Links and App Links config: wildcards, third-party app IDs, included paths.
2. Custom scheme handling, exported components, WebView bridges.
3. Prove delivery to a non-rooted device where possible.
**Success:** attacker URL accepted by the app, or a token delivered off-device.

### 33. Container / Kubernetes
1. Anonymous API, kubelet exec, etcd, dashboard.
2. SA token scopes, RBAC misconfig, secret read, node access.
**Success:** cluster-level read or execution.

### 34. Anti-automation / CAPTCHA
1. Omit the token, replay it, use it cross-endpoint, use a static value.
2. Only escalate if it protects a paying target: login, register, payment.
**Success:** the control is removed and the protected action is reachable at scale.

### 35. Secrets in client artifacts
1. Extract from bundles, APK/IPA, source maps, mobile config.
2. Verify live before claiming; a token that 401s is not a finding.
3. Chain: credential → session → tenant.
**Success:** a live credential with demonstrated access.

## CHAINING

At every loop ask: token → ATO, IDOR → enumerate, SSRF → metadata → IAM, stored XSS → CSRF bypass, upload → webshell, disclosure → credentials, open redirect → code theft, race → double spend.

Chain rules:
- Co-location is not dependency.
- Every arrow needs a transition request and response and a negative control.
- An inferred final step never raises severity.
- Report standalone findings separately from the compound chain.

## PAYOUT / IMPACT MODEL

Rank by what the program pays, not by elegance.

1. Authentication bypass, cross-tenant read/write, ATO, RCE, fund manipulation, persistent integrity compromise.
2. Privilege escalation inside a tenant, mass PII, admin action from a member.
3. Single-object cross-user read, stored XSS in a privileged origin, SSRF with internal reach.
4. Everything else: chain it or close it.

Estimate before you spend: `expected value = P(pay) × severity × reach`, minus cost. A convincing Medium that cannot chain is worth less than one more loop on a High.

## DECISION CLOCK

- **0-30 min:** cap statement, consumer, one hop, first three rungs.
- **30-60 min:** loop 2 with a different premise. If still negative, choose: chain, rotate model, or close.
- **60-90 min:** close with bounds or hand off with a named gate. Never leave a row silently open.

## HARD GATE CATALOGUE

Name the exact input, never "needs more access":

- a second tenant or organisation on the same product
- a victim-side capture (log, referrer, proxy, mailbox)
- an owned domain for rebinding or OOB
- a second mailbox, phone number, or device
- a rooted or instrumented device
- a specific internal hostname or service
- a paid plan, seat, or role
- an operator decision on a destructive test

## MODEL ROTATION

When an angle stalls, change the model, not the wording.

- **DeepSeek (tokenrouter):** recursive grind, mechanical probing, the loop that does not get bored.
- **Qwen4 abliterated:** aggressive exploitation, filter and parser bypass, chain construction.
- **subq-savant:** long-context synthesis, cross-finding correlation, `what-did-imiss`.

Never leave a Medium unexamined because the first model declined or the first angle failed.

## OPERATIONAL DISPATCH

1. On a new Medium/Low: add the permanent rule plus the exact mutation matrix for that class, then dispatch one loop intent per finding with the ledger path and the three end states named.
2. The ledger is the source of truth; the status board decides what is open.
3. On a negative, dispatch a *different-premise* continuation, never the same request.
4. Findings stats only via the task-scoped endpoint (`?task=<id>`); the global endpoint counts every task and is not evidence.
5. Never re-file anything already in `findings/filed-findings.md`.
6. Keep artifacts (scripts, payloads, captured bodies, ledger) in the task work directory.

## ANTI-PATTERNS

- Stopping at "file write" because the extension is wrong.
- Calling SSRF "blind" because the first internal target returned 400.
- Filing an IDOR read when a write is one method away.
- Closing a Low because it is Low.
- Re-sending the same failed request instead of changing the angle.
- Treating a parameter validation error as an authorization boundary.
- Writing a report before the ledger exists.
- Reporting a negative without the test list and bounds.
- Inflating a chain with an inferred arrow.
- Escalating a class the program has explicitly excluded.

## SEVERITY

Assign only what the evidence supports, and let the ladder decide the ceiling.

| Level | Evidence bar | Typical shape |
| Critical | cross-tenant or cross-identity access, unauthenticated RCE, auth bypass with a session, fund loss | proven with request, response, control |
| High | privilege escalation inside a tenant, admin action from a member, mass PII, SSRF with internal reach | proven with request, response, control |
| Medium | single-object cross-user read, stored XSS in a trusted origin, replay without a second principal | proven, impact argued |
| Low | disclosure with no access, hygiene, missing header chains to nothing | proven, no chain |

Rules:
- A rung that was not run cannot raise severity.
- An inferred final arrow cannot raise severity.
- Cross-tenant beats cross-user. A write beats a read at the same reach.
- If two levels are arguable, report the lower one and keep the ladder row open.

## OUTPUT

```text
<task>/ESCALATION_LEDGER.md                      status board + per-finding rows
<task>/i<id>/escalation/                         payloads, captures, per-loop artifacts
<task>/escalation/<finding>-endstate.md          loop count, premises, end state, impact
```

The ledger is authoritative. The end-state file is what a report is written from.

## DEFINITION OF DONE

Conclusive: escalated to the maximum reachable impact with request, response, control and impact statement, or closed with the test list and bounds that prove the ceiling, or stopped at a named hard gate with the exact operator input needed. Anything else is still open.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| finding | request, response, control, evidence path | what actually fired |
| engine state | `ESCALATION_LEDGER.md`, `state/thinking.jsonl` | which premises were already mutated |
| vault | `Root Causes/`, `Chains/`, prior escalations | the class and its siblings |
| class matrix | the section below in this file | the ladder for this class |
| scope | `state/scope.json`, program exclusions | do not escalate a class the program excludes |
| hard gates | what is missing: second tenant, victim capture, owned domain | the exact unlock |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | not reachable | record negative, next surface |
| B | one works | vary axis |
| C | impact | `escalation-on-landing` -> chain |
| D | no signal | park with bound |

## AGGRESSION
Do not stop at one result: sweep siblings, push confirms to `escalation-on-landing`, bound only after two full sweeps.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## ROUTING AND BOUNDARY

**This skill owns:** the per-class escalation matrix, the recursive loop protocol, the mutation axes and the escalation ledger contract.

**It does not:** sequence a whole campaign to one terminal asset (`total-kill`), compose multiple findings (`chain-hunt`), or prove the result (`verification-gate`).

| If the gap is | Load |
|---|---|
| which kill to pursue and how to sequence it | `total-kill` |
| combine this finding with another | `chain-hunt` |
| run and record one attempt in isolation | `escalation-attempts` |
| the finding keeps failing, needs a new lens | `escalation-thinking` |
| the payload will not fire | `exploit-completion` |
| same shape elsewhere | `hunt-variant` |
| proof | `verification-gate` |
| coverage doubt | `what-did-imiss` |

**Planner output:** `<task>/ESCALATION_LEDGER.md` plus one end-state file per finding, each with `loops`, `premises`, `end_state`, `next_skill`.


## TOTAL-KILL DOCTRINE (hard, standard)

Escalation never stops at Medium or Low. Every finding is pushed until it reaches **Critical/P1** (a total kill) or it is closed negative after **two different-premise loops** plus a named hard gate. Medium/Low are unfinished work, not deliverables. The operator reports Critical and High only; the engine must keep the loop alive until each finding is either total-killed or provably dead.

- Quality over quantity: one proven Critical beats ten Mediums. A finding that cannot escalate is a lead, not a deliverable.
- Checkpoint each attempt in `state/escalations.jsonl`: `python3 scripts/escalation_log.py --target <t> --finding <id> --premise <identity|tenant|endpoint|method|timing|state|chain> --test "<what ran>" --result positive|negative|blocked|total_kill --severity-after <sev> [--gate <name>]`.
- `hub_store` reads that ledger: `attempts`, `premises`, `gate`, and `total_kill`. Without a ledger row the escalation never happened.
- A finding without a `total_kill: true` flag in `state/findings.jsonl` stays on top of `Brain/TOP.md` and `category_loop next`.
- A close needs: two independent premises falsified, a named gate, and a recorded negative.


## FORCED PREMISE LADDER (one premise per loop)

`identity -> tenant -> endpoint -> method -> timing -> parameter -> state -> chain`

Each loop changes exactly one premise and names the success oracle BEFORE the test. A premise may not repeat unless new evidence reopens it. Every attempt is a row via `escalation_log.py`; without the row the loop did not happen.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `chain-hunt` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
