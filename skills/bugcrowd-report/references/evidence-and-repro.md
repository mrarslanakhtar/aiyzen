# Evidence and Reproduction

The reproduction is the report. Everything else is commentary.

---

## Proof levels

| Level | Name | Definition | Acceptable for |
|---|---|---|---|
| 0 | Theoretical | No source review, no test | Nothing |
| 1 | Source-supported | Mechanism reasoned from source | P4/P5; never P1 alone |
| 2 | Environment-confirmed | Reproduced in a lab or controlled environment | P3; P2 with a live path |
| 3 | Controlled reproduction | Deterministic test with stable output | P2 |
| 4 | End-to-end demonstrated | Full path in a faithful environment, with victim state change | P1/P2 |
| 5 | Independently cross-checked | Reproduced from the package alone, or against production state | P1 |

Put the highest level in the metadata. Do not average levels across claims.

---

## Claim ledger

Build this before drafting.

| Claim | Type | Level | Artifact | Procedure |
|---|---|---|---|---|
| Reset token is accepted from a different session | Observed | 4 | `logs/reset.log` | two accounts, token swap |
| Any user's profile is readable | Observed | 4 | `logs/idor.log` | second account, id change |
| Attacker can reach the internal admin | Inferred | - | SSRF response | inference, stated as such |

Types:

- **Observed:** you ran it and recorded the output.
- **Derived:** deterministic reasoning from observed evidence.
- **Inferred:** evidence-supported interpretation.
- **Hypothetical:** not yet established.
- **Unverified:** incomplete, stale, or disputed.

Never upgrade a type silently.

---

## Determinism

A reproduction that changes between runs is not a reproduction.

| Source of drift | Fix |
|---|---|
| Random tokens | Fixed seed, fixed token, or a captured token |
| Timestamps in assertions | Remove; print only stable fields |
| Random IDs | Fixed id or a deterministic counter |
| Network state | Pin the block/version; cache the response |
| Dependency versions | Pin commit, lockfile, toolchain |
| Hash-map ordering | Sort before printing |
| Locale/timezone | `LC_ALL=C`, UTC |
| Absolute paths | Relative to the package root |

Repeat stable identifiers in the report so a reviewer can compare without trusting the log.

---

## Self-containment

The **Steps to Reproduce** section must run without opening an attachment.

Rules:

- Zero references to `evidence/`, `logs/`, `poc/`, `screenshots/`, `repro/` inside the steps.
- Source the test needs is embedded in a heredoc, or fetched from a pinned public commit.
- Commands create their own directories and clean up if needed.
- Prerequisites list toolchain, versions, accounts, network.
- If the test lives in the package, the steps still write or copy it inline.

The whole report is a triager-facing single document: it embeds every request, response, status line, body excerpt, control and number, and never relies on another file, attachment or link. Internal references (state/tests/..., 01_recon/..., /home/..., evidence/..., F123, finding #123, PoE, binding, ARTEX, AIYZEN, hostile gate, ready_for_operator_review) must not appear.

---

## Step anatomy

Each step has five parts:

1. **Purpose:** one sentence, imperative.
2. **Command:** exact, copy-pasteable, non-interactive.
3. **Expected output:** a fenced block with the lines that matter.
4. **Proves:** 2–3 sentences: observation, relevance, consequence.
5. **Boundary:** what the step does not show, when it matters.

Example:

```markdown
### Step 03. Consume the token from a different session

```bash
curl -s -X POST https://app.example.com/api/password/change \
  -H 'Content-Type: application/json' \
  --data '{"token":"'$TOKEN'","password":"NewPass123!"}'
```

We observed:

```text
PASSWORD_CHANGED=true
```

**Proves:** the reset token is accepted from an attacker's session, not only the
session that requested it. That is the missing binding: the token is a bearer
value, not a capability tied to the account or the browser.
```

---

## Markers

Use uppercase, greppable markers:

```text
TOKEN_ACCEPTED=true
CROSS_TENANT_READ_OK
ACCOUNT_TAKEOVER=true
NEGATIVE_CONTROL_REJECTED=true
```

Rules:

- One marker per claim, stable across runs.
- `_OK` for a demonstrated effect; `=true/false` for a boolean property.
- Print the marker only after the assertion passes.
- Repeat key markers in the Impact section.

---

## Negative control

Every strong reproduction includes a control:

- tamper one byte of the token and show rejection;
- use the wrong account and show rejection;
- use an expired token and show rejection;
- submit the valid token and show acceptance.

Without a control, a reviewer cannot tell whether the system accepts everything or only the reported case.

---

## Clean-sandbox protocol

Run from the final zip, not the working tree.

```bash
rm -rf /tmp/repro && mkdir -p /tmp/repro/home
cd /tmp/repro && unzip -q /path/to/SUBMISSION.zip
cd SUBMISSION
sha256sum -c SHA256SUMS.txt
export HOME=/tmp/repro/home
# run every step verbatim, then the package lab
```

Check:

- every command exits zero;
- every expected marker appears;
- no step needs a file outside the package;
- no step needs the author's machine path;
- the lab builds from scratch or from the pinned cache;
- the checksum manifest verifies every file.

Record the result in the package README: date, clean home, marker list, pass count.

---

## Bugcrowd attachments

| Artifact | Use |
|---|---|
| HAR | Full request/response chain; redact cookies and auth headers |
| Screenshots | State before/after; annotate the key field |
| Video | Multi-step UI flows; keep under the platform limit |
| Zip | PoC, logs, source trace, checksums |
| Text logs | Prefer text over images for grep-ability |

Rules:

- The body must be convincing without attachments.
- Redact session cookies, tokens, and other users' PII.
- Keep one artifact per claim; name files after the step.
- Use `SHA256SUMS.txt` for the zip.
- Test the zip from a clean directory.

---

## Account and target hygiene

- Use a dedicated research account, not a personal one.
- Restore account state after the test when practical.
- Use a plus-address alias or the program's preferred alias.
- Do not leave test objects visible to other users.
- Confirm the target is the in-scope production or QA target the program expects.
- Check the target's `X-*` headers or version to prove which deployment you tested.

---

## Common failures

| Failure | Symptom | Fix |
|---|---|---|
| Stale README | README says P3; report says P1 | Regenerate from the report |
| Missing dependency | command fails on a clean clone | Insert the dependency in the command |
| Absolute path | `/home/author/...` | Use `$HOME` or package-relative |
| Non-deterministic token | different hash each run | Fixed seed |
| Network at test time | rate limit changes output | Pin the response |
| Untested package | works in working tree, fails from zip | Clean-sandbox run |
| Expected output drift | report shows a hash the test no longer prints | Re-run and update both |
| Hidden attachment | steps say "see evidence/" | Inline the artifact |

---

## Reproduction checklist

- [ ] Prerequisites list toolchain, versions, accounts, network.
- [ ] Every command non-interactive and copy-pasteable.
- [ ] Every step has expected output and a 2–3 sentence `Proves:`.
- [ ] At least one negative control.
- [ ] Fixed tokens, IDs, blocks, commits.
- [ ] Stable markers repeated in the report.
- [ ] Zero package references inside the steps.
- [ ] Clean-sandbox run from the final zip passes.
- [ ] Checksums verify inside the zip.
- [ ] README matches the report.
- [ ] Attachments redacted and named by step.
