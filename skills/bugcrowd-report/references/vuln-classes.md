# Vulnerability Classes for Bugcrowd

Use this reference to choose a VRT category, the impact vocabulary, the proof bar, and the likely P-level for the class. The VRT defaults are typical; confirm the program's taxonomy.

---

## Web2

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| SQL injection | `Server-Side Injection > SQL Injection` | P1 |
| Command injection | `Server-Side Injection > Command Injection` | P1 |
| SSTI | `Server-Side Injection > Server-Side Template Injection` | P1/P2 |
| Stored XSS | `Cross-Site Scripting (XSS) > Stored` | P2 |
| Reflected XSS | `Cross-Site Scripting (XSS) > Reflected` | P3 |
| DOM XSS | `Cross-Site Scripting (XSS) > DOM` | P3 |
| CSRF | `Cross-Site Request Forgery (CSRF)` | P3 |
| IDOR | `Broken Access Control > IDOR` | P3 |
| Privilege escalation | `Broken Access Control > Privilege Escalation` | P2 |
| Auth bypass | `Broken Authentication and Session Management > Authentication Bypass` | P1 |
| Password reset flaw | `Broken Authentication and Session Management > Password Reset` | P2 |
| Session fixation | `Broken Authentication and Session Management > Session Fixation` | P2 |
| SSRF | `Server-Side Request Forgery (SSRF)` | P3 |
| Open redirect | `Unvalidated Redirects and Forwards` | P4 |
| File upload RCE | `Server-Side Injection > Remote Code Execution` | P1 |
| Business logic | `Business Logic Errors` | P3 |
| GraphQL IDOR | `Broken Access Control > IDOR` | P3 |
| OAuth redirect | `Broken Authentication and Session Management` | P2/P3 |

### Impact vocabulary

account takeover; cross-tenant read; cross-tenant write; privilege escalation; PII exposure (state fields and record count); financial loss; RCE; persistent access; data integrity.

### Proof bar

| Claim | Minimum proof |
|---|---|
| Read access | Two accounts; response diff |
| Write access | State change visible on the victim |
| ATO | Attacker session reaches the victim's authenticated state |
| SSRF | Internal response body or OOB callback |
| XSS | Browser execution, not reflection |
| CSRF | Cross-origin request with cookies, state changed |
| Race | Repeated concurrent requests, duplicated effect |

### P-level anchors

- Privilege delta (user → admin, tenant → tenant).
- Read vs write vs impersonate.
- Data sensitivity and volume.
- Persistence.
- Prerequisites: account, interaction, position, race window.

### Common rebuttals

"Intended behavior", "requires user interaction", "self-XSS", "rate limited", "only metadata", "duplicate". Answer with the executed transition and the missing control.

---

## Web3

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| Missing access control | `Broken Access Control > Privilege Escalation` | P1/P2 |
| Accounting desync | `Business Logic Errors` | P2 |
| Reentrancy | `Business Logic Errors` | P1/P2 |
| Oracle manipulation | `Business Logic Errors` | P2 |
| Proxy/upgrade flaw | `Broken Access Control` | P1/P2 |
| Signature/domain replay | `Cryptographic Issues` | P2 |
| Bridge attestation replay | `Cryptographic Issues` | P1/P2 |
| Unbounded mint | `Business Logic Errors` | P1 |
| Governance capture | `Broken Access Control` | P2/P1 |
| Predictable randomness | `Cryptographic Issues` | P3 |

### Impact vocabulary

fund loss; unbacked mint; insolvency; value extraction; safety failure; liveness halt; governance capture; supply inflation.

Quantify in token units, USD at a stated price, basis points of TVL, or voting power.

### Proof bar

- Foundry test with balances before/after.
- Invariant assertion.
- Fork at a pinned block.
- Negative control: wrong chain/signer/tamper rejected.

### P-level anchors

- Value at risk (TVL, pool, supply).
- Repeatability.
- Capital required.
- Precondition: key reuse, deployment address, liquidity.
- Governance/validator threshold.

### Common rebuttals

"Admin can fix", "known design", "not deployed", "requires a key", "theoretical", "duplicate of the admin finding". Answer with the executed state transition and the root-cause diff.

---

## Mobile

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| Insecure storage | `Sensitive Data Exposure` | P3/P2 |
| Missing pinning | `Network Security Misconfigurations` | P4/P3 |
| Deep link hijack | `Broken Access Control` | P2/P3 |
| Exported component | `Broken Access Control` | P3 |
| WebView bridge | `Server-Side Injection` / `Business Logic Errors` | P2 |
| Hardcoded secret | `Sensitive Data Exposure > Credentials` | P2/P1 |
| API authz | `Broken Access Control > IDOR` | P3 |

### Impact vocabulary

token theft; account takeover; local data exposure; unauthorized action; code execution via bridge; payment manipulation.

### Proof bar

- `adb` pull or file read with path and contents.
- Proxy log for pinning.
- `am start` for deep links/exported components.
- JS snippet and native log for bridges.
- Extracted secret used against the API.

### P-level anchors

- Server-side impact vs client-only.
- Device access required.
- Token scope and lifetime.
- PII sensitivity.
- App version and platform.

### Common rebuttals

"Requires a rooted device", "client-side only", "no server impact", "intended deep link". Answer with the stock-device path and the server-side consequence.

---

## LLM and AI Features

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| Direct prompt injection | `Business Logic Errors` | P3/P2 |
| Indirect injection | `Business Logic Errors` | P2 |
| System prompt leak | `Sensitive Data Exposure` | P3 |
| Tool abuse | `Broken Access Control` | P2/P1 |
| RAG poisoning | `Business Logic Errors` | P2 |
| Data exfiltration | `Sensitive Data Exposure` | P2 |
| Insecure output handling | `Cross-Site Scripting (XSS)` / `Server-Side Injection` | P1/P2 |

### Impact vocabulary

unauthorized action; data exfiltration; cross-tenant disclosure; account/workspace takeover via tool; policy bypass; persistent corpus poisoning.

### Proof bar

- Reproducible prompt and output, twice.
- OOB callback for exfiltration.
- Tool log with exact arguments.
- Second clean session for RAG poisoning.
- Two accounts for cross-tenant retrieval.

Confabulation is not a finding unless it changes state, leaks data, or bypasses a control.

### P-level anchors

- What the tool can do (read/write/pay/delete).
- Data sensitivity and tenant boundary.
- Determinism.
- User interaction.
- Persistence.

### Common rebuttals

"Confabulation", "not deterministic", "model behavior", "requires a crafted prompt", "no security boundary crossed". Answer with the tool call or leaked secret.

---

## Cloud and Infrastructure

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| Public bucket | `Sensitive Data Exposure` | P2/P3 |
| IAM privesc | `Broken Access Control > Privilege Escalation` | P1/P2 |
| Metadata SSRF | `Server-Side Request Forgery (SSRF)` | P2/P1 |
| Exposed dashboard | `Broken Access Control` | P2 |
| Kubernetes anonymous access | `Broken Access Control` | P1/P2 |
| CI/CD injection | `Server-Side Injection` | P1/P2 |
| Secret in repo | `Sensitive Data Exposure > Credentials` | P2/P1 |
| Public snapshot | `Sensitive Data Exposure` | P2 |

### Impact vocabulary

data exposure; credential theft; privilege escalation; compute abuse; supply-chain compromise; service takeover.

### Proof bar

- Anonymous list/get for buckets.
- `sts get-caller-identity` before/after for IAM.
- Credential JSON via the request for metadata.
- Raw API call for Kubernetes.
- Workflow run with the injected value for CI/CD.

### P-level anchors

- Data sensitivity and volume.
- Privilege reached.
- Blast radius (account/org/tenant).
- Persistence.
- Production vs staging.

### Common rebuttals

"Public by design", "no sensitive data", "read-only key", "requires an account", "third-party service". Answer with the object listing, the data fields, or the escalation.

---

## Crypto and Protocol

### Common VRT mappings

| Finding | VRT | Typical P |
|---|---|---|
| Domain separation | `Cryptographic Issues` | P2 |
| Nonce reuse | `Cryptographic Issues` | P1/P2 |
| Signature malleability | `Cryptographic Issues` | P3 |
| Replay | `Cryptographic Issues` | P2 |
| Consensus safety | `Business Logic Errors` / `Cryptographic Issues` | P1 |
| Consensus liveness | `Application-Level Denial of Service` | P2 |
| Threshold signature | `Cryptographic Issues` | P1/P2 |
| Predictable randomness | `Cryptographic Issues` | P2/P3 |

### Impact vocabulary

signature forgery; cross-domain replay; key recovery; safety failure; liveness halt; validator impersonation; invalid quorum.

### Proof bar

- Fixed vectors; print bytes, digest, verification result.
- Same signature verified in two domains.
- Two signatures with the same nonce; recovered key matches.
- Negative control: one-byte change rejected.

### P-level anchors

- Threshold crossed.
- Value at risk.
- Key reuse probability.
- Safety vs liveness.
- Repeatability.

### Common rebuttals

"Theoretical", "requires key reuse", "known design", "no live overlap", "only liveness". Answer with the verification result and the latent precondition.

---

## Cross-class rules

- Name the missing control, not the class.
- Use the program's VRT category, not the academic name.
- If the class has a known OOS clause, address it in **What is not claimed / OOS**.
- If the finding spans classes, choose the category of the root cause and list the secondary impact in the body.
- If the VRT default underrates the demonstrated impact, write the severity rationale; do not silently choose a higher category.
