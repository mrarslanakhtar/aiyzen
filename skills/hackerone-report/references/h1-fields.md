# HackerOne Field Mapping

The report file and the submission form must agree exactly. A mismatch between the title field and the report title, or the severity field and the CVSS vector, is the first thing a triager notices.

---

## Fields

| Field | What to enter | Rule |
|---|---|---|
| **Title** | The report title, character for character | ≤150 characters; no `>`; root cause first |
| **Severity** | The score for the demonstrated path | Must match the CVSS vector and the report metadata |
| **Weakness** | One specific CWE | Primary only; secondary CWEs go in the body |
| **Asset** | The exact in-scope asset identifier from the program | Choose the asset the evidence touches, not the product name |
| **CVSS** | Full vector string | Valid 3.1 vector; score recomputed by the platform |
| **Description** | The report body | Starts at `# Summary`; the title lives in the title field, not the body |
| **Attachments** | The package zip, optional | The body must be convincing without it |

---

## Title field

- Copy the report title exactly. Do not add a prefix such as `[Critical]` or `[IDOR]`.
- If the platform truncates, keep the root cause and impact inside the first 80 characters.
- Do not use markup, backticks, or links.

---

## Weakness field

Pick the most specific CWE that names the missing control, not the symptom.

| Finding | CWE |
|---|---|
| Missing chain/domain separation | CWE-345 |
| Unauthenticated critical function | CWE-306 |
| Object ownership not checked | CWE-639 |
| Client-supplied role trusted | CWE-807 |
| Single EOA admin, no timelock | CWE-269 |
| Reflected input in HTML | CWE-79 |
| Query string concatenation | CWE-89 |
| Server-side fetch of user URL | CWE-918 |
| Unrestricted file upload | CWE-434 |
| Race between check and use | CWE-367 |
| Hardcoded credential | CWE-798 |
| Public bucket policy | CWE-284 |

If two CWEs fit, choose the one that matches the fix. Put the second in the body under Root cause.

---

## Severity field

- Use the demonstrated-path score, not the theoretical maximum.
- If the report has a conditional score, enter the conditional score only if the precondition is stated in the first paragraph; otherwise enter the unconditional floor.
- The platform may show a different label (None/Low/Medium/High/Critical) for the same number; do not argue with the label, argue with the vector.

---

## CVSS field

Format:

```
AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H
```

Rules:

- No spaces, no `CVSS:3.1/` prefix unless the form asks for it.
- Uppercase metric values.
- One vector per submission. If the report has two paths, put the primary vector in the field and the second in the body.
- Recompute before submitting; do not trust a remembered score.

---

## Description body

Structure:

```markdown
# Summary
(C-level paragraph, technical paragraph, bullet chain; no subheading before them)

---

# Affected Code & Configuration
...

---

# Actor Model
...

---

# Expected vs Actual Behavior
...

---

# Root Cause Analysis
...

---

# Proof of Concept
### Step 01. ...

---

# Impact
(C-level paragraph, technical paragraph, then consequence subheadings)

---

# Severity + CVSS 3.1
...

---

# Impact amplification
...

---

# Duplicate check (internal)
...

---

# Recommended Fix
...

---

# Evidence Index
...
```

Rules:

- The body starts with `# Summary`; the title is not repeated.
- Use `---` before each top-level section.
- No digit-leading headings.
- Code fences carry a language (`bash`, `text`, `rust`, `solidity`, `python`).
- Tables are pipe-balanced; no merged cells.
- The PoC is self-contained; other sections may reference the package.

---

## Attachments

Attach the package zip only when it adds value. The report must stand alone.

Zip layout:

```
<slug>_p<sev>.md
README.md
poc/
logs/
evidence/
screenshots/
SHA256SUMS.txt
```

Name it `SUBMISSION_<FINDING>.zip`. Keep it under the platform limit; remove build output, caches, and dependency directories that are not needed for reproduction.

---

## Submission checklist

- [ ] Title field equals the report title.
- [ ] Severity field equals the CVSS score.
- [ ] Weakness is one specific CWE.
- [ ] Asset matches the program's in-scope identifier.
- [ ] CVSS vector is valid and recomputed.
- [ ] Body starts at `# Summary`.
- [ ] Every `---` separator is present.
- [ ] No heading starts with a digit.
- [ ] PoC has zero package references.
- [ ] Every `Step` has a 2–3 sentence `Proves:`.
- [ ] Summary has a C-level paragraph, a technical paragraph, and a bullet chain.
- [ ] Impact has a C-level paragraph, a technical paragraph, and numbered or subheaded consequences.
- [ ] Severity has a conditional matrix.
- [ ] Impact amplification is present: missing control, reach, scale, unlock, worst case; no caveats.
- [ ] Duplicate check done in the engine (not argued in the report).
- [ ] Linter passes.
- [ ] Package reproduces in a clean sandbox.
- [ ] Nothing was filed by the agent; the operator submits.

---

## Common field mistakes

| Mistake | Consequence | Fix |
|---|---|---|
| Severity field higher than vector | Triager distrusts the report | Match the vector |
| Weakness set to "Unspecified" | Routing delays | Pick a specific CWE |
| Asset set to the product, not the in-scope asset | Scope challenge | Use the program's identifier |
| Title includes `[Critical]` | Looks like a template | Plain title |
| Body repeats the title | Redundant first screen | Start with Summary |
| Attachments hold the only proof | Triager may not open them | Inline the PoC |
| CVSS prefix included twice | Parse error | One format, as the form asks |
