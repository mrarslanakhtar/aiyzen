# The Bugcrowd Spine

Section-by-section rules. The order is deliberate: a triager who reads only the first screen should know the target, the VRT category, the P-level, the mechanism, and the impact.

Use `#` for the title and each top-level section, `##` for subsections, `###` for numbered reproduction steps. Put `---` before every top-level section after the title.

---

## 1. Title

**Job:** compress the report into one line that names the mechanism, the target, the impact, and the worst case.

**Rules:**

- 90–300 characters.
- Order: root cause → target/surface → impact → worst case.
- One colon at most. No `>`. No brackets unless part of a product name.
- No severity words ("Critical", "P2"), no VRT number, no internal IDs.
- No hedging: "could", "may", "might", "potentially".
- Use the system's own nouns: token, session, tenant, object id, grant, upload path, callback URL.

**Pattern A (default):** `<Root cause> in <surface>: <impact>, <worst case>`

> Password reset tokens are not bound to the requesting account, letting an attacker reset any user's password

**Pattern B (mechanism-forward):** `<Surface> <fails to X>, letting <actor> <impact>`

> Upload validation trusts the client MIME type, letting an authenticated user store a script that executes in the admin panel

**Failure modes:** naming the vulnerability class instead of the mechanism; starting with "Improper" or "Lack of"; promising an impact the report does not execute.

---

## 2. Metadata

**Job:** give the triager the target, the VRT, the P-level, and the provenance in one block.

```markdown
---
* **Target:** `https://app.example.com` (WEB_APPLICATION, in scope)
* **VRT:** `Broken Authentication and Session Management > Password Reset` (default P2)
* **Severity:** **P2 High** (VRT default P2, no override)
* **Asset:** `app.example.com` - account recovery flow
* **Version:** build `2026.12.01`, verified 2026-12-04. Evidence level 4.
* **Verified:** 2026-12-03, 2026-12-04.
---
```

Rules:

- **Target:** the exact in-scope target identifier, not the product name.
- **VRT:** category and subcategory. State the default priority if known.
- **Severity:** P-level and VRT category. No CVSS in a Bugcrowd copy (Bugcrowd uses VRT plus P1 to P5); CVSS stays in the base report. If overriding the VRT default, say so here and justify in the next section.
- **Version:** build, commit, app version, or deployment date.
- **Evidence level:** 0–5, highest level reached.

No author names, Slack threads, internal IDs, or ticket numbers.

---

## 3. Summary

**Job:** the first screen and the backbone of the report. Write three parts, with a blank line between them. Never one wall of text.

**Part 1, C-level (2 to 3 lines).** Plain language: what is broken, who is affected, what they lose, and the worst case. No file names, no function names, no VRT. A non-technical reader should understand the business risk.

**Part 2, technical (one paragraph, 4 to 6 sentences).** The exact control that is missing, where it is missing, what the code does instead, and what you executed. Use the system's nouns and one or two numbers.

**Part 3, navigation (bullets or a 3-row table).** Show the chain so a triager can skim:

- **Root cause:** the control that is absent.
- **Impact:** what an attacker can do.
- **Consequence:** what the victim loses.
- **Worst case:** the largest reachable outcome.

Then one sentence for the fix and one for the cost of leaving it unfixed.

Rules:

- Verdict in the first sentence.
- No heading between the three parts.
- No paragraph longer than 6 sentences.
- No "this report", "we will show", "the following sections".
- No adjectives that are not backed by a number.
- No em dashes, arrows, emoji, section signs, or decorative symbols.

**Quick tier:** the same three parts, shorter: 2 lines of C-level, 3 to 4 sentences of technical, and three bullets.

---

## 4. Severity rationale

**Job:** defend the P-level against the VRT default and the program's reward table.

Include only when:

- your P-level differs from the VRT default;
- the finding is borderline between two levels;
- the program's severity labels differ from the public VRT;
- a triager might reasonably downgrade.

Format:

```markdown
## Severity rationale

The VRT category `Broken Authentication and Session Management > Password Reset`
defaults to **P2**. The demonstrated impact is full account takeover with no user
interaction: the attacker requests a reset for the victim, uses the token on their
own session, and sets a new password. That is **P2 High** under the VRT plus P1 to P5
taxonomy. The only discount is that the attacker needs the victim's email address,
which is public for this product.

If the program treats account takeover as P1, the P1 argument is: the attacker
gains persistent access to every account whose email is known, with no rate-limit
or CAPTCHA barrier on the token check. The report demonstrates that path in Steps
03–05.
```

Rules:

- Name the VRT default first.
- State your P-level and the exact evidence that supports it.
- Address the strongest downgrade argument in one sentence.
- Do not argue from reward bands; argue from impact.

---

## 5. Target and affected surface

**Job:** let the reviewer find the exact control that is missing.

Table: location, what it does wrong. Add a target/version column only if multiple deployments are involved.

| Location | What it does wrong |
|---|---|
| `POST /api/v1/password/reset` | Accepts a `token` and `email` pair without binding the token to the account |
| `PasswordResetService.validate` | Compares the token to a global cache keyed by token only |
| `POST /api/v1/password/change` | Accepts the reset token from any session, including an attacker's |

Rules:

- Every row says what the code *does wrong*, not just where it lives.
- Include configuration and deployment rows when they remove a control.
- Do not paste more than two lines of code per row.

---

## 6. Actor model

**Job:** make the attacker and victim concrete, and state the prerequisites.

**Attacker.** Authentication level, network position, required knowledge, required state. Use `AV`, `PR`, `UI` vocabulary. If an account is needed, say which role.

**Victim.** Who loses what. Separate the identity misused from the state corrupted.

Rules:

- No attacker capability without a matching prerequisite.
- If a precondition is absent in production today, say so here and in **What is not claimed**.
- Do not describe the fix here.

---

## 7. Expected vs actual

**Job:** isolate the violated security property.

**Expected.** One paragraph: what a correct implementation enforces, and where the canonical mechanism already exists in the system.

**Actual.** One paragraph: what the implementation does instead, and why the check cannot distinguish the two states.

Rules:

- No repetition of the root-cause table.
- The expected behavior must be defensible from the system's own design.
- If the system already computes the missing value elsewhere, say so.

---

## 8. Root cause

**Job:** prove the causal chain from missing control to accepted state.

Start with one sentence: *Because `<control>` is absent at `<location>`, `<state>` is reachable by `<actor>`.*

Then a table:

| Step | Location | Consequence |
|---|---|---|
| 1. Token generated without account binding | `PasswordResetService.create` | Any token is valid for any email |
| 2. Token stored by token value only | `TokenStore.put` | Lookup cannot recover the intended account |
| 3. Reset accepted from any session | `PasswordResetController.change` | An attacker's session can consume the victim's token |

Rules:

- Each row advances the chain. No row restates the previous one.
- The last row must reach the security property that fails.
- If the root cause is a coverage gap, show the contrast with the neighbouring case.
- Name the architectural assumption that produced the gap.

Finish with **Different root cause** (full tier): one paragraph comparing this mechanism to the nearest sibling.

---

## 9. Steps to reproduce

**Job:** let a triager reproduce from the report alone, on a clean machine.

Structure:

1. **Prerequisites.** Toolchain, versions, accounts, network access. No author-machine paths.
2. **Numbered steps.** `### Step 01.` … Each: purpose, exact command, expected output, `Proves:` block.
3. **Controls.** A negative control that shows the check still works.
4. **Boundaries.** What the test does not exercise.

Rules:

- Zero references to `evidence/`, `logs/`, `poc/`, `screenshots/`, `repro/` inside this section.
- Deterministic: fixed tokens, fixed IDs, fixed blocks, stable hashes.
- Every command non-interactive and copy-pasteable.
- Expected output uses machine-readable markers (`TOKEN_ACCEPTED=true`).
- `Proves:` is 2–3 sentences: observation, relevance, consequence.
- If a step depends on a previous directory or state, say so.

Quick tier: 2–4 steps, same rules.

---

## 10. Impact

**Job:** convert the mechanism into loss. Use the same three-part shape as the Summary.

**Part 1, C-level (3 to 4 lines).** Who loses what, how much, and the worst case, in plain language. No code names. This is the paragraph a manager reads.

**Part 2, technical (one paragraph).** The mechanism and the precondition. What state is reachable, why the control fails, what you executed, and the numbers that make it real.

**Part 3, consequences (subheadings or a numbered list).** One consequence per subheading or numbered item. Each includes the actor, amount, repeatability, and precondition.

Example:

```markdown
# Impact

The failure exposes every tenant's billing record to any authenticated user.
Company name, billing address, tax ID, invoice total, and line items are readable
by changing one integer. The attacker can map the customer base and invoice values
over time.

The mechanism is a missing ownership predicate. `InvoiceController.show` loads by
id only, and `InvoiceResource` serializes the full record. We read 12 of 12
consecutive ids from a second account; a missing id still returns 404.

## Cross-tenant billing data

An attacker reads company name, billing address, tax ID, invoice total, and line
items for each invoice id. In Step 04, 12 of 12 consecutive ids belonged to another
tenant.
```

Rules:

- Prefer one strong consequence with numbers over five speculative ones.
- If a consequence is conditional, put the condition in the same paragraph.
- Use past tense for executed effects; "would" only for conditional ones.
- Quantify the ceiling: total records, tenants, revenue, or affected population.
- No paragraph longer than 6 sentences.

---

## 11. What is not claimed / OOS

**Job:** buy credibility and pre-empt the out-of-scope closure.

Include:

- latent or unreachable paths;
- preconditions not observed in production;
- impacts not executed;
- scope not tested;
- the OOS clause a triager might apply, and why it does not fit or why the finding survives it.

Common OOS clauses and rebuttals: `duplicate-and-oos.md`.

Rules:

- One paragraph on quick tier; a short bulleted section on full.
- Do not bury a limitation in the middle of an impact paragraph.
- A stated limitation is stronger than one the triager discovers.

---

## 12. Duplicate differentiation

**Job:** pre-empt the duplicate closure.

One paragraph or a table comparing:

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | Missing token-to-account binding | Session fixation on login |
| Vulnerable transition | Reset token accepted from any session | Session id not rotated |
| Prerequisite | Known email address | Attacker can set a cookie |
| Impact | Account takeover via reset | Account takeover via fixed session |
| Fix | Bind token to account and session | Rotate session on login |

Rules:

- Compare root causes, not symptoms.
- If the finding shares a root cause with a filed report, say so and explain the distinct impact.
- Remove internal finding IDs; describe siblings by mechanism.

---

## 13. Remediation

**Job:** make the fix obvious and testable.

Three parts:

1. **Minimal fix.** Smallest change that closes the vulnerability.
2. **Structural fix.** Change that prevents the class from returning.
3. **Regression test.** Test that fails before the fix and passes after.

Rules:

- Name the function and the value. No "validate input".
- If the system already computes the value, say "plumb it".
- Do not propose a redesign when a two-line change works.

---

## 14. References and evidence

**Job:** map claims to artifacts.

Table: claim, status (executed/inferred), evidence path. Include raw logs, source traces, screenshots, HAR, and attachments.

Rules:

- Every path resolves inside the package.
- Include hashes for source traces and manifests.
- Figures are renderings of named text inputs; say so.

---

## Quick-tier compression

| Full section | Quick treatment |
|---|---|
| Severity rationale | One sentence under Severity |
| Actor model | One sentence in Summary or Target |
| Expected vs actual | One short paragraph under Root cause |
| Root cause table | Three-row table or a paragraph |
| Steps to reproduce | 2–4 steps, one control if cheap |
| What is not claimed | One paragraph |
| Duplicate differentiation | One sentence, only if duplicate risk exists |
| References | Inline paths |

Never compress the title, summary, VRT selection, or severity justification.
