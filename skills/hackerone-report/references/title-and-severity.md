# Title and Severity

Two decisions carry most of a report's outcome: the line a triager reads first, and the number they assign. Both are argued, not asserted.

---

## Title

### Rules

| Rule | Why |
|---|---|
| 90–150 characters | Shorter loses the worst case; longer is truncated in lists and search |
| Root cause first | A triager scans for the mechanism they already know |
| Worst case last | The last noun is what gets remembered |
| One colon maximum | Multiple colons read as a list, not an argument |
| No `>` | Renders as a blockquote marker in some clients |
| No severity words | "Critical" in the title is a claim the body must then defend twice |
| No CVE or internal IDs | They date the report and invite duplicate matching |
| No hedging | "Could" tells the triager you did not execute it |
| Domain nouns | Use the system's own words: certificate, batch, grant, token, template |

### Patterns

**A. Root cause → surface → impact → worst case**

```
<Root cause> in <surface>: <impact>, <worst case>
```

> Signed transfer batches carry no chain tag: a testnet batch replays on mainnet and drains another depositor's backing

**B. Surface → failure → actor → impact**

```
<Surface> <fails to X>, letting <actor> <impact>
```

> Password reset tokens are not bound to the requesting account, letting an attacker reset a victim's password

**C. State → mechanism → consequence**

```
<State> <mechanism>, <consequence>
```

> Validator keys are accepted across networks, so one signed certificate finalises two conflicting blocks

Use A unless the mechanism is easier to state as a failure of a named component. Use C when the root cause is a property of the protocol rather than a line of code.

### Vocabulary bank

| Class | Root-cause nouns | Impact nouns | Worst-case nouns |
|---|---|---|---|
| Web2 auth | session, reset token, OAuth state, redirect URI, cookie scope | account takeover, session fixation, token theft | full account control, persistent access |
| Web2 authz | object owner check, tenant filter, role gate | cross-tenant read, privilege escalation, IDOR | mass data exposure, admin action |
| Web2 injection | query construction, template render, deserialization | RCE, data read, auth bypass | server compromise, database dump |
| Web2 cache | cache key, host header, path normalization | poisoned response, deception | site-wide defacement, token leak |
| Web3 | domain tag, accounting invariant, access modifier, oracle feed | unbacked mint, fund drain, safety failure | unlimited supply, chain halt |
| Mobile | pinning, exported component, deep link, WebView bridge | token theft, intent injection, local data read | account takeover, code execution |
| LLM | instruction boundary, tool scope, retrieval filter | prompt injection, data exfil, tool abuse | cross-tenant leak, unauthorized action |
| Cloud | bucket policy, trust policy, metadata route, RBAC binding | credential theft, data exposure, privesc | account takeover, supply-chain compromise |

### Bad → good

| Bad | Problem | Good |
|---|---|---|
| `IDOR in /api/user` | Class, not mechanism; no impact | `User profile endpoint trusts a client-supplied user id, exposing any account's email and address` |
| `Critical SSRF in image proxy` | Severity word; no worst case | `Image proxy fetches arbitrary URLs, reaching cloud metadata and temporary credentials` |
| `Improper access control on admin panel` | Template phrase; no mechanism | `Admin panel authorizes by role name from a client cookie, letting a user forge the admin role` |
| `Could potentially lead to account takeover` | Hedging; no root cause | `Password change does not invalidate other sessions, so a stolen cookie survives the reset` |

### Test

Read the title alone. Can you name (a) what is broken, (b) where, (c) who is hurt, (d) the worst case? If any answer is missing, rewrite.

---

## Severity

### Claim tiers

State which tier the finding has reached before scoring:

| Tier | Meaning | Evidence |
|---|---|---|
| **Demonstrated** | Executed end to end in a faithful environment | Test output, transaction, HTTP trace |
| **Reachable** | Mechanism proven; path exists in production | Code plus live state |
| **Conditional** | Depends on a stated assumption (key reuse, deployment, feature flag) | Mechanism plus assumption |
| **Latent** | Mechanism proven; precondition absent today | Mechanism plus boundary statement |

A conditional finding gets two scores: the score if the assumption holds, and the unconditional floor. In the report, state the unconditional floor as strength and score it; keep "latent" as engine language.

### CVSS 3.1, metric by metric

| Metric | Values | What to justify |
|---|---|---|
| **AV** Attack Vector | N, A, L, P | Where the attacker sits. `N` for any internet-reachable endpoint; `L` for same host/LAN; `P` for physical |
| **AC** Attack Complexity | L, H | `L` when any request reaches the state; `H` when the attacker must wait for, capture, race, or arrange a state |
| **PR** Privileges Required | N, L, H | `N` unauthenticated; `L` any self-service account; `H` admin or operator |
| **UI** User Interaction | N, R | `R` only when a specific victim action is required. Passive page load is usually `N` |
| **S** Scope | U, C | `C` only when the impact crosses a security authority: other users, other components, the host, the network |
| **C** Confidentiality | H, L, N | `H` when the attacker reads the sensitive asset; `L` when only metadata or partial data |
| **I** Integrity | H, L, N | `H` when the attacker controls the protected value; `L` when partial or constrained |
| **A** Availability | H, L, N | `H` when the service or finality stops; `L` when degraded |

### Common scoring errors

| Error | Correction |
|---|---|
| `S:U` when a normal user affects another user's data | `S:C`; the impact crosses the user authority |
| `AC:L` for a race or a captured-message replay | `AC:H`; the state must be arranged |
| `PR:N` for an endpoint that requires a free account | `PR:L` |
| `UI:R` for a link the victim must click | Usually `UI:R`; a passive embed is `UI:N` |
| Scoring the theoretical maximum | Score the demonstrated path; put the maximum in Impact |
| Adding `A:H` because a fix would restart the service | `A` is the attacker's effect, not the operator's |

### Conditional matrix

Every conditional report includes this table:

| Assumption | If true | If false |
|---|---|---|
| First mainnet deployment reuses the testnet signer key | 10.0 | 8.7 |
| The same validator key is registered on both networks | 8.7 | latent; no live impact |

Rules:

- One row per independent assumption. Do not combine two assumptions in one row.
- The "if false" score must be defensible on its own vector.
- If the false case removes impact entirely, say "latent" and do not assign a live score.

### Program-tier mapping

Use the program's own table and wording. Quote the examples verbatim. Then map:

```markdown
**Program tier - Extreme.** The program lists four Extreme examples. This report
meets three verbatim: unlimited minting (executed 2^200 + 3x10^30), consensus
safety failure (two conflicting certificates verify), and chain halt (zero
decisions with 2/4 validators). The fourth, private key compromise, is not
claimed.
```

Rules:

- Do not claim a tier example you did not execute.
- If you meet a tier only conditionally, say so in the same sentence.
- If the program has no explicit tier table, use its severity definitions and quote them.

### Severity inflation traps

| Trap | Symptom | Fix |
|---|---|---|
| Maximum-value scoring | Score reflects `uint256`, not the pool | Score the reachable amount; show the ceiling in Impact |
| Chained hypotheticals | Score assumes three unproven steps | Score the demonstrated chain; list the rest as conditional |
| Duplicate padding | Adding impact to avoid a merge | Keep the root cause clean; differentiate instead |
| Scope creep | `S:C` used to inflate | Justify the crossed authority explicitly |
| Availability inflation | `A:H` for a slow recovery | `A` measures attacker effect, not fix effort |

### Severity paragraph skeleton

```markdown
**Severity: Critical - 10.0.** `AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H`.
`AV:N` because the batch endpoint is internet-reachable; `AC:L` because any
valid signature is accepted; `PR:N` because no account is required; `UI:N`
because no victim action is needed; `S:C` because the credit affects another
depositor's backing; `C:N` because no data is read; `I:H` because balances and
supply are written; `A:H` because the wallet can be emptied.

Unconditional floor: **8.7 High** (`AV:N/AC:H/PR:N/UI:N/S:C/C:N/I:H/A:N`) on the
consensus path, which needs a shared validator key but no deployment assumption.
```

The paragraph should let a reviewer disagree with one metric without disagreeing with the finding.
