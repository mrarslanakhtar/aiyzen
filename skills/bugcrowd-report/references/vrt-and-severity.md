# VRT and Severity

Bugcrowd classifies by the Vulnerability Rating Taxonomy (VRT). The VRT category carries a default priority; the researcher can argue for a different P-level. This file covers selection, P1–P5, CVSS, and the severity rationale.

---

## VRT selection workflow

1. **Open the program's VRT.** Use the dropdown in the submission form or the public taxonomy.
2. **Search by control, not symptom.** "IDOR" is a symptom; "Broken Access Control > IDOR" is the category. "Missing token binding" may map to "Broken Authentication and Session Management > Password Reset."
3. **Prefer the exact subcategory.** If the finding is a stored XSS in an admin panel, choose `Cross-Site Scripting (XSS) > Stored`, not `Cross-Site Scripting (XSS)`.
4. **Use the closest parent only when no exact match exists.** Explain the mapping in one sentence in the severity rationale.
5. **Record the default priority.** If your P-level differs, write the rationale.
6. **Do not invent a category.** Do not choose a broader category to inflate priority; triagers notice.

### Fallback table

| Finding | Exact VRT if available | Fallback |
|---|---|---|
| Missing token-to-account binding | `Broken Authentication and Session Management > Password Reset` | `Broken Authentication and Session Management` |
| Cross-tenant object read | `Broken Access Control > IDOR` | `Broken Access Control` |
| Server-side fetch of user URL | `Server-Side Request Forgery (SSRF)` | `Server-Side Injection` |
| Stored script in admin panel | `Cross-Site Scripting (XSS) > Stored` | `Cross-Site Scripting (XSS)` |
| Price manipulation | `Business Logic Errors` | `Business Logic Errors > ...` |
| Public bucket | `Sensitive Data Exposure` | `Security Misconfiguration` |
| Prompt injection with tool abuse | `Artificial Intelligence > ...` if present | `Business Logic Errors` or `Broken Access Control` |
| Cross-chain signature replay | `Cryptographic Issues` | `Business Logic Errors` |

The fallback is not a free choice. Explain why the exact category is unavailable.

---

## P1–P5

Confirm the program's labels; some use P1–P4 and some use named bands.

| Level | Typical label | What earns it |
|---|---|---|
| **P1** | Critical | Broad compromise, high-value asset, low prerequisite. Examples: auth bypass, RCE, cross-tenant admin access, full account takeover at scale. |
| **P2** | High | Significant impact with a realistic prerequisite. Examples: single-account takeover, stored XSS in a privileged panel, SSRF to cloud metadata, IDOR on sensitive PII. |
| **P3** | Medium | Bounded impact or a meaningful compensating control. Examples: reflected XSS, CSRF on a sensitive action, IDOR on low-sensitivity data. |
| **P4** | Low | Limited security consequence. Examples: open redirect, missing security header, verbose error with no sensitive data. |
| **P5** | Informational | Best-practice gap or no demonstrated impact. |

### Mapping to CVSS

| P-level | Typical CVSS 3.1 |
|---|---|
| P1 | 9.0–10.0 |
| P2 | 7.0–8.9 |
| P3 | 4.0–6.9 |
| P4 | 0.1–3.9 |
| P5 | 0.0 |

The mapping is not mechanical. A CVSS 7.5 finding with a trivial prerequisite may be P1 in the program's context; a CVSS 9.8 finding on an out-of-scope asset may be P4. Use the VRT default, the program's reward table, and the demonstrated impact.

---

## CVSS 3.1, metric by metric

| Metric | Values | Justify |
|---|---|---|
| **AV** Attack Vector | N, A, L, P | Where the attacker sits. `N` for internet-reachable; `L` for same host/LAN; `P` for physical |
| **AC** Attack Complexity | L, H | `L` when any request reaches the state; `H` when the attacker must wait, race, capture, or arrange |
| **PR** Privileges Required | N, L, H | `N` unauthenticated; `L` any self-service account; `H` admin/operator |
| **UI** User Interaction | N, R | `R` only when a specific victim action is required |
| **S** Scope | U, C | `C` only when impact crosses a security authority: other users, components, host |
| **C** Confidentiality | H, L, N | `H` when the attacker reads the sensitive asset |
| **I** Integrity | H, L, N | `H` when the attacker controls the protected value |
| **A** Availability | H, L, N | `H` when the service or finality stops |

### Common scoring errors

| Error | Correction |
|---|---|
| `S:U` when a normal user affects another user's data | `S:C` |
| `AC:L` for a race or captured-message replay | `AC:H` |
| `PR:N` for an endpoint that requires a free account | `PR:L` |
| Scoring the theoretical maximum | Score the demonstrated path |
| Adding `A:H` for fix effort | `A` is the attacker's effect |

---

## Severity rationale

Write this whenever your P-level differs from the VRT default, or the finding is borderline.

### Template

```markdown
## Severity rationale

The VRT category `<category > subcategory>` defaults to **P<n>**. The demonstrated
impact is <impact>, which meets the program's **P<m>** definition because <reason>.

CVSS 3.1: `<vector>` = <score>. The strongest downgrade argument is <argument>;
it does not apply because <evidence>.

If the program treats <condition> as <level>, the finding remains <level> because
<evidence>.
```

### Example - overriding a P3 IDOR to P2

> The VRT category `Broken Access Control > IDOR` defaults to **P3**. The endpoint
> returns the full profile of any user, including email, phone, and saved address,
> to any authenticated caller who changes one integer. We retrieved 12 profiles
> from a second account in Step 04. That is **P2 High** (`AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N`
> = 7.1): the data is sensitive PII, the prerequisite is a free account, and the
> request is a single GET. The default P3 underrates the data class, not the
> access-control mechanism.

### Example - accepting the VRT default

> The VRT category `Unvalidated Redirects and Forwards` defaults to **P4**. The
> redirect is reachable without authentication and can be used in phishing, but it
> does not leak a token and does not cross an origin boundary. **P4 Low** is correct.

---

## Conditional matrix

Every full report with a conditional impact includes:

| Assumption | If true | If false |
|---|---|---|
| First production deployment reuses the staging signer key | P1 | P2 |
| Attacker can obtain a valid session | P2 | P3 |
| Target is production, not QA | P2 | P4 |

Rules:

- One row per independent assumption.
- The "if false" level must be defensible.
- If the false case removes impact, say "P5/informational" and do not assign a reward band.

---

## Common VRT categories and typical defaults

**These are typical; confirm the program's VRT.** Use this table to sanity-check, not to replace the dropdown.

| VRT category | Typical default | Notes |
|---|---|---|
| Server-Side Injection > SQL Injection | P1 | Data read/write, auth bypass |
| Server-Side Injection > Command Injection | P1 | RCE |
| Server-Side Injection > XML External Entity | P1/P2 | File read, SSRF |
| Server-Side Injection > Template Injection | P1/P2 | RCE or data read |
| Cross-Site Scripting (XSS) > Stored | P2 | P1 in admin panel or high-value workflow |
| Cross-Site Scripting (XSS) > Reflected | P3 | P2 with sensitive action or token theft |
| Cross-Site Scripting (XSS) > DOM | P3 | P2 with token exfiltration |
| Cross-Site Request Forgery (CSRF) | P3 | P2 on email/password/payment change |
| Broken Authentication and Session Management > Password Reset | P2 | P1 if mass account takeover |
| Broken Authentication and Session Management > Session Fixation | P2 | P3 if low-value account |
| Broken Authentication and Session Management > Authentication Bypass | P1 | Full access |
| Broken Access Control > IDOR | P3 | P2 for PII, financial, or cross-tenant |
| Broken Access Control > Privilege Escalation | P2 | P1 for admin |
| Sensitive Data Exposure > PII | P2 | P3 for limited fields |
| Sensitive Data Exposure > Credentials | P1/P2 | Depends on scope |
| Server-Side Request Forgery (SSRF) | P3 | P2/P1 with cloud metadata or internal admin |
| Unvalidated Redirects and Forwards | P4 | P3/P2 in OAuth token theft |
| Application-Level Denial of Service | P4 | P3 if sustained or cheap |
| Business Logic Errors | P3 | P2 for financial loss |
| Cryptographic Issues | P2 | P1 for key recovery or signature forgery |
| Privacy Issues | P3 | P2 for sensitive PII at scale |
| Network Security Misconfigurations | P4 | P3 if it exposes an internal service |
| Mobile Security Issues | P2/P3 | Depends on local vs server impact |

---

## VRT override patterns

| Situation | Default | Override | Argument |
|---|---|---|---|
| IDOR with PII | P3 | P2 | Data class, not access mechanism |
| Open redirect used in OAuth | P4 | P2 | Token theft |
| Missing header on payment page | P4/P5 | P3 | Clickjacking changes state |
| Stored XSS in admin panel | P2 | P1/P2 | Privileged action, session scope |
| SSRF reaching metadata | P3 | P2/P1 | Credential theft |
| DoS with one request | P4 | P3 | Cheap, repeatable |
| Sign-up logic flaw enabling fraud | P3 | P2 | Financial loss |

Rules:

- Override with evidence, not adjectives.
- State the default first; it shows you know the taxonomy.
- Do not override two levels without a strong executed impact.

---

## Severity inflation traps

| Trap | Symptom | Fix |
|---|---|---|
| Maximum-value scoring | Score reflects `uint256`, not the pool | Score the reachable amount |
| Chained hypotheticals | Score assumes three unproven steps | Score the demonstrated chain |
| Duplicate padding | Adding impact to avoid a merge | Keep the root cause clean |
| Scope creep | `S:C` used to inflate | Justify the crossed authority |
| Availability inflation | `A:H` for slow recovery | `A` is attacker effect, not fix effort |
| P-level by reward | Choosing P1 because the payout is higher | Choose by impact, then map to reward |
