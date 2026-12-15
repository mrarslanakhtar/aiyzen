# Bugcrowd Submission Fields

The report file and the submission form must agree. A wrong target or VRT is the fastest way to a downgrade.

---

## Fields

| Field | What to enter | Rule |
|---|---|---|
| **Title** | The report title, character for character | ≤300 chars; no `>`; root cause first |
| **Target** | The exact in-scope target from the program | The target the evidence touches, not the product name |
| **VRT** | Category and subcategory | Exact match first; fallback parent with explanation |
| **Severity** | P1–P5 | Match the rationale and the demonstrated impact |
| **CVSS** | Omit by default: Bugcrowd rates with VRT plus P1 to P5, not CVSS. Fill only if the form explicitly asks | Valid 3.1 vector; score recomputed |
| **Description** | Summary and body | Starts at `# Summary`; title lives in the title field |
| **Steps to Reproduce** | Numbered, self-contained | No package references |
| **Expected Result** | One paragraph | What a correct implementation enforces |
| **Actual Result** | One paragraph | What the implementation does instead |
| **Impact** | Consequence, numbers, precondition | No "could potentially" |
| **Remediation** | Minimal fix, structural fix, test | Name the function and value |
| **References** | Evidence index and links | Paths resolve inside the package |
| **Attachments** | Zip, HAR, screenshots, video | Body must stand alone |

---

## Title field

- Copy the report title exactly.
- Do not add `[P1]`, `[IDOR]`, or the VRT name.
- No backticks or links.
- If the platform truncates, keep the root cause and impact inside the first 80 characters.

---

## Target field

- Use the exact target identifier from the program's scope: `https://app.example.com`, `api.example.com`, `Example iOS`, etc.
- If multiple targets are affected, pick the primary target and list the others in the body.
- QA vs production: choose the target the program expects; state the version and parity evidence.
- Do not use a wildcard or the product name.

---

## VRT field

- Choose the most specific subcategory that names the missing control.
- If no exact match exists, choose the closest parent and explain the mapping in the severity rationale.
- Record the default priority.
- If your P-level differs, state the override and the evidence.
- Do not choose a broader category to inflate priority.

Examples:

| Finding | VRT |
|---|---|
| Reset token not bound to the account | `Broken Authentication and Session Management > Password Reset` |
| Cross-tenant invoice read | `Broken Access Control > IDOR` |
| Stored script in the admin panel | `Cross-Site Scripting (XSS) > Stored` |
| SSRF to cloud metadata | `Server-Side Request Forgery (SSRF)` |
| Price field trusted from the client | `Business Logic Errors` |
| Public S3 bucket with PII | `Sensitive Data Exposure > PII` |
| Cross-chain signature replay | `Cryptographic Issues` |
| Prompt injection reaching a tool | `Business Logic Errors` (or the program's AI category) |

---

## Severity field

- P1–P5, matching the report's severity rationale.
- If the VRT default and your P-level differ, the form may still show the VRT default; put the override in the severity rationale and the description.
- Do not inflate to reach a reward band. Do not accept a default that underrates the demonstrated impact.
- If the program uses named labels (Critical/High/Medium/Low), map them explicitly.

---

## CVSS field

Bugcrowd does not use CVSS: it rates with the VRT plus the P1 to P5 taxonomy. Leave this field empty unless the form explicitly asks for a vector. When it does:

Format:

```
AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N
```

Rules:

- No spaces, no `CVSS:3.1/` prefix unless the form asks.
- Uppercase metric values.
- One vector per submission. If the report has two paths, put the primary vector in the field and the second in the body.
- Recompute before submitting.

---

## Description body

Structure:

```markdown
# Summary
(C-level paragraph, technical paragraph, bullet chain; no subheading before them)

---

# Severity Rationale
(only if overriding the VRT default or borderline)

---

# Target and Affected Surface
...

---

# Actor Model
...

---

# Expected vs Actual
...

---

# Root Cause Analysis
...

---

# Steps to Reproduce
## Prerequisites
### Step 01. ...

---

# Impact
...

---

# What Is Not Claimed / OOS
...

---

# Duplicate Differentiation
...

---

# Remediation
...

---

# References
...
```

Rules:

- Body starts at `# Summary`; do not repeat the title.
- Use `---` before each top-level section.
- No digit-leading headings.
- Code fences carry a language.
- Tables are pipe-balanced.
- The steps are self-contained.

---

## Attachments

Attach only what adds value. The report must stand alone.

Suggested layout:

```
<slug>_p<sev>.md (never REPORT.md, report.md or submission.md)
README.md
poc/
logs/
evidence/
screenshots/
attachments/
SHA256SUMS.txt
```

Name the zip `SUBMISSION_<FINDING>.zip`. Redact cookies, tokens, and other users' PII. Verify the zip from a clean directory.

---

## Submission checklist

- [ ] Title field equals the report title.
- [ ] Target is the exact in-scope target.
- [ ] VRT is exact, or the fallback is explained.
- [ ] Severity field matches the rationale.
- [ ] CVSS vector is valid and recomputed.
- [ ] Body starts at `# Summary`.
- [ ] Every `---` separator is present.
- [ ] No heading starts with a digit.
- [ ] Steps have zero package references.
- [ ] Every step has a 2–3 sentence `Proves:`.
- [ ] Summary has a C-level paragraph, a technical paragraph, and a bullet chain.
- [ ] Impact has a C-level paragraph, a technical paragraph, and numbered or subheaded consequences.
- [ ] Severity has a conditional matrix.
- [ ] **What is not claimed / OOS** is present.
- [ ] Duplicate differentiation is present when risk exists.
- [ ] Linter passes.
- [ ] Package reproduces in a clean sandbox.
- [ ] Nothing is filed by the agent; the operator submits.

---

## Common field mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Wrong target | Report routed to the wrong queue | Use the exact scope identifier |
| VRT too broad | Default priority underrates or overrates | Choose the specific subcategory |
| VRT mismatch with the root cause | Triager changes category and priority | Explain the mapping |
| Severity P1 without evidence | Downgrade and credibility loss | Match the demonstrated impact |
| Missing severity rationale | Override rejected | State the default, your level, and the evidence |
| Title includes `[P1]` | Looks templated | Plain title |
| Body repeats the title | Redundant first screen | Start with Summary |
| Attachments hold the only proof | Triager may not open them | Inline the steps |
| Steps reference `evidence/` | Not self-contained | Inline the artifact |
