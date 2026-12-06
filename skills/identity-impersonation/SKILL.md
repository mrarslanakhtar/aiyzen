---
name: identity-impersonation
description: "Identity impersonation and helpdesk/SSO identity-trust abuse, built from 7 years and 93 filed reports (61 H1 + 32 Bugcrowd, 40+ programs): Ticket Trick (unverified signup -> org-wide support tickets), SSO/IdP domain trust, email alias/parser confusion, password-reset rerouting, dangling-CNAME brand takeover, typosquat/homograph and SPF/DMARC spoof proof. Tools: dnstwist, sherlock, blackbird, social-analyzer, maigret, ghunt, holehe, dig, curl, whois. Use when a target runs Zendesk/Freshdesk/ServiceNow/Jira SM, SSO signups, or brand protection. 中文触发词：身份冒用、工单泄露、Ticket Trick、SSO绕过、邮箱伪造、仿冒域名、品牌保护"
version: 3.2.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# identity-impersonation (v3 — corpus-grounded)

## MISSION
Become the target: its support desk, its SSO, its mail domain, or its brand. Impact is measured in **someone else's tickets, sessions, or money**, not in a parked lookalike domain.

## WHAT ACTUALLY PAID (your corpus)

61 H1 reports / 40 programs + 32 Bugcrowd submissions. Title distribution: **36 auth, 15 support, 10 SSO, 8 ticket** — the money is in the identity-trust chain, not in typo domains:

| Case | Sector | Pattern | Outcome |
|---|---|---|---|
| Case A | developer platform | Keycloak signup `client_id=sonatype.zendesk.com`, **no email verification** → Zendesk *Organization requests* | resolved/paid |
| Case B | SaaS vendor | signup with `@<target>` → `/hc/en-us/requests/ccd` (CC'd tickets) | high |
| Case C | travel marketplace | `@booking.com` / subsidiary email → `/requests/ccd` "My requests / CC'd" | medium |
| Case D | IT management SaaS | no verification → internal dashboards + tickets + legal docs | critical |
| Case E | link shortener | unrestricted SSO signups → support portal access | resolved |
| Case F | financial platform | dangling CNAME `ads.<target>` → **full brand impersonation**, CVSS 9.3 | critical |

Rule of thumb from the corpus: **a public signup that trusts an unverified email is a P1/P2 the moment the support portal shows org-wide tickets.** A registered typo domain with no mail and no content is P4.

## IRON RULES
1. **Identity trust > phishing kits.** Test signup → portal, not credential harvesting.
2. **Only mailboxes you control.** Never mail employees; delivery proof goes to your own inbox.
3. **One ticket sample, then stop.** Read the minimum needed (1-2 tickets, redacted) to prove org-wide exposure.
4. **Registration ≠ impact.** No portal access, no MX, no content → P4, log and move on.
5. **Corpus titles pay.** Frame as "Authentication Bypass using Ticket Trick", "Unrestricted SSO signups allowing access to support portal", "Confidential Support Tickets Exposure".
6. **Read the client_id.** The registration URL usually names the downstream app (`...zendesk.com`, `...support`, `...help`); that is where the identity is spent.
7. **Check claims at token exchange, not at registration.** Registration may return an empty role set; roles are minted later from the login domain. Decode every stage.

## DEPTH CONTRACT
- **L1** brand → **L2** helpdesk/SSO endpoints → **L3** unverified identity → **L4** portal session → **L5** org-wide tickets / admin CSV → **L6** downstream data (customers, invoices, secrets).
- Exit: each of the 5 playbooks below marked `tested`, `n/a + reason`, or `blocked + evidence`.

## TOOL MAP (verified)
| Purpose | Command |
|---|---|
| permutations | `dnstwist --registered -f json D`; `dnstwist --registered -f list D` |
| DNS/mail posture | `dig +short MX D`; `dig +short TXT D`; `dig +short TXT _dmarc.D`; `dig +short TXT default._domainkey.D` |
| certificates on lookalikes | `curl -s "https://crt.sh/?q=%25.$X&output=json" \| jq -r '.[].name_value'` |
| accounts | `sherlock BRAND -o out.txt --print-found`; `blackbird -u BRAND --csv`; `social-analyzer --username BRAND --metadata --output json` |
| person pivot | `maigret USER -a --with-domains` |
| email intel | `holehe EMAIL --only-used -C`; `h8mail -t EMAIL -c cfg.ini`; `ghunt email X@gmail.com` |
| helpdesk fingerprint | `curl -sk -o /dev/null -w '%{http_code} %{url_effective}\n' https://D/hc/ https://support.D/ https://help.D/` |

---

## PLAYBOOK A — Ticket Trick (the corpus's #1 P1)

**A1. Find the desk and its identity model.**
```bash
D=target.tld
for h in "$D" "support.$D" "help.$D" "desk.$D" "servicedesk.$D"; do
  printf '%s ' "$h"; dig +short CNAME "$h" | tr '\n' ' '; echo
done
curl -sk -o /dev/null -w '%{http_code}\n' "https://$D/hc/en-us/requests"
```
Signals: `*.zendesk.com` / `zdassets.com` / `freshdesk.com` / `kayako.com` / `intercom.help` / `service-now.com` / `atlassian.net` CNAME, `/hc/` paths, `?client_id=...zendesk.com` on the registration URL (Keycloak pattern from Case A).

**A2. Locate the identity entry point.** Registration/SSO URLs seen in corpus:
`/signup`, `/register`, `/auth/realms/<realm>/login-actions/registration?client_id=<brand>.zendesk.com`, `/authorize?...`, `/join`, `/partners/signup`.

**A3. Test unverified identity (one address per domain, minimal repeats).**
Try in this order and record which are accepted without mail loop:
```
anything@target.tld            # does it accept non-existent local parts?
target.tld@attacker.tld        # parser splits on last @ vs first @
anything@sub.target.tld        # wildcard/legacy domain trust
user+tag@target.tld            # sub-addressing normalisation
"user@target.tld"@attacker.tld # quoted local part
```
**A3b. Admin/role aliases** (corpus used `billingsupport@<target>`): `admin@`, `billing@`, `support@`, `security@`, `privacy@`, `it@` — these become CC targets for future tickets.

**A4. Portal-side proof (the actual vuln).** After login, hit every Zendesk view:
```
/hc/en-us/requests              # My requests
/hc/en-us/requests/ccd          # Requests I'm CC'd on   (SaaS vendor/Booking)
/hc/en-us/requests/organization # Organization requests  (developer platform — org-wide)
/hc/en-us/organizations         # org membership / other users
```
Also try `?sort_by=updated_at`, `/requests/<id>`, `/requests/new`, attachment download, comment POST (only if policy allows; otherwise read-only proof).

**A5. Escalation conditions.** Org view visible → count tickets + capture 1 redacted sample. Admin/agent UI or CSV export reachable → stop, screenshot the export button + one row, do not download bulk.

**A6. Evidence set.** signup request/response (no verification), portal URL + ticket count, one redacted ticket with id/thread, identity used (`x@target.tld`), timestamp. Mitigation line from corpus: enforce one-time verification or block `@target.tld` signups.

---

## PLAYBOOK B — SSO / IdP domain trust
1. Map IdP: `/auth/realms/*` (Keycloak), `/oauth2/`, `login.microsoftonline.com/<tenant>`, `*.okta.com`, `accounts.google.com`.
2. JIT provisioning test: register with target-domain email, observe whether account is created and auto-linked to the org/tenant.
3. Domain-capture / invite test: invite `x@target.tld` from a test tenant → accept through the target IdP.
4. SAML: `NameID` = email; check whether SP trusts NameID domain without signature/audience validation (pair with `hunt-saml`).
5. Impact gate: session lands in target workspace/portal → P1; only a "registration accepted" → P3.

## PLAYBOOK C — email parser / alias confusion
Find where the app **displays or trusts** an email: profile, invite, ticket requester, billing. Then test normalization differences (`A@` vs `a@`, dots, `+tag`, `target.tld@attacker.tld`, trailing dot, IDN) to reach a second identity or an admin alias. Success = access to data bound to another address, not merely a duplicate account.

## PLAYBOOK D — password reset / magic link rerouting
1. Register lookalike domain with working MX (catch-all).
2. In target app set contact email to victim-shaped address on **your** domain (`ceo@target-corp.co` where `.co` is yours) if the UI allows unverified contact changes.
3. Trigger reset/magic link → mail lands in your catch-all → prove the token/link works.
4. Or exploit reset to an **alias that already routes** to you (sub-addressing) — corpus pattern: identity built on email, ticket CC future-tense.

## PLAYBOOK E — brand impersonation & spoof
1. **Dangling CNAME first** (corpus Case F): `dig CNAME ads.D` → unclaimed provider (`pageserve.co`, `instapage`, `herokudns`, `vercel-dns`, `s3`, `github.io`). If claimable → host a benign proof page, do **not** phish; screenshot DNS + claimed page + impact (brand, CVSS 9.3 style).
2. **Permutations:** `dnstwist --registered -f json D`; filter by MX + HTTP.
```bash
jq -r '.[] | select(.dns_a!="" or .dns_mx!="") | [.domain,.dns_a,.dns_mx] | @tsv' out.json
```
3. **Homograph/IDN:** check punycode rows, certificate issuance on lookalikes via crt.sh, and `whois` creation date (fresh = higher risk).
4. **Spoof proof:** `dig TXT _dmarc.D` = `p=none`/missing + SPF `~all`/missing + DKIM absent → send a test to **your own** mailbox from `ceo@D` via an open relay/legit SMTP, save `Received` headers + inbox screenshot. `p=reject` + aligned DKIM = do not report spoof.
5. **Lookalike accounts:** `sherlock BRAND`, `blackbird -u BRAND --csv`, `social-analyzer --username BRAND --metadata`. Require 2+ signals (brand name in bio, logo, post history) or it is a false positive.

---

---

## FIELD PATTERNS — generalized, NDA-safe (from closed engagements)

Names and domains removed; mechanisms kept. These are the shapes that paid or nearly paid.

1. **Open self-registration on the helpdesk client.** A staff realm or SSO tenant accepts external self-registration on the client whose `client_id` names the support portal. A disposable mailbox plus scripted TOTP yields a working end-user identity. The corporate domain is often the only one refused; every other domain passes. Test the inverse filter.
2. **Unverified corporate-email registration exposes organisation requests and attachments.** The Ticket Trick reproduces across stacks (helpdesk view in one, IdP client feeding a help centre in another). Same weakness, different implementation; test both stacks.
3. **Roles are minted at token exchange.** A registration can return an empty role set while the authorization server mints role claims later from the login domain. Decode the access token, not the registration response. A fresh registration on an existing staff address can attach to that identity and inherit its roles with no password reset.
4. **Domain-bound role mapping differs per authorization server.** One AS accepts external domains and mints claims; a sibling AS refuses them. Compare claims per AS and per login domain; the differential is the finding.
5. **Alias collision.** The exact address of an existing account collides and attaches; `user+tag@` is the working repeat-registration form; case, dots and sub-addressing normalise differently per system. Plus aliases build multiple identities on one mailbox.
6. **Email-to-identity resolver.** An any-token `GET /users?email=<any>` (or the same shape on a user-management service) returns uid, name, phone, alternates and roles. It doubles as a role oracle and a census.
7. **SSO configuration disclosure.** A public `/sso` page leaks the IdP organisation, the OIDC connection and the client list. Read it before registering; it names the tenant and the downstream apps.
8. **Public native OIDC client.** A native client with PKCE and no secret, an ambient SSO session, and `prompt=none` redeem codes and issue offline tokens: a durable identity from a session the user already had.
9. **Forged telemetry identity.** Analytics and telemetry endpoints accept staff identifiers from zero credentials, with no throttle. They confirm which identities exist and are a write channel under the victim's name.
10. **Host-header tenancy.** One signing key serves every tenant and the tenant is chosen by the `Host` header; `X-Forwarded-Host` and absolute-form URLs override it. Cross-tenant replay is accepted on some planes and rejected on others.
11. **Anonymous object write.** Storage buckets often allow `PutObject` bucket-wide while listing and delete are denied; an overwrite flips the read from 403 to 200 and poisons the object. Check write, read-back, delete; the asymmetry is the finding.
12. **Victim trapped in the attacker's account.** A reset or contact-email cycle binds the victim's address to the attacker's identity, so every reset lands in the attacker's mailbox. Prove the loop with one controlled address.

### Token-stage checklist

`register -> verify -> login -> 2FA -> token -> refresh -> introspection`

At each stage record the issued identifiers, role claims, accepted domains, and whether the previous stage's token is accepted. Role and domain differences between stages are where identity bugs live.

---

## NUTSHELL — the signup identity-trust loop (run this first, every target)

1. **Find registration.** Probe `D`, `auth.D`, `accounts.D`, `partners.D`, `id.D` for `/signup`, `/register`, `/join`, `/auth/realms/*/login-actions/registration?client_id=...`, `/authorize`, `/invite`. Read the SSO `client_id` — it names the portal the identity feeds.
2. **Pick identities.** OSINT emails first (`theHarvester -d D -b all`, `holehe`, `maigret BRAND`), then generic role aliases. Use one per alias, minimal repeats:
   `support@ press@ info@ contact@ admin@ billing@ sales@ legal@ privacy@ security@ it@ hr@ jobs@ careers@ marketing@ help@ abuse@ noc@`
   plus one fabricated `anything@target.tld` to test non-existent local parts.
3. **Register with the standing test password.** Always:
   `PW='<lab-password>'`
   (disposable lab password, same across targets — keep this repo private; never reuse on real accounts.)
4. **Log every registration** to `$O/identity/registrations.tsv`:
   `ts  email  endpoint  verification_required  session_cookie_jar  role_seen  notes`
5. **Capture the privilege delta.** Same request, three states:
   `anon` → `@company.com` registration → `employee` (if OSINT gave a real person's address; never the person's own account).
   Record what the `@company.com` identity unlocks that `anon` and `@gmail.com` do not:
   support tickets (`/hc/en-us/requests`, `/requests/ccd`, `/requests/organization`), org members/CSV export, internal dashboards, higher API scopes, hidden nav items, invite/admin surfaces, SSO-linked workspaces.
6. **Replay the session on every host.** Cookies/JWTs are often scoped wider than the app that issued them.
   ```bash
   # same cookie jar against every harvested host, then the identity routes on each hit
   while read -r H; do
     [ -z "$H" ] && continue
     code=$(curl -sk -b "$O/identity/jar.txt" -c "$O/identity/jar.txt" \
       -o /dev/null -w '%{http_code}' "https://$H/")
     printf '%s %s\n' "$H" "$code"
     case "$code" in 2*|301|302|307|308)
       for p in /api/me /account /dashboard /settings /admin \
                /hc/en-us/requests /hc/en-us/requests/ccd; do
         printf '  %s %s\n' "$p" "$(curl -sk -b "$O/identity/jar.txt" \
           -o /dev/null -w '%{http_code} %{size_download}' "https://$H$p")"
       done ;;
     esac
   done < "$O/hosts.txt" | tee "$O/identity/session_replay.tsv"
   ```
   Also test: cookie `Domain=` scope, JWT `aud`/`iss` acceptance on sibling hosts, SSO cookie replay (`*.D`), local/sessionStorage token copied across origins.
7. **Stop rule.** Privilege delta + cross-host replay = the finding. Two redacted tickets max, one working cross-host session max, then write it up.

**Report line that paid before:** "Authentication Bypass using Ticket Trick — signup with `x@company.com`, no email verification, organization-wide Zendesk requests exposed; session replayable on `support.`, `help.` and `api.` subdomains."

---

## FIELD PATTERNS — anonymized distillations (NDA-safe)

Two real engagements (call them **Case A**, **Case B**) produced these. Names, domains, counts and credentials are stripped; the mechanics are what you reuse.

**P1 — Staff-identity self-registration → JIT federation.**
Public signup accepts an arbitrary `@corp.tld` address with no mailbox proof; first login federates it into the production IdP as a just-in-time identity, and the role is derived from the **email domain pattern**, not from an admin grant. Test: register a role alias (`security@`, `sales@`, `press@`, `media@`), complete login, read the token's role claim, then hit an internal API with it. Success = staff-grade role on a mailbox you do not own.

**P2 — Login / email-factor swap without victim interaction.**
Profile "change email" accepts a new primary address (and, in the same flow, the **sole MFA factor is email**) without current-password re-auth and **without control of the old address**. The old login may keep working alongside the new one. Test: change primary → verify new mailbox → re-login through the new address → old password still valid. Check the `+alias` variant too (one mailbox, two identities). Success = account takeover with zero victim action.

**P3 — Role from token, identity from email string.**
Some services trust a legacy token type that **resolves any staff-shaped address** to a profile (e.g. an HS256 token carrying a bare email), so the identity is the string, not the session. Test on every service the same token reaches; compare role claims and data scope per host. Success = staff data resolved for an address you never verified.

**P4 — Ownership claim keyed by bare identifier.**
A claim/registration endpoint binds an object ID (`causeId`, tenant id, account id) to the caller with **no ownership proof and no approval step**, and that binding is what flips an authorization check from `403` to `200`. Test with a low-privilege identity against an orphaned ID; compare body before/after. Then test cleanup: does `DELETE` on the claim work? If not, the claim is permanent. Success = owner-grade reads from a low-priv identity.

**P5 — Multi-realm SSO: one door open, one welded shut.**
Same product exposes a **customer realm** (self-service, free mailboxes accepted) and an **employee realm** (locked at several layers, corporate domain explicitly excluded). Enumerate realms from discovery docs (`/realms/<name>/.well-known/openid-configuration`), then test registration separately per realm and per domain. A `300s` bearer minted by the customer realm may still carry an `aud` the **production API** accepts. Success = self-service identity → production API/dashboard.

**P6 — TOTP enrollment that is not bound.**
Signup emits a TOTP QR from the IdP itself and accepts **any** authenticator secret; "MFA enabled" therefore proves nothing about identity. Test: enroll your own secret, log in, read the session scope. Combine with P5 for a full bearer.

**P7 — Partial provisioning states.**
Account rows can exist in one store while IdP provisioning **fails** (created in the app DB, absent in the IdP). Those rows often keep tokens or roles. Test both stores after signup: directory lookup, token issuance, role assignment. Success = a usable identity the IdP thinks does not exist.

**P8 — Differential registration matrix.**
Not all role addresses behave the same: some are accepted, some refused, some create a row and then fail. Build the matrix per alias, record `accepted | row-only | refused | idp-failed`, and retest after remediation — a fix that blocks one alias often misses the row-only path.

**P9 — Evidence and cleanup discipline (this is part of the finding).**
Log every account created (`address, uid, idp uid, role, token path, claim`), use one shared lab password, pace requests (≈1/s, small concurrency), and write the cleanup obligation into the report. When the engagement ends, stop access and say so explicitly: last request timestamp, corpus location, what was deleted, what was retained.

**Replay rule from Case A:** the same token reached a dozen services — API, BFF, user service, reports, content, media, CDN origin. Replay **every** token against **every** host and note the role and data scope at each. Identity bugs hide in the service that trusts the token, not in the one that issued it.

## RECURSION
- Every lookalike domain that resolves → run Playbook A against it (helpdesk identity of the impersonator is also abuse).
- Every employee handle found → `maigret`/`holehe` → new auth identifiers → Playbook A/B.
- Every helpdesk found on one host → check all hosts (support on `dev-`, `staging-` often unverified).

## SEVERITY (corpus-calibrated)
| Evidence | VRT | Priority |
|---|---|---|
| unverified signup → org-wide tickets / internal comms | Broken Authentication & Session Management | **P1** |
| unverified signup → own-domain tickets only | Broken Authentication | P2 |
| SSO JIT into target workspace | Broken Authentication > SSO | P1-P2 |
| dangling CNAME claimable, brand page hosted | Brand/Subdomain takeover | P1-P2 (CVSS ~9.3) |
| spoofable domain + delivered to inbox, unused | Email Security Misconfiguration | P3 |
| reset token to attacker-controlled lookalike | Account Takeover primitive | P2-P3 |
| registered typo domain, nothing hosted | Brand/Impersonation | P4 |

## EVIDENCE & REPORTING
- Title formula that paid: `Authentication Bypass using Ticket Trick`, `[Brand] Unrestricted SSO signups allowing access to support portal`, `Confidential Support Tickets Exposure`.
- CVSS style from corpus: `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:L/A:N` (9.3) when brand/CIA scope is crossed.
- Include: exact signup URL, identity used, portal path, ticket count, 1 redacted sample, mitigation (verification or domain block).
- Never paste customer PII; redact emails/attachments; say "minimal sample captured to prove scope".

## PITFALLS (measured)
- Zendesk org view only exists when the requester's domain matches a verified organization — that mismatch is the bug; if org view 403s, try `ccd` and `my requests`.
- Keycloak registration accepts `client_id` from the URL — always read it; it reveals which portal the identity feeds.
- `holehe` says "registered", not "authenticated" — never phrase as ATO.
- `dnstwist` needs `--registered`; unregistered permutations are noise.
- Social tools false-positive on generic handles; confirm brand content.
- Do not send spoof test mail to the program's own users; your inbox only.
- A portal that shows only the attacker's own tickets is not a finding — prove another identity's data.

## OUTPUT
```
$O/identity/helpdesk.txt     desk URLs + CNAMEs
$O/identity/signup.txt       signup/SSO endpoints + client_id
$O/identity/portal_proof/    portal response, ticket counts, redacted sample
$O/identity/typos.csv        dnstwist + DNS/MX enrichment
$O/identity/mail_auth.txt    SPF/DMARC/DKIM + delivery headers
$O/identity/accounts.txt     lookalike social accounts with confidence
```
