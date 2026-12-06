---
name: zendesk-hunt
description: "Find identity-trust failures in Zendesk-backed support portals. Tests unverified signup and unverified email change against Zendesk Guide identity carry, then proves ticket exposure across My requests, CC'd requests, Organization requests and the agent panel. Includes OSINT identity sourcing, the five-email loop, twenty-screenshot evidence contract, severity ladder and report handoff. Use for any support, help or success portal that resolves to Zendesk. 中文触发词：Zendesk、工单泄露、Ticket Trick、身份信任、注册绕过、邮箱变更、SSO"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# zendesk-hunt: identity trust in Zendesk-backed support

## MISSION

Find the point where a support portal trusts an email domain as proof of identity. Prove that an external actor can register, or change an email, without proving ownership of a target-domain address, and that the Zendesk Guide session then carries that identity into ticket views the actor should not see.

The output is not "registration works". The output is a reproducible identity-trust finding with ticket counts, data classes, screenshots, the exact view that exposed another identity's requests, and a severity that matches what was actually visible.

## WHAT THE CORPUS SHOWS

The pattern repeats across years and programs:

- A public signup accepts any address on the target domain, or a subsidiary, alias or acquisition domain, with no email verification.
- The support portal runs Zendesk Guide. After signup, the same session opens `/hc/<locale>/requests`, `/requests/ccd` or `/requests/organization`.
- The strongest paid cases expose organization-wide requests, not only the actor's own tickets.
- An admin or agent identity exposes the Zendesk agent panel, CSV export and every ticket in the instance.
- When signup verification exists, the bypass moves to the account email-change flow: verify the initial mailbox, then change the address to the target domain without verification.
- Duplicate and informative outcomes cluster around three mistakes: only own tickets were shown, the same root cause was filed as several paths, or the report claimed impact the screenshots did not prove.
- When no public program exists, the same finding is sent by email to the support address, the Zendesk mail address, security contacts and named staff. The thread is followed up, bounced addresses are replaced, and the report is attached as a PDF.

Treat those as design requirements, not history.

## IRON RULES

1. **Prove identity carry, not registration.** A signup that never reaches the portal is not the finding.
2. **One identity per clean session.** Delete cookies, cache and storage between emails. A reused session invalidates the comparison.
3. **At least five high-value identities.** Role aliases, a real employee-shaped address, a subsidiary domain, an acquisition domain and one domain variant.
4. **At least twenty real screenshots.** Main views, each organization view, a high-value individual request, the admin panel if reachable, and the CSV control. No mockups, no rendered recreations.
5. **Dump data before writing.** Save the ticket list and attachments to disk, then redact for the report.
6. **Separate the two playbooks.** If signup verifies email, switch to the email-change path. Do not report a failed signup as a dead end.
7. **One root cause, one report.** Alternate paths that reach the same trust failure are one finding.
8. **Minimum footprint.** Use only the identities needed to prove scope, then stop testing that class.
9. **The viewer decides severity.** Own tickets are not organization-wide tickets. Admin panel access is not the same as a staff ticket view.
10. **Nothing private in the notes.** Redact customer names, emails, phone numbers, addresses, bank details and document contents.

## DEPTH CONTRACT

### Stage 1: desk discovery

- Resolve the support host and its CNAME.
- Confirm Zendesk Guide with `/hc/`, `/hc/<locale>/requests`, `zdassets.com` or a `*.zendesk.com` target.
- Map the registration entry point: product signup, SSO realm registration, invite, partner signup or account settings.

### Stage 2: identity path

- **Playbook A:** signup accepts a target-domain address without verification.
- **Playbook B:** signup verifies the initial mailbox, but the account email-change flow accepts a target-domain address without verification.
- **Playbook C:** both verify, but an alias, plus-address, case variant, subsidiary domain or IDN form bypasses the check.

### Stage 3: identity carry

- Open the Guide in the same session.
- Check `/requests`, `/requests/ccd`, `/requests/organization`, `/organizations`.
- Compare with the anonymous session and with a second identity.
- Record which identity class unlocks which view.

### Stage 4: escalation

- Repeat with an admin or agent-shaped address.
- Check the agent panel at `<target>.zendesk.com/admin/home`, `/agent`, `/agent/tickets`.
- Check CSV export, organization membership, user directory and attachment download.
- Record role, not just page access.

### Stage 5: evidence and report

- Five identities, twenty screenshots, one evidence folder.
- One report per root cause, with the Summary and Impact backbone from `report-director`.

## TARGET SIGNALS

```bash
T=target.tld
O="$HOME/recon/$T"; Z="$O/zendesk"; mkdir -p "$Z"
: > "$Z/desks.tsv"

for h in "$T" "support.$T" "help.$T" "desk.$T" "servicedesk.$T" "success.$T"; do
  cname=$(dig +short CNAME "$h" | tr '\n' ' ')
  code=$(curl -sk -o /dev/null -m 8 -w '%{http_code}' "https://$h/hc/en-us/requests")
  printf '%s\t%s\t%s\n' "$h" "$cname" "$code" >> "$Z/desks.tsv"
done

# Guide view matrix per host
: > "$Z/views.tsv"
while read -r h _; do
  [ -z "$h" ] && continue
  for p in /hc/en-us/requests /hc/en-us/requests/ccd /hc/en-us/requests/organization \
           /hc/en-us/organizations /hc/en-us/requests/new; do
    out=$(curl -sk -o /dev/null -m 8 -w '%{http_code} %{size_download} %{redirect_url}' "https://$h$p")
    printf '%s\t%s\t%s\n' "$h" "$p" "$out" >> "$Z/views.tsv"
  done
done < "$Z/desks.tsv"
```

Registration signals:

```text
/signup
/register
/join
/partners/signup
/auth/realms/<realm>/login-actions/registration?client_id=<brand>.zendesk.com
/authorize?client_id=<brand>.zendesk.com
/invite/<token>
/account/settings  (email change)
```

The `client_id` usually names the downstream Zendesk instance. Read it before registering.

Check the portal footer, ticket headers and mail replies for a Zendesk mail address such as `support+id<number>@<subdomain>.zendesk.com`. That address is the cleanest outreach channel when no public program exists.

## PLAYBOOK A: unverified signup

1. **Find the product signup.** Prefer the SSO or registration endpoint over a marketing form.
2. **Register with a target-domain address.** Use an address that is plausible and attributable: role alias, real employee shape, subsidiary domain, acquisition domain. Use a disposable lab password from the environment, never a literal in the report.
3. **Observe verification.** If the account reaches the dashboard without a mail loop, continue. If a mail loop appears, move to Playbook B.
4. **Open the support host in a new tab with the same session.** Do not log in again. The question is whether the session is carried.
5. **Read the views in order.**
   - `/requests` for My requests.
   - `/requests/ccd` for Requests I'm CC'd on.
   - `/requests/organization` for Organization requests.
   - `/organizations` for organization membership and other users.
6. **Compare with anonymous.** If anonymous sees the same page, the session is not the cause. If the new account sees more, identity carry is proven.
7. **Repeat with a second identity.** The second identity must see the same organization scope from a different mailbox. That rules out a cache or a single account.
8. **Capture the first proof set.** Two redacted tickets from another identity, the ticket count, the view URL and the session identity.

## PLAYBOOK B: unverified email change

Use when signup requires verification.

1. **Register with a mailbox you control.** Complete onboarding and verify the address if asked.
2. **Open account settings.** Find the email-change field.
3. **Change to a target-domain address.** Try the highest-value form first: a real employee-shaped address, then a role alias, then a subsidiary domain.
4. **Observe verification.** No confirmation to the new address, no confirmation to the old address and no re-authentication is the bypass.
5. **Open the support host in the same session.** Check `/requests`, `/requests/ccd` and `/requests/organization`.
6. **Test the old session.** Does the old address still work? Does the new address receive password resets? That decides whether the identity persists.
7. **Repeat the change.** Use at least five high-value addresses, each in a clean session.

## IDENTITY SOURCING

Use `osint-footprint` to build the address list before testing:

- role aliases: `support@`, `admin@`, `billing@`, `security@`, `privacy@`, `it@`, `legal@`, `press@`, `sales@`, `hr@`, `help@`;
- employee-shaped addresses from public profiles, documents and commits;
- subsidiary, acquisition and legacy domains from MX, certificate SANs and public references;
- one fabricated local part at the target domain to test non-existent addresses;
- one free-mail address as the control.

Order the list by value:

1. admin or agent-shaped address;
2. real employee-shaped address;
3. role alias;
4. subsidiary or acquisition domain;
5. free-mail control.

## SESSION DISCIPLINE

```text
For each identity:
  open a new private window or clear cookies, cache and storage
  register or change email
  open the support host in the same session
  record each view, ticket count and screenshot
  close the window
```

Never compare two identities in one browser profile. A shared cookie jar hides the difference between "the session carried identity" and "the browser remembered the previous login".

## VERIFICATION LADDER

Test each layer and record the result:

| Layer | Question | Result values |
|---|---|---|
| Signup | Is email ownership verified? | none, link, OTP, blocked |
| Email change | Is the new address verified? | none, new only, old only, both |
| Session | Does the product session reach Guide? | carried, not carried, partial |
| Organization | Does the domain map to an organization? | yes, no, pending |
| Role | Is an agent or admin role minted? | user, agent, admin |
| Persistence | Does the identity survive reset and logout? | yes, no, unclear |

A finding needs at least three positive layers: the identity is accepted, the session reaches Guide, and Guide shows another identity's data.

## LOOP MATRIX

Record one row per identity and view:

```text
email	class	signup	session	my_requests	ccd	organization	admin	screenshots	notes
```

The loop is complete when:

- five high-value identities are tested;
- every identity has all Guide views recorded;
- at least twenty screenshots are stored;
- every reachable admin or agent identity has the panel captured;
- every dead end has the page or response that killed it.

## EVIDENCE CONTRACT

Store under `$O/zendesk/`:

```text
desks.tsv          host, CNAME, status
views.tsv          host, path, status, size, redirect
identities.tsv     identity class, signup result, session result, view results
registration/      signup and email-change requests, responses, headers
screenshots/       real captures, named by view and identity class
tickets/           dumped tickets and attachments, redacted before sharing
findings/          one evidence folder per finding
```

Screenshot set, minimum twenty:

1. registration or email-change confirmation with the identity visible;
2. account dashboard showing the new address;
3. `/requests` with the identity and ticket list;
4. `/requests/ccd` with CC'd tickets;
5. `/requests/organization` with organization-wide tickets;
6. one high-value individual ticket;
7. attachment download or document view;
8. organization membership or user list;
9. agent panel if reachable;
10. CSV export control if reachable;
11. repeat for at least five identities, including the admin-shaped identity.

Redact in the report, keep the raw evidence in the target folder. The screenshots must be real browser captures of the exposure, not a rendered mock.

## IMPACT AND SEVERITY

| Evidence | Severity |
|---|---|
| Organization-wide requests visible from a new external identity | High to Critical |
| Admin or agent panel reachable from an admin-shaped identity | Critical |
| CC'd tickets from other identities visible | High |
| Only own tickets visible | Low to Medium |
| Registration accepted but no ticket view | Informational |
| No identity carry | Not a finding |

Quantify:

- number of tickets and organizations visible;
- data classes in the sample: PII, financial, legal, attachments;
- whether CSV export or attachment download works;
- whether the identity persists after logout or reset;
- whether a subsidiary or acquisition domain widens the scope.

## DISCLOSURE OUTREACH

When the target has no public bounty program, prepare the email path. The report stays the same; only the delivery changes. The agent drafts every email. The operator sends every email.

The hard filing rule applies to this whole section: never send, submit or share anything yourself.

### Contact map

Collect, in order:

1. the Zendesk mail address seen in the portal or ticket headers, for example `support+id<number>@<subdomain>.zendesk.com`;
2. `security@`, `abuse@`, `support@`, `info@`, `privacy@` on the target domain;
3. a named security, trust or platform contact from OSINT;
4. the contact form, trust page or security.txt;
5. a professional network message to the same named contact.

Use the Zendesk mail address when it exists. A message there reaches the support team directly and creates a trackable thread.

If the program is on a public platform, prepare that submission first and use the email path only when the platform path is unavailable or needs routing. Use a dedicated researcher mailbox and a consistent signature; never mix two targets in one thread.

### Initial email

Two valid shapes. Choose one, not both.

**Short introduction.** Use when the security contact is unknown.

```text
Subject: Critical Security Vulnerability Alert - <target>

Hello,

I am a security researcher and I found a critical authentication bypass in
<target>'s support portal. The issue lets an external user claim a staff-shaped
email address and read support requests that are not theirs.

Do you have a security contact or a reward program? I can provide the full report,
reproduction steps and redacted evidence.

Thank you.
```

**Full report.** Use when the security contact or the Zendesk mail address is known.

```text
Subject: Authentication Bypass in Support Portal - <target>

Hello <team>,

I am reporting an authentication bypass in <target>'s support portal.

- Registration: <url>
- Support portal: <url>
- Identity used: <redacted address>
- Exposure: <n> requests across <n> organizations

The signup or email-change flow does not verify ownership of the address, and the
product session is accepted by Zendesk Guide. The attached report contains the
reproduction, the verification ladder and the redacted evidence.

Please confirm receipt and the correct security contact.

Thank you.
```

Rules:

- subject under about 70 characters, with the target name;
- one clear ask: confirm receipt, route to security, or open a report;
- prepare the PDF report and a small preview of two redacted screenshots as attachments;
- no emojis, no em dashes, no marketing language;
- no customer data in the email body; the report holds the redacted sample;
- if a reward expectation is relevant and no public program exists, state it once, neutrally, and never repeat it in follow-ups;
- offer an NDA on request, but do not attach sensitive evidence before the contact is established.

### Follow-up ladder

| Day | Draft for the operator |
|---|---|
| 0 | Initial email |
| 3 | Reply in the same thread, one short paragraph |
| 7 | Alternate contact or the Zendesk mail address |
| 14 | Final follow-up, then the contact form or a professional network message |

One target, one thread. Draft in the same thread and do not start a second subject. Draft no more than three follow-ups. A bounce is not a follow-up; draft the replacement address and continue the thread. The operator sends and records the outcome.

### Bounce handling

- When the operator forwards a Delivery Status Notification, read the failing recipient.
- Check the domain MX before drafting the replacement.
- Draft to the Zendesk mail address, then `security@`, then `abuse@`, then the contact form.
- Draft no more than two messages to the same address.
- Record the bounce and the replacement in the ledger.

### Outreach ledger

```text
date	target	recipient	channel	subject	message_id	status	next_action
```

Status values: `drafted`, `sent`, `delivered`, `bounced`, `replied`, `routed`, `submitted`, `closed`. The agent writes `drafted`; the operator updates the rest.

The agent's loop is complete when every target has a drafted email, a prepared platform submission, or three documented drafts. The operator closes the thread with the real outcome.

## REPORTING

Use `report-director`, then `hackerone-report` or `bugcrowd-report`.

Title patterns:

- `Authentication Bypass via Unverified Signup in Zendesk Support Portal`
- `Missing Email Verification Lets External Users Read Organization-Wide Support Requests`
- `Unverified Email Change Grants Zendesk Agent Access`

Summary backbone:

1. Plain: anyone can claim a staff-shaped address and read support requests that are not theirs.
2. Technical: the signup or email-change flow does not verify ownership, the product session is accepted by Zendesk Guide, and the domain mapping grants the organization scope.
3. Chain: missing verification, identity carry, organization mapping, ticket exposure, admin escalation if present.

Impact backbone:

1. Plain: customer requests, attachments and internal replies are visible to an external actor.
2. Technical: counts, views, identity classes, admin panel, persistence.
3. Consequences: privacy, financial data, legal documents, business trust, regulatory obligations.

Include:

- exact signup or email-change URL;
- identity classes used, with addresses redacted;
- Guide view URLs and ticket counts;
- two redacted ticket samples;
- screenshot references;
- the verification ladder result;
- mitigation: verify ownership on signup and on email change, map organization only after verification, revoke domain self-signup, alert on corporate-domain changes, apply least privilege to agent roles.

## GATES (routing, never decorative)

| Gate | Signal | Action |
|---|---|---|
| A | No Zendesk CNAME or `/hc/` path | confirm the desk platform; do not force the pattern |
| B | Signup requires verification | switch to Playbook B; test email change |
| C | Email change requires verification | test alias, plus-address, case, dots, subsidiary and IDN forms |
| D | Session does not reach Guide | test SSO cookie scope, host variants and a fresh login |
| E | Only own tickets visible | try role aliases, employee-shaped address and admin identity |
| F | Organization view empty | check membership, pending invite and domain verification state |
| G | Admin panel reachable | capture panel, CSV control and one ticket; escalate severity |
| H | Fewer than five identities or twenty screenshots | continue the loop |
| I | Same root cause on several paths | one report, alternate paths in the body |

## PITFALLS

- A support page that shows only the actor's own tickets is not organization-wide exposure.
- A Zendesk 200 with a login shell is not a session carry; compare body and redirect.
- Reusing one browser profile across identities hides the real result.
- A free-mail signup that works proves registration, not identity trust.
- An admin address that is not actually an agent proves nothing; verify the role.
- A domain wildcard in scope does not prove a subsidiary email is trusted; test the domain.
- CSV export visible but broken is not download access; capture the downloaded file.
- Do not include customer data in the final report beyond the redacted sample.

## OUTPUT

```text
$O/zendesk/desks.tsv
$O/zendesk/views.tsv
$O/zendesk/identities.tsv
$O/zendesk/registration/
$O/zendesk/screenshots/
$O/zendesk/tickets/
$O/zendesk/outreach.tsv
$O/zendesk/findings/
```

## HANDOFF

- Identity graph and email census -> `osint-footprint`.
- Broader SSO, invite and token behavior -> `identity-impersonation`.
- Ticket attachments and document metadata -> `info-disclosure`.
- Evidence packaging -> `evidence-pack`.
- Report -> `report-director`, `hackerone-report` or `bugcrowd-report`.
- Email outreach, bounce handling and follow-up ledger -> the DISCLOSURE OUTREACH section of this skill.
- Coverage and dead ends -> `what-did-imiss`.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.
