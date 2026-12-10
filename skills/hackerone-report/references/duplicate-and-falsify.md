# Duplicate Differentiation and Falsification

A finding is not ready when it is true. It is ready when it survives an attempt to kill it and an attempt to merge it.

**This check is internal.** The report does not mention duplicates and does not pre-empt the merge. The space where caveats used to sit is an Impact amplification that argues only strength; keep the comparison in the engine ledger.

---

## The root-cause sentence

Write this before anything else:

> Because `<control>` is absent at `<location>`, `<actor>` can reach `<state>` and cause `<impact>`.

If the sentence needs an "and", you have two findings. If it names a symptom instead of a control, you have not found the root cause.

Examples:

| Weak | Strong |
|---|---|
| Missing authorization on the invoice endpoint | The invoice endpoint authorizes by a client-supplied `account_id` and never checks object ownership |
| Signatures can be replayed | Signed bytes carry no chain id, so the verifier cannot distinguish networks |
| Admin key is risky | A single EOA holds the proxy admin role with no timelock, so one key upgrades the implementation |

---

## Duplicate taxonomy

Classify against the nearest sibling before writing the report:

| Class | Meaning | Action |
|---|---|---|
| **Exact duplicate** | Same root cause, same asset, same impact | Do not file; add evidence to the existing report |
| **Same root cause** | Same mechanism, different endpoint or instance | One report; list the affected instances |
| **Related but distinct** | Different root cause, overlapping symptom | File separately; add a differentiation paragraph |
| **Distinct** | Different mechanism and impact | File separately; no comparison needed |

Do not classify by keyword similarity. Compare:

- root cause;
- vulnerable state transition;
- attacker prerequisites;
- affected code path and deployment;
- affected asset;
- remediation;
- exploitability.

---

## Comparison table

Include this in the report when duplicate risk exists:

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | Missing chain tag in signed bytes | Single-EOA proxy admin |
| Vulnerable transition | Signature accepted on a second network | Admin upgrades implementation |
| Prerequisite | Same key on two networks | Admin key compromise |
| Impact | Cross-network drain and mint | Uncapped mint via upgrade |
| Fix | Bind the chain id into the preimage | Timelock plus multisig |

The table does the work a triager would otherwise do. It also prevents a lazy merge.

---

## Prior-art search

Before drafting, check:

1. **HackerOne hacktivity** for the program and the asset. Search the mechanism, not the product.
2. **Repository issues, PRs, and changelog** for the same control.
3. **Program disclosures and announcements** for known classes.
4. **Documentation** that might call the behavior intended.
5. **Your own prior reports** on the engagement.

Record what you searched and what you found. "No match" is a result; silence is not.

---

## Three falsification passes

Run them in separate contexts, not while drafting.

### Pass 1 - Defender

Try to kill the finding with:

- **Hidden authorization:** a middleware, gateway, or database policy upstream.
- **Upstream validation:** input constrained before it reaches the sink.
- **Downstream constraint:** the dangerous value is ignored or clamped later.
- **Impossible state:** the prerequisite cannot coexist with another required state.
- **Unavailable prerequisite:** the attacker cannot reach it in production.
- **Configuration difference:** production differs from the lab.
- **Compensating control:** rate limit, WAF, monitoring, manual review.
- **Policy exclusion:** the program excludes the class or the asset.
- **Third-party dependency:** the behavior belongs to a dependency the program does not own.

Output: `DEFENDER_VERDICT: survives / narrowed / killed`, with one line per attempted kill.

### Pass 2 - Cold reader

Give the draft to a reader with no context. Ask:

- Is it in scope?
- Is it adequately evidenced?
- Is it overstated or understated?
- Is it coherent?
- Could a triager act on it?
- What is the single weakest sentence?

Output: `COLD_READER_VERDICT`, plus the weakest sentence and the fix.

### Pass 3 - Duplicate

Map the report against the nearest sibling using the table above. Output: `DUPLICATE_VERDICT: exact / same root cause / related / distinct`.

---

## Strongest refutation

For every material claim, write the strongest argument against it, then answer it:

| Claim | Strongest refutation | Answer |
|---|---|---|
| A certificate from A verifies on B | No key is shared today | The registry permits reuse and nothing forbids it; the defect is latent, and the report says so |
| The batch drains the wallet | The debit is clamped | The clamp is the mechanism: it creates unbacked credit |
| The mint is unbounded | Supply is capped elsewhere | The cap is not enforced on this path; executed to `2^200` |

If the answer is weak, demote the claim. A demoted claim with an honest boundary is stronger than an inflated one a triager disproves.

---

## Demotion rules

| Situation | Action |
|---|---|
| Prerequisite absent in production | Label latent; score the unconditional floor |
| Only source read, not executed | Cap at level 1; do not claim Critical alone |
| Impact depends on a second unproven bug | Score the first; list the chain as conditional |
| Production differs from lab | Say how; score the production case |
| Program policy excludes the class | Do not file, or file as informational with the policy quoted |

---

## N/A and duplicate responses

Even when the first submission is accepted, triagers may downgrade or merge later. Pre-empt with:

- a severity paragraph that justifies each metric;
- an explicit **What is not claimed** section;
- a duplicate comparison table;
- executed markers a reviewer can grep.

If a report is closed N/A anyway, the response should quote the policy, restate the demonstrated artifact, and address the specific reason. Do not resubmit the same text; answer the objection in the first paragraph.

---

## Pre-submission duplicate checklist

- [ ] One-sentence root cause, no "and".
- [ ] Nearest sibling identified by mechanism, not keyword.
- [ ] Comparison table written if duplicate risk exists.
- [ ] Internal finding IDs removed from the body.
- [ ] Prior-art search recorded.
- [ ] Defender pass completed; surviving objections in **What is not claimed**.
- [ ] Cold reader named the weakest sentence; it is fixed.
- [ ] Title vocabulary differs from the sibling.
- [ ] Evidence in the first screen is executed, not read.
