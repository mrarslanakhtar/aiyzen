---
name: identity-impersonation
part: test
description: "Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: Ticket Trick, unverified signup, identity attachment, domain trust, alias confusion, reset rerouting, dangling CNAME, spoof proof, token replay and tenant confusion. 93-report corpus, 13 playbooks, privilege-delta matrix."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# identity-impersonation: become the identity, then expand

## MISSION
Become the target: its support desk, its SSO, its mail domain, its invite flow, its session or its brand. Impact is measured in **someone else's tickets, sessions, roles or money**, not in a parked lookalike domain. Once one identity path works, expand it across every host, alias and token stage before moving on.

## AGGRESSION DOCTRINE
1. **Identity trust beats phishing kits.** Test signup → portal → role, not credential harvesting.
2. **Minimum proof, then expand.** Two redacted tickets establish scope; the finding grows with every additional view, host and identity that accepts the same session.
3. **Only mailboxes you control.** Never mail employees; delivery proof lands in your own inbox.
4. **Registration is not impact.** No portal, no role, no MX and no content is P4; log it and keep the path armed.
5. **Read the `client_id`.** The registration URL names the downstream app; that is where the identity is spent.
6. **Roles are minted at token exchange, not registration.** Decode every stage; an empty role set at signup proves nothing.
7. **Every identity path is replayed on every host.** The bug lives in the service that trusts the token, not the one that issued it.
8. **No hard stop:** a failed playbook moves to the next identity surface, not to the end of the skill.

## WHAT ACTUALLY PAID (corpus)
61 H1 reports / 40 programs + 32 Bugcrowd submissions. Title distribution: **36 auth, 15 support, 10 SSO, 8 ticket**. The money is in the identity-trust chain, not typo domains.

Programs and report identifiers are anonymized. The mechanisms are the evidence.

| Case | Sector | Pattern | Outcome |
|---|---|---|---|
| A | developer platform | Keycloak signup `client_id=<brand>.zendesk.com`, no email verification, then Zendesk Organization requests | paid |
| B | SaaS vendor | signup with `@<target>` then `/hc/en-us/requests/ccd` (CC'd tickets) | high |
| C | travel marketplace | `@<target>` or subsidiary email then `/requests/ccd` | medium |
| D | IT management SaaS | no verification, then internal dashboards, tickets and legal docs | critical |
| E | link shortener | unrestricted SSO signups, then support portal access | resolved |
| F | financial platform | dangling CNAME `ads.<target>` then full brand impersonation, CVSS 9.3 | critical |

Rule of thumb: **a public signup that trusts an unverified email is P1/P2 the moment the support portal shows org-wide tickets.** A registered typo domain with no mail and no content is P4.

## IRON RULES
1. Identity trust > phishing kits: always finish the portal and token path.
2. One controlled mailbox per alias; no repeated requests after the first signal.
3. Record `accepted | attached | row-only | refused | idp-failed` for every alias and every stage.
4. Never phrase `holehe` output as ATO; "registered" is not "authenticated".
5. Every new host gets the session replay; every new token gets the decode.
6. Every finding names the exact request, the identity used, the portal path and the privilege delta.
7. Cleanup is part of the finding: list accounts created, last access, what was retained.

## DEPTH CONTRACT
- **L1** brand → **L2** helpdesk/SSO endpoints → **L3** unverified identity → **L4** portal session → **L5** org-wide tickets / admin CSV → **L6** downstream data (customers, invoices, secrets) → **L7** cross-host or cross-tenant session.
- **Exhaustion:** every playbook A-M marked `tested`, `n/a + reason`, or `blocked + evidence`; every identity replayed across hosts; every token stage decoded.
- **Re-entry:** new host, new IdP client, new alias form, new token audience, new invite/SCIM flow, new support channel.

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
| token decode | `cut -d. -f2 \| base64 -d 2>/dev/null \| jq .` |

---

## PLAYBOOK A — Ticket Trick (corpus #1 P1)

**A1. Find the desk and its identity model.**
```bash
D=target.tld
for h in "$D" "support.$D" "help.$D" "desk.$D" "servicedesk.$D"; do
  printf '%s ' "$h"; dig +short CNAME "$h" | tr '\n' ' '; echo
done
curl -sk -o /dev/null -w '%{http_code}\n' "https://$D/hc/en-us/requests"
```
Signals: `*.zendesk.com` / `zdassets.com` / `freshdesk.com` / `kayako.com` / `intercom.help` / `service-now.com` / `atlassian.net` CNAMEs, `/hc/` paths, `?client_id=...zendesk.com` on registration.

**A2. Locate the identity entry point.** Probe `/signup`, `/register`, `/auth/realms/<realm>/login-actions/registration?client_id=<brand>.zendesk.com`, `/authorize`, `/join`, `/partners/signup`.

**A3. Test unverified identity (one address per form, minimal repeats).** Record accept/refuse per form:
```
anything@target.tld            # non-existent local part
target.tld@attacker.tld        # parser splits on last @ vs first @
anything@sub.target.tld        # wildcard/legacy domain trust
user+tag@target.tld            # sub-addressing normalisation
"user@target.tld"@attacker.tld # quoted local part
```

**A3b. Role aliases** (the corpus used a billing-support address): `admin@ billing@ support@ security@ privacy@ it@ hr@ legal@ press@ sales@ noc@`.

**A4. Portal-side proof (the actual vuln).** After login hit every view:
```
/hc/en-us/requests              # My requests
/hc/en-us/requests/ccd          # Requests I'm CC'd on
/hc/en-us/requests/organization # Organization requests (org-wide; the only org view)
```
Then try `?sort_by=updated_at`, `/requests/<id>`, `/requests/new`, attachment download, comment POST (read-only proof preferred).

**A5. Expand after first proof.** Count tickets, capture redacted samples, check `ccd` and `organization` for other identities, test attachment download, and replay the session on `support.`, `help.`, `api.` and the apex. Admin/agent UI or CSV export reachable → record the export button and one row; do not bulk-download.

**A6. Evidence set.** Signup request/response (no verification), portal URL + ticket count, 2 redacted tickets with ids/threads, identity used, cross-host replay results, timestamp. Mitigation: enforce verification or block `@target.tld`.

---

## PLAYBOOK B — SSO / IdP domain trust
1. Map IdP: `/auth/realms/*` (Keycloak), `/oauth2/`, `login.microsoftonline.com/<tenant>`, `*.okta.com`, `accounts.google.com`.
2. JIT provisioning: register with a target-domain email, observe account creation and org/tenant auto-link.
3. **Identity attachment:** register the exact address of an existing employee (and `user+tag@`) and check whether the enrollment attaches to that identity — same uid, inherited roles, no mailbox proof — instead of creating a separate JIT row.
4. Domain-capture/invite: invite `x@target.tld` from a test tenant → accept through the target IdP.
5. SAML: `NameID` = email; test domain trust without signature/audience validation.
6. Impact gate: session lands in the target workspace/portal → P1; only "registration accepted" → P3.
7. **Sibling AS diff:** repeat the exchange on every authorization server and client pair; one may mint, another may refuse.

---

## PLAYBOOK C — email parser / alias confusion
Find where the app displays or trusts an email: profile, invite, ticket requester, billing. Test normalization differences (`A@` vs `a@`, dots, `+tag`, `target.tld@attacker.tld`, trailing dot, IDN, quoted local part) to reach a second identity or an admin alias. Success = access to data bound to another address, not merely a duplicate account.

---

## PLAYBOOK D — password reset / magic link rerouting
1. Register a lookalike domain with working catch-all MX.
2. Set contact email to a victim-shaped address on **your** domain (`ceo@target-corp.co` where `.co` is yours) if unverified contact changes are allowed.
3. Trigger reset/magic link → mail lands in your catch-all → prove the token works.
4. Or exploit reset to an alias that already routes to you (sub-addressing).
5. Test token reuse, expiry, IP/browser binding, and whether the old session survives the reset.

---

## PLAYBOOK E — brand impersonation and spoof
1. **Dangling CNAME first** (corpus case F): `dig CNAME ads.D` → unclaimed provider (`pageserve.co`, `instapage`, `herokudns`, `vercel-dns`, `s3`, `github.io`). If claimable, host a benign proof page, do not phish.
2. **Permutations:** `dnstwist --registered -f json D`; filter by MX + HTTP.
```bash
jq -r '.[] | select(.dns_a!="" or .dns_mx!="") | [.domain,.dns_a,.dns_mx] | @tsv' out.json
```
3. **Homograph/IDN:** check punycode rows, certificate issuance, and `whois` creation date (fresh = higher risk).
4. **Spoof proof:** `dig TXT _dmarc.D` = `p=none`/missing + SPF `~all`/missing + DKIM absent → send a test to **your own** mailbox from `ceo@D`, save `Received` headers and inbox screenshot. `p=reject` + aligned DKIM = do not report spoof.
5. **Lookalike accounts:** `sherlock BRAND`, `blackbird -u BRAND --csv`, `social-analyzer --username BRAND --metadata`. Require 2+ signals.
6. **Lookalike content:** repeat Playbook A on every resolving lookalike; the impersonator's helpdesk is also an identity surface.

---

## PLAYBOOK F — enrollment attachment (employee impersonation without mailbox proof)
The highest-yield identity bug in field work: public enrollment accepts an existing employee address, attaches to the existing identity, and mints roles at token exchange.

**Mechanism:** public enrollment → submit staff address with attacker password → server accepts, returns default/empty roles, no verification mail → authorization server mints role claims from the login domain → sibling AS may refuse the same domain.

**Tests:**
1. **Address reuse.** Register an existing staff address; classify `USER_EXISTS`, `ATTACHED`, new user, silent 200.
2. **Verification requirement.** Did mail arrive? Can the flow complete without it?
3. **Claims at exchange.** Decode `email`, `sub`, `roles`, `groups`, `org`, `tenant`; compare to the victim's expected roles.
4. **Privilege delta.** Replay as anon, free-mail, and staff-shaped identity; record what only the staff shape unlocks.
5. **Sibling AS diff.** Repeat on every AS/client pair.
6. **Alias forms.** `user@`, `User@`, `user+tag@`, `u.ser@`; the exact form attaches, the plus form is the safe repeat.
7. **Reset independence.** Does forgot-password land in attacker, victim, or nowhere?

**Impact ladder:** staff login only (P2), staff role set (P1), staff write/approval (P1).

---

## PLAYBOOK G — OAuth / social account linking
1. Enumerate providers from login UI and `/oauth2/`, `/.well-known/openid-configuration`.
2. Test `redirect_uri` with: attacker host, path suffix, `@`, fragment, open redirect, subdomain that you control.
3. Test `state` omission/reuse; login CSRF by fixing `state`.
4. Unlink/relink: does linking an attacker-owned social account to a victim email merge identities?
5. Email trust: provider returns unverified email; does the app still link?
6. Scope: request extra scopes; observe whether the app grants broader data than the UI implies.
7. Token audience: a token issued for client A accepted by client B.

---

## PLAYBOOK H — session, token and tenant confusion
1. Decode every token (`access`, `id`, `refresh`); record `iss`, `aud`, `sub`, `role`, `tenant`, `exp`.
2. Replay the token against every host and every API root.
3. Test `Host`, `X-Forwarded-Host`, `X-Original-URL` and path prefix as tenant selectors.
4. Cross-tenant object access with the same token: change `tenant_id`, `org_id`, `account_id` in query, body, header, JWT claim.
5. Refresh-token rotation: reuse an old refresh token; test whether logout invalidates both.
6. Cookie scope: `Domain=`, `Path=`, `SameSite`; replay cookies on sibling subdomains.
7. Impersonation features: any "view as" or support impersonation endpoint accepts a lower role?
8. Local/session storage tokens copied across origins; postMessage token leaks.

---

## PLAYBOOK I — invite, SCIM and provisioning
1. Invite with an attacker email to a victim org; accept and inspect role.
2. Invite link reuse after acceptance; invite token predictability.
3. Role selection at invite vs at accept; mass-assignment of `role`, `admin`, `is_staff`.
4. SCIM/API provisioning: can a user create users, groups, or set attributes?
5. De-provisioning: disabled user keeps token/role; deleted user still accepted.
6. Group sync: add yourself to a group via profile attribute or IdP claim.
7. Domain claim: can a tenant claim a domain it does not own?

---

## PLAYBOOK J — MFA, OTP and passkeys
1. Enroll your own TOTP where the IdP issues the secret; "MFA enabled" proves nothing if the secret is attacker-chosen.
2. OTP reuse: same code twice; race two validations.
3. OTP brute without rate limit (10^6 space); test lockout and reset.
4. Recovery codes: visible in `/api/me`; predictable; single-use enforced?
5. Factor downgrade: remove MFA without password/step-up; email-only fallback with no rate limit.
6. Passkey enrollment: can a new passkey be added from a session that lacks step-up?
7. MFA bypass on sensitive endpoints: password change, email change, payout, API-key create.

---

## PLAYBOOK K — support email channel
1. Find `support@`, `help@`, `tickets@` and the inbound mail-to-ticket gateway.
2. Send from a lookalike/alias you control; observe whether the ticket is attributed to the target identity.
3. Reply-to and CC parsing: does a crafted header expose the thread or add participants?
4. Attachments: are they fetched/parsed by the desk (SSRF/XXE surface)?
5. Ticket ids: sequential/predictable; can you read neighbor tickets?
6. Agent reply quoting: does a quoted header leak internal notes or other recipients?

---

## PLAYBOOK L — API keys and service accounts
1. Search JS, repos, docs, mobile apps and public snippets for key patterns.
2. Verify each key against its service (see `js-endpoint-mining` verification table).
3. Check scope: read-only vs write vs admin; list, create, delete.
4. Test key in header, query, body, cookie; some services accept it in more than one place.
5. Service accounts: default names (`admin`, `ci`, `deploy`), static passwords, no rotation.
6. Key in URL: referrer/log leakage; can a low-priv page leak another service's key?
7. Rate-limit and environment: sandbox key accepted by production?

---

## PLAYBOOK M — code, CI and package identity
1. Public repo → contributors → employee identities → email pattern.
2. CI config: secrets in logs, artifact names, deploy targets, environment URLs.
3. Package registry: npm/PyPI namespace owned? Internal package names leaked in bundles.
4. Commit history: author emails, deleted secrets, old domains.
5. Docker/registry: image labels, env vars, entrypoint scripts.
6. Issue tracker: internal ticket ids, customer data in attachments.
7. Build artifacts: source maps, test reports, coverage HTML with source.

---

## FIELD PATTERNS — generalized, NDA-safe
1. **Open self-registration on the helpdesk client.** Staff realm accepts external signup on the client whose `client_id` names the portal. The corporate domain is often the only one refused; test the inverse filter.
2. **Unverified corporate-email registration exposes organisation requests and attachments.** Reproduces across stacks; test the helpdesk view and the IdP client feeding it.
3. **Roles are minted at token exchange.** Registration returns empty roles; decode the token, not the response.
4. **Domain-bound role mapping differs per AS.** One accepts external domains, a sibling refuses; the differential is the finding.
5. **Alias collision.** Exact staff address attaches; `user+tag@` is the repeat form; case/dots/sub-addressing normalize differently.
6. **Email-to-identity resolver.** `GET /users?email=<any>` returns uid, name, phone, roles; a role oracle and census.
7. **SSO configuration disclosure.** Public `/sso` page leaks IdP org, OIDC connection, client list.
8. **Public native OIDC client.** PKCE, no secret, ambient session, `prompt=none` → durable identity.
9. **Forged telemetry identity.** Analytics endpoints accept staff identifiers from zero credentials.
10. **Host-header tenancy.** One signing key, tenant chosen by `Host`; `X-Forwarded-Host` overrides it.
11. **Anonymous object write.** Bucket allows `PutObject` while list/delete denied; overwrite flips 403 to 200.
12. **Victim trapped in attacker account.** Reset/contact-email cycle binds victim address to attacker identity.
13. **Email-factor swap with zero victim action.** Change email without password re-auth; old login still works.
14. **Legacy token resolves identity.** A token carrying a bare email string resolves any staff-shaped address.
15. **Claim keyed by bare identifier.** Claim endpoint binds object id with no ownership proof; `DELETE` refused = permanent.
16. **Multi-realm SSO, audience-scoped.** Customer realm token accepted by production API/dashboard.
17. **TOTP enrollment not bound.** IdP accepts any authenticator secret.
18. **Partial provisioning.** DB row exists while IdP provisioning failed; rows keep tokens/roles.
19. **Registration matrix per alias.** Record `accepted | row-only | refused | idp-failed`, retest after fixes.
20. **Evidence and cleanup.** Log address, uid, IdP uid, role, token path, claim; one lab password; paced requests; cleanup statement.

**Replay rule:** the same token reached API, BFF, user service, reports, content, media, CDN origin. Replay every token against every host and record role + data scope per host.

## TOKEN-STAGE CHECKLIST
`register -> verify -> login -> 2FA -> token -> refresh -> introspection -> logout`

At each stage record issued identifiers, role claims, accepted domains, and whether the previous stage's token is still accepted. Role and domain differences between stages are where identity bugs live.

## NUTSHELL — the signup identity-trust loop (run first, every target)
1. **Find registration.** Probe `D`, `auth.D`, `accounts.D`, `partners.D`, `id.D` for `/signup`, `/register`, `/join`, `/auth/realms/*/login-actions/registration?client_id=...`, `/authorize`, `/invite`. Read the `client_id`.
2. **Pick identities.** OSINT emails first (`theHarvester -d D -b all`, `holehe`, `maigret BRAND`), then role aliases: `support@ press@ info@ contact@ admin@ billing@ sales@ legal@ privacy@ security@ it@ hr@ jobs@ careers@ marketing@ help@ abuse@ noc@` plus `anything@target.tld`.
3. **Register with a disposable lab password** `PW='<lab-password>'` (one per engagement, stored in an environment variable or a local untracked file, never committed to this repository, never reused on real accounts).
4. **Log every registration** to `$O/identity/registrations.tsv`: `ts email endpoint verification_required cookie_jar role_seen notes`.
5. **Capture the privilege delta:** `anon` → `@company.com` registration → `employee` (OSINT person, never their own account). Record what the `@company.com` identity unlocks.
6. **Replay the session on every host.**
```bash
O="$HOME/recon/target.tld"; mkdir -p "$O/identity"
while read -r H; do
  [ -z "$H" ] && continue
  code=$(curl -sk -b "$O/identity/jar.txt" -c "$O/identity/jar.txt" -o /dev/null -w '%{http_code}' "https://$H/")
  printf '%s %s\n' "$H" "$code"
  case "$code" in 2*|301|302|307|308)
    for p in /api/me /account /dashboard /settings /admin /hc/en-us/requests /hc/en-us/requests/ccd; do
      printf '  %s %s\n' "$p" "$(curl -sk -b "$O/identity/jar.txt" -o /dev/null -w '%{http_code} %{size_download}' "https://$H$p")"
    done ;;
  esac
done < "$O/hosts.txt" | tee "$O/identity/session_replay.tsv"
```
   Also test cookie `Domain=`, JWT `aud`/`iss` on sibling hosts, SSO cookie replay, storage tokens across origins.
7. **Proof threshold:** privilege delta + cross-host replay + one redacted sample per data class. Then expand to the next alias, host and token stage rather than closing the playbook.

## RECURSION
- Every lookalike domain that resolves → Playbook A against it.
- Every employee handle → `maigret`/`holehe` → new auth identifiers → Playbooks A/B/G.
- Every helpdesk → check all hosts (`dev-`, `staging-` often unverified).
- Every new host → session replay.
- Every new token stage → decode and compare claims.
- Every new role/tenant → vertical and horizontal pass.

## SEVERITY (corpus-calibrated)
| Evidence | VRT | Priority |
|---|---|---|
| enrollment attaches to existing staff identity, roles at exchange | Broken Authentication > Authentication Bypass | **P1** (staff role) / P2 (login only) |
| unverified signup → org-wide tickets/internal comms | Broken Authentication & Session Management | **P1** |
| unverified signup → own-domain tickets only | Broken Authentication | P2 |
| SSO JIT into target workspace | Broken Authentication > SSO | P1-P2 |
| dangling CNAME claimable, brand page hosted | Brand/Subdomain takeover | P1-P2 (CVSS ~9.3) |
| spoofable domain + delivered to inbox | Email Security Misconfiguration | P3 |
| reset token to attacker-controlled lookalike | Account Takeover primitive | P2-P3 |
| registered typo domain, nothing hosted | Brand/Impersonation | P4 |

## EVIDENCE AND REPORTING
- Titles that paid: `Authentication Bypass using Ticket Trick`, `[Brand] Unrestricted SSO signups allowing access to support portal`, `Confidential Support Tickets Exposure`.
- Executive phrasing: **"Public enrollment and identity attachment permitted employee impersonation without mailbox verification."**
- CVSS style: `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:L/A:N` (9.3) when brand/CIA scope is crossed.
- Include signup URL, identity, portal path, ticket count, redacted sample, cross-host replay, mitigation.
- Never paste customer PII; redact emails and attachments; state "minimal sample captured to prove scope".

## PITFALLS (measured)
- Zendesk org view only exists when requester domain matches a verified organization; if org 403s, try `ccd` and `my requests`.
- Keycloak registration accepts `client_id` from the URL; always read it.
- `holehe` says "registered", not "authenticated".
- `dnstwist` needs `--registered`; unregistered permutations are noise.
- Social tools false-positive on generic handles; confirm brand content.
- Do not send spoof test mail to the program's users; your inbox only.
- A portal showing only your own tickets is not a finding; prove another identity's data.
- An empty `<roles/>` at registration does not mean no roles; decode the token at exchange.
- Attachment can look like a plain 200; compare uid and profile with a fresh registration.
- The corporate domain may be the only one blocked; test every other domain and the inverse filter.

## OUTPUT
```
$O/identity/helpdesk.txt       desk URLs + CNAMEs
$O/identity/signup.txt         signup/SSO endpoints + client_id
$O/identity/registrations.tsv  every alias/stage/result
$O/identity/portal_proof/      portal response, ticket counts, redacted samples
$O/identity/session_replay.tsv host x path x identity
$O/identity/tokens/            decoded token claims per stage
$O/identity/typos.csv          dnstwist + DNS/MX enrichment
$O/identity/mail_auth.txt      SPF/DMARC/DKIM + delivery headers
$O/identity/accounts.txt       lookalike social accounts with confidence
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
| engine state | `state/identities.tsv`, `state/scope.json`, login and session captures | who exists and which stage each identity reached |
| vault | `Targets/<t>/Identities/`, `Sessions/`, `Root Causes/` | accounts already created and flows already seen |
| IdP and app config | discovery doc, `.well-known`, SAML metadata, OAuth client list | the trust relationships to abuse |
| token samples | one live token per role, decoded | claims, lifetime, binding |
| prior findings | `findings/`, filed exclusions | do not re-file a closed auth item |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | class not reachable on this surface | record negative, move to next surface |
| B | one payload works | vary the axis, don't stop |
| C | confirmed impact | route `escalation-on-landing`, then chain |
| D | no signal after variants | park with bound |
| E | chained result | `chain-hunt`, `total-kill` |

## ROUTING AND BOUNDARY

**This skill owns:** Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: Ticket Trick, unverified signup, identity attachment, domain trust, alias confusion, reset rerouting, dangling .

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

A cross-user read is a waypoint. Push to write, then cross-tenant, then admin. A session anomaly is a waypoint to a second principal's session. Do not close an authorization finding at the first object that returns 403; enumerate the method set and the sibling set first.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/identity-impersonation/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.

## HANDOFF
Working session → `expansion-loop` matrix (auth/session/idor cells); new hosts → `asset-harvest`; emails/users → `osint-footprint`; identity endpoints → `js-endpoint-mining`; ticket data → `info-disclosure` blast radius; lookalike domains → brand/takeover checks.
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
3. **Next owner** - `hunt-ato` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).
