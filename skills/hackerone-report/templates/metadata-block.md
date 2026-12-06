# Metadata Block

Paste directly under the title, after a `---` rule. Keep it to six lines.

```markdown
---
* **Weakness:** CWE-345 (Insufficient Verification of Data Authenticity)
* **Severity:** **Critical, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H` = 10.0** on the batch path, conditional on the first mainnet deployment reusing the testnet signer key; **8.7 High** on the consensus path.
* **Affected assets:** `github.com/org/repo` (SOURCE_CODE, Tier A); verified read-only through `rpc.testnet.example`.
* **Versions:** repo `abc1234`, protocol `1.0.0`, block `1000000`. Evidence level 5.
* **Verified:** 2026-10-11, 2026-12-04.
---
```

## Rules per line

| Line | Rule |
|---|---|
| Weakness | One specific CWE; secondary CWEs in the body |
| Severity | Demonstrated score + vector; conditional/unconditional split in the same sentence |
| Assets | Exact in-scope identifier; access mode; no product names |
| Versions | Commit, release, block, or deployment address; evidence level 0 to 5 |
| Verified | First and last verification dates; no future dates |

## Do not include

- Finding IDs (`F001`, `H-12`).
- Ticket numbers or prior-report IDs.
- Author names, Slack threads, or internal links.
- More than one score without a label.
- A severity word without a vector.
