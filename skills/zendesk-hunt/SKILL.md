---
name: zendesk-hunt
part: test
description: "Find identity-trust failures in Zendesk-backed support portals. Classifies the support-portal redirect to find the brand federated identity, then tests unverified signup, unverified email change, client-side verification and the blocked-domain route through acquisition, subsidiary, partner and retailer domains. Prioritises real employee email impersonation and accepts operator-supplied email and domain lists. Proves ticket exposure across My requests, CC'd requests, Organization requests and the agent panel, with tiered address sourcing and fetch methods, an email verification bypass arsenal (client-side flaw, flag tampering, response manipulation, token and OTP binding, surface divergence), the five-email loop, twenty-screenshot evidence contract, TOTP persistence and permanent-lockout proof, severity ladder and report handoff."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# zendesk-hunt: identity trust in Zendesk-backed support

## MISSION

Find the point where a support portal trusts an email domain as proof of identity. Prove that an external actor can register, or change an email, without proving ownership of a target-domain address, and that the Zendesk Guide session then carries that identity into ticket views the actor should not see.

The output is not "registration works". The output is a reproducible identity-trust finding with ticket counts, data classes, screenshots, the exact view that exposed another identity's requests, and a severity that matches what was actually visible.

## TWO IDENTITY LAYERS, AND WHICH ONE MATTERS

Every finding has two layers. The bug lives in the first one.

- **Internal identity.** The brand's own account system: `accounts.<brand>.com`, `account.<brand>.com`, `customer.<brand>/register`, `www.<brand>/free-trial`, `www.<brand>/signup`. This is the product signup. It is the identity the support portal later trusts.
- **Zendesk SSO bridge.** Zendesk Guide reads the product session and carries that identity into `/requests`, `/requests/ccd` and `/requests/organization`.

The vulnerability is that the first layer accepts an identity it did not verify, and the second layer trusts it because it comes from the brand. A finding on Zendesk default auth is rare, because Zendesk verifies the mailbox before it issues a session.

## STEP 0: CLASSIFY THE REDIRECT BEFORE ANYTHING ELSE

Open `/hc/<locale>/requests` and follow the redirect. Classify where it lands, then decide.

| Redirect destination | Class | Action |
|---|---|---|
| `<host>/auth/v3/signin?brand_id=...` | Zendesk default auth | skip, welcome email and turnstile, no product identity |
| `<sub>.zendesk.com/access?...` | Zendesk default auth, old flow | skip |
| `accounts.<brand>.com/login?next=...` | brand federated identity | candidate, proceed |
| `account.<brand>.com`, `id.<brand>.com`, `login.<brand>.com`, `customer.<brand>` | brand federated identity | candidate, proceed |
| `www.<brand>.com/.../signup` or `/register` or `/free-trial` | brand self-hosted signup | candidate, proceed |

Read the `next` or `return_to` parameter. It chains back to `/api/vN/login?brand_id=...&return_to=.../hc/<locale>/requests`, and it names the Zendesk instance and the exact view to test.

On a brand federated identity, find the register URL. It is usually the login URL with `/login` replaced by `/register`, keeping the same `next` parameter. Register there, then return to the support host in the same session.

Only continue on a candidate. Do not test the Zendesk default auth onboarding as a product signup.

## WHAT THIS SKILL TESTS

The issue sits in the gap between registration and the support portal:

- The support portal redirects to the brand's own federated identity, not to Zendesk default auth. Step 0 classifies this.
- A public signup on that brand identity accepts any address on the target domain, or a subsidiary, alias, acquisition, partner or retailer domain, with no email verification.
- The support portal runs Zendesk Guide. After signup, the same session opens `/hc/<locale>/requests`, `/requests/ccd` or `/requests/organization`.
- Organization-wide requests are the strongest result; the actor's own tickets alone are weaker.
- An admin or agent identity exposes the Zendesk agent panel, CSV export and every ticket in the instance.
- When the target domain is blocked, related company, acquisition, privacy-page and partner domains often still pass.
- When signup verification exists, the bypass moves to the account email-change flow: verify the initial mailbox, then change to a target or related domain without verification.
- A real employee address is stronger than a role alias because it can attach to an existing identity and inherit its role.
- One registration can carry the same identity into more than one Zendesk portal or tenant. Test every portal, not only the first one that opens.
- A TOTP factor enrolled on that identity can persist after logout and lock the real holder out until an administrator resets it.

The skill tests those conditions in order and treats three failure modes as report defects:

- only the actor's own tickets are shown;
- the same root cause is filed as several paths;
- the report claims impact the screenshots do not prove.

When no public program exists, the finding is prepared for email to the support address, the Zendesk mail address, security contacts and named staff. The operator sends and records the outcome.

## IMPACT FIRST

Hunt for huge meaningful impact, not bug counts. One reproducible Critical or High with a clear risk story beats ten questionable Mediums. The impact classes that matter: fund loss, PII leak, auth bypass, real gated data leak, production tampering, privilege escalation. Each must be proven, not inferred. See `impact-first`.

## IRON RULES

1. **Prove identity carry, not registration.** A signup that never reaches the portal is not the finding.
2. **One identity per clean session.** Delete cookies, cache and storage between emails. A reused session invalidates the comparison.
3. **At least five high-value identities.** Role aliases, a real employee-shaped address, a subsidiary domain, an acquisition domain and one domain variant.
4. **At least twenty real screenshots.** Main views, each organization view, a high-value individual request, the admin panel if reachable, and the CSV control. No mockups, no rendered recreations.
5. **Dump data before writing.** Save the ticket list and attachments to disk, then redact for the report.
6. **Separate the playbooks.** If the target domain is blocked, switch to the related-domain route. If signup verifies email, switch to the email-change path. Do not report a blocked domain as a dead end.
7. **Real employees are the strongest identity.** A real employee address can attach to an existing identity and inherit a role. Test it explicitly, not only role aliases.
8. **Operator input comes first.** If the operator supplies a target domain, related domains or an email list, use it before OSINT and record the source.
9. **One root cause, one report.** Alternate paths that reach the same trust failure are one finding.
10. **Minimum footprint.** Use only the identities needed to prove scope, then stop testing that class.
11. **The viewer decides severity.** Own tickets are not organization-wide tickets. Admin panel access is not the same as a staff ticket view.
12. **An empty request list is not a finding, and a self-created request is not proof.** Identity carry alone proves only that the session is accepted. A request you create after registering, then read back, proves only the mechanism. A finding needs pre-existing data: a claimed identity that already held tickets, CCs or attachments from before you registered. Show that history. A controlled request is a setup step, not the evidence. The full finding is a real employee address that carries a privileged identity, exposes private tickets, and can take a TOTP factor that locks the real holder out.
13. **Verification is not proof until tested.** A verification screen can be client-side. Run the fast five, record the surface, and never assume the check is server-side.
14. **Nothing private in the notes.** Redact customer names, emails, phone numbers, addresses, bank details and document contents.

## DEPTH CONTRACT

### Stage 1: desk discovery

- If `$O/zendesk/operator_target.txt` exists, use it as the primary target.
- Resolve the support host and its CNAME.
- Open `/hc/<locale>/requests` and classify the redirect with STEP 0. Skip Zendesk default auth; proceed only on the brand federated identity or brand self-hosted signup.
- Confirm Zendesk Guide with `/hc/`, `/hc/<locale>/requests`, `zdassets.com` or a `*.zendesk.com` target.
- Map the registration entry point: product signup, SSO realm registration, invite, partner signup or account settings.

### Stage 2: identity path

- **Playbook A:** signup accepts a target-domain address without verification.
- **Playbook B:** signup verifies the initial mailbox, but the account email-change flow accepts a target-domain address without verification.
- **Playbook C:** the target domain is blocked at signup, but an acquisition, subsidiary, privacy-page, partner or legacy domain is accepted. Test the related-domain route before trying aliases.
- **Playbook D:** both verify, but an alias, plus-address, case variant, related domain or IDN form bypasses the check.
- **Playbook E:** verification is present but enforced on the client. The server sends the failure, the client decides. Tamper the JSON response or the flag, then continue. See EMAIL VERIFICATION BYPASS.

### Stage 3: identity carry

- Open the Guide in the same session.
- Check `/requests`, `/requests/ccd`, `/requests/organization`.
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
           /hc/en-us/requests/new; do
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

## ONE ARROW, TWO KILLS: MULTI-PORTAL IDENTITY

One registration can supply the identity to more than one Zendesk portal or tenant. This is a stronger finding than a single portal, because the same missing control exposes several support stores at once.

1. **Inventory the portals.**
   - every `*.zendesk.com` host, every `support.`, `help.`, `desk.` and `servicedesk.` host;
   - every brand, subsidiary, acquisition and legacy company with a support site;
   - every locale path (`/hc/en-us`, `/hc/fr-fr`, `/hc/en-gb`) on each host.
2. **Register once.** Complete one signup with the target or related-domain identity. Do not register again for the second portal.
3. **Open each portal in a separate tab.** Use the same session. Check `/requests`, `/requests/ccd` and `/requests/organization` on each. There is no separate `/organizations` Guide endpoint.
4. **Record the portal matrix.** One row per portal: host, brand, locale, identity carried, my requests, CC'd requests, organization requests, ticket count.
5. **Compare the identity.** The same claimed address should appear on both portals; ticket history may differ by tenant.
6. **Test a second identity.** Repeat once with a clean browser state. If both identities carry to both portals, the multi-portal trust is confirmed.
7. **Capture evidence per portal.** One signup screenshot plus the main views from every portal. One portal is a finding; two or more portals from one signup is the stronger one.

```text
portal	tenant	brand	locale	identity_carried	my_requests	ccd	organization	tickets
```

## PLAYBOOK A: unverified signup

1. **Find the product signup.** Prefer the SSO or registration endpoint over a marketing form.
2. **Register with a target-domain address.** Use an address that is plausible and attributable: role alias, real employee shape, subsidiary domain, acquisition domain. Use a disposable lab password from the environment, never a literal in the report.
3. **Observe verification.** If the account reaches the dashboard without a mail loop, continue. If a mail loop appears, move to Playbook B.
4. **Open the support host in a new tab with the same session.** Do not log in again. The question is whether the session is carried.
5. **Read the views in order.**
   - `/requests` for My requests.
   - `/requests/ccd` for Requests I'm CC'd on.
   - `/requests/organization` for Organization requests. This is the only org-wide request view in Zendesk Guide.
6. **Compare with anonymous.** If anonymous sees the same page, the session is not the cause. If the new account sees more, identity carry is proven.
6b. **Prove pre-existing requests.** A carried session with an empty list is not a finding, and a ticket you created yourself is not proof. Claim an address that already held history: a real employee or customer address that was used before you registered. Show tickets, CC threads or attachments that existed before your signup. If you must create a controlled request to learn the form, use it only as setup, then go find an address with real history. The evidence is the pre-existing data, not the read-back of your own submission.
7. **Repeat with a second identity.** The second identity must see the same organization scope from a different mailbox. That rules out a cache or a single account.
8. **Open every portal.** List every Zendesk portal and tenant tied to the company, then open each one in a separate tab with the same session. Record which portals inherit the identity and which do not.
9. **Capture the first proof set.** Two redacted tickets from another identity, the ticket count, the view URL, the session identity, and the portal matrix.

## TOTP PERSISTENCE AND PERMANENT LOCKOUT

TOTP is stronger than a read-only identity bug. Enrollment binds a factor to the claimed identity, and the factor can outlive the session. If the holder cannot remove or replace it without the factor, the lockout is permanent until an administrator resets it.

Zendesk MFA lives on the Zendesk host, independent of the SSO bridge. Even when the customer login is federated to a shop or an identity provider, the factor is still managed at `<support-host>/auth/v3/mfa/manage?locale=<lang>`. Do not assume the factor is unavailable because the login is federated. Check it directly.

1. Open `<support-host>/auth/v3/mfa/manage?locale=<lang>`. A `Two-factor authentication (2FA)` page with a `Setting up 2FA` control means the factor is available.
2. Continue to `<support-host>/auth/v3/mfa/setup?locale=<lang>`. Choose `Authentication app`, then capture the QR code and the secret key and enter the app passcode.
3. The factor is now bound to the claimed identity even though the password came from the federated identity provider.

### Proof sequence

1. Use a designated test identity, never a real employee identity without coordination.
2. Confirm identity carry and the portal matrix first.
3. Open the MFA management page on each portal, for example `/auth/v3/mfa/manage?locale=<lang>`, then `/auth/v3/mfa/setup?locale=<lang>`. Never skip this because the login is federated.
4. Enroll a test TOTP factor.
5. Log out, clear cookies and storage, close the browser.
6. Sign in with the password only. Record whether a TOTP challenge appears.
7. Remove the authenticator, or use a second device without the factor, and try to sign in again.
8. Try every recovery path: recovery codes, email fallback, SMS, self-service reset, support reset, lost-authenticator flow.
9. Try to remove or replace the factor without the old factor.
10. Repeat on every portal and tenant. Record whether the factor is per portal or shared.
11. Record the exact state: factor present, challenge required, recovery available, admin reset required.

### Permanence test

A lockout is permanent only when:

- the holder cannot remove the factor with email or password;
- no recovery code works or none was issued;
- no self-service reset exists;
- an administrator must intervene;
- the factor survives logout, password reset and a fresh login.

A lockout is not permanent when email recovery, a recovery code, or an unauthenticated reset removes it.

### CVSS 10.0 conditions

Claim 10.0 only when all of these are demonstrated:

- `AV:N`, `AC:L`, `PR:N`, `UI:N`;
- `S:C`, because the identity service changes the support portal and its tenants;
- `C:H`, because the claimed identity reads tickets or documents;
- `I:H`, because the attacker can act as the identity;
- `A:H`, because the holder is permanently locked out;
- no mailbox proof and no self-service recovery.

Vector: `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H` = 10.0.

If the finding is lockout only, use `C:N/I:N/A:H` and do not claim 10.0. If the attacker keeps access while the holder loses it, confidentiality, integrity and availability all apply.

### Evidence

Capture:

1. the enrollment page and the enrolled factor;
2. logout and the fresh login challenge;
3. the failed recovery attempt;
4. the admin-reset requirement;
5. the same state on every portal that shares the identity.

### Reporting

Titles:

- `Persistent TOTP Enrollment Enables Permanent Account Lockout in Zendesk`
- `Unverified Identity Claim and Persistent TOTP Cause Cross-Tenant Lockout`

Impact:

1. C-level: a real holder can lose access to support, and the attacker keeps it.
2. Technical: the factor persists without mailbox proof and cannot be removed without the factor.
3. Consequences: availability, identity takeover, cross-tenant scope, admin reset cost.

Do not enroll a factor on a real employee without coordination. The test itself can lock the holder out.

## THE TOTAL KILL

The complete finding is one chain, repeated across high-value employee addresses.

1. **Take a real employee address.** A named person from support, security, billing, operations, or an administrator. Not a role alias if a named person exists.
2. **Set your own password and sign up.** No email verification, so the address is claimed without owning the mailbox.
3. **Inherit the identity and role.** The claim attaches to the existing identity and inherits its agent or administrator role, or its organization scope.
4. **Read the private data.** Every ticket, attachment, CC thread and internal reply the role can see. Dump it to disk and redact for the report.
5. **Enroll TOTP on your authenticator.** The employee has no factor and no self-service recovery, so the account is permanently locked out.
6. **Repeat across five or six high-value employees.** Each one adds data and a lockout.

This is the total kill: confidentiality (private tickets read), integrity (state changed by the claim and the factor), and availability (the real holder is locked out). A single empty carry is not this. Pre-existing tickets under the claimed role are what make it.

An empty request list is not a finding, and a request you created yourself is not proof. The evidence is the pre-existing history attached to a real identity.

## PLAYBOOK B: unverified email change

Use when signup requires verification.

1. **Register with a mailbox you control.** Complete onboarding and verify the address if asked.
2. **Open account settings.** Find the email-change field.
3. **Change to a target or related-domain address.** Try the highest-value form first: a real employee address, then an admin or agent-shaped address, then a related-domain address.
4. **Observe where the code goes.** No confirmation at all is one bypass. A code sent to the old mailbox instead of the new one is another: it proves the old mailbox, never the new address, and the new domain is still accepted. Record which mailbox received it.
5. **Open the support host in the same session.** Check `/requests`, `/requests/ccd` and `/requests/organization`.
6. **Test the old session.** Does the old address still work? Does the new address receive password resets? That decides whether the identity persists.
7. **Repeat the change.** Use at least five high-value addresses, each in a clean session.

## PLAYBOOK C: blocked target domain, related-domain route

Use when the target rejects `@target.tld`, says "use your company email", or silently refuses the domain at signup.

1. **Confirm the block.** Try one target-domain address. Record the exact error: domain not allowed, use a company address, invalid email, silent redirect, or no account.
2. **Build the related-domain list.**
   - parent organization, holding company, subsidiary, acquisition and legacy brands from the about, legal and investor pages. The acquirer domain often passes when the brand domain is filtered;
   - privacy policy and terms contacts, including `privacy@`, `dpo@`, `legal@` and the domain that receives them;
   - partner, reseller, integration, marketplace and retailer domains;
   - support, help, docs, status and community domains;
   - SPF includes, MX hosts, certificate SANs and WHOIS organisation.
3. **Register with any local part on a related domain.** Start with `anything@related-domain.tld`, then a role alias, then a real employee shape. Do not reuse the target-domain address.
4. **Check identity carry.** If the related-domain account reaches the Guide, continue exactly as Playbook A.
5. **If the related domain is also blocked, use its real employee addresses.** A partner or acquisition company often has weaker domain filtering than the parent.
6. **Record the route.** Note which domain was blocked, which was accepted, and which view opened. The finding is the domain-trust gap, not the blocked attempt.
7. **Repeat with at least two related domains.** One accepted domain proves the route; two prove the pattern.

## PLAYBOOK D: alias and normalisation

Use when the target and the related domains both block the obvious address.

1. Test the exact employee address first; it is the strongest form.
2. Try plus-addressing: `user+tag@domain`.
3. Try case: `User@`, `USER@`, `uSer@`.
4. Try dot and separator variants where the mail system allows them.
5. Try the quoted local part and the trailing-dot domain.
6. Try IDN and punycode forms of the domain.
7. Record which form attaches and which creates a separate identity. The form that attaches is the proof.

### Related-domain matrix

Record one row per route:

```text
target_domain	related_domain	source	signup	identity_carry	view	result
```

The result values are `accepted`, `blocked`, `user`, `agent`, `admin`, `organization`, `ccd`, `own-only`.

## EMAIL VERIFICATION BYPASS

When signup or email change asks for a verification link or a code, the identity work is not over. Verification is often enforced on the client, or enforced once and not again. Run the fast five first, then the deeper classes. Record every attempt in `$O/zendesk/verification.tsv`.

### The fast five

Run these before anything else on every new verification surface.

1. **Client-side verify.** Submit a wrong code and keep the network log open. If the page advances, or the activation call returns `200`, verification is cosmetic and the account is active.
2. **Response manipulation.** Intercept the verify response, change a failure body to success, then load a gated route. If the gated route renders, the server trusted the client state.
3. **Flag tampering.** Set `verified`, `is_verified`, `email_verified` or `kyc_status` in the JSON body, a cookie, or local storage, then call the API. Accepted means mass assignment or a trusted client flag.
4. **IDOR on the verification object.** Fetch your status object, then the next id. A `200` on another user's object leaks state and proves the object is not scoped.
5. **Alias collapse.** Register `victim+x@`, dotted or case variants. If each variant is a separate verified account while the mailbox is one inbox, the uniqueness model is broken.

### Client-side logic flaw (the strongest single bypass)

The most common paid pattern is a verification step that the client performs and the server trusts.

1. Request the code, enter a wrong value, and watch whether the UI advances anyway.
2. Inspect the front end for the activation call. Call the activation endpoint directly, without the code.
3. Set the client flag, then call the gated API. If it accepts, the server never re-checks.
4. Deep-link to the post-verification route, and post directly to its API, skipping the flow.
5. Load the verification landing page only. If rendering alone marks the account verified, a link scanner or mail bot can activate it without a human.
6. Compare the response body of a correct and a wrong code. A wrong code that returns `200` with a `false` field, or an empty `200`, is the flaw.

### Email-change verification goes to the old mailbox

A common variant: the account settings form accepts a new address, then sends the code to the old mailbox instead of the new one. The user proves control of the old mailbox, never the new address, and the new domain is still accepted.

1. Start with a mailbox you control and complete the initial signup and verification.
2. Open account settings, for example `/partner/<id>/account/settings`, and change the email to a target, parent or related-domain address.
3. Record exactly where the code arrives: old mailbox, new mailbox, both, or none.
4. If it arrives at the old mailbox, enter it and confirm the change. The new address is now trusted without any proof of ownership.
5. Complete any fields the app requires to persist the change, such as username, display name or bio. Some apps silently drop the change until the profile is complete.
6. Open the support portal in a new tab with the same session and read `/requests`, `/requests/ccd` and `/requests/organization`.
7. Test with a parent-organization address, not only the target domain. An acquirer or holding company domain often passes where the brand domain is filtered.

A code sent to the old mailbox is proof of the old mailbox only. Treat a new-address acceptance that never reaches the new mailbox as a bypass.

### OTP and challenge binding

- Cross-submit account A's code into account B's session. An unbound code verifies any account.
- Use a login or reset code at the verify endpoint. Purpose-agnostic codes mint verified state.
- Request a code, change the address, then submit the old code. A dangling challenge is address-change confusion.
- Fire at the expiry boundary, then replay a used code and a resent code.
- Try case, length truncation, leading and trailing whitespace, and unicode forms of the same code.

### Token tests

- Replay a used or an expired link. Resurrection breaks the lifetime model.
- Compare two tokens: same prefix, same timestamp shape, or sequential values point to weak generation.
- Load the link, then a controlled third-party resource, and read the Referer for the token.
- Mint a fresh link with a controlled `Host` or `X-Forwarded-Host`. If the domain in the link changes, it is poisonable.
- Use a signup token at reset, and a reset token at verify. Token purpose crossing is a bypass.

### Delivery as proof

- Non-bounce or a delivery receipt treated as ownership. No open, no click, still verified.
- Catch-all domain: any local part is accepted, so a non-owner passes.
- Suppression or unsubscribe, then complete signup. Suppression mishandled as proof.
- DNS timeout, mail-provider delay, or a verification-service outage. Record whether the flow fails open.

### Surface divergence

Fire the same blocked-domain address through every surface:

- web signup, mobile API, public API, invite, bulk import, SCIM, legacy API version, passwordless and magic link.

One unfiltered route is the bypass. A single divergent surface is the finding.

### Normalisation

- plus addressing, dot trick, case in local and domain;
- unicode NFC versus NFD, IDN A-label versus U-label;
- length truncation in the database, duplicate `email=` parameters, comment syntax, quoted local part, control characters.

Record the exact form that attaches. The form that attaches is the proof.

### Verification matrix

```text
surface	address	verify_mode	attempt	result	gated	notes
```

Result values: `active`, `pending`, `bypassed`, `blocked`, `fail-open`, `duplicate`.

### Two-account discipline

Prove every bypass against a second owned account or against target data, never self-only. A control account with no bypass rules out a cache, a stale page, or a single lucky session.

## REAL EMPLOYEE IMPERSONATION

The strongest identity is a real employee, not a role alias. This is the part that turns a ticket view into an agent or admin view.

1. **Find exact employee addresses.**
   - `theHarvester -d "$T" -b all -f "$Z/harvester"` for public addresses;
   - `curl -s "https://$T/privacy"` and `curl -s "https://$T/security"` for privacy, DPO and security contacts;
   - public team, leadership, press and author pages;
   - privacy policy, security page, support page and legal notices;
   - conference bios, PDF metadata, git commits and package manifests;
   - partner and acquisition company pages;
   - operator-supplied email list.
2. **Pick by value.** Prefer an address whose role is public: support lead, community manager, security contact, billing owner, administrator, developer.
3. **Register the exact address.** Do not add a plus tag on the first attempt. Record whether the response is `USER_EXISTS`, `ATTACHED`, a new user, or a silent 200.
4. **If the account already exists, use the email-change flow.** Change your verified mailbox to the exact employee address and observe whether the account attaches to the existing identity.
5. **Compare identity before and after.** Record uid, display name, organisation, roles and groups. Attachment means the new enrollment inherits the existing identity; a separate row means it did not.
6. **Check what only the employee shape unlocks.** Requests, CC'd requests, Organization requests, agent panel, CSV export, attachment download, user directory.
7. **Check reset ownership.** Trigger a password reset for the employee address. Does it land in the attacker mailbox, the victim mailbox, or nowhere? That decides whether the identity persists.
8. **Repeat with two or three real employees.** At least one admin or agent-shaped employee if the public pages expose one.

Do not treat a role alias as equivalent. A real employee address is the strongest evidence of identity attachment.

## IDENTITY SOURCING

The operator can supply the target domain, related domains and an email list. Use them first, then extend with `osint-footprint`.

Operator inputs:

```text
$O/zendesk/operator_emails.txt      one address per line
$O/zendesk/operator_domains.txt     one related domain per line
$O/zendesk/operator_target.txt      optional target domain override
```

Merge operator and OSINT sources without duplicates:

```bash
cat "$Z/operator_emails.txt" 2>/dev/null > "$Z/identities.txt"
grep -rhoE '[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+' "$O/osint" 2>/dev/null >> "$Z/identities.txt"
sort -u "$Z/identities.txt" -o "$Z/identities.txt"
```

Generic address tiers, substitute the target domain:

| Tier | Addresses | Why |
| 1 | `security@`, `support@`, `privacy@`, `info@`, `legal@`, `sales@` | core openers, near-universal |
| 2 | `dpo@`, `compliance@`, `abuse@`, `bug-reports@`, `src@` | security and compliance |
| 3 | `contact@`, `hello@`, `help@`, `helpdesk@`, `enquiries@`, `office@` | front door, forward into the org |
| 4 | `marketing@`, `press@`, `billing@`, `admin@`, `hr@`, `webmaster@`, `postmaster@` | departmental |
| 5 | `abuse@`, `hostmaster@`, `postmaster@`, `webmaster@`, `noreply@` | RFC 2142 infrastructure, almost always exist |
| 6 | `first.last@`, `first@`, `f.last@`, `first_last@`, `ceo@`, `cto@`, `ciso@` | employee and executive shapes |

How to fetch more, in order:

- **Method A, public pages.** Scrape `/security`, `/.well-known/security.txt`, `/privacy`, `/terms`, `/legal`, `/impressum`, `/press`, `/about`, `/contact`, `/careers`, `/dmca`. Handle `name (at) target (dot) com` obfuscation. Record which URL yielded which address.
- **Method B, DNS and WHOIS.** `dig +short MX` for the mail provider, `TXT` for SPF includes and SaaS tokens, `_dmarc` for `rua` and `ruf` inboxes, `whois` for registrant contacts when not redacted.
- **Method C, certificate transparency.** `crt.sh` for the subdomain inventory, then probe each host for its own security.txt or contact page.
- **Method D, employee discovery.** Site search on a professional network for security, IT, CTO and CISO roles, then derive name shapes and test each. Cross-check with the company site bios.
- **Method E, ask the operator.** Bring the target, the methods tried and the specific gap. The operator may supply prior addresses, named staff or vendor inboxes.

OSINT sources to merge with the tiers:

- real employee addresses from public pages, documents and commits;
- role aliases from the tier table above;
- parent organization, subsidiary, acquisition, partner and legacy domains from MX, certificate SANs, privacy pages and public references;
- one fabricated local part at the target domain to test non-existent addresses;
- one free-mail address as the control.

Order the list by value:

1. real employee address, especially an admin or agent shape;
2. admin or agent role alias;
3. privacy-page, partner or acquisition domain address;
4. ordinary role alias;
5. free-mail control.

Test a tier 1 or 2 role alias first only after Method B confirms the domain has live mail. Do not spray an unconfirmed domain and drown the signal in bounces.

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
| Signup | Is email ownership verified? | none, link, OTP, blocked |
| Verify mode | Is the check client-side, server-side, or absent? | client, server, absent, fail-open |
| Verify bypass | Which class bypassed the check? | none, flag, response, idor, alias, token, surface |
| Domain route | Is the target domain blocked while a related domain passes? | target blocked, related accepted, both blocked |
| Attachment | Does an employee address attach to an existing identity? | new, attached, existing, unclear |
| Email change | Is the new address verified? | none, new only, old only, both |
| Change verify target | Where does the change code arrive? | old mailbox, new mailbox, both, none |
| Session | Does the product session reach Guide? | carried, not carried, partial |
| Organization | Does the domain map to an organization? | yes, no, pending |
| Role | Is an agent or admin role minted? | user, agent, admin |
| Persistence | Does the identity survive reset and logout? | yes, no, unclear |

A finding needs at least three positive layers: the identity is accepted, the session reaches Guide, and Guide shows another identity's data.

## LOOP MATRIX

Record one row per identity and view:

```text
email	class	domain_route	portals	attachment	signup	session	my_requests	ccd	organization	admin	screenshots	notes
```

The loop is complete when:

- five high-value identities are tested;
- every portal is tested with at least one identity;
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
portals.tsv        portal, tenant, identity carry, ticket views
verification.tsv   surface, address, verify mode, attempt, result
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
11. each additional portal with the same session and the same identity;
12. the TOTP enrollment page, the enrolled factor, logout, the locked-out login, the failed recovery attempt and the admin-reset requirement;
13. repeat for at least five identities, including the admin-shaped identity.

Redact in the report, keep the raw evidence in the target folder. The screenshots must be real browser captures of the exposure, not a rendered mock.

## IMPACT AND SEVERITY

| Evidence | Severity |
|---|---|
| Organization-wide requests visible from a new external identity | High to Critical |
| Admin or agent panel reachable from a real employee or admin-shaped identity | Critical |
| Real employee address attaches to an existing identity and inherits a staff role | Critical |
| One registration carries the same identity into two or more Zendesk portals or tenants | High to Critical |
| TOTP enrollment persists after logout and locks the real holder out | High |
| TOTP lockout is permanent and the identity also reads multi-tenant data or admin views | Critical, up to 10.0 |
| TOTP factor is per portal and the holder loses every portal at once | High to Critical |
| Target domain blocked but a related company domain reaches the portal | High to Critical |
| Email verification bypassed by a client-side flaw, flag tampering or response manipulation | High to Critical |
| Verification bypass exists on one of several signup surfaces | High |
| Verification link or code is replayable, unbound or purpose-agnostic | Medium to High |
| Email change code goes to the old mailbox and the new domain is accepted | Medium to High |
| Old-mailbox bypass plus organization-wide or admin view | High to Critical |
| CC'd tickets from other identities visible | High |
| Carried session but My requests and CC'd are empty | Candidate, not a finding |
| Self-created request visible in My requests | Setup only, not a finding |
| Pre-existing real request visible in My requests | Medium to High |
| Pre-existing tickets, CC threads or attachments from another identity visible | High |
| My requests and CC'd both populated for the claimed identity | High |
| Only own tickets visible | Low to Medium |
| Registration accepted but no ticket view | Informational |
| No identity carry | Not a finding |

Quantify:

- number of tickets and organizations visible;
- data classes in the sample: PII, financial, legal, attachments;
- whether CSV export or attachment download works;
- whether the identity persists after logout or reset;
- whether the TOTP factor persists and which recovery paths remove it;
- whether the lockout is per portal or shared across tenants;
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
- `Blocked Target Domain Bypassed Through Acquisition Domain in Zendesk Support Portal`
- `Real Employee Email Attachment Grants Agent Access in Zendesk`
- `One Signup, Two Support Portals: Cross-Tenant Identity Carry in Zendesk`
- `TOTP Enrollment Persistence Locks Out the Legitimate Zendesk User`
- `Client-Side OTP Verification Bypass Grants Full Support Portal Access`
- `Email Verification Bypass on One Signup Surface Exposes Support Requests`
- `Email Change Verified Against the Old Mailbox Grants Support Portal Access`

Summary backbone:

1. Plain: anyone can claim a staff-shaped address and read support requests that are not theirs.
2. Technical: the signup or email-change flow does not verify ownership, the target or a related domain is accepted, the product session is accepted by Zendesk Guide, and the domain mapping grants the organization or agent scope.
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

## FIELD LEARNINGS

These come from live runs and save time on the next target.

### Finding the SSO handoff

- After login on the brand identity, the Zendesk session is not always established by returning to `/hc/`. Look in the account area for the link that names Zendesk, messages or help, and load it.
- On Shopware the handoff is `/account/zendesk`. The generic bridge is `/account?brand_id=<id>&locale_id=<n>&return_to=<requests>&timestamp=<t>`.
- Load the handoff, wait for the redirect to the support host, then read the views. Skipping the handoff leaves you on the store account page with no tickets.

### Login before signup

- Try sign in first with the known password. Only sign up when sign in fails. Some addresses already exist, and signup is rejected or creates a duplicate.
- Pace repeated signups. Many providers rate limit and return 429 after a burst.

### My requests versus CC'd

- CC'd is often richer than My requests. Read `/requests/ccd` even when `/requests` is empty.
- Lists paginate at about thirty. Click Weiter or `rel=next` and count unique ticket links until the list stops growing.

### Attachment download

- Attachments are at `/attachments/token/<token>/?name=<file>`. Download with the authenticated session, not a bare client.
- Some attachments are zero byte or redacted files. Classify before counting them as data.

### Harvest emails, then re-test

- Extract every email from the dumped ticket text, dedupe, and run the identity test on each. Tickets carry requester, CC and partner addresses that are not visible on the landing page.

### Map the security owners

- A security or vulnerability ticket carries the CC list of the people who handle it. Read those names and addresses. They are the high value identities and the likely agents.
- Watch for agency domains in security threads. An external address on a security CC list is often the outsourced IT or security partner. Test it with the agent signal below.

### Agent versus customer signal

- `/agent` returning `Zugriff verweigert` or `Access Denied` means an end user.
- `/agent` redirecting to `/auth/v3/signin?role=agent` means an agent account exists for that email. The customer password does not open it, but the redirect itself proves the email is staff.
- Use this to rank claimed addresses even when the agent panel stays closed.

### Cross brand trust

- A sister or parent domain on the same identity provider returns its own tickets. Test at least one related brand address and record the count.

### Automation notes

- Accept the cookie banner before interacting, or clicks time out.
- Wrap navigation in retries. Long runs see transient network errors.
- One clean context per identity. Never reuse a cookie jar between identities.

### Evidence dump convention

- Save the full thread text per ticket as `tickets/<email>/ticket_<id>.txt`.
- Flatten attachments into one folder with the email folder as prefix, and keep screenshots in a separate folder.
- Redact personal data only in the report, keep raw evidence on disk.

## GATES (routing, never decorative)

| Gate | Signal | Action |
| A | No Zendesk CNAME or `/hc/` path | confirm the desk platform; do not force the pattern |
| B | Signup requires verification | switch to Playbook B; test email change |
| C | Email change requires verification | test alias, plus-address, case, dots, subsidiary and IDN forms |
| D | Session does not reach Guide | test SSO cookie scope, host variants and a fresh login |
| E | Only own tickets visible | try role aliases, employee-shaped address and admin identity |
| F | Organization view empty | check membership, pending invite and domain verification state |
| G | Admin panel reachable | capture panel, CSV control and one ticket; escalate severity |
| G1 | back on the store page after login, no tickets | load the SSO handoff, for example /account/zendesk |
| G2 | /agent redirects to /auth/v3/signin?role=agent | email is staff, rank it high |
| G3 | 429 on signup | pace repeated signups |
| H | Fewer than five identities or twenty screenshots | continue the loop |
| I | Same root cause on several paths | one report, alternate paths in the body |
| J | target domain is blocked at signup | run Playbook C, build the related-domain list |
| K | a real employee address exists | test exact address, attachment, role and reset ownership |
| L | operator supplied emails or domains | merge first, label source, then extend with OSINT |
| M | more than one Zendesk portal or tenant exists | test every portal with one registration, record the matrix |
| N | one registration carries identity to two or more portals | escalate; capture one signup and each portal view |
| O | MFA management page reachable | open /auth/v3/mfa/manage and /auth/v3/mfa/setup, enrol on the claimed identity, show the lockout |
| O2 | customer login is federated | still check /auth/v3/mfa/manage; Zendesk MFA is separate from the SSO bridge |
| P | TOTP persists after logout | test recovery and permanence before claiming lockout |
| Q | no self-service recovery and admin reset required | escalate; check CVSS 10.0 conditions |
| R | lockout is the only impact | use an availability-only vector, not 10.0 |
| S | verification exists | run the fast five before assuming it is enforced |
| T | wrong code advances the UI | treat as client-side flaw; call the activation endpoint directly |
| U | a flag field exists in JSON, cookie or storage | tamper it, then call the gated API |
| V | several signup surfaces exist | fire the same address through each, look for divergence |
| W | link or code is reused or expired | test replay, purpose crossing and Referer leak |
| X | change code arrives at the old mailbox | treat as new-address bypass; open the portal in a new tab and read the views |
| Y | only own and CC'd requests are visible | add organization and admin identities, or this lands as informative |
| Z | requests and CC'd views are empty, or only show your own created request | claim an address with pre-existing history; do not file a self-created read-back |

## PITFALLS

- A support page that shows only the actor's own tickets is not organization-wide exposure.
- A Zendesk 200 with a login shell is not a session carry; compare body and redirect.
- Reusing one browser profile across identities hides the real result.
- A free-mail signup that works proves registration, not identity trust.
- An admin address that is not actually an agent proves nothing; verify the role.
- A domain wildcard in scope does not prove a subsidiary email is trusted; test the domain.
- A blocked target domain is not a dead end; acquisition, partner and privacy-page domains often pass.
- A role alias is not a real employee; attachment and role inheritance are the strongest evidence.
- An exact employee address may already exist; compare uid, role and reset destination before calling it a new account.
- Testing only the first portal misses the multi-tenant carry; enumerate every brand and locale.
- Enrolling TOTP on a real employee identity can lock the real holder out; use the test identity.
- Do not assume TOTP is unavailable because the customer login is federated. Zendesk MFA sits at `/auth/v3/mfa/manage` and `/auth/v3/mfa/setup` on the Zendesk host, independent of the SSO bridge.
- A TOTP challenge is not a permanent lockout until every recovery path is tested.
- Do not claim 10.0 on lockout alone; 10.0 needs confidentiality, integrity and availability together.
- CSV export visible but broken is not download access; capture the downloaded file.
- A verification screen is not a verification check; test whether a wrong code advances the flow.
- A verification link that loads is not a human check; a mail bot or scanner can activate it.
- A blocked domain at one surface is not blocked at all surfaces; test mobile, API, invite and import.
- An OTP that works is not bound to the account until A's code is tried in B's session.
- A code sent to the old mailbox proves the old mailbox, not the new address; call it what it is.
- The parent or holding company domain is part of the related-domain route; test it before aliases.
- Own and CC'd requests alone can triage as informative; show organization-wide or admin scope, or say clearly why it matters.
- Do not include customer data in the final report beyond the redacted sample.

## OUTPUT

```text
$O/zendesk/desks.tsv
$O/zendesk/views.tsv
$O/zendesk/portals.tsv
$O/zendesk/verification.tsv
$O/zendesk/identities.tsv
$O/zendesk/registration/
$O/zendesk/screenshots/
$O/zendesk/tickets/
$O/zendesk/outreach.tsv
$O/zendesk/routes.tsv
$O/zendesk/harvester.json
$O/zendesk/findings/
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request and a response and a control.** Without the control that rules out the benign explanation, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS. Never let an inference inherit the label of an observation.
3. **A 200 is not success.** Parse the body. An error body, a silent discard or an empty list is a failure, and many APIs return 200 with all three.
4. **Minimum proof.** One record plus a count, never a bulk extract, never another tenant's data beyond what proves the class.
5. **No impact, no finding.** If it cannot chain to an asset and cannot demonstrate a consequence, it is a note, and notes do not go in the report.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| engine state | `state/params.txt`, `urls/`, `mine/` | the injectable parameter surface |
| vault | `Overview.md`, prior injection findings, `Chains/` | what was tried and what fired |
| JS and source | handlers, route tables, bundles with source maps | where the value is consumed |
| error bodies | full stack traces, verbose errors, DB/ORM hints | the parser and the engine |
| WAF notes | blocked payload log | which filter shape is already known |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Find identity-trust failures in Zendesk-backed support portals.

**It does not:** escalate, chain, prove or report. Those belong to the skills below, and a confirmed result must leave this skill immediately.

| If you need | Load |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| the same shape should be checked elsewhere | `hunt-variant` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| too many weak leads to rank | `impact-first` |
| something untested is suspected | `what-did-imiss` |

## AGGRESSION HOOK

Do not stop at the first true statement. Ask what the primitive fails to do, who consumes the artifact, and what asset is one hop out. Escalate before you report.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/zendesk-hunt/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.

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

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `zendesk-report` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
