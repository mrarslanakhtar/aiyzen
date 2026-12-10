# The Spine

Section-by-section rules for a HackerOne report. The order is deliberate: a triager who reads only the first three sections should know what is broken, what it costs, and whether to keep reading.

Use `#` for the title and each top-level section, `##` for subsections, `###` for numbered reproduction steps. Put `---` before every top-level section after the title.

---

## 1. Title

**Job:** compress the report into one line that names the mechanism, the surface, the impact, and the worst case.

**Rules:**

- 90–150 characters. Under 90 usually omits the worst case; over 150 is truncated in lists.
- Order: root cause → surface → impact → worst case.
- One colon at most. No arrows, no `>` (it can break rendering), no brackets unless they are part of a product name.
- No severity adjectives ("Critical", "Severe"), no CVE numbers, no internal finding IDs.
- No hedging: "could", "may", "might", "potentially", "possibly".
- Use the vocabulary of the affected domain, not the vocabulary of the report template.

**Pattern A (default):** `<Root cause> in <surface>: <impact>, <worst case>`

> Signed transfer batches carry no chain tag: a testnet batch replays on mainnet and drains another depositor's backing

**Pattern B (mechanism-forward):** `<Surface> <fails to X>, letting <actor> <impact>`

> Session cookies are not rotated on login, letting a pre-set cookie survive authentication and take over the account

**Failure modes:** stating the vulnerability class instead of the mechanism; starting with "Improper" or "Lack of"; putting the component name first and the root cause last; promising an impact the report does not execute.

---

## 2. Metadata

**Job:** give the triager the fields they will copy into the tracker, and the provenance they need to trust the run.

Include:

- **Weakness:** one specific CWE. Put secondary CWEs in the body, not here.
- **Severity:** score, vector, and the conditional/unconditional split in one sentence.
- **Assets:** exact in-scope identifiers (repository, contract, endpoint, app version).
- **Version pin:** commit hash, release tag, block number, or deployment address.
- **Evidence level:** 0–5, with the highest level reached.
- **Dates:** first verified, last verified.

Do not put a wall of text here. This is a data block.

```markdown
---
* **Weakness:** CWE-345 (Insufficient Verification of Data Authenticity)
* **Severity:** **Critical - CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H` = 10.0** on the batch path, conditional on the first mainnet deployment reusing the testnet signer key; **8.7 High once a validator key is reused** on the consensus path.
* **Affected assets:** `github.com/org/repo` (SOURCE_CODE, Tier A); verified read-only through `rpc.testnet.example`.
* **Versions:** repo `abc1234`; protocol `1.0.0`; evidence level 5 (independently cross-checked).
---
```

---

## 3. Summary

**Job:** the first screen and the backbone of the report. Write three parts, with a blank line between them. Never one wall of text.

**Part 1, C-level (2 to 3 lines).** Plain language: what is broken, who is affected, what they lose, and the worst case. No file names, no function names, no CWE. A non-technical reader should understand the business risk.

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

## 4. Affected surface

**Job:** let a reviewer find the exact control that is missing without reading the whole repository.

Format: a table. Columns: location, what it does. Add a third column only for a test or evidence pointer.

| Location | What it does |
|---|---|
| `crates/types/src/vote.rs` lines 83–93 | Returns the bare SSZ encoding; adds no domain, tag, or chain id |
| `crates/remote-signer/src/client.rs` lines 230–231 | Builds the request with `message` as the only field |

Rules:

- Every row says what the code *does wrong*, not just where it lives.
- Cite line ranges that are stable at the pinned commit; put full excerpts in the evidence bundle.
- Include configuration and deployment rows when they matter (bind address, TLS, feature flag).
- Do not paste more than two lines of code per row.

---

## 5. Actor model

**Job:** make the attacker and the victim concrete, and state what the attacker must already control.

Two subsections:

**Attacker.** Authentication level, network position, required knowledge, required state. Use the CVSS vocabulary: `AV:N`, `PR:N`, `UI:N`. If the attacker needs an account, say which role. If they need a captured message, say how they get it.

**Victim.** Who loses, and what. Distinguish the identity whose key is misused from the protocol state that is corrupted. Name the second-order victim if there is one.

Rules:

- No attacker capability without a matching prerequisite.
- If the attacker needs a precondition that is not present in production today, say so here and repeat it in **What is not claimed**.
- Do not describe the fix here.

---

## 6. Expected vs actual

**Job:** isolate the violated security property.

**Expected.** One paragraph: what a correct implementation would enforce, and where the canonical mechanism already exists in the codebase.

**Actual.** One paragraph: what the implementation does instead, and why the check cannot distinguish the two states.

Rules:

- No repetition of the root-cause table.
- The expected behavior must be defensible from the system's own design, not from your preference.
- If the system already computes the missing value elsewhere, say so; it turns a design debate into a plumbing fix.

---

## 7. Root cause

**Job:** prove the causal chain from missing control to accepted state.

Start with one sentence: *Because `<control>` is absent at `<location>`, `<state>` is reachable by `<actor>`.*

Then a table:

| Step | Location | Consequence |
|---|---|---|
| 1. Structs carry no identity | `vote.rs` 34–45 | Nothing in the serialized layout can distinguish networks |
| 2. Encoder adds no domain | `vote.rs` 83–93 | Identical input yields identical bytes everywhere |
| 3. Verifier has no context | `signing.rs` 42 | Accepts exactly what was signed, on any network |

Rules:

- Each row advances the causal chain. No row that merely restates the previous one.
- The last row must reach the security property that fails.
- If the root cause is a coverage gap (the mechanism exists for one message type but not another), show the contrast.
- Name the architectural assumption that produced the gap; that is what makes the finding systemic rather than local.

Finish with **Different root cause** (full tier): one paragraph comparing this mechanism to the nearest sibling finding, so the triager does not merge them.

---

## 8. Proof of concept

**Job:** let a triager reproduce the result from the report alone, on a clean machine, without opening an attachment.

Structure:

1. **Prerequisites.** Toolchain, versions, disk, network access. No author-machine paths.
2. **Numbered steps.** `### Step 01.` … Each step: what it does, the exact command, the expected output, and a `Proves:` block.
3. **Controls.** A negative control that shows the check still works (tampered input rejected, wrong key rejected, wrong chain rejected).
4. **Boundaries.** What the test does not exercise.

Rules:

- Zero references to `evidence/`, `logs/`, `poc/`, `screenshots/`, `repro/`. The PoC embeds the source or writes it with a heredoc.
- Deterministic: fixed keys, fixed salts, fixed block numbers, stable hashes.
- Every command must run non-interactively.
- Expected output uses machine-readable markers (`SOMETHING_OK=true`) so a reviewer can grep the claim.
- `Proves:` is 2–3 sentences: observation, why it matters, what it unlocks. One-liners are not enough.
- If a step depends on a previous step's working directory, say so explicitly.

Quick tier: 2–4 steps, same rules, no controls section if the mechanism is obvious.

---

## 9. Impact

**Job:** convert the mechanism into loss. Use the same three-part shape as the Summary.

**Part 1, C-level (3 to 4 lines).** Who loses what, how much, and the worst case, in plain language. No code names. This is the paragraph a manager reads.

**Part 2, technical (one paragraph).** The mechanism and the precondition. What state is reachable, why the control fails, what you executed, and the numbers that make it real.

**Part 3, consequences (subheadings or a numbered list).** One consequence per subheading or numbered item. Each includes the actor, amount, repeatability, and precondition.

Example:

```markdown
# Impact

A missing chain tag lets one network's signed message move value on another. A
batch that was valid on testnet becomes valid on mainnet, the destination creates
credit against another depositor's backing, and the attacker withdraws it. The
result is a repeatable loss of the Gateway balance, not a theoretical signature
quirk.

The mechanism is the debit clamp. A batch signed on chain A is accepted on chain B.
If the destination account has no deposit, the debit clamps to zero while the credit
is created in full. Three batches take 300e6 of credit against 300e6 of backing.

## Repeatable wallet drain

A batch signed on chain A is accepted on chain B. Alice has no deposit on B, so her
debit clamps to zero while Bob is credited 100e6. Liabilities become 200e6 against
100e6 of backing. Bob withdraws; Carol is paid zero. Three batches take it to 600e6
against 300e6, and the effect is linear in replayed batches.
```

Rules:

- Prefer one strong consequence with numbers over five speculative ones.
- If a consequence is conditional, put the condition in the same paragraph.
- Use past tense for executed effects; "would" only for conditional ones.
- Quantify the ceiling: maximum controllable value, supply cap, or affected population.
- No paragraph longer than 6 sentences.

---

## 10. Severity and CVSS

**Job:** defend the score metric by metric, and show what happens if the main assumption fails.

Include:

1. The vector and score for the demonstrated path.
2. A one-line justification per metric (`AV:N` because…, `AC:L` because…).
3. The unconditional floor and its vector.
4. The program-tier mapping, quoting the program's own examples.
5. A sensitivity table:

| Assumption | If true | If false |
|---|---|---|
| First mainnet deployment reuses the testnet signer key | 10.0 | 8.7 |
| Validator key is reused across networks | 8.7 | latent, no live impact |

Rules:

- `S:C` only when the impact crosses a security authority (other users, other components, the host).
- `AC:H` when the attacker must wait for, capture, or arrange a state; `AC:L` when any request reaches it.
- `PR:N` only when no account is required; a self-service account is `PR:L`.
- Never round up to reach a tier. Never round down to avoid a duplicate.
- If the program's tier table uses different words, map to their words verbatim.

Full metric guidance: `title-and-severity.md`.

---

## 11. Impact amplification

**Job:** fill the space where caveats used to sit with strength. Finding the weakness is the triager's job; do not hand it to them.

Include, positively and without caveats:

- the missing control, in one sentence (the leverage; name it plainly);
- who reaches it (anonymous, internet, any account, one request);
- how far and how often it scales (all users, all tenants, every request);
- what the first success unlocks (the token, the admin, the data, the chain);
- the worst case as the attacker takes it.

Rules:

- One short, dense section.
- Every line makes the finding bigger. If a line does not, cut it.
- Nothing here is a caveat.

---

## 12. Duplicate check (internal)

**Job:** confirm it is not a known duplicate, then keep it out of the report.

The check runs in the engine. Even when a finding sits close to a sibling, do not argue it in the report; the report stays clean. Compare for the engine ledger only:

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | Missing chain tag in signed bytes | Single-EOA proxy admin |
| Vulnerable transition | Signature accepted on another network | Admin upgrades implementation |
| Prerequisite | Key reuse across networks | Admin key compromise |
| Impact | Cross-network drain and mint | Uncapped mint via upgrade |

Rules:

- Compare root causes, not symptoms.
- If the finding genuinely shares a root cause with a filed report, say so and explain why the impact is distinct; do not pretend otherwise.
- Remove internal finding IDs from the body; describe siblings by mechanism.

---

## 13. Recommended fix

**Job:** make the fix obvious and testable.

Three parts:

1. **Minimal fix.** The smallest change that closes the vulnerability.
2. **Structural fix.** The change that prevents the class from returning (shared domain constructor, central verifier, lint rule).
3. **Regression test.** A test that fails before the fix and passes after, described in one or two sentences.

Rules:

- No vague "validate input". Name the function and the value.
- If the system already computes the value, say "plumb it", not "introduce a new concept".
- Do not propose a redesign when a two-line change works.

---

## 14. Evidence index

**Job:** map claims to artifacts without forcing the triager to hunt.

Table: artifact, path. Group by type: source, tests, logs, screenshots, permissions.

Rules:

- Every path resolves inside the package.
- Include hashes for source traces and manifests.
- Figures are renderings of named text inputs; say so.

---

## Quick-tier compression

| Full section | Quick treatment |
|---|---|
| Actor model | One sentence inside Summary or Affected |
| Expected vs actual | One short paragraph under Root cause |
| Root cause table | Three-row table or a single paragraph |
| Proof of concept | 2–4 steps, one control if cheap |
| Impact | One subsection, numbers in the first two sentences |
| Impact amplification | What the attacker can do, missing control, reach, scale, unlock, worst case; inside Impact, no caveats |
| Duplicate check | Internal; stays out of the report |
| Evidence index | Optional; paths inline |

Never compress the title, summary, or severity justification.
