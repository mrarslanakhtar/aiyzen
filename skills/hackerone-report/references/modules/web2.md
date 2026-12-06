# Module: Web2

Load for HTTP APIs, web apps, auth flows, dashboards, and anything with sessions, objects, or server-side fetches.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Account takeover | Reset token not bound, session not rotated, OAuth link CSRF, MFA step skipped | Victim account reached from attacker session |
| Authorization / IDOR | Object owner or tenant filter missing on read or write | Second account reads or writes the first account's object |
| SSRF | User URL fetched without allowlist or metadata block | Internal service or metadata response body |
| SQL / NoSQL injection | Query built from input, operator injection | Data read, auth bypass, or time delay |
| XSS | Input rendered as HTML or into a script context | Script execution in a real browser, cookie or action proof |
| CSRF | State-changing request without token or origin check | Cross-site request changes victim state |
| File upload | Extension, MIME, or path check bypassed | Shell execution or stored script |
| Business logic | Price, quantity, coupon, or state machine trusted from client | Financial delta demonstrated |
| Cache poisoning | Unkeyed input reflected into a cached response | Second client receives poisoned response |
| Request smuggling | Front-end and back-end disagree on boundaries | Victim request captured or cache poisoned |
| OAuth / OIDC | `redirect_uri`, state, or token audience unchecked | Code or token delivered to attacker |
| GraphQL | Field-level authz missing, batching, introspection | Cross-tenant field read or mutation |

---

## Impact vocabulary

account takeover; cross-tenant read; cross-tenant write; privilege escalation; PII exposure (state the record count and fields); financial loss; RCE; persistent access; data integrity; denial of service.

Quantify with records, currency, roles, or users affected. "Sensitive data" is not an impact; "12 invoices with billing address and tax ID" is.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Read access | Two accounts; response diff with the other account's object |
| Write access | State change visible on the victim account |
| ATO | Attacker session reaches the victim's authenticated state |
| SSRF | Response body from an internal-only target, or OOB callback |
| XSS | Browser execution, not payload reflection |
| CSRF | Cross-origin request with cookies, state changed |
| Race | Repeated concurrent requests, duplicated effect |
| Cache | Second client, different session, poisoned response |

Always show the negative control: the same request without the payload, or with the check restored.

---

## Severity anchors

- Privilege delta (user → admin, tenant → tenant, anonymous → user).
- Read vs write vs delete vs impersonate.
- Data sensitivity and volume.
- Persistence (one-shot vs durable).
- Prerequisites: account, interaction, position, race window.
- Compensating controls: rate limit, WAF, manual review.

---

## Typical conditionals

- Feature flag or plan tier.
- CDN or reverse proxy behavior.
- SameSite cookie policy.
- Account state (verified, MFA enabled, email confirmed).
- Browser or client version.
- Endpoint reachable only after onboarding.

State the condition in the Impact subsection, not in a footnote.

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Intended behavior" | Quote the design or the adjacent control that contradicts it |
| "Requires user interaction" | Show the interaction is passive or expected |
| "Self-XSS" | Show the payload is stored or delivered to another user |
| "Rate limited" | Measure the limit; show the impact fits inside it |
| "Not exploitable in a browser" | Show the browser trace or the server-side effect |
| "Only metadata" | List the fields and why they matter |
| "Duplicate" | Root-cause table; show the missing control is different |

---

## Title nouns

session, cookie, reset token, OAuth state, redirect URI, object id, tenant id, role, permission, upload path, callback URL, cache key, query fragment, GraphQL field.

---

## Pitfalls

- Testing only the happy path; the bug is in the error path or the alternate content type.
- Claiming IDOR from a 200 response without comparing bodies.
- Reporting reflection as XSS.
- Scoring SSRF as Critical without a reached internal asset.
- Forgetting that JSON `Content-Type` blocks classic CSRF; test `text/plain`.
- Treating a client-side check as authorization.
