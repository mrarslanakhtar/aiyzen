# Duplicate and Out-of-Scope

Bugcrowd triagers close a large share of reports as duplicate, out of scope, or informational. Most of those closures are preventable.

**This check is internal.** The report does not name a duplicate and does not argue scope. The space where caveats used to sit is an Impact amplification that argues only strength; keep the comparison in the engine ledger.

---

## The root-cause sentence

Write this before anything else:

> Because `<control>` is absent at `<location>`, `<actor>` can reach `<state>` and cause `<impact>`.

If the sentence needs an "and", you have two findings. If it names a symptom instead of a control, you have not found the root cause.

| Weak | Strong |
|---|---|
| IDOR on invoices | Invoice endpoint authorizes by a client-supplied `account_id` and never checks ownership |
| Password reset bug | Reset token is stored by token only, so it is valid for any email |
| Rate limit missing | Login endpoint accepts unlimited attempts per account, not per IP |

---

## Duplicate taxonomy

| Class | Meaning | Action |
|---|---|---|
| **Exact duplicate** | Same root cause, same target, same impact | Do not file; add evidence |
| **Same root cause** | Same mechanism, different endpoint | One report; list instances |
| **Related but distinct** | Different root cause, overlapping symptom | File separately; add differentiation |
| **Distinct** | Different mechanism and impact | File separately |

Compare root cause, vulnerable transition, prerequisite, target, and fix. Do not classify by keyword similarity.

---

## Duplicate comparison table

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | Reset token not bound to account | Session id not rotated on login |
| Vulnerable transition | Token accepted from any session | Cookie survives authentication |
| Prerequisite | Victim email address | Attacker can set a cookie |
| Impact | Account takeover via reset | Account takeover via fixed session |
| Fix | Bind token to account and session | Rotate session on login |

---

## Out-of-scope clauses and rebuttals

### "Rate limiting is missing"

**When it is OOS:** the program excludes rate-limit-only reports.

**Rebuttal:** show the impact beyond the limit.

> The endpoint allows 1,000 attempts per minute per account. In Step 04, 10,000
> attempts covered the 10^6 OTP space in 10 minutes; one code was accepted. The
> finding is the missing attempt cap per account, not the absence of a generic
> rate limit.

If the only impact is "many requests", it is P4/P5 or OOS. If it reaches ATO, OTP brute force, or resource exhaustion, say so with numbers.

### "Debug information is not a vulnerability"

**Rebuttal:** connect the disclosure to an asset.

> The stack trace exposes the internal ORM query, the database host, and the
> tenant id. The same host is reachable from the public API; the disclosure is the
> first step of the SSRF chain in Step 06.

If it is only a stack trace with no sensitive value, accept P5 or OOS.

### "User enumeration is OOS"

**Rebuttal:** show the sensitive consequence.

> The reset endpoint returns different bodies for registered and unregistered
> emails. In Step 03, 500 addresses produced a 100% separation. The endpoint is
> also the only way to discover which corporate emails have accounts, which the
> program treats as PII.

If the program explicitly excludes enumeration, quote the clause and show why the data class is different.

### "Self-XSS is OOS"

**Rebuttal:** show delivery.

> The payload is stored in the profile and rendered to the admin in the approval
> queue. The victim does not paste it; the admin views it. That is stored XSS, not
> self-XSS.

### "Best practice / missing header"

**Rebuttal:** show a concrete attack.

> The missing `X-Frame-Options` lets an attacker frame the payment confirmation
> page. Step 05 shows the click completing a transfer. That is clickjacking with a
> state change, not a header checkbox.

If there is no attack, accept P4/P5 or OOS.

### "Requires user interaction"

**Rebuttal:** show the interaction is passive or expected.

> The victim only opens the shared document; no paste, no drag, no confirmation.
> The payload executes on render.

### "Not exploitable in production"

**Rebuttal:** prove the deployment.

> The same build is served from the in-scope target; the response header
> `x-app-version: 2026.12.01` matches production. Step 02 shows the request on the
> in-scope host.

### "Third-party component"

**Rebuttal:** show the program owns the integration or the configuration.

> The vulnerable library is bundled in the in-scope application, and the unsafe
> configuration is set by the application, not the library default.

### "Theoretical"

**Rebuttal:** execute the state transition.

> Step 04 shows the token accepted from a second session and the password changed.
> That is the full path, not a code-reading inference.

### "Known/accepted risk"

**Rebuttal:** quote the program's scope or the design intent.

> The program's scope lists this target and does not exclude the class. The
> behaviour violates the adjacent control in `PasswordResetService`, which binds
> tokens for the newer flow.

### "Duplicate"

**Rebuttal:** use the comparison table. State the different root cause, transition, or impact. If it is genuinely the same root cause, say so and explain why the impact is distinct.

---

## Severity downgrade counters

| Downgrade | Counter |
|---|---|
| "Requires an account" | Show the account is free and self-service; `PR:L`, not `PR:N` |
| "Requires user interaction" | Show the interaction is passive or expected |
| "Limited data" | List the fields and the record count |
| "Only affects QA" | Show production parity or accept the QA discount |
| "Compensating control" | Show the control is bypassed or absent on the path |
| "Rate limited" | Measure; show the impact fits inside the limit |
| "Needs a race" | Show the race is reliable with N attempts |
| "Admin can fix" | Show the window before the fix and who is exposed |

---

## QA vs production

- Confirm which target the program expects. Some programs accept QA findings at a reduced priority; some exclude QA.
- If you test QA, prove production parity: same build, same headers, same bundle, same API.
- If production is WAF-blocked, state it; use QA as the evidence and production as the inferred path.
- Put the target and version in the metadata.

---

## Researcher hygiene

- Use a dedicated account, not a personal one.
- Use a plus-address alias or the program's preferred alias.
- Restore account state after the test.
- Do not leave test objects visible to other users.
- Do not access more data than needed to prove the claim.
- Redact other users' PII in screenshots.
- Keep a friendly, factual tone in triage replies.

---

## Pre-submission duplicate/OOS checklist

- [ ] One-sentence root cause, no "and".
- [ ] Nearest sibling identified by mechanism.
- [ ] Comparison table written if duplicate risk exists.
- [ ] Internal finding IDs removed.
- [ ] Likely OOS clause addressed in **What is not claimed / OOS**.
- [ ] Target and version in metadata.
- [ ] Impact quantified beyond the OOS threshold.
- [ ] Defender pass completed; surviving objections recorded.
- [ ] Cold reader named the weakest sentence; it is fixed.
- [ ] Title vocabulary differs from the sibling.
- [ ] Evidence in the first screen is executed, not read.
